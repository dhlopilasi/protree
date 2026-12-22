# Ranking against paper_racep_apete_3000_dynamic

Order: exact streams (desc), absolute TP/FN/FP error (asc), code default first on ties.

| Rank | Config | Exact streams | Exact cells | Abs. error | Code default | Deviations |
|---|---|---|---|---|---|---|
| 1 | sweep_3000_g13_tree_a0.05 | 7/12 | 29 | 11 | no | grace_period=13: about 40 000 samples of chunk 3000, like Fig. 4's 40 chunks of 1000 (the paper does not state the chunk-3000 value; code default is 20); distance=tree passed to RaceP (the paper script accepts --distance but does not forward it) |
| 2 | sweep_3000_g13_tree_a0.01 | 7/12 | 28 | 13 | no | grace_period=13: about 40 000 samples of chunk 3000, like Fig. 4's 40 chunks of 1000 (the paper does not state the chunk-3000 value; code default is 20); distance=tree passed to RaceP (the paper script accepts --distance but does not forward it); alpha=0.01 from the README example (code default is 0.05) |
| 3 | sweep_3000_g13_original_a0.05 | 3/12 | 22 | 32 | no | grace_period=13: about 40 000 samples of chunk 3000, like Fig. 4's 40 chunks of 1000 (the paper does not state the chunk-3000 value; code default is 20) |
| 4 | sweep_3000_g13_original_a0.01 | 2/12 | 20 | 31 | no | grace_period=13: about 40 000 samples of chunk 3000, like Fig. 4's 40 chunks of 1000 (the paper does not state the chunk-3000 value; code default is 20); alpha=0.01 from the README example (code default is 0.05) |
| 5 | sweep_3000_g20_tree_a0.01 | 1/12 | 13 | 46 | no | distance=tree passed to RaceP (the paper script accepts --distance but does not forward it); alpha=0.01 from the README example (code default is 0.05) |
| 6 | sweep_3000_g20_original_a0.05 | 1/12 | 11 | 53 | yes | — |
| 7 | sweep_3000_g20_original_a0.01 | 1/12 | 11 | 53 | no | alpha=0.01 from the README example (code default is 0.05) |
| 8 | sweep_3000_g20_tree_a0.05 | 0/12 | 12 | 45 | no | distance=tree passed to RaceP (the paper script accepts --distance but does not forward it) |
