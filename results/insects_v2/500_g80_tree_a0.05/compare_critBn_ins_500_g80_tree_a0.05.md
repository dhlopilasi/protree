# critBn_ins_500_g80_tree_a0.05 vs base_ins_500_g80_tree_a0.05

Cells: ours (reference); `*` = differs. Exact streams: 0/1 (same TP/FN/FP and, where both groups record them, the same alarm positions).

| Data stream | TP | FN | FP | Note |
|---|---|---|---|---|
| INSECTS abrupt (imbal.) | 1 (0)* | 4 (5)* | 32 (2)* | alarms differ: [86000, 90500, 131000, 131500, 132000, 132500, 133000, 133500, 138500, 139000, 168500, 177500, 178000, 178500, 179500, 211000, 238000, 243000, 243500, 248000, 279500, 280000, 280500, 337500, 338000, 338500, 340500, 345000, 345500, 346000, 346500, 347500, 350000, 352000] vs [267000, 330500] |
| Total | 1 (0)* | 4 (5)* | 32 (2)* |  |

† Time [s]: total wall-clock time per stream (ARF learning + prototype selection + detection); — = not reported in the paper.
TP/FN/FP of our groups: the paper's definition (Sec. 6.2.1), an alarm at t detects the drift at t_d if t ∈ [t_d − 1.5·C, t_d + D + 1.5·C].
critBn_ins_500_g80_tree_a0.05: Google Colab, Python 3.13.18, numpy 2.4.6, pandas 2.2.3, river 0.22.0, scikit-learn 1.6.1, commit d7284e4, grace 80, distance tree; np.in1d→np.isin compatibility fix.
critBn_ins_500_g80_tree_a0.05 deviation: ARF arf_max_size=10 MB per tree, arf_memory_estimate_period=6000 (river defaults 100 MB and 2,000,000, never reached on the 12 synthetic streams): batch insects_v1 ran out of the 12.7 GB RAM of Colab free; over the limit river stops splitting the least promising leaves
critBn_ins_500_g80_tree_a0.05 deviation: stream INSECTS abrupt (imbalanced) (Souza et al. 2020): real data outside the paper, 355,275 rows, 33 features, 6 classes, 5 abrupt drifts; features and labels used as in the file
critBn_ins_500_g80_tree_a0.05 deviation: chunk_size=500: not in the paper (1000 and 3000); supplementary setting, compared with the paper only as a reference
critBn_ins_500_g80_tree_a0.05 deviation: grace_period=80: same reference samples (20000-40000) as gamma 40 at chunk 1000
critBn_ins_500_g80_tree_a0.05 deviation: distance=tree passed to RaceP (the paper script accepts --distance but does not forward it)
critBn_ins_500_g80_tree_a0.05 deviation: variant Bn (thesis, post-hoc, designed after seeing crit_v1): criticism witness minus its linear fit on the previous block's prototype count (fit on the reference window only)
