"""Mid-stream checkpoints: a run stopped and resumed from its checkpoint must equal an uninterrupted run.
Needs river 0.22.0; unit-sized (3 trees, small streams), not a full stream."""
import importlib.metadata
import random
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
sys.path.insert(0, str(ROOT))

import replicate_racep as rr  # noqa: E402

FIELDS = ("alarms", "TP", "FN", "FP", "metric_trace", "n_prototypes_trace", "n_blocks", "n_samples",
          "criticism_trace", "mmd_trace", "criticisms")
BASE = dict(measure="prototype_reassignment_impact", strategy="total", grace_period=4, distance="tree", criticism=True)
SETTINGS = [rr.Setting(explainer="APete", kw_args="alpha=0.05", block_size=100, **BASE),
            rr.Setting(explainer="G_KM", kw_args="n_prototypes=3", block_size=200, **BASE)]


def _insects_fixture(n: int = 1300) -> Path:
    rng = random.Random(0)
    path = Path(tempfile.mkdtemp()) / "abrupt_imbalanced.csv"
    rows = []
    for i in range(n):
        label = [2, 3, 12, 5][i % 4] if i < 700 else [2, 11, 12, 4][i % 4]
        rows.append(",".join(f"{rng.gauss(label, 1):.4f}" for _ in range(33)) + f",{label}")
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")
    return path


class _StopAfter:
    def __init__(self, n: int) -> None:
        self.n, self.calls = n, 0

    def __call__(self) -> bool:
        self.calls += 1
        return self.calls > self.n


@unittest.skipUnless(importlib.metadata.version("river") == "0.22.0", "needs river 0.22.0")
class CheckpointTests(unittest.TestCase):
    def setUp(self):
        self._n, rr.N_SAMPLES = rr.N_SAMPLES, 1200

    def tearDown(self):
        rr.N_SAMPLES = self._n

    def _check(self, stream: str, **kw):
        whole = rr.run_many(stream, SETTINGS, n_trees=3, **kw)
        ckpt = Path(tempfile.mkdtemp()) / "ckpt.pkl"
        stopped = rr.run_many(stream, SETTINGS, n_trees=3, checkpoint=ckpt, checkpoint_every_s=0,
                              should_stop=_StopAfter(4), **kw)
        self.assertIsNone(stopped)
        self.assertTrue(ckpt.exists())
        stopped = rr.run_many(stream, SETTINGS, n_trees=3, checkpoint=ckpt, checkpoint_every_s=0,
                              should_stop=_StopAfter(3), **kw)  # resumes, stops again further on
        self.assertIsNone(stopped)
        resumed = rr.run_many(stream, SETTINGS, n_trees=3, checkpoint=ckpt, checkpoint_every_s=0, **kw)
        self.assertFalse(ckpt.exists())  # removed once the stream is finished
        for w, r in zip(whole, resumed):
            for f in FIELDS:
                self.assertEqual(w.get(f), r.get(f), (stream, f))
            self.assertEqual(r["resumed_from_checkpoint"], 2)
            self.assertEqual(w["resumed_from_checkpoint"], 0)

    def test_resume_equals_uninterrupted_synthetic(self):
        self._check("random_tree20")

    def test_resume_equals_uninterrupted_insects(self):
        self._check("insects_abrupt_imbalanced", insects_path=_insects_fixture())

    def test_checkpoint_of_other_settings_is_ignored(self):
        ckpt = Path(tempfile.mkdtemp()) / "ckpt.pkl"
        rr.run_many("random_tree20", SETTINGS, n_trees=3, checkpoint=ckpt, checkpoint_every_s=0,
                    should_stop=_StopAfter(2))
        other = rr.run_many("random_tree20", SETTINGS[:1], n_trees=3, checkpoint=ckpt, checkpoint_every_s=0)
        self.assertEqual(other[0]["resumed_from_checkpoint"], 0)


if __name__ == "__main__":
    unittest.main()
