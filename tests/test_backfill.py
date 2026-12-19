import json
import unittest

from tests._fixtures import CFG, tmpdir

from backfill_legacy import backfill  # noqa: E402  (path set by _fixtures)
from config import config_hash, load_config, params_hash  # noqa: E402
from render import build_notes  # noqa: E402
from tables import load_run_group  # noqa: E402

REPRO_1000 = CFG / "repro_apete_1000_g40.yaml"


def legacy_json(stream="mixed1", **overrides) -> dict:
    """Shape of the JSONs written by the pre-config run_all.py on Colab."""
    d = {"stream": stream, "explainer": "APete", "explainer_kwargs": {"alpha": "0.05"}, "block_size": 1000,
         "n_trees": 100, "racep_grace_period": 40, "measure": "prototype_reassignment_impact",
         "strategy": "total", "distance_effective": "l2 (original script does not forward --distance)",
         "alarms": [43000, 50000, 60000, 70000], "TP": 1, "FN": 0, "FP": 3, "time_total_s": 258.65,
         "arm": "dynamic_1000",
         "provenance": {"commit": "49528e9aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "uncommitted_changes_in_protree": False,
                        "python": "3.13.5", "command": ["experiments/run_all.py"]}}
    d.update(overrides)
    return d


class BackfillTests(unittest.TestCase):
    def setUp(self):
        self.legacy = tmpdir()
        (self.legacy / "dynamic_1000__mixed1.json").write_text(json.dumps(legacy_json()), encoding="utf-8")
        self.out = tmpdir() / "repro_apete_1000_g40"

    def test_backfill_adds_fields(self):
        self.assertEqual(backfill(self.legacy, REPRO_1000, self.out), 1)
        d = json.loads((self.out / "repro_apete_1000_g40__mixed1.json").read_text(encoding="utf-8"))
        cfg = load_config(REPRO_1000)
        self.assertEqual((d["config"], d["config_hash"], d["params_hash"], d["role"], d["pairs_with"], d["run_id"]),
                         (cfg.name, config_hash(cfg), params_hash(cfg), "reproduced",
                          "paper_racep_apete_1000_dynamic", "repro_apete_1000_g40__mixed1"))
        self.assertIs(d["legacy"], True)
        self.assertEqual(d["provenance"]["library_versions"], {})
        self.assertEqual(d["provenance"]["environment"], "Google Colab")
        self.assertEqual(d["provenance"]["commit"], "49528e9aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa")
        self.assertEqual((d["TP"], d["FN"], d["FP"], d["alarms"]), (1, 0, 3, [43000, 50000, 60000, 70000]))

    def test_backfill_rejects_grace_mismatch(self):
        (self.legacy / "dynamic_1000__plane100.json").write_text(
            json.dumps(legacy_json("plane100", racep_grace_period=20)), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "racep_grace_period"):
            backfill(self.legacy, REPRO_1000, self.out)

    def test_backfill_rejects_kwargs_mismatch(self):
        (self.legacy / "dynamic_1000__mixed1.json").write_text(
            json.dumps(legacy_json(explainer_kwargs={"alpha": "0.01"})), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "explainer_kwargs"):
            backfill(self.legacy, REPRO_1000, self.out)

    def test_backfill_rejects_distance_config(self):
        with self.assertRaisesRegex(ValueError, "distance"):
            backfill(self.legacy, CFG / "probe_tree_distance_1000_g40.yaml", self.out)

    def test_backfill_leaves_source_untouched(self):
        src = self.legacy / "dynamic_1000__mixed1.json"
        before = src.read_bytes()
        backfill(self.legacy, REPRO_1000, self.out)
        self.assertEqual(src.read_bytes(), before)
        self.assertEqual(sorted(p.name for p in self.legacy.iterdir()), ["dynamic_1000__mixed1.json"])

    def test_cli_runs_as_script_without_protree(self):
        import subprocess
        import sys
        from tests._fixtures import ROOT
        r = subprocess.run([sys.executable, str(ROOT / "experiments" / "backfill_legacy.py"),
                            "--legacy", str(self.legacy), "--config", str(REPRO_1000), "--out", str(self.out)],
                           capture_output=True, text=True, cwd=str(tmpdir()))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((self.out / "repro_apete_1000_g40__mixed1.json").exists())

    def test_notes_legacy_versions(self):
        backfill(self.legacy, REPRO_1000, self.out)
        g = load_run_group(self.out, REPRO_1000)
        n = "\n".join(build_notes([g]))
        self.assertIn("library versions not recorded (legacy run)", n)
        self.assertIn("Python 3.13.5", n)
        self.assertNotIn("numpy ?", n)


if __name__ == "__main__":
    unittest.main()
