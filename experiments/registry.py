"""Append-only run registry (CSV): one row per finished (config, stream) run.

The registry lives next to the run folders on Drive (Google Colab) and is merged into the
local copy by the analyst. ``run_id`` = ``<config name>__<stream>`` is the primary key.
"""
from __future__ import annotations

import csv
from pathlib import Path

REGISTRY_FIELDS = ["run_id", "config", "config_hash", "params_hash", "commit", "environment",
                   "library_versions", "stream", "results_path", "status"]


def read_registry(path: Path) -> list[dict]:
    path = Path(path)
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def append_run(path: Path, row: dict) -> bool:
    """Append ``row``; returns False (writes nothing) if its run_id is already registered."""
    path = Path(path)
    if any(r["run_id"] == row["run_id"] for r in read_registry(path)):
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    new = not path.exists() or path.stat().st_size == 0
    with path.open("a", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=REGISTRY_FIELDS, extrasaction="ignore")
        if new:
            writer.writeheader()
        writer.writerow({k: row.get(k, "") for k in REGISTRY_FIELDS})
    return True


def merge_registry(src: Path, dst: Path) -> int:
    """Append rows of ``src`` whose run_id is not yet in ``dst``; returns the number added."""
    return sum(append_run(dst, r) for r in read_registry(src))
