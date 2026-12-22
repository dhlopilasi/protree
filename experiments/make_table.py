"""Build Table 4-format outputs from the paper reference and our run groups (local; no ARF runs).

Writes to --out: table4.tex, table4_wide.csv (utf-8-sig), and compare_<group_id>.md per group of ours
(reproduced → its paper group; criticism → the reproduced group with the same pairs_with, else the paper).
Exit code 1 with every problem printed when validation fails.

Usage:
    python3 experiments/make_table.py --reference docs/reference/paper_table4.csv \
        --group results/runs/repro_apete_1000_g40 experiments/configs/repro_apete_1000_g40.yaml --out results/tables
        [--match-rule paper|code]   (default paper: the paper's TP/FN/FP definition, see matching.py)
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from config import load_config
from matching import RULES
from render import compare_markdown, ranking_markdown, to_latex, to_wide_csv
from sweep import is_code_default
from streams import STREAMS
from tables import TableValidationError, load_paper_groups, load_run_group, order_groups, validate


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--reference", required=True)
    p.add_argument("--group", nargs=2, action="append", default=[], metavar=("RUNS_DIR", "CONFIG"))
    p.add_argument("--rank-against", dest="rank_against", metavar="PAPER_GROUP_ID",
                   help="also write ranking_<id>.md: our groups paired with it, best match first")
    p.add_argument("--streams", nargs="+", default=STREAMS,
                   help="streams every group must have (default: all 12; a subset for probes)")
    p.add_argument("--pair", nargs=2, action="append", default=[], metavar=("GROUP_ID", "REF_GROUP_ID"),
                   help="also write compare_<GROUP_ID>_vs_<REF_GROUP_ID>.md (e.g. a repeat vs its original)")
    p.add_argument("--match-rule", dest="match_rule", choices=RULES, default="paper",
                   help="TP/FN/FP of our groups: 'paper' = Sec. 6.2.1 (rescored from the recorded alarms, default), "
                        "'code' = as recorded by scripts/experiment-detect-drift.py's rule")
    p.add_argument("--out", required=True)
    args = p.parse_args(argv)

    try:
        paper = load_paper_groups(Path(args.reference))
        ours = [load_run_group(Path(d), Path(c), args.match_rule) for d, c in args.group]
        groups = order_groups(paper, ours)
        validate(groups, streams=args.streams)
        unknown = [g for pair in args.pair for g in pair if g not in {x.group_id for x in groups}]
        if unknown:
            raise TableValidationError([f"unknown --pair group: {g}" for g in unknown])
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
    for gid, rid in args.pair:
        (out / f"compare_{gid}_vs_{rid}.md").write_text(compare_markdown(by_id[gid], by_id[rid]), encoding="utf-8")
    if args.rank_against:
        if args.rank_against not in by_id:
            print(f"unknown paper group: {args.rank_against}", flush=True)
            return 1
        defaults = {load_config(Path(c)).name: is_code_default(load_config(Path(c))) for _, c in args.group}
        entries = [(g, defaults[g.group_id]) for g in ours if g.pairs_with == args.rank_against]
        (out / f"ranking_{args.rank_against}.md").write_text(
            ranking_markdown(by_id[args.rank_against], entries), encoding="utf-8")
    print(f"wrote {len(groups)} groups to {out}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
