# critBn_500_g80_tree_a0.05 vs base_500_g80_tree_a0.05

Cells: ours (reference); `*` = differs. Exact streams: 1/12 (same TP/FN/FP and, where both groups record them, the same alarm positions).

| Data stream | TP | FN | FP | Note |
|---|---|---|---|---|
| Mixed1 | 0 (1)* | 1 (0)* | 14 (2)* | alarms differ: [51500, 53500, 54000, 60500, 61000, 64000, 69500, 73000, 76500, 79500, 81500, 85500, 91500, 98000] vs [50000, 54500, 55500] |
| Plane100 | 0 (4)* | 4 (0)* | 0 (11)* | alarms differ: [] vs [40500, 55500, 58500, 67500, 68000, 69000, 74500, 77000, 79000, 83500, 91500, 94000, 97500, 98500, 99000] |
| Plane1000 | 0 (3)* | 3 (0)* | 0 (15)* | alarms differ: [] vs [40500, 49000, 49500, 50000, 51000, 54000, 72500, 73000, 74500, 75000, 79000, 79500, 82000, 83500, 85000, 85500, 86500, 88500, 89000, 89500, 90000, 90500, 91000, 91500] |
| Plane5000 | 0 (1)* | 2 (1)* | 0 (19)* | alarms differ: [] vs [40500, 48000, 49000, 49500, 51000, 52000, 52500, 53000, 54000, 64000, 64500, 69500, 70000, 82000, 84000, 85000, 85500, 92000, 92500, 94000] |
| Random Tree20 | 3 (3) | 0 (0) | 5 (10)* | alarms differ: [42000, 43500, 49500, 57500, 60500, 63500, 79500, 85000] vs [42000, 42500, 43000, 49500, 50000, 55000, 56500, 57000, 73500, 75000, 75500, 78000, 78500, 79500, 85000] |
| Random Tree500 | 3 (3) | 0 (0) | 1 (0)* | alarms differ: [41000, 50500, 70500, 90500] vs [50500, 70500, 90500] |
| RBF1 | 2 (3)* | 1 (0)* | 6 (6) | alarms differ: [53500, 62000, 63500, 79000, 89500, 90000, 92500, 93000] vs [47000, 50500, 54000, 61500, 63000, 79000, 89000, 93000, 94000] |
| RBF3000 | 1 (1) | 1 (1) | 6 (4)* | alarms differ: [53500, 57000, 62000, 72000, 79000, 96000, 98500] vs [48500, 49000, 55000, 74000, 94500] |
| SEA1 | 0 (0) | 2 (2) | 0 (2)* | alarms differ: [] vs [47000, 74500] |
| Sine1 | 3 (4)* | 1 (0)* | 14 (5)* | alarms differ: [43500, 44000, 45500, 46000, 46500, 48500, 51500, 59000, 67000, 68000, 73000, 73500, 75000, 78000, 79500, 80000, 81000] vs [42500, 43000, 49500, 50000, 50500, 51000, 51500, 55500, 67000, 67500, 81000] |
| Sine500 | 1 (3)* | 2 (0)* | 24 (5)* | alarms differ: [47500, 74000, 75000, 75500, 76000, 76500, 77500, 81500, 82500, 83000, 84000, 85500, 86500, 87000, 87500, 88000, 90000, 90500, 93000, 94500, 95500, 96000, 97500, 98000, 99500] vs [41500, 60000, 60500, 73000, 73500, 82500, 95500, 96000, 97500, 98000] |
| STAGGER1 | 2 (2) | 0 (0) | 0 (0) |  |
| Total | 15 (28)* | 17 (4)* | 70 (79)* |  |

† Time [s]: total wall-clock time per stream (ARF learning + prototype selection + detection); — = not reported in the paper.
TP/FN/FP of our groups: the paper's definition (Sec. 6.2.1), an alarm at t detects the drift at t_d if t ∈ [t_d − 1.5·C, t_d + D + 1.5·C].
critBn_500_g80_tree_a0.05: Google Colab, Python 3.13.18, numpy 2.4.6, pandas 2.2.3, river 0.22.0, scikit-learn 1.6.1, commit 23d2ad7, grace 80, distance tree; np.in1d→np.isin compatibility fix.
critBn_500_g80_tree_a0.05 deviation: chunk_size=500: not in the paper (1000 and 3000); supplementary setting, compared with the paper only as a reference
critBn_500_g80_tree_a0.05 deviation: grace_period=80: same reference samples (20000-40000) as gamma 40 at chunk 1000
critBn_500_g80_tree_a0.05 deviation: distance=tree passed to RaceP (the paper script accepts --distance but does not forward it)
critBn_500_g80_tree_a0.05 deviation: variant Bn (thesis, post-hoc, designed after seeing crit_v1): criticism witness minus its linear fit on the previous block's prototype count (fit on the reference window only)
