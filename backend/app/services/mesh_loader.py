"""Safe STL loading with validation and error handling."""

from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
import trimesh

logger = logging.getLogger(__name__)


class MeshLoadError(Exception):
    """Raised when an STL cannot be parsed or is empty."""


def load_stl_safe(path: Path) -> trimesh.Trimesh:
    """
    Load an STL file via trimesh with guards against malformed input.

    Returns a single Trimesh instance (Scene contents are merged).
    """
    if not path.exists():
        raise MeshLoadError(f"File not found: {path}")

    if path.stat().st_size == 0:
        raise MeshLoadError("File is empty")

    try:
        loaded = trimesh.load(str(path), force="mesh", process=False)
    except Exception as exc:
        logger.exception("trimesh.load failed for %s", path)
        raise MeshLoadError(f"Failed to parse STL: {exc}") from exc

    if loaded is None:
        raise MeshLoadError("Loader returned no geometry")

    # Scene with multiple bodies — concatenate into one mesh for repair.
    if isinstance(loaded, trimesh.Scene):
        if not loaded.geometry:
            raise MeshLoadError("Scene contains no geometry")
        meshes = [g for g in loaded.geometry.values() if isinstance(g, trimesh.Trimesh)]
        if not meshes:
            raise MeshLoadError("Scene has no triangle meshes")
        if len(meshes) == 1:
            mesh = meshes[0]
        else:
            mesh = trimesh.util.concatenate(meshes)
    elif isinstance(loaded, trimesh.Trimesh):
        mesh = loaded
    else:
        raise MeshLoadError(f"Unsupported geometry type: {type(loaded)}")

    if mesh.vertices is None or len(mesh.vertices) == 0:
        raise MeshLoadError("Mesh has no vertices")

    if mesh.faces is None or len(mesh.faces) == 0:
        raise MeshLoadError("Mesh has no faces")

    # Reject NaN/Inf coordinates that crash downstream libraries.
    verts = np.asarray(mesh.vertices, dtype=np.float64)
    if not np.isfinite(verts).all():
        raise MeshLoadError("Mesh contains non-finite vertex coordinates")

    mesh.vertices = verts
    mesh.faces = np.asarray(mesh.faces, dtype=np.int64)
    return mesh


def export_stl(mesh: trimesh.Trimesh, path: Path) -> None:
    """Write mesh to binary STL."""
    path.parent.mkdir(parents=True, exist_ok=True)
    mesh.export(str(path), file_type="stl")
