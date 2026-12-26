# critMMD_1000_g40_tree_a0.05_s2 vs base_1000_g40_tree_a0.05_s2

Cells: ours (reference); `*` = differs. Exact streams: 2/12 (same TP/FN/FP and, where both groups record them, the same alarm positions).

| Data stream | TP | FN | FP | Note |
|---|---|---|---|---|
| Mixed1 | 1 (1) | 0 (0) | 0 (0) |  |
| Plane100 | 2 (4)* | 2 (0)* | 0 (1)* | alarms differ: [55000, 94000] vs [55000, 56000, 77000, 78000, 79000, 83000, 94000] |
| Plane1000 | 0 (3)* | 3 (0)* | 0 (0) | alarms differ: [] vs [49000, 73000, 89000] |
| Plane5000 | 0 (2)* | 2 (0)* | 0 (2)* | alarms differ: [] vs [48000, 78000, 79000, 83000, 84000] |
| Random Tree20 | 3 (3) | 0 (0) | 5 (6)* | alarms differ: [43000, 50000, 60000, 65000, 76000, 79000, 80000, 89000, 99000] vs [42000, 43000, 49000, 50000, 52000, 55000, 68000, 70000, 79000, 80000, 81000, 82000, 96000] |
| Random Tree500 | 3 (3) | 0 (0) | 4 (7)* | alarms differ: [51000, 71000, 72000, 78000, 91000, 95000, 97000, 98000] vs [43000, 45000, 50000, 51000, 64000, 65000, 66000, 67000, 68000, 69000, 70000, 71000, 90000, 91000, 92000] |
| RBF1 | 1 (2)* | 2 (1)* | 0 (0) | alarms differ: [47000] vs [63000, 89000] |
| RBF3000 | 1 (1) | 1 (1) | 0 (0) |  |
| SEA1 | 0 (2)* | 2 (0)* | 0 (3)* | alarms differ: [] vs [54000, 62000, 78000, 84000, 93000] |
| Sine1 | 4 (4) | 0 (0) | 6 (0)* | alarms differ: [43000, 56000, 57000, 60000, 61000, 62000, 63000, 64000, 65000, 66000, 67000, 81000] vs [42000, 43000, 55000, 56000, 66000, 67000, 68000, 81000, 82000] |
| Sine500 | 2 (3)* | 1 (0)* | 11 (0)* | alarms differ: [60000, 61000, 64000, 71000, 73000, 74000, 77000, 78000, 88000, 90000, 91000, 93000, 95000, 98000, 99000] vs [41000, 42000, 60000, 61000, 73000] |
| STAGGER1 | 1 (2)* | 1 (0)* | 0 (0) | alarms differ: [70000] vs [43000, 44000, 69000, 70000] |
| Total | 18 (30)* | 14 (2)* | 26 (19)* |  |

† Time [s]: total wall-clock time per stream (ARF learning + prototype selection + detection); — = not reported in the paper.
TP/FN/FP of our groups: the paper's definition (Sec. 6.2.1), an alarm at t detects the drift at t_d if t ∈ [t_d − 1.5·C, t_d + D + 1.5·C].
critMMD_1000_g40_tree_a0.05_s2: Google Colab, Python 3.13.18, numpy 2.4.6, pandas 2.2.3, river 0.22.0, scikit-learn 1.6.1, commit 10d14ae, grace 40, distance tree; np.in1d→np.isin compatibility fix.
critMMD_1000_g40_tree_a0.05_s2 deviation: grace_period=40 from Fig. 4 (code default is 20)
critMMD_1000_g40_tree_a0.05_s2 deviation: distance=tree passed to RaceP (the paper script accepts --distance but does not forward it)
critMMD_1000_g40_tree_a0.05_s2 deviation: ablation of B (thesis): MMD between the chunk and the previous prototypes instead of PRI
critMMD_1000_g40_tree_a0.05_s2 deviation: seed=2 for the stream generator and the ARF (paper and code: 42); thesis robustness check over seeds
