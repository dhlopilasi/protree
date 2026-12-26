# base_5pc_g40_G_KM_tree_s1 vs paper_racep_apete_1000_5pc

Cells: ours (reference); `*` = differs. Exact streams: 5/12 (same TP/FN/FP and, where both groups record them, the same alarm positions).

| Data stream | TP | FN | FP | Note |
|---|---|---|---|---|
| Mixed1 | 1 (1) | 0 (0) | 1 (0)* |  |
| Plane100 | 4 (4) | 0 (0) | 0 (0) |  |
| Plane1000 | 3 (3) | 0 (0) | 0 (0) |  |
| Plane5000 | 2 (2) | 0 (0) | 0 (2)* |  |
| Random Tree20 | 3 (3) | 0 (0) | 0 (0) |  |
| Random Tree500 | 3 (3) | 0 (0) | 8 (0)* |  |
| RBF1 | 3 (3) | 0 (0) | 0 (1)* |  |
| RBF3000 | 2 (2) | 0 (0) | 0 (2)* |  |
| SEA1 | 0 (0) | 2 (2) | 0 (1)* |  |
| Sine1 | 4 (4) | 0 (0) | 7 (2)* |  |
| Sine500 | 3 (3) | 0 (0) | 0 (0) |  |
| STAGGER1 | 2 (2) | 0 (0) | 0 (0) |  |
| Total | 30 (30) | 2 (2) | 16 (8)* |  |

† Time [s]: total wall-clock time per stream (ARF learning + prototype selection + detection); — = not reported in the paper.
TP/FN/FP of our groups: the paper's definition (Sec. 6.2.1), an alarm at t detects the drift at t_d if t ∈ [t_d − 1.5·C, t_d + D + 1.5·C].
base_5pc_g40_G_KM_tree_s1: Google Colab, Python 3.13.18, numpy 2.4.6, pandas 2.2.3, river 0.22.0, scikit-learn 1.6.1, commit 10d14ae, grace 40, distance tree; np.in1d→np.isin compatibility fix.
base_5pc_g40_G_KM_tree_s1 deviation: selector G_KM with n_prototypes=5: A-PETE has no fixed-count option (paper header says A-PETE)
base_5pc_g40_G_KM_tree_s1 deviation: distance=tree passed to RaceP (the paper script accepts --distance but does not forward it)
base_5pc_g40_G_KM_tree_s1 deviation: grace_period=40 from Fig. 4 (code default is 20)
base_5pc_g40_G_KM_tree_s1 deviation: seed=1 for the stream generator and the ARF (paper and code: 42); thesis robustness check over seeds
