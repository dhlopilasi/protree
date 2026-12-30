"""Why does PRI miss drifts? Statistics of a recorded PRI trace against RACE-P's alarm limit (no rerun).

RACE-P raises an alarm when PRI > mean + 3 std of the reference window, blocks gamma/2 .. gamma-1 (fixed for the whole
stream). Per run this reports:
- the reference window (mean, std, limit) against the rest of the stream outside the drift windows (median, MAD scaled
  to a normal std, 99th percentile);
- per drift, the largest PRI in its window (paper rule: t in [t_d - 1.5 C, t_d + D + 1.5 C]), its z-score against the
  reference window and against the robust rest of the stream, and the share of non-drift blocks below it;
- the prototype count (mean and coefficient of variation after the reference window).

Usage:
    python3 experiments/diagnose_pri.py results/runs/insects_v2/ins_crit_*/*.json --out results/insects_v2/pri_diagnosis.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

CONST = 3.0  # RaceP default

FIELDS = ["run_id", "stream", "block_size", "grace", "n_prototypes_mean", "n_prototypes_cv", "ref_mean", "ref_std",
          "limit", "rest_median", "rest_mad", "rest_p99", "ref_std_over_rest_mad", "drift", "peak", "peak_block_start",
          "z_ref", "z_rest", "rank_rest", "peak_over_p99", "alarm"]


def _trace(values: list) -> np.ndarray:
    return np.array([np.nan if v is None else v for v in values], float)


def drift_blocks(drift: int, n_blocks: int, grace: int, block_size: int, duration: int) -> list[int]:
    """Tested blocks whose start lies in the paper's TP window of this drift."""
    return [i for i in range(grace, n_blocks)
            if drift - 1.5 * block_size <= i * block_size <= drift + duration + 1.5 * block_size]


def diagnose(run: dict) -> list[dict]:
    c, g, dur = run["block_size"], run["racep_grace_period"], run["drift_duration"]
    pri, n_proto = _trace(run["metric_trace"]), _trace(run["n_prototypes_trace"])
    ref = pri[g // 2:g]
    ref_mean, ref_std = float(np.nanmean(ref)), float(np.nanstd(ref))
    limit = ref_mean + CONST * ref_std
    windows = [drift_blocks(d, len(pri), g, c, dur) for d in run["drift_positions"]]
    in_window = {i for w in windows for i in w}
    rest = np.array([pri[i] for i in range(g, len(pri)) if i not in in_window])
    med = float(np.nanmedian(rest))
    mad = float(np.nanmedian(np.abs(rest - med)) * 1.4826)
    p99 = float(np.nanpercentile(rest, 99))
    tested = n_proto[g:]
    common = {"run_id": run.get("run_id", ""), "stream": run["stream"], "block_size": c, "grace": g,
              "n_prototypes_mean": float(np.nanmean(tested)),
              "n_prototypes_cv": float(np.nanstd(tested) / np.nanmean(tested)),
              "ref_mean": ref_mean, "ref_std": ref_std, "limit": limit, "rest_median": med, "rest_mad": mad,
              "rest_p99": p99, "ref_std_over_rest_mad": ref_std / mad if mad else float("inf")}
    rows = []
    for d, w in zip(run["drift_positions"], windows):
        if not w:
            continue
        k = w[int(np.nanargmax(pri[w]))]
        peak = float(pri[k])
        rows.append(common | {
            "drift": d, "peak": peak, "peak_block_start": k * c,
            "z_ref": (peak - ref_mean) / ref_std if ref_std else float("inf"),
            "z_rest": (peak - med) / mad if mad else float("inf"),
            "rank_rest": float(np.mean(rest < peak)), "peak_over_p99": peak / p99 if p99 else float("inf"),
            "alarm": bool(peak > limit)})
    return rows


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("runs", nargs="+", type=Path)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args(argv)
    rows = [r for f in sorted(a.runs) for r in diagnose(json.loads(f.read_text()))]
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.6g}" if isinstance(v, float) else v) for k, v in r.items()})
    print(f"{len(rows)} drift rows from {len(a.runs)} runs -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
