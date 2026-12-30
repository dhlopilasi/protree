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


class StreamCountTest(unittest.TestCase):
    """A batch on one stream outside the paper (insects_v2) is swept with --n-streams 1; the default stays 12."""

    def _run_dir(self):
        import json
        import tempfile
        d = Path(tempfile.mkdtemp())
        trace = [None] + [0.1 + 0.01 * (i % 3) for i in range(1, 60)]
        trace[45] = 0.5
        run = {"block_size": 1000, "drift_duration": 1, "drift_positions": [45000], "metric_trace": trace,
               "criticism_trace": trace, "mmd_trace": trace, "n_prototypes_trace": [3] * 60}
        (d / "ins_crit__insects_abrupt_imbalanced.json").write_text(json.dumps(run))
        return d

    def test_default_requires_12_streams(self):
        from sweep_offline import main
        d = self._run_dir()
        with self.assertRaises(SystemExit) as e:
            main([f"42:x:{d}", "--out", str(d / "out")])
        self.assertIn("expected 12 streams, found 1", str(e.exception))

    def test_n_streams_one(self):
        import csv
        from sweep_offline import main
        d = self._run_dir()
        main([f"42:x:{d}", "--out", str(d / "out"), "--n-streams", "1"])
        with (d / "out" / "sweep.csv").open() as fh:
            rows = [r for r in csv.DictReader(fh) if r["signal"] == "base" and r["gamma"] == "40" and r["k"] == "3.0"]
        self.assertEqual([(r["TP"], r["FN"], r["n_streams"]) for r in rows], [("1", "0", "1")])
