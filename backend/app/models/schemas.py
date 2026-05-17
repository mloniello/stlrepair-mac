"""Pydantic models for API request/response contracts."""

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class RepairStrength(str, Enum):
    """How aggressively the repair pipeline modifies the mesh."""

    MINIMAL = "minimal"
    STANDARD = "standard"
    AGGRESSIVE = "aggressive"


class MeshStats(BaseModel):
    """Basic geometry statistics returned after load or repair."""

    vertex_count: int = 0
    face_count: int = 0
    watertight: bool = False
    non_manifold_edges: int = 0
    bounding_dimensions: list[float] = Field(
        default_factory=lambda: [0.0, 0.0, 0.0],
        description="Axis-aligned bounding box size [x, y, z]",
    )
    volume: float | None = None
    surface_area: float | None = None
    file_size_bytes: int = 0
    filename: str = ""


class RepairLogEntry(BaseModel):
    """Single step in the repair pipeline with outcome details."""

    step: str
    status: str  # ok | skipped | warning | error
    message: str
    duration_ms: float = 0.0
    details: dict[str, Any] = Field(default_factory=dict)


class RepairReport(BaseModel):
    """Full repair session result including before/after stats."""

    job_id: str
    original_stats: MeshStats
    repaired_stats: MeshStats
    log: list[RepairLogEntry]
    strength: RepairStrength
    original_mesh_url: str
    repaired_mesh_url: str
    repaired_filename: str


class RepairRequest(BaseModel):
    """Parameters for a single-file repair job."""

    file_id: str
    strength: RepairStrength = RepairStrength.STANDARD


class BatchRepairRequest(BaseModel):
    """Batch repair over multiple uploaded file IDs."""

    file_ids: list[str]
    strength: RepairStrength = RepairStrength.STANDARD


class RepairPreset(BaseModel):
    """Saved user preset for repair strength and optional label."""

    id: str
    name: str
    strength: RepairStrength
    description: str = ""


class UploadResponse(BaseModel):
    """Response after a successful STL upload."""

    file_id: str
    stats: MeshStats
    mesh_url: str


class ProgressResponse(BaseModel):
    """Long-running job progress (repair or batch)."""

    job_id: str
    status: str  # pending | running | completed | failed
    progress: float  # 0.0 – 1.0
    message: str
    report: RepairReport | None = None
    error: str | None = None
