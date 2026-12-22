"""Shared fixtures for table tests: synthetic run JSONs (no ARF is ever run locally)."""
import dataclasses
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))

from config import config_hash, load_config, params_hash  # noqa: E402
from streams import N_DRIFTS  # noqa: E402

CFG = ROOT / "experiments" / "configs"
REFERENCE = ROOT / "docs" / "reference" / "paper_table4.csv"

PROVENANCE = {
    "commit": "0123456789abcdef0123456789abcdef01234567",
    "environment": "Google Colab",
    "python": "3.13.0",
    "library_versions": {"numpy": "2.1.0", "pandas": "2.2.2", "river": "0.22.0", "scikit-learn": "1.5.2"},
}


def tmpdir() -> Path:
    return Path(tempfile.mkdtemp())


def write_config(dst_dir: Path, base: str, **changes) -> Path:
    """Copy a shipped YAML config with field changes (e.g. role='criticism', name='crit_1000')."""
    text = (CFG / f"{base}.yaml").read_text(encoding="utf-8")
    for key, value in changes.items():
        lines = [ln for ln in text.splitlines() if ln.startswith(f"{key}:")]
        assert lines, key
        text = text.replace(lines[0], f"{key}: {value}")
    path = dst_dir / f"{changes.get('name', base)}.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def write_run(runs_dir: Path, config_path: Path, stream: str, tp=None, fn=0, fp=0, time_s=100.0,
              alarms=(5000,), drop=(), provenance=None, **extra) -> Path:
    cfg = load_config(config_path)
    tp = N_DRIFTS[stream] - fn if tp is None else tp
    d = {"stream": stream, "TP": tp, "FN": fn, "FP": fp, "time_total_s": time_s, "alarms": list(alarms),
         "config": cfg.name, "config_hash": config_hash(cfg), "params_hash": params_hash(cfg),
         "role": cfg.role, "pairs_with": cfg.pairs_with, "run_id": f"{cfg.name}__{stream}",
         "provenance": dict(PROVENANCE if provenance is None else provenance)}
    # Real run JSONs carry the drifts; by default every drift lies next to the default alarm (5000), so the
    # recorded TP/FN/FP of the defaults hold under both matching rules.
    d.update(drift_positions=[4000 + 500 * k for k in range(N_DRIFTS[stream])], drift_duration=1)
    d.update(extra)
    for key in drop:
        d.pop(key, None)
    runs_dir.mkdir(parents=True, exist_ok=True)
    path = runs_dir / f"{cfg.name}__{stream}.json"
    path.write_text(json.dumps(d), encoding="utf-8")
    return path


def full_runs(config_path: Path, streams=None, **kw) -> Path:
    cfg = load_config(config_path)
    runs = tmpdir() / cfg.name / "runs"
    for s in streams or cfg.streams:
        write_run(runs, config_path, s, **kw)
    return runs


__all__ = ["CFG", "REFERENCE", "PROVENANCE", "tmpdir", "write_config", "write_run", "full_runs",
           "dataclasses"]
