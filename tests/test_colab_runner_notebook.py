import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))

from streams import STREAMS  # noqa: E402

NB = ROOT / "notebooks" / "colab_runner.ipynb"
CONFIGS = ROOT / "experiments" / "configs"


def code_cells() -> list[str]:
    nb = json.loads(NB.read_text(encoding="utf-8"))
    return ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]


class ColabRunnerNotebookTests(unittest.TestCase):
    def _first_cell(self) -> dict:
        ns: dict = {}
        exec(code_cells()[0], ns)  # plain assignments only
        return ns

    def test_sessions_split_every_stream_once(self):
        """Parallel sessions must never share a stream or an output folder."""
        ns = self._first_cell()
        streams = [s for part in ns["SESSIONS"].values() for s in part]
        self.assertEqual(sorted(streams), sorted(STREAMS))
        self.assertEqual(ns["OUT"],
                         f"/content/drive/MyDrive/racep_replication/seeds_v1/seed{ns['SEED']}/s{ns['SESSION']}")

    def test_runs_the_three_criticism_configs_of_the_chosen_seed(self):
        # current batch seeds_v1: crit_* repeated with seed 1 and 2 (seed 42 = crit_v1/crit_v2)
        ns = self._first_cell()
        self.assertIn(ns["SEED"], (1, 2))
        expected = {f"crit_{s}_s{ns['SEED']}" for s in ("1000_g40_tree_a0.05", "3000_g13_tree_a0.05",
                                                         "5pc_g40_G_KM_tree")}
        self.assertEqual((len(ns["CONFIGS"]), set(ns["CONFIGS"])), (3, expected))
        for c in ns["CONFIGS"]:
            self.assertTrue((CONFIGS / f"{c}.yaml").exists(), c)

    def test_cell_order_mount_clone_install_run(self):
        cells = code_cells()
        idx = {key: next(i for i, c in enumerate(cells) if key in c)
               for key in ("drive.mount", "git clone -b racep-replication-harness", "pip install",
                           "python -u experiments/run_all.py --config")}
        self.assertEqual(sorted(idx, key=idx.get), list(idx))

    def test_run_cell(self):
        run = next(c for c in code_cells() if "experiments/run_all.py" in c)
        self.assertIn("--out {OUT}", run)
        self.assertIn("--deadline {DEADLINE}", run)
        self.assertIn("--streams", run)
        first = code_cells()[0]
        self.assertIn("SESSION_HOURS = ", first)
        for c in code_cells():
            self.assertNotIn("| tail", c)
        self.assertIn("drive.flush_and_unmount()", code_cells()[-1])  # unmount last, after status read Drive

    def test_clones_fork_not_upstream(self):
        joined = "\n".join(code_cells())
        self.assertIn("https://github.com/dhlopilasi/protree.git", joined)
        self.assertNotIn("jkarolczak/protree", joined)


if __name__ == "__main__":
    unittest.main()
