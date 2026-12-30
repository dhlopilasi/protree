"""INSECTS abrupt (imbalanced) stream support. Uses a tiny CSV fixture: the real file is never read in tests."""
import dataclasses
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
sys.path.insert(0, str(ROOT))

import insects  # noqa: E402
import run_all  # noqa: E402
from config import load_config  # noqa: E402
from replicate_racep import N_SAMPLES, Setting, _Track, make_stream, track_samples  # noqa: E402
from streams import ALL_STREAMS, DISPLAY_LATEX, DISPLAY_PLAIN, N_DRIFTS, STREAMS  # noqa: E402

NAME = "insects_abrupt_imbalanced"
CFG = ROOT / "experiments" / "configs"
PAPER_DRIFTS = [83859, 128651, 182320, 242883, 268380]  # Souza et al. 2020, Table 2


def _fixture_csv(n_rows: int = 5) -> Path:
    """n_rows rows of 33 features + an integer label, without header (the repository's format)."""
    path = Path(tempfile.mkdtemp()) / "abrupt_imbalanced.csv"
    labels = [2, 12, 3, 11, 5, 4]
    lines = [",".join([f"{r + c / 10:.1f}" for c in range(33)] + [str(labels[r % len(labels)])])
             for r in range(n_rows)]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


class CatalogTests(unittest.TestCase):
    def test_insects_is_extra_stream_not_a_paper_stream(self):
        self.assertIn(NAME, ALL_STREAMS)
        self.assertNotIn(NAME, STREAMS)
        self.assertEqual(ALL_STREAMS[:12], STREAMS)

    def test_drifts_and_names(self):
        self.assertEqual(N_DRIFTS[NAME], 5)
        self.assertEqual(insects.DRIFT_POSITIONS, PAPER_DRIFTS)
        self.assertEqual(insects.N_ROWS, 355275)
        self.assertEqual(DISPLAY_PLAIN[NAME], "INSECTS abrupt (imbal.)")
        self.assertIn(NAME, DISPLAY_LATEX)


