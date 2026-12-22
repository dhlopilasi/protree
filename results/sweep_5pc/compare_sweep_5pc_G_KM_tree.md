# sweep_5pc_G_KM_tree vs paper_racep_apete_1000_5pc

Cells: ours (reference); `*` = differs. Exact streams: 5/12 (same TP/FN/FP and, where both groups record them, the same alarm positions).

| Data stream | TP | FN | FP | Note |
|---|---|---|---|---|
| Mixed1 | 1 (1) | 0 (0) | 0 (0) |  |
| Plane100 | 4 (4) | 0 (0) | 3 (0)* |  |
| Plane1000 | 3 (3) | 0 (0) | 2 (0)* |  |
| Plane5000 | 2 (2) | 0 (0) | 3 (2)* |  |
| Random Tree20 | 3 (3) | 0 (0) | 0 (0) |  |
| Random Tree500 | 3 (3) | 0 (0) | 0 (0) |  |
| RBF1 | 3 (3) | 0 (0) | 0 (1)* |  |
| RBF3000 | 2 (2) | 0 (0) | 0 (2)* |  |
| SEA1 | 0 (0) | 2 (2) | 2 (1)* |  |
| Sine1 | 4 (4) | 0 (0) | 1 (2)* |  |
| Sine500 | 3 (3) | 0 (0) | 0 (0) |  |
| STAGGER1 | 2 (2) | 0 (0) | 0 (0) |  |
| Total | 30 (30) | 2 (2) | 11 (8)* |  |

† Time [s]: total wall-clock time per stream (ARF learning + prototype selection + detection); — = not reported in the paper.
TP/FN/FP of our groups: the paper's definition (Sec. 6.2.1), an alarm at t detects the drift at t_d if t ∈ [t_d − 1.5·C, t_d + D + 1.5·C].
sweep_5pc_G_KM_tree: Google Colab, Python 3.13.18, numpy 2.4.6, pandas 2.2.3, river 0.22.0, scikit-learn 1.6.1, commit dac3d1d, e61b99a, grace 20, distance tree; np.in1d→np.isin compatibility fix.
sweep_5pc_G_KM_tree deviation: selector G_KM with n_prototypes=5: A-PETE has no fixed-count option (paper header says A-PETE)
sweep_5pc_G_KM_tree deviation: distance=tree passed to RaceP (the paper script accepts --distance but does not forward it)
