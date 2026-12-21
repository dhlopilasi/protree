import io
import unittest
from contextlib import redirect_stdout

from tests._fixtures import CFG, REFERENCE, ROOT, full_runs, tmpdir, write_run

import make_table  # noqa: E402  (path set by _fixtures)
from config import load_config, params_hash  # noqa: E402
from render import match_score, rank_key  # noqa: E402
from sweep import expand, is_code_default, write_configs  # noqa: E402
from tables import load_paper_groups, load_run_group  # noqa: E402

SPEC = ROOT / "experiments" / "sweeps" / "table4_ambiguity.yaml"


class SweepTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfgs = expand(SPEC)
        cls.by_name = {c.name: c for c in cls.cfgs}
        cls.paper = {g.group_id: g for g in load_paper_groups(REFERENCE)}

    def test_expand_counts(self):
        counts = {}
        for c in self.cfgs:
            counts[c.pairs_with] = counts.get(c.pairs_with, 0) + 1
        self.assertEqual(counts, {"paper_racep_apete_1000_dynamic": 8, "paper_racep_apete_3000_dynamic": 8,
                                  "paper_racep_apete_1000_5pc": 2})

    def test_names_and_hash_unique(self):
        self.assertEqual(len(self.by_name), 18)
        self.assertEqual(len({params_hash(c) for c in self.cfgs}), 18)
        self.assertIn("sweep_1000_g20_tree_a0.01", self.by_name)
        self.assertIn("sweep_3000_g20_original_a0.05", self.by_name)
        self.assertEqual(sorted(n for n in self.by_name if "5pc" in n), ["sweep_5pc_G_KM", "sweep_5pc_SM_A"])

    def test_legacy_equivalence(self):
        self.assertEqual(params_hash(self.by_name["sweep_1000_g40_original_a0.05"]),
                         params_hash(load_config(CFG / "repro_apete_1000_g40.yaml")))
        self.assertEqual(params_hash(self.by_name["sweep_3000_g20_original_a0.05"]),
                         params_hash(load_config(CFG / "repro_apete_3000_g20.yaml")))

    def test_deviations_list_non_defaults(self):
        c = self.by_name["sweep_1000_g40_tree_a0.01"]
        text = " | ".join(c.deviations)
        for s in ("grace_period=40", "distance=tree", "alpha=0.01"):
            self.assertIn(s, text)
        self.assertEqual(self.by_name["sweep_1000_g20_original_a0.05"].deviations, ())
        self.assertTrue(is_code_default(self.by_name["sweep_1000_g20_original_a0.05"]))
        self.assertFalse(is_code_default(self.by_name["sweep_1000_g40_original_a0.05"]))

    def test_grace_13_covers_the_same_samples_as_grace_40(self):
        c = self.by_name["sweep_3000_g13_tree_a0.05"]
        self.assertEqual((c.chunk_size, c.grace_period), (3000, 13))
        text = " | ".join(c.deviations)
        self.assertIn("grace_period=13: about 40 000 samples", text)
        self.assertNotIn("grace_period=13 from Fig. 4", text)

    def test_fixed5_configs(self):
        g = self.by_name["sweep_5pc_G_KM"]
        self.assertEqual((g.explainer, g.kw_args, g.n_prototypes, g.prototype_sel),
                         ("G_KM", "n_prototypes=5", "5 per class", "G_KM"))

    def test_write_configs_roundtrip(self):
        out = tmpdir()
        paths = write_configs([c for c in self.cfgs if c.chunk_size == 3000], out)
        self.assertEqual(len(paths), 8)
        for p in paths:
            self.assertEqual(load_config(p), self.by_name[p.stem])

    def test_match_score(self):
        runs = full_runs(CFG / "repro_apete_1000_g40.yaml", streams=["mixed1"])
        write_run(runs, CFG / "repro_apete_1000_g40.yaml", "mixed1", tp=1, fn=0, fp=3)
        ours = load_run_group(runs, CFG / "repro_apete_1000_g40.yaml")
        self.assertEqual(match_score(ours, self.paper["paper_racep_apete_1000_dynamic"]),
                         {"exact_streams": 0, "exact_cells": 2, "abs_error": 2})

    def test_ranking_order_and_tiebreak(self):
        a = ({"exact_streams": 3, "exact_cells": 20, "abs_error": 9}, False)
        b = ({"exact_streams": 3, "exact_cells": 20, "abs_error": 5}, False)
        c = ({"exact_streams": 3, "exact_cells": 20, "abs_error": 5}, True)
        d = ({"exact_streams": 4, "exact_cells": 10, "abs_error": 50}, False)
        ranked = sorted([a, b, c, d], key=lambda x: rank_key(*x))
        self.assertEqual(ranked, [d, c, b, a])

    def test_cli_rank_against(self):
        cfg_a = CFG / "repro_apete_1000_g40.yaml"
        runs_a = full_runs(cfg_a)
        out = tmpdir()
        with redirect_stdout(io.StringIO()):
            code = make_table.main(["--reference", str(REFERENCE), "--group", str(runs_a), str(cfg_a),
                                    "--rank-against", "paper_racep_apete_1000_dynamic", "--out", str(out)])
        self.assertEqual(code, 0)
        text = (out / "ranking_paper_racep_apete_1000_dynamic.md").read_text(encoding="utf-8")
        self.assertIn("repro_apete_1000_g40", text)
        self.assertIn("grace_period=40 from Fig. 4", text)


if __name__ == "__main__":
    unittest.main()
