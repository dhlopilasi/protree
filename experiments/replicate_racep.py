"""Replicate RACE-P synthetic experiments with the same logic as scripts/experiment-detect-drift.py.

Experimental environment: Google Colab (Python 3.13, current numpy). The numpy compatibility fix
(np.in1d -> np.isin in protree/explainers/tree_distance.py) is needed there and is equivalent for 1-D input.

Differences from the original script (deliberate, documented):
  * Adds wall-clock timing per block (learning, prototype selection + detection) and summary timing.
  * Records the metric value and the number of prototypes per block (outside the timed sections).
  * Writes a CSV row per run with paper-style columns (TP/FN/FP) plus timing and derived metrics.
  * Does NOT change any algorithmic parameter by default. Parameters that the original script does not
    forward (e.g. --distance) are reproduced as the original actually behaves (distance="original"),
    and recorded in the output; distance "l2"/"tree" are explicit hypothesis tests.

Usage (from the repository root):
    python experiments/replicate_racep.py --stream mixed1 --block_size 1000 --explainer APete \
        --kw_args alpha=0.05 --out results/racep_mixed1_chunk1000.json

Run the original script on the same stream to check equivalence:
    python scripts/experiment-detect-drift.py mixed1 APete -t 100 -kw alpha=0.05 -bs 1000
"""
from __future__ import annotations

import argparse
import dataclasses
import gc
import importlib.metadata
import json
import math
import os
import pickle
import platform
import random
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from river import forest

from config import parse_kw_args
from protree.data.named_stream import NamedStreamGeneratorFactory
from protree.detectors import RaceCP, RaceP
from protree.explainers import Explainer
from protree.meta import RANDOM_SEED

N_SAMPLES = 100_000  # same as the original script: while i * block_size < 100000


def make_stream(stream: str, seed: int, insects_path: Path | None = None):
    """A paper stream from its generator, or a real stream outside the paper (INSECTS, read from its CSV)."""
    import insects
    if stream == insects.NAME:
        return insects.InsectsStream(insects_path)
    return NamedStreamGeneratorFactory.create(name=stream, seed=seed)


