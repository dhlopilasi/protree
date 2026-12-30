# critBn_ins_1000_g40_tree_a0.05 vs base_ins_1000_g40_tree_a0.05

Cells: ours (reference); `*` = differs. Exact streams: 0/1 (same TP/FN/FP and, where both groups record them, the same alarm positions).

| Data stream | TP | FN | FP | Note |
|---|---|---|---|---|
| INSECTS abrupt (imbal.) | 3 (0)* | 2 (5)* | 16 (1)* | alarms differ: [86000, 123000, 129000, 132000, 138000, 139000, 168000, 179000, 181000, 188000, 243000, 261000, 273000, 326000, 342000, 343000, 346000, 351000, 352000] vs [211000] |
| Total | 3 (0)* | 2 (5)* | 16 (1)* |  |

† Time [s]: total wall-clock time per stream (ARF learning + prototype selection + detection); — = not reported in the paper.
TP/FN/FP of our groups: the paper's definition (Sec. 6.2.1), an alarm at t detects the drift at t_d if t ∈ [t_d − 1.5·C, t_d + D + 1.5·C].
critBn_ins_1000_g40_tree_a0.05: Google Colab, Python 3.13.18, numpy 2.4.6, pandas 2.2.3, river 0.22.0, scikit-learn 1.6.1, commit d7284e4, grace 40, distance tree; np.in1d→np.isin compatibility fix.
critBn_ins_1000_g40_tree_a0.05 deviation: ARF arf_max_size=10 MB per tree, arf_memory_estimate_period=6000 (river defaults 100 MB and 2,000,000, never reached on the 12 synthetic streams): batch insects_v1 ran out of the 12.7 GB RAM of Colab free; over the limit river stops splitting the least promising leaves
critBn_ins_1000_g40_tree_a0.05 deviation: stream INSECTS abrupt (imbalanced) (Souza et al. 2020): real data outside the paper, 355,275 rows, 33 features, 6 classes, 5 abrupt drifts; features and labels used as in the file
critBn_ins_1000_g40_tree_a0.05 deviation: grace_period=40 from Fig. 4 (code default is 20)
critBn_ins_1000_g40_tree_a0.05 deviation: distance=tree passed to RaceP (the paper script accepts --distance but does not forward it)
critBn_ins_1000_g40_tree_a0.05 deviation: variant Bn (thesis, post-hoc, designed after seeing crit_v1): criticism witness minus its linear fit on the previous block's prototype count (fit on the reference window only)
