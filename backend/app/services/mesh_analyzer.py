"""Mesh statistics and diagnostics using trimesh."""

from __future__ import annotations

from pathlib import Path

import trimesh

from app.models.schemas import MeshStats


def analyze_mesh(mesh: trimesh.Trimesh, filename: str = "", file_size_bytes: int = 0) -> MeshStats:
    """
    Collect vertex/face counts, watertight status, non-manifold edges,
    and axis-aligned bounding dimensions.
    """
    vertex_count = int(len(mesh.vertices))
    face_count = int(len(mesh.faces))

    # Watertight: every edge belongs to exactly two faces.
    watertight = bool(mesh.is_watertight) if hasattr(mesh, "is_watertight") else False

    # Non-manifold edges: edges shared by more than two faces.
    non_manifold = 0
    try:
        non_manifold = int(len(mesh.edges_non_manifold))
    except Exception:
        try:
            # Fallback: count edges where face adjacency != 2
            edges = mesh.edges_unique
            face_adj = mesh.edges_unique_faces
            non_manifold = int(sum(1 for adj in face_adj if len(adj) != 2))
        except Exception:
            non_manifold = -1  # unknown

    bounds = mesh.bounds if mesh.bounds is not None else [[0, 0, 0], [0, 0, 0]]
    dims = (bounds[1] - bounds[0]).tolist()

    volume = None
    surface_area = None
    try:
        if watertight:
            volume = float(mesh.volume)
        surface_area = float(mesh.area)
    except Exception:
        pass

    return MeshStats(
        vertex_count=vertex_count,
        face_count=face_count,
        watertight=watertight,
        non_manifold_edges=non_manifold,
        bounding_dimensions=[float(d) for d in dims],
        volume=volume,
        surface_area=surface_area,
        file_size_bytes=file_size_bytes,
        filename=filename,
    )


def stats_from_path(path: Path, mesh: trimesh.Trimesh) -> MeshStats:
    """Convenience wrapper including file metadata."""
    size = path.stat().st_size if path.exists() else 0
    return analyze_mesh(mesh, filename=path.name, file_size_bytes=size)
