"""Results-table model in the layout of the paper's Table 4.

Three group roles (spec §6.0): "paper" (values copied verbatim from the paper),
"reproduced" (our baseline run on Google Colab) and "criticism" (RACE-P + criticism).
Paper values are kept as strings where the paper prints them (parameters); our groups are
validated strictly, the paper's own numbers are never "corrected" (e.g. Plane1000 Page-Hinkley).
"""
from __future__ import annotations

import csv
import json
from dataclasses import dataclass, field
from pathlib import Path

from config import load_config, params_hash
from matching import RULES, score
from streams import ALL_STREAMS, N_DRIFTS, STREAMS

PARAM_COLUMNS = ["delta", "lambda", "alpha"]
REQUIRED_PROVENANCE = ("commit", "environment")
RESCORE_KEYS = ("alarms", "drift_positions", "drift_duration")


class TableValidationError(Exception):
    def __init__(self, problems: list[str]):
        self.problems = list(problems)
        super().__init__("\n".join(self.problems))


@dataclass
class Cell:
    tp: int
    fn: int
    fp: int
    time_s: float | None
    params: dict[str, str] = field(default_factory=dict)
    alarms: tuple[int, ...] | None = None


@dataclass
class Group:
    group_id: str
    role: str
    algorithm: str
    prototype_sel: str
    chunk_size: str
    n_prototypes: str
    param_names: list[str]
    cells: dict[str, Cell]
    pairs_with: str | None = None
    provenance: dict = field(default_factory=dict)
    deviations: list[str] = field(default_factory=list)


