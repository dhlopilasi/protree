# critBn_5pc_g40_G_KM_tree vs base_5pc_g40_G_KM_tree

Cells: ours (reference); `*` = differs. Exact streams: 1/12 (same TP/FN/FP and, where both groups record them, the same alarm positions).

| Data stream | TP | FN | FP | Note |
|---|---|---|---|---|
| Mixed1 | 1 (1) | 0 (0) | 0 (5)* | alarms differ: [50000] vs [50000, 61000, 62000, 66000, 92000, 93000] |
| Plane100 | 3 (4)* | 1 (0)* | 1 (0)* | alarms differ: [49000, 55000, 77000, 94000] vs [55000, 56000, 77000, 78000, 83000, 84000, 94000] |
| Plane1000 | 1 (3)* | 2 (0)* | 0 (0) | alarms differ: [89000] vs [48000, 49000, 50000, 72000, 73000, 88000, 89000, 90000] |
| Plane5000 | 0 (2)* | 2 (0)* | 0 (0) | alarms differ: [] vs [45000, 46000, 48000, 76000, 77000, 78000, 80000, 81000] |
| Random Tree20 | 3 (3) | 0 (0) | 6 (0)* | alarms differ: [42000, 49000, 50000, 57000, 58000, 79000, 85000, 90000, 92000, 95000] vs [42000, 43000, 49000, 50000, 79000, 80000] |
| Random Tree500 | 3 (3) | 0 (0) | 0 (0) | alarms differ: [50000, 70000, 90000] vs [50000, 51000, 70000, 71000, 90000, 91000] |
| RBF1 | 2 (3)* | 1 (0)* | 1 (5)* | alarms differ: [47000, 63000, 95000] vs [47000, 48000, 57000, 59000, 60000, 63000, 71000, 77000, 88000, 89000] |
| RBF3000 | 2 (2) | 0 (0) | 1 (4)* | alarms differ: [44000, 71000, 74000, 95000] vs [44000, 45000, 46000, 47000, 52000, 57000, 59000, 71000, 72000, 73000, 74000, 84000] |
| SEA1 | 0 (0) | 2 (2) | 0 (2)* | alarms differ: [] vs [52000, 53000] |
| Sine1 | 1 (4)* | 3 (0)* | 0 (6)* | alarms differ: [67000] vs [42000, 43000, 45000, 46000, 48000, 49000, 51000, 55000, 56000, 67000, 68000, 69000, 81000, 82000] |
| Sine500 | 2 (3)* | 1 (0)* | 0 (0) | alarms differ: [60000, 73000] vs [41000, 42000, 43000, 60000, 61000, 73000, 74000, 75000] |
| STAGGER1 | 2 (2) | 0 (0) | 0 (0) |  |
| Total | 20 (30)* | 12 (2)* | 9 (22)* |  |

† Time [s]: total wall-clock time per stream (ARF learning + prototype selection + detection); — = not reported in the paper.
TP/FN/FP of our groups: the paper's definition (Sec. 6.2.1), an alarm at t detects the drift at t_d if t ∈ [t_d − 1.5·C, t_d + D + 1.5·C].
critBn_5pc_g40_G_KM_tree: Google Colab, Python 3.13.18, numpy 2.4.6, pandas 2.2.3, river 0.22.0, scikit-learn 1.6.1, commit 14f9aa5, 7e45038, grace 40, distance tree; np.in1d→np.isin compatibility fix.
critBn_5pc_g40_G_KM_tree deviation: selector G_KM with n_prototypes=5: A-PETE has no fixed-count option (paper header says A-PETE)
critBn_5pc_g40_G_KM_tree deviation: distance=tree passed to RaceP (the paper script accepts --distance but does not forward it)
critBn_5pc_g40_G_KM_tree deviation: grace_period=40 from Fig. 4 (code default is 20)
critBn_5pc_g40_G_KM_tree deviation: variant Bn (thesis, post-hoc, designed after seeing crit_v1): criticism witness minus its linear fit on the previous block's prototype count (fit on the reference window only)
