# sweep_1000_g40_tree_a0.05 vs paper_racep_apete_1000_dynamic

Cells: ours (reference); `*` = differs. Exact streams: 4/12 (same TP/FN/FP and, where both groups record them, the same alarm positions).

| Data stream | TP | FN | FP | Note |
|---|---|---|---|---|
| Mixed1 | 1 (1) | 0 (0) | 1 (1) |  |
| Plane100 | 4 (4) | 0 (0) | 1 (1) |  |
| Plane1000 | 3 (3) | 0 (0) | 3 (2)* |  |
| Plane5000 | 0 (1)* | 2 (1)* | 10 (6)* |  |
| Random Tree20 | 3 (3) | 0 (0) | 3 (1)* |  |
| Random Tree500 | 3 (3) | 0 (0) | 0 (0) |  |
| RBF1 | 3 (3) | 0 (0) | 8 (7)* |  |
| RBF3000 | 2 (2) | 0 (0) | 16 (10)* |  |
| SEA1 | 1 (0)* | 1 (2)* | 2 (2) |  |
| Sine1 | 4 (4) | 0 (0) | 1 (4)* |  |
| Sine500 | 3 (3) | 0 (0) | 2 (0)* |  |
| STAGGER1 | 2 (2) | 0 (0) | 0 (0) |  |
| Total | 29 (29) | 3 (3) | 47 (34)* |  |

† Time [s]: total wall-clock time per stream (ARF learning + prototype selection + detection); — = not reported in the paper.
TP/FN/FP of our groups: the rule of scripts/experiment-detect-drift.py, an alarm at t detects the drift at t_d if t ∈ [t_d − D − 1.5·C, t_d + 1.5·C].
sweep_1000_g40_tree_a0.05: Google Colab, Python 3.13.18, numpy 2.4.6, pandas 2.2.3, river 0.22.0, scikit-learn 1.6.1, commit dac3d1d, e61b99a, grace 40, distance tree; np.in1d→np.isin compatibility fix.
sweep_1000_g40_tree_a0.05 deviation: grace_period=40 from Fig. 4 (code default is 20)
sweep_1000_g40_tree_a0.05 deviation: distance=tree passed to RaceP (the paper script accepts --distance but does not forward it)
