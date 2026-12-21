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
        self.assertEqual(ns["OUT"], f"/content/drive/MyDrive/racep_replication/river022_v2/s{ns['SESSION']}")

    def test_runs_every_sweep_config(self):
        # gamma=40 and gamma=13 are derived from the PRI trace of the g20 run, so they are not run separately
        expected = {p.stem for p in CONFIGS.glob("sweep_*.yaml") if not re.search("_g(40|13)_", p.stem)}
        configs = self._first_cell()["CONFIGS"]
        self.assertEqual((len(configs), set(configs)), (len(expected), expected))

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
