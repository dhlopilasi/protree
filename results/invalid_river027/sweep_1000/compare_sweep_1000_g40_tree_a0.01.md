# sweep_1000_g40_tree_a0.01 vs paper_racep_apete_1000_dynamic

Cells: ours (reference); `*` = differs. Exact streams: 0/12 (same TP/FN/FP and, where both groups record them, the same alarm positions).

| Data stream | TP | FN | FP | Note |
|---|---|---|---|---|
| Mixed1 | 0 (1)* | 1 (0)* | 0 (1)* |  |
| Plane100 | 0 (4)* | 4 (0)* | 0 (1)* |  |
| Plane1000 | 0 (3)* | 3 (0)* | 0 (2)* |  |
| Plane5000 | 0 (1)* | 2 (1)* | 0 (6)* |  |
| Random Tree20 | 0 (3)* | 3 (0)* | 0 (1)* |  |
| Random Tree500 | 0 (3)* | 3 (0)* | 0 (0) |  |
| RBF1 | 0 (3)* | 3 (0)* | 0 (7)* |  |
| RBF3000 | 0 (2)* | 2 (0)* | 0 (10)* |  |
| SEA1 | 0 (0) | 2 (2) | 0 (2)* |  |
| Sine1 | 0 (4)* | 4 (0)* | 0 (4)* |  |
| Sine500 | 0 (3)* | 3 (0)* | 0 (0) |  |
| STAGGER1 | 0 (2)* | 2 (0)* | 0 (0) |  |
| Total | 0 (29)* | 32 (3)* | 0 (34)* |  |

† Time [s]: total wall-clock time per stream (ARF learning + prototype selection + detection); — = not reported in the paper.
sweep_1000_g40_tree_a0.01: Google Colab, Python 3.13.18, numpy 2.4.6, pandas 2.2.3, river 0.27.0, scikit-learn 1.6.1, commit b8391a0, grace 40, distance tree; np.in1d→np.isin compatibility fix.
sweep_1000_g40_tree_a0.01 deviation: grace_period=40 from Fig. 4 (code default is 20)
sweep_1000_g40_tree_a0.01 deviation: distance=tree passed to RaceP (the paper script accepts --distance but does not forward it)
sweep_1000_g40_tree_a0.01 deviation: alpha=0.01 from the README example (code default is 0.05)
