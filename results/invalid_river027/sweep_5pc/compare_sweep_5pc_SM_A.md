# sweep_5pc_SM_A vs paper_racep_apete_1000_5pc

Cells: ours (reference); `*` = differs. Exact streams: 1/12 (same TP/FN/FP and, where both groups record them, the same alarm positions).

| Data stream | TP | FN | FP | Note |
|---|---|---|---|---|
| Mixed1 | 1 (1) | 0 (0) | 0 (0) |  |
| Plane100 | 0 (4)* | 4 (0)* | 0 (0) |  |
| Plane1000 | 0 (3)* | 3 (0)* | 0 (0) |  |
| Plane5000 | 0 (2)* | 2 (0)* | 0 (2)* |  |
| Random Tree20 | 1 (3)* | 2 (0)* | 0 (0) |  |
| Random Tree500 | 0 (3)* | 3 (0)* | 0 (0) |  |
| RBF1 | 2 (3)* | 1 (0)* | 13 (1)* |  |
| RBF3000 | 1 (2)* | 1 (0)* | 10 (2)* |  |
| SEA1 | 0 (0) | 2 (2) | 0 (1)* |  |
| Sine1 | 1 (4)* | 3 (0)* | 2 (2) |  |
| Sine500 | 1 (3)* | 2 (0)* | 5 (0)* |  |
| STAGGER1 | 1 (2)* | 1 (0)* | 0 (0) |  |
| Total | 8 (30)* | 24 (2)* | 30 (8)* |  |

† Time [s]: total wall-clock time per stream (ARF learning + prototype selection + detection); — = not reported in the paper.
sweep_5pc_SM_A: Google Colab, Python 3.13.18, numpy 2.4.6, pandas 2.2.3, river 0.27.0, scikit-learn 1.6.1, commit 8b11a9e, grace 20, distance original; np.in1d→np.isin compatibility fix.
sweep_5pc_SM_A deviation: selector SM_A with n_prototypes=5: A-PETE has no fixed-count option (paper header says A-PETE)
