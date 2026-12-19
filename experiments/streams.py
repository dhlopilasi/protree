"""The 12 synthetic streams of the paper's Table 4, in the paper's row order."""

STREAMS = [
    "mixed1", "plane100", "plane1000", "plane5000", "random_tree20", "random_tree500",
    "rbf1", "rbf3000", "sea1", "sine1", "sine500", "stagger1",
]

_BASE = {
    "mixed1": ("Mixed", "1"), "plane100": ("Plane", "100"), "plane1000": ("Plane", "1000"),
    "plane5000": ("Plane", "5000"), "random_tree20": ("Random Tree", "20"),
    "random_tree500": ("Random Tree", "500"), "rbf1": ("RBF", "1"), "rbf3000": ("RBF", "3000"),
    "sea1": ("SEA", "1"), "sine1": ("Sine", "1"), "sine500": ("Sine", "500"), "stagger1": ("STAGGER", "1"),
}

DISPLAY_LATEX = {s: f"{name}$_{{{sub}}}$" if len(sub) > 1 else f"{name}$_{sub}$" for s, (name, sub) in _BASE.items()}
DISPLAY_PLAIN = {s: f"{name}{sub}" for s, (name, sub) in _BASE.items()}

# Number of true drifts per stream (protree.data.named_stream drift_position lengths).
N_DRIFTS = dict(zip(STREAMS, [1, 4, 3, 2, 3, 3, 3, 2, 2, 4, 3, 2]))
