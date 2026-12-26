# critA_or_3000_g13_tree_a0.05_s2 vs base_3000_g13_tree_a0.05_s2

Cells: ours (reference); `*` = differs. Exact streams: 6/12 (same TP/FN/FP and, where both groups record them, the same alarm positions).

| Data stream | TP | FN | FP | Note |
|---|---|---|---|---|
| Mixed1 | 0 (0) | 1 (1) | 0 (0) |  |
| Plane100 | 4 (4) | 0 (0) | 0 (0) |  |
| Plane1000 | 3 (3) | 0 (0) | 0 (0) |  |
| Plane5000 | 2 (2) | 0 (0) | 0 (0) |  |
| Random Tree20 | 3 (3) | 0 (0) | 0 (0) | alarms differ: [42000, 45000, 48000, 51000, 78000, 81000, 84000] vs [42000, 45000, 48000, 51000, 78000, 81000] |
| Random Tree500 | 3 (3) | 0 (0) | 0 (0) | alarms differ: [48000, 51000, 66000, 69000, 72000, 75000, 90000, 93000] vs [48000, 51000, 66000, 69000, 72000, 90000, 93000] |
| RBF1 | 3 (3) | 0 (0) | 0 (0) |  |
| RBF3000 | 2 (2) | 0 (0) | 0 (0) | alarms differ: [45000, 72000, 75000] vs [45000, 75000] |
| SEA1 | 0 (0) | 2 (2) | 1 (0)* | alarms differ: [48000] vs [] |
| Sine1 | 4 (4) | 0 (0) | 1 (0)* | alarms differ: [42000, 45000, 54000, 57000, 60000, 63000, 66000, 69000, 81000, 87000] vs [42000, 45000, 54000, 57000, 60000, 66000, 69000, 81000] |
| Sine500 | 3 (3) | 0 (0) | 4 (0)* | alarms differ: [39000, 42000, 60000, 63000, 72000, 75000, 78000, 81000, 90000, 93000, 99000] vs [39000, 42000, 60000, 63000, 72000] |
| STAGGER1 | 2 (2) | 0 (0) | 0 (0) |  |
| Total | 29 (29) | 3 (3) | 6 (0)* |  |

† Time [s]: total wall-clock time per stream (ARF learning + prototype selection + detection); — = not reported in the paper.
TP/FN/FP of our groups: the paper's definition (Sec. 6.2.1), an alarm at t detects the drift at t_d if t ∈ [t_d − 1.5·C, t_d + D + 1.5·C].
critA_or_3000_g13_tree_a0.05_s2: Google Colab, Python 3.13.18, numpy 2.4.6, pandas 2.2.3, river 0.22.0, scikit-learn 1.6.1, commit 10d14ae, grace 13, distance tree; np.in1d→np.isin compatibility fix.
critA_or_3000_g13_tree_a0.05_s2 deviation: grace_period=13: about 40 000 samples of chunk 3000, like Fig. 4's 40 chunks of 1000 (the paper does not state the chunk-3000 value; code default is 20)
critA_or_3000_g13_tree_a0.05_s2 deviation: distance=tree passed to RaceP (the paper script accepts --distance but does not forward it)
critA_or_3000_g13_tree_a0.05_s2 deviation: variant A (thesis): alarm if PRI or the criticism witness exceeds its own mean + 3 std
critA_or_3000_g13_tree_a0.05_s2 deviation: seed=2 for the stream generator and the ARF (paper and code: 42); thesis robustness check over seeds
