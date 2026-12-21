"""Evaluate another grace period from recorded PRI traces, without rerunning the stream.

grace_period only selects the reference window (blocks gamma/2 .. gamma-1) and when testing starts; the PRI values
themselves do not depend on it. The source runs come from Google Colab. Before deriving, the source run's own alarms
must be reproduced from its trace. Times are those of the source run (same computation).

Usage:
    python3 experiments/derive_grace.py results/runs/sweep_1000_g20_tree_a0.05 \
        experiments/configs/sweep_1000_g20_tree_a0.05.yaml experiments/configs/sweep_1000_g40_tree_a0.05.yaml \
        --out results/runs/sweep_1000_g40_tree_a0.05
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import re
import sys
from pathlib import Path

import numpy as np

from config import config_hash, load_config, params_hash

CONST = 3.0  # RaceP default, not changed by any config


def alarms_from_trace(trace: list[float | None], grace: int, block_size: int, const: float = CONST) -> list[int]:
    """Same rule as RaceP for an increasing measure: metric > mean + const * std of the reference window."""
    window = trace[grace // 2:grace]
    limit = np.mean(window) + const * np.std(window)
    return [i * block_size for i in range(grace, len(trace)) if trace[i] > limit]


def score(alarms: list[int], drifts: list[int], duration: int, chunk: int) -> tuple[int, int, int]:
    """TP/FN/FP with the matching rule of scripts/experiment-detect-drift.py."""
    def hit(a: int, d: int) -> bool:
        return a - 1.5 * chunk <= d <= a + duration + 1.5 * chunk

    tp = sum(any(hit(a, d) for a in alarms) for d in drifts)
    return tp, len(drifts) - tp, sum(not any(hit(a, d) for d in drifts) for a in alarms)


def derive(src_dir: Path, src_config: Path, dst_config: Path, out_dir: Path) -> int:
    src, dst = load_config(src_config), load_config(dst_config)
    same = {"name": "", "deviations": (), "grace_period": 0}
    if dataclasses.replace(src, **same) != dataclasses.replace(dst, **same):
        raise ValueError(f"{src.name} and {dst.name} differ in more than grace_period")
    n = 0
    for path in sorted(Path(src_dir).glob("*.json")):
        run = json.loads(path.read_text(encoding="utf-8"))
        if run["config_hash"] != config_hash(src):
            raise ValueError(f"{path.name}: not a run of {src.name}")
        trace = run["metric_trace"]
        if alarms_from_trace(trace, src.grace_period, src.chunk_size) != run["alarms"]:
            raise ValueError(f"{path.name}: the trace does not reproduce the recorded alarms")
        alarms = alarms_from_trace(trace, dst.grace_period, dst.chunk_size)
        duration = int(re.search(r"\d+$", run["stream"]).group())  # the stream name ends with the drift duration
        tp, fn, fp = score(alarms, run["drift_positions"], duration, dst.chunk_size)
        run.update(config=dst.name, config_hash=config_hash(dst), params_hash=params_hash(dst), role=dst.role,
                   pairs_with=dst.pairs_with, derived_from=run["run_id"], run_id=f"{dst.name}__{run['stream']}",
                   alarms=alarms, TP=tp, FN=fn, FP=fp)
        Path(out_dir).mkdir(parents=True, exist_ok=True)
        (Path(out_dir) / f"{run['run_id']}.json").write_text(json.dumps(run, indent=2, ensure_ascii=False), encoding="utf-8")
        n += 1
    return n


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("src_dir")
    p.add_argument("src_config")
    p.add_argument("dst_config")
    p.add_argument("--out", required=True)
    a = p.parse_args(argv)
    print(f"derived {derive(Path(a.src_dir), Path(a.src_config), Path(a.dst_config), Path(a.out))} runs into {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
