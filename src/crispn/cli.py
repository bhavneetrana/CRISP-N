"""Console entry points declared in pyproject.toml."""
from __future__ import annotations

import runpy
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"


def _run(name: str) -> int:
    target = SCRIPTS / name
    if not target.exists():
        sys.stderr.write(
            f"{name} not found at {target}.\n"
            "The console scripts expect the repository layout; run the file in "
            "scripts/ directly from a source checkout.\n")
        return 1
    runpy.run_path(str(target), run_name="__main__")
    return 0


def train_main() -> int:
    return _run("train.py")


def pipeline_main() -> int:
    return _run("run_pipeline.py")
