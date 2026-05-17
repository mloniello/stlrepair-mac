"""FastAPI routes for upload, repair, export, presets, and batch jobs."""

from __future__ import annotations

import json
import logging
import shutil
import threading
import uuid
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse

from app.config import settings
from app.models.schemas import (
    BatchRepairRequest,
    MeshStats,
    RepairPreset,
    RepairRequest,
    RepairStrength,
    UploadResponse,
)
from app.services.job_manager import job_manager
from app.services.mesh_analyzer import stats_from_path
from app.services.mesh_loader import MeshLoadError, load_stl_safe
from app.services.repair_pipeline import run_repair_pipeline

logger = logging.getLogger(__name__)
router = APIRouter()

# file_id -> path on disk
_file_registry: dict[str, Path] = {}
_repaired_registry: dict[str, Path] = {}


def _upload_dir() -> Path:
    return settings.data_dir / "uploads"


def _repaired_dir() -> Path:
    return settings.data_dir / "repaired"


def _presets_dir() -> Path:
    return settings.data_dir / "presets"


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/upload", response_model=UploadResponse)
async def upload_stl(file: UploadFile = File(...)) -> UploadResponse:
    """Accept an STL upload, validate it, and return mesh statistics."""
    if not file.filename or not file.filename.lower().endswith(".stl"):
        raise HTTPException(status_code=400, detail="Only .stl files are supported")

    file_id = str(uuid.uuid4())
    dest = _upload_dir() / f"{file_id}.stl"

    try:
        size = 0
        with dest.open("wb") as out:
            while chunk := await file.read(1024 * 1024):
                size += len(chunk)
                if size > settings.max_upload_bytes:
                    dest.unlink(missing_ok=True)
                    raise HTTPException(status_code=413, detail="File exceeds maximum size")
                out.write(chunk)

        mesh = load_stl_safe(dest)
        stats = stats_from_path(dest, mesh)
        _file_registry[file_id] = dest

        return UploadResponse(
            file_id=file_id,
            stats=stats,
            mesh_url=f"/api/mesh/{file_id}",
        )
    except MeshLoadError as exc:
        dest.unlink(missing_ok=True)
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except HTTPException:
        raise
    except Exception as exc:
        dest.unlink(missing_ok=True)
        logger.exception("Upload failed")
        raise HTTPException(status_code=500, detail=f"Upload failed: {exc}") from exc


@router.get("/mesh/{mesh_id}")
def get_mesh(mesh_id: str) -> FileResponse:
    """Serve STL for 3D preview (original or repaired)."""
    path = _file_registry.get(mesh_id) or _repaired_registry.get(mesh_id)
    if not path:
        # Try direct path by id filename
        for base in (_upload_dir(), _repaired_dir()):
            candidate = base / f"{mesh_id}.stl"
            if candidate.exists():
                path = candidate
                break
    if not path or not path.exists():
        raise HTTPException(status_code=404, detail="Mesh not found")
    return FileResponse(path, media_type="application/octet-stream", filename=path.name)


@router.get("/stats/{file_id}", response_model=MeshStats)
def get_stats(file_id: str) -> MeshStats:
    path = _file_registry.get(file_id)
    if not path or not path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    try:
        mesh = load_stl_safe(path)
        return stats_from_path(path, mesh)
    except MeshLoadError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/repair")
def start_repair(body: RepairRequest) -> dict[str, str]:
    """Start async repair; poll /repair/{job_id}/progress for status."""
    path = _file_registry.get(body.file_id)
    if not path or not path.exists():
        raise HTTPException(status_code=404, detail="File not found")

    job_id = job_manager.create()
    repaired_id = str(uuid.uuid4())
    output_path = _repaired_dir() / f"{repaired_id}.stl"

    def worker() -> None:
        try:
            def on_progress(p: float, msg: str) -> None:
                job_manager.update(job_id, p, msg)

            report = run_repair_pipeline(
                path,
                output_path,
                strength=body.strength,
                on_progress=on_progress,
            )
            _repaired_registry[repaired_id] = output_path
            # Update URLs in report to use repaired_id
            report.original_mesh_url = f"/api/mesh/{body.file_id}"
            report.repaired_mesh_url = f"/api/mesh/{repaired_id}"
            job_manager.complete(job_id, report)
        except Exception as exc:
            logger.exception("Repair job failed")
            job_manager.fail(job_id, str(exc))

    threading.Thread(target=worker, daemon=True).start()
    return {"job_id": job_id, "repaired_id": repaired_id}


