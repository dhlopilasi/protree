"""Render results groups in the layout of the paper's Table 4 (LaTeX, wide CSV, comparisons).

Layout (spec §6.1–6.3): four header rows (Algorithm / Prototype sel. / Chunk size / No. prototypes),
then per group the columns TP FN FP [δ λ α] Time [s]†, one row per stream in paper order.
Paper groups print "—" for time (not reported in the paper) and their parameters verbatim.
"""
from __future__ import annotations

import csv
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from matching import DESCRIPTIONS as MATCH_DESCRIPTIONS
from streams import ALL_STREAMS, DISPLAY_LATEX, DISPLAY_PLAIN, STREAMS
from tables import Cell, Group

HEADER_LABELS = ["Algorithm", "Prototype sel.", "Chunk size", "No. prototypes"]
PARAM_LABEL_PLAIN = {"delta": "δ", "lambda": "λ", "alpha": "α"}
PARAM_LABEL_LATEX = {"delta": "$\\delta$", "lambda": "$\\lambda$", "alpha": "$\\alpha$"}
TIME_PLAIN, TIME_LATEX = "Time [s]†", "Time [s]$^\\dagger$"
NOT_REPORTED = "—"
TIME_NOTE = ("† Time [s]: total wall-clock time per stream (ARF learning + prototype selection + detection); "
             "— = not reported in the paper.")


