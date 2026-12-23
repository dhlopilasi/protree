"""Variants of RACE-P + criticism derived offline from one RaceCP run (no ARF is run)."""
import sys
import tempfile
import unittest
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))

from config import config_hash, load_config  # noqa: E402
from derive_criticism import VARIANTS, derive_variant  # noqa: E402

CONFIGS = ROOT / "experiments" / "configs"
SRC = CONFIGS / "crit_1000_g40_tree_a0.05.yaml"
G = 40  # reference window: blocks 20..39


def trace(spikes: dict[int, float]) -> list:
    t = [None] + [0.1 + 0.01 * (i % 2) for i in range(1, 100)]
    for i, v in spikes.items():
        t[i] = v
    return t


class DeriveCriticismTests(unittest.TestCase):
    def setUp(self):
        c = load_config(SRC)
        pri, crit, mmd = trace({55: 1.0, 77: 1.0}), trace({56: 1.0, 83: 1.0, 92: 1.0}), trace({94: 1.0})
        parts = {"select_s": 1.0, "pri_s": 2.0, "leaves_s": 0.5, "criticism_s": 0.25, "mmd_s": 0.125, "explain_s": 0.0625}
        self.run = {"stream": "plane100", "config": c.name, "config_hash": config_hash(c), "run_id": f"{c.name}__plane100",
                    "alarms": [55000, 77000], "metric_trace": pri, "criticism_trace": crit, "mmd_trace": mmd,
                    "drift_positions": [55500, 77200, 83500, 94000], "drift_duration": 100, "block_size": 1000,
                    "TP": 2, "FN": 2, "FP": 0, "time_learn_s": 1000.0, "time_detect_s": 999.0, "time_total_s": 1999.0,
                    "block_timings": [{"block": 0, "learn_s": 10.0, "detect_s": 1.6,
                                       "parts": {"select_s": 1.0, "leaves_s": 0.5, "explain_s": 0.0625}}]
                    + [{"block": i, "learn_s": 10.0, "detect_s": 4.0, "parts": parts} for i in range(1, 100)],
                    "provenance": {"commit": "x", "code_version": "v"}}
        self.src = Path(tempfile.mkdtemp())
        (self.src / f"{c.name}__plane100.json").write_text(json.dumps(self.run), encoding="utf-8")

    def derive(self, variant: str) -> dict:
        out = Path(tempfile.mkdtemp())
        dst = CONFIGS / f"{variant}_1000_g40_tree_a0.05.yaml"
        self.assertEqual(derive_variant(self.src, SRC, dst, out), 1)
        return json.loads(next(out.glob("*.json")).read_text(encoding="utf-8"))

    def test_variants(self):
        self.assertEqual(set(VARIANTS), {"base", "critA_or", "critA_and", "critB", "critBn", "critBf", "critC", "critMMD"})

    def test_bf_uses_the_fixed_count_trace_and_its_own_time(self):
        self.run["criticism5_trace"] = trace({60: 1.0})
        for b in self.run["block_timings"][1:]:
            b["parts"] = dict(b["parts"], criticism5_s=0.375)
        next(self.src.glob("*.json")).write_text(json.dumps(self.run), encoding="utf-8")
        r = self.derive("critBf")
        self.assertEqual(r["alarms"], [60000])
        self.assertEqual(r["time_detect_s"], 1.5 + 99 * 1.875)  # select + leaves + criticism5

    def counts_driven_run(self):
        """Criticism trace = linear in the previous block's prototype count + tiny noise, one real jump at block 83.
        Counts alternate 10/8 in the reference window and drop to 2 for block 60 only."""
        n = [10 if i % 4 < 2 else 8 for i in range(100)]
        n[60] = 2
        crit = [None] + [0.9 - 0.05 * n[i - 1] + 0.002 * (i % 3) for i in range(1, 100)]
        crit[83] += 0.3
        self.run.update(n_prototypes_trace=n, criticism_trace=crit)
        next(self.src.glob("*.json")).write_text(json.dumps(self.run), encoding="utf-8")

    def test_bn_adjusts_for_the_previous_prototype_count(self):
        self.counts_driven_run()
        self.assertIn(61000, self.derive("critB")["alarms"])  # the count drop alone fires plain B
        r = self.derive("critBn")
        self.assertEqual(r["alarms"], [83000])
        self.assertEqual(r["time_detect_s"], self.derive("critB")["time_detect_s"])

    def test_bn_equals_b_when_counts_are_constant_in_the_window(self):
        self.run["n_prototypes_trace"] = [10] * 100
        next(self.src.glob("*.json")).write_text(json.dumps(self.run), encoding="utf-8")
        self.assertEqual(self.derive("critBn")["alarms"], self.derive("critB")["alarms"])

    def test_baseline_is_pri_with_pri_time(self):
        r = self.derive("base")
        self.assertEqual((r["alarms"], r["role"], r["config"]), ([55000, 77000], "reproduced", "base_1000_g40_tree_a0.05"))
        self.assertEqual(r["time_detect_s"], 1.0 + 99 * 3.0)
        self.assertEqual(r["time_total_s"], 1000.0 + r["time_detect_s"])
        self.assertEqual(r["derived_from"], "crit_1000_g40_tree_a0.05__plane100")

    def test_b_uses_the_criticism_trace(self):
        r = self.derive("critB")
        self.assertEqual(r["alarms"], [56000, 83000, 92000])
        self.assertEqual((r["TP"], r["FN"], r["FP"]), (2, 2, 1))  # recorded scores use the script's rule
        self.assertEqual(r["time_detect_s"], 1.5 + 99 * 1.75)

    def test_a_or_and(self):
        self.assertEqual(self.derive("critA_or")["alarms"], [55000, 56000, 77000, 83000, 92000])
        self.assertEqual(self.derive("critA_and")["alarms"], [])
        self.assertEqual(self.derive("critA_or")["time_detect_s"], 1.5 + 99 * 3.75)

    def test_c_keeps_pri_alarms_and_adds_explanation_time(self):
        r = self.derive("critC")
        self.assertEqual(r["alarms"], [55000, 77000])
        self.assertEqual(r["time_detect_s"], 1.5625 + 99 * 3.5625)

    def test_mmd_ablation(self):
        self.assertEqual(self.derive("critMMD")["alarms"], [94000])

    def test_refuses_trace_that_does_not_reproduce_recorded_alarms(self):
        self.run["alarms"] = [55000]
        next(self.src.glob("*.json")).write_text(json.dumps(self.run), encoding="utf-8")
        with self.assertRaises(ValueError):
            self.derive("critB")


if __name__ == "__main__":
    unittest.main()
