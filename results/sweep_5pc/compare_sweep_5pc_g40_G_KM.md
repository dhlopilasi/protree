# sweep_5pc_g40_G_KM vs paper_racep_apete_1000_5pc

Cells: ours (reference); `*` = differs. Exact streams: 1/12 (same TP/FN/FP and, where both groups record them, the same alarm positions).

| Data stream | TP | FN | FP | Note |
|---|---|---|---|---|
| Mixed1 | 1 (1) | 0 (0) | 11 (0)* |  |
| Plane100 | 4 (4) | 0 (0) | 2 (0)* |  |
| Plane1000 | 3 (3) | 0 (0) | 1 (0)* |  |
| Plane5000 | 1 (2)* | 1 (0)* | 2 (2) |  |
| Random Tree20 | 3 (3) | 0 (0) | 1 (0)* |  |
| Random Tree500 | 3 (3) | 0 (0) | 0 (0) |  |
| RBF1 | 3 (3) | 0 (0) | 2 (1)* |  |
| RBF3000 | 2 (2) | 0 (0) | 0 (2)* |  |
| SEA1 | 0 (0) | 2 (2) | 4 (1)* |  |
| Sine1 | 2 (4)* | 2 (0)* | 0 (2)* |  |
| Sine500 | 2 (3)* | 1 (0)* | 0 (0) |  |
| STAGGER1 | 2 (2) | 0 (0) | 32 (0)* |  |
| Total | 26 (30)* | 6 (2)* | 55 (8)* |  |

† Time [s]: total wall-clock time per stream (ARF learning + prototype selection + detection); — = not reported in the paper.
TP/FN/FP of our groups: the paper's definition (Sec. 6.2.1), an alarm at t detects the drift at t_d if t ∈ [t_d − 1.5·C, t_d + D + 1.5·C].
sweep_5pc_g40_G_KM: Google Colab, Python 3.13.18, numpy 2.4.6, pandas 2.2.3, river 0.22.0, scikit-learn 1.6.1, commit dac3d1d, e61b99a, grace 40, distance original; np.in1d→np.isin compatibility fix.
sweep_5pc_g40_G_KM deviation: selector G_KM with n_prototypes=5: A-PETE has no fixed-count option (paper header says A-PETE)
sweep_5pc_g40_G_KM deviation: grace_period=40 from Fig. 4 (code default is 20)
