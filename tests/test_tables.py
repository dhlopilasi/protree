import unittest

from tests._fixtures import CFG, PROVENANCE, REFERENCE, full_runs, tmpdir, write_config, write_run

from streams import STREAMS  # noqa: E402  (path set by _fixtures)
from tables import (TableValidationError, load_paper_groups, load_run_group,  # noqa: E402
                    order_groups, validate)

REPRO_1000 = CFG / "repro_apete_1000_g40.yaml"
REPRO_3000 = CFG / "repro_apete_3000_g20.yaml"


class TablesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.paper = load_paper_groups(REFERENCE)
        cls.crit_cfg = write_config(tmpdir(), "repro_apete_1000_g40", name="crit_1000", role="criticism")

    def group(self, cfg, **kw):
        return load_run_group(full_runs(cfg, **kw), cfg)

    def test_paper_match_rule_rescores_recorded_alarms(self):
        # Recorded TP/FN/FP follow the published script; the paper's definition counts alarms during a long drift.
        runs = full_runs(REPRO_1000, streams=["plane5000"], tp=0, fn=2, fp=2, alarms=(47000, 48000),
                         drift_positions=[43000, 75000], drift_duration=5000)
        code = load_run_group(runs, REPRO_1000).cells["plane5000"]
        paper = load_run_group(runs, REPRO_1000, match_rule="paper")
        self.assertEqual((code.tp, code.fn, code.fp), (0, 2, 2))
        c = paper.cells["plane5000"]
        self.assertEqual((c.tp, c.fn, c.fp, c.alarms), (1, 1, 0, (47000, 48000)))
        self.assertEqual(paper.provenance["match_rule"], "paper")

    def test_paper_match_rule_needs_drift_positions(self):
        runs = full_runs(REPRO_1000, streams=["plane5000"], drop=("drift_positions",))
        with self.assertRaises(TableValidationError) as e:
            load_run_group(runs, REPRO_1000, match_rule="paper")
        self.assertIn("drift_positions", str(e.exception))

    def test_paper_groups_loaded_in_order(self):
        self.assertEqual([g.group_id for g in self.paper],
                         ["paper_racep_apete_1000_dynamic", "paper_racep_apete_3000_dynamic",
                          "paper_racep_apete_1000_5pc", "paper_adwin_1000", "paper_page_hinkley_1000"])
        self.assertEqual([g.param_names for g in self.paper],
                         [[], [], [], ["delta"], ["delta", "lambda", "alpha"]])
        self.assertEqual(self.paper[0].role, "paper")
        self.assertEqual(self.paper[0].chunk_size, "1000")
        self.assertEqual(list(self.paper[0].cells), STREAMS)

    def test_paper_time_is_none(self):
        self.assertIsNone(self.paper[0].cells["mixed1"].time_s)
        c = self.paper[0].cells["mixed1"]
        self.assertEqual((c.tp, c.fn, c.fp), (1, 0, 1))

    def test_paper_params_verbatim(self):
        ph = self.paper[4].cells["plane1000"]
        self.assertEqual(ph.params, {"delta": ".010", "lambda": ".3", "alpha": ".997"})

    def test_run_group_fields(self):
        g = self.group(REPRO_1000, time_s=258.65)
        self.assertEqual((g.group_id, g.role, g.algorithm, g.prototype_sel, g.chunk_size, g.n_prototypes),
                         ("repro_apete_1000_g40", "reproduced", "RACE-P", "A-PETE", "1000", "dynamic"))
        self.assertEqual(g.pairs_with, "paper_racep_apete_1000_dynamic")
        self.assertEqual(g.cells["mixed1"].time_s, 258.65)
        self.assertEqual(g.cells["mixed1"].alarms, (5000,))
        self.assertEqual(g.provenance["environment"], "Google Colab")
        self.assertEqual((g.provenance["grace_period"], g.provenance["distance"]), (40, "original"))
        self.assertEqual(g.deviations, ["grace_period=40 from Fig. 4 (code default is 20)"])

    def test_order(self):
        crit = self.group(self.crit_cfg)
        r3 = self.group(REPRO_3000)
        r1 = self.group(REPRO_1000)
        ids = [g.group_id for g in order_groups(self.paper, [crit, r3, r1])]
        self.assertEqual(ids, ["paper_racep_apete_1000_dynamic", "repro_apete_1000_g40", "crit_1000",
                               "paper_racep_apete_3000_dynamic", "repro_apete_3000_g20",
                               "paper_racep_apete_1000_5pc", "paper_adwin_1000", "paper_page_hinkley_1000"])

    def test_missing_stream_rejected(self):
        g = self.group(REPRO_1000, streams=STREAMS[:2] + STREAMS[4:9])  # 7 streams, no plane1000/plane5000
        with self.assertRaises(TableValidationError) as e:
            validate(self.paper + [g])
        self.assertIn("missing streams: plane1000, plane5000", str(e.exception))
        self.assertIn("repro_apete_1000_g40", str(e.exception))

    def test_validate_subset_streams(self):
        g = self.group(CFG / "repeat_apete_1000_g40.yaml")  # mixed1, plane100 only
        validate(self.paper + [g], streams=["mixed1", "plane100"])
        with self.assertRaisesRegex(TableValidationError, "missing streams: plane1000"):
            validate(self.paper + [g])

    def test_valid_table_passes(self):
        validate(order_groups(self.paper, [self.group(REPRO_1000), self.group(REPRO_3000)]))

    def test_tp_fn_checked_for_ours_not_paper(self):
        validate(self.paper)  # Plane1000 Page-Hinkley TP=4 (3 drifts) is the paper's own value
        runs = full_runs(REPRO_1000)
        write_run(runs, REPRO_1000, "mixed1", tp=1, fn=1)
        with self.assertRaisesRegex(TableValidationError, "TP\\+FN != drifts"):
            validate(self.paper + [load_run_group(runs, REPRO_1000)])

    def test_unknown_pairs_with_rejected(self):
        cfg = write_config(tmpdir(), "repro_apete_1000_g40", name="orphan", pairs_with="paper_nope")
        with self.assertRaisesRegex(TableValidationError, "unknown pairs_with: paper_nope"):
            validate(self.paper + [self.group(cfg)])

    def test_mixed_config_hash_rejected(self):
        runs = full_runs(REPRO_1000)
        other = write_config(tmpdir(), "repro_apete_1000_g40", name="other_g20", grace_period=20)
        write_run(runs, other, "mixed1")
        with self.assertRaises(TableValidationError) as e:
            load_run_group(runs, REPRO_1000)
        self.assertIn("mixed configs: ", str(e.exception))
        self.assertIn("other_g20", str(e.exception))
        self.assertIn("repro_apete_1000_g40", str(e.exception))

    def test_same_params_other_config_rejected(self):
        runs = full_runs(REPRO_1000)
        write_run(runs, CFG / "sweep_1000_g40_original_a0.05.yaml", "mixed1", fp=9)  # same params_hash
        with self.assertRaises(TableValidationError) as e:
            load_run_group(runs, REPRO_1000)
        self.assertIn("mixed configs: ", str(e.exception))
        self.assertIn("sweep_1000_g40_original_a0.05", str(e.exception))

    def test_stream_outside_config_rejected(self):
        cfg = CFG / "repeat_apete_1000_g40.yaml"
        runs = full_runs(cfg)
        write_run(runs, cfg, "sine1")
        with self.assertRaisesRegex(TableValidationError, "sine1"):
            load_run_group(runs, cfg)

    def test_corrupt_json_is_validation_error(self):
        runs = full_runs(REPRO_1000)
        (runs / "repro_apete_1000_g40__mixed1.json").write_text('{"stream": "mix', encoding="utf-8")
        with self.assertRaisesRegex(TableValidationError, "unreadable JSON"):
            load_run_group(runs, REPRO_1000)

    def test_same_code_different_commit_accepted(self):
        runs = full_runs(REPRO_1000, provenance=dict(PROVENANCE, code_version="tree:abc"))
        write_run(runs, REPRO_1000, "mixed1", provenance=dict(PROVENANCE, commit="f" * 40, code_version="tree:abc"))
        g = load_run_group(runs, REPRO_1000)
        self.assertIn("fffffff", g.provenance["commit"])
        runs2 = full_runs(REPRO_1000, provenance=dict(PROVENANCE, code_version="tree:abc"))
        write_run(runs2, REPRO_1000, "mixed1", provenance=dict(PROVENANCE, code_version="tree:xyz"))
        with self.assertRaisesRegex(TableValidationError, "provenance differs"):
            load_run_group(runs2, REPRO_1000)

    def test_missing_provenance_rejected(self):
        runs = full_runs(REPRO_1000)
        write_run(runs, REPRO_1000, "mixed1", provenance={"environment": "Google Colab", "python": "3.13",
                                                           "library_versions": {}})
        with self.assertRaisesRegex(TableValidationError, "missing provenance: .*commit"):
            load_run_group(runs, REPRO_1000)

    def test_library_versions_optional_only_for_legacy(self):
        prov = {"commit": "abc", "environment": "Google Colab", "python": "3.13"}
        runs = full_runs(REPRO_1000, provenance=prov, legacy=True)
        self.assertTrue(load_run_group(runs, REPRO_1000).provenance["legacy"])
        runs = full_runs(REPRO_1000, provenance=prov)
        with self.assertRaisesRegex(TableValidationError, "missing provenance: .*library_versions"):
            load_run_group(runs, REPRO_1000)

    def test_inconsistent_provenance_rejected(self):
        runs = full_runs(REPRO_1000)
        write_run(runs, REPRO_1000, "mixed1",
                  provenance={"commit": "ffff", "environment": "Google Colab", "python": "3.13.0",
                              "library_versions": {}})
        with self.assertRaisesRegex(TableValidationError, "provenance differs"):
            load_run_group(runs, REPRO_1000)

    def test_legacy_json_error_mentions_backfill(self):
        runs = full_runs(REPRO_1000, drop=("config_hash", "params_hash", "config"))
        with self.assertRaisesRegex(TableValidationError, "run backfill_legacy.py"):
            load_run_group(runs, REPRO_1000)


if __name__ == "__main__":
    unittest.main()
