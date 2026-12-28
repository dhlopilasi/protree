"""The 12 synthetic streams of the paper's Table 4, in the paper's row order, plus real streams outside the paper."""

STREAMS = [
    "mixed1", "plane100", "plane1000", "plane5000", "random_tree20", "random_tree500",
    "rbf1", "rbf3000", "sea1", "sine1", "sine500", "stagger1",
]

# Not in the paper; never part of "streams: all" (see experiments/insects.py and docs/decisions.md).
EXTRA_STREAMS = ["insects_abrupt_imbalanced"]
ALL_STREAMS = STREAMS + EXTRA_STREAMS

_BASE = {
    "mixed1": ("Mixed", "1"), "plane100": ("Plane", "100"), "plane1000": ("Plane", "1000"),
    "plane5000": ("Plane", "5000"), "random_tree20": ("Random Tree", "20"),
    "random_tree500": ("Random Tree", "500"), "rbf1": ("RBF", "1"), "rbf3000": ("RBF", "3000"),
    "sea1": ("SEA", "1"), "sine1": ("Sine", "1"), "sine500": ("Sine", "500"), "stagger1": ("STAGGER", "1"),
}

DISPLAY_LATEX = {s: f"{name}$_{{{sub}}}$" if len(sub) > 1 else f"{name}$_{sub}$" for s, (name, sub) in _BASE.items()}
DISPLAY_PLAIN = {s: f"{name}{sub}" for s, (name, sub) in _BASE.items()}
DISPLAY_LATEX["insects_abrupt_imbalanced"] = "INSECTS abrupt (imbal.)"
DISPLAY_PLAIN["insects_abrupt_imbalanced"] = "INSECTS abrupt (imbal.)"

# Number of true drifts per stream (protree.data.named_stream drift_position lengths; INSECTS: Souza et al. 2020).
N_DRIFTS = dict(zip(STREAMS, [1, 4, 3, 2, 3, 3, 3, 2, 2, 4, 3, 2]))
N_DRIFTS["insects_abrupt_imbalanced"] = 5
