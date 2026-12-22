# sweep_3000_g20_tree_a0.01 vs paper_racep_apete_3000_dynamic

Cells: ours (reference); `*` = differs. Exact streams: 1/12 (same TP/FN/FP and, where both groups record them, the same alarm positions).

| Data stream | TP | FN | FP | Note |
|---|---|---|---|---|
| Mixed1 | 0 (1)* | 1 (0)* | 0 (0) |  |
| Plane100 | 0 (4)* | 4 (0)* | 0 (0) |  |
| Plane1000 | 1 (3)* | 2 (0)* | 0 (0) |  |
| Plane5000 | 0 (2)* | 2 (0)* | 0 (0) |  |
| Random Tree20 | 0 (3)* | 3 (0)* | 0 (2)* |  |
| Random Tree500 | 2 (3)* | 1 (0)* | 0 (0) |  |
| RBF1 | 2 (3)* | 1 (0)* | 0 (0) |  |
| RBF3000 | 0 (2)* | 2 (0)* | 0 (0) |  |
| SEA1 | 0 (0) | 2 (2) | 0 (0) |  |
| Sine1 | 1 (4)* | 3 (0)* | 0 (0) |  |
| Sine500 | 2 (3)* | 1 (0)* | 0 (0) |  |
| STAGGER1 | 0 (2)* | 2 (0)* | 0 (0) |  |
| Total | 8 (30)* | 24 (2)* | 0 (2)* |  |

† Time [s]: total wall-clock time per stream (ARF learning + prototype selection + detection); — = not reported in the paper.
TP/FN/FP of our groups: the paper's definition (Sec. 6.2.1), an alarm at t detects the drift at t_d if t ∈ [t_d − 1.5·C, t_d + D + 1.5·C].
sweep_3000_g20_tree_a0.01: Google Colab, Python 3.13.18, numpy 2.4.6, pandas 2.2.3, river 0.22.0, scikit-learn 1.6.1, commit dac3d1d, e61b99a, grace 20, distance tree; np.in1d→np.isin compatibility fix.
sweep_3000_g20_tree_a0.01 deviation: distance=tree passed to RaceP (the paper script accepts --distance but does not forward it)
sweep_3000_g20_tree_a0.01 deviation: alpha=0.01 from the README example (code default is 0.05)
