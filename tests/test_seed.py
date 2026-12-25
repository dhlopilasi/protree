"""Repeating a configuration with another random seed (robustness check over seeds).

One ``seed`` per config drives both the stream generator and the ARF. The default, 42, is the paper's
(protree.meta.RANDOM_SEED) and leaves every existing config hash unchanged. Unit-sized; no full ARF run.
"""
import contextlib
import importlib.metadata
import io
import itertools
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
sys.path.insert(0, str(ROOT))

from config import config_hash, load_config  # noqa: E402

CFG = ROOT / "experiments" / "configs"


def _with_seed(name: str, seed: int) -> Path:
    src = (CFG / f"{name}.yaml").read_text(encoding="utf-8")
    tmp = Path(tempfile.mkdtemp()) / f"{name}_s{seed}.yaml"
    tmp.write_text(src.replace(f"name: {name}", f"name: {name}_s{seed}") + f"seed: {seed}\n", encoding="utf-8")
    return tmp


class SeedConfigTests(unittest.TestCase):
    def test_default_seed_is_42_and_keeps_the_hash(self):
        c = load_config(CFG / "crit_1000_g40_tree_a0.05.yaml")
        self.assertEqual(c.seed, 42)
        self.assertEqual(config_hash(c), "c65d868e9b95")  # recorded in crit_v1 / crit_v2 run JSONs

    def test_explicit_42_equals_default(self):
        c = load_config(_with_seed("crit_1000_g40_tree_a0.05", 42))
        self.assertEqual(config_hash(c), "c65d868e9b95")

    def test_other_seed_changes_the_hash(self):
        c = load_config(_with_seed("crit_1000_g40_tree_a0.05", 1))
        self.assertEqual(c.seed, 1)
        self.assertNotEqual(config_hash(c), "c65d868e9b95")


class SeededStreamTests(unittest.TestCase):
    def _first(self, stream, n=30, **kw):
        from protree.data.named_stream import NamedStreamGeneratorFactory
        ds = NamedStreamGeneratorFactory.create(name=stream, **kw)
        return ds, [(dict(x), y) for x, y in itertools.islice(ds.take(n), n)]

    def test_default_seed_is_unchanged(self):
        for stream in ("sine1", "sea1"):
            _, default = self._first(stream)
            _, explicit = self._first(stream, seed=42)
            self.assertEqual(default, explicit, stream)

    def test_other_seed_changes_data_not_drifts(self):
        for stream in ("sine1", "plane100", "random_tree20", "rbf1", "sea1", "stagger1", "mixed1"):
            ds42, a = self._first(stream)
            ds1, b = self._first(stream, seed=1)
            self.assertNotEqual(a, b, stream)
            self.assertEqual(list(ds42.drift_position), list(ds1.drift_position), stream)
            self.assertEqual(ds42.drift_duration, ds1.drift_duration, stream)


@unittest.skipUnless(importlib.metadata.version("river") == "0.22.0", "needs river 0.22.0")
class SeededRunTests(unittest.TestCase):
    def setUp(self):
        import replicate_racep as rr
        self.rr = rr
        self._n, rr.N_SAMPLES = rr.N_SAMPLES, 1200
        self.setting = rr.Setting(explainer="APete", kw_args="alpha=0.05", block_size=100, distance="tree",
                                  measure="prototype_reassignment_impact", strategy="total", grace_period=4)

    def tearDown(self):
        self.rr.N_SAMPLES = self._n

    def test_seed_is_recorded_and_used(self):
        default = self.rr.run_many("random_tree20", [self.setting], n_trees=3)[0]
        other = self.rr.run_many("random_tree20", [self.setting], n_trees=3, seed=7)[0]
        self.assertEqual((default["random_seed"], other["random_seed"]), (42, 7))
        self.assertNotEqual(default["metric_trace"], other["metric_trace"])


class RunAllSeedTests(unittest.TestCase):
    def test_configs_with_different_seeds_cannot_share_a_run(self):
        import run_all
        paths = [str(_with_seed("crit_1000_g40_tree_a0.05", 1)), str(_with_seed("crit_3000_g13_tree_a0.05", 2))]
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()) as err:
            run_all.main(["--config", *paths, "--out", tempfile.mkdtemp(), "--streams", "sine1"])
        self.assertIn("seed", err.getvalue())


if __name__ == "__main__":
    unittest.main()
