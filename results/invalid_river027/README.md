# Invalid runs: do not cite

Everything here ran on Google Colab with **river 0.27.0**. That version keeps ARF trees in a native backend and
leaves `_root` empty, so protree's `predict_leaf_one` returned `None` for every point. All tree distances were 0,
A-PETE / G_KM / SM_A picked prototypes without using the model, and PRI with `distance=tree` was always 0.

TP/FN/FP **and** times here do not describe RACE-P. Kept only as evidence for `docs/decisions.md` (2026-12-21).
Valid runs use river 0.22.0 and live in `results/runs/` (on Drive: `MyDrive/racep_replication/river022/`).
