import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))

from explain_quality import Stream, concept_labels, expected_hits, regenerate, score_run  # noqa: E402


class ConceptLabelsTest(unittest.TestCase):
    def test_sine_concept_is_attribute_comparison(self):
        X = np.array([[0, 0.1, 0.9, 0.2, 0, 0], [0, 0.8, 0.1, 0.3, 0, 0]])
        np.testing.assert_array_equal(concept_labels("sine", (2, 1), X), [1, 0])

    def test_plane_concept_is_sign_of_projection(self):
        X = np.array([[-1.0, 0.5, 0.0], [1.0, 0.5, 0.0]])
        np.testing.assert_array_equal(concept_labels("plane", np.array([-0.5, 0.5]), X), [1, 0])

    def test_stagger_function_zero_on_one_hot(self):
        # size_0..2, color_0..2, shape_0..2: small red -> 1, medium red -> 0
        X = np.array([[1, 0, 0, 1, 0, 0, 0, 1, 0], [0, 1, 0, 1, 0, 0, 0, 1, 0]])
        np.testing.assert_array_equal(concept_labels("stagger", 0, X), [1, 0])


class ExpectedHitsTest(unittest.TestCase):
    def test_random_stratified_selection_expectation(self):
        y = np.array([0, 0, 0, 0, 1, 1])
        hit = np.array([1, 0, 0, 0, 1, 1], dtype=bool)
        # 2 criticisms of class 0 (hit rate 1/4) and 1 of class 1 (hit rate 1): expected 0.5 + 1
        mean, var = expected_hits(y, hit, {0: 2, 1: 1})
        self.assertAlmostEqual(mean, 1.5)
        # hypergeometric variance for class 0: 2 * 1/4 * 3/4 * (4-2)/(4-1) = 0.25; class 1: 0
        self.assertAlmostEqual(var, 0.25)


class RegenerateTest(unittest.TestCase):
    def test_sine1_concepts_change_at_drift(self):
        stream = regenerate("sine1", seed=42, n=43000)
        self.assertEqual(stream.X.shape, (43000, 6))
        old, new = stream.concepts[0]
        self.assertEqual(old, (3, 2))
        self.assertNotEqual(tuple(new), (3, 2))
        # labels after the drift follow the new concept
        post = slice(42901, 43000)
        np.testing.assert_array_equal(concept_labels("sine", new, stream.X[post]), stream.y[post])


class ScoreFieldTest(unittest.TestCase):
    def test_scores_the_requested_criticism_field(self):
        X = np.arange(40, dtype=float).reshape(20, 2)
        y = np.array([0, 1] * 10)
        stream = Stream("random_tree20", "flip", X, y, [10], 1, [(None, None)])
        run = {"block_size": 5, "alarms": [10], "criticisms": [{"0": [0]}, {"1": [0]}, {"0": [0]}, {"1": [0]}],
               "change_criticisms": [{}, {"1": [0]}, {"0": [0], "1": [3]}, {"1": [2]}]}
        own, checked_own, _ = score_run(run, stream)
        change, checked_change, mism = score_run(run, stream, field="change_criticisms")
        self.assertEqual((checked_own, checked_change, mism), (4, 4, 0))
        self.assertNotEqual([r["n_crit"] for r in own], [r["n_crit"] for r in change])


if __name__ == "__main__":
    unittest.main()
