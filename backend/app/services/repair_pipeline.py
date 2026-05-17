"""Orchestrates the full mesh repair pipeline with progress callbacks."""

from __future__ import annotations

import logging
import uuid
from collections.abc import Callable
from pathlib import Path

import trimesh

from app.models.schemas import MeshStats, RepairLogEntry, RepairReport, RepairStrength
from app.services.mesh_analyzer import analyze_mesh, stats_from_path
from app.services.mesh_loader import export_stl, load_stl_safe
from app.services.mesh_repair import (
    attempt_self_intersection_cleanup,
    fill_holes_pymeshfix,
    open3d_cleanup,
    recalculate_normals,
    remove_degenerate_faces,
    remove_duplicate_vertices,
    should_run_step,
)

logger = logging.getLogger(__name__)

ProgressCallback = Callable[[float, str], None]


def run_repair_pipeline(
    input_path: Path,
    output_path: Path,
    strength: RepairStrength = RepairStrength.STANDARD,
    on_progress: ProgressCallback | None = None,
) -> RepairReport:
    """
    Execute the automatic repair pipeline on an STL file.

    Steps (depending on strength):
      1. Remove duplicate vertices
      2. Recalculate normals
      3. Remove degenerate faces
      4. pymeshfix hole fill + manifold repair
      5. Open3D cleanup
      6. Self-intersection / small component cleanup (aggressive)
    """
    job_id = str(uuid.uuid4())
    log: list[RepairLogEntry] = []
    total_steps = 6
    step_idx = 0

    def report(partial: float, msg: str) -> None:
        if on_progress:
            on_progress(partial, msg)

    report(0.0, "Loading mesh...")
    mesh = load_stl_safe(input_path)
    original_stats = stats_from_path(input_path, mesh)
    report(0.1, "Analyzing original mesh...")

    def advance(msg: str) -> float:
        nonlocal step_idx
        step_idx += 1
        return min(0.1 + 0.8 * (step_idx / total_steps), 0.9)

    # --- Step 1: duplicate vertices ---
    if should_run_step(strength, "remove_duplicate_vertices"):
        report(advance("Removing duplicate vertices..."), "Removing duplicate vertices")
        mesh, entry = remove_duplicate_vertices(mesh)
        log.append(entry)

    # --- Step 2: normals ---
    if should_run_step(strength, "recalculate_normals"):
        report(advance("Recalculating normals..."), "Recalculating normals")
        mesh, entry = recalculate_normals(mesh)
        log.append(entry)

    # --- Step 3: degenerate faces ---
    if should_run_step(strength, "remove_degenerate_faces"):
        report(advance("Removing degenerate faces..."), "Removing degenerate faces")
        mesh, entry = remove_degenerate_faces(mesh)
        log.append(entry)

    # --- Step 4: pymeshfix ---
    if should_run_step(strength, "fill_holes_pymeshfix") or should_run_step(strength, "pymeshfix_repair"):
        report(advance("Running pymeshfix repair..."), "Filling holes and repairing manifold geometry")
        mesh, entry = fill_holes_pymeshfix(mesh)
        log.append(entry)

    # --- Step 5: open3d ---
    if should_run_step(strength, "open3d_cleanup"):
        aggressive = strength == RepairStrength.AGGRESSIVE
        report(advance("Running Open3D cleanup..."), "Open3D mesh cleanup")
        mesh, entry = open3d_cleanup(mesh, aggressive=aggressive)
        log.append(entry)

    # --- Step 6: self-intersection (aggressive) ---
    if should_run_step(strength, "self_intersection_cleanup"):
        report(advance("Cleaning self-intersections..."), "Self-intersection cleanup")
        mesh, entry = attempt_self_intersection_cleanup(mesh)
        log.append(entry)

    report(0.95, "Exporting repaired STL...")
    export_stl(mesh, output_path)
    repaired_stats = analyze_mesh(
        mesh,
        filename=output_path.name,
        file_size_bytes=output_path.stat().st_size if output_path.exists() else 0,
    )

    report(1.0, "Repair complete")

    return RepairReport(
        job_id=job_id,
        original_stats=original_stats,
        repaired_stats=repaired_stats,
        log=log,
        strength=strength,
        original_mesh_url=f"/api/mesh/{input_path.stem}",
        repaired_mesh_url=f"/api/mesh/{output_path.stem}",
        repaired_filename=output_path.name,
    )
