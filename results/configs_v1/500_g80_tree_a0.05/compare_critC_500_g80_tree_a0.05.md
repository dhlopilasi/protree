# critC_500_g80_tree_a0.05 vs base_500_g80_tree_a0.05

Cells: ours (reference); `*` = differs. Exact streams: 12/12 (same TP/FN/FP and, where both groups record them, the same alarm positions).

| Data stream | TP | FN | FP | Note |
|---|---|---|---|---|
| Mixed1 | 1 (1) | 0 (0) | 2 (2) |  |
| Plane100 | 4 (4) | 0 (0) | 11 (11) |  |
| Plane1000 | 3 (3) | 0 (0) | 15 (15) |  |
| Plane5000 | 1 (1) | 1 (1) | 19 (19) |  |
| Random Tree20 | 3 (3) | 0 (0) | 10 (10) |  |
| Random Tree500 | 3 (3) | 0 (0) | 0 (0) |  |
| RBF1 | 3 (3) | 0 (0) | 6 (6) |  |
| RBF3000 | 1 (1) | 1 (1) | 4 (4) |  |
| SEA1 | 0 (0) | 2 (2) | 2 (2) |  |
| Sine1 | 4 (4) | 0 (0) | 5 (5) |  |
| Sine500 | 3 (3) | 0 (0) | 5 (5) |  |
| STAGGER1 | 2 (2) | 0 (0) | 0 (0) |  |
| Total | 28 (28) | 4 (4) | 79 (79) |  |

† Time [s]: total wall-clock time per stream (ARF learning + prototype selection + detection); — = not reported in the paper.
TP/FN/FP of our groups: the paper's definition (Sec. 6.2.1), an alarm at t detects the drift at t_d if t ∈ [t_d − 1.5·C, t_d + D + 1.5·C].
critC_500_g80_tree_a0.05: Google Colab, Python 3.13.18, numpy 2.4.6, pandas 2.2.3, river 0.22.0, scikit-learn 1.6.1, commit 23d2ad7, grace 80, distance tree; np.in1d→np.isin compatibility fix.
critC_500_g80_tree_a0.05 deviation: chunk_size=500: not in the paper (1000 and 3000); supplementary setting, compared with the paper only as a reference
critC_500_g80_tree_a0.05 deviation: grace_period=80: same reference samples (20000-40000) as gamma 40 at chunk 1000
critC_500_g80_tree_a0.05 deviation: distance=tree passed to RaceP (the paper script accepts --distance but does not forward it)
critC_500_g80_tree_a0.05 deviation: variant C (thesis): PRI alarms; criticisms only explain the chunk