def track_samples(stream_len: int | None, block_size: int) -> int:
    """Samples a detector reads: N_SAMPLES for the endless generators (the last block may run past it, as in
    the original loop); for a finite stream, its whole blocks only, so a partial last block is never awaited."""
    if stream_len is None:
        return N_SAMPLES
    return (stream_len // block_size) * block_size


_parse_kw = parse_kw_args  # same parsing as scripts/experiment-detect-drift.py


def _git_info(root: Path) -> dict:
    def run(*cmd):
        return subprocess.check_output(cmd, cwd=root, text=True).strip()

    try:
        commit = run("git", "rev-parse", "HEAD")
        dirty = bool(run("git", "status", "--porcelain", "--", "protree"))
    except Exception:  # noqa: BLE001
        commit, dirty = "unknown", None
    return {"commit": commit, "uncommitted_changes_in_protree": dirty}


def code_version(root: Path) -> str:
    """Identity of the code that produces results: git tree of protree/ + blob of this runner.

    Unlike the commit, it does not change when only docs/configs are committed, so a group resumed
    on Colab after such a commit still counts as one code version."""
    try:
        tree, blob = subprocess.check_output(
            ["git", "rev-parse", "HEAD:protree", "HEAD:experiments/replicate_racep.py"], cwd=root, text=True).split()
        dirty = bool(subprocess.check_output(
            ["git", "status", "--porcelain", "--", "protree", "experiments/replicate_racep.py"], cwd=root, text=True).strip())
    except Exception:  # noqa: BLE001
        return "unknown"
    return f"protree={tree[:12]};runner={blob[:12]}" + (";uncommitted" if dirty else "")


def provenance(root: Path, argv: list[str]) -> dict:
    return {
        **_git_info(root),
        "code_version": code_version(root),
        "environment": environment(),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "library_versions": library_versions(),
        "command": argv,
    }


def library_versions() -> dict[str, str]:
    out = {}
    for pkg in ("numpy", "pandas", "river", "scikit-learn"):
        try:
            out[pkg] = importlib.metadata.version(pkg)
        except importlib.metadata.PackageNotFoundError:
            out[pkg] = "not installed"
    return out


def environment() -> str:
    return "Google Colab" if Path("/content").exists() else "local"


def build_detector(model, explainer_name: str, kw: dict, measure: str, strategy: str,
                   grace_period: int, distance: str, criticism: bool = False) -> RaceP:
    """RaceP as the paper script builds it.

    distance="original" reproduces the script exactly: --distance is NOT forwarded, so RaceP keeps
    its default (l2). "l2"/"tree" pass the value explicitly (hypothesis tests, see docs/decisions.md).
    grace_period (γ): code default 20; Fig. 4 of the paper shows γ=40 chunks.
    criticism=True builds RaceCP: the same RACE-P plus MMD-critic criticisms and their traces (thesis variant).
    """
    kwargs = dict(model=model, prototype_selector=Explainer[explainer_name].value,
                  prototype_selector_kwargs=kw, measure=measure, strategy=strategy,
                  grace_period=grace_period)
    if distance != "original":
        kwargs["distance"] = distance
    return (RaceCP if criticism else RaceP)(**kwargs)


@dataclass(frozen=True)
class Setting:
    """One detector configuration. Several settings can share one ARF learning pass (run_many)."""
    explainer: str
    kw_args: str
    block_size: int
    measure: str
    strategy: str
    grace_period: int = 20
    distance: str = "original"
    criticism: bool = False


class _Track:
    """One detector fed from the shared stream: its current block, outputs and own timings."""

    def __init__(self, setting: Setting, model, n_samples: int = N_SAMPLES) -> None:
        self.s = setting
        self.n_samples = n_samples
        self.detector = build_detector(model, setting.explainer, _parse_kw(setting.kw_args), setting.measure,
                                       setting.strategy, setting.grace_period, setting.distance, setting.criticism)
        self.block: list = []
        self.block_learn_s = 0.0
        self.alarms: list[int] = []
        self.timings: list[dict] = []
        self.metric_trace: list[float | None] = []  # PRI per block: thresholds (grace_period, const) can be re-applied
        self.n_prototypes_trace: list[int] = []
        self.criticism_trace: list[float | None] = []  # RaceCP only: side measures and explanations per block
        self.criticism5_trace: list[float | None] = []
        self.mmd_trace: list[float | None] = []
        self.criticisms: list[dict[str, list[int]]] = []
        self.change_criticisms: list[dict[str, list[int]]] = []

    @property
    def done(self) -> bool:
        return len(self.timings) * self.s.block_size >= self.n_samples  # original loop: while i * block_size < 100000

    def feed(self, samples: list, learn_s: float) -> None:
        self.block.extend(samples)
        self.block_learn_s += learn_s
        if len(self.block) < self.s.block_size:
            return
        x_block, y_block = zip(*self.block)
        t0 = time.perf_counter()
        self.detector.update(x_block, y_block)
        detect_s = time.perf_counter() - t0
        i = len(self.timings)
        self.timings.append({"block": i, "learn_s": self.block_learn_s, "detect_s": detect_s})
        if self.s.criticism:
            d = self.detector
            self.timings[-1]["parts"] = dict(d.part_timings)
            self.criticism_trace.append(d.criticism_value)
            self.criticism5_trace.append(d.criticism5_value)
            self.mmd_trace.append(d.mmd_value)
            self.criticisms.append({str(k): v for k, v in d.criticisms.items()})
            self.change_criticisms.append({str(k): v for k, v in d.change_criticisms.items()})
        value = self.detector.metric_value
        self.metric_trace.append(None if value is None else float(value))
        self.n_prototypes_trace.append(sum(len(p) for p in self.detector.prototypes[1].values()))
        if self.detector.drift_detected:
            self.alarms.append(i * self.s.block_size)
        self.block, self.block_learn_s = [], 0.0


def build_arf(n_trees: int, seed: int, arf_kwargs: dict | None = None) -> forest.ARFClassifier:
    """The ARF of scripts/experiment-detect-drift.py (seed: the paper's 42 unless a config sets it); arf_kwargs
    (max_size, memory_estimate_period) only where a config sets them (INSECTS)."""
    return forest.ARFClassifier(seed=seed, n_models=n_trees, leaf_prediction="nba", grace_period=20, delta=0.1,
                                **(arf_kwargs or {}))


def _save_checkpoint(path: Path, state: dict) -> None:
    gc.collect()
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "wb") as fh:
        pickle.dump(state, fh, protocol=pickle.HIGHEST_PROTOCOL)
    os.replace(tmp, path)  # atomic: a disconnect mid-write leaves the previous checkpoint


