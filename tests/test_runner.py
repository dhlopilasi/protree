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


class TraceTests(unittest.TestCase):
    def test_run_records_metric_and_prototypes_per_block(self):
        """The PRI trace lets grace_period / const be re-evaluated without rerunning the stream."""
        import replicate_racep as rr

        class FakeDetector:
            distance, drift_detected, metric_value, n = "l2", False, None, 0

            def update(self, x, y):
                self.n += 1
                self.metric_value = None if self.n == 1 else self.n / 1000
                self.prototypes = ({}, {0: [1] * self.n, 1: [1]})

        class FakeModel:
            def learn_one(self, x, y):
                pass

        saved = rr.build_detector, rr.forest.ARFClassifier, rr.N_SAMPLES
        rr.build_detector = lambda *a, **k: FakeDetector()
        rr.forest.ARFClassifier = lambda **k: FakeModel()
        rr.N_SAMPLES = 300
        try:
            r = rr.run_experiment("plane100", "APete", "alpha=0.05", 100, 3, "m", "total")
        finally:
            rr.build_detector, rr.forest.ARFClassifier, rr.N_SAMPLES = saved
        self.assertEqual(r["metric_trace"], [None, 0.002, 0.003])
        self.assertEqual(r["n_prototypes_trace"], [2, 3, 4])
        for field in ("metric_trace", "n_prototypes_trace"):
            self.assertIn(field, run_all.SUMMARY_RUN_FIELDS)


