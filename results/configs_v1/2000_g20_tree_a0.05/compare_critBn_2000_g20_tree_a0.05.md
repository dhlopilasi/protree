# critBn_2000_g20_tree_a0.05 vs base_2000_g20_tree_a0.05

Cells: ours (reference); `*` = differs. Exact streams: 0/12 (same TP/FN/FP and, where both groups record them, the same alarm positions).

| Data stream | TP | FN | FP | Note |
|---|---|---|---|---|
| Mixed1 | 1 (1) | 0 (0) | 4 (0)* | alarms differ: [50000, 54000, 82000, 84000, 86000] vs [50000] |
| Plane100 | 2 (4)* | 2 (0)* | 0 (2)* | alarms differ: [82000, 96000] vs [54000, 56000, 64000, 66000, 76000, 82000, 84000, 92000, 94000] |
| Plane1000 | 0 (3)* | 3 (0)* | 1 (2)* | alarms differ: [98000] vs [48000, 50000, 74000, 78000, 80000, 88000, 90000] |
| Plane5000 | 1 (0)* | 1 (2)* | 0 (1)* | alarms differ: [48000] vs [52000] |
| Random Tree20 | 3 (3) | 0 (0) | 1 (7)* | alarms differ: [40000, 42000, 50000, 54000, 78000] vs [40000, 42000, 44000, 48000, 50000, 54000, 56000, 62000, 74000, 76000, 78000, 80000, 82000, 84000, 86000] |
| Random Tree500 | 3 (3) | 0 (0) | 0 (0) | alarms differ: [50000, 70000, 90000] vs [50000, 52000, 70000, 72000, 90000, 92000] |
| RBF1 | 1 (3)* | 2 (0)* | 1 (2)* | alarms differ: [64000, 96000] vs [48000, 62000, 88000, 90000, 94000, 96000] |
| RBF3000 | 0 (2)* | 2 (0)* | 0 (5)* | alarms differ: [] vs [44000, 46000, 72000, 74000, 82000, 84000, 94000, 96000, 98000] |
| SEA1 | 0 (1)* | 2 (1)* | 0 (0) | alarms differ: [] vs [54000] |
| Sine1 | 3 (4)* | 1 (0)* | 2 (1)* | alarms differ: [42000, 44000, 46000, 54000, 56000, 66000, 74000] vs [42000, 44000, 46000, 54000, 56000, 66000, 68000, 82000] |
| Sine500 | 3 (3) | 0 (0) | 12 (0)* | alarms differ: [42000, 50000, 52000, 60000, 72000, 74000, 76000, 78000, 82000, 84000, 86000, 88000, 90000, 92000, 94000, 96000, 98000] vs [42000, 60000, 62000, 72000, 74000] |
| STAGGER1 | 2 (2) | 0 (0) | 0 (0) | alarms differ: [44000, 70000] vs [42000, 44000, 68000, 70000] |
| Total | 19 (29)* | 13 (3)* | 21 (20)* |  |

† Time [s]: total wall-clock time per stream (ARF learning + prototype selection + detection); — = not reported in the paper.
TP/FN/FP of our groups: the paper's definition (Sec. 6.2.1), an alarm at t detects the drift at t_d if t ∈ [t_d − 1.5·C, t_d + D + 1.5·C].
critBn_2000_g20_tree_a0.05: Google Colab, Python 3.13.18, numpy 2.4.6, pandas 2.2.3, river 0.22.0, scikit-learn 1.6.1, commit 23d2ad7, grace 20, distance tree; np.in1d→np.isin compatibility fix.
critBn_2000_g20_tree_a0.05 deviation: chunk_size=2000: not in the paper (1000 and 3000); supplementary setting, compared with the paper only as a reference
critBn_2000_g20_tree_a0.05 deviation: grace_period=20: same reference samples (20000-40000) as gamma 40 at chunk 1000
critBn_2000_g20_tree_a0.05 deviation: distance=tree passed to RaceP (the paper script accepts --distance but does not forward it)
critBn_2000_g20_tree_a0.05 deviation: variant Bn (thesis, post-hoc, designed after seeing crit_v1): criticism witness minus its linear fit on the previous block's prototype count (fit on the reference window only)
