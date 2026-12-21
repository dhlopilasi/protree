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
    def test_first_code_cell_is_config(self):
        first = code_cells()[0]
        self.assertTrue(first.startswith('CONFIG = "'), first)
        name = first.split('"')[1]
        self.assertTrue((CONFIGS / f"{name}.yaml").exists(), name)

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
        self.assertIn("--out {OUT}", next(c for c in code_cells() if "QUEUE = [" in c))
        self.assertIn("{CONFIG}.yaml", run)
        for c in code_cells():
            self.assertNotIn("| tail", c)

    def test_queue_cell_stops_before_free_tier_limit(self):
        queue = next(c for c in code_cells() if "QUEUE = [" in c)
        for name in queue.split("QUEUE = [")[1].split("]")[0].split('"')[1::2]:
            self.assertTrue((CONFIGS / f"{name}.yaml").exists(), name)
        first = code_cells()[0]
        self.assertIn("SESSION_HOURS = ", first)    # deadline fixed at session start, not per config
        self.assertIn("DEADLINE = ", first)
        run = next(c for c in code_cells() if c.startswith("!python -u experiments/run_all.py"))
        self.assertIn("--deadline {DEADLINE}", run)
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
