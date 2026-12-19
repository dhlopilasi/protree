"""Runner tests. run_experiment is replaced by a fake: no ARF stream is ever run locally."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
sys.path.insert(0, str(ROOT))

from river import forest  # noqa: E402

import run_all  # noqa: E402
from registry import read_registry  # noqa: E402
from replicate_racep import build_detector  # noqa: E402

PROBE = ROOT / "experiments" / "configs" / "probe_tree_distance_1000_g40.yaml"


class BuildDetectorTests(unittest.TestCase):
    def test_build_detector_distance(self):
        m = forest.ARFClassifier(n_models=2, seed=1)
        args = ("APete", {}, "prototype_reassignment_impact", "total", 40)
        self.assertEqual(build_detector(m, *args, "original").distance, "l2")
        self.assertEqual(build_detector(m, *args, "tree").distance, "tree")
        self.assertEqual(build_detector(m, *args, "tree").grace_period, 40)


class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.calls = []
        self._orig = run_all.run_experiment

        def fake(stream, explainer_name, kw_args, block_size, n_trees, measure, strategy,
                 grace_period=20, distance="original"):
            self.calls.append((stream, block_size, grace_period, distance))
            return {"stream": stream, "TP": 1, "FN": 0, "FP": 0, "time_total_s": 1.0, "alarms": [5000],
                    "distance_setting": distance}

        run_all.run_experiment = fake

    def tearDown(self):
        run_all.run_experiment = self._orig

    def _main(self):
        return run_all.main(["--config", str(PROBE), "--out", str(self.tmp)])

    def test_run_writes_json_status_registry(self):
        self.assertEqual(self._main(), 0)
        base = self.tmp / "probe_tree_distance_1000_g40"
        j = json.loads((base / "runs" / "probe_tree_distance_1000_g40__mixed1.json").read_text(encoding="utf-8"))
        self.assertEqual((j["role"], j["pairs_with"]), ("reproduced", "paper_racep_apete_1000_dynamic"))
        self.assertEqual(j["run_id"], "probe_tree_distance_1000_g40__mixed1")
        self.assertEqual(len(j["config_hash"]), 12)
        self.assertEqual(len(j["params_hash"]), 12)
        self.assertIn("library_versions", j["provenance"])
        self.assertIn(j["provenance"]["environment"], ("Google Colab", "local"))
        self.assertEqual(self.calls, [("mixed1", 1000, 40, "tree"), ("plane100", 1000, 40, "tree")])
        s = json.loads((base / "status.json").read_text(encoding="utf-8"))
        self.assertEqual((s["done"], s["remaining"], s["current"]), (["mixed1", "plane100"], [], None))
        self.assertEqual(s["config"], "probe_tree_distance_1000_g40")
        reg = read_registry(self.tmp / "registry.csv")
        self.assertEqual(len(reg), 2)
        self.assertEqual(reg[0]["status"], "done")

    def test_resume_skips_and_no_duplicate_registry(self):
        self._main()
        self.calls.clear()
        self._main()
        self.assertEqual(self.calls, [])
        self.assertEqual(len(read_registry(self.tmp / "registry.csv")), 2)

    def test_corrupt_or_stale_json_is_rerun(self):
        self._main()
        runs = self.tmp / "probe_tree_distance_1000_g40" / "runs"
        (runs / "probe_tree_distance_1000_g40__mixed1.json").write_text('{"TP": 1, "trunc', encoding="utf-8")
        stale = json.loads((runs / "probe_tree_distance_1000_g40__plane100.json").read_text(encoding="utf-8"))
        stale["config_hash"] = "000000000000"
        (runs / "probe_tree_distance_1000_g40__plane100.json").write_text(json.dumps(stale), encoding="utf-8")
        self.calls.clear()
        self._main()
        self.assertEqual([c[0] for c in self.calls], ["mixed1", "plane100"])
        self.assertEqual(list(runs.glob("*.tmp")), [])
        json.loads((runs / "probe_tree_distance_1000_g40__mixed1.json").read_text(encoding="utf-8"))

    def test_provenance_has_code_version(self):
        self._main()
        j = json.loads((self.tmp / "probe_tree_distance_1000_g40/runs/probe_tree_distance_1000_g40__mixed1.json")
                       .read_text(encoding="utf-8"))
        self.assertTrue(j["provenance"]["code_version"])

    def test_summary_written_and_importable(self):
        from import_summary import import_summary
        from tables import load_run_group
        self._main()
        base = self.tmp / "probe_tree_distance_1000_g40"
        s = json.loads((base / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual((s["config"], len(s["runs"])), ("probe_tree_distance_1000_g40", 2))
        self.assertNotIn("block_timings", json.dumps(s))
        self.assertEqual(s["runs"][0]["alarms"], [5000])
        out = self.tmp / "imported"
        self.assertEqual(import_summary(base / "summary.json", out), 2)
        g = load_run_group(out, PROBE)
        self.assertEqual((g.cells["mixed1"].tp, g.cells["mixed1"].alarms), (1, (5000,)))
        self.assertEqual(g.provenance["environment"], s["provenance"]["environment"])
        j = json.loads((out / "probe_tree_distance_1000_g40__mixed1.json").read_text(encoding="utf-8"))
        self.assertTrue(j["imported_from_summary"])

    def test_no_table_csv_written(self):
        self._main()
        self.assertEqual(list(self.tmp.rglob("table4_*.csv")), [])


if __name__ == "__main__":
    unittest.main()
