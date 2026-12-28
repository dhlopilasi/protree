import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))

from streams import ALL_STREAMS, DISPLAY_LATEX, DISPLAY_PLAIN, N_DRIFTS, STREAMS  # noqa: E402

REF = ROOT / "docs" / "reference" / "paper_table4.csv"


def _rows():
    with open(REF, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _get(rows, group, stream):
    return next(r for r in rows if r["group_id"] == group and r["stream"] == stream)


class StreamCatalogTests(unittest.TestCase):
    def test_stream_order(self):
        self.assertEqual(STREAMS, ["mixed1", "plane100", "plane1000", "plane5000", "random_tree20",
                                   "random_tree500", "rbf1", "rbf3000", "sea1", "sine1", "sine500", "stagger1"])

    def test_display_names(self):
        self.assertEqual(DISPLAY_LATEX["plane100"], "Plane$_{100}$")
        self.assertEqual(DISPLAY_LATEX["random_tree20"], "Random Tree$_{20}$")
        self.assertEqual(DISPLAY_LATEX["stagger1"], "STAGGER$_1$")
        self.assertEqual(DISPLAY_PLAIN["plane100"], "Plane100")
        self.assertEqual(DISPLAY_PLAIN["random_tree20"], "Random Tree20")
        self.assertEqual(set(DISPLAY_LATEX), set(ALL_STREAMS))
        self.assertEqual(set(DISPLAY_PLAIN), set(ALL_STREAMS))

    def test_n_drifts_match_generators(self):
        from protree.data.named_stream import NamedStreamGeneratorFactory
        for s in STREAMS:
            self.assertEqual(N_DRIFTS[s], len(NamedStreamGeneratorFactory.create(name=s).drift_position), s)


class PaperReferenceTests(unittest.TestCase):
    def test_reference_shape_and_spot_values(self):
        rows = _rows()
        self.assertEqual(len(rows), 60)
        self.assertEqual([_get(rows, "paper_racep_apete_1000_dynamic", "mixed1")[k] for k in ("TP", "FN", "FP")],
                         ["1", "0", "1"])
        self.assertEqual(_get(rows, "paper_racep_apete_1000_dynamic", "rbf3000")["FP"], "10")
        self.assertEqual([_get(rows, "paper_racep_apete_3000_dynamic", "plane5000")[k] for k in ("TP", "FN", "FP")],
                         ["2", "0", "0"])
        self.assertEqual(_get(rows, "paper_page_hinkley_1000", "plane1000")["TP"], "4")  # kept as printed

    def test_group_headers(self):
        rows = _rows()
        head = lambda g: tuple(_get(rows, g, "mixed1")[k] for k in
                               ("algorithm", "prototype_sel", "chunk_size", "n_prototypes"))
        self.assertEqual(head("paper_racep_apete_1000_dynamic"), ("RACE-P", "A-PETE", "1000", "dynamic"))
        self.assertEqual(head("paper_racep_apete_3000_dynamic"), ("RACE-P", "A-PETE", "3000", "dynamic"))
        self.assertEqual(head("paper_racep_apete_1000_5pc"), ("RACE-P", "A-PETE", "1000", "5 per class"))
        self.assertEqual(head("paper_adwin_1000"), ("ADWIN", "n/a", "1000", "n/a"))
        self.assertEqual(head("paper_page_hinkley_1000"), ("Page–Hinkley", "n/a", "1000", "n/a"))

    def test_param_strings_verbatim(self):
        rows = _rows()
        r = _get(rows, "paper_page_hinkley_1000", "mixed1")
        self.assertEqual((r["delta"], r["lambda"], r["alpha"]), (".005", "3.0", ".999"))
        self.assertEqual(_get(rows, "paper_adwin_1000", "mixed1")["delta"], ".030")
        self.assertEqual(_get(rows, "paper_racep_apete_1000_dynamic", "mixed1")["delta"], "")


if __name__ == "__main__":
    unittest.main()
