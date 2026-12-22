# sweep_3000_g13_original_a0.05 vs paper_racep_apete_3000_dynamic

Cells: ours (reference); `*` = differs. Exact streams: 3/12 (same TP/FN/FP and, where both groups record them, the same alarm positions).

| Data stream | TP | FN | FP | Note |
|---|---|---|---|---|
| Mixed1 | 1 (1) | 0 (0) | 2 (0)* |  |
| Plane100 | 2 (4)* | 2 (0)* | 0 (0) |  |
| Plane1000 | 0 (3)* | 3 (0)* | 0 (0) |  |
| Plane5000 | 0 (2)* | 2 (0)* | 1 (0)* |  |
| Random Tree20 | 3 (3) | 0 (0) | 0 (2)* |  |
| Random Tree500 | 3 (3) | 0 (0) | 0 (0) |  |
| RBF1 | 3 (3) | 0 (0) | 0 (0) |  |
| RBF3000 | 2 (2) | 0 (0) | 2 (0)* |  |
| SEA1 | 0 (0) | 2 (2) | 0 (0) |  |
| Sine1 | 4 (4) | 0 (0) | 4 (0)* |  |
| Sine500 | 3 (3) | 0 (0) | 5 (0)* |  |
| STAGGER1 | 1 (2)* | 1 (0)* | 0 (0) |  |
| Total | 22 (30)* | 10 (2)* | 14 (2)* |  |

† Time [s]: total wall-clock time per stream (ARF learning + prototype selection + detection); — = not reported in the paper.
TP/FN/FP of our groups: the paper's definition (Sec. 6.2.1), an alarm at t detects the drift at t_d if t ∈ [t_d − 1.5·C, t_d + D + 1.5·C].
sweep_3000_g13_original_a0.05: Google Colab, Python 3.13.18, numpy 2.4.6, pandas 2.2.3, river 0.22.0, scikit-learn 1.6.1, commit dac3d1d, e61b99a, grace 13, distance original; np.in1d→np.isin compatibility fix.
sweep_3000_g13_original_a0.05 deviation: grace_period=13: about 40 000 samples of chunk 3000, like Fig. 4's 40 chunks of 1000 (the paper does not state the chunk-3000 value; code default is 20)
