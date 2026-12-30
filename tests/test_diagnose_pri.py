import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))

import diagnose_pri  # noqa: E402
from derive_grace import alarms_from_trace  # noqa: E402


def run(trace, drifts, grace=4, block=100):
    return {"run_id": "r", "stream": "s", "block_size": block, "racep_grace_period": grace, "drift_duration": 1,
            "drift_positions": drifts, "metric_trace": trace, "n_prototypes_trace": [2] * len(trace)}


class DiagnosePriTests(unittest.TestCase):
    def test_noisy_reference_hides_a_clear_peak(self):
        # reference blocks 2..3 swing 0..10, the rest is flat at 1; the drift at 1000 peaks at 6: far above the rest,
        # but under the limit set by the noisy reference
        trace = [0, 0, 0, 10] + [1, 1.1, 0.9] * 6 + [6] + [1, 1.1, 0.9] * 4
        rows = diagnose_pri.diagnose(run(trace, [2200]))
        self.assertEqual(len(rows), 1)
        r = rows[0]
        self.assertEqual((r["ref_mean"], r["ref_std"], r["limit"]), (5.0, 5.0, 20.0))
        self.assertEqual((r["peak"], r["peak_block_start"], r["alarm"]), (6.0, 2200, False))
        self.assertEqual(r["rank_rest"], 1.0)
        self.assertGreater(r["z_rest"], 10)
        self.assertLess(r["z_ref"], 1)

    def test_alarm_flag_matches_racep_rule(self):
        trace = [0, 0, 1, 1.2] + [1, 1.1] * 5 + [3] + [1] * 5
        r = diagnose_pri.diagnose(run(trace, [1400]))[0]
        self.assertEqual(r["alarm"], 1400 in alarms_from_trace(trace, 4, 100))

    def test_drift_before_testing_starts_is_skipped(self):
        self.assertEqual(diagnose_pri.diagnose(run([1.0] * 20, [100])), [])

    def test_main_writes_csv(self):
        d = Path(tempfile.mkdtemp())
        f = d / "r.json"
        f.write_text(json.dumps(run([0, 0, 1, 1.2] + [1, 1.1] * 5 + [3] + [1] * 5, [1400])))
        self.assertEqual(diagnose_pri.main([str(f), "--out", str(d / "o.csv")]), 0)
        lines = (d / "o.csv").read_text().splitlines()
        self.assertEqual(lines[0].split(","), diagnose_pri.FIELDS)
        self.assertEqual(len(lines), 2)


if __name__ == "__main__":
    unittest.main()
