import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))

from registry import REGISTRY_FIELDS, append_run, merge_registry, read_registry  # noqa: E402


def row(run_id: str) -> dict:
    r = {k: "" for k in REGISTRY_FIELDS}
    r.update(run_id=run_id, config="cfg", stream="mixed1", status="done")
    return r


class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def test_append_creates_header_and_rejects_duplicate(self):
        p = self.tmp / "sub" / "registry.csv"
        self.assertTrue(append_run(p, row("a")))
        self.assertFalse(append_run(p, row("a")))
        self.assertEqual([r["run_id"] for r in read_registry(p)], ["a"])
        self.assertEqual(p.read_text(encoding="utf-8").splitlines()[0], ",".join(REGISTRY_FIELDS))

    def test_read_missing_registry_is_empty(self):
        self.assertEqual(read_registry(self.tmp / "none.csv"), [])

    def test_merge_adds_only_new(self):
        src, dst = self.tmp / "src.csv", self.tmp / "dst.csv"
        append_run(src, row("a"))
        append_run(src, row("b"))
        append_run(dst, row("a"))
        self.assertEqual(merge_registry(src, dst), 1)
        self.assertEqual([r["run_id"] for r in read_registry(dst)], ["a", "b"])


if __name__ == "__main__":
    unittest.main()
