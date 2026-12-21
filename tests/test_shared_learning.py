"""One ARF pass shared by several detectors must give each detector exactly what it gets alone.
Needs river 0.22.0; unit-sized (3 trees, 2400 samples), not a full stream."""
import importlib.metadata
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))

import replicate_racep as rr  # noqa: E402

FIELDS = ("alarms", "TP", "FN", "FP", "metric_trace", "n_prototypes_trace", "n_blocks", "distance_effective", "block_size")


@unittest.skipUnless(importlib.metadata.version("river") == "0.22.0", "needs river 0.22.0")
class SharedLearningTests(unittest.TestCase):
    def setUp(self):
        self._n, rr.N_SAMPLES = rr.N_SAMPLES, 2000

    def tearDown(self):
        rr.N_SAMPLES = self._n

    def test_shared_equals_separate(self):
        base = dict(measure="prototype_reassignment_impact", strategy="total", grace_period=4)
        settings = [
            rr.Setting(explainer="APete", kw_args="alpha=0.05", block_size=100, distance="original", **base),
            rr.Setting(explainer="APete", kw_args="alpha=0.01", block_size=100, distance="tree", **base),
            rr.Setting(explainer="G_KM", kw_args="n_prototypes=2", block_size=100, distance="original", **base),
            rr.Setting(explainer="APete", kw_args="alpha=0.05", block_size=300, distance="tree", **base),
        ]
        shared = rr.run_many("random_tree20", settings, n_trees=3)
        for s, got in zip(settings, shared):
            alone = rr.run_many("random_tree20", [s], n_trees=3)[0]
            for f in FIELDS:
                self.assertEqual(got[f], alone[f], (s, f))
            self.assertAlmostEqual(got["time_total_s"], got["time_learn_s"] + got["time_detect_s"])
        self.assertEqual([r["n_blocks"] for r in shared], [20, 20, 20, 7])  # 2000/300 rounds up, as in the paper script


if __name__ == "__main__":
    unittest.main()
