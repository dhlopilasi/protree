"""TP/FN/FP of a list of alarms against known drifts, by one of two matching rules.

- ``paper``: the definition in Sec. 6.2.1 of the paper. An alarm at t detects the drift starting at t_d
  if t ∈ [t_d − 1.5·C, t_d + D + 1.5·C] (C chunk size, D drift duration).
- ``code``: scripts/experiment-detect-drift.py, which swaps alarm and drift in that test, so the window
  becomes t ∈ [t_d − D − 1.5·C, t_d + 1.5·C]. Recorded run JSONs carry TP/FN/FP by this rule.

The two agree for abrupt drifts (D = 1) and differ for long ones. Alarm positions are chunk starts (i·C),
as in the script. Choice of rule: docs/decisions.md (2026-12-22).
"""
from __future__ import annotations

RULES = ("paper", "code")
DESCRIPTIONS = {
    "paper": "TP/FN/FP of our groups: the paper's definition (Sec. 6.2.1), an alarm at t detects the drift at t_d "
             "if t ∈ [t_d − 1.5·C, t_d + D + 1.5·C].",
    "code": "TP/FN/FP of our groups: the rule of scripts/experiment-detect-drift.py, an alarm at t detects the "
            "drift at t_d if t ∈ [t_d − D − 1.5·C, t_d + 1.5·C].",
}


def matches(alarm: int, drift: int, duration: int, chunk: int, rule: str) -> bool:
    if rule == "paper":
        return drift - 1.5 * chunk <= alarm <= drift + duration + 1.5 * chunk
    if rule == "code":
        return alarm - 1.5 * chunk <= drift <= alarm + duration + 1.5 * chunk
    raise ValueError(f"unknown match rule {rule!r}; expected one of {RULES}")


def score(alarms: list[int], drifts: list[int], duration: int, chunk: int, rule: str = "code") -> tuple[int, int, int]:
    """(TP, FN, FP): TP = drifts with a matching alarm, FP = alarms matching no drift."""
    if rule not in RULES:
        raise ValueError(f"unknown match rule {rule!r}; expected one of {RULES}")
    tp = sum(any(matches(a, d, duration, chunk, rule) for a in alarms) for d in drifts)
    fp = sum(not any(matches(a, d, duration, chunk, rule) for d in drifts) for a in alarms)
    return tp, len(drifts) - tp, fp
