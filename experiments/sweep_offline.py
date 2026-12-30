"""Offline sweep of the alarm rule over recorded RaceCP traces: grace period γ and threshold k in mean + k·std.

No stream is re-run: γ only picks the reference window (blocks γ/2 .. γ-1) and when testing starts, k only scales the
threshold, and neither changes the recorded values (PRI, criticism witness, MMD). Every detection signal of
derive_criticism is swept on the same footing, so the signals can be compared over a range of settings instead of the
paper's single point (γ = 40 for chunk 1000, k = 3 = RaceP default). Scored by the paper's rule (Sec. 6.2.1).

Usage:
    python3 experiments/sweep_offline.py SEED:SETTING:DIR ... --out results/sweep_offline
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

from derive_criticism import count_adjusted
from matching import score

GAMMAS = {500: (20, 40, 60, 80, 100, 120), 1000: (10, 20, 30, 40, 50, 60), 2000: (5, 10, 15, 20, 25, 30),
          3000: (4, 7, 10, 13, 17, 20)}


def gammas_for(block_size: int) -> tuple[int, ...]:
    """γ grid for a chunk size: same reference-sample spans as chunk 1000's grid (3000 keeps its own grid)."""
    return GAMMAS[block_size]
KS = (2.0, 2.5, 3.0, 3.5, 4.0, 5.0, 6.0, 8.0)
SIGNALS = {"base": "metric_trace", "critB": "criticism_trace", "critBf": "criticism5_trace", "critMMD": "mmd_trace"}


def alarms(trace: list, grace: int, block_size: int, k: float) -> list[int]:
    """RaceP's rule (value > mean + k * std of blocks grace//2 .. grace-1) with k free; None values never alarm and are
    left out of the window."""
    window = [v for v in trace[grace // 2:grace] if v is not None]
    limit = np.mean(window) + k * np.std(window)
    return [i * block_size for i in range(grace, len(trace)) if trace[i] is not None and trace[i] > limit]


def signal_alarms(run: dict, signal: str, grace: int, k: float) -> list[int] | None:
    C = run["block_size"]
    if signal == "critBn":
        return alarms(count_adjusted(run["criticism_trace"], run["n_prototypes_trace"], grace), grace, C, k)
    if signal in ("critA_or", "critA_and"):
        a, b = set(alarms(run["metric_trace"], grace, C, k)), set(alarms(run["criticism_trace"], grace, C, k))
        return sorted(a | b if signal == "critA_or" else a & b)
    key = SIGNALS[signal]
    return alarms(run[key], grace, C, k) if key in run else None


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("runs", nargs="+", help="SEED:SETTING:DIR with RaceCP run JSONs")
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--n-streams", dest="n_streams", type=int, default=12,
                   help="streams expected per DIR (12 = the paper's; 1 for a batch on one extra stream, e.g. INSECTS)")
    a = p.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    signals = list(SIGNALS) + ["critBn", "critA_or", "critA_and"]
    totals: dict[tuple, list[int]] = {}
    for spec in a.runs:
        seed, setting, d = spec.split(":", 2)
        files = sorted(Path(d).glob("*__*.json"))
        if len(files) != a.n_streams:
            sys.exit(f"{d}: expected {a.n_streams} streams, found {len(files)}")
        for f in files:
            run = json.loads(f.read_text())
            C, D = run["block_size"], run["drift_duration"]
            for grace in gammas_for(C):
                for k in KS:
                    for s in signals:
                        al = signal_alarms(run, s, grace, k)
                        if al is None:
                            continue
                        tp, fn, fp = score(al, run["drift_positions"], D, C, rule="paper")
                        t = totals.setdefault((setting, int(seed), s, grace, k), [0, 0, 0, 0])
                        t[0] += tp; t[1] += fn; t[2] += fp; t[3] += 1
    with (a.out / "sweep.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["setting", "seed", "signal", "gamma", "k", "TP", "FN", "FP", "n_streams"])
        for key in sorted(totals):
            w.writerow([*key, *totals[key]])


if __name__ == "__main__":
    main()
