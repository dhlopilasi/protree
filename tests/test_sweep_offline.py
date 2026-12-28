import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))

from derive_grace import alarms_from_trace  # noqa: E402
from sweep_offline import alarms, gammas_for  # noqa: E402


class AlarmsTest(unittest.TestCase):
    TRACE = [None] + [0.1 + 0.01 * (i % 3) for i in range(1, 60)]

    def test_equals_racep_rule_at_k3(self):
        t = list(self.TRACE)
        t[45] = 0.5
        self.assertEqual(alarms(t, 40, 1000, 3.0), alarms_from_trace(t, 40, 1000))

    def test_lower_k_gives_more_alarms(self):
        t = list(self.TRACE)
        t[45] = 0.125
        self.assertEqual(alarms(t, 40, 1000, 3.0), [])
        self.assertEqual(alarms(t, 40, 1000, 1.5), [45000])

    def test_none_in_window_is_ignored(self):
        t = list(self.TRACE)
        t[2] = None
        t[45] = 0.5
        self.assertIn(45000, alarms(t, 4, 1000, 3.0))


if __name__ == "__main__":
    unittest.main()


class GammaGridTest(unittest.TestCase):
    def test_grid_contains_each_configured_gamma(self):
        # chunk 500 -> gamma 80, 1000 -> 40, 2000 -> 20, 3000 -> 13 (same reference samples 20000-40000 or the paper's)
        for chunk, gamma in ((500, 80), (1000, 40), (2000, 20), (3000, 13)):
            self.assertIn(gamma, gammas_for(chunk))
