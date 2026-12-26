# critA_or_5pc_g40_G_KM_tree_s1 vs base_5pc_g40_G_KM_tree_s1

Cells: ours (reference); `*` = differs. Exact streams: 8/12 (same TP/FN/FP and, where both groups record them, the same alarm positions).

| Data stream | TP | FN | FP | Note |
|---|---|---|---|---|
| Mixed1 | 1 (1) | 0 (0) | 2 (1)* | alarms differ: [45000, 50000, 66000] vs [45000, 50000] |
| Plane100 | 4 (4) | 0 (0) | 0 (0) |  |
| Plane1000 | 3 (3) | 0 (0) | 0 (0) |  |
| Plane5000 | 2 (2) | 0 (0) | 0 (0) |  |
| Random Tree20 | 3 (3) | 0 (0) | 4 (0)* | alarms differ: [40000, 42000, 43000, 49000, 50000, 64000, 72000, 79000, 80000, 90000] vs [42000, 43000, 49000, 50000, 79000, 80000] |
| Random Tree500 | 3 (3) | 0 (0) | 9 (8)* | alarms differ: [40000, 42000, 50000, 51000, 53000, 54000, 58000, 59000, 67000, 70000, 71000, 72000, 73000, 90000, 91000, 97000] vs [40000, 42000, 50000, 51000, 53000, 54000, 58000, 59000, 67000, 70000, 71000, 72000, 90000, 91000, 97000] |
| RBF1 | 3 (3) | 0 (0) | 0 (0) |  |
| RBF3000 | 2 (2) | 0 (0) | 1 (0)* | alarms differ: [46000, 47000, 54000, 73000, 74000] vs [46000, 47000, 73000, 74000] |
| SEA1 | 0 (0) | 2 (2) | 0 (0) |  |
| Sine1 | 4 (4) | 0 (0) | 7 (7) |  |
| Sine500 | 3 (3) | 0 (0) | 0 (0) |  |
| STAGGER1 | 2 (2) | 0 (0) | 0 (0) |  |
| Total | 30 (30) | 2 (2) | 23 (16)* |  |

† Time [s]: total wall-clock time per stream (ARF learning + prototype selection + detection); — = not reported in the paper.
TP/FN/FP of our groups: the paper's definition (Sec. 6.2.1), an alarm at t detects the drift at t_d if t ∈ [t_d − 1.5·C, t_d + D + 1.5·C].
critA_or_5pc_g40_G_KM_tree_s1: Google Colab, Python 3.13.18, numpy 2.4.6, pandas 2.2.3, river 0.22.0, scikit-learn 1.6.1, commit 10d14ae, grace 40, distance tree; np.in1d→np.isin compatibility fix.
critA_or_5pc_g40_G_KM_tree_s1 deviation: selector G_KM with n_prototypes=5: A-PETE has no fixed-count option (paper header says A-PETE)
critA_or_5pc_g40_G_KM_tree_s1 deviation: distance=tree passed to RaceP (the paper script accepts --distance but does not forward it)
critA_or_5pc_g40_G_KM_tree_s1 deviation: grace_period=40 from Fig. 4 (code default is 20)
critA_or_5pc_g40_G_KM_tree_s1 deviation: variant A (thesis): alarm if PRI or the criticism witness exceeds its own mean + 3 std
critA_or_5pc_g40_G_KM_tree_s1 deviation: seed=1 for the stream generator and the ARF (paper and code: 42); thesis robustness check over seeds
