import csv
import io
import unittest
from contextlib import redirect_stdout

from tests._fixtures import CFG, REFERENCE, full_runs, tmpdir, write_config, write_run

import make_table  # noqa: E402  (path set by _fixtures)
from render import HEADER_LABELS, build_notes, compare, to_latex, to_wide_csv  # noqa: E402
from streams import STREAMS  # noqa: E402
from tables import load_paper_groups, load_run_group, order_groups  # noqa: E402

REPRO_1000 = CFG / "repro_apete_1000_g40.yaml"


class RenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.paper = load_paper_groups(REFERENCE)
        cls.paper_1000 = cls.paper[0]
        runs = full_runs(REPRO_1000, time_s=258.65)
        write_run(runs, REPRO_1000, "mixed1", tp=1, fn=0, fp=3, time_s=258.65, alarms=(43000, 50000, 60000, 70000))
        cls.repro_runs = runs
        cls.repro = load_run_group(runs, REPRO_1000)

    def test_latex_header_rows(self):
        tex = to_latex(order_groups(self.paper, [self.repro]))
        for label in HEADER_LABELS:
            self.assertIn(label, tex)
        self.assertIn("Time [s]$^\\dagger$", tex)
        self.assertIn("\\multicolumn{4}{c}{RACE-P}", tex)
        self.assertIn("\\cmidrule", tex)
        self.assertIn("$\\delta$", tex)

    def test_latex_first_row(self):
        tex = to_latex(order_groups(self.paper, [self.repro]))
        line = next(ln for ln in tex.splitlines() if ln.startswith("Mixed$_1$"))
        self.assertTrue(line.startswith("Mixed$_1$ & 1 & 0 & 1 & — & 1 & 0 & 3 & 258.7"), line)

    def test_latex_rows_in_paper_order(self):
        tex = to_latex(self.paper)
        starts = [ln.split(" & ")[0] for ln in tex.splitlines() if " & " in ln and ln.endswith("\\\\")]
        self.assertEqual(starts[-12:][0], "Mixed$_1$")
        self.assertEqual(starts[-1], "STAGGER$_1$")

    def test_latex_keeps_param_strings(self):
        tex = to_latex(self.paper)
        self.assertIn(".030", tex)
        self.assertIn("3.0", tex)
        self.assertIn(".997", tex)

    def test_wide_csv_layout(self):
        p = tmpdir() / "t.csv"
        to_wide_csv(order_groups(self.paper, [self.repro]), p)
        self.assertTrue(p.read_bytes().startswith(b"\xef\xbb\xbf"))
        rows = list(csv.reader(io.StringIO(p.read_text(encoding="utf-8-sig"))))
        self.assertEqual([r[0] for r in rows[:5]], HEADER_LABELS + ["Data stream"])
        self.assertEqual(rows[5][0], "Mixed1")
        self.assertEqual(rows[16][0], "STAGGER1")
        self.assertEqual(rows[4][1:6], ["TP", "FN", "FP", "Time [s]†", "TP"])
        self.assertEqual(rows[5][1:9], ["1", "0", "1", "—", "1", "0", "3", "258.7"])
        self.assertEqual(rows[0][1], "RACE-P")
        self.assertEqual(rows[17], [])
        self.assertTrue(rows[18][0].startswith("† Time [s]"))
        self.assertIn("δ", rows[4])

    def test_compare_marks_mismatch_and_totals(self):
        rows = compare(self.repro, self.paper_1000)
        self.assertEqual((rows[0]["stream"], rows[0]["TP"], rows[0]["FN"], rows[0]["FP"]),
                         ("Mixed1", "1 (1)", "0 (0)", "3 (1)*"))
        self.assertTrue(rows[0]["mismatch"])
        self.assertEqual(rows[0]["note"], "")
        self.assertEqual(rows[-1]["stream"], "Total")
        self.assertEqual(len(rows), len(STREAMS) + 1)

    def test_compare_alarms_differ(self):
        runs = full_runs(REPRO_1000)
        write_run(runs, REPRO_1000, "mixed1", tp=1, fn=0, fp=3, alarms=(43000,))
        rows = compare(load_run_group(runs, REPRO_1000), self.repro)
        self.assertIn("alarms differ", rows[0]["note"])
        self.assertEqual(rows[1]["note"], "")

    def test_notes_mention_colab_and_fix(self):
        notes = build_notes([self.paper_1000, self.repro])
        self.assertEqual(notes[0], "† Time [s]: total wall-clock time per stream (ARF learning + prototype "
                                   "selection + detection); — = not reported in the paper.")
        n = "\n".join(notes)
        self.assertIn("Google Colab", n)
        self.assertIn("np.in1d→np.isin", n)
        self.assertIn("grace 40, distance original", n)
        self.assertIn("commit 0123456", n)
        self.assertIn("grace_period=40 from Fig. 4", n)
        self.assertNotIn("paper_racep_apete_1000_dynamic:", n)

    def test_notes_name_the_match_rule(self):
        runs = full_runs(REPRO_1000, streams=["plane5000"], alarms=(47000,), drift_positions=[43000, 75000],
                         drift_duration=5000)
        paper_rule = load_run_group(runs, REPRO_1000, match_rule="paper")
        n = "\n".join(build_notes([self.paper_1000, paper_rule]))
        self.assertIn("TP/FN/FP of our groups: the paper's definition (Sec. 6.2.1)", n)
        self.assertIn("t ∈ [t_d − 1.5·C, t_d + D + 1.5·C]", n)
        self.assertNotIn("experiment-detect-drift.py", "\n".join(build_notes([self.paper_1000, paper_rule])))
        self.assertIn("experiment-detect-drift.py", "\n".join(build_notes([self.paper_1000, self.repro])))

    def test_cli_match_rule_default_is_paper(self):
        runs = full_runs(REPRO_1000)
        out = tmpdir() / "out"
        with redirect_stdout(io.StringIO()):
            code = make_table.main(["--reference", str(REFERENCE), "--streams", "mixed1",
                                    "--group", str(runs), str(REPRO_1000), "--out", str(out)])
        self.assertEqual(code, 0)
        self.assertIn("the paper's definition", (out / "compare_repro_apete_1000_g40.md").read_text("utf-8"))
        out2 = tmpdir() / "out"
        with redirect_stdout(io.StringIO()):
            make_table.main(["--reference", str(REFERENCE), "--streams", "mixed1", "--match-rule", "code",
                             "--group", str(runs), str(REPRO_1000), "--out", str(out2)])
        self.assertIn("experiment-detect-drift.py", (out2 / "compare_repro_apete_1000_g40.md").read_text("utf-8"))

    def test_cli_writes_outputs(self):
        out = tmpdir() / "out"
        crit = write_config(tmpdir(), "repro_apete_1000_g40", name="crit_1000", role="criticism")
        crit_runs = full_runs(crit)
        with redirect_stdout(io.StringIO()):
            code = make_table.main(["--reference", str(REFERENCE), "--group", str(self.repro_runs), str(REPRO_1000),
                                    "--group", str(crit_runs), str(crit), "--out", str(out)])
        self.assertEqual(code, 0)
        for name in ("table4.tex", "table4_wide.csv", "compare_repro_apete_1000_g40.md", "compare_crit_1000.md"):
            self.assertTrue((out / name).exists(), name)
        self.assertIn("paper_racep_apete_1000_dynamic", (out / "compare_repro_apete_1000_g40.md").read_text("utf-8"))
        self.assertIn("vs repro_apete_1000_g40", (out / "compare_crit_1000.md").read_text("utf-8"))

    def test_cli_pair_writes_compare(self):
        rep_cfg = CFG / "repeat_apete_1000_g40.yaml"
        rep_runs = full_runs(rep_cfg)
        write_run(rep_runs, rep_cfg, "mixed1", tp=1, fn=0, fp=3, alarms=(43000,))
        out = tmpdir() / "out"
        with redirect_stdout(io.StringIO()):
            code = make_table.main(["--reference", str(REFERENCE), "--streams", "mixed1", "plane100",
                                    "--group", str(rep_runs), str(rep_cfg),
                                    "--group", str(self.repro_runs), str(REPRO_1000),
                                    "--pair", "repeat_apete_1000_g40", "repro_apete_1000_g40", "--out", str(out)])
        self.assertEqual(code, 0)
        text = (out / "compare_repeat_apete_1000_g40_vs_repro_apete_1000_g40.md").read_text("utf-8")
        self.assertIn("alarms differ", text)
        self.assertIn("Exact streams: 1/2", text)
        self.assertNotIn("Plane1000", text)

    def test_cli_exit_code_on_invalid(self):
        runs = full_runs(REPRO_1000, streams=STREAMS[:7])
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = make_table.main(["--reference", str(REFERENCE), "--group", str(runs), str(REPRO_1000),
                                    "--out", str(tmpdir())])
        self.assertEqual(code, 1)
        self.assertIn("missing streams: ", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
