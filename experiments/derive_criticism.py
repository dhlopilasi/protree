"""Derive the RACE-P + criticism variants (and the baseline) from one RaceCP run, without rerunning the stream.

A RaceCP run on Google Colab (role: criticism, measure PRI) records PRI, the criticism-witness trace, the MMD trace,
the chunk's criticisms and per-part timings. Each variant applies RACE-P's own threshold (mean + 3 std over the
reference window, same grace period) to its trace(s) and is timed by the parts it needs:

| variant   | role       | measure                    | alarms                    | detection time            |
|-----------|------------|----------------------------|---------------------------|---------------------------|
| base      | reproduced | prototype_reassignment_impact | PRI                    | select + pri              |
| critA_or  | criticism  | pri_or_criticism_witness   | PRI or criticism witness  | select + pri + leaves + criticism |
| critA_and | criticism  | pri_and_criticism_witness  | PRI and criticism witness | select + pri + leaves + criticism |
| critB     | criticism  | criticism_witness          | criticism witness         | select + leaves + criticism |
| critBn    | criticism  | criticism_witness_count_adjusted | B's trace minus its linear fit on the previous block's prototype count | select + leaves + criticism |
| critBf    | criticism  | criticism_witness_fixed5   | witness over 5 criticisms per class (crit_v2 runs) | select + leaves + criticism5 |
| critC     | criticism  | prototype_reassignment_impact | PRI (criticisms explain) | select + pri + leaves + explain |
| critMMD   | criticism  | prototype_mmd              | MMD (ablation of B)       | select + leaves + mmd     |

critBn is post-hoc (designed after seeing crit_v1): the fit uses only the reference window, the blocks RACE-P
already uses for its threshold, so no block after the grace period informs it.

Recorded TP/FN/FP use the script's matching rule, like every run JSON; tables rescore from the alarms.

Usage:
    python3 experiments/derive_criticism.py results/runs/crit_1000_g40_tree_a0.05 \
        experiments/configs/crit_1000_g40_tree_a0.05.yaml experiments/configs/critB_1000_g40_tree_a0.05.yaml \
        --out results/runs/critB_1000_g40_tree_a0.05
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import sys
from pathlib import Path

from config import config_hash, load_config, params_hash
import numpy as np

from derive_grace import alarms_from_trace
from matching import score

PRI = "prototype_reassignment_impact"
VARIANTS = {
    "base": ("reproduced", PRI, ("metric_trace",), "single", ("select_s", "pri_s")),
    "critA_or": ("criticism", "pri_or_criticism_witness", ("metric_trace", "criticism_trace"), "or",
                 ("select_s", "pri_s", "leaves_s", "criticism_s")),
    "critA_and": ("criticism", "pri_and_criticism_witness", ("metric_trace", "criticism_trace"), "and",
                  ("select_s", "pri_s", "leaves_s", "criticism_s")),
    "critB": ("criticism", "criticism_witness", ("criticism_trace",), "single", ("select_s", "leaves_s", "criticism_s")),
    "critBn": ("criticism", "criticism_witness_count_adjusted", ("criticism_trace",), "count_adjusted",
               ("select_s", "leaves_s", "criticism_s")),
    "critBf": ("criticism", "criticism_witness_fixed5", ("criticism5_trace",), "single",
               ("select_s", "leaves_s", "criticism5_s")),
    "critC": ("criticism", PRI, ("metric_trace",), "single", ("select_s", "pri_s", "leaves_s", "explain_s")),
    "critMMD": ("criticism", "prototype_mmd", ("mmd_trace",), "single", ("select_s", "leaves_s", "mmd_s")),
}


def count_adjusted(trace: list, counts: list, grace: int) -> list:
    """trace[i] minus a + b * counts[i - 1], with a, b fitted by least squares on the reference window
    (blocks grace // 2 .. grace - 1); b = 0 when the counts are constant there."""
    window = range(grace // 2, grace)
    x = np.array([counts[i - 1] for i in window], dtype=float)
    y = np.array([trace[i] for i in window], dtype=float)
    b = float(np.cov(x, y, bias=True)[0, 1] / x.var()) if x.var() > 0 else 0.0
    a = float(y.mean() - b * x.mean())
    return [None if v is None or i == 0 else v - (a + b * counts[i - 1]) for i, v in enumerate(trace)]


def variant_of(name: str) -> str:
    key = name.split("_", 1)[0] if not name.startswith("critA_") else "_".join(name.split("_", 2)[:2])
    if key not in VARIANTS:
        raise ValueError(f"{name}: not a criticism variant config (expected a prefix in {sorted(VARIANTS)})")
    return key


def derive_variant(src_dir: Path, src_config: Path, dst_config: Path, out_dir: Path) -> int:
    src, dst = load_config(src_config), load_config(dst_config)
    if src.role != "criticism" or src.measure != PRI:
        raise ValueError(f"{src.name}: the source must be a RaceCP run (role criticism, measure {PRI})")
    role, measure, traces, combine, parts = VARIANTS[variant_of(dst.name)]
    if (dst.role, dst.measure) != (role, measure):
        raise ValueError(f"{dst.name}: expected role {role!r} and measure {measure!r}")
    same = {"name": "", "deviations": (), "role": "", "measure": ""}
    if dataclasses.replace(src, **same) != dataclasses.replace(dst, **same):
        raise ValueError(f"{src.name} and {dst.name} differ in more than role and measure")

    n = 0
    for path in sorted(Path(src_dir).glob("*.json")):
        run = json.loads(path.read_text(encoding="utf-8"))
        if run["config_hash"] != config_hash(src):
            raise ValueError(f"{path.name}: not a run of {src.name}")
        if alarms_from_trace(run["metric_trace"], src.grace_period, src.chunk_size) != run["alarms"]:
            raise ValueError(f"{path.name}: the PRI trace does not reproduce the recorded alarms")
        if combine == "count_adjusted":
            adjusted = count_adjusted(run[traces[0]], run["n_prototypes_trace"], dst.grace_period)
            sets = [set(alarms_from_trace(adjusted, dst.grace_period, dst.chunk_size))]
        else:
            sets = [set(alarms_from_trace(run[t], dst.grace_period, dst.chunk_size)) for t in traces]
        alarms = sorted(set.union(*sets) if combine == "or" else set.intersection(*sets))
        tp, fn, fp = score(alarms, run["drift_positions"], run["drift_duration"], dst.chunk_size)
        detect = sum(b.get("parts", {}).get(p, 0.0) for b in run["block_timings"] for p in parts)
        run.update(config=dst.name, config_hash=config_hash(dst), params_hash=params_hash(dst), role=dst.role,
                   pairs_with=dst.pairs_with, measure=dst.measure, derived_from=run["run_id"],
                   run_id=f"{dst.name}__{run['stream']}", alarms=alarms, TP=tp, FN=fn, FP=fp,
                   time_detect_s=detect, time_total_s=run["time_learn_s"] + detect, timed_parts=list(parts))
        Path(out_dir).mkdir(parents=True, exist_ok=True)
        (Path(out_dir) / f"{run['run_id']}.json").write_text(json.dumps(run, indent=2, ensure_ascii=False),
                                                             encoding="utf-8")
        n += 1
    return n


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("src_dir")
    p.add_argument("src_config")
    p.add_argument("dst_config")
    p.add_argument("--out", required=True)
    a = p.parse_args(argv)
    n = derive_variant(Path(a.src_dir), Path(a.src_config), Path(a.dst_config), Path(a.out))
    print(f"derived {n} runs into {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
