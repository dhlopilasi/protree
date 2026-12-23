# critA_or_1000_g40_tree_a0.05 vs base_1000_g40_tree_a0.05

Cells: ours (reference); `*` = differs. Exact streams: 9/12 (same TP/FN/FP and, where both groups record them, the same alarm positions).

| Data stream | TP | FN | FP | Note |
|---|---|---|---|---|
| Mixed1 | 1 (1) | 0 (0) | 1 (1) |  |
| Plane100 | 4 (4) | 0 (0) | 1 (1) |  |
| Plane1000 | 3 (3) | 0 (0) | 2 (2) |  |
| Plane5000 | 2 (2) | 0 (0) | 5 (5) |  |
| Random Tree20 | 3 (3) | 0 (0) | 3 (3) |  |
| Random Tree500 | 3 (3) | 0 (0) | 0 (0) | alarms differ: [50000, 51000, 70000, 71000, 90000, 91000] vs [51000, 70000, 71000, 91000] |
| RBF1 | 3 (3) | 0 (0) | 8 (8) |  |
| RBF3000 | 2 (2) | 0 (0) | 13 (13) |  |
| SEA1 | 1 (1) | 1 (1) | 2 (2) |  |
| Sine1 | 4 (4) | 0 (0) | 7 (1)* | alarms differ: [42000, 43000, 44000, 45000, 49000, 51000, 54000, 55000, 56000, 67000, 68000, 70000, 71000, 73000, 75000, 80000, 81000, 82000] vs [42000, 43000, 51000, 55000, 56000, 67000, 68000, 81000, 82000] |
| Sine500 | 3 (3) | 0 (0) | 15 (2)* | alarms differ: [41000, 42000, 60000, 61000, 73000, 74000, 75000, 76000, 80000, 82000, 83000, 84000, 85000, 86000, 87000, 88000, 90000, 92000, 95000, 96000, 97000, 98000] vs [41000, 42000, 60000, 61000, 73000, 82000, 84000] |
| STAGGER1 | 2 (2) | 0 (0) | 0 (0) |  |
| Total | 31 (31) | 1 (1) | 57 (38)* |  |

† Time [s]: total wall-clock time per stream (ARF learning + prototype selection + detection); — = not reported in the paper.
TP/FN/FP of our groups: the paper's definition (Sec. 6.2.1), an alarm at t detects the drift at t_d if t ∈ [t_d − 1.5·C, t_d + D + 1.5·C].
critA_or_1000_g40_tree_a0.05: Google Colab, Python 3.13.18, numpy 2.4.6, pandas 2.2.3, river 0.22.0, scikit-learn 1.6.1, commit 14f9aa5, 7e45038, grace 40, distance tree; np.in1d→np.isin compatibility fix.
critA_or_1000_g40_tree_a0.05 deviation: grace_period=40 from Fig. 4 (code default is 20)
critA_or_1000_g40_tree_a0.05 deviation: distance=tree passed to RaceP (the paper script accepts --distance but does not forward it)
critA_or_1000_g40_tree_a0.05 deviation: variant A (thesis): alarm if PRI or the criticism witness exceeds its own mean + 3 std
