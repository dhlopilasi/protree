"""Run one or more YAML configs (each one results-table column group) stream by stream.

Configs given together share one ARF learning pass per stream, which is ~95 % of the runtime.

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
import hashlib
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from config import arf_kwargs, config_hash, load_config, params_hash
from registry import append_run
from replicate_racep import Setting, provenance, run_many
from streams import ALL_STREAMS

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


def checkpoint_file(out: Path, stream: str, configs: list[ConfigRun]) -> Path:
    """One mid-stream checkpoint per stream and set of configs run together (parallel sessions never share one)."""
    tag = hashlib.sha256(",".join(sorted(c.c_hash for c in configs)).encode()).hexdigest()[:12]
    path = out / "_checkpoints" / f"{stream}__{tag}.pkl"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


EXIT_TIME_UP = 3  # stopped for time: rerun (in a new session) to resume; queues should stop, not fail
DEFAULT_STREAM_MINUTES = 60.0  # estimate before any stream has finished (all configs together, on Colab)


class ConfigRun:
    """One config's output folder: which streams are finished, and how to store one."""

    def __init__(self, path: str, out: Path, streams: list[str] | None) -> None:
        self.cfg = load_config(path)
        self.c_hash, self.p_hash = config_hash(self.cfg), params_hash(self.cfg)
        self.streams = [s for s in self.cfg.streams if not streams or s in streams]
        self.out, self.base = out, out / self.cfg.name
        (self.base / "runs").mkdir(parents=True, exist_ok=True)

    def file(self, stream: str) -> Path:
        return self.base / "runs" / f"{self.cfg.name}__{stream}.json"

    def load(self, stream: str) -> dict | None:
        """The finished run, or None. Finished = the JSON parses and was produced by this exact config (a
        partial write from a Colab disconnect, or a run of an edited config, is redone)."""
        try:
            run = json.loads(self.file(stream).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        return run if run.get("config_hash") == self.c_hash else None

    def finished(self) -> list[dict]:
        return [run for s in self.streams if (run := self.load(s))]

    def write_status(self, current: str | None) -> None:
        done = [s for s in self.streams if self.load(s)]
        _write_status(self.base / "status.json", self.cfg.name, done, [s for s in self.streams if s not in done], current)

    def setting(self) -> Setting:
        c = self.cfg
        return Setting(c.explainer, c.kw_args, c.chunk_size, c.measure, c.strategy, c.grace_period, c.distance,
                       criticism=c.role == "criticism")  # criticism configs run RaceCP (RACE-P + criticism)

    def store(self, stream: str, result: dict, command: list[str]) -> None:
        run_id = f"{self.cfg.name}__{stream}"
        prov = provenance(ROOT, command)
        result.update(config=self.cfg.name, config_hash=self.c_hash, params_hash=self.p_hash, role=self.cfg.role,
                      pairs_with=self.cfg.pairs_with, run_id=run_id,
                      config_fields=dataclasses.asdict(self.cfg), provenance=prov)
        tmp = self.file(stream).with_suffix(".json.tmp")
        tmp.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, self.file(stream))  # atomic: never leaves a half-written JSON behind
        append_run(self.base / "registry.csv", {
            "run_id": run_id, "config": self.cfg.name, "config_hash": self.c_hash, "params_hash": self.p_hash,
            "commit": prov["commit"], "environment": prov["environment"],
            "library_versions": json.dumps(prov["library_versions"], sort_keys=True),
            "stream": stream, "results_path": str(self.file(stream).relative_to(self.out)), "status": "done",
        })
        print(f"  {self.cfg.name}: TP={result['TP']} FN={result['FN']} FP={result['FP']} "
              f"time={result['time_total_s']:.0f}s", flush=True)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--config", required=True, nargs="+")
    p.add_argument("--out", required=True)
    p.add_argument("--streams", nargs="+", default=None,
                   help="Only these streams (default: all in the config); lets parallel sessions split the work.")
    p.add_argument("--max_minutes", type=float, default=None,
                   help="Stop cleanly after this many minutes (Colab time limits); rerun to resume.")
    p.add_argument("--deadline", type=float, default=None,
                   help="Unix time by which to stop: a stream is not started unless the longest finished "
                        "stream (default %.0f min) still fits." % DEFAULT_STREAM_MINUTES)
    args = p.parse_args(argv)
    if unknown := sorted(set(args.streams or ()) - set(ALL_STREAMS)):
        p.error(f"unknown stream(s) {unknown}; allowed: {ALL_STREAMS}")

    configs = [ConfigRun(path, Path(args.out), args.streams) for path in args.config]
    if len({c.cfg.n_trees for c in configs}) != 1:
        p.error("configs that run together must have the same n_trees (they share the ARF)")
    if len({json.dumps(arf_kwargs(c.cfg), sort_keys=True) for c in configs}) != 1:
        p.error("configs that run together must have the same ARF size limit (they share the ARF)")
    if len({c.cfg.seed for c in configs}) != 1:
        p.error("configs that run together must have the same seed (they share the stream and the ARF)")
    command = sys.argv if argv is None else ["run_all.py", *argv]
    started = time.monotonic()
    for c in configs:
        print(f"config {c.cfg.name} ({c.c_hash}) -> {c.base}", flush=True)

    def estimate_s() -> float:
        times = [run.get("time_wall_s") or run.get("time_total_s") or 0 for c in configs for run in c.finished()]
        return max(times) if times else DEFAULT_STREAM_MINUTES * 60

    time_up = False
    for stream in dict.fromkeys(s for c in configs for s in c.streams):
        pending = [c for c in configs if stream in c.streams and not c.load(stream)]
        if not pending:
            print(f"skip (done): {stream}", flush=True)
            continue
        if args.max_minutes and (time.monotonic() - started) / 60 > args.max_minutes:
            print("time budget reached; rerun the same command to resume", flush=True)
            time_up = True
            break
        if args.deadline is not None and time.time() + estimate_s() > args.deadline:
            print(f"deadline: {stream} (~{estimate_s() / 60:.0f} min) would overrun; "
                  "rerun in a new session to resume", flush=True)
            time_up = True
            break
        for c in pending:
            c.write_status(stream)
        print(f"running: {stream} with {len(pending)} config(s) ...", flush=True)
        results = run_many(stream, [c.setting() for c in pending], pending[0].cfg.n_trees, pending[0].cfg.seed,
                           checkpoint=checkpoint_file(Path(args.out), stream, pending),
                           should_stop=lambda: args.deadline is not None and time.time() > args.deadline,
                           arf_kwargs=arf_kwargs(pending[0].cfg))
        if results is None:  # stopped mid-stream at the deadline; the checkpoint resumes it next session
            print(f"deadline: {stream} saved to its checkpoint; rerun in a new session to resume", flush=True)
            time_up = True
            break
        for c, result in zip(pending, results):
            c.store(stream, result, command)

    for c in configs:
        runs = c.finished()
        write_summary(c.base, runs)
        c.write_status(None)
        print(f"{len(runs)}/{len(c.streams)} streams done for {c.cfg.name}", flush=True)
    return EXIT_TIME_UP if time_up else 0


if __name__ == "__main__":
    sys.exit(main())