def _load_checkpoint(path: Path | None, key: dict) -> dict | None:
    if path is None or not path.exists():
        return None
    try:
        with open(path, "rb") as fh:
            state = pickle.load(fh)
    except Exception:  # noqa: BLE001 - unreadable checkpoint: start the stream again
        return None
    return state if state.get("key") == key else None


def run_many(stream: str, settings: list[Setting], n_trees: int, seed: int = RANDOM_SEED,
             insects_path: Path | None = None, checkpoint: Path | None = None,
             checkpoint_every_s: float = 1800.0, should_stop=None,
             arf_kwargs: dict | None = None) -> list[dict] | None:
    """Run every setting on one stream with a single ARF learning pass.

    The detectors only read the model (RaceP leaves it unchanged), so each one gets exactly what it would get
    alone; tests/test_shared_learning.py checks this. Learning time is measured once and counted in full for
    every setting; detection time is measured per setting.

    checkpoint: a file where the state (ARF, detectors, stream position, RNG states) is saved every
    checkpoint_every_s seconds, so a stream longer than a Colab session (INSECTS) resumes where it stopped; a
    resumed run equals an uninterrupted one (tests/test_stream_checkpoint.py). should_stop() is asked after each
    step; when it returns True the state is saved and None is returned (rerun to resume)."""
    key = {"stream": stream, "settings": [dataclasses.asdict(s) for s in settings], "n_trees": n_trees, "seed": seed,
           "arf_kwargs": arf_kwargs}
    ds = make_stream(stream, seed, insects_path)
    stream_len = len(ds) if hasattr(ds, "__len__") else None
    state = _load_checkpoint(checkpoint, key)
    if state is None:
        model = build_arf(n_trees, seed, arf_kwargs)
        state = {"key": key, "model": model, "consumed": 0, "wall_s": 0.0, "resumed": 0,
                 "tracks": [_Track(s, model, track_samples(stream_len, s.block_size)) for s in settings]}
    else:
        ds.take(state["consumed"])  # same samples again (generators are deterministic); then the saved RNG states
        np.random.set_state(state["np_random"])
        random.setstate(state["py_random"])
        state["resumed"] += 1
    model, tracks = state["model"], state["tracks"]
    step = math.gcd(*(s.block_size for s in settings))

    t_wall = last_save = time.perf_counter()
    wall_before = state["wall_s"]

    def save() -> None:
        state.update(wall_s=wall_before + time.perf_counter() - t_wall, np_random=np.random.get_state(),
                     py_random=random.getstate())
        _save_checkpoint(checkpoint, state)

    while active := [t for t in tracks if not t.done]:
        samples = ds.take(step)
        state["consumed"] += len(samples)
        t0 = time.perf_counter()
        for x, y in samples:
            model.learn_one(x, y)
        learn_s = time.perf_counter() - t0
        for track in active:
            track.feed(samples, learn_s)
        gc.collect()
        if checkpoint is not None and should_stop is not None and should_stop():
            save()
            return None
        if checkpoint is not None and time.perf_counter() - last_save >= checkpoint_every_s:
            save()
            last_save = time.perf_counter()
    wall_s = wall_before + time.perf_counter() - t_wall
    if checkpoint is not None and checkpoint.exists():
        checkpoint.unlink()
    results = [_result(stream, ds, t, n_trees, wall_s, len(settings), seed) for t in tracks]
    for r in results:
        r["resumed_from_checkpoint"] = state["resumed"]
        r["arf_kwargs"] = arf_kwargs
    return results


