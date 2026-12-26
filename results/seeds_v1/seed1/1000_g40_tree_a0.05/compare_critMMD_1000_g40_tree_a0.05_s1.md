# critMMD_1000_g40_tree_a0.05_s1 vs base_1000_g40_tree_a0.05_s1

Cells: ours (reference); `*` = differs. Exact streams: 0/12 (same TP/FN/FP and, where both groups record them, the same alarm positions).

| Data stream | TP | FN | FP | Note |
|---|---|---|---|---|
| Mixed1 | 0 (0) | 1 (1) | 0 (1)* | alarms differ: [] vs [76000] |
| Plane100 | 0 (4)* | 4 (0)* | 0 (2)* | alarms differ: [] vs [54000, 55000, 56000, 77000, 78000, 83000, 84000, 88000, 89000, 94000] |
| Plane1000 | 0 (3)* | 3 (0)* | 0 (2)* | alarms differ: [] vs [49000, 50000, 72000, 73000, 74000, 75000, 77000, 88000, 89000, 90000] |
| Plane5000 | 0 (2)* | 2 (0)* | 0 (1)* | alarms differ: [] vs [47000, 49000, 79000, 80000, 81000, 89000] |
| Random Tree20 | 3 (3) | 0 (0) | 4 (1)* | alarms differ: [42000, 47000, 50000, 58000, 60000, 68000, 79000, 80000] vs [42000, 43000, 49000, 50000, 54000, 79000, 80000] |
| Random Tree500 | 3 (3) | 0 (0) | 0 (1)* | alarms differ: [50000, 51000, 70000, 71000, 90000, 91000] vs [50000, 51000, 59000, 70000, 71000, 90000, 91000] |
| RBF1 | 1 (3)* | 2 (0)* | 0 (9)* | alarms differ: [89000] vs [47000, 50000, 51000, 56000, 63000, 64000, 65000, 71000, 75000, 83000, 84000, 89000, 91000] |
| RBF3000 | 2 (2) | 0 (0) | 0 (3)* | alarms differ: [45000, 46000, 73000] vs [46000, 50000, 51000, 72000, 73000, 74000, 96000] |
| SEA1 | 0 (0) | 2 (2) | 0 (1)* | alarms differ: [] vs [44000] |
| Sine1 | 4 (4) | 0 (0) | 12 (6)* | alarms differ: [43000, 57000, 58000, 59000, 60000, 61000, 62000, 64000, 65000, 67000, 81000, 86000, 89000, 92000, 95000, 96000] vs [42000, 43000, 55000, 56000, 67000, 68000, 81000, 83000, 84000, 89000, 90000, 92000, 94000] |
| Sine500 | 3 (3) | 0 (0) | 17 (3)* | alarms differ: [41000, 60000, 73000, 74000, 76000, 77000, 80000, 82000, 84000, 85000, 86000, 88000, 89000, 90000, 91000, 92000, 93000, 94000, 95000, 96000, 97000] vs [42000, 60000, 73000, 74000, 78000, 79000, 96000] |
| STAGGER1 | 1 (2)* | 1 (0)* | 0 (0) | alarms differ: [43000, 44000] vs [43000, 44000, 69000, 70000] |
| Total | 17 (29)* | 15 (3)* | 33 (30)* |  |

† Time [s]: total wall-clock time per stream (ARF learning + prototype selection + detection); — = not reported in the paper.
TP/FN/FP of our groups: the paper's definition (Sec. 6.2.1), an alarm at t detects the drift at t_d if t ∈ [t_d − 1.5·C, t_d + D + 1.5·C].
critMMD_1000_g40_tree_a0.05_s1: Google Colab, Python 3.13.18, numpy 2.4.6, pandas 2.2.3, river 0.22.0, scikit-learn 1.6.1, commit 10d14ae, grace 40, distance tree; np.in1d→np.isin compatibility fix.
critMMD_1000_g40_tree_a0.05_s1 deviation: grace_period=40 from Fig. 4 (code default is 20)
critMMD_1000_g40_tree_a0.05_s1 deviation: distance=tree passed to RaceP (the paper script accepts --distance but does not forward it)
critMMD_1000_g40_tree_a0.05_s1 deviation: ablation of B (thesis): MMD between the chunk and the previous prototypes instead of PRI
critMMD_1000_g40_tree_a0.05_s1 deviation: seed=1 for the stream generator and the ARF (paper and code: 42); thesis robustness check over seeds
