"""Run one YAML config (one results-table column group) stream by stream.

Experimental environment: Google Colab. Writes, under ``--out`` (a Drive folder on Colab):
  <out>/<config name>/runs/<config name>__<stream>.json   one JSON per stream
  <out>/<config name>/status.json                         progress, rewritten before/after each stream
  <out>/<config name>/registry.csv                        one row per finished run (per config, so
                                                          parallel Colab sessions never share a file)
Resumable: a stream whose JSON already exists is skipped, so a disconnected Colab session
is resumed by running the same command again. Tables are built by make_table.py (the analyst).

Usage (repository root):
    python -u experiments/run_all.py --config experiments/configs/repro_apete_1000_g40.yaml \
        --out /content/drive/MyDrive/racep_replication
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from config import config_hash, load_config, params_hash
from registry import append_run
from replicate_racep import provenance, run_experiment

ROOT = Path(__file__).resolve().parents[1]


def _write_status(path: Path, name: str, done: list[str], remaining: list[str], current: str | None) -> None:
    status = {"config": name, "done": done, "remaining": remaining, "current": current,
              "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    path.write_text(json.dumps(status, indent=2, ensure_ascii=False), encoding="utf-8")


SUMMARY_RUN_FIELDS = ["stream", "run_id", "TP", "FN", "FP", "time_total_s", "time_learn_s", "time_detect_s",
                      "alarms", "drift_positions", "metric_trace", "n_prototypes_trace"]


def write_summary(base: Path, runs: list[dict]) -> None:
    """Compact <config>/summary.json (no per-block timings, shared provenance once) so the analyst can
    read a whole group through the Drive connector in one small file; import with import_summary.py."""
    if not runs:
        return
    first = runs[0]
    common = {k: v for k, v in first["provenance"].items() if k != "command"}
    summary = {k: first[k] for k in ("config", "config_hash", "params_hash", "role", "pairs_with")}
    summary["provenance"] = common
    summary["runs"] = []
    for r in runs:
        row = {k: r.get(k) for k in SUMMARY_RUN_FIELDS}
        own = {k: v for k, v in r["provenance"].items() if k != "command"}
        if own != common:
            row["provenance"] = own
        summary["runs"].append(row)
    tmp = base / "summary.json.tmp"
    tmp.write_text(json.dumps(summary, indent=1, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, base / "summary.json")


EXIT_TIME_UP = 3  # stopped for time: rerun (in a new session) to resume; queues should stop, not fail
DEFAULT_STREAM_MINUTES = 45.0  # estimate before any stream of the config has finished (river 0.22.0 learns ~13x slower than 0.27)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--config", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--max_minutes", type=float, default=None,
                   help="Stop cleanly after this many minutes (Colab time limits); rerun to resume.")
    p.add_argument("--deadline", type=float, default=None,
                   help="Unix time by which to stop: a stream is not started unless the longest finished "
                        "stream of this config (default %.0f min) still fits. Shared by a whole queue." %
                        DEFAULT_STREAM_MINUTES)
    args = p.parse_args(argv)

    cfg = load_config(args.config)
    c_hash, p_hash = config_hash(cfg), params_hash(cfg)
    out = Path(args.out)
    base = out / cfg.name
    runs_dir = base / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)
    status_path = base / "status.json"
    started = time.monotonic()
    print(f"config {cfg.name} ({c_hash}) -> {base}", flush=True)

    def run_file(stream: str) -> Path:
        return runs_dir / f"{cfg.name}__{stream}.json"

    def is_done(stream: str) -> bool:
        """Finished = the JSON parses and was produced by this exact config (a partial write from a
        Colab disconnect, or a run of an edited config, is redone)."""
        try:
            return json.loads(run_file(stream).read_text(encoding="utf-8")).get("config_hash") == c_hash
        except (OSError, ValueError):
            return False

    def estimate_s(done: list[str]) -> float:
        times = [json.loads(run_file(s).read_text(encoding="utf-8")).get("time_total_s") or 0 for s in done]
        return max(times) if times else DEFAULT_STREAM_MINUTES * 60

    time_up = False
    for stream in cfg.streams:
        done = [s for s in cfg.streams if is_done(s)]
        remaining = [s for s in cfg.streams if s not in done]
        if stream in done:
            print(f"skip (done): {stream}", flush=True)
            continue
        if args.max_minutes and (time.monotonic() - started) / 60 > args.max_minutes:
            print("time budget reached; rerun the same command to resume", flush=True)
            time_up = True
            break
        if args.deadline is not None and time.time() + estimate_s(done) > args.deadline:
            print(f"deadline: {stream} (~{estimate_s(done) / 60:.0f} min) would overrun; "
                  "rerun in a new session to resume", flush=True)
            time_up = True
            break

        _write_status(status_path, cfg.name, done, remaining, stream)
        print(f"running: {cfg.name} {stream} ...", flush=True)
        result = run_experiment(stream, cfg.explainer, cfg.kw_args, cfg.chunk_size, cfg.n_trees,
                                cfg.measure, cfg.strategy, grace_period=cfg.grace_period,
                                distance=cfg.distance)
        run_id = f"{cfg.name}__{stream}"
        prov = provenance(ROOT, sys.argv if argv is None else ["run_all.py", *argv])
        result.update(config=cfg.name, config_hash=c_hash, params_hash=p_hash, role=cfg.role,
                      pairs_with=cfg.pairs_with, run_id=run_id,
                      config_fields=dataclasses.asdict(cfg), provenance=prov)
        tmp = run_file(stream).with_suffix(".json.tmp")
        tmp.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, run_file(stream))  # atomic: never leaves a half-written JSON behind
        append_run(base / "registry.csv", {
            "run_id": run_id, "config": cfg.name, "config_hash": c_hash, "params_hash": p_hash,
            "commit": prov["commit"], "environment": prov["environment"],
            "library_versions": json.dumps(prov["library_versions"], sort_keys=True),
            "stream": stream, "results_path": str(run_file(stream).relative_to(out)), "status": "done",
        })
        print(f"  TP={result['TP']} FN={result['FN']} FP={result['FP']} "
              f"time={result['time_total_s']:.0f}s", flush=True)

    done = [s for s in cfg.streams if is_done(s)]
    write_summary(base, [json.loads(run_file(s).read_text(encoding="utf-8")) for s in done])
    _write_status(status_path, cfg.name, done, [s for s in cfg.streams if s not in done], None)
    print(f"{len(done)}/{len(cfg.streams)} streams done for {cfg.name}", flush=True)
    return EXIT_TIME_UP if time_up else 0


if __name__ == "__main__":
    sys.exit(main())
