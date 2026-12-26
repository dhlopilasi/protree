# critA_or_1000_g40_tree_a0.05_s2 vs base_1000_g40_tree_a0.05_s2

Cells: ours (reference); `*` = differs. Exact streams: 8/12 (same TP/FN/FP and, where both groups record them, the same alarm positions).

| Data stream | TP | FN | FP | Note |
|---|---|---|---|---|
| Mixed1 | 1 (1) | 0 (0) | 0 (0) |  |
| Plane100 | 4 (4) | 0 (0) | 1 (1) |  |
| Plane1000 | 3 (3) | 0 (0) | 0 (0) |  |
| Plane5000 | 2 (2) | 0 (0) | 2 (2) |  |
| Random Tree20 | 3 (3) | 0 (0) | 14 (6)* | alarms differ: [42000, 43000, 49000, 50000, 52000, 55000, 60000, 61000, 65000, 68000, 70000, 76000, 79000, 80000, 81000, 82000, 85000, 88000, 89000, 96000, 99000] vs [42000, 43000, 49000, 50000, 52000, 55000, 68000, 70000, 79000, 80000, 81000, 82000, 96000] |
| Random Tree500 | 3 (3) | 0 (0) | 9 (7)* | alarms differ: [43000, 45000, 50000, 51000, 64000, 65000, 66000, 67000, 68000, 69000, 70000, 71000, 78000, 90000, 91000, 92000, 98000] vs [43000, 45000, 50000, 51000, 64000, 65000, 66000, 67000, 68000, 69000, 70000, 71000, 90000, 91000, 92000] |
| RBF1 | 2 (2) | 1 (1) | 0 (0) |  |
| RBF3000 | 1 (1) | 1 (1) | 0 (0) |  |
| SEA1 | 2 (2) | 0 (0) | 3 (3) |  |
| Sine1 | 4 (4) | 0 (0) | 9 (0)* | alarms differ: [42000, 43000, 55000, 56000, 57000, 58000, 59000, 60000, 61000, 62000, 63000, 64000, 65000, 66000, 67000, 68000, 74000, 81000, 82000] vs [42000, 43000, 55000, 56000, 66000, 67000, 68000, 81000, 82000] |
| Sine500 | 3 (3) | 0 (0) | 12 (0)* | alarms differ: [41000, 42000, 60000, 61000, 64000, 71000, 73000, 74000, 77000, 78000, 88000, 90000, 91000, 93000, 94000, 95000, 98000, 99000] vs [41000, 42000, 60000, 61000, 73000] |
| STAGGER1 | 2 (2) | 0 (0) | 0 (0) |  |
| Total | 30 (30) | 2 (2) | 50 (19)* |  |

† Time [s]: total wall-clock time per stream (ARF learning + prototype selection + detection); — = not reported in the paper.
TP/FN/FP of our groups: the paper's definition (Sec. 6.2.1), an alarm at t detects the drift at t_d if t ∈ [t_d − 1.5·C, t_d + D + 1.5·C].
critA_or_1000_g40_tree_a0.05_s2: Google Colab, Python 3.13.18, numpy 2.4.6, pandas 2.2.3, river 0.22.0, scikit-learn 1.6.1, commit 10d14ae, grace 40, distance tree; np.in1d→np.isin compatibility fix.
critA_or_1000_g40_tree_a0.05_s2 deviation: grace_period=40 from Fig. 4 (code default is 20)
critA_or_1000_g40_tree_a0.05_s2 deviation: distance=tree passed to RaceP (the paper script accepts --distance but does not forward it)
critA_or_1000_g40_tree_a0.05_s2 deviation: variant A (thesis): alarm if PRI or the criticism witness exceeds its own mean + 3 std
critA_or_1000_g40_tree_a0.05_s2 deviation: seed=2 for the stream generator and the ARF (paper and code: 42); thesis robustness check over seeds
