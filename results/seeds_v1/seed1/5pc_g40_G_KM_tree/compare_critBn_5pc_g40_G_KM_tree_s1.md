# critBn_5pc_g40_G_KM_tree_s1 vs base_5pc_g40_G_KM_tree_s1

Cells: ours (reference); `*` = differs. Exact streams: 1/12 (same TP/FN/FP and, where both groups record them, the same alarm positions).

| Data stream | TP | FN | FP | Note |
|---|---|---|---|---|
| Mixed1 | 1 (1) | 0 (0) | 1 (1) | alarms differ: [50000, 66000] vs [45000, 50000] |
| Plane100 | 4 (4) | 0 (0) | 0 (0) | alarms differ: [55000, 77000, 83000, 94000] vs [55000, 56000, 77000, 78000, 83000, 84000, 85000, 94000] |
| Plane1000 | 2 (3)* | 1 (0)* | 0 (0) | alarms differ: [49000, 89000] vs [48000, 49000, 72000, 73000, 88000, 89000, 90000] |
| Plane5000 | 0 (2)* | 2 (0)* | 0 (0) | alarms differ: [] vs [43000, 46000, 76000, 78000, 80000] |
| Random Tree20 | 3 (3) | 0 (0) | 4 (0)* | alarms differ: [40000, 42000, 49000, 50000, 64000, 72000, 79000, 90000] vs [42000, 43000, 49000, 50000, 79000, 80000] |
| Random Tree500 | 3 (3) | 0 (0) | 1 (8)* | alarms differ: [50000, 51000, 70000, 71000, 73000, 90000, 91000] vs [40000, 42000, 50000, 51000, 53000, 54000, 58000, 59000, 67000, 70000, 71000, 72000, 90000, 91000, 97000] |
| RBF1 | 1 (3)* | 2 (0)* | 0 (0) | alarms differ: [47000] vs [47000, 63000, 89000] |
| RBF3000 | 0 (2)* | 2 (0)* | 1 (0)* | alarms differ: [54000] vs [46000, 47000, 73000, 74000] |
| SEA1 | 0 (0) | 2 (2) | 0 (0) |  |
| Sine1 | 2 (4)* | 2 (0)* | 0 (7)* | alarms differ: [43000, 81000] vs [42000, 43000, 44000, 45000, 47000, 49000, 51000, 55000, 56000, 57000, 60000, 67000, 68000, 81000, 82000, 91000, 92000] |
| Sine500 | 1 (3)* | 2 (0)* | 0 (0) | alarms differ: [73000] vs [41000, 42000, 60000, 61000, 62000, 73000, 74000] |
| STAGGER1 | 2 (2) | 0 (0) | 0 (0) | alarms differ: [43000, 44000, 69000] vs [43000, 44000, 69000, 70000] |
| Total | 19 (30)* | 13 (2)* | 7 (16)* |  |

† Time [s]: total wall-clock time per stream (ARF learning + prototype selection + detection); — = not reported in the paper.
TP/FN/FP of our groups: the paper's definition (Sec. 6.2.1), an alarm at t detects the drift at t_d if t ∈ [t_d − 1.5·C, t_d + D + 1.5·C].
critBn_5pc_g40_G_KM_tree_s1: Google Colab, Python 3.13.18, numpy 2.4.6, pandas 2.2.3, river 0.22.0, scikit-learn 1.6.1, commit 10d14ae, grace 40, distance tree; np.in1d→np.isin compatibility fix.
critBn_5pc_g40_G_KM_tree_s1 deviation: selector G_KM with n_prototypes=5: A-PETE has no fixed-count option (paper header says A-PETE)
critBn_5pc_g40_G_KM_tree_s1 deviation: distance=tree passed to RaceP (the paper script accepts --distance but does not forward it)
critBn_5pc_g40_G_KM_tree_s1 deviation: grace_period=40 from Fig. 4 (code default is 20)
critBn_5pc_g40_G_KM_tree_s1 deviation: variant Bn (thesis, post-hoc, designed after seeing crit_v1): criticism witness minus its linear fit on the previous block's prototype count (fit on the reference window only)
critBn_5pc_g40_G_KM_tree_s1 deviation: seed=1 for the stream generator and the ARF (paper and code: 42); thesis robustness check over seeds
