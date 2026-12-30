import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))

import os  # noqa: E402
import tempfile  # noqa: E402

import insects  # noqa: E402
from explain_quality import (Stream, changed_region, concept_labels, expected_hits, novelty, regenerate,  # noqa: E402
                             score_run, surprise)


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


class NoveltyTest(unittest.TestCase):
    def _stream(self, X, y, scale=False):
        return Stream("s", "flip", np.asarray(X, float), np.asarray(y), [8], 1, [(None, None)], scale)

    def test_far_point_is_novel_near_points_are_not(self):
        # previous block: class 0 on a line 0, 1, 2, 3 (leave-one-out NN distance 1 everywhere)
        X = [[0, 0], [1, 0], [2, 0], [3, 0], [0.5, 0], [2.5, 0], [10, 0], [1.5, 0]]
        stream = self._stream(X, [0] * 8)
        np.testing.assert_array_equal(novelty(stream, 4, 4), [False, False, True, False])

    def test_class_absent_in_previous_block_is_novel(self):
        X = [[0, 0], [1, 0], [2, 0], [3, 0], [0.5, 0], [0.5, 0], [1, 0], [2, 0]]
        stream = self._stream(X, [0, 0, 0, 0, 0, 1, 1, 0])
        np.testing.assert_array_equal(novelty(stream, 4, 4), [False, True, True, False])

    def test_scaled_stream_is_not_dominated_by_a_large_feature(self):
        # feature 1 is 1000x larger but carries only noise; in feature 0 the last point is far out
        rng = np.random.default_rng(0)
        prev = np.c_[rng.normal(0, 1, 50), rng.normal(0, 1000, 50)]
        cur = np.c_[[0.0, 0.1, 8.0], [0.0, 0.0, 0.0]]
        X, y = np.r_[prev, cur], np.zeros(53, int)
        raw = novelty(self._stream(X, y), 50, 3)
        scaled = novelty(self._stream(X, y, scale=True), 50, 3)
        self.assertFalse(raw[2])
        self.assertTrue(scaled[2])
        self.assertEqual(list(surprise(self._stream(X, y, scale=True), 50, 3)), [False] * 3)


class InsectsStreamTest(unittest.TestCase):
    def test_regenerate_reads_the_csv_scaled_with_no_region(self):
        rows = [[float(i + f) for f in range(insects.N_FEATURES)] + [2 + i % 2] for i in range(30)]
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "i.csv"
            f.write_text("\n".join(",".join(str(v) for v in r) for r in rows) + "\n")
            old = os.environ.get("INSECTS_CSV")
            os.environ["INSECTS_CSV"] = str(f)
            try:
                stream = regenerate(insects.NAME, seed=42, n=20)
            finally:
                os.environ.pop("INSECTS_CSV") if old is None else os.environ.__setitem__("INSECTS_CSV", old)
        self.assertEqual((stream.kind, stream.scale, stream.X.shape), ("insects", True, (30, insects.N_FEATURES)))
        np.testing.assert_array_equal(stream.y[:4], [2, 3, 2, 3])
        self.assertEqual(stream.drift_positions, insects.DRIFT_POSITIONS)
        self.assertIsNone(changed_region(stream, 0))


if __name__ == "__main__":
    unittest.main()
