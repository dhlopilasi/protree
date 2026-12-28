# critBn_20pc_g40_G_KM_tree vs base_20pc_g40_G_KM_tree

Cells: ours (reference); `*` = differs. Exact streams: 1/12 (same TP/FN/FP and, where both groups record them, the same alarm positions).

| Data stream | TP | FN | FP | Note |
|---|---|---|---|---|
| Mixed1 | 1 (1) | 0 (0) | 0 (1)* | alarms differ: [50000] vs [49000, 50000, 85000] |
| Plane100 | 4 (4) | 0 (0) | 2 (3)* | alarms differ: [55000, 56000, 77000, 78000, 83000, 84000, 91000, 94000, 95000, 96000] vs [55000, 56000, 59000, 77000, 78000, 83000, 84000, 86000, 94000, 95000, 96000] |
| Plane1000 | 3 (3) | 0 (0) | 5 (0)* | alarms differ: [48000, 49000, 51000, 64000, 69000, 70000, 72000, 73000, 74000, 75000, 87000, 88000, 89000, 90000] vs [48000, 49000, 50000, 72000, 73000, 88000, 89000, 90000] |
| Plane5000 | 2 (2) | 0 (0) | 3 (3) | alarms differ: [45000, 46000, 55000, 69000, 75000, 76000, 77000, 78000, 79000, 82000] vs [43000, 44000, 45000, 46000, 47000, 48000, 75000, 76000, 77000, 78000, 79000, 80000, 81000, 82000, 85000, 89000] |
| Random Tree20 | 3 (3) | 0 (0) | 7 (13)* | alarms differ: [42000, 44000, 46000, 49000, 50000, 51000, 52000, 54000, 57000, 74000, 76000, 79000, 80000, 81000] vs [42000, 43000, 44000, 46000, 47000, 49000, 50000, 51000, 55000, 57000, 59000, 61000, 79000, 80000, 81000, 82000, 84000, 86000, 87000, 89000, 92000] |
| Random Tree500 | 3 (3) | 0 (0) | 5 (9)* | alarms differ: [50000, 51000, 52000, 53000, 54000, 55000, 56000, 61000, 70000, 71000, 90000, 91000, 92000] vs [50000, 51000, 52000, 70000, 71000, 72000, 73000, 74000, 75000, 76000, 77000, 90000, 91000, 92000, 94000, 95000, 96000, 98000] |
| RBF1 | 3 (3) | 0 (0) | 3 (0)* | alarms differ: [44000, 47000, 48000, 50000, 63000, 88000, 89000, 90000, 93000] vs [47000, 48000, 63000, 88000, 89000] |
| RBF3000 | 2 (2) | 0 (0) | 1 (0)* | alarms differ: [44000, 47000, 49000, 71000, 74000] vs [44000, 45000, 46000, 47000, 71000, 72000, 73000, 74000] |
| SEA1 | 0 (0) | 2 (2) | 0 (2)* | alarms differ: [] vs [63000, 83000] |
| Sine1 | 4 (4) | 0 (0) | 0 (4)* | alarms differ: [43000, 55000, 56000, 67000, 68000, 81000] vs [42000, 43000, 44000, 47000, 52000, 55000, 56000, 67000, 68000, 78000, 81000, 82000, 89000] |
| Sine500 | 2 (3)* | 1 (0)* | 4 (1)* | alarms differ: [45000, 46000, 60000, 61000, 73000, 74000, 81000, 97000] vs [41000, 42000, 43000, 60000, 61000, 73000, 74000, 89000] |
| STAGGER1 | 2 (2) | 0 (0) | 0 (0) |  |
| Total | 29 (30)* | 3 (2)* | 30 (36)* |  |

† Time [s]: total wall-clock time per stream (ARF learning + prototype selection + detection); — = not reported in the paper.
TP/FN/FP of our groups: the paper's definition (Sec. 6.2.1), an alarm at t detects the drift at t_d if t ∈ [t_d − 1.5·C, t_d + D + 1.5·C].
critBn_20pc_g40_G_KM_tree: Google Colab, Python 3.13.18, numpy 2.4.6, pandas 2.2.3, river 0.22.0, scikit-learn 1.6.1, commit 23d2ad7, grace 40, distance tree; np.in1d→np.isin compatibility fix.
critBn_20pc_g40_G_KM_tree deviation: selector G_KM with n_prototypes=20: not in the paper (its fixed setting is 5 per class); supplementary setting
critBn_20pc_g40_G_KM_tree deviation: distance=tree passed to RaceP (the paper script accepts --distance but does not forward it)
critBn_20pc_g40_G_KM_tree deviation: grace_period=40 from Fig. 4 (code default is 20)
critBn_20pc_g40_G_KM_tree deviation: variant Bn (thesis, post-hoc, designed after seeing crit_v1): criticism witness minus its linear fit on the previous block's prototype count (fit on the reference window only)
