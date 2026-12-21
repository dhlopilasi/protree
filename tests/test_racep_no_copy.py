"""RACE-P with PRI must not deep-copy the ARF, and dropping the copies must not change any output.
Unit-sized checks only (5 trees, 100-sample blocks); no full ARF stream is run locally."""
import importlib.metadata
import importlib.util
import unittest
from copy import deepcopy

from river import forest

from protree.data.named_stream import NamedStreamGeneratorFactory
from protree.detectors import RaceP
from protree.explainers import APete

PRI = "prototype_reassignment_impact"


class CountingModel:
    copies = 0

    def __deepcopy__(self, memo):
        CountingModel.copies += 1
        return self


class FakeSelector:
    def __init__(self, model):
        self.model = model

    def select_prototypes(self, x, y):
        return {0: [x[0]], 1: [x[1]]}


class OriginalRaceP(RaceP):
    """The explainer update exactly as published (commit a75f4e8)."""

    def _update_explainers(self):
        self.explainers = (
            deepcopy(self.explainers[1]),
            self.prototype_selector(deepcopy(self.model), **self.prototype_selector_kwargs)
        )


@unittest.skipUnless(importlib.util.find_spec("icecream"), "protree.metrics.compare needs icecream")
class NoCopyTests(unittest.TestCase):
    X, Y = [{"a": 0.0}, {"a": 1.0}, {"a": 0.2}], [0, 1, 0]

    def _copies(self, **kw) -> int:
        CountingModel.copies = 0
        det = RaceP(CountingModel(), prototype_selector=FakeSelector, **kw)
        for _ in range(3):
            det.update(self.X, self.Y)
        return CountingModel.copies

    def test_pri_never_copies_the_model(self):
        self.assertEqual(self._copies(measure=PRI), 0)

    def test_other_measures_keep_one_snapshot_per_block(self):
        # cluster measures compare the previous explainer with the current one, so they need the old model
        self.assertEqual(self._copies(measure="rand_index", assign_to="class"), 3)

    @unittest.skipUnless(importlib.metadata.version("river") == "0.22.0", "needs river 0.22.0")
    def test_same_metric_prototypes_and_alarms_as_published_code(self):
        for stream in ("random_tree20", "rbf1"):
            for distance in ("l2", "tree"):
                out = []
                for cls in (OriginalRaceP, RaceP):
                    ds = NamedStreamGeneratorFactory.create(name=stream)
                    model = forest.ARFClassifier(seed=42, n_models=5, leaf_prediction="nba", grace_period=20, delta=0.1)
                    det = cls(model, prototype_selector=APete, prototype_selector_kwargs={"alpha": "0.05"},
                              measure=PRI, distance=distance, grace_period=6)
                    trace = []
                    for _ in range(14):
                        x, y = zip(*ds.take(100))
                        for x_, y_ in zip(x, y):
                            model.learn_one(x_, y_)
                        det.update(x, y)
                        trace.append((det.metric_value, det.prototypes[1], det.drift_detected))
                    out.append(trace)
                self.assertEqual(out[0], out[1], (stream, distance))
                self.assertGreater(len({t[0] for t in out[0]}), 5)  # the metric really varies


if __name__ == "__main__":
    unittest.main()
