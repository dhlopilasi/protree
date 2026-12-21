"""PRI with the tree distance looks up the chunk's leaves once, and gives the published value exactly."""
import importlib.metadata
import importlib.util
import unittest

from river import forest

from protree.data.named_stream import NamedStreamGeneratorFactory
from protree.explainers import APete

HAS_IC = importlib.util.find_spec("icecream") is not None


def published_pri(a, b, x, y, explainer):
    """Published formula and implementation: every accuracy looks the leaves of x up again."""
    import numpy as np
    import pandas as pd
    from sklearn.metrics import accuracy_score

    from protree.utils import parse_prototypes

    def acc(p):
        return accuracy_score(y, explainer.predict_with_prototypes(x, p))

    def one_way(p_from, p_to):
        base, p_from, p_to, changes = acc(p_to), parse_prototypes(p_from), parse_prototypes(p_to), []
        for cls, protos in p_from.items():
            for _, proto in protos.iterrows():
                temp = p_to.copy()
                temp[cls] = pd.concat([temp.get(cls, pd.DataFrame()), proto.to_frame().T]).reset_index(drop=True)
                changes.append(np.abs(base - acc(temp)))
        return np.mean(changes) if changes else 0.0

    return (one_way(a, b) + one_way(b, a)) / 2


@unittest.skipUnless(HAS_IC and importlib.metadata.version("river") == "0.22.0", "needs river 0.22.0 and icecream")
class PriLeafReuseTests(unittest.TestCase):
    def _blocks(self, stream):
        ds = NamedStreamGeneratorFactory.create(name=stream)
        model = forest.ARFClassifier(seed=42, n_models=5, leaf_prediction="nba", grace_period=20, delta=0.1)
        previous = None
        for _ in range(8):
            x, y = zip(*ds.take(100))
            for x_, y_ in zip(x, y):
                model.learn_one(x_, y_)
            explainer = APete(model, alpha=0.05)
            current = explainer.select_prototypes(x, y)
            if previous:
                yield previous, current, x, y, explainer
            previous = current

    def test_equals_published_value(self):
        from protree.metrics.compare import prototype_reassignment_impact as pri
        values = []
        for stream in ("rbf1", "mixed1", "stagger1"):
            for args in self._blocks(stream):
                values.append(pri(*args[:4], explainer=args[4]))
                self.assertEqual(values[-1], published_pri(*args))
        self.assertGreater(len(set(values)), 5)

    def test_chunk_leaves_looked_up_once(self):
        from protree.metrics.compare import prototype_reassignment_impact as pri
        *args, explainer = next(self._blocks("rbf1"))
        lookup, sizes = explainer.model.get_leave_indices, []
        explainer.model.get_leave_indices = lambda x: (sizes.append(len(x)), lookup(x))[1]
        pri(*args, explainer=explainer)
        self.assertEqual(sizes.count(100), 1)


if __name__ == "__main__":
    unittest.main()
