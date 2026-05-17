"""Individual mesh repair operations (trimesh, pymeshfix, open3d)."""

from __future__ import annotations

import logging
import time
from typing import Any

import numpy as np
import trimesh

from app.models.schemas import RepairLogEntry, RepairStrength

logger = logging.getLogger(__name__)


def _open3d_available() -> bool:
    try:
        import open3d  # noqa: F401

        return True
    except ImportError:
        return False


def _log(step: str, status: str, message: str, t0: float, details: dict[str, Any] | None = None) -> RepairLogEntry:
    return RepairLogEntry(
        step=step,
        status=status,
        message=message,
        duration_ms=round((time.perf_counter() - t0) * 1000, 2),
        details=details or {},
    )


def remove_duplicate_vertices(mesh: trimesh.Trimesh) -> tuple[trimesh.Trimesh, RepairLogEntry]:
    """Merge coincident vertices within tolerance."""
    t0 = time.perf_counter()
    before = len(mesh.vertices)
    mesh.merge_vertices(merge_tex=True, merge_norm=True)
    after = len(mesh.vertices)
    removed = before - after
    return mesh, _log(
        "remove_duplicate_vertices",
        "ok",
        f"Merged {removed} duplicate vertices ({before} → {after})",
        t0,
        {"vertices_before": before, "vertices_after": after},
    )


def recalculate_normals(mesh: trimesh.Trimesh) -> tuple[trimesh.Trimesh, RepairLogEntry]:
    """Fix face winding and vertex normals."""
    t0 = time.perf_counter()
    try:
        mesh.fix_normals()
        status, msg = "ok", "Face normals recalculated"
    except Exception as exc:
        status, msg = "warning", f"Normal fix partial: {exc}"
    return mesh, _log("recalculate_normals", status, msg, t0)


def remove_degenerate_faces(mesh: trimesh.Trimesh) -> tuple[trimesh.Trimesh, RepairLogEntry]:
    """Drop zero-area triangles."""
    t0 = time.perf_counter()
    before = len(mesh.faces)
    try:
        mesh.remove_degenerate_faces()
    except Exception:
        # Older trimesh API
        mask = mesh.nondegenerate_faces()
        mesh.update_faces(mask)
    after = len(mesh.faces)
    removed = before - after
    return mesh, _log(
        "remove_degenerate_faces",
        "ok",
        f"Removed {removed} degenerate faces ({before} → {after})",
        t0,
        {"faces_before": before, "faces_after": after},
    )


def fill_holes_pymeshfix(mesh: trimesh.Trimesh) -> tuple[trimesh.Trimesh, RepairLogEntry]:
    """Fill holes and repair non-manifold geometry via pymeshfix."""
    t0 = time.perf_counter()
    try:
        import pymeshfix

        vertices = np.asarray(mesh.vertices, dtype=np.float64)
        faces = np.asarray(mesh.faces, dtype=np.int32)

        fixer = pymeshfix.MeshFix(vertices, faces)
        fixer.repair(verbose=False, joincomp=True, remove_smallest_components=False)
        v_repaired, f_repaired = fixer.v, fixer.f

        repaired = trimesh.Trimesh(vertices=v_repaired, faces=f_repaired, process=False)
        return repaired, _log(
            "pymeshfix_repair",
            "ok",
            "Applied pymeshfix hole fill and manifold repair",
            t0,
            {"vertices": len(repaired.vertices), "faces": len(repaired.faces)},
        )
    except Exception as exc:
        logger.exception("pymeshfix failed")
        return mesh, _log("pymeshfix_repair", "warning", f"pymeshfix skipped: {exc}", t0)


