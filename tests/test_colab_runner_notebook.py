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
        self.assertIn("--out /content/drive/MyDrive/racep_replication", run)
        self.assertIn("{CONFIG}.yaml", run)
        for c in code_cells():
            self.assertNotIn("| tail", c)

    def test_clones_fork_not_upstream(self):
        joined = "\n".join(code_cells())
        self.assertIn("https://github.com/dhlopilasi/protree.git", joined)
        self.assertNotIn("jkarolczak/protree", joined)


if __name__ == "__main__":
    unittest.main()
