# sweep_5pc_G_KM vs paper_racep_apete_1000_5pc

Cells: ours (reference); `*` = differs. Exact streams: 1/12 (same TP/FN/FP and, where both groups record them, the same alarm positions).

| Data stream | TP | FN | FP | Note |
|---|---|---|---|---|
| Mixed1 | 1 (1) | 0 (0) | 6 (0)* |  |
| Plane100 | 4 (4) | 0 (0) | 1 (0)* |  |
| Plane1000 | 0 (3)* | 3 (0)* | 2 (0)* |  |
| Plane5000 | 0 (2)* | 2 (0)* | 2 (2) |  |
| Random Tree20 | 3 (3) | 0 (0) | 0 (0) |  |
| Random Tree500 | 3 (3) | 0 (0) | 2 (0)* |  |
| RBF1 | 1 (3)* | 2 (0)* | 1 (1) |  |
| RBF3000 | 0 (2)* | 2 (0)* | 1 (2)* |  |
| SEA1 | 2 (0)* | 0 (2)* | 5 (1)* |  |
| Sine1 | 1 (4)* | 3 (0)* | 5 (2)* |  |
| Sine500 | 2 (3)* | 1 (0)* | 0 (0) |  |
| STAGGER1 | 2 (2) | 0 (0) | 3 (0)* |  |
| Total | 19 (30)* | 13 (2)* | 28 (8)* |  |

† Time [s]: total wall-clock time per stream (ARF learning + prototype selection + detection); — = not reported in the paper.
sweep_5pc_G_KM: Google Colab, Python 3.13.18, numpy 2.4.6, pandas 2.2.3, river 0.27.0, scikit-learn 1.6.1, commit 8b11a9e, grace 20, distance original; np.in1d→np.isin compatibility fix.
sweep_5pc_G_KM deviation: selector G_KM with n_prototypes=5: A-PETE has no fixed-count option (paper header says A-PETE)