def load_paper_groups(csv_path: Path) -> list[Group]:
    """Paper groups in file (= paper) order; every value read as a string, numbers converted only for TP/FN/FP."""
    groups: dict[str, Group] = {}
    with Path(csv_path).open(newline="", encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            g = groups.get(r["group_id"])
            if g is None:
                g = groups[r["group_id"]] = Group(
                    group_id=r["group_id"], role="paper", algorithm=r["algorithm"],
                    prototype_sel=r["prototype_sel"], chunk_size=r["chunk_size"],
                    n_prototypes=r["n_prototypes"], param_names=[], cells={})
            params = {k: r[k] for k in PARAM_COLUMNS if r.get(k)}
            for k in params:
                if k not in g.param_names:
                    g.param_names.append(k)
            g.cells[r["stream"]] = Cell(int(r["TP"]), int(r["FN"]), int(r["FP"]), None, params, None)
    for g in groups.values():
        g.param_names.sort(key=PARAM_COLUMNS.index)
    return list(groups.values())


def _provenance_key(p: dict) -> str:
    # code_version (git tree of protree/ + runner blob) identifies the code; commits that only touch
    # docs or configs (e.g. between two Colab sessions of one group) do not split a group.
    code = ("code_version", p["code_version"]) if p.get("code_version") else ("commit", p.get("commit"))
    keep = {code[0]: code[1], **{k: p.get(k) for k in ("environment", "python", "library_versions")}}
    return json.dumps(keep, sort_keys=True)


def load_run_group(runs_dir: Path, config_path: Path, match_rule: str = "code") -> Group:
    """One of our groups: header values from the config, cells from the run JSONs in runs_dir.

    match_rule "code" keeps the recorded TP/FN/FP; "paper" rescores the recorded alarms (matching.py).
    """
    cfg = load_config(config_path)
    expected = params_hash(cfg)
    files = sorted(Path(runs_dir).glob("*.json"))
    if not files:
        raise TableValidationError([f"{cfg.name}: no run JSONs in {runs_dir}"])

    problems: list[str] = []
    runs = []
    for f in files:
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except ValueError as e:
            problems.append(f"{f.name}: unreadable JSON ({e}); delete it and rerun run_all.py for that stream")
            continue
        if "config_hash" not in d or "params_hash" not in d:
            problems.append(f"{f.name}: legacy run JSON without config_hash; "
                            f"run backfill_legacy.py --config {config_path} first")
            continue
        runs.append((f, d))
    if problems:
        raise TableValidationError(problems)

    found = sorted({(d.get("config", "?"), d["params_hash"]) for _, d in runs} | {(cfg.name, expected)})
    if len(found) > 1:  # another config (even one with identical parameters) or other parameters
        raise TableValidationError(
            ["mixed configs: " + ", ".join(f"{n} ({h})" for n, h in found) + f" in {runs_dir}"])

    seen: dict[str, str] = {}
    for f, d in runs:
        s = d.get("stream")
        if s not in cfg.streams:
            problems.append(f"{f.name}: stream {s!r} is not in config {cfg.name}")
        elif s in seen:
            problems.append(f"{f.name}: stream {s} also in {seen[s]}")
        else:
            seen[s] = f.name
    if problems:
        raise TableValidationError(problems)

    for f, d in runs:
        prov = d.get("provenance") or {}
        missing = [k for k in REQUIRED_PROVENANCE if not prov.get(k)]
        if "library_versions" not in prov and not d.get("legacy"):
            missing.append("library_versions")
        if missing:
            problems.append(f"missing provenance: {f.name}: {', '.join(missing)}")
    if problems:
        raise TableValidationError(problems)

    keys = {_provenance_key(d["provenance"]) for _, d in runs}
    if len(keys) > 1:
        raise TableValidationError([f"{cfg.name}: provenance differs between runs (commit/environment/"
                                    f"python/library versions); rerun or split the group: {sorted(keys)}"])

    first = runs[0][1]["provenance"]
    provenance = {k: first.get(k) for k in ("environment", "python", "code_version")}
    provenance["commit"] = ", ".join(sorted({d["provenance"]["commit"] for _, d in runs}))
    provenance.update(library_versions=first.get("library_versions") or {},
                      legacy=any(bool(d.get("legacy")) for _, d in runs),
                      grace_period=cfg.grace_period, distance=cfg.distance)

    if match_rule not in RULES:
        raise TableValidationError([f"unknown match rule {match_rule!r}; expected one of {RULES}"])
    if match_rule != "code":
        problems = [f"{f.name}: needs {', '.join(k for k in RESCORE_KEYS if k not in d)} to rescore with the "
                    f"{match_rule} rule" for f, d in runs if any(k not in d for k in RESCORE_KEYS)]
        if problems:
            raise TableValidationError(problems)
    provenance["match_rule"] = match_rule

    cells = {}
    for _, d in runs:
        alarms = d.get("alarms")
        tp, fn, fp = int(d["TP"]), int(d["FN"]), int(d["FP"])
        if match_rule != "code":
            tp, fn, fp = score(d["alarms"], d["drift_positions"], d["drift_duration"], cfg.chunk_size, match_rule)
        cells[d["stream"]] = Cell(tp, fn, fp, d.get("time_total_s"), {},
                                  tuple(alarms) if alarms is not None else None)
    cells = {s: cells[s] for s in ALL_STREAMS if s in cells}

    return Group(group_id=cfg.name, role=cfg.role, algorithm=cfg.algorithm, prototype_sel=cfg.prototype_sel,
                 chunk_size=str(cfg.chunk_size), n_prototypes=cfg.n_prototypes, param_names=[],
                 cells=cells, pairs_with=cfg.pairs_with, provenance=provenance,
                 deviations=list(cfg.deviations))


def order_groups(paper: list[Group], ours: list[Group]) -> list[Group]:
    """Each paper RACE-P group (paper order) → its reproduced groups → its criticism groups;
    then the remaining paper groups (ADWIN, Page-Hinkley). Unpaired groups of ours go last
    (validate() reports them)."""
    rank = {"reproduced": 0, "criticism": 1}
    out: list[Group] = []
    placed: set[int] = set()
    for p in paper:
        if p.algorithm != "RACE-P":
            continue
        out.append(p)
        mine = sorted((i for i, g in enumerate(ours) if g.pairs_with == p.group_id),
                      key=lambda i: (rank.get(ours[i].role, 2), i))
        out.extend(ours[i] for i in mine)
        placed.update(mine)
    out.extend(p for p in paper if p.algorithm != "RACE-P")
    out.extend(g for i, g in enumerate(ours) if i not in placed)
    return out


def validate(groups: list[Group], streams: list[str] = STREAMS) -> None:
    """streams: the streams every group must have (all 12 for a table; a subset for probes)."""
    problems: list[str] = []
    paper_ids = {g.group_id for g in groups if g.role == "paper"}
    for g in groups:
        # The paper has rows only for its 12 streams; a stream outside it (e.g. INSECTS) is required of our groups only.
        missing = [s for s in streams if s not in g.cells and (g.role != "paper" or s in STREAMS)]
        if missing:
            problems.append(f"{g.group_id}: missing streams: {', '.join(missing)}")
        if g.role == "paper":
            continue  # the paper's numbers are reported as printed, never checked or corrected
        for s, c in g.cells.items():
            if c.tp + c.fn != N_DRIFTS[s]:
                problems.append(f"{g.group_id}/{s}: TP+FN != drifts ({c.tp}+{c.fn} != {N_DRIFTS[s]})")
        if g.pairs_with not in paper_ids:
            problems.append(f"{g.group_id}: unknown pairs_with: {g.pairs_with}")
        missing_prov = [k for k in REQUIRED_PROVENANCE if not g.provenance.get(k)]
        if missing_prov:
            problems.append(f"{g.group_id}: missing provenance: {', '.join(missing_prov)}")
    if problems:
        raise TableValidationError(problems)
