# Ranking against paper_racep_apete_3000_dynamic

Order: exact streams (desc), absolute TP/FN/FP error (asc), code default first on ties.

| Rank | Config | Exact streams | Exact cells | Abs. error | Code default | Deviations |
|---|---|---|---|---|---|---|
| 1 | sweep_3000_g20_original_a0.01 | 1/12 | 11 | 53 | no | alpha=0.01 from the README example (code default is 0.05) |
| 2 | repro_apete_3000_g20 | 1/12 | 10 | 54 | yes | grace_period=20: with 33 chunks γ=40 cannot detect; paper value for chunk 3000 unknown |
| 3 | sweep_3000_g20_tree_a0.05 | 1/12 | 13 | 62 | no | distance=tree passed to RaceP (the paper script accepts --distance but does not forward it) |
| 4 | sweep_3000_g20_tree_a0.01 | 1/12 | 13 | 62 | no | distance=tree passed to RaceP (the paper script accepts --distance but does not forward it); alpha=0.01 from the README example (code default is 0.05) |
