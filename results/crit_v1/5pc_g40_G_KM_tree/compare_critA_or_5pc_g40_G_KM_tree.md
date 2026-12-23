# critA_or_5pc_g40_G_KM_tree vs base_5pc_g40_G_KM_tree

Cells: ours (reference); `*` = differs. Exact streams: 8/12 (same TP/FN/FP and, where both groups record them, the same alarm positions).

| Data stream | TP | FN | FP | Note |
|---|---|---|---|---|
| Mixed1 | 1 (1) | 0 (0) | 5 (5) |  |
| Plane100 | 4 (4) | 0 (0) | 1 (0)* | alarms differ: [49000, 55000, 56000, 77000, 78000, 83000, 84000, 94000] vs [55000, 56000, 77000, 78000, 83000, 84000, 94000] |
| Plane1000 | 3 (3) | 0 (0) | 0 (0) |  |
| Plane5000 | 2 (2) | 0 (0) | 0 (0) |  |
| Random Tree20 | 3 (3) | 0 (0) | 6 (0)* | alarms differ: [42000, 43000, 49000, 50000, 57000, 58000, 79000, 80000, 85000, 90000, 92000, 95000] vs [42000, 43000, 49000, 50000, 79000, 80000] |
| Random Tree500 | 3 (3) | 0 (0) | 0 (0) |  |
| RBF1 | 3 (3) | 0 (0) | 6 (5)* | alarms differ: [47000, 48000, 57000, 59000, 60000, 63000, 71000, 77000, 88000, 89000, 95000] vs [47000, 48000, 57000, 59000, 60000, 63000, 71000, 77000, 88000, 89000] |
| RBF3000 | 2 (2) | 0 (0) | 5 (4)* | alarms differ: [44000, 45000, 46000, 47000, 52000, 57000, 59000, 71000, 72000, 73000, 74000, 84000, 95000] vs [44000, 45000, 46000, 47000, 52000, 57000, 59000, 71000, 72000, 73000, 74000, 84000] |
| SEA1 | 0 (0) | 2 (2) | 2 (2) |  |
| Sine1 | 4 (4) | 0 (0) | 6 (6) |  |
| Sine500 | 3 (3) | 0 (0) | 0 (0) |  |
| STAGGER1 | 2 (2) | 0 (0) | 0 (0) |  |
| Total | 30 (30) | 2 (2) | 31 (22)* |  |

† Time [s]: total wall-clock time per stream (ARF learning + prototype selection + detection); — = not reported in the paper.
TP/FN/FP of our groups: the paper's definition (Sec. 6.2.1), an alarm at t detects the drift at t_d if t ∈ [t_d − 1.5·C, t_d + D + 1.5·C].
critA_or_5pc_g40_G_KM_tree: Google Colab, Python 3.13.18, numpy 2.4.6, pandas 2.2.3, river 0.22.0, scikit-learn 1.6.1, commit 14f9aa5, 7e45038, grace 40, distance tree; np.in1d→np.isin compatibility fix.
critA_or_5pc_g40_G_KM_tree deviation: selector G_KM with n_prototypes=5: A-PETE has no fixed-count option (paper header says A-PETE)
critA_or_5pc_g40_G_KM_tree deviation: distance=tree passed to RaceP (the paper script accepts --distance but does not forward it)
critA_or_5pc_g40_G_KM_tree deviation: grace_period=40 from Fig. 4 (code default is 20)
critA_or_5pc_g40_G_KM_tree deviation: variant A (thesis): alarm if PRI or the criticism witness exceeds its own mean + 3 std
