import dataclasses
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))

from config import config_hash, load_config, params_hash  # noqa: E402
from streams import STREAMS  # noqa: E402

CFG = ROOT / "experiments" / "configs"


def _write_variant(text_replace: tuple[str, str]) -> Path:
    src = (CFG / "repro_apete_1000_g40.yaml").read_text(encoding="utf-8")
    assert text_replace[0] in src
    tmp = Path(tempfile.mkdtemp()) / "variant.yaml"
    tmp.write_text(src.replace(*text_replace), encoding="utf-8")
    return tmp


class ConfigTests(unittest.TestCase):
    def test_load_repro_config(self):
        c = load_config(CFG / "repro_apete_1000_g40.yaml")
        self.assertEqual((c.name, c.role, c.chunk_size, c.grace_period, c.distance),
                         ("repro_apete_1000_g40", "reproduced", 1000, 40, "original"))
        self.assertEqual((c.algorithm, c.prototype_sel, c.n_prototypes, c.explainer, c.kw_args),
                         ("RACE-P", "A-PETE", "dynamic", "APete", "alpha=0.05"))
        self.assertEqual(c.pairs_with, "paper_racep_apete_1000_dynamic")
        self.assertEqual(c.streams, tuple(STREAMS))

    def test_other_configs_load(self):
        self.assertEqual(load_config(CFG / "repro_apete_3000_g20.yaml").chunk_size, 3000)
        probe = load_config(CFG / "probe_tree_distance_1000_g40.yaml")
        self.assertEqual((probe.distance, probe.streams), ("tree", ("mixed1", "plane100")))

    def test_unknown_stream_rejected(self):
        tmp = _write_variant(("streams: all", "streams: [mixed2]"))
        with self.assertRaisesRegex(ValueError, "mixed2"):
            load_config(tmp)

    def test_bad_role_rejected(self):
        tmp = _write_variant(("role: reproduced", "role: baseline"))
        with self.assertRaisesRegex(ValueError, "role"):
            load_config(tmp)

    def test_bad_distance_rejected(self):
        tmp = _write_variant(("distance: original", "distance: cosine"))
        with self.assertRaisesRegex(ValueError, "distance"):
            load_config(tmp)

    def test_hash_ignores_name_and_deviations(self):
        a = load_config(CFG / "repro_apete_1000_g40.yaml")
        r = load_config(CFG / "repeat_apete_1000_g40.yaml")
        self.assertNotEqual(config_hash(a), config_hash(dataclasses.replace(a, grace_period=20)))
        self.assertEqual(config_hash(a), config_hash(dataclasses.replace(a, name="x", deviations=())))
        self.assertEqual(config_hash(dataclasses.replace(a, streams=r.streams)), config_hash(r))
        self.assertEqual(len(config_hash(a)), 12)

    def test_params_hash_ignores_streams(self):
        a = load_config(CFG / "repro_apete_1000_g40.yaml")
        r = load_config(CFG / "repeat_apete_1000_g40.yaml")
        self.assertNotEqual(config_hash(a), config_hash(r))
        self.assertEqual(params_hash(a), params_hash(r))
        self.assertNotEqual(params_hash(a), params_hash(load_config(CFG / "probe_tree_distance_1000_g40.yaml")))


if __name__ == "__main__":
    unittest.main()
