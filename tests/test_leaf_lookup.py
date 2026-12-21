"""Tree distance needs readable leaves. River >= 0.27 keeps ARF trees in a native backend and leaves
``_root`` empty: every point then looked like it shared one leaf (distance 0), silently.
Unit-sized checks only (3 trees, 400 samples); no ARF stream is run locally."""
import importlib.metadata
import unittest
from pathlib import Path
from types import SimpleNamespace

from river import forest

from protree.data.named_stream import NamedStreamGeneratorFactory
from protree.explainers.utils import predict_leaf_one

ROOT = Path(__file__).resolve().parents[1]
PINNED = "0.22.0"


class LeafLookupTests(unittest.TestCase):
    def test_grown_tree_without_readable_root_raises(self):
        with self.assertRaisesRegex(RuntimeError, "river==0.22.0"):
            predict_leaf_one(SimpleNamespace(_root=None, n_nodes=53), {"x0": 0.1})

    def test_tree_just_reset_by_arf_is_allowed(self):
        self.assertIsNone(predict_leaf_one(SimpleNamespace(_root=None, n_nodes=None), {"x0": 0.1}))

    def test_requirements_pin_river(self):
        self.assertIn(f"river=={PINNED}", (ROOT / "requirements.txt").read_text().split())

    @unittest.skipUnless(importlib.metadata.version("river") == PINNED, f"needs river {PINNED}")
    def test_points_reach_different_leaves(self):
        data = NamedStreamGeneratorFactory.create(name="random_tree20").take(400)
        model = forest.ARFClassifier(seed=42, n_models=3, leaf_prediction="nba", grace_period=20, delta=0.1)
        for x, y in data:
            model.learn_one(x, y)
        leaves = [predict_leaf_one(model, x) for x, _ in data[-100:]]
        for tree in range(3):
            self.assertGreater(len({row[tree] for row in leaves}), 1)


if __name__ == "__main__":
    unittest.main()
