# repro_apete_3000_g20 vs paper_racep_apete_3000_dynamic

Cells: ours (reference); `*` = differs. Exact streams: 1/12 (same TP/FN/FP and, where both groups record them, the same alarm positions).

| Data stream | TP | FN | FP | Note |
|---|---|---|---|---|
| Mixed1 | 0 (1)* | 1 (0)* | 0 (0) |  |
| Plane100 | 1 (4)* | 3 (0)* | 0 (0) |  |
| Plane1000 | 1 (3)* | 2 (0)* | 1 (0)* |  |
| Plane5000 | 0 (2)* | 2 (0)* | 0 (0) |  |
| Random Tree20 | 0 (3)* | 3 (0)* | 0 (2)* |  |
| Random Tree500 | 0 (3)* | 3 (0)* | 0 (0) |  |
| RBF1 | 0 (3)* | 3 (0)* | 0 (0) |  |
| RBF3000 | 0 (2)* | 2 (0)* | 0 (0) |  |
| SEA1 | 0 (0) | 2 (2) | 0 (0) |  |
| Sine1 | 1 (4)* | 3 (0)* | 1 (0)* |  |
| Sine500 | 2 (3)* | 1 (0)* | 2 (0)* |  |
| STAGGER1 | 1 (2)* | 1 (0)* | 0 (0) |  |
| Total | 6 (30)* | 26 (2)* | 4 (2)* |  |

† Time [s]: total wall-clock time per stream (ARF learning + prototype selection + detection); — = not reported in the paper.
repro_apete_3000_g20: Google Colab, Python 3.13.18, library versions not recorded (legacy run), commit 0f431b8, grace 20, distance original; np.in1d→np.isin compatibility fix.
repro_apete_3000_g20 deviation: grace_period=20: with 33 chunks γ=40 cannot detect; paper value for chunk 3000 unknown
