"""
Example: run the mesh repair pipeline from the command line.

Usage (from backend/ with venv active):
    python examples/repair_pipeline_example.py input.stl output.stl --strength standard
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Allow running without installing as package.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.models.schemas import RepairStrength
from app.services.repair_pipeline import run_repair_pipeline


def main() -> None:
    parser = argparse.ArgumentParser(description="Repair an STL file")
    parser.add_argument("input", type=Path, help="Input .stl path")
    parser.add_argument("output", type=Path, help="Output .stl path")
    parser.add_argument(
        "--strength",
        choices=["minimal", "standard", "aggressive"],
        default="standard",
    )
    parser.add_argument("--report", type=Path, help="Optional JSON report path")
    args = parser.parse_args()

    strength = RepairStrength(args.strength)

    def on_progress(p: float, msg: str) -> None:
        print(f"[{p * 100:5.1f}%] {msg}")

    report = run_repair_pipeline(
        args.input,
        args.output,
        strength=strength,
        on_progress=on_progress,
    )

    print("\n--- Summary ---")
    print(f"Vertices: {report.original_stats.vertex_count} -> {report.repaired_stats.vertex_count}")
    print(f"Faces:    {report.original_stats.face_count} -> {report.repaired_stats.face_count}")
    print(f"Watertight: {report.original_stats.watertight} -> {report.repaired_stats.watertight}")

    if args.report:
        args.report.write_text(json.dumps(report.model_dump(), indent=2))
        print(f"Report written to {args.report}")


if __name__ == "__main__":
    main()
