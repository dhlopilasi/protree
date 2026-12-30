"""Explanation quality of variant C: do the criticisms shown at an alarm point at what changed?

No ARF is run. The streams are deterministic given the seed (global numpy RNG and river's own RNGs; nothing in the
detector touches the global numpy RNG), so they are regenerated here and the criticism indices recorded by RaceCP
(per block, per class, indices into the block) are mapped back to samples. The recorded class of every criticism must
equal the regenerated label: this checks the regeneration.

Two "what changed" targets, each compared with random selection of the same number of points per class from the
same block (the expectation and variance of a stratified draw without replacement):

- region: the sample lies after the drift start and in the region where the old and the new concept disagree
  (Sine, Plane, Stagger). On label-flip streams (RandomTree, Rbf, Mixed) every post-drift point changed label, so
  region = post-drift. In a block that straddles the drift this also measures "new-concept share".
- surprise: the sample's label disagrees with the majority of its K nearest neighbours in the previous block
  (model-free; applies to every stream).
- novelty: the sample is farther from every point of its class in the previous block than 95 % of that class's
  points are from each other (leave-one-out nearest-neighbour distance), or its class is absent there: a covariate
  change (model-free; applies to every stream). Added for INSECTS (2026-12-30), whose drift is a change of the
  feature distribution and whose changed region is unknown.

INSECTS (real data, `experiments/insects.py`) is read from its CSV instead of regenerated, has no "region" target,
and its features are standardised by the previous block's mean and std for the KNN targets: their scales differ by
up to four orders of magnitude. The synthetic streams are left unscaled, so their earlier results do not change.

Block types: "tp" = blocks of alarms that match a drift (paper rule, Sec. 6.2.1, i.e. where C shows an explanation); "ctrl" =
stable blocks shortly before each drift, scored against that drift's region (a criticism that prefers the region
there is drawn to it for reasons other than the change). SEA is excluded from "region": its drift never fires
(Sea.take does not advance _iter_counter), so it has no changed region; it stays as a no-drift control for surprise.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from matching import matches  # TP alarms by the paper's rule (the project default)

KIND = {"sine1": "sine", "sine500": "sine", "plane100": "plane", "plane1000": "plane", "plane5000": "plane",
        "random_tree20": "flip", "random_tree500": "flip", "rbf1": "flip", "rbf3000": "flip", "mixed1": "flip",
        "stagger1": "stagger", "sea1": "sea"}
N_SAMPLES = 100_000
K_NEIGHBOURS = 10


@dataclass
class Stream:
    name: str
    kind: str
    X: np.ndarray
    y: np.ndarray
    drift_positions: list[int]
    drift_duration: int
    concepts: list[tuple]  # (old, new) concept state per drift
    scale: bool = False  # standardise features by the previous block for the KNN targets (INSECTS)


def concept_labels(kind: str, state, X: np.ndarray) -> np.ndarray:
    X = np.asarray(X, dtype=float)
    if kind == "sine":
        a, b = state
        return (X[:, a] > X[:, b]).astype(int)
    if kind == "plane":
        return (state[0] * X[:, 0] + state[1] * X[:, 1] > 0).astype(int)
    if kind == "stagger":
        size, color, shape = X[:, 0:3].argmax(1), X[:, 3:6].argmax(1), X[:, 6:9].argmax(1)
        return [(size == 0) & (color == 0), (color == 2) | (shape == 0), (size == 1) | (size == 2)][state].astype(int)
    raise ValueError(f"no concept function for {kind}")


def changed_region(stream: Stream, k: int) -> np.ndarray | None:
    """Points whose label differs between the concepts before and after drift k (all points on flip streams)."""
    if stream.kind in ("sea", "insects"):
        return None
    if stream.kind == "flip":
        return np.ones(len(stream.y), dtype=bool)
    old, new = stream.concepts[k]
    return concept_labels(stream.kind, old, stream.X) != concept_labels(stream.kind, new, stream.X)


def _state(gen, kind: str):
    if kind == "sine":
        return tuple(int(a) for a in gen.informative_attrs_0)
    if kind == "plane":
        return np.array(gen.decision_vector_0, dtype=float)
    if kind == "stagger":
        return int(gen._data_stream.classification_function)
    return None


def regenerate(name: str, seed: int, n: int = N_SAMPLES) -> Stream:
    """The stream as the run saw it. INSECTS is read whole from its CSV (seed and n do not apply)."""
    import insects

    if name == insects.NAME:
        ds = insects.InsectsStream()
        return Stream(name, "insects", ds._features, np.asarray(ds._labels), list(ds.drift_position),
                      ds.drift_duration, [(None, None)] * len(ds.drift_position), scale=True)
    from protree.data.named_stream import NamedStreamGeneratorFactory

    kind = KIND[name]
    gen = NamedStreamGeneratorFactory.create(name=name, seed=seed)
    dps, D = list(gen.drift_position), gen.drift_duration
    marks = sorted({p for dp in dps for p in (dp, dp + D + 1) if p < n})
    states, rows, ys, i = {}, [], [], 0
    for stop in marks + [n]:
        if stop > i:
            for x, label in gen.take(stop - i):
                rows.append([float(v) for v in x.values()])
                ys.append(int(label))
            i = stop
        if stop < n:
            states[stop] = _state(gen, kind)
    return Stream(name, kind, np.asarray(rows), np.asarray(ys), dps, D,
                  [(states.get(dp), states.get(dp + D + 1)) for dp in dps])


def _cls(key: str) -> int:
    """Class key as recorded in the run JSON ("0", "1", or "False"/"True" for SEA) -> int label."""
    return {"False": 0, "True": 1}[key] if key in ("False", "True") else int(key)


def expected_hits(y: np.ndarray, hit: np.ndarray, counts: dict) -> tuple[float, float]:
    """Mean and variance of hits when counts[c] points of class c are drawn at random without replacement."""
    mean = var = 0.0
    for cls, m in counts.items():
        mask = y == cls
        N, K = int(mask.sum()), int(hit[mask].sum())
        if N == 0 or m == 0:
            continue
        p = K / N
        mean += m * p
        if N > 1:
            var += m * p * (1 - p) * (N - m) / (N - 1)
    return mean, var


def _features(stream: Stream, start: int, C: int) -> tuple[np.ndarray, np.ndarray]:
    """Previous block and this block; standardised by the previous block if the stream asks for it."""
    prev, cur = stream.X[start - C:start], stream.X[start:start + C]
    if stream.scale:
        mu, sd = prev.mean(0), prev.std(0)
        sd = np.where(sd > 0, sd, 1.0)
        prev, cur = (prev - mu) / sd, (cur - mu) / sd
    return prev, cur


def surprise(stream: Stream, start: int, C: int) -> np.ndarray:
    """Per sample of block [start, start+C): label differs from the majority of its K nearest neighbours in the
    previous block."""
    from sklearn.neighbors import KNeighborsClassifier

    prev, cur = _features(stream, start, C)
    knn = KNeighborsClassifier(n_neighbors=min(K_NEIGHBOURS, C)).fit(prev, stream.y[start - C:start])
    return knn.predict(cur) != stream.y[start:start + C]


NOVELTY_PERCENTILE = 95


def novelty(stream: Stream, start: int, C: int) -> np.ndarray:
    """Per sample of block [start, start+C): its distance to the nearest point of its class in the previous block
    exceeds the 95th percentile of that class's leave-one-out nearest-neighbour distances there; a class with fewer
    than two points in the previous block counts as novel."""
    from sklearn.neighbors import NearestNeighbors

    prev, cur = _features(stream, start, C)
    y_prev, y_cur = stream.y[start - C:start], stream.y[start:start + C]
    out = np.ones(len(y_cur), dtype=bool)
    for cls in np.unique(y_cur):
        ref = prev[y_prev == cls]
        if len(ref) < 2:
            continue
        nn = NearestNeighbors(n_neighbors=2).fit(ref)
        limit = np.percentile(nn.kneighbors(ref)[0][:, 1], NOVELTY_PERCENTILE)
        mask = y_cur == cls
        out[mask] = nn.kneighbors(cur[mask], n_neighbors=1)[0][:, 0] > limit
    return out


def blocks_to_score(run: dict, stream: Stream) -> list[tuple[str, int, int]]:
    """(block type, block index, drift index) to score."""
    C, D, dps = run["block_size"], stream.drift_duration, stream.drift_positions
    out = []
    for a in run["alarms"]:
        hits = [k for k, dp in enumerate(dps) if matches(a, dp, D, C, rule="paper")]
        if hits:
            out.append(("tp", a // C, min(hits, key=lambda k: abs(dps[k] - a))))
    for k, dp in enumerate(dps):
        floor = dps[k - 1] + D + 2 * C if k else C
        for b in range(max(1, (dp - 5 * C) // C), (dp - 2 * C) // C + 1):
            if b * C >= floor:
                out.append(("ctrl", b, k))
    return out


def score_run(run: dict, stream: Stream, field: str = "criticisms") -> tuple[list[dict], int, int]:
    """Rows per (block, target, selection) and the label check (criticisms checked, mismatches).

    field: "criticisms" (against the chunk's own prototypes, the explanation of variant C) or "change_criticisms"
    (against the previous chunk's prototypes, recorded from configs_v1 on)."""
    C = run["block_size"]
    rows, checked, mismatched = [], 0, 0
    for b, crit in enumerate(run[field]):
        for cls, idx in crit.items():
            g = b * C + np.asarray(idx, dtype=int)
            checked += len(g)
            mismatched += int((stream.y[g] != _cls(cls)).sum())
    regions = [changed_region(stream, k) for k in range(len(stream.drift_positions))]
    for btype, b, k in blocks_to_score(run, stream):
        start, dp = b * C, stream.drift_positions[k]
        crit = {_cls(c): list(v) for c, v in run[field][b].items()}
        yb = stream.y[start:start + C]
        targets = {"surprise": surprise(stream, start, C), "novelty": novelty(stream, start, C)}
        if regions[k] is not None:
            post = np.arange(start, start + C) >= dp
            targets["region"] = regions[k][start:start + C] & (post if btype == "tp" else True)
        for target, hit in targets.items():
            for selection in ("all", "top1"):
                chosen = {c: (v if selection == "all" else v[:1]) for c, v in crit.items()}
                obs = sum(int(hit[i]) for v in chosen.values() for i in v)
                mean, var = expected_hits(yb, hit, {c: len(v) for c, v in chosen.items()})
                rows.append({"block_type": btype, "block": b, "drift": k, "target": target, "selection": selection,
                             "n_crit": sum(len(v) for v in chosen.values()), "obs": obs, "exp": mean, "var": var,
                             "base_rate": float(hit.mean())})
    return rows, checked, mismatched


def summarise(rows: list[dict], keys: tuple[str, ...]) -> list[dict]:
    groups: dict[tuple, dict] = {}
    for r in rows:
        g = groups.setdefault(tuple(r[k] for k in keys), {"n_blocks": 0, "n_crit": 0, "obs": 0, "exp": 0.0, "var": 0.0})
        g["n_blocks"] += 1
        for f in ("n_crit", "obs", "exp", "var"):
            g[f] += r[f]
    out = []
    for key, g in sorted(groups.items()):
        out.append({**dict(zip(keys, key)), **g,
                    "lift": g["obs"] / g["exp"] if g["exp"] else math.nan,
                    "z": (g["obs"] - g["exp"]) / math.sqrt(g["var"]) if g["var"] else math.nan})
    return out


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("runs", nargs="+", help="SEED:SETTING:DIR, DIR holding RaceCP run JSONs (*__<stream>.json)")
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--field", default="criticisms", choices=("criticisms", "change_criticisms"))
    args = p.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)

    jobs: dict[tuple[str, int], list[tuple[str, Path]]] = {}
    for spec in args.runs:
        seed, setting, d = spec.split(":", 2)
        for f in sorted(Path(d).glob("*__*.json")):
            jobs.setdefault((f.stem.split("__")[-1], int(seed)), []).append((setting, f))

    all_rows, checks = [], []
    for (name, seed), runs in sorted(jobs.items()):
        loaded = [(setting, json.loads(f.read_text()), f) for setting, f in runs]
        # the last block may run past N_SAMPLES (34 blocks of 3000), so generate as far as any run read
        stream = regenerate(name, seed, max(len(r[args.field]) * r["block_size"] for _, r, _ in loaded))
        for setting, run, f in loaded:
            if run.get("random_seed", 42) != seed or run["stream"] != name:
                sys.exit(f"{f}: seed/stream mismatch")
            rows, checked, mismatched = score_run(run, stream, args.field)
            checks.append({"stream": name, "seed": seed, "setting": setting, "run_id": run.get("run_id"),
                           "criticisms_checked": checked, "label_mismatches": mismatched})
            all_rows += [{"stream": name, "seed": seed, "setting": setting, "run_id": run.get("run_id"), **r}
                         for r in rows]
        print(f"{name} seed {seed}: {len(runs)} runs", file=sys.stderr)

    def write(path: Path, rows: list[dict]) -> None:
        with path.open("w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)

    write(args.out / "label_check.csv", checks)
    write(args.out / "blocks.csv", all_rows)
    write(args.out / "by_stream.csv",
          summarise(all_rows, ("setting", "stream", "block_type", "target", "selection")))
    write(args.out / "by_setting.csv", summarise(all_rows, ("setting", "block_type", "target", "selection")))
    write(args.out / "by_setting_seed.csv",
          summarise(all_rows, ("setting", "seed", "block_type", "target", "selection")))


if __name__ == "__main__":
    main()
