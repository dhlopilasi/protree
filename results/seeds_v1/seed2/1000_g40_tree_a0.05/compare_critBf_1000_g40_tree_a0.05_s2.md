# critBf_1000_g40_tree_a0.05_s2 vs base_1000_g40_tree_a0.05_s2

Cells: ours (reference); `*` = differs. Exact streams: 1/12 (same TP/FN/FP and, where both groups record them, the same alarm positions).

| Data stream | TP | FN | FP | Note |
|---|---|---|---|---|
| Mixed1 | 0 (1)* | 1 (0)* | 0 (0) | alarms differ: [] vs [50000] |
| Plane100 | 2 (4)* | 2 (0)* | 0 (1)* | alarms differ: [55000, 94000] vs [55000, 56000, 77000, 78000, 79000, 83000, 94000] |
| Plane1000 | 0 (3)* | 3 (0)* | 0 (0) | alarms differ: [] vs [49000, 73000, 89000] |
| Plane5000 | 0 (2)* | 2 (0)* | 0 (2)* | alarms differ: [] vs [48000, 78000, 79000, 83000, 84000] |
| Random Tree20 | 3 (3) | 0 (0) | 7 (6)* | alarms differ: [42000, 43000, 49000, 50000, 60000, 61000, 65000, 76000, 79000, 80000, 88000, 89000, 99000] vs [42000, 43000, 49000, 50000, 52000, 55000, 68000, 70000, 79000, 80000, 81000, 82000, 96000] |
| Random Tree500 | 2 (3)* | 1 (0)* | 0 (7)* | alarms differ: [51000, 90000, 91000] vs [43000, 45000, 50000, 51000, 64000, 65000, 66000, 67000, 68000, 69000, 70000, 71000, 90000, 91000, 92000] |
| RBF1 | 0 (2)* | 3 (1)* | 0 (0) | alarms differ: [] vs [63000, 89000] |
| RBF3000 | 0 (1)* | 2 (1)* | 0 (0) | alarms differ: [] vs [73000, 74000] |
| SEA1 | 0 (2)* | 2 (0)* | 0 (3)* | alarms differ: [] vs [54000, 62000, 78000, 84000, 93000] |
| Sine1 | 4 (4) | 0 (0) | 2 (0)* | alarms differ: [43000, 57000, 60000, 61000, 66000, 67000, 81000] vs [42000, 43000, 55000, 56000, 66000, 67000, 68000, 81000, 82000] |
| Sine500 | 2 (3)* | 1 (0)* | 1 (0)* | alarms differ: [60000, 64000, 73000] vs [41000, 42000, 60000, 61000, 73000] |
| STAGGER1 | 2 (2) | 0 (0) | 0 (0) |  |
| Total | 15 (30)* | 17 (2)* | 10 (19)* |  |

† Time [s]: total wall-clock time per stream (ARF learning + prototype selection + detection); — = not reported in the paper.
TP/FN/FP of our groups: the paper's definition (Sec. 6.2.1), an alarm at t detects the drift at t_d if t ∈ [t_d − 1.5·C, t_d + D + 1.5·C].
critBf_1000_g40_tree_a0.05_s2: Google Colab, Python 3.13.18, numpy 2.4.6, pandas 2.2.3, river 0.22.0, scikit-learn 1.6.1, commit 10d14ae, grace 40, distance tree; np.in1d→np.isin compatibility fix.
critBf_1000_g40_tree_a0.05_s2 deviation: grace_period=40 from Fig. 4 (code default is 20)
critBf_1000_g40_tree_a0.05_s2 deviation: distance=tree passed to RaceP (the paper script accepts --distance but does not forward it)
critBf_1000_g40_tree_a0.05_s2 deviation: variant Bf (thesis, post-hoc, designed after seeing crit_v1): criticism witness over a fixed 5 criticisms per class instead of one per previous prototype (crit_v2 runs, 5 streams)
critBf_1000_g40_tree_a0.05_s2 deviation: seed=2 for the stream generator and the ARF (paper and code: 42); thesis robustness check over seeds
