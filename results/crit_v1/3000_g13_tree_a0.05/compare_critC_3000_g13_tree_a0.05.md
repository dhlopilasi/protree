# critC_3000_g13_tree_a0.05 vs base_3000_g13_tree_a0.05

Cells: ours (reference); `*` = differs. Exact streams: 12/12 (same TP/FN/FP and, where both groups record them, the same alarm positions).

| Data stream | TP | FN | FP | Note |
|---|---|---|---|---|
| Mixed1 | 1 (1) | 0 (0) | 0 (0) |  |
| Plane100 | 4 (4) | 0 (0) | 0 (0) |  |
| Plane1000 | 3 (3) | 0 (0) | 1 (1) |  |
| Plane5000 | 2 (2) | 0 (0) | 0 (0) |  |
| Random Tree20 | 3 (3) | 0 (0) | 0 (0) |  |
| Random Tree500 | 3 (3) | 0 (0) | 0 (0) |  |
| RBF1 | 3 (3) | 0 (0) | 0 (0) |  |
| RBF3000 | 2 (2) | 0 (0) | 2 (2) |  |
| SEA1 | 1 (1) | 1 (1) | 3 (3) |  |
| Sine1 | 4 (4) | 0 (0) | 0 (0) |  |
| Sine500 | 3 (3) | 0 (0) | 1 (1) |  |
| STAGGER1 | 2 (2) | 0 (0) | 0 (0) |  |
| Total | 31 (31) | 1 (1) | 7 (7) |  |

† Time [s]: total wall-clock time per stream (ARF learning + prototype selection + detection); — = not reported in the paper.
TP/FN/FP of our groups: the paper's definition (Sec. 6.2.1), an alarm at t detects the drift at t_d if t ∈ [t_d − 1.5·C, t_d + D + 1.5·C].
critC_3000_g13_tree_a0.05: Google Colab, Python 3.13.18, numpy 2.4.6, pandas 2.2.3, river 0.22.0, scikit-learn 1.6.1, commit 14f9aa5, 7e45038, grace 13, distance tree; np.in1d→np.isin compatibility fix.
critC_3000_g13_tree_a0.05 deviation: grace_period=13: about 40 000 samples of chunk 3000, like Fig. 4's 40 chunks of 1000 (the paper does not state the chunk-3000 value; code default is 20)
critC_3000_g13_tree_a0.05 deviation: distance=tree passed to RaceP (the paper script accepts --distance but does not forward it)
critC_3000_g13_tree_a0.05 deviation: variant C (thesis): PRI alarms; criticisms only explain the chunk
