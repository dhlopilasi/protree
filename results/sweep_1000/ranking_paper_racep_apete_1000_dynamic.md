# Ranking against paper_racep_apete_1000_dynamic

Order: exact streams (desc), absolute TP/FN/FP error (asc), code default first on ties.

| Rank | Config | Exact streams | Exact cells | Abs. error | Code default | Deviations |
|---|---|---|---|---|---|---|
| 1 | sweep_1000_g40_tree_a0.05 | 5/12 | 26 | 16 | no | grace_period=40 from Fig. 4 (code default is 20); distance=tree passed to RaceP (the paper script accepts --distance but does not forward it) |
| 2 | sweep_1000_g40_tree_a0.01 | 4/12 | 24 | 58 | no | grace_period=40 from Fig. 4 (code default is 20); distance=tree passed to RaceP (the paper script accepts --distance but does not forward it); alpha=0.01 from the README example (code default is 0.05) |
| 3 | sweep_1000_g40_original_a0.05 | 3/12 | 20 | 73 | no | grace_period=40 from Fig. 4 (code default is 20) |
| 4 | sweep_1000_g20_tree_a0.01 | 2/12 | 22 | 53 | no | distance=tree passed to RaceP (the paper script accepts --distance but does not forward it); alpha=0.01 from the README example (code default is 0.05) |
| 5 | sweep_1000_g20_tree_a0.05 | 1/12 | 23 | 26 | no | distance=tree passed to RaceP (the paper script accepts --distance but does not forward it) |
| 6 | sweep_1000_g40_original_a0.01 | 1/12 | 17 | 76 | no | grace_period=40 from Fig. 4 (code default is 20); alpha=0.01 from the README example (code default is 0.05) |
| 7 | sweep_1000_g20_original_a0.05 | 0/12 | 17 | 56 | yes | — |
| 8 | sweep_1000_g20_original_a0.01 | 0/12 | 15 | 75 | no | alpha=0.01 from the README example (code default is 0.05) |
