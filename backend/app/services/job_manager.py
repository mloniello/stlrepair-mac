"""In-memory job tracking for long-running repair operations."""

from __future__ import annotations

import threading
import uuid
from dataclasses import dataclass, field
from typing import Any

from app.models.schemas import ProgressResponse, RepairReport, RepairStrength


@dataclass
class JobState:
    job_id: str
    status: str = "pending"
    progress: float = 0.0
    message: str = ""
    report: RepairReport | None = None
    error: str | None = None


class JobManager:
    """Thread-safe store for repair job progress."""

    def __init__(self) -> None:
        self._jobs: dict[str, JobState] = {}
        self._lock = threading.Lock()

    def create(self) -> str:
        job_id = str(uuid.uuid4())
        with self._lock:
            self._jobs[job_id] = JobState(job_id=job_id)
        return job_id

    def update(self, job_id: str, progress: float, message: str) -> None:
        with self._lock:
            if job_id in self._jobs:
                self._jobs[job_id].status = "running"
                self._jobs[job_id].progress = progress
                self._jobs[job_id].message = message

    def complete(self, job_id: str, report: RepairReport) -> None:
        with self._lock:
            if job_id in self._jobs:
                self._jobs[job_id].status = "completed"
                self._jobs[job_id].progress = 1.0
                self._jobs[job_id].message = "Done"
                self._jobs[job_id].report = report

    def fail(self, job_id: str, error: str) -> None:
        with self._lock:
            if job_id in self._jobs:
                self._jobs[job_id].status = "failed"
                self._jobs[job_id].error = error
                self._jobs[job_id].message = error

    def get(self, job_id: str) -> JobState | None:
        with self._lock:
            return self._jobs.get(job_id)

    def to_response(self, job_id: str) -> ProgressResponse | None:
        state = self.get(job_id)
        if not state:
            return None
        return ProgressResponse(
            job_id=state.job_id,
            status=state.status,
            progress=state.progress,
            message=state.message,
            report=state.report,
            error=state.error,
        )


job_manager = JobManager()
