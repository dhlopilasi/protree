"""Optional ARF size limit (arf_max_size, arf_memory_estimate_period): INSECTS only, RAM of Colab free."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
sys.path.insert(0, str(ROOT))

import run_all  # noqa: E402
from config import config_hash, load_config  # noqa: E402
from replicate_racep import build_arf  # noqa: E402

CFG = ROOT / "experiments" / "configs"
INS_ALL = sorted(CFG.glob("ins_crit_*.yaml"))  # insects_v2 (seed 42) and insects_seeds_v1 (seeds 1, 2)
INS = [p for p in INS_ALL if not p.stem.endswith(("_s1", "_s2"))]  # insects_v2: one seed, so they can run together


def _with(src: Path, extra: str) -> Path:
    dst = Path(tempfile.mkdtemp()) / src.name
    dst.write_text(src.read_text(encoding="utf-8") + extra, encoding="utf-8")
    return dst


class ConfigTests(unittest.TestCase):
    def test_absent_fields_keep_old_hash_and_none(self):
        src = CFG / "crit_10pc_g40_G_KM_tree.yaml"
        cfg = load_config(src)
        self.assertIsNone(cfg.arf_max_size)
        self.assertIsNone(cfg.arf_memory_estimate_period)
        limited = load_config(_with(src, "arf_max_size: 10\narf_memory_estimate_period: 6000\n"))
        self.assertEqual((limited.arf_max_size, limited.arf_memory_estimate_period), (10.0, 6000))
        self.assertNotEqual(config_hash(limited), config_hash(cfg))

    def test_registered_hashes_of_existing_configs_unchanged(self):
        # every config already in the registry must keep the hash its runs were stored under
        import csv
        rows = list(csv.DictReader(open(ROOT / "experiments" / "registry.csv", encoding="utf-8")))
        known = {(r["config"], r["config_hash"]) for r in rows}
        existing = [(name, h) for name, h in known if (CFG / f"{name}.yaml").exists()]
        self.assertGreaterEqual(len(existing), 20)
        changed = [name for name, h in existing if h != config_hash(load_config(CFG / f"{name}.yaml"))]
        self.assertEqual(changed, [])

    def test_insects_configs_limit_tree_size(self):
        self.assertEqual((len(INS), len(INS_ALL)), (5, 13))
        for p in INS_ALL:
            cfg = load_config(p)
            self.assertEqual((cfg.arf_max_size, cfg.arf_memory_estimate_period), (10.0, 6000), p.name)
            self.assertTrue(any("arf_max_size" in d for d in cfg.deviations), p.name)


class ArfTests(unittest.TestCase):
    def test_build_arf_defaults_are_the_paper_script(self):
        m = build_arf(3, 42, None)
        self.assertEqual((m.n_models, m.max_size, m.memory_estimate_period), (3, 100.0, 2_000_000))
        self.assertEqual((m.leaf_prediction, m.grace_period, m.delta), ("nba", 20, 0.1))

    def test_build_arf_with_limit(self):
        m = build_arf(3, 42, {"max_size": 10.0, "memory_estimate_period": 6000})
        self.assertEqual((m.max_size, m.memory_estimate_period), (10.0, 6000))


class RunAllTests(unittest.TestCase):
    def test_run_all_passes_arf_kwargs_and_requires_them_equal(self):
        out = Path(tempfile.mkdtemp())
        seen = []
        orig = run_all.run_many
        run_all.run_many = lambda stream, settings, n_trees, seed, **kw: seen.append(kw.get("arf_kwargs")) or [
            {"stream": stream, "TP": 0, "FN": 5, "FP": 0, "time_total_s": 1.0, "time_wall_s": 1.0, "alarms": []}
            for _ in settings]
        try:
            self.assertEqual(run_all.main(["--config", str(INS[0]), str(INS[1]), "--out", str(out)]), 0)
            self.assertEqual(seen, [{"max_size": 10.0, "memory_estimate_period": 6000}])
            with self.assertRaises(SystemExit):
                run_all.main(["--config", str(INS[0]), str(CFG / "crit_10pc_g40_G_KM_tree.yaml"), "--out", str(out)])
        finally:
            run_all.run_many = orig


if __name__ == "__main__":
    unittest.main()
