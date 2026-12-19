"""Build Table 4-format outputs from the paper reference and our run groups (local; no ARF runs).

Writes to --out: table4.tex, table4_wide.csv (utf-8-sig), and compare_<group_id>.md per group of ours
(reproduced → its paper group; criticism → the reproduced group with the same pairs_with, else the paper).
Exit code 1 with every problem printed when validation fails.

Usage:
    python3 experiments/make_table.py --reference docs/reference/paper_table4.csv \
        --group results/runs/repro_apete_1000_g40 experiments/configs/repro_apete_1000_g40.yaml --out results/tables
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from render import compare_markdown, to_latex, to_wide_csv
from tables import TableValidationError, load_paper_groups, load_run_group, order_groups, validate


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--reference", required=True)
    p.add_argument("--group", nargs=2, action="append", default=[], metavar=("RUNS_DIR", "CONFIG"))
    p.add_argument("--out", required=True)
    args = p.parse_args(argv)

    try:
        paper = load_paper_groups(Path(args.reference))
        ours = [load_run_group(Path(d), Path(c)) for d, c in args.group]
        groups = order_groups(paper, ours)
        validate(groups)
    except TableValidationError as e:
        print("Table validation failed:", flush=True)
        for problem in e.problems:
            print(f"  - {problem}", flush=True)
        return 1

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "table4.tex").write_text(to_latex(groups), encoding="utf-8")
    to_wide_csv(groups, out / "table4_wide.csv")
    by_id = {g.group_id: g for g in groups}
    for g in ours:
        ref = by_id[g.pairs_with]
        if g.role == "criticism":
            ref = next((r for r in ours if r.role == "reproduced" and r.pairs_with == g.pairs_with), ref)
        (out / f"compare_{g.group_id}.md").write_text(compare_markdown(g, ref), encoding="utf-8")
    print(f"wrote {len(groups)} groups to {out}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
