import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NB = ROOT / "notebooks" / "colab_runner.ipynb"
CONFIGS = ROOT / "experiments" / "configs"


def code_cells() -> list[str]:
    nb = json.loads(NB.read_text(encoding="utf-8"))
    return ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]


class ColabRunnerNotebookTests(unittest.TestCase):
    def _sessions(self) -> dict:
        ns: dict = {}
        exec(code_cells()[0], ns)  # plain assignments only
        return ns

    def test_sessions_split_every_config_once(self):
        """Parallel Colab sessions must never share a config: they would write the same files."""
        ns = self._sessions()
        names = [c for configs in ns["SESSIONS"].values() for c in configs]
        self.assertEqual(len(names), len(set(names)))
        for name in names:
            self.assertTrue((CONFIGS / f"{name}.yaml").exists(), name)
        self.assertEqual(ns["QUEUE"], ns["SESSIONS"][ns["SESSION"]])
        # gamma=40 is derived from the PRI trace of the g20 run, so it needs no session
        expected = {p.stem for p in CONFIGS.glob("sweep_*.yaml") if "_g40_" not in p.stem}
        self.assertEqual(set(names), expected)

    def test_cell_order_mount_clone_install_run(self):
        cells = code_cells()
        idx = {key: next(i for i, c in enumerate(cells) if key in c)
               for key in ("drive.mount", "git clone -b racep-replication-harness", "pip install",
                           "python -u experiments/run_all.py --config")}
        self.assertEqual(sorted(idx, key=idx.get), list(idx))

    def test_run_streams_output(self):
        run = next(c for c in code_cells() if "experiments/run_all.py" in c)
        # Own folder per river version: resume compares only config_hash, so runs made with the
        # incompatible river 0.27 would otherwise be skipped as finished.
        self.assertIn('OUT = "/content/drive/MyDrive/racep_replication/river022"', code_cells()[0])
        self.assertIn("--out {OUT}", run)
        self.assertIn("--out {OUT}", next(c for c in code_cells() if "for c in QUEUE" in c))
        self.assertIn("{c}.yaml", run)
        for c in code_cells():
            self.assertNotIn("| tail", c)

    def test_queue_cell_stops_before_free_tier_limit(self):
        queue = next(c for c in code_cells() if "for c in QUEUE" in c)
        first = code_cells()[0]
        self.assertIn("SESSION_HOURS = ", first)    # deadline fixed at session start, not per config
        self.assertIn("DEADLINE = ", first)
        self.assertIn("--deadline {DEADLINE}", queue)  # one deadline shared by every config in the queue
        self.assertIn("== 3", queue)                # exit 3 = time up -> stop the queue, do not fail
        self.assertIn("drive.flush_and_unmount()", queue)
        self.assertEqual(code_cells()[-1], queue)   # unmount last, after the status cell read Drive

    def test_clones_fork_not_upstream(self):
        joined = "\n".join(code_cells())
        self.assertIn("https://github.com/dhlopilasi/protree.git", joined)
        self.assertNotIn("jkarolczak/protree", joined)


if __name__ == "__main__":
    unittest.main()
