"""RACE-P + criticism (RaceCP): same PRI and alarms as RACE-P, plus criticism traces and per-part timings.
Needs river 0.22.0; unit-sized (3 trees, 2000 samples), not a full stream."""
import importlib.metadata
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))

import replicate_racep as rr  # noqa: E402

SAME = ("alarms", "TP", "FN", "FP", "metric_trace", "n_prototypes_trace", "n_blocks")
PARTS = {"select_s", "pri_s", "leaves_s", "criticism_s", "criticism5_s", "mmd_s", "explain_s"}


@unittest.skipUnless(importlib.metadata.version("river") == "0.22.0", "needs river 0.22.0")
class RaceCPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._n, rr.N_SAMPLES = rr.N_SAMPLES, 2000
        base = dict(explainer="APete", kw_args="alpha=0.05", block_size=100, measure="prototype_reassignment_impact",
                    strategy="total", grace_period=4, distance="tree")
        cls.plain, cls.crit = rr.run_many("random_tree20", [rr.Setting(**base), rr.Setting(**base, criticism=True)],
                                          n_trees=3)

    @classmethod
    def tearDownClass(cls):
        rr.N_SAMPLES = cls._n

    def test_pri_part_is_unchanged(self):
        for f in SAME:
            self.assertEqual(self.crit[f], self.plain[f], f)
        self.assertNotIn("criticism_trace", self.plain)

    def test_traces_per_block(self):
        n = self.crit["n_blocks"]
        for f in ("criticism_trace", "criticism5_trace", "mmd_trace", "criticisms"):
            self.assertEqual(len(self.crit[f]), n, f)
        # block 0 has no previous prototypes, like PRI
        self.assertIsNone(self.crit["criticism_trace"][0])
        self.assertIsNone(self.crit["mmd_trace"][0])
        self.assertIsNone(self.crit["criticism5_trace"][0])
        for f in ("criticism_trace", "criticism5_trace"):
            self.assertTrue(all(isinstance(v, float) and v >= 0 for v in self.crit[f][1:]), f)

    def test_criticisms_are_block_indices_of_their_class(self):
        for block in self.crit["criticisms"]:
            for cls, idx in block.items():
                self.assertTrue(idx)
                self.assertTrue(all(0 <= i < 100 for i in idx))
                self.assertEqual(len(set(idx)), len(idx))

    def test_change_criticisms_against_previous_prototypes(self):
        cc = self.crit["change_criticisms"]
        self.assertEqual(len(cc), self.crit["n_blocks"])
        self.assertEqual(cc[0], {})  # no previous prototypes yet
        for block, own in zip(cc[1:], self.crit["criticisms"][1:]):
            self.assertEqual(set(block), set(own))  # one entry per class of the block
            for idx in block.values():
                self.assertTrue(idx)
                self.assertTrue(all(0 <= i < 100 for i in idx))
                self.assertEqual(len(set(idx)), len(idx))
        self.assertNotIn("change_criticisms", self.plain)

    def test_part_timings(self):
        t = self.crit["block_timings"]
        self.assertEqual(set(t[5]["parts"]), PARTS)
        self.assertEqual(set(t[0]["parts"]), PARTS - {"pri_s", "criticism_s", "criticism5_s", "mmd_s"})
        for b in t:
            self.assertLessEqual(sum(b["parts"].values()), b["detect_s"] + 1e-6)
        self.assertNotIn("parts", self.plain["block_timings"][5])

    def test_fixed_count_equals_b_when_every_class_had_five_prototypes(self):
        from protree.detectors import RaceCP
        self.assertEqual(RaceCP.FIXED_CRITICISMS, 5)
        self.assertTrue(any(a != b for a, b in zip(self.crit["criticism_trace"][1:], self.crit["criticism5_trace"][1:])))

    def test_needs_tree_distance(self):
        from protree.detectors import RaceCP
        with self.assertRaises(ValueError):
            RaceCP(model=None, distance="l2", measure="prototype_reassignment_impact")


@unittest.skipUnless(importlib.metadata.version("river") == "0.22.0", "needs river 0.22.0")
class RaceCPResetTreeTests(unittest.TestCase):
    """insects_v2 crashed when a block arrived right after ARF had reset a tree (no root: leaf None)."""

    def test_block_after_a_tree_reset(self):
        model = rr.build_arf(3, 42)
        setting = rr.Setting(explainer="APete", kw_args="alpha=0.05", block_size=100,
                             measure="prototype_reassignment_impact", strategy="total", grace_period=4,
                             distance="tree", criticism=True)
        track = rr._Track(setting, model, n_samples=300)
        ds = rr.make_stream("random_tree20", 42)
        for _ in range(2):
            block = ds.take(100)
            for x, y in block:
                model.learn_one(x, y)
            track.feed(block, 0.0)
        model.data[0] = model._new_base_model()  # what ARF does on a drift without a background tree
        track.feed(ds.take(100), 0.0)
        self.assertIsInstance(track.criticism_trace[-1], float)
        self.assertIsInstance(track.mmd_trace[-1], float)
        self.assertTrue(all(track.criticisms[-1].values()))

if __name__ == "__main__":
    unittest.main()