def _result(stream: str, ds, track: _Track, n_trees: int, wall_s: float, n_sharing: int, seed: int) -> dict:
    s, drift_alarms = track.s, track.alarms
    # Matching rule copied from scripts/experiment-detect-drift.py:
    # alarm d_hat matches drift dp if (d_hat - 1.5*C) <= dp <= (d_hat + D + 1.5*C)
    C, D = s.block_size, ds.drift_duration

    def matches(d_hat: int, dp: int) -> bool:
        return (d_hat - 1.5 * C) <= dp <= (d_hat + D + 1.5 * C)

    drift_positions = list(ds.drift_position)
    tp = sum(any(matches(d_hat, dp) for d_hat in drift_alarms) for dp in drift_positions)
    fn = sum(not any(matches(d_hat, dp) for d_hat in drift_alarms) for dp in drift_positions)
    fp = sum(not any(matches(d_hat, dp) for dp in drift_positions) for d_hat in drift_alarms)

    learn_s = sum(b["learn_s"] for b in track.timings)
    detect_s = sum(b["detect_s"] for b in track.timings)
    n_blocks = len(track.timings)

    # Detection delay: for each matched drift, first alarm inside its window minus drift start.
    delays = []
    for dp in drift_positions:
        hits = [d_hat for d_hat in drift_alarms if matches(d_hat, dp)]
        if hits:
            delays.append(min(hits) - dp)

    return {
        "stream": stream,
        "explainer": s.explainer,
        "explainer_kwargs": _parse_kw(s.kw_args),
        "block_size": s.block_size,
        "n_trees": n_trees,
        "racep_grace_period": s.grace_period,
        "measure": s.measure,
        "strategy": s.strategy,
        "distance_setting": s.distance,
        "distance_effective": track.detector.distance,
        "random_seed": seed,
        "n_samples": track.n_samples,
        "drift_positions": drift_positions,
        "drift_duration": D,
        "alarms": drift_alarms,
        "TP": tp,
        "FN": fn,
        "FP": fp,
        "precision": tp / (tp + fp) if (tp + fp) else None,
        "recall": tp / (tp + fn) if (tp + fn) else None,
        "mean_detection_delay_samples": (sum(delays) / len(delays)) if delays else None,
        "n_blocks": n_blocks,
        "time_total_s": learn_s + detect_s,
        "time_learn_s": learn_s,
        "time_detect_s": detect_s,
        "time_detect_per_block_s": detect_s / n_blocks if n_blocks else None,
        "time_wall_s": wall_s,
        "n_settings_sharing_learning": n_sharing,
        "metric_trace": track.metric_trace,
        "n_prototypes_trace": track.n_prototypes_trace,
        "block_timings": track.timings,
        **({"criticism_trace": track.criticism_trace, "criticism5_trace": track.criticism5_trace, "mmd_trace": track.mmd_trace, "criticisms": track.criticisms,
            "change_criticisms": track.change_criticisms}
           if s.criticism else {}),
    }


def run_experiment(stream: str, explainer_name: str, kw_args: str, block_size: int, n_trees: int,
                   measure: str, strategy: str, grace_period: int = 20, distance: str = "original") -> dict:
    """One setting on its own (a run_many pass with a single detector)."""
    return run_many(stream, [Setting(explainer_name, kw_args, block_size, measure, strategy, grace_period, distance)],
                    n_trees)[0]


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--stream", required=True)
    p.add_argument("--explainer", default="APete")
    p.add_argument("--kw_args", default="alpha=0.05")
    p.add_argument("--block_size", type=int, default=1000)
    p.add_argument("--n_trees", type=int, default=100)
    p.add_argument("--measure", default="prototype_reassignment_impact")
    p.add_argument("--strategy", default="total")
    p.add_argument("--grace_period", type=int, default=20)
    p.add_argument("--distance", default="original", choices=["original", "l2", "tree"])
    p.add_argument("--out", required=True)
    args = p.parse_args()

    root = Path(__file__).resolve().parents[1]
    result = run_experiment(args.stream, args.explainer, args.kw_args, args.block_size, args.n_trees,
                            args.measure, args.strategy, grace_period=args.grace_period,
                            distance=args.distance)
    result["provenance"] = provenance(root, sys.argv)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"{args.stream} chunk={args.block_size} TP={result['TP']} FN={result['FN']} FP={result['FP']} "
          f"time_total={result['time_total_s']:.1f}s -> {out}")


if __name__ == "__main__":
    main()
