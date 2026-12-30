# critA_or_ins_10pc_g40_G_KM_tree vs base_ins_10pc_g40_G_KM_tree

Cells: ours (reference); `*` = differs. Exact streams: 0/1 (same TP/FN/FP and, where both groups record them, the same alarm positions).

| Data stream | TP | FN | FP | Note |
|---|---|---|---|---|
| INSECTS abrupt (imbal.) | 5 (5) | 0 (0) | 25 (23)* | alarms differ: [51000, 84000, 90000, 91000, 106000, 123000, 124000, 125000, 126000, 128000, 129000, 182000, 199000, 200000, 201000, 203000, 204000, 205000, 206000, 211000, 231000, 235000, 242000, 243000, 261000, 262000, 263000, 264000, 265000, 266000, 267000, 268000, 279000] vs [51000, 84000, 91000, 106000, 123000, 124000, 125000, 126000, 128000, 129000, 182000, 199000, 200000, 201000, 203000, 204000, 205000, 206000, 231000, 235000, 242000, 243000, 261000, 262000, 263000, 264000, 265000, 266000, 267000, 268000, 279000] |
| Total | 5 (5) | 0 (0) | 25 (23)* |  |

† Time [s]: total wall-clock time per stream (ARF learning + prototype selection + detection); — = not reported in the paper.
TP/FN/FP of our groups: the paper's definition (Sec. 6.2.1), an alarm at t detects the drift at t_d if t ∈ [t_d − 1.5·C, t_d + D + 1.5·C].
critA_or_ins_10pc_g40_G_KM_tree: Google Colab, Python 3.13.18, numpy 2.4.6, pandas 2.2.3, river 0.22.0, scikit-learn 1.6.1, commit d7284e4, grace 40, distance tree; np.in1d→np.isin compatibility fix.
critA_or_ins_10pc_g40_G_KM_tree deviation: ARF arf_max_size=10 MB per tree, arf_memory_estimate_period=6000 (river defaults 100 MB and 2,000,000, never reached on the 12 synthetic streams): batch insects_v1 ran out of the 12.7 GB RAM of Colab free; over the limit river stops splitting the least promising leaves
critA_or_ins_10pc_g40_G_KM_tree deviation: stream INSECTS abrupt (imbalanced) (Souza et al. 2020): real data outside the paper, 355,275 rows, 33 features, 6 classes, 5 abrupt drifts; features and labels used as in the file
critA_or_ins_10pc_g40_G_KM_tree deviation: G_KM: a class with fewer points in a chunk than n_prototypes gets all its points as prototypes (the original code fails there; classes with enough points are unchanged)
critA_or_ins_10pc_g40_G_KM_tree deviation: selector G_KM with n_prototypes=10: not in the paper (its fixed setting is 5 per class); supplementary setting
critA_or_ins_10pc_g40_G_KM_tree deviation: distance=tree passed to RaceP (the paper script accepts --distance but does not forward it)
critA_or_ins_10pc_g40_G_KM_tree deviation: grace_period=40 from Fig. 4 (code default is 20)
critA_or_ins_10pc_g40_G_KM_tree deviation: variant A (thesis): alarm if PRI or the criticism witness exceeds its own mean + 3 std
