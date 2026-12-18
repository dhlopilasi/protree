"""Run the RACE-P synthetic grid (Table 4 of the paper) and write one paper-style CSV.

Resumable: a run whose JSON already exists in <out>/runs is skipped, so a Colab session
that disconnects can be resumed by running the same command again.

Usage (repository root, Colab or local):
    python experiments/run_all.py --out /content/drive/MyDrive/racep_replication
    python experiments/run_all.py --out results --arms dynamic_1000 dynamic_3000 --streams mixed1 plane100
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path

from replicate_racep import _git_info, run_experiment

NAMED_STREAMS = [
    "mixed1", "plane100", "plane1000", "plane5000",
    "random_tree20", "random_tree500", "rbf1", "rbf3000",
    "sea1", "sine1", "sine500", "stagger1",
]

# Arms follow the paper's Table 4 and the original reproduction notebook (alpha=0.05, n_trees=100).
ARMS = {
    "dynamic_1000": {"explainer": "APete", "kw_args": "alpha=0.05", "block_size": 1000},
    "dynamic_3000": {"explainer": "APete", "kw_args": "alpha=0.05", "block_size": 3000},
}

CSV_FIELDS = [
    "Algorithm", "Prototype sel.", "Chunk size", "No. prototypes", "Data stream",
    "TP", "FN", "FP", "precision", "recall", "mean_detection_delay_samples",
    "alarms", "drift_positions",
    "time_total_s", "time_learn_s", "time_detect_s", "time_detect_per_block_s",
    "racep_grace_period", "commit", "uncommitted_changes_in_protree",
]


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--arms", nargs="+", default=list(ARMS))
    p.add_argument("--streams", nargs="+", default=NAMED_STREAMS)
    p.add_argument("--grace_period", type=int, default=20)
    p.add_argument("--max_minutes", type=float, default=None,
                   help="Stop cleanly after this many minutes (for Colab time limits); rerun to resume.")
    args = p.parse_args()

    out = Path(args.out)
    runs_dir = out / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)
    root = Path(__file__).resolve().parents[1]
    git = _git_info(root)
    started = time.monotonic()

    jobs = [(arm, s) for arm in args.arms for s in args.streams]
    for arm, stream in jobs:
        cfg = ARMS[arm]
        run_file = runs_dir / f"{arm}__{stream}.json"
        if run_file.exists():
            print(f"skip (done): {arm} {stream}")
            continue
        if args.max_minutes and (time.monotonic() - started) / 60 > args.max_minutes:
            print("time budget reached; rerun the same command to resume")
            break

        print(f"running: {arm} {stream} ...", flush=True)
        result = run_experiment(stream, cfg["explainer"], cfg["kw_args"], cfg["block_size"],
                                n_trees=100, measure="prototype_reassignment_impact", strategy="total",
                                grace_period=args.grace_period)
        result["arm"] = arm
        result["provenance"] = {**git, "python": sys.version.split()[0], "command": sys.argv}
        run_file.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"  TP={result['TP']} FN={result['FN']} FP={result['FP']} "
              f"time={result['time_total_s']:.0f}s", flush=True)

    # Build the paper-style table from every finished run.
    rows = []
    for f in sorted(runs_dir.glob("*.json")):
        r = json.loads(f.read_text(encoding="utf-8"))
        rows.append({
            "Algorithm": "RACE-P",
            "Prototype sel.": "A-PETE",
            "Chunk size": r["block_size"],
            "No. prototypes": "dynamic",
            "Data stream": r["stream"],
            "TP": r["TP"], "FN": r["FN"], "FP": r["FP"],
            "precision": r["precision"], "recall": r["recall"],
            "mean_detection_delay_samples": r["mean_detection_delay_samples"],
            "alarms": " ".join(map(str, r["alarms"])),
            "drift_positions": " ".join(map(str, r["drift_positions"])),
            "time_total_s": round(r["time_total_s"], 2),
            "time_learn_s": round(r["time_learn_s"], 2),
            "time_detect_s": round(r["time_detect_s"], 2),
            "time_detect_per_block_s": round(r["time_detect_per_block_s"], 4),
            "racep_grace_period": r["racep_grace_period"],
            "commit": r["provenance"]["commit"],
            "uncommitted_changes_in_protree": r["provenance"]["uncommitted_changes_in_protree"],
        })
    table = out / "table4_racep_replication.csv"
    with table.open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"\n{len(rows)} runs in {table}")


if __name__ == "__main__":
    main()
