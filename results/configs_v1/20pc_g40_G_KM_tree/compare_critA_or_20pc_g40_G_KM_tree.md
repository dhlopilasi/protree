# critA_or_20pc_g40_G_KM_tree vs base_20pc_g40_G_KM_tree

Cells: ours (reference); `*` = differs. Exact streams: 4/12 (same TP/FN/FP and, where both groups record them, the same alarm positions).

| Data stream | TP | FN | FP | Note |
|---|---|---|---|---|
| Mixed1 | 1 (1) | 0 (0) | 1 (1) |  |
| Plane100 | 4 (4) | 0 (0) | 4 (3)* | alarms differ: [55000, 56000, 59000, 77000, 78000, 83000, 84000, 86000, 91000, 94000, 95000, 96000] vs [55000, 56000, 59000, 77000, 78000, 83000, 84000, 86000, 94000, 95000, 96000] |
| Plane1000 | 3 (3) | 0 (0) | 5 (0)* | alarms differ: [48000, 49000, 50000, 51000, 64000, 69000, 70000, 72000, 73000, 74000, 75000, 87000, 88000, 89000, 90000] vs [48000, 49000, 50000, 72000, 73000, 88000, 89000, 90000] |
| Plane5000 | 2 (2) | 0 (0) | 5 (3)* | alarms differ: [43000, 44000, 45000, 46000, 47000, 48000, 55000, 69000, 75000, 76000, 77000, 78000, 79000, 80000, 81000, 82000, 85000, 89000] vs [43000, 44000, 45000, 46000, 47000, 48000, 75000, 76000, 77000, 78000, 79000, 80000, 81000, 82000, 85000, 89000] |
| Random Tree20 | 3 (3) | 0 (0) | 17 (13)* | alarms differ: [42000, 43000, 44000, 46000, 47000, 49000, 50000, 51000, 52000, 54000, 55000, 57000, 59000, 61000, 74000, 76000, 79000, 80000, 81000, 82000, 84000, 86000, 87000, 89000, 92000] vs [42000, 43000, 44000, 46000, 47000, 49000, 50000, 51000, 55000, 57000, 59000, 61000, 79000, 80000, 81000, 82000, 84000, 86000, 87000, 89000, 92000] |
| Random Tree500 | 3 (3) | 0 (0) | 14 (9)* | alarms differ: [50000, 51000, 52000, 53000, 54000, 55000, 56000, 61000, 70000, 71000, 72000, 73000, 74000, 75000, 76000, 77000, 90000, 91000, 92000, 94000, 95000, 96000, 98000] vs [50000, 51000, 52000, 70000, 71000, 72000, 73000, 74000, 75000, 76000, 77000, 90000, 91000, 92000, 94000, 95000, 96000, 98000] |
| RBF1 | 3 (3) | 0 (0) | 3 (0)* | alarms differ: [44000, 47000, 48000, 50000, 63000, 88000, 89000, 90000, 93000] vs [47000, 48000, 63000, 88000, 89000] |
| RBF3000 | 2 (2) | 0 (0) | 1 (0)* | alarms differ: [44000, 45000, 46000, 47000, 49000, 71000, 72000, 73000, 74000] vs [44000, 45000, 46000, 47000, 71000, 72000, 73000, 74000] |
| SEA1 | 0 (0) | 2 (2) | 2 (2) |  |
| Sine1 | 4 (4) | 0 (0) | 4 (4) |  |
| Sine500 | 3 (3) | 0 (0) | 5 (1)* | alarms differ: [41000, 42000, 43000, 45000, 46000, 60000, 61000, 73000, 74000, 81000, 89000, 97000] vs [41000, 42000, 43000, 60000, 61000, 73000, 74000, 89000] |
| STAGGER1 | 2 (2) | 0 (0) | 0 (0) |  |
| Total | 30 (30) | 2 (2) | 61 (36)* |  |

† Time [s]: total wall-clock time per stream (ARF learning + prototype selection + detection); — = not reported in the paper.
TP/FN/FP of our groups: the paper's definition (Sec. 6.2.1), an alarm at t detects the drift at t_d if t ∈ [t_d − 1.5·C, t_d + D + 1.5·C].
critA_or_20pc_g40_G_KM_tree: Google Colab, Python 3.13.18, numpy 2.4.6, pandas 2.2.3, river 0.22.0, scikit-learn 1.6.1, commit 23d2ad7, grace 40, distance tree; np.in1d→np.isin compatibility fix.
critA_or_20pc_g40_G_KM_tree deviation: selector G_KM with n_prototypes=20: not in the paper (its fixed setting is 5 per class); supplementary setting
critA_or_20pc_g40_G_KM_tree deviation: distance=tree passed to RaceP (the paper script accepts --distance but does not forward it)
critA_or_20pc_g40_G_KM_tree deviation: grace_period=40 from Fig. 4 (code default is 20)
critA_or_20pc_g40_G_KM_tree deviation: variant A (thesis): alarm if PRI or the criticism witness exceeds its own mean + 3 std
