"""FastAPI application entry point."""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.routes import router
from app.config import settings
from app.paths import static_web_dir

# Logging configured in launcher.py before imports when running as EXE.
logger = logging.getLogger(__name__)

app = FastAPI(
    title="STL Repair",
    description="Mesh repair for 3D printing",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")

_web_dir = static_web_dir()

if _web_dir:
    # API routes take precedence; StaticFiles serves the React SPA (index.html fallback).
    app.mount("/", StaticFiles(directory=str(_web_dir), html=True), name="static")
else:

    @app.get("/")
    def root() -> dict[str, str]:
        return {
            "app": "STL Repair",
            "docs": "/docs",
            "hint": "Build frontend and copy to backend/web for desktop UI",
        }
