"""TP/FN/FP matching rules: the published script (code) vs the paper's definition (Sec. 6.2.1)."""
import unittest

import tests._fixtures  # noqa: F401  (puts experiments/ on sys.path)
from matching import RULES, score  # noqa: E402


class MatchingTests(unittest.TestCase):
    def test_rules(self):
        self.assertEqual(RULES, ("paper", "code"))

    def test_alarm_during_a_long_drift(self):
        # Plane5000-like: drift starts at 43 000 and lasts 5000; alarms in chunks 47 and 48 (chunk 1000).
        alarms, drifts = [47000, 48000], [43000]
        self.assertEqual(score(alarms, drifts, 5000, 1000, "paper"), (1, 0, 0))
        self.assertEqual(score(alarms, drifts, 5000, 1000, "code"), (0, 1, 2))

    def test_code_rule_accepts_alarms_long_before_the_drift(self):
        # The published script's window is [t_d - D - 1.5C, t_d + 1.5C].
        self.assertEqual(score([39000], [43000], 5000, 1000, "code"), (1, 0, 0))
        self.assertEqual(score([39000], [43000], 5000, 1000, "paper"), (0, 1, 1))

    def test_rules_agree_for_abrupt_drifts(self):
        alarms, drifts = [41000, 42000, 43000, 44000, 50000], [42900, 55500]
        self.assertEqual(score(alarms, drifts, 1, 1000, "paper"), score(alarms, drifts, 1, 1000, "code"))
        self.assertEqual(score(alarms, drifts, 1, 1000, "paper"), (1, 1, 2))

    def test_window_edges_are_inclusive(self):
        self.assertEqual(score([41500, 44501], [43000], 1, 1000, "paper"), (1, 0, 0))
        self.assertEqual(score([41499], [43000], 1, 1000, "paper"), (0, 1, 1))

    def test_unknown_rule(self):
        with self.assertRaises(ValueError):
            score([1000], [1000], 1, 1000, "other")


if __name__ == "__main__":
    unittest.main()
