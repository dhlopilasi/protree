# critC_5pc_g40_G_KM_tree_s2 vs base_5pc_g40_G_KM_tree_s2

Cells: ours (reference); `*` = differs. Exact streams: 12/12 (same TP/FN/FP and, where both groups record them, the same alarm positions).

| Data stream | TP | FN | FP | Note |
|---|---|---|---|---|
| Mixed1 | 1 (1) | 0 (0) | 0 (0) |  |
| Plane100 | 4 (4) | 0 (0) | 0 (0) |  |
| Plane1000 | 3 (3) | 0 (0) | 0 (0) |  |
| Plane5000 | 2 (2) | 0 (0) | 0 (0) |  |
| Random Tree20 | 3 (3) | 0 (0) | 8 (8) |  |
| Random Tree500 | 3 (3) | 0 (0) | 0 (0) |  |
| RBF1 | 3 (3) | 0 (0) | 0 (0) |  |
| RBF3000 | 2 (2) | 0 (0) | 0 (0) |  |
| SEA1 | 0 (0) | 2 (2) | 1 (1) |  |
| Sine1 | 4 (4) | 0 (0) | 4 (4) |  |
| Sine500 | 3 (3) | 0 (0) | 3 (3) |  |
| STAGGER1 | 2 (2) | 0 (0) | 0 (0) |  |
| Total | 30 (30) | 2 (2) | 16 (16) |  |

† Time [s]: total wall-clock time per stream (ARF learning + prototype selection + detection); — = not reported in the paper.
TP/FN/FP of our groups: the paper's definition (Sec. 6.2.1), an alarm at t detects the drift at t_d if t ∈ [t_d − 1.5·C, t_d + D + 1.5·C].
critC_5pc_g40_G_KM_tree_s2: Google Colab, Python 3.13.18, numpy 2.4.6, pandas 2.2.3, river 0.22.0, scikit-learn 1.6.1, commit 10d14ae, grace 40, distance tree; np.in1d→np.isin compatibility fix.
critC_5pc_g40_G_KM_tree_s2 deviation: selector G_KM with n_prototypes=5: A-PETE has no fixed-count option (paper header says A-PETE)
critC_5pc_g40_G_KM_tree_s2 deviation: distance=tree passed to RaceP (the paper script accepts --distance but does not forward it)
critC_5pc_g40_G_KM_tree_s2 deviation: grace_period=40 from Fig. 4 (code default is 20)
critC_5pc_g40_G_KM_tree_s2 deviation: variant C (thesis): PRI alarms; criticisms only explain the chunk
critC_5pc_g40_G_KM_tree_s2 deviation: seed=2 for the stream generator and the ARF (paper and code: 42); thesis robustness check over seeds
