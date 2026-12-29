"""YAML run configurations for RACE-P experiments.

One YAML file describes one column group of the results table (see
docs/superpowers/specs/2026-12-19-thesis-multi-agent-design.md). Every value that
differs from the paper's script must be listed under ``deviations`` with its reason.
Experiments run on Google Colab; the configs themselves are environment-independent.
"""
from __future__ import annotations

import dataclasses
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import yaml

from streams import ALL_STREAMS, STREAMS

ROLES = ("reproduced", "criticism")
DISTANCES = ("original", "l2", "tree")
DEFAULT_SEED = 42  # protree.meta.RANDOM_SEED, the paper's seed  # original = paper script: --distance not forwarded to RaceP


@dataclass(frozen=True)
class RunConfig:
    name: str
    role: str
    pairs_with: str
    algorithm: str
    prototype_sel: str
    chunk_size: int
    n_prototypes: str
    explainer: str
    kw_args: str
    grace_period: int
    distance: str
    n_trees: int
    measure: str
    strategy: str
    streams: tuple[str, ...]
    deviations: tuple[str, ...]
    seed: int = DEFAULT_SEED  # stream generator and ARF; other values only for the robustness check over seeds
    # ARF size limit (river's max_size MB per tree, memory_estimate_period); None = river's defaults, as the paper
    # script. Only INSECTS sets them (RAM of Colab free); the 12 synthetic streams never reach the default limit.
    arf_max_size: float | None = None
    arf_memory_estimate_period: int | None = None


_FIELDS = [f.name for f in dataclasses.fields(RunConfig)]


def load_config(path: str | Path) -> RunConfig:
    path = Path(path)
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    unknown = sorted(set(raw) - set(_FIELDS))
    if unknown:
        raise ValueError(f"{path.name}: unknown keys {unknown}")
    missing = sorted(set(_FIELDS) - set(raw) - {"streams", "deviations", "seed", "arf_max_size",
                                                "arf_memory_estimate_period"})
    if missing:
        raise ValueError(f"{path.name}: missing keys {missing}")

    streams = raw.get("streams", "all")
    streams = tuple(STREAMS) if streams in (None, "all") else tuple(str(s) for s in streams)
    bad = [s for s in streams if s not in ALL_STREAMS]
    if bad:
        raise ValueError(f"{path.name}: unknown stream(s) {bad}; allowed: {ALL_STREAMS}")
    if raw["role"] not in ROLES:
        raise ValueError(f"{path.name}: role must be one of {ROLES}, got {raw['role']!r}")
    if raw["distance"] not in DISTANCES:
        raise ValueError(f"{path.name}: distance must be one of {DISTANCES}, got {raw['distance']!r}")

    return RunConfig(
        name=str(raw["name"]),
        role=raw["role"],
        pairs_with=str(raw["pairs_with"]),
        algorithm=str(raw["algorithm"]),
        prototype_sel=str(raw["prototype_sel"]),
        chunk_size=int(raw["chunk_size"]),
        n_prototypes=str(raw["n_prototypes"]),
        explainer=str(raw["explainer"]),
        kw_args=str(raw["kw_args"] or ""),
        grace_period=int(raw["grace_period"]),
        distance=raw["distance"],
        n_trees=int(raw["n_trees"]),
        measure=str(raw["measure"]),
        strategy=str(raw["strategy"]),
        streams=streams,
        deviations=tuple(str(d) for d in (raw.get("deviations") or ())),
        seed=int(raw.get("seed", DEFAULT_SEED)),
        arf_max_size=None if raw.get("arf_max_size") is None else float(raw["arf_max_size"]),
        arf_memory_estimate_period=(None if raw.get("arf_memory_estimate_period") is None
                                    else int(raw["arf_memory_estimate_period"])),
    )


def arf_kwargs(cfg: RunConfig) -> dict | None:
    """Extra ARFClassifier arguments of a config, or None for river's defaults."""
    kw = {"max_size": cfg.arf_max_size, "memory_estimate_period": cfg.arf_memory_estimate_period}
    kw = {k: v for k, v in kw.items() if v is not None}
    return kw or None


def parse_kw_args(kw_args: str) -> dict[str, str]:
    """'alpha=0.05,beta=1' -> {'alpha': '0.05', 'beta': '1'} (same parsing as the paper script)."""
    return dict(arg.split("=") for arg in kw_args.split(",")) if kw_args else {}


def config_hash(cfg: RunConfig) -> str:
    """First 12 hex chars of sha256 over every field except name and deviations.

    The default seed is left out, so configs written before the seed field keep their hash."""
    payload = {k: v for k, v in dataclasses.asdict(cfg).items() if k not in ("name", "deviations")}
    if payload["seed"] == DEFAULT_SEED:
        del payload["seed"]
    for k in ("arf_max_size", "arf_memory_estimate_period"):  # unset: hash as before these fields existed
        if payload[k] is None:
            del payload[k]
    payload["streams"] = list(payload["streams"])
    canon = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()[:12]


def params_hash(cfg: RunConfig) -> str:
    """config_hash with streams normalised away: same parameters, any stream subset."""
    return config_hash(dataclasses.replace(cfg, streams=()))
