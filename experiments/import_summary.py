"""Expand a <config>/summary.json (written on Google Colab by run_all.py) into per-run JSONs for make_table.

The full run JSONs (with per-block timings) stay on Drive; imported copies carry
"imported_from_summary": true and "block_timings_omitted": true.

Usage:
    python3 experiments/import_summary.py results/summaries/<config>.json --out results/runs/<config>
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def import_summary(summary_path: Path, out_dir: Path) -> int:
    s = json.loads(Path(summary_path).read_text(encoding="utf-8"))
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for r in s["runs"]:
        d = {k: v for k, v in r.items() if k != "provenance"}
        d.update({k: s[k] for k in ("config", "config_hash", "params_hash", "role", "pairs_with")})
        d["provenance"] = r.get("provenance") or s["provenance"]
        d.update(imported_from_summary=True, block_timings_omitted=True)
        (out / f"{d['run_id']}.json").write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
    return len(s["runs"])


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("summary")
    p.add_argument("--out", required=True)
    args = p.parse_args(argv)
    print(f"imported {import_summary(Path(args.summary), Path(args.out))} runs into {args.out}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
