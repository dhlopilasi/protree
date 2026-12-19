"""Attach config identity to run JSONs made on Google Colab before YAML configs existed.

Copies every legacy JSON into --out (the source folder is never modified), adding
config, config_hash, params_hash, role, pairs_with, run_id and "legacy": true. Library versions
were not recorded then: provenance.library_versions = {} and the table notes say so.
Refuses (ValueError naming the field) when a run's parameters disagree with the config.

Usage:
    python3 experiments/backfill_legacy.py --legacy <dir>/chunk1000_grace40/runs \
        --config experiments/configs/repro_apete_1000_g40.yaml --out results/runs/repro_apete_1000_g40
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from config import config_hash, load_config, params_hash, parse_kw_args


def _check(name: str, legacy_value, config_value, source: Path) -> None:
    if legacy_value != config_value:
        raise ValueError(f"{source.name}: {name} = {legacy_value!r} in the legacy run, "
                         f"{config_value!r} in the config")


def backfill(legacy_dir: Path, config_path: Path, out_dir: Path) -> int:
    cfg = load_config(config_path)
    if cfg.distance != "original":
        raise ValueError(f"legacy runs used the paper script's behaviour (distance not forwarded); "
                         f"config {cfg.name} has distance={cfg.distance!r}")
    c_hash, p_hash = config_hash(cfg), params_hash(cfg)
    prepared = []
    for src in sorted(Path(legacy_dir).glob("*.json")):
        d = json.loads(src.read_text(encoding="utf-8"))
        _check("block_size", d.get("block_size"), cfg.chunk_size, src)
        _check("racep_grace_period", d.get("racep_grace_period"), cfg.grace_period, src)
        _check("explainer", d.get("explainer"), cfg.explainer, src)
        _check("explainer_kwargs", {k: str(v) for k, v in (d.get("explainer_kwargs") or {}).items()},
               parse_kw_args(cfg.kw_args), src)
        if d["stream"] not in cfg.streams:
            raise ValueError(f"{src.name}: stream {d['stream']!r} not in config {cfg.name}")
        prov = dict(d.get("provenance") or {})
        prov.setdefault("library_versions", {})
        prov.setdefault("environment", "Google Colab")
        run_id = f"{cfg.name}__{d['stream']}"
        d.update(config=cfg.name, config_hash=c_hash, params_hash=p_hash, role=cfg.role,
                 pairs_with=cfg.pairs_with, run_id=run_id, legacy=True, provenance=prov,
                 legacy_source=src.name)
        d.setdefault("distance_setting", "original")
        prepared.append((run_id, d))

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for run_id, d in prepared:  # write only after every file passed the checks
        (out / f"{run_id}.json").write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
    return len(prepared)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--legacy", required=True)
    p.add_argument("--config", required=True)
    p.add_argument("--out", required=True)
    args = p.parse_args(argv)
    n = backfill(Path(args.legacy), Path(args.config), Path(args.out))
    print(f"backfilled {n} runs into {args.out}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