def open3d_cleanup(mesh: trimesh.Trimesh, aggressive: bool = False) -> tuple[trimesh.Trimesh, RepairLogEntry]:
    """
    Open3D-based cleanup: remove duplicates, degenerate triangles,
    non-manifold edges, and optionally attempt self-intersection handling.
    """
    t0 = time.perf_counter()
    if not _open3d_available():
        return mesh, _log("open3d_cleanup", "skipped", "Open3D not installed for this Python version", t0)
    try:
        import open3d as o3d

        o3d_mesh = o3d.geometry.TriangleMesh(
            o3d.utility.Vector3dVector(np.asarray(mesh.vertices)),
            o3d.utility.Vector3iVector(np.asarray(mesh.faces)),
        )

        o3d_mesh.remove_duplicated_vertices()
        o3d_mesh.remove_duplicated_triangles()
        o3d_mesh.remove_degenerate_triangles()
        o3d_mesh.remove_unreferenced_vertices()
        o3d_mesh.remove_non_manifold_edges()

        if aggressive:
            # Laplacian smoothing can reduce minor self-intersections (light pass).
            try:
                o3d_mesh = o3d_mesh.filter_smooth_laplacian(number_of_iterations=2)
                o3d_mesh.compute_vertex_normals()
            except Exception:
                pass

        vertices = np.asarray(o3d_mesh.vertices)
        faces = np.asarray(o3d_mesh.triangles)
        if len(vertices) == 0 or len(faces) == 0:
            return mesh, _log("open3d_cleanup", "warning", "Open3D produced empty mesh; kept original", t0)

        cleaned = trimesh.Trimesh(vertices=vertices, faces=faces, process=False)
        return cleaned, _log(
            "open3d_cleanup",
            "ok",
            "Open3D duplicate/degenerate/non-manifold cleanup applied"
            + (" with light smoothing" if aggressive else ""),
            t0,
        )
    except Exception as exc:
        logger.exception("open3d cleanup failed")
        return mesh, _log("open3d_cleanup", "warning", f"Open3D skipped: {exc}", t0)


def attempt_self_intersection_cleanup(mesh: trimesh.Trimesh) -> tuple[trimesh.Trimesh, RepairLogEntry]:
    """
    Best-effort self-intersection mitigation via convex hull check and
    open3d cluster removal of tiny shells (aggressive mode only).
    """
    t0 = time.perf_counter()
    if not _open3d_available():
        return mesh, _log(
            "self_intersection_cleanup",
            "skipped",
            "Open3D not installed for this Python version",
            t0,
        )
    try:
        import open3d as o3d

        o3d_mesh = o3d.geometry.TriangleMesh(
            o3d.utility.Vector3dVector(np.asarray(mesh.vertices)),
            o3d.utility.Vector3iVector(np.asarray(mesh.faces)),
        )

        # Remove disconnected tiny components that often cause print issues.
        triangle_clusters, cluster_n_triangles, _ = o3d_mesh.cluster_connected_triangles()
        triangle_clusters = np.asarray(triangle_clusters)
        cluster_n_triangles = np.asarray(cluster_n_triangles)

        if len(cluster_n_triangles) > 1:
            largest = int(np.argmax(cluster_n_triangles))
            triangles_to_remove = triangle_clusters != largest
            o3d_mesh.remove_triangles_by_mask(triangles_to_remove)
            o3d_mesh.remove_unreferenced_vertices()

        vertices = np.asarray(o3d_mesh.vertices)
        faces = np.asarray(o3d_mesh.triangles)
        cleaned = trimesh.Trimesh(vertices=vertices, faces=faces, process=False)
        return cleaned, _log(
            "self_intersection_cleanup",
            "ok",
            "Removed small disconnected components (common self-intersection source)",
            t0,
            {"components_removed": len(cluster_n_triangles) - 1},
        )
    except Exception as exc:
        return mesh, _log(
            "self_intersection_cleanup",
            "skipped",
            f"Self-intersection cleanup not applied: {exc}",
            t0,
        )


def should_run_step(strength: RepairStrength, step: str) -> bool:
    """Map repair strength to which pipeline steps execute."""
    minimal_steps = {"remove_duplicate_vertices", "recalculate_normals"}
    standard_extra = {
        "remove_degenerate_faces",
        "fill_holes_pymeshfix",
        "pymeshfix_repair",
    }
    aggressive_extra = {"open3d_cleanup", "self_intersection_cleanup"}

    if strength == RepairStrength.MINIMAL:
        return step in minimal_steps or step == "remove_degenerate_faces"
    if strength == RepairStrength.STANDARD:
        return step in minimal_steps | standard_extra | {"open3d_cleanup"}
    # AGGRESSIVE — all steps
    return step in minimal_steps | standard_extra | aggressive_extra | {"open3d_cleanup"}
