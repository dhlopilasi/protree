# base_500_g80_tree_a0.05 vs paper_racep_apete_1000_dynamic

Cells: ours (reference); `*` = differs. Exact streams: 3/12 (same TP/FN/FP and, where both groups record them, the same alarm positions).

| Data stream | TP | FN | FP | Note |
|---|---|---|---|---|
| Mixed1 | 1 (1) | 0 (0) | 2 (1)* |  |
| Plane100 | 4 (4) | 0 (0) | 11 (1)* |  |
| Plane1000 | 3 (3) | 0 (0) | 15 (2)* |  |
| Plane5000 | 1 (1) | 1 (1) | 19 (6)* |  |
| Random Tree20 | 3 (3) | 0 (0) | 10 (1)* |  |
| Random Tree500 | 3 (3) | 0 (0) | 0 (0) |  |
| RBF1 | 3 (3) | 0 (0) | 6 (7)* |  |
| RBF3000 | 1 (2)* | 1 (0)* | 4 (10)* |  |
| SEA1 | 0 (0) | 2 (2) | 2 (2) |  |
| Sine1 | 4 (4) | 0 (0) | 5 (4)* |  |
| Sine500 | 3 (3) | 0 (0) | 5 (0)* |  |
| STAGGER1 | 2 (2) | 0 (0) | 0 (0) |  |
| Total | 28 (29)* | 4 (3)* | 79 (34)* |  |

† Time [s]: total wall-clock time per stream (ARF learning + prototype selection + detection); — = not reported in the paper.
TP/FN/FP of our groups: the paper's definition (Sec. 6.2.1), an alarm at t detects the drift at t_d if t ∈ [t_d − 1.5·C, t_d + D + 1.5·C].
base_500_g80_tree_a0.05: Google Colab, Python 3.13.18, numpy 2.4.6, pandas 2.2.3, river 0.22.0, scikit-learn 1.6.1, commit 23d2ad7, grace 80, distance tree; np.in1d→np.isin compatibility fix.
base_500_g80_tree_a0.05 deviation: chunk_size=500: not in the paper (1000 and 3000); supplementary setting, compared with the paper only as a reference
base_500_g80_tree_a0.05 deviation: grace_period=80: same reference samples (20000-40000) as gamma 40 at chunk 1000
base_500_g80_tree_a0.05 deviation: distance=tree passed to RaceP (the paper script accepts --distance but does not forward it)
