# sweep_1000_g40_tree_a0.01 vs paper_racep_apete_1000_dynamic

Cells: ours (reference); `*` = differs. Exact streams: 4/12 (same TP/FN/FP and, where both groups record them, the same alarm positions).

| Data stream | TP | FN | FP | Note |
|---|---|---|---|---|
| Mixed1 | 1 (1) | 0 (0) | 24 (1)* |  |
| Plane100 | 4 (4) | 0 (0) | 10 (1)* |  |
| Plane1000 | 3 (3) | 0 (0) | 6 (2)* |  |
| Plane5000 | 2 (1)* | 0 (1)* | 2 (6)* |  |
| Random Tree20 | 3 (3) | 0 (0) | 1 (1) |  |
| Random Tree500 | 3 (3) | 0 (0) | 2 (0)* |  |
| RBF1 | 3 (3) | 0 (0) | 0 (7)* |  |
| RBF3000 | 2 (2) | 0 (0) | 6 (10)* |  |
| SEA1 | 1 (0)* | 1 (2)* | 3 (2)* |  |
| Sine1 | 4 (4) | 0 (0) | 4 (4) |  |
| Sine500 | 3 (3) | 0 (0) | 0 (0) |  |
| STAGGER1 | 2 (2) | 0 (0) | 0 (0) |  |
| Total | 31 (29)* | 1 (3)* | 58 (34)* |  |

† Time [s]: total wall-clock time per stream (ARF learning + prototype selection + detection); — = not reported in the paper.
TP/FN/FP of our groups: the paper's definition (Sec. 6.2.1), an alarm at t detects the drift at t_d if t ∈ [t_d − 1.5·C, t_d + D + 1.5·C].
sweep_1000_g40_tree_a0.01: Google Colab, Python 3.13.18, numpy 2.4.6, pandas 2.2.3, river 0.22.0, scikit-learn 1.6.1, commit dac3d1d, e61b99a, grace 40, distance tree; np.in1d→np.isin compatibility fix.
sweep_1000_g40_tree_a0.01 deviation: grace_period=40 from Fig. 4 (code default is 20)
sweep_1000_g40_tree_a0.01 deviation: distance=tree passed to RaceP (the paper script accepts --distance but does not forward it)
sweep_1000_g40_tree_a0.01 deviation: alpha=0.01 from the README example (code default is 0.05)