class StreamTests(unittest.TestCase):
    def test_take_reads_rows_in_file_order_with_int_keys_and_raw_labels(self):
        s = insects.InsectsStream(_fixture_csv(5))
        first = s.take(2)
        self.assertEqual(len(first), 2)
        x, y = first[0]
        self.assertEqual(sorted(x), list(range(33)))
        self.assertAlmostEqual(x[0], 0.0)
        self.assertAlmostEqual(x[32], 3.2)
        self.assertEqual(y, 2)
        self.assertEqual(first[1][1], 12)
        self.assertEqual([y for _, y in s.take(10)], [3, 11, 5])  # continues, stops at the end
        self.assertEqual(s.take(1), [])

    def test_stream_metadata(self):
        s = insects.InsectsStream(_fixture_csv(4))
        self.assertEqual(len(s), 4)
        self.assertEqual(s.drift_position, PAPER_DRIFTS)
        self.assertEqual(s.drift_duration, 1)

    def test_rejects_wrong_column_count(self):
        bad = Path(tempfile.mkdtemp()) / "bad.csv"
        bad.write_text("1,2,3\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            insects.InsectsStream(bad)

    def test_verify_checks_sha256(self):
        path = _fixture_csv(3)
        good = hashlib.sha256(path.read_bytes()).hexdigest()
        insects.verify(path, good)
        with self.assertRaises(ValueError):
            insects.verify(path, "0" * 64)


class RunnerTests(unittest.TestCase):
    def test_make_stream_dispatch(self):
        s = make_stream(NAME, seed=42, insects_path=_fixture_csv(3))
        self.assertIsInstance(s, insects.InsectsStream)
        self.assertEqual(make_stream("sea1", seed=42).drift_position, [55000, 78500])

    def test_track_samples_whole_blocks_of_a_finite_stream(self):
        self.assertEqual(track_samples(None, 1000), N_SAMPLES)  # synthetic: unchanged
        self.assertEqual(track_samples(355275, 1000), 355000)
        self.assertEqual(track_samples(355275, 3000), 354000)
        self.assertEqual(track_samples(355275, 500), 355000)

    def test_track_done_uses_its_sample_budget(self):
        from river import forest
        model = forest.ARFClassifier(n_models=1, seed=1)
        t = _Track(Setting("APete", "alpha=0.05", 1000, "prototype_reassignment_impact", "total"), model, 2000)
        self.assertFalse(t.done)
        t.timings = [{}, {}]
        self.assertTrue(t.done)


class ConfigTests(unittest.TestCase):
    def test_config_may_name_insects_and_all_still_means_paper_streams(self):
        src = ROOT / "experiments" / "configs" / "crit_10pc_g40_G_KM_tree.yaml"
        cfg = load_config(src)
        self.assertEqual(cfg.streams, tuple(STREAMS))
        text = src.read_text(encoding="utf-8").replace("streams: all", f"streams: [{NAME}]")
        dst = Path(tempfile.mkdtemp()) / "c.yaml"
        dst.write_text(text, encoding="utf-8")
        self.assertEqual(dataclasses.replace(load_config(dst)).streams, (NAME,))

    def test_run_all_accepts_insects_stream_name(self):
        out = Path(tempfile.mkdtemp())
        calls = []
        orig = run_all.run_many
        run_all.run_many = lambda stream, settings, n_trees, seed, **kw: calls.append(stream) or []
        try:
            run_all.main(["--config", str(ROOT / "experiments" / "configs" / "crit_10pc_g40_G_KM_tree.yaml"),
                          "--out", str(out), "--streams", NAME])
        finally:
            run_all.run_many = orig
        self.assertEqual(calls, [])  # the config does not list insects, so nothing runs, but no argparse error


class TableTests(unittest.TestCase):
    """Table 4-format outputs for INSECTS (batch insects_v2): the paper has no INSECTS row, so its cells read "—"."""

    def _make(self, streams):
        import csv
        import io
        from contextlib import redirect_stdout

        sys.path.insert(0, str(ROOT / "tests"))
        from tests._fixtures import REFERENCE, full_runs, tmpdir
        import make_table

        base = CFG / "base_ins_1000_g40_tree_a0.05.yaml"
        crit = CFG / "critB_ins_1000_g40_tree_a0.05.yaml"
        args = ["--reference", str(REFERENCE), "--streams", *streams]
        for c in (base, crit):
            args += ["--group", str(full_runs(c, alarms=(83000,), drift_positions=PAPER_DRIFTS)), str(c)]
        out = tmpdir() / "out"
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = make_table.main(args + ["--out", str(out)])
        rows = []
        if code == 0:
            with (out / "table4_wide.csv").open(encoding="utf-8-sig") as fh:
                rows = list(csv.reader(fh))
        return code, buf.getvalue(), out, rows

    def test_table_for_a_stream_outside_the_paper(self):
        code, log, out, rows = self._make([NAME])
        self.assertEqual(code, 0, log)
        row = next(r for r in rows if r and r[0] == DISPLAY_PLAIN[NAME])
        paper_cols = [i for i, v in enumerate(rows[0]) if v == "RACE-P"][:1]
        self.assertTrue(paper_cols)
        self.assertEqual(row[paper_cols[0]:paper_cols[0] + 3], ["—", "—", "—"])  # paper group 1 (no INSECTS)
        self.assertIn("1", row)  # our TP (1 of 5 drifts: alarm 83000 matches drift 83859)
        self.assertIn("INSECTS", (out / "compare_critB_ins_1000_g40_tree_a0.05.md").read_text("utf-8"))
        self.assertIn("INSECTS", (out / "table4.tex").read_text("utf-8"))
        self.assertEqual(sum(1 for r in rows if r and r[0] in (DISPLAY_PLAIN[s] for s in STREAMS)), 12)

    def test_paper_streams_still_required_of_our_groups(self):
        code, log, _, _ = self._make([NAME, "mixed1"])
        self.assertEqual(code, 1)
        self.assertIn("base_ins_1000_g40_tree_a0.05: missing streams: mixed1", log)
        self.assertNotIn("paper_racep_apete_1000_dynamic: missing streams", log)


if __name__ == "__main__":
    unittest.main()
