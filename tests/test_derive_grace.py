import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))

from config import config_hash, load_config  # noqa: E402
from derive_grace import alarms_from_trace, derive  # noqa: E402

CONFIGS = ROOT / "experiments" / "configs"
SRC, DST = CONFIGS / "sweep_1000_g20_tree_a0.05.yaml", CONFIGS / "sweep_1000_g40_tree_a0.05.yaml"


class DeriveGraceTests(unittest.TestCase):
    def test_reference_window_and_threshold(self):
        # gamma=4: window = blocks 2,3 -> mean 1.5, std 0.5, threshold 3.0 (strict)
        self.assertEqual(alarms_from_trace([None, 9, 1, 2, 3.0, 3.1, 0], 4, 1000), [5000])

    def _run(self, trace, alarms):
        c = load_config(SRC)
        return {"stream": "plane100", "config": c.name, "config_hash": config_hash(c), "run_id": f"{c.name}__plane100",
                "alarms": alarms, "metric_trace": trace, "n_prototypes_trace": [2] * len(trace),
                "drift_positions": [55500, 77200, 83500, 94000], "TP": 0, "FN": 4, "FP": 0, "time_total_s": 10.0,
                "time_learn_s": 9.0, "time_detect_s": 1.0, "provenance": {"commit": "x", "code_version": "v"}}

    def test_derived_run_is_scored_and_labelled(self):
        # flat reference; spikes at the chunks observed on Plane100 (paper: 4/0/1)
        spikes = (55, 56, 77, 82, 83, 84, 92, 94)
        trace = [None] + [0.05 if i in spikes else 0.002 + 0.001 * (i % 2) for i in range(1, 100)]
        with tempfile.TemporaryDirectory() as t:
            src, out = Path(t) / "src", Path(t) / "out"
            src.mkdir()
            (src / "r.json").write_text(json.dumps(self._run(trace, [s * 1000 for s in spikes])))
            self.assertEqual(derive(src, SRC, DST, out), 1)
            d = json.loads((out / "sweep_1000_g40_tree_a0.05__plane100.json").read_text())
        self.assertEqual((d["TP"], d["FN"], d["FP"]), (4, 0, 1))
        self.assertEqual(d["config_hash"], config_hash(load_config(DST)))
        self.assertEqual(d["derived_from"], "sweep_1000_g20_tree_a0.05__plane100")
        self.assertEqual(d["time_total_s"], 10.0)

    def test_refuses_trace_that_does_not_reproduce_recorded_alarms(self):
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "r.json").write_text(json.dumps(self._run([None] + [0.0] * 99, [55000])))
            with self.assertRaisesRegex(ValueError, "recorded alarms"):
                derive(Path(t), SRC, DST, Path(t) / "out")

    def test_refuses_configs_that_differ_in_more_than_grace(self):
        with self.assertRaisesRegex(ValueError, "grace_period"):
            derive(Path("."), SRC, CONFIGS / "sweep_1000_g40_original_a0.05.yaml", Path("x"))


if __name__ == "__main__":
    unittest.main()