class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.calls, self.kwargs, self.stop_mid_stream = [], [], False
        self._orig = run_all.run_many

        def fake(stream, settings, n_trees, seed=42, **kw):
            self.calls.append((stream, [(s.block_size, s.grace_period, s.distance) for s in settings]))
            self.kwargs.append(kw)
            if self.stop_mid_stream:
                return None
            return [{"stream": stream, "TP": 1, "FN": 0, "FP": 0, "time_total_s": 1.0, "time_wall_s": 2.0,
                     "alarms": [5000], "distance_setting": s.distance} for s in settings]

        run_all.run_many = fake

    def tearDown(self):
        run_all.run_many = self._orig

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
        self.assertEqual(self.calls, [("mixed1", [(1000, 40, "tree")]), ("plane100", [(1000, 40, "tree")])])
        s = json.loads((base / "status.json").read_text(encoding="utf-8"))
        self.assertEqual((s["done"], s["remaining"], s["current"]), (["mixed1", "plane100"], [], None))
        self.assertEqual(s["config"], "probe_tree_distance_1000_g40")
        reg = read_registry(self.tmp / "probe_tree_distance_1000_g40" / "registry.csv")
        self.assertEqual(len(reg), 2)
        self.assertEqual(reg[0]["status"], "done")

    def test_resume_skips_and_no_duplicate_registry(self):
        self._main()
        self.calls.clear()
        self._main()
        self.assertEqual(self.calls, [])
        self.assertEqual(len(read_registry(self.tmp / "probe_tree_distance_1000_g40" / "registry.csv")), 2)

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

    def _main_deadline(self, minutes_left: float):
        import time
        return run_all.main(["--config", str(PROBE), "--out", str(self.tmp),
                             "--deadline", str(time.time() + minutes_left * 60)])

    def test_deadline_too_close_stops_before_any_stream_with_exit_3(self):
        # no finished stream yet -> estimate is DEFAULT_STREAM_MINUTES, which overruns a 10-minute deadline
        self.assertEqual(self._main_deadline(10), run_all.EXIT_TIME_UP)
        self.assertEqual(self.calls, [])
        base = self.tmp / "probe_tree_distance_1000_g40"
        s = json.loads((base / "status.json").read_text(encoding="utf-8"))
        self.assertEqual((s["done"], s["remaining"], s["current"]), ([], ["mixed1", "plane100"], None))
        self.assertFalse((base / "summary.json").exists())  # nothing finished -> no summary

    def test_deadline_with_room_runs_everything(self):
        self.assertEqual(self._main_deadline(run_all.DEFAULT_STREAM_MINUTES + 5), 0)
        self.assertEqual([c[0] for c in self.calls], ["mixed1", "plane100"])

    def test_deadline_estimate_uses_finished_stream_times(self):
        self._main()
        (self.tmp / "probe_tree_distance_1000_g40/runs/probe_tree_distance_1000_g40__plane100.json").unlink()
        self.calls.clear()
        # mixed1 took 1 s, so plane100 fits in 10 minutes even though the default estimate would not
        self.assertEqual(self._main_deadline(10), 0)
        self.assertEqual([c[0] for c in self.calls], ["plane100"])

    def test_streams_run_with_a_checkpoint_per_stream_and_config_set(self):
        self._main()
        ckpts = [kw["checkpoint"] for kw in self.kwargs]
        self.assertEqual([c.parent for c in ckpts], [self.tmp / "_checkpoints"] * 2)
        self.assertTrue(ckpts[0].name.startswith("mixed1__") and ckpts[1].name.startswith("plane100__"))
        self.assertFalse(self.kwargs[0]["should_stop"]())  # no deadline: never stops mid-stream

    def test_stop_mid_stream_at_deadline_returns_exit_3_and_stores_nothing(self):
        self.stop_mid_stream = True
        self.assertEqual(self._main_deadline(run_all.DEFAULT_STREAM_MINUTES + 5), run_all.EXIT_TIME_UP)
        self.assertEqual([c[0] for c in self.calls], ["mixed1"])
        self.assertFalse(self.kwargs[0]["should_stop"]())  # deadline still ahead
        base = self.tmp / "probe_tree_distance_1000_g40"
        s = json.loads((base / "status.json").read_text(encoding="utf-8"))
        self.assertEqual((s["done"], s["remaining"]), ([], ["mixed1", "plane100"]))

    def test_max_minutes_budget_returns_exit_3(self):
        rc = run_all.main(["--config", str(PROBE), "--out", str(self.tmp), "--max_minutes", "1e-9"])
        self.assertEqual(rc, run_all.EXIT_TIME_UP)
        self.assertEqual(self.calls, [])

    def test_several_configs_share_one_pass_and_resume_only_what_is_missing(self):
        other = ROOT / "experiments" / "configs" / "sweep_3000_g20_original_a0.05.yaml"
        argv = ["--config", str(PROBE), str(other), "--out", str(self.tmp), "--streams", "mixed1", "plane100"]
        self.assertEqual(run_all.main(argv), 0)
        both = [(1000, 40, "tree"), (3000, 20, "original")]
        self.assertEqual(self.calls, [("mixed1", both), ("plane100", both)])
        lost = self.tmp / "sweep_3000_g20_original_a0.05/runs/sweep_3000_g20_original_a0.05__plane100.json"
        lost.unlink()
        self.calls.clear()
        self.assertEqual(run_all.main(argv), 0)
        self.assertEqual(self.calls, [("plane100", [(3000, 20, "original")])])
        self.assertTrue(lost.exists())
        s = json.loads((self.tmp / "sweep_3000_g20_original_a0.05/status.json").read_text())
        self.assertEqual((s["done"], s["remaining"]), (["mixed1", "plane100"], []))  # only this session's streams

    def test_no_table_csv_written(self):
        self._main()
        self.assertEqual(list(self.tmp.rglob("table4_*.csv")), [])


if __name__ == "__main__":
    unittest.main()


class CriticismRoleTests(unittest.TestCase):
    def test_role_criticism_runs_racecp_and_reproduced_runs_racep(self):
        tmp = Path(tempfile.mkdtemp())
        cfgs = ROOT / "experiments" / "configs"
        self.assertTrue(run_all.ConfigRun(str(cfgs / "crit_1000_g40_tree_a0.05.yaml"), tmp, None).setting().criticism)
        self.assertFalse(run_all.ConfigRun(str(cfgs / "sweep_1000_g40_tree_a0.05.yaml"), tmp, None).setting().criticism)
