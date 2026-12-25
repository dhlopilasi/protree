# critBn_1000_g40_tree_a0.05 vs base_1000_g40_tree_a0.05

Cells: ours (reference); `*` = differs. Exact streams: 1/12 (same TP/FN/FP and, where both groups record them, the same alarm positions).

| Data stream | TP | FN | FP | Note |
|---|---|---|---|---|
| Mixed1 | 0 (1)* | 1 (0)* | 8 (1)* | alarms differ: [53000, 59000, 74000, 77000, 84000, 85000, 93000, 96000] vs [50000, 54000] |
| Plane100 | 0 (4)* | 4 (0)* | 0 (1)* | alarms differ: [] vs [55000, 56000, 77000, 82000, 83000, 84000, 92000, 94000] |
| Plane1000 | 0 (3)* | 3 (0)* | 0 (2)* | alarms differ: [] vs [48000, 49000, 50000, 57000, 62000, 72000, 74000, 89000, 90000] |
| Plane5000 | 0 (2)* | 2 (0)* | 1 (5)* | alarms differ: [91000] vs [47000, 48000, 49000, 62000, 80000, 81000, 82000, 83000, 85000, 95000] |
| Random Tree20 | 2 (3)* | 1 (0)* | 0 (3)* | alarms differ: [42000, 79000] vs [42000, 43000, 49000, 50000, 61000, 74000, 75000, 79000, 80000] |
| Random Tree500 | 3 (3) | 0 (0) | 1 (0)* | alarms differ: [50000, 51000, 60000, 70000, 71000, 90000] vs [51000, 70000, 71000, 91000] |
| RBF1 | 3 (3) | 0 (0) | 3 (8)* | alarms differ: [47000, 48000, 64000, 80000, 90000, 93000, 96000] vs [47000, 54000, 55000, 56000, 57000, 63000, 64000, 89000, 90000, 92000, 93000, 95000, 96000] |
| RBF3000 | 2 (2) | 0 (0) | 4 (13)* | alarms differ: [44000, 47000, 60000, 65000, 72000, 90000, 96000] vs [45000, 46000, 50000, 51000, 54000, 55000, 56000, 57000, 72000, 73000, 74000, 81000, 82000, 88000, 89000, 95000, 96000, 99000] |
| SEA1 | 0 (1)* | 2 (1)* | 0 (2)* | alarms differ: [] vs [56000, 57000, 88000] |
| Sine1 | 4 (4) | 0 (0) | 6 (1)* | alarms differ: [44000, 45000, 49000, 54000, 67000, 70000, 71000, 73000, 75000, 80000] vs [42000, 43000, 51000, 55000, 56000, 67000, 68000, 81000, 82000] |
| Sine500 | 2 (3)* | 1 (0)* | 15 (2)* | alarms differ: [55000, 60000, 73000, 74000, 75000, 76000, 80000, 83000, 84000, 85000, 86000, 87000, 88000, 90000, 92000, 95000, 96000, 97000, 98000] vs [41000, 42000, 60000, 61000, 73000, 82000, 84000] |
| STAGGER1 | 2 (2) | 0 (0) | 0 (0) |  |
| Total | 18 (31)* | 14 (1)* | 38 (38) |  |

† Time [s]: total wall-clock time per stream (ARF learning + prototype selection + detection); — = not reported in the paper.
TP/FN/FP of our groups: the paper's definition (Sec. 6.2.1), an alarm at t detects the drift at t_d if t ∈ [t_d − 1.5·C, t_d + D + 1.5·C].
critBn_1000_g40_tree_a0.05: Google Colab, Python 3.13.18, numpy 2.4.6, pandas 2.2.3, river 0.22.0, scikit-learn 1.6.1, commit 5a65867, efc3ce3, grace 40, distance tree; np.in1d→np.isin compatibility fix.
critBn_1000_g40_tree_a0.05 deviation: grace_period=40 from Fig. 4 (code default is 20)
critBn_1000_g40_tree_a0.05 deviation: distance=tree passed to RaceP (the paper script accepts --distance but does not forward it)
critBn_1000_g40_tree_a0.05 deviation: variant Bn (thesis, post-hoc, designed after seeing crit_v1): criticism witness minus its linear fit on the previous block's prototype count (fit on the reference window only)