@router.get("/repair/{job_id}/progress")
def repair_progress(job_id: str) -> JSONResponse:
    resp = job_manager.to_response(job_id)
    if not resp:
        raise HTTPException(status_code=404, detail="Job not found")
    return JSONResponse(resp.model_dump())


@router.post("/repair/sync")
def repair_sync(body: RepairRequest) -> JSONResponse:
    """Synchronous repair for smaller files (blocks until done)."""
    path = _file_registry.get(body.file_id)
    if not path:
        raise HTTPException(status_code=404, detail="File not found")
    repaired_id = str(uuid.uuid4())
    output_path = _repaired_dir() / f"{repaired_id}.stl"
    try:
        report = run_repair_pipeline(path, output_path, strength=body.strength)
        _repaired_registry[repaired_id] = output_path
        report.repaired_mesh_url = f"/api/mesh/{repaired_id}"
        return JSONResponse(report.model_dump())
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/export/{repaired_id}")
def export_repaired(repaired_id: str) -> FileResponse:
    path = _repaired_registry.get(repaired_id)
    if not path:
        path = _repaired_dir() / f"{repaired_id}.stl"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Repaired mesh not found")
    return FileResponse(
        path,
        media_type="application/octet-stream",
        filename=f"repaired_{repaired_id[:8]}.stl",
    )


@router.post("/batch/repair")
def batch_repair(body: BatchRepairRequest) -> dict[str, str]:
    """Batch repair multiple files; returns batch job id."""
    batch_job_id = job_manager.create()
    file_ids = body.file_ids

    def worker() -> None:
        reports = []
        total = len(file_ids)
        try:
            for i, fid in enumerate(file_ids):
                path = _file_registry.get(fid)
                if not path:
                    continue
                repaired_id = str(uuid.uuid4())
                output_path = _repaired_dir() / f"{repaired_id}.stl"

                def on_progress(p: float, msg: str, idx=i) -> None:
                    overall = (idx + p) / total
                    job_manager.update(batch_job_id, overall, f"File {idx + 1}/{total}: {msg}")

                report = run_repair_pipeline(
                    path, output_path, strength=body.strength, on_progress=on_progress
                )
                _repaired_registry[repaired_id] = output_path
                report.repaired_mesh_url = f"/api/mesh/{repaired_id}"
                reports.append(report.model_dump())

            # Store combined result in job report field via a wrapper
            from app.models.schemas import RepairLogEntry, RepairReport, MeshStats

            combined = RepairReport(
                job_id=batch_job_id,
                original_stats=MeshStats(),
                repaired_stats=MeshStats(),
                log=[RepairLogEntry(step="batch", status="ok", message=f"Repaired {len(reports)} files")],
                strength=body.strength,
                original_mesh_url="",
                repaired_mesh_url="",
                repaired_filename="",
            )
            job_manager.complete(batch_job_id, combined)
            # Attach batch reports in job message as JSON path — frontend polls progress
            with (_repaired_dir() / f"batch_{batch_job_id}.json").open("w") as f:
                json.dump(reports, f)
        except Exception as exc:
            job_manager.fail(batch_job_id, str(exc))

    threading.Thread(target=worker, daemon=True).start()
    return {"job_id": batch_job_id}


@router.get("/batch/{job_id}/results")
def batch_results(job_id: str) -> JSONResponse:
    path = _repaired_dir() / f"batch_{job_id}.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Batch results not ready")
    return JSONResponse(json.loads(path.read_text()))


# --- Presets ---

@router.get("/presets", response_model=list[RepairPreset])
def list_presets() -> list[RepairPreset]:
    presets: list[RepairPreset] = []
    for p in _presets_dir().glob("*.json"):
        try:
            data = json.loads(p.read_text())
            presets.append(RepairPreset(**data))
        except Exception:
            continue
    return presets


@router.post("/presets", response_model=RepairPreset)
def save_preset(preset: RepairPreset) -> RepairPreset:
    if not preset.id:
        preset.id = str(uuid.uuid4())
    path = _presets_dir() / f"{preset.id}.json"
    path.write_text(preset.model_dump_json(indent=2))
    return preset


@router.delete("/presets/{preset_id}")
def delete_preset(preset_id: str) -> dict[str, str]:
    path = _presets_dir() / f"{preset_id}.json"
    if path.exists():
        path.unlink()
    return {"status": "deleted"}


@router.get("/report/{job_id}")
def download_report(job_id: str) -> JSONResponse:
    """Export repair report JSON for a completed job."""
    resp = job_manager.to_response(job_id)
    if not resp or not resp.report:
        raise HTTPException(status_code=404, detail="Report not found")
    return JSONResponse(resp.report.model_dump())