def _fmt_time(t: float | None) -> str:
    if t is None:
        return NOT_REPORTED
    return str(Decimal(str(t)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def _columns(g: Group) -> list[str]:
    return ["TP", "FN", "FP", *g.param_names, "time"]


def _cell_values(g: Group, c: Cell) -> list[str]:
    return [str(c.tp), str(c.fn), str(c.fp), *(c.params.get(p, "") for p in g.param_names), _fmt_time(c.time_s)]


def _row_streams(groups: list[Group]) -> list[str]:
    """The paper's 12 streams, then each stream outside the paper (e.g. INSECTS) that one of our groups has."""
    return STREAMS + [s for s in ALL_STREAMS if s not in STREAMS and any(s in g.cells for g in groups)]


def _row_values(g: Group, s: str) -> list[str]:
    c = g.cells.get(s)
    if c:
        return _cell_values(g, c)
    if g.role == "paper" and s not in STREAMS:
        return [NOT_REPORTED] * len(_columns(g))  # stream not in the paper
    return [""] * len(_columns(g))


def _header_values(g: Group) -> list[str]:
    return [g.algorithm, g.prototype_sel, g.chunk_size, g.n_prototypes]


def _latex_escape(s: str) -> str:
    return s.replace("&", "\\&").replace("%", "\\%").replace("_", "\\_").replace("#", "\\#")


def build_notes(groups: list[Group]) -> list[str]:
    notes = [TIME_NOTE]
    rules = sorted({g.provenance["match_rule"] for g in groups if g.role != "paper" and "match_rule" in g.provenance})
    notes.extend(MATCH_DESCRIPTIONS[r] for r in rules)
    for g in groups:
        if g.role == "paper":
            continue
        p = g.provenance
        v = p.get("library_versions") or {}
        if v:
            libs = ", ".join(f"{k} {v.get(k, '?')}" for k in ("numpy", "pandas", "river", "scikit-learn"))
        elif p.get("legacy"):
            libs = "library versions not recorded (legacy run)"
        else:
            libs = "library versions missing"
        commit = ", ".join(c.strip()[:7] for c in (p.get("commit") or "?").split(","))
        notes.append(f"{g.group_id}: {p.get('environment', '?')}, Python {p.get('python', '?')}, {libs}, "
                     f"commit {commit}, grace {p.get('grace_period', '?')}, distance {p.get('distance', '?')}; "
                     f"np.in1d→np.isin compatibility fix.")
        notes.extend(f"{g.group_id} deviation: {d}" for d in g.deviations)
    return notes


def to_latex(groups: list[Group]) -> str:
    widths = [len(_columns(g)) for g in groups]
    spec = "l" + "".join("r" * w for w in widths)
    lines = ["\\begin{tabular}{" + spec + "}", "\\toprule"]
    for i, label in enumerate(HEADER_LABELS):
        cells = [f"\\multicolumn{{{w}}}{{c}}{{{_latex_escape(_header_values(g)[i])}}}" for g, w in zip(groups, widths)]
        lines.append(" & ".join([label, *cells]) + " \\\\")
    rules, col = [], 2
    for w in widths:
        rules.append(f"\\cmidrule(lr){{{col}-{col + w - 1}}}")
        col += w
    lines.append(" ".join(rules))
    labels = ["Data stream"]
    for g in groups:
        labels += ["TP", "FN", "FP", *(PARAM_LABEL_LATEX[p] for p in g.param_names), TIME_LATEX]
    lines += [" & ".join(labels) + " \\\\", "\\midrule"]
    for s in _row_streams(groups):
        row = [DISPLAY_LATEX[s]]
        for g in groups:
            row += _row_values(g, s)
        lines.append(" & ".join(row) + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}", ""]
    lines += [_latex_escape(n).replace("†", "$^\\dagger$") + "\\\\" for n in build_notes(groups)]
    return "\n".join(lines) + "\n"


def to_wide_csv(groups: list[Group], path: Path) -> None:
    rows: list[list[str]] = []
    for i, label in enumerate(HEADER_LABELS):
        row = [label]
        for g in groups:
            row += [_header_values(g)[i]] + [""] * (len(_columns(g)) - 1)
        rows.append(row)
    labels = ["Data stream"]
    for g in groups:
        labels += ["TP", "FN", "FP", *(PARAM_LABEL_PLAIN[p] for p in g.param_names), TIME_PLAIN]
    rows.append(labels)
    for s in _row_streams(groups):
        row = [DISPLAY_PLAIN[s]]
        for g in groups:
            row += _row_values(g, s)
        rows.append(row)
    rows.append([])
    rows += [[n] for n in build_notes(groups)]
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as fh:
        csv.writer(fh).writerows(rows)


def compare(ours: Group, ref: Group) -> list[dict]:
    """Per stream "ours (ref)" for TP/FN/FP; '*' marks a differing value; a Total row last."""
    def fmt(a: int, b: int) -> str:
        return f"{a} ({b})" + ("*" if a != b else "")

    rows, tot_o, tot_r = [], [0, 0, 0], [0, 0, 0]
    for s in ALL_STREAMS:
        o, r = ours.cells.get(s), ref.cells.get(s)
        if o is None or r is None:
            continue
        vo, vr = (o.tp, o.fn, o.fp), (r.tp, r.fn, r.fp)
        tot_o = [a + b for a, b in zip(tot_o, vo)]
        tot_r = [a + b for a, b in zip(tot_r, vr)]
        differ = o.alarms is not None and r.alarms is not None and o.alarms != r.alarms
        rows.append({"stream": DISPLAY_PLAIN[s], "TP": fmt(vo[0], vr[0]), "FN": fmt(vo[1], vr[1]),
                     "FP": fmt(vo[2], vr[2]), "mismatch": vo != vr,
                     "note": f"alarms differ: {list(o.alarms)} vs {list(r.alarms)}" if differ else ""})
    rows.append({"stream": "Total", "TP": fmt(tot_o[0], tot_r[0]), "FN": fmt(tot_o[1], tot_r[1]),
                 "FP": fmt(tot_o[2], tot_r[2]), "mismatch": tot_o != tot_r, "note": ""})
    return rows


def compare_markdown(ours: Group, ref: Group) -> str:
    rows = compare(ours, ref)
    n_exact = sum(not r["mismatch"] and not r["note"] for r in rows[:-1])
    out = [f"# {ours.group_id} vs {ref.group_id}", "",
           f"Cells: ours (reference); `*` = differs. Exact streams: {n_exact}/{len(rows) - 1} "
           f"(same TP/FN/FP and, where both groups record them, the same alarm positions).", "",
           "| Data stream | TP | FN | FP | Note |", "|---|---|---|---|---|"]
    out += [f"| {r['stream']} | {r['TP']} | {r['FN']} | {r['FP']} | {r['note']} |" for r in rows]
    out += ["", *build_notes([ours])]
    return "\n".join(out) + "\n"


def match_score(ours: Group, ref: Group) -> dict:
    """How closely ours reproduces ref over TP/FN/FP of the streams both have."""
    exact_streams = exact_cells = abs_error = 0
    for s in STREAMS:
        o, r = ours.cells.get(s), ref.cells.get(s)
        if o is None or r is None:
            continue
        diffs = [abs(a - b) for a, b in zip((o.tp, o.fn, o.fp), (r.tp, r.fn, r.fp))]
        exact_streams += not any(diffs)
        exact_cells += sum(d == 0 for d in diffs)
        abs_error += sum(diffs)
    return {"exact_streams": exact_streams, "exact_cells": exact_cells, "abs_error": abs_error}


def rank_key(score: dict, is_code_default: bool) -> tuple:
    """Best first: most exact streams, then least absolute error, then the code default on ties."""
    return (-score["exact_streams"], score["abs_error"], not is_code_default)


def ranking_markdown(ref: Group, entries: list[tuple[Group, bool]]) -> str:
    rows = sorted(((match_score(g, ref), d, g) for g, d in entries), key=lambda x: rank_key(x[0], x[1]))
    out = [f"# Ranking against {ref.group_id}", "",
           "Order: exact streams (desc), absolute TP/FN/FP error (asc), code default first on ties.", "",
           "| Rank | Config | Exact streams | Exact cells | Abs. error | Code default | Deviations |",
           "|---|---|---|---|---|---|---|"]
    for i, (s, d, g) in enumerate(rows, 1):
        dev = "; ".join(g.deviations) or "—"
        out.append(f"| {i} | {g.group_id} | {s['exact_streams']}/{len(STREAMS)} | {s['exact_cells']} | "
                   f"{s['abs_error']} | {'yes' if d else 'no'} | {dev} |")
    return "\n".join(out) + "\n"
