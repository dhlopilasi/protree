import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))

from config import load_config  # noqa: E402
from streams import ALL_STREAMS  # noqa: E402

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
        self.assertEqual(len(streams), len(set(streams)))
        self.assertTrue(set(streams) <= set(ALL_STREAMS))
        self.assertEqual(ns["OUT"],
                         f"/content/drive/MyDrive/racep_replication/{ns['BATCH']}/s{ns['SESSION']}")

    def test_runs_the_insects_seeds_v1_batch(self):
        # current batch insects_seeds_v1 (2026-12-30): insects_v2 repeated with ARF seeds 1 and 2; G_KM 20 per class is
        # left out (about half the Colab time of a seed; same picture as 10 per class at seed 42)
        ns = self._first_cell()
        self.assertIn(ns["SEED"], (1, 2))
        self.assertEqual(ns["BATCH"], f"insects_seeds_v1/seed{ns['SEED']}")
        self.assertEqual(ns["SESSIONS"], {1: ["insects_abrupt_imbalanced"]})
        settings = {"1000_g40_tree_a0.05", "500_g80_tree_a0.05", "2000_g20_tree_a0.05", "10pc_g40_G_KM_tree"}
        self.assertEqual((len(ns["CONFIGS"]), set(ns["CONFIGS"])),
                         (4, {f"ins_crit_{s}_s{ns['SEED']}" for s in settings}))
        for seed in (1, 2):
            for s in settings:
                cfg = load_config(CONFIGS / f"ins_crit_{s}_s{seed}.yaml")
                twin = load_config(CONFIGS / f"ins_crit_{s}.yaml")  # the insects_v2 run at seed 42
                self.assertEqual((cfg.streams, cfg.seed, cfg.role), (("insects_abrupt_imbalanced",), seed, "criticism"))
                self.assertEqual(cfg.deviations[:-1], twin.deviations)
                for f in ("explainer", "kw_args", "chunk_size", "grace_period", "distance", "n_trees", "measure",
                          "strategy", "prototype_sel", "n_prototypes", "arf_max_size", "arf_memory_estimate_period"):
                    self.assertEqual(getattr(cfg, f), getattr(twin, f), (s, seed, f))

    def test_insects_csv_fetched_on_colab_before_the_run(self):
        cells = code_cells()
        fetch = next(i for i, c in enumerate(cells) if "insects.fetch()" in c)
        install = next(i for i, c in enumerate(cells) if "pip install" in c)
        run = next(i for i, c in enumerate(cells) if "experiments/run_all.py" in c)
        self.assertLess(install, fetch)
        self.assertLess(fetch, run)
        self.assertIn('os.environ["INSECTS_CSV"]', cells[fetch])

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
