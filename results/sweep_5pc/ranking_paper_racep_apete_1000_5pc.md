# Ranking against paper_racep_apete_1000_5pc

Order: exact streams (desc), absolute TP/FN/FP error (asc), code default first on ties.

| Rank | Config | Exact streams | Exact cells | Abs. error | Code default | Deviations |
|---|---|---|---|---|---|---|
| 1 | sweep_5pc_g40_G_KM_tree | 6/12 | 30 | 18 | no | selector G_KM with n_prototypes=5: A-PETE has no fixed-count option (paper header says A-PETE); distance=tree passed to RaceP (the paper script accepts --distance but does not forward it); grace_period=40 from Fig. 4 (code default is 20) |
| 2 | sweep_5pc_G_KM_tree | 5/12 | 29 | 11 | no | selector G_KM with n_prototypes=5: A-PETE has no fixed-count option (paper header says A-PETE); distance=tree passed to RaceP (the paper script accepts --distance but does not forward it) |
| 3 | sweep_5pc_g40_SM_A | 4/12 | 26 | 31 | no | selector SM_A with n_prototypes=5: A-PETE has no fixed-count option (paper header says A-PETE); grace_period=40 from Fig. 4 (code default is 20) |
| 4 | sweep_5pc_G_KM | 1/12 | 22 | 63 | yes | selector G_KM with n_prototypes=5: A-PETE has no fixed-count option (paper header says A-PETE) |
| 5 | sweep_5pc_g40_G_KM | 1/12 | 21 | 63 | no | selector G_KM with n_prototypes=5: A-PETE has no fixed-count option (paper header says A-PETE); grace_period=40 from Fig. 4 (code default is 20) |
| 6 | sweep_5pc_SM_A | 1/12 | 23 | 101 | yes | selector SM_A with n_prototypes=5: A-PETE has no fixed-count option (paper header says A-PETE) |
