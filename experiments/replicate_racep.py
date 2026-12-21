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
import gc
import importlib.metadata
import json
import platform
import subprocess
import sys
import time
from pathlib import Path

from river import forest

from config import parse_kw_args
from protree.data.named_stream import NamedStreamGeneratorFactory
from protree.detectors import RaceP
from protree.explainers import Explainer
from protree.meta import RANDOM_SEED

N_SAMPLES = 100_000  # same as the original script: while i * block_size < 100000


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
                   grace_period: int, distance: str) -> RaceP:
    """RaceP as the paper script builds it.

    distance="original" reproduces the script exactly: --distance is NOT forwarded, so RaceP keeps
    its default (l2). "l2"/"tree" pass the value explicitly (hypothesis tests, see docs/decisions.md).
    grace_period (γ): code default 20; Fig. 4 of the paper shows γ=40 chunks.
    """
    kwargs = dict(model=model, prototype_selector=Explainer[explainer_name].value,
                  prototype_selector_kwargs=kw, measure=measure, strategy=strategy,
                  grace_period=grace_period)
    if distance != "original":
        kwargs["distance"] = distance
    return RaceP(**kwargs)


def run_experiment(stream: str, explainer_name: str, kw_args: str, block_size: int, n_trees: int,
                   measure: str, strategy: str, grace_period: int = 20, distance: str = "original") -> dict:
    kw = _parse_kw(kw_args)
    ds = NamedStreamGeneratorFactory.create(name=stream)

    # Identical configuration to scripts/experiment-detect-drift.py
    model = forest.ARFClassifier(seed=RANDOM_SEED, n_models=n_trees, leaf_prediction="nba",
                                 grace_period=20, delta=0.1)
    detector = build_detector(model, explainer_name, kw, measure, strategy, grace_period, distance)

    drift_alarms: list[int] = []
    block_timings = []
    metric_trace: list[float | None] = []   # PRI per block: thresholds (grace_period, const) can be re-applied later
    n_prototypes_trace: list[int] = []
    i = 0
    t_total_start = time.perf_counter()

    while i * block_size < N_SAMPLES:
        x_block, y_block = zip(*ds.take(block_size))

        t0 = time.perf_counter()
        for x, y in zip(x_block, y_block):
            model.learn_one(x, y)
        t1 = time.perf_counter()
        detector.update(x_block, y_block)
        t2 = time.perf_counter()

        block_timings.append({"block": i, "learn_s": t1 - t0, "detect_s": t2 - t1})
        metric_trace.append(None if detector.metric_value is None else float(detector.metric_value))
        n_prototypes_trace.append(sum(len(p) for p in detector.prototypes[1].values()))
        if detector.drift_detected:
            drift_alarms.append(i * block_size)
        i += 1
        gc.collect()

    total_s = time.perf_counter() - t_total_start

    # Matching rule copied from scripts/experiment-detect-drift.py:
    # alarm d_hat matches drift dp if (d_hat - 1.5*C) <= dp <= (d_hat + D + 1.5*C)
    C, D = block_size, ds.drift_duration

    def matches(d_hat: int, dp: int) -> bool:
        return (d_hat - 1.5 * C) <= dp <= (d_hat + D + 1.5 * C)

    drift_positions = list(ds.drift_position)
    tp = sum(any(matches(d_hat, dp) for d_hat in drift_alarms) for dp in drift_positions)
    fn = sum(not any(matches(d_hat, dp) for d_hat in drift_alarms) for dp in drift_positions)
    fp = sum(not any(matches(d_hat, dp) for dp in drift_positions) for d_hat in drift_alarms)

    learn_s = sum(b["learn_s"] for b in block_timings)
    detect_s = sum(b["detect_s"] for b in block_timings)
    n_blocks = len(block_timings)

    # Detection delay: for each matched drift, first alarm inside its window minus drift start.
    delays = []
    for dp in drift_positions:
        hits = [d_hat for d_hat in drift_alarms if matches(d_hat, dp)]
        if hits:
            delays.append(min(hits) - dp)

    return {
        "stream": stream,
        "explainer": explainer_name,
        "explainer_kwargs": kw,
        "block_size": block_size,
        "n_trees": n_trees,
        "racep_grace_period": grace_period,
        "measure": measure,
        "strategy": strategy,
        "distance_setting": distance,
        "distance_effective": detector.distance,
        "random_seed": RANDOM_SEED,
        "n_samples": N_SAMPLES,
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
        "time_total_s": total_s,
        "time_learn_s": learn_s,
        "time_detect_s": detect_s,
        "time_detect_per_block_s": detect_s / n_blocks if n_blocks else None,
        "metric_trace": metric_trace,
        "n_prototypes_trace": n_prototypes_trace,
        "block_timings": block_timings,
    }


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
