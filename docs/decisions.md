# Decision log

Every choice that departs from, or fills a gap in, the paper ("Explaining data changes with prototypes:
A measure-driven approach", Information Fusion 126, 2026) or its code (`scripts/experiment-detect-drift.py`).
Experimental environment for every run: **Google Colab**. Changes made only to suit that environment
are marked *(environment)*.

| Date | Decision | Reason | Evidence |
|---|---|---|---|
| 2026-12-18 | Run every experiment on Google Colab, not locally. *(environment)* | The local CPU overheats on ARF/A-PETE runs. | Run JSONs record `provenance.environment` (backfilled legacy runs: `"Google Colab"`). |
| 2026-12-18 | Replace `np.in1d` with `np.isin` in `protree/explainers/tree_distance.py` (2 calls). *(environment)* | Colab's current numpy removed `in1d`. For 1-D input `isin` gives the same result. | Commit `49528e9`; `tests/test_numpy_compat.py`. |
| 2026-12-18 | Reproduced runs keep L2 distance in RaceP (`distance: original`). | The paper script takes `--distance` but never passes it to `RaceP`, so the default `l2` is used. `distance: tree` is tested only as a hypothesis (`probe_tree_distance_1000_g40`). | `scripts/experiment-detect-drift.py`; `experiments/replicate_racep.py::build_detector`. |
| 2026-12-19 | Use grace period γ = 40 for chunk size 1000. | Fig. 4 of the paper shows γ = 40 chunks; the code default is 20. With γ = 20, Mixed1 gives TP 0; with γ = 40, TP 1 (paper: 1). | `MyDrive/racep_replication/racep_mixed1_chunk1000.json` (γ 20: 0/1/0), `..._g40.json` (γ 40: 1/0/3). |
| 2026-12-19 | Use grace period γ = 20 for chunk size 3000. | 100 000 samples / 3000 gives about 33 chunks. With γ = 40 the reference window never closes, so no drift could be detected, yet the paper reports detections. The paper does not state the chunk-3000 value. | `experiments/configs/repro_apete_3000_g20.yaml` (deviation listed). |
| 2026-12-19 | Keep the paper's Plane1000 cells as printed: ADWIN TP+FN = 4 and Page–Hinkley TP = 4, although the stream has 3 drifts. | The reference must equal the paper. The TP+FN check applies only to our groups. | `docs/reference/paper_table4.csv`; `experiments/tables.py::validate`. |
| 2026-12-19 | Rebuild the two legacy Colab batches from their summary CSVs plus one full JSON per batch. | Reading 24 JSONs through the Drive connector would cost about 8k tokens per file, mostly per-block timings. The CSV was written from those same JSONs. | `results/legacy_sources/README.md`. |
| 2026-12-19 | Settle ambiguous parameters by running every option and ranking the options by how well they match Table 4 (grace, PRI distance, A-PETE α, fixed-5 selector). | The paper and the code disagree or are silent on these parameters. Runs are cheaper than guessing. | Spec §7b; results added below after Task 9. |
| 2026-12-19 | Results are repeatable: use the fresh `repro_apete_1000_g40` run (commit `acf4d4b`, library versions recorded) as the chunk-1000 baseline; the legacy batch moves to `results/legacy_sources/backfilled/`. | Same config, same seed, two Colab sessions at commits `0f431b8` and `acf4d4b`. All 12 streams have identical TP/FN/FP and identical alarm positions; only wall-clock time differs (4–7%). So the gap to the paper is not noise, and the sweep ranking is meaningful. | `results/summaries/repro_apete_1000_g40.json` vs `results/legacy_sources/backfilled/repro_apete_1000_g40/`. |

> **Correction (2026-12-21): every result below obtained with river 0.27.0 is invalid.** This covers the first
> comparison, the three ambiguity sweeps, the choice of winners, "distance=tree is rejected" and all times.
> See "River version" right below. The files moved to `results/invalid_river027/`.

## River version: pin 0.22.0 (2026-12-21) *(environment)*

**What went wrong.** `requirements.txt` did not pin river, so Colab installed 0.27.0. That version stores ARF trees in a
native backend and leaves `_root` as `None`. protree reads leaves through `_root`, got `None` for every point, and
`None == None` made every pair of points look identical. No error was raised.

**Evidence** (3 trees, 400 samples of Random Tree20, river 0.27.0, native backend on / off):

| | native on (as on Colab) | native off |
|---|---|---|
| distinct leaves per tree | 1, 1, 1 | 6, 5, 22 |
| largest tree distance | 0 | 1 |
| PRI (tree) after swapping prototype labels | 0 | 0.126 |

This explains the 0 alarms in all 72 distance=tree runs. L2 runs are affected too: L2 is used only inside PRI, while the
prototypes are always selected with the tree distance.

**Decision.** Pin `river==0.22.0` (released 2024-11-25), the newest version when RACE-P was merged upstream (2025-01-10).
The paper does not state the version, so this is an inference from dates. `predict_leaf_one` now raises an error if a
grown tree hides its root. New runs go to `MyDrive/racep_replication/river022/`, because resume compares only the config
hash and would skip the old runs. **Cost:** ARF learning is about 13 times slower (local estimate), so times are not
comparable with the old ones.

**Also recorded now:** PRI and the number of prototypes per block (`metric_trace`, `n_prototypes_trace`). γ only sets
the reference window and does not change PRI, so γ=40 can be evaluated from a γ=20 run without rerunning it.

## RACE-P without redundant model copies (2026-12-21) *(environment)*

With river 0.22.0 the published `RaceP.update` spent almost all of its time in `deepcopy`: in a 60 s profile of
Plane100 on Colab (100 trees, chunk 1000) every sample was inside it, and only 21 of 100 chunks finished in 14 CPU minutes.
It copies the whole ARF and the previous explainer at every chunk.

**Change** (`protree/detectors.py::_update_explainers`). The previous explainer is moved instead of copied. The model is no
longer copied when the measure is PRI, because PRI uses only the current explainer and is computed before the model learns
further. Other measures keep the snapshot they need.

**Outputs do not change.** `tests/test_racep_no_copy.py` compares it with the published update on Random Tree20 and RBF1,
with L2 and tree distance: identical PRI, prototypes and alarms (5 trees, 100-sample blocks).

**Effect on times.** Detection times describe the algorithm without this copying overhead, so they are lower than those of
the published code. The baseline and the criticism variant must both use this version.

## One learning pass per stream, split over parallel sessions (2026-12-21) *(environment)*

On Colab, Plane100 with chunk 1000 takes about 15 s of ARF learning and 0.7 s of detection per chunk. Learning does not
depend on the detector settings, so `run_all.py` now accepts several configs and feeds all their detectors from one ARF
(`replicate_racep.run_many`). `tests/test_shared_learning.py` checks that four different settings (L2/tree, α, G_KM, chunk
sizes 100 and 300) give the same PRI, prototype counts and alarms as when each runs alone.

- **Times:** `time_learn_s` is measured once and counted in full for every config; `time_detect_s` is measured per
  config; `time_total_s` is their sum (it no longer includes generating the data). When comparing configs, look at the
  detection time.
- **Sessions:** the notebook splits the 12 streams over 2 sessions with separate output folders
  (`river022_v2/s1`, `s2`), so they can run side by side. Streams inside a session run one at a time.

## PRI with the tree distance looks up the chunk's leaves once (2026-12-21) *(environment)*

The published PRI looks up the leaves of the whole chunk again for every prototype it swaps, although neither the chunk nor
the model changes. On Plane100 this took most of the 6 782 s for 10 configs. `prototype_reassignment_impact` now looks
them up once. `tests/test_pri_leaf_reuse.py` checks equality with the published computation on RBF1, Mixed1 and STAGGER1.
The Plane100 run made before this change (`river022/s1`, commit `987e5ec`) is kept: it is the reference for the full
100-chunk comparison and for the time of the published PRI (detection 728 s with α = 0.05, 1 604 s with α = 0.01).

**Checked on Colab (Plane100, 100 trees, all 100 chunks, 10 configs):** PRI, prototype counts and alarms are identical
before and after the change. Detection time with the tree distance fell from 728 s to 124 s (α = 0.05) and from 1 604 s
to 183 s (α = 0.01); a stream with all configs now takes 43 min instead of 113.

**γ = 40** is computed from the recorded PRI traces by `experiments/derive_grace.py`, which first checks that the trace
reproduces the alarms of the γ = 20 run. On Plane100 with the tree distance, α = 0.05 and γ = 40 it gives 4/0/1, the
paper's cell. One stream only: the choice of settings waits for all 12.

**Fixed-5 arm.** `sweep_5pc_G_KM_tree` was added. SM_A with `n_prototypes=5` selects 5 prototypes in total, not per class
(`SM_A.select_prototypes`), so G_KM is the one that matches the paper's "5 per class".

## RACE-P + criticism: design and first Colab batch (2026-12-22)

**Criticisms** follow MMD-critic (Kim, Khanna & Koyejo, NeurIPS 2016), with the kernel behind the baseline's tree
distance: k(x, z) = share of ARF trees in which x and z reach the same leaf (= 1 − tree distance). Per class of a chunk,
witness(x) = mean k(x, chunk) − mean k(x, prototypes). Criticisms are chosen greedily by |witness| + log det K (the
paper's regulariser), one per prototype of the class (at least one). The count is our choice; the paper leaves it to
the user. Means of k come from per-tree leaf counts (`protree/criticism.py`), about 0.03 s per class per chunk-3000
block (synthetic leaves), next to about 1.5 s for PRI.

**One Colab run per group** (`RaceCP`, `role: criticism`, configs `crit_*` = the baseline settings). It keeps RACE-P's
PRI and alarms unchanged (`tests/test_racecp.py`: identical traces and alarms) and records per block:

| Trace | Definition | Used by |
|---|---|---|
| `metric_trace` | PRI (as the baseline) | baseline, A, C |
| `criticism_trace` | mean |witness| of the chunk's criticisms against the **previous** chunk's prototypes, class-weighted | A, B |
| `mmd_trace` | MMD² between the chunk and the previous prototypes, class-weighted | ablation (B without criticism selection) |
| `criticisms` | the chunk's criticisms against its own prototypes (block indices per class) | C |
| `block_timings[].parts` | select_s, pri_s, leaves_s, criticism_s, mmd_s, explain_s | time of each variant |

Variants, all derived offline from these traces with RACE-P's rule (μ + 3σ over the same reference window, same γ):
**A** = PRI combined with the criticism measure (OR and AND of the two alarms); **B** = criticism measure instead
of PRI; **C** = PRI alarms, criticisms only as explanation (its cost is leaves_s + explain_s). The baseline is rescored
from the same run, so baseline and criticism share code version, seed and Colab session. Its PRI alarms must equal
the river022_v2 runs (reproducibility check). Output: `MyDrive/racep_replication/crit_v1/s<SESSION>/`.

## RACE-P + criticism: results on all 12 streams (2026-12-23)

**Runs.** `crit_v1` ran on Google Colab in two sessions. s1 used commit `14f9aa5`, s2 used `7e45038`, and both have
`code_version` protree=d261a70589d2;runner=c453e7521081. Config hashes are c65d868e9b95, 890c4d8e8123 and f27b87ae9820.
The 36 run JSONs are in `results/runs/crit_*`, and the 18 derived groups (`derive_criticism.py`) are in
`results/runs/{base,critA_or,critA_and,critB,critC,critMMD}_*`. The tables in `results/crit_v1/<group>/` hold one Table 4
per setting: paper, base and the five variants, with per-stream comparisons against base.

**Reproducibility check passed.** The base PRI traces and alarms are identical to `river022_v2` for 36/36 runs. Base
totals equal the committed baseline.

**Incidents.**
- `next.py` was meant to chain session 2 after session 1, but it exited after 7 s without running it. Session 2 was then
  started by hand.
- In session 2 the runtime was disconnected after about 8 h, during RBF3000. RBF3000 was lost and redone after a new
  Run all (Drive access was granted by the user).
- Resume skipped the 3 finished streams. The config hashes were unchanged.

TP/FN/FP use the paper's definition. Detection time is the sum over 12 streams of the parts each variant needs. ARF
learning, shared by all variants, takes 21 689 s for chunk 1000 and 22 152 s for chunk 3000.

| Variant | Chunk 1000, γ 40 | Chunk 3000, γ 13 | 5 per class, G_KM, γ 40 |
|---|---|---|---|
| paper | 29/3/34 | 30/2/2 | 30/2/8 |
| base (PRI) | 31/1/38 · 2 145 s | 31/1/7 · 2 275 s | 30/2/22 · 2 785 s |
| A-OR (PRI or criticism) | 31/1/57 · 2 972 s | 31/1/13 · 3 102 s | 30/2/31 · 3 617 s |
| A-AND (PRI and criticism) | 9/23/4 · 2 972 s | 11/21/1 · 3 102 s | 20/12/0 · 3 617 s |
| B (criticism instead of PRI) | 13/19/23 · 1 746 s | 11/21/7 · 2 119 s | 20/12/9 · 1 728 s |
| C (PRI, criticisms explain) | 31/1/38 · 2 973 s | 31/1/7 · 3 103 s | 30/2/22 · 3 617 s |
| MMD (ablation of B) | 18/14/24 · 1 741 s | 19/13/8 · 2 114 s | 26/6/6 · 1 718 s |

**Reading.**
- **No variant beats base on every count.**
- **A-OR** only adds false positives.
- **A-AND** removes almost all false positives, but misses most drifts.
- **C** has the same detections as base, by construction. Its explanations cost 30–39 % more detection time.
- **MMD with 5 prototypes per class** is the clearest trade-off. Compared with base, FP falls from 22 to 6 and detection
  time falls by 38 %, at the cost of 4 more missed drifts (TP 26 vs 30). Most of the removed FP are on Mixed1, RBF1 and
  Sine1; the misses are on Plane5000, Sine1 and Sine500. With dynamic A-PETE, MMD loses 12–13 TP.
- **B** detects fewer drifts than MMD in every group (TP 13, 11 and 20 against 18, 19 and 26). A likely cause is that the witness magnitude depends on the number of prototypes,
  which dynamic A-PETE changes from chunk to chunk. This has not been tested.
- **Detection is 7–14 % of total time.** Within a group, variants therefore differ by at most 8 % in total wall-clock
  time (5 per class: MMD 23 407 s against A-OR 25 306 s).

These results come from one seed. More ARF seeds are a later step.

## Variant Bn: criticism measure adjusted for the prototype count (post-hoc, 2026-12-24)

**Why.** B's trace at block t is strongly negatively correlated with the number of prototypes of block t−1: r between
−0.58 and −0.92 on 11 of 12 streams in chunk 1000, and −0.28 on Random Tree500. With the count of block t itself,
r is close to 0. The criticism count per class equals the previous prototype count, and the trace is the mean |witness|
over those criticisms. Under dynamic A-PETE the count ranges from 2 to 22, so B partly measures that count rather than
drift. The user asked for a normalised variant after seeing crit_v1, which makes it **post-hoc**.

**Definition, fixed before computing it.** Bn takes B's trace minus its least-squares line in the previous block's
prototype count. The line is fitted only on the reference window (blocks γ/2..γ−1), where RACE-P also sets its
threshold. The alarm rule is RACE-P's μ + 3σ applied to the residuals. Bn equals B when the count is constant in the
window, as in the 5-per-class group. Detection time equals B's. A cleaner version, with a fixed number of criticisms
per class, needs the per-point witness values, which were not recorded, so it would need a new Colab run.

| Group | base | B | Bn | MMD |
|---|---|---|---|---|
| Chunk 1000, γ 40 | 31/1/38 | 13/19/23 | 18/14/38 | 18/14/24 |
| Chunk 3000, γ 13 | 31/1/7 | 11/21/7 | 18/14/12 | 19/13/8 |
| 5 per class (constant count) | 30/2/22 | 20/12/9 | 20/12/9 | 26/6/6 |

**Reading.**
- **The adjustment removes most of the confound.** On Plane the correlation goes from about −0.9 to about 0. Bn
  recovers 5 to 7 TP over B.
- **It also adds FP.** Fitted on 20 points (γ 40) or 7 points (γ 13), the line extrapolates poorly on some streams:
  Mixed1 ends up at +0.86 and RBF3000 at +0.39, with 8 and 7 alarms.
- **The count is not the main reason B is weak.** Where the count is constant (5 per class), B is still 20/12/9,
  against base 30/2/22 and MMD 26/6/6. Bn is never better than MMD.
- **Conclusion.** On these streams, the criticism witness is a weaker drift signal than PRI. Criticisms are best used
  for explanation (variant C).

Files: `results/runs/critBn_*`, `experiments/configs/critBn_*.yaml`, and the tables in `results/crit_v1/` (now with
Bn). Test: `tests/test_derive_criticism.py` (Bn removes a count-driven alarm, keeps a real jump, and equals B when the
count is constant).

## Variant Bf: a fixed 5 criticisms per class, new Colab batch crit_v2 (post-hoc, 2026-12-24)

**Why.** Bn removes the count effect only approximately: its linear fit is estimated on 7 to 20 blocks. The clean fix
is to stop tying the number of criticisms to the previous prototype count. The user asked for this run.

**Definition, fixed before the run.** `RaceCP` also records `criticism5_trace`: B's measure, but over a fixed
`FIXED_CRITICISMS = 5` criticisms per class. That is the paper's fixed-count setting, 5 prototypes per class.
- The extra measure is timed on its own as `criticism5_s`. Bf's detection time is select + leaves + criticism5.
- Every other trace, timing part and alarm stays as before. `tests/test_racecp.py` covers this.
- Only the two dynamic A-PETE configs are run. With 5 prototypes per class, Bf is identical to B.

**Run.** Output goes to `MyDrive/racep_replication/crit_v2/s<SESSION>/`.
- Configs `crit_1000_g40_tree_a0.05` and `crit_3000_g13_tree_a0.05`: same config hashes, new `code_version`.
- `SESSION_HOURS = 3`, chosen by the user. A session stops cleanly and Run all resumes it later.
- Session 1 holds the six quickest streams. Session 2 holds the other six.

**Checks before Bf is used.**
- Base PRI traces and alarms must equal those of crit_v1 and river022_v2.
- `criticism_trace` must equal crit_v1, which also checks that B and Bn are unchanged.

**Results on all 12 streams (2026-12-25).** Session 2 hit its 3 h limit after 4 streams. RBF3000 and SEA1 were
run in a resumed session with `SESSION_HOURS = 6`, chosen by the user.
- Provenance: commit `efc3ce3`; the resumed session used commit `5a65867`, which changes only results and docs.
  `code_version` is `protree=bfdb3976b4bf;runner=9695dd6bc43c` on all 24 runs. Google Colab, river 0.22.0.
- Checks passed on all 24 runs. `metric_trace`, `criticism_trace`, `mmd_trace` and the alarms are identical to crit_v1.
  The pipeline is deterministic for a fixed seed.
- Colab machines differed between runs:
  - the first 20 runs: every timing part is 20–40 % below crit_v1, including ARF learning;
  - RBF3000 and SEA1: as fast as crit_v1.
- For that reason base, B, Bn, Bf and MMD were all derived again from the crit_v2 runs. Within each stream, all
  variants share one run and one machine. Their alarms equal the crit_v1 derivations, so TP/FN/FP of base, B, Bn and
  MMD match the crit_v1 tables.
- Files: raw runs in `results/runs/crit_v2/crit_*`, derived groups in `results/runs/crit_v2/<variant>_*`, tables in
  `results/crit_v2/<group>/`.
- The raw crit_v2 runs are not added to `experiments/registry.csv`. Their `run_id` (`<config>__<stream>`) is the
  registry key and is already taken by crit_v1, which has the same config hash and the same traces.

TP/FN/FP by the paper's rule over the 12 streams, and detection time summed over them:

| Group | Paper | base | B | Bn | Bf | MMD |
|---|---|---|---|---|---|---|
| Chunk 1000 | 29/3/34 | 31/1/38 · 1690 s | 13/19/23 · 1408 s | 18/14/38 | 17/15/24 · 1409 s | 18/14/24 · 1404 s |
| Chunk 3000 | 30/2/2 | 31/1/7 · 1730 s | 11/21/7 · 1615 s | 18/14/12 | 19/13/8 · 1615 s | 19/13/8 · 1611 s |

Bn has the same detection time as B.

**Reading.**
- Bf recovers what B loses to MMD: +4 TP (chunk 1000) and +8 TP (chunk 3000), with at most 1 more FP. Bn adds 15 and
  5 FP for a similar gain.
- Bf reaches the level of MMD and does not go beyond it: 1 TP less at chunk 1000, equal at chunk 3000. Bf and MMD give
  identical alarms on 5/12 streams (chunk 1000) and 7/12 (chunk 3000).
- Bf is still far below base: 17 vs 31 TP and 19 vs 31 TP.
- The dependence on the previous prototype count does not come from the number of criticisms. The correlation of
  each trace with the previous block's prototype count, chunk 1000, Plane100/1000/5000, Mixed1 and RBF1, is:
  - B: −0.76 to −0.90;
  - Bf: −0.85 to −0.91;
  - MMD: −0.75 to −0.90;
  - PRI: −0.09 to −0.31.
- So the effect belongs to any kernel comparison between a chunk and a small prototype set: fewer prototypes give a
  larger discrepancy. PRI does not have it.
- Conclusion for the thesis (one seed): criticism used as the drift signal does not beat RACE-P's PRI in accuracy,
  even with a fixed count. It saves 7–17 % of detection time (1690 → 1409 s, 1730 → 1615 s). Criticism stays useful as
  explanation (variant C), where alarms equal base.

## Robustness over seeds: seeds 1 and 2, batch seeds_v1 (2026-12-25)

**Why.** Every result so far uses one seed, 42, the value fixed in the paper's code (`protree.meta.RANDOM_SEED`).
The conclusion "criticism as a drift signal does not beat PRI" has to hold for other seeds before it goes into the
thesis. The user approved this step.

**What a seed changes.** One `seed` per config drives both:
- the stream generator, so the data are a new realisation with the same drift positions and durations;
- the ARF.

This is a full repeat of the experiment, not only a different model.

**Implementation.**
- `RunConfig.seed` defaults to 42. `config_hash` leaves the default out, so every existing config and run keeps its
  hash.
- `NamedStreamGeneratorFactory.create(name, seed)` and `run_many(..., seed)` take the seed. `run_all.py` refuses configs
  with different seeds in one call, because they share the stream and the ARF.
- Run JSONs record the seed in `random_seed`. Tests: `tests/test_seed.py`.
- With seed 42 the code produces the same streams as before.
- `code_version` changes, because `protree/data/named_stream.py` and the runner changed.

**Configs.** Every `base_*` and `crit*_*` config is copied with the suffix `_s1` or `_s2`. Each copy adds `seed: 1` or
`seed: 2` and a deviation line. This gives 3 RaceCP configs per seed, and the variant configs to derive base, A, B, Bn,
Bf, C and MMD from them offline, exactly as for seed 42.

**Run.** `notebooks/colab_runner.ipynb`, batch seeds_v1. Each notebook run covers one `SEED` and one `SESSION`, with
`SESSION_HOURS = 6` (chosen by the user).
- Output goes to `MyDrive/racep_replication/seeds_v1/seed<SEED>/s<SESSION>/`.
- The streams are split again into two sessions of about equal length, using the crit_v1 wall times: session 1 has RBF1,
  RBF3000, Sine1, Sine500 and STAGGER1; session 2 has the other seven.

**Not a deviation from the paper's parameters.** Seed 42 stays the reported baseline. Seeds 1 and 2 are only used to
check whether the comparison between variants is stable.

### Results of seeds_v1 (2026-12-26)

**Runs.** 72 run JSONs: 2 seeds × 3 RaceCP configs × 12 streams.
- All ran on Google Colab, river 0.22.0, at commit `10d14ae`.
- `code_version` is `protree=0cebe2e22f84;runner=64c58906a4ec` on every run.
- The four notebook runs (SEED, SESSION) ran one after another, because Colab free allows one runtime.

**Checks passed on all 72 runs.**
- The config hash equals the local config, and `random_seed` equals the config's seed.
- Every trace the variants need is present, including `criticism5_trace`.
- No PRI trace is identical between seeds 1, 2 and 42, so each seed is a new realisation of the streams.
- The derivation reproduced the recorded alarms from the PRI trace on every run.

**Incidents.** None changed a result: a lost stream was rerun from the start, and resume skipped finished streams.
- (1, 1) stopped at its deadline before STAGGER1 and was resumed.
- (1, 2) was interrupted by hand while Plane100 was running, because the user had to shut the machine down. Plane100
  was rerun.
- (2, 1): the runtime disconnected during STAGGER1 while the laptop slept. The next Run all timed out waiting for Drive
  access at night. STAGGER1 was rerun after the user granted access.

**Results.** TP/FN/FP use the paper's rule and are summed over the 12 streams. The time column is detection time as a
percentage of base in the same runs (seed 42 / 1 / 2).
- Seed 42 numbers are the crit_v1 derivations; Bf comes from crit_v2, whose alarms for every other variant are
  identical to crit_v1.
- Base detection time is 2 130–2 785 s per group. ARF learning takes 20 958–22 547 s per group and seed.

| Group | Variant | seed 42 | seed 1 | seed 2 | Time vs base |
|---|---|---|---|---|---|
| Chunk 1000, γ 40 (paper 29/3/34) | base | 31/1/38 | 29/3/30 | 30/2/19 | 100 % |
| | A-OR | 31/1/57 | 29/3/64 | 30/2/50 | 137–139 % |
| | A-AND | 9/23/4 | 11/21/5 | 11/21/0 | 137–139 % |
| | B | 13/19/23 | 13/19/39 | 12/20/31 | 79–81 % |
| | Bn | 18/14/38 | 20/12/60 | 17/15/74 | 79–81 % |
| | Bf | 17/15/24 | 15/17/26 | 15/17/10 | 79–83 % |
| | C | 31/1/38 | 29/3/30 | 30/2/19 | 137–139 % |
| | MMD | 18/14/24 | 17/15/33 | 18/14/26 | 79–81 % |
| Chunk 3000, γ 13 (paper 30/2/2) | base | 31/1/7 | 30/2/9 | 29/3/0 | 100 % |
| | A-OR | 31/1/13 | 30/2/17 | 29/3/6 | 136–139 % |
| | A-AND | 11/21/1 | 11/21/1 | 11/21/0 | 136–139 % |
| | B | 11/21/7 | 11/21/9 | 12/20/6 | 93–94 % |
| | Bn | 18/14/12 | 17/15/15 | 17/15/17 | 93–94 % |
| | Bf | 19/13/8 | 19/13/15 | 18/14/2 | 93–94 % |
| | C | 31/1/7 | 30/2/9 | 29/3/0 | 136–139 % |
| | MMD | 19/13/8 | 18/14/9 | 18/14/4 | 92–94 % |
| 5 per class, G_KM, γ 40 (paper 30/2/8) | base | 30/2/22 | 30/2/16 | 30/2/16 | 100 % |
| | A-OR | 30/2/31 | 30/2/23 | 30/2/23 | 130 % |
| | A-AND | 20/12/0 | 19/13/0 | 18/14/0 | 130 % |
| | B (= Bn) | 20/12/9 | 19/13/7 | 20/12/7 | 62 % |
| | C | 30/2/22 | 30/2/16 | 30/2/16 | 130 % |
| | MMD | 26/6/6 | 27/5/4 | 25/7/0 | 61–62 % |

**Reading.**
- **The seed-42 conclusion holds for seeds 1 and 2.** In every seed and group, no criticism variant detects more drifts
  than base.
- **Base is stable in TP, less so in FP.** TP is 29–31 of 32 in every seed and group. FP varies with the seed: 38, 30 and
  19 in chunk 1000; 7, 9 and 0 in chunk 3000. A single-seed FP count against the paper should be read with that spread.
- **A-OR** only adds FP. **A-AND** keeps few FP but misses about two thirds of the drifts.
- **C** has base's alarms by construction. Its explanations cost 30–39 % more detection time.
- **B** has the fewest TP in every seed: 12–13 (chunk 1000), 11–12 (chunk 3000) and 19–20 (5 per class).
- **Bn** recovers TP over B, but adds many FP in chunk 1000 (60 and 74 for seeds 1 and 2).
- **Bf** is close to MMD:
  - chunk 3000, summed over seeds: Bf 56/40/25, MMD 55/41/21;
  - chunk 1000: Bf 47/49/60, MMD 53/43/83 (Bf has fewer FP, but also fewer TP).
- **MMD with 5 prototypes per class is the trade-off seen with seed 42, in every seed.** FP is 6, 4 and 0 against
  22, 16 and 16 for base, and detection time is 62 % of base. It misses 3–5 more drifts (TP 25–27 against 30).
- **Detection time ratios are stable across seeds**, within 2 percentage points per variant.
- **Caveat.** Three seeds give a spread, not a significance test.

**Conclusion.** On these streams the criticism witness is a weaker drift signal than PRI for all three seeds.
Criticisms are best used to explain detected drifts (variant C). With a fixed number of prototypes per class, MMD offers
fewer false alarms and lower detection cost in exchange for a few missed drifts.

**Files.**
- Raw runs: `results/runs/seeds_v1/crit_*_s{1,2}/`.
- Derived groups: `results/runs/seeds_v1/<variant>_*_s{1,2}/`, made with `derive_criticism.py`.
- Tables (paper rule): `results/seeds_v1/seed{1,2}/<group>/`.
- The 72 raw runs are added to `experiments/registry.csv`. Their run_ids end in `_s1` or `_s2`, so they do not collide
  with crit_v1.

> **Update (2026-12-27).** "Criticisms are best used to explain detected drifts" above is about cost and alarms only.
> The explanation-quality check below finds that C's criticisms do not point at what changed.

## Explanation quality of variant C (2026-12-27)

**Question.** At an alarm, C shows the chunk's prototypes and criticisms. Do those criticisms point at what changed?

**Method** (`experiments/explain_quality.py`, offline, no ARF):
- **Regenerated streams.** The streams are regenerated from their seed. The generators use the global numpy RNG and
  river's own RNGs, and the detector never touches the global numpy RNG (G_KM fixes `random_state`).
- **Regeneration check.** Every recorded criticism index (block, class) must have the regenerated label of its class:
  72 969 criticisms over 108 runs (3 settings × 3 seeds × 12 streams), **0 mismatches**.
- **Targets.** Two "what changed" targets per sample:
  - **region:** after the drift start, and the old and new concepts give different labels. It is computed for Sine,
    Plane and Stagger from the generator's concept before and after each drift. On the label-flip streams (RandomTree,
    Rbf, Mixed) every post-drift point changed. SEA has no drift (see "SEA1 contains no drift"), so it has no region.
  - **surprise:** the label differs from the majority of the 10 nearest neighbours in the previous chunk. This target
    is model-free.
- **Baseline.** Each criticism set is compared with a random draw of the same number of points per class from the
  same chunk. We report lift = observed / expected hits and z = (observed − expected) / sd.
- **Blocks scored.**
  - **tp:** chunks whose alarm matches a drift (paper rule). These are where C shows an explanation.
  - **ctrl:** stable chunks 2–5 chunks before each drift, scored against that drift's region.

**Results** (all criticisms, pooled over seeds 42, 1 and 2; files in `results/explain_quality/`):

| Setting | tp region | tp surprise | ctrl region | ctrl surprise |
|---|---|---|---|---|
| Chunk 1000, γ 40 | 0.99 (z −0.5, 163 blocks) | 1.04 (z +1.5) | 1.00 (z +0.1) | 1.34 (z +5.6) |
| Chunk 3000, γ 13 | 0.99 (z −0.7, 150 blocks) | 1.04 (z +1.2) | 1.01 (z +1.3) | 1.00 (z −0.0) |
| 5 per class, G_KM | 1.06 (z +4.9, 194 blocks) | 1.12 (z +5.5) | 1.01 (z +1.0) | 1.32 (z +9.1) |

- **Per seed.** No seed differs. tp lift is 0.94–1.08 for chunks 1000 and 3000 and 1.03–1.21 for 5 per class.
- **Per stream.** The only clear tp effects for region are with 5 per class: Plane1000 1.24 (z +3.0), Plane5000 1.28
  (z +3.5) and Sine500 1.23 (z +4.3). For Sine500 the control has the same lift (1.17, z +4.0), so the criticisms are
  drawn to that region whether or not it changed.
- **Stable chunks.** On Sine1 and Sine500, criticisms pick surprising points 6–8 times more often than chance. After a
  drift this falls to 1.0–1.8 because most points become surprising.
- **First criticism per class.** In stable chunks the first criticism is less surprising than chance (lift 0.32–0.87).
  The largest |witness| lies in a dense region that the prototypes under-cover, not at an odd point.

**Reading.**
- **C's criticisms describe the current chunk, not the change.** By construction they are criticisms against the
  chunk's own prototypes. In alarm chunks they hit changed points no more often than a random draw (A-PETE settings),
  or only slightly more often (5 per class, about +6 %).
- **What they do pick up** is atypical points (boundary or noise), mainly in stable chunks.
- So C is a description of the new data that comes with PRI's alarm. It is not evidence about what drifted.

**Follow-up (post-hoc, designed after seeing these results).** RaceCP now also records `change_criticisms`: the
criticisms of the chunk against the **previous** chunk's prototypes, i.e. the points behind B's measure. They cost
nothing extra: B already selects them, and the indices were discarded before. Batch configs_v1 records them, so this
change-oriented explanation can be scored the same way (`explain_quality.py --field change_criticisms`).

## Offline sweep of γ and k over the recorded traces (2026-12-27)

**Question.** How do base and the criticism signals change with the grace period γ and the threshold k (mean + k·std)?
The paper fixes γ (Fig. 4) and the code fixes k = 3.

**Method.** `experiments/sweep_offline.py` re-applies RaceP's rule to the recorded traces. Neither γ nor k changes the
traced values. It covers 9 raw RaceCP sets (3 settings × seeds 42, 1, 2), with:
- γ ∈ {10, 20, 30, 40, 50, 60} for chunk 1000 and 5 per class, {4, 7, 10, 13, 17, 20} for chunk 3000;
- k ∈ {2, 2.5, 3, 3.5, 4, 5, 6, 8};
- the paper's matching rule.

At γ 40 / 13 and k 3 it reproduces every TP/FN/FP of the seeds_v1 table. Output: `results/sweep_offline/sweep.csv`.

**Trends** (TP/FP summed over 3 seeds, 96 drifts):
- **γ.** FP falls as γ grows (chunk 1000 base, k 3: 297, 138, 122, 87 FP at γ 10, 20, 30, 40). TP collapses once
  testing starts after the first drifts: γ 50 at chunk 1000 starts at sample 50 000, which gives TP 58, and γ 60 gives
  TP 31. γ 17 at chunk 3000 likewise gives TP 45. So the paper's γ 40 (and γ 13 for chunk 3000) is close to the largest
  γ that still sees every drift.
- **k.** Base's TP hardly moves with k (γ 40, chunk 1000: 91 at k 2, 85 at k 5, 73 at k 8), while FP falls
  167 → 36 → 20. The criticism signals lose TP quickly as k grows (B 46 → 24 → 13). So PRI's drift peaks stand far
  above its noise, while the criticism peaks do not.
- **Best TP per FP budget**, each signal at its own best (γ, k) over the grid (oracle: chosen on these streams, so an
  upper bound):

| Setting | Signal | FP ≤ 0 | FP ≤ 5 | FP ≤ 10 | FP ≤ 20 |
|---|---|---|---|---|---|
| Chunk 1000 | base | 37 | 43 | 43 | 74 |
| | A-AND / Bf / MMD | 18 / 22 / – | 25 / 32 / – | 31 / 36 / – | 34 / 39 / 12 |
| Chunk 3000 | base | 22 | 84 | 87 | 90 |
| | A-AND / Bf / MMD | 20 / 7 / – | 42 / 9 / 5 | 45 / 38 / 27 | 47 / 52 / 48 |
| 5 per class | base | 41 | 90 | 90 | 90 |
| | A-AND / B / MMD | **65** / 43 / 53 | 70 / 54 / 71 | 74 / 56 / 78 | 74 / 56 / 78 |

**Reading.**
- Once base's threshold is also tuned, base reaches more TP than every criticism signal at every FP budget.
- The single exception is FP = 0 with 5 per class, where A-AND (PRI and criticism must both fire) keeps 65 TP against
  41 for base.
- MMD's lead over base with 5 per class at k 3 (seeds_v1) comes from base's k 3 being loose there. With γ 40 and k 6,
  base gets 87/9.
- **Caveat.** These are in-sample choices of γ and k on the evaluation streams. They show trends, not deployable
  settings.

## Batch configs_v1: settings outside the paper (2026-12-27, Colab)

**Why.** The user asked how the results change with the setting. These settings are supplementary: none is in the
paper. They are compared with the paper only as a reference.

**Configs.** Five configs, seed 42, all RaceCP, so every variant is derived offline:

| Config | Change | Purpose |
|---|---|---|
| `crit_1000_g40_tree_a0.05_cc` | none (same config_hash as `crit_1000_g40_tree_a0.05`) | records `change_criticisms` for the main setting; repeatability check (PRI and alarms must equal crit_v1/v2) |
| `crit_500_g80_tree_a0.05` | chunk 500, γ 80 | smaller chunk, same reference samples (20 000–40 000) |
| `crit_2000_g20_tree_a0.05` | chunk 2000, γ 20 | larger chunk, same reference samples |
| `crit_10pc_g40_G_KM_tree` | G_KM 10 per class | prototype-count question |
| `crit_20pc_g40_G_KM_tree` | G_KM 20 per class | prototype-count question |

**Feasibility checks.**
- **Class sizes.** The smallest class in any chunk of 1000 is 38 points (RandomTree500, seed 42), so 20 per class is
  feasible. G_KM fails when a class has fewer points than prototypes, as seen with block 100 in a unit test.
- **Cost.** PRI cost grows with the prototype count: unit-size timing gives 0.43 s, 1.0 s and 3.2 s for 5, 10 and 20
  per class. The batch is estimated at about 14 h, split over 3 sessions of about 5 h each in
  `notebooks/colab_runner.ipynb`.

**Run.** Google Colab (free), commit `23d2ad7`, river 0.22.0, seed 42, 3 sessions, 60 RaceCP runs (12 streams × 5
configs). All 60 pass the provenance checks: config hash, commit, clean tree, environment, river version, seed, and the
PRI trace reproducing the recorded alarms. The batch took about 19 h of Colab time instead of the estimated 14 h: the
shared ARF learning alone was 19 706 s. Twice the Colab runtime was lost mid-stream (sessions 1 and 3). The stream
was rerun from scratch after Run all, so no partial run was kept. 32 variant groups were derived offline
(`derive_criticism.py`), with configs `<variant>_<setting>.yaml`.

**Repeatability.** `crit_1000_g40_tree_a0.05_cc` equals the earlier seed-42 runs on every stream. Equal fields:
PRI, criticism witness, fixed-5 witness, MMD, criticisms, prototype counts and alarms. Compared runs: crit_v1 (commits
`14f9aa5`/`7e45038`) and crit_v2 (`efc3ce3`/`5a65867`), 12/12 streams each. Recording `change_criticisms` changed nothing.

**Detection** (TP/FN/FP, paper rule, sum over 12 streams = 32 drifts incl. the 2 nominal SEA1 drifts, k = 3).
Chunk 1000, 3000 and 5 per class are the earlier seed-42 runs (crit_v1/crit_v2):

| Variant | Chunk 500, γ 80 | Chunk 1000, γ 40 | Chunk 2000, γ 20 | Chunk 3000, γ 13 | 5 per class | 10 per class | 20 per class |
|---|---|---|---|---|---|---|---|
| base (= C) | 28/4/79 | 31/1/38 | 29/3/20 | 31/1/7 | 30/2/22 | 30/2/24 | 30/2/36 |
| A-OR | 28/4/122 | 31/1/57 | 29/3/33 | 31/1/13 | 30/2/31 | 30/2/38 | 30/2/61 |
| A-AND | 9/23/9 | 9/23/4 | 10/22/2 | 11/21/1 | 20/12/0 | 28/4/2 | 29/3/5 |
| B | 13/19/52 | 13/19/23 | 12/20/15 | 11/21/7 | 20/12/9 | 28/4/16 | 29/3/30 |
| Bn | 15/17/70 | 18/14/38 | 19/13/21 | 18/14/12 | 20/12/9 | 28/4/16 | 29/3/30 |
| Bf | 14/18/49 | 17/15/24 | 18/14/15 | 19/13/8 | — | 26/6/12 | 29/3/13 |
| MMD | 16/16/50 | 18/14/24 | 18/14/13 | 19/13/8 | 26/6/6 | 29/3/15 | 29/3/20 |

**Detection time** (same batch, sum over 12 streams, timed parts as in `derive_criticism.py`; learning excluded):

| Signal | Chunk 500 | Chunk 1000 (`_cc`) | Chunk 2000 | 10 per class | 20 per class |
|---|---|---|---|---|---|
| base (select + PRI) | 2299 s | 1935 s | 1883 s | 5316 s | 16 117 s |
| C and A (PRI + criticisms) | 3079 s | 2682 s | 2615 s | 6080 s | 16 970 s |
| B | 1547 s | 1579 s | 1695 s | 1600 s | 1686 s |
| MMD | 1542 s | 1575 s | 1691 s | 1570 s | 1583 s |

**Trends and why.**
- **Chunk size moves FP, not TP.** Base keeps 28–31 TP, while FP falls 79 → 38 → 20 → 7 from chunk 500 to 3000.
  - **Most of the drop is the number of tests.** A stream has 120, 60, 30 and 21 tested blocks at chunk 500, 1000,
    2000 and 3000. The FP rate per tested block is about the same for 500–2000: 5.5 %, 5.3 % and 5.6 %. It is 2.8 %
    for 3000.
  - **The match window also widens.** The paper rule accepts alarms within ±1.5 C, so near-drift alarms count as TP
    more often at a larger chunk.
  - **Gradual drift is where the chunk size matters for TP.** On Plane5000 (D = 5000), base finds 2, 1, 2 and 0
    drifts at chunk 1000, 500, 3000 and 2000. Chunk 500 needs 19 FP to find its one drift.
- **The criticism signals need prototypes.** A-PETE picks about 3 prototypes per class at every chunk size.
  - **With A-PETE (dynamic),** B, Bn, Bf and MMD find only 11–19 of 32 drifts.
  - **With fixed G_KM prototypes,** B goes 20 → 28 → 29 TP at 5 → 10 → 20 per class, MMD 26 → 29 → 29, and A-AND
    20 → 28 → 29 with FP 0 → 2 → 5.
  - **Base is unchanged:** 30 TP, with FP 22 → 24 → 36.
  - **Why.** The witness averages over one criticism per previous prototype, and MMD over the prototypes. With 10–20
    points per class the statistic is less noisy, so a real change stands out against the reference window.
- **Cost.** PRI's cost grows with the prototype count: ×2.7 at 10 and ×8.3 at 20 per class, relative to chunk 1000.
  B and MMD do not grow (about 1600 s). At 10 per class, MMD gives 29/3/15 in 1570 s, against base 30/2/24 in 5316 s.
  At 20 per class, MMD gives 29/3/20 in 1583 s, against base 30/2/36 in 16 117 s.
- **Tuned threshold (offline sweep of k at the configured γ; in-sample, so post-hoc).** Source:
  `results/configs_v1/sweep_offline/sweep.csv`; `sweep_offline.py` now has γ grids for chunk 500 and 2000.
  - **Base** reaches 30 TP with FP ≤ 5 at 5, 10 and 20 per class.
  - **A-AND** is the only signal with FP = 0 and many TP: 28 at 10 per class, 29 at 20.
  - **So** the criticism signals do not beat a tuned PRI on accuracy. Their advantage at 10–20 per class is cost.
- **Explanation quality** (`explain_quality.py`, both `criticisms` and `change_criticisms`; 0 label mismatches over
  105 848 criticisms):
  - **tp-region lift** is 1.08 at chunk 500 (z +2.1), 0.98 at 1000 (`_cc`), 1.04 at 2000, 1.10 at 10 per class
    (z +7.5) and 1.12 at 20 per class (z +13.4). The controls stay at 1.00.
  - **Criticisms computed against the previous prototypes** (`change_criticisms`) give nearly the same lifts: 1.07,
    1.02, 1.01, 1.11 and 1.13. Their first criticism per class is worse.
  - **In stable chunks**, criticisms keep picking atypical points: the surprise lift grows from 1.56 at chunk 1000 to
    2.1 at 10 per class and 2.5 at 20 per class.
  - **So** more prototypes make the criticisms slightly more change-related (10–13 % above random). This is still
    weak, and comparing against the previous prototypes does not help.

**Caveats.**
- One seed.
- The chunk 1000, 3000 and 5 per class rows come from earlier batches and Colab sessions, so the times in the first
  table are not comparable across batches. Use the same-batch time table.
- The k sweep chooses on the evaluation data.

**Files.**
- `results/runs/configs_v1/` (sources and derived groups).
- `results/configs_v1/<setting>/` (Table 4 format, `compare_*.md`).
- `results/configs_v1/summary_by_setting.csv`.
- `results/configs_v1/sweep_offline/`.
- `results/configs_v1/explain_quality/{criticisms,change_criticisms}/`.

## Batch insects_v1: the configs_v1 settings on INSECTS abrupt (2026-12-29, Colab)

**Question.** Do the configs_v1 trends hold on real data with known drifts? On the 12 synthetic streams, criticism signals beat
the reproduced baseline on both F1 and time only with G_KM 10–20 prototypes per class (B, Bf, MMD), and A-AND had the best F1
but no time gain. The user asked to rerun the existing settings on another dataset and chose INSECTS.

**Dataset.** INSECTS abrupt (imbalanced) (Souza, dos Reis, Maletzke, Batista 2020, *Data Min. Knowl. Discov.*, Table 2; USP
Data Stream Repository, CC BY 4.0). Real optical-sensor data. 355,275 rows, 33 numeric features, 6 classes (labels 2, 3, 4, 5,
11, 12), five abrupt drifts at 83859, 128651, 182320, 242883, 268380 (air temperature changes). Checked on the downloaded file:
row count, columns and class shares per segment (the shares change at every change point). This is the only INSECTS variant
whose drifts all lie after γ·C = 40,000 samples, the reference window of every setting. The balanced variants put their
drifts before 40,000 or are shorter than 25,000 rows, and the incremental ones have no change points to score.
The file is not committed. On Colab, `experiments/insects.py` downloads it from the repository's public Drive file and checks
its sha256.

**Settings.** The five configs_v1 settings, unchanged: chunk 1000 γ40, chunk 500 γ80 and chunk 2000 γ20 (A-PETE α 0.05,
tree distance), and G_KM 10 and 20 per class (chunk 1000, γ40). They run as RaceCP; the variants are derived offline as for
configs_v1. Configs: `experiments/configs/ins_crit_*.yaml`. Rows are read in file order. Features and labels are used as they
are, like the original code's real streams. Only whole chunks are read (355 chunks of 1000).

**Code changes** (both tested; earlier results are unaffected):
- *G_KM on rare classes.* With 20 per class, a class with fewer than 20 points in a chunk made the original code fail (argmin of
  an empty sequence). Class 4 has 0.5 % of one segment, about 5 points per chunk. Such a class now gets all its points as
  prototypes. Classes with at least n points get the same prototypes as before (`tests/test_gkm_small_class.py`). No earlier
  run had such a class, or it would have failed.
- *Mid-stream checkpoint.* The stream is estimated at about 17 h on Colab, more than a free session. `run_many` now saves the
  ARF, the detectors, the stream position and the RNG states every 30 min and at the session deadline
  (`<out>/_checkpoints/`). Run all again to resume. A run stopped twice and resumed equals an uninterrupted one
  (`tests/test_stream_checkpoint.py`). Runs record `resumed_from_checkpoint`.

**Cost estimate.** A probe of four chunks on this machine (river 0.22.0) compared INSECTS with RBF1. Per chunk, INSECTS took
about 2× the learning time and 2.2–2.5× the PRI time at 20 per class. Colab is about 2× slower than this machine, and the RBF1
times on Colab come from configs_v1 (learning 3042 s; PRI at 20 per class 3183 s). From these: learning ≈ 6 h,
PRI at 20 per class ≈ 7.5 h, at 10 per class ≈ 2 h, A-PETE settings < 1 h each. That is about 17 h in one session group with
a shared ARF. This is a rough extrapolation from early chunks.

**Results.** None: the run ran out of RAM (see insects_v2 below).

## Batch insects_v2: insects_v1 with ARF trees capped at 10 MB (2026-12-29, Colab)

**What happened to insects_v1.** Started 01:19 (VN time) on Colab free (12.7 GB RAM). The mid-stream checkpoint grew fast:
717 MB at 01:50, 994 MB at 02:24, 1.36 GB at 02:56 (RAM 9.9/12.7 GB at that check), and 1.05 GB at 04:33, the last complete
one. The next save stopped at 1.48 GB of `.pkl.tmp` at 05:03 and the runtime died, with no error written: out of RAM. No run
finished, so insects_v1 has no results. On the 12 synthetic streams the forest never got this big.

**Cause.** river 0.22's ARF has a size limit per tree (`max_size`, 100 MB) but checks it only when the weighted sample count hits an
exact multiple of `memory_estimate_period` (2,000,000; ARF weights each sample by Poisson(6), so at the earliest after
about 330,000 samples). INSECTS has 33
numeric features and keeps growing new leaves; each active leaf keeps per-feature, per-class statistics. 100 trees went past
the Colab RAM before the first check.

**Change (deviation from the paper; the user chose a tree-size limit over smaller chunks, fewer trees or PCA).**
The five `ins_crit_*` configs set `arf_max_size: 10` (MB per tree) and `arf_memory_estimate_period: 6000`; both are passed
to `ARFClassifier`. Over the limit, river deactivates the least promising leaves: they stay in the tree and still route
and predict, but stop splitting and drop their statistics. The trees, and so the tree distance and prototypes, can differ
from an uncapped forest once the limit is hit; before that they are identical (the check only measures). The period was first planned at 20,000 and
set to 6000 because the Poisson weights make the check fire irregularly (it needs the weight sum to hit an exact multiple).
Configs without these fields keep river's defaults and their config hashes; all 25 configs in the registry keep their hash
(`tests/test_arf_size_limit.py`). `run_all` refuses to share one forest between configs with different limits.

**Memory probe** (this machine, river 0.22.0, 100 trees, INSECTS from the start, model RAM = VmRSS growth after `gc`):

| samples | 5 MB: model RAM | active / inactive leaves | 10 MB: model RAM | active / inactive leaves |
|---|---|---|---|---|
| 5k | 0.31 GB | 5965 / 4 | 0.31 GB | 5968 / 0 |
| 10k | 0.53 GB | 8703 / 2144 | 0.58 GB | 11135 / 0 |
| 15k | 0.59 GB | 9339 / 4416 | 0.84 GB | 15271 / 977 |
| 20k | 0.59 GB | 9117 / 4907 | 0.93 GB | 15063 / 2457 |
| 25k | 0.63 GB | 9437 / 5533 | 0.94 GB | 15377 / 3946 |
| 30k | 0.64 GB | 8891 / 7977 | 0.96 GB | 15908 / 6698 |
| 40k | 0.64 GB | 7480 / 2691 | — | — |

Both levels flatten once the limit is hit (about 12k samples at 10 MB): model RAM stays below 1 GB, far under the 12.7 GB of
Colab. 10 MB was kept (the value the user agreed to; closer to river's default, about 15,000 active leaves against 9,000 at
5 MB). 10 MB was probed to 30k samples only.
Time was about 20 s per 1000 samples for learning alone, as without the limit. The first probe (10 MB, peak RSS including a
pickle of the model at every step) reached 8.3 GB at 24k samples; most of that was the pickling, not the model.

**Other RAM savings.** The INSECTS features are held as one float64 numpy array instead of 355,275 Python tuples. `gc.collect()` runs before every checkpoint save.

**Run log.** Session 1 (09:37–15:41 VN): RAM 5–7.7 GB, checkpoint 0.26–1.09 GB, rising and falling as ARF replaced
trees; stopped cleanly at the 6 h deadline. Session 2 (from 16:29, resumed from the 15:41 checkpoint) crashed between
20:45 and 21:15 with `TypeError: '<' not supported between instances of 'NoneType'` in `criticism._leaf_mean`.

**Fix (criticism on a just-reset tree).** Right after ARF replaces a tree without a background tree, the new tree has no
root and `predict_leaf_one` returns None for it. The tree distance of the original code compares leaves with `==`, so
all points of such a tree count as one leaf (None == None). The criticism code counted leaves with `np.unique`, which
cannot sort None. `criticism.leaf_array` now maps None to one index (-1; real leaf ids are `id()`s, never negative),
which is the tree distance's own reading. Inputs without None are unchanged, so no earlier result changes, and the run
resumes from its last checkpoint (20:45) with the same config hashes. Tests: `tests/test_criticism_empty_tree.py`, and
`RaceCPResetTreeTests` in `tests/test_racecp.py` (fails with the Colab error without the fix). No synthetic run met
this case: it would have crashed the same way.

**Run log (continued).** Session 3 (23:45 → 05:47 VN, Dec 30, commit `d7284e4`, resumed from the 20:45 checkpoint)
passed the crash point and stopped at its deadline. Session 4 (07:53 → 10:58 VN) finished all five settings. Sessions
1–2 ran on `1c88abb`, which differs from `d7284e4` only in the None-leaf fix (no effect on inputs without None); runs
record the last commit and `resumed_from_checkpoint: 3`. Compute time up to the last checkpoint of each session, summed over sessions (`time_wall_s`):
69 530 s (19.3 h), against the estimated 17 h; the 20:45–crash stretch of session 2 is not counted.

**Results** (Google Colab free, river 0.22.0, seed 42, one stream, 5 drifts; run_ids
`ins_crit_<setting>__insects_abrupt_imbalanced` and the 40 derived `<variant>_ins_<setting>__insects_abrupt_imbalanced`).
All five runs pass the provenance checks: config hash equal to the shipped config, clean tree, environment, river
version, seed, and the PRI trace reproducing the recorded alarms (`derive_criticism.py`). The paper and the script rule
give the same TP/FN/FP here: every drift is abrupt (D = 1).

TP/FN/FP (paper rule, 5 drifts):

| Variant | Chunk 500, γ 80 | Chunk 1000, γ 40 | Chunk 2000, γ 20 | 10 per class | 20 per class |
|---|---|---|---|---|---|
| base (= C) | 0/5/2 | 0/5/1 | 2/3/2 | 5/0/23 | 5/0/21 |
| A-OR | 0/5/18 | 1/4/13 | 3/2/9 | 5/0/25 | 5/0/24 |
| A-AND | 0/5/0 | 0/5/0 | 0/5/0 | 5/0/2 | 5/0/4 |
| B | 0/5/16 | 1/4/12 | 2/3/7 | 5/0/4 | 5/0/7 |
| Bn | 1/4/32 | 3/2/16 | 2/3/15 | 5/0/14 | 5/0/16 |
| Bf | 1/4/5 | 1/4/7 | 0/5/6 | 5/0/2 | 5/0/9 |
| MMD | 0/5/0 | 0/5/2 | 0/5/9 | 4/1/3 | 4/1/3 |

Detection time (s, timed parts as in `derive_criticism.py`; ARF learning, shared by the five settings, is 17 006 s,
16 960 s at chunk 2000):

| Signal | Chunk 500 | Chunk 1000 | Chunk 2000 | 10 per class | 20 per class |
|---|---|---|---|---|---|
| base (select + PRI) | 969 | 865 | 785 | 9 909 | 34 965 |
| C and A (PRI + criticisms) | 1 344 | 1 223 | 1 125 | 10 293 | 35 393 |
| B, Bn | 705 | 711 | 707 | 729 | 769 |
| Bf | 711 | 714 | 710 | 722 | 736 |
| MMD | 694 | 704 | 703 | 701 | 700 |

Against base (F1 on the 5 drifts and detection time; `results/insects_v2/summary_by_setting.csv`):

| | Settings |
|---|---|
| better F1 and faster | B (1000, 10pc, 20pc); Bn (500, 1000, 10pc, 20pc); Bf (500, 1000, 10pc, 20pc); MMD (10pc, 20pc) |
| better F1 only | A-OR (1000); A-AND (10pc, 20pc) |
| faster only | B (500, 2000); Bn (2000); Bf (2000); MMD (500, 1000, 2000) |
| neither | C (all: same alarms as base, slower); A-OR (500, 2000, 10pc, 20pc); A-AND (500, 1000, 2000) |

**Trends and why.**
- **With A-PETE every signal is weak on INSECTS.** Base finds 0, 0 and 2 of 5 drifts at chunk 500, 1000 and 2000
  (on the 12 synthetic streams: 28–31 of 32). A-PETE picks 6.6–6.9 prototypes per chunk for 6 classes (mean; 2–19),
  about one per class. The "better F1" entries at chunk 500 and 1000 are 1–3 TP bought with 5–32 FP, so they are not
  useful detectors either. Why PRI fails here and not on the synthetic streams is not established; candidate reasons,
  untested: the drifts change feature distributions and class shares while one prototype per class barely moves, and
  the ARF size cap (a deviation) changes the trees.
- **With fixed G_KM prototypes all signals find the drifts.** At 10 and 20 per class, base, A, B, Bn, Bf find 5/5 and
  MMD 4/5. Base pays with 23 and 21 FP; B (4, 7 FP), Bf (2, 9) and A-AND (2, 4) are far more precise. As on the
  synthetic streams, the criticism signals need more than a few prototypes.
- **Cost.** PRI's cost grows with the prototype count (9 909 s at 10, 34 965 s at 20 per class; at 20 per class it is
  twice the ARF learning). B, Bf and MMD stay at about 700–770 s. At 10 per class, Bf gives 5/0/2 in 722 s against
  base 5/0/23 in 9 909 s; at 20 per class, B gives 5/0/7 in 769 s against base 5/0/21 in 34 965 s.
- **Tuned threshold** (offline sweep of γ and k, in-sample, post-hoc; `results/insects_v2/sweep_offline/sweep.csv`,
  `sweep_offline.py --n-streams 1`). At the configured γ, base reaches 5/0/3 (k 5) at 10 per class and 5/0/2 (k 5)
  at 20 per class; B, Bf and A-AND reach 5/0/1 at 10 per class. With A-PETE the best of any γ and k is 2/3/13 for
  base at chunk 1000 and 4/1/5 at chunk 2000 (γ 30, k 3.5). So, as on the synthetic streams, a tuned PRI closes most of
  the accuracy gap; the cost gap remains.
- **Same picture as configs_v1**, with one difference: on INSECTS the A-PETE settings fail for the baseline too.

**Caveats.**
- One stream, one seed, 5 drifts: one drift moves F1 a lot.
- ARF trees are capped at 10 MB (deviation); the synthetic batches were not.
- Bn and Bf are post-hoc designs (after crit_v1); the k sweep chooses on the evaluation data.
- Explanation quality (`explain_quality.py`) is not computed: it regenerates the synthetic streams and its "region"
  target needs a known changed region, which INSECTS does not have.

**Code changes for the analysis** (tested; earlier tables unchanged):
- `tables.validate` no longer requires paper groups to have a stream outside the paper; our groups still must.
- `render` adds a row per stream outside the paper that one of our groups has; the paper's cells there read "—".
- `sweep_offline.py --n-streams` (default 12).
- Tests: `TableTests` in `tests/test_insects.py`, `StreamCountTest` in `tests/test_sweep_offline.py`.

**Files.**
- `results/runs/insects_v2/` (the 5 RaceCP runs and 40 derived groups; configs `<variant>_ins_<setting>.yaml`).
- `results/insects_v2/<setting>/` (Table 4 format, `compare_*.md`).
- `results/insects_v2/summary_by_setting.csv`, `results/insects_v2/sweep_offline/sweep.csv`.
- `experiments/registry.csv` (5 rows).

## INSECTS: why PRI with A-PETE misses the drifts (diagnosis, 2026-12-30, offline)

**Question.** At seed 42, base finds 0, 0 and 2 of the 5 INSECTS drifts with A-PETE (chunk 500, 1000, 2000), against
5/5 with G_KM, and against 28–31 of 32 on the synthetic streams. Why? (User request 2026-12-30; no rerun, the
recorded PRI and prototype-count traces of the Google Colab runs only.)

**Method** (`experiments/diagnose_pri.py`, tests `tests/test_diagnose_pri.py`). Per run: the reference window of
RACE-P's limit (blocks γ/2 … γ−1, i.e. samples 20 000–40 000 in all three A-PETE settings; limit = mean + 3 std)
against the blocks outside the drift windows (median, MAD scaled to a std, 99th percentile); per drift, the largest
PRI in its window (paper rule), its z-score against the reference and against the rest, and its rank among the
non-drift blocks. Output: `results/insects_v2/pri_diagnosis/insects.csv` (5 insects_v2 runs) and `synthetic.csv` (the
same settings on the 12 synthetic streams: crit_1000_g40, configs_v1 crit_500/crit_2000/crit_10pc, crit_5pc; 60 runs).

**Results** (medians over drifts; synthetic = median over the 12 streams):

| | A-PETE 500 / 1000 / 2000 on INSECTS | G_KM 10 / 20 pc on INSECTS | A-PETE on synthetic |
|---|---|---|---|
| reference std / MAD of the rest | 4.5 / 6.8 / 6.3 | 0.83 / 0.88 | 1.1–1.3 |
| drift peak / 99th pct of non-drift PRI | 0.37 / 0.39 / 0.62 | 1.17 / 1.18 | 4.3–5.2 |
| share of non-drift blocks below the drift peak | 0.88 / 0.89 / 0.97 | 1.00 / 1.00 | 1.00 |
| z of the drift peak vs reference (alarm needs > 3) | 0.18 / 0.20 / 1.35 | 6.1 / 6.3 | 21–25 |
| z of the drift peak vs the rest (robust) | 3.4 / 4.3 / 13.7 | 4.3 / 4.5 | 19–23 |
| prototypes per block (mean; CV) | 6.6–6.9; 0.42–0.43 | 57 / 111; 0.08–0.09 | 6.8–7.2; 0.48–0.54 |

**Reading.** Two causes add up.
1. *Bursty PRI.* With A-PETE, PRI on INSECTS has bursts outside the drifts as large as or larger than the drift peaks:
   the median drift peak is below the 99th percentile of the non-drift blocks. The drifts do raise PRI (robust z 3–14),
   but no threshold separates them from the bursts. This is why the offline sweep's best A-PETE result is 2/3/13
   (chunk 1000) and 4/1/5 (chunk 2000). On the synthetic streams the drift peaks are 4–5 times the 99th percentile.
2. *Noisy reference window.* The reference window (20k–40k samples) falls on one of these bursts: its std is 4.5–6.8
   times the robust spread of the rest (synthetic 1.1–1.3). The limit is therefore so high that even the drifts that do
   stand out (chunk 1000: robust z 9–11 for the first two) are under it. At chunk 1000, PRI std / median PRI is 4.8 in
   20k–40k and 0.4 in 40k–60k.
- **Not the ARF size cap.** All five settings share one ARF pass (`n_settings_sharing_learning` = 5): the same capped
  trees give clean PRI with G_KM (reference ≈ rest, drift peaks above every non-drift block). The difference lies in
  the prototypes.
- **Prototypes per class.** A-PETE picks about 7 prototypes per block on INSECTS and on the synthetic streams alike,
  but INSECTS has 6 classes (synthetic: 2, RBF 3): about one prototype per class, with a count that varies a lot (CV
  0.42). With one prototype for a class, replacing it moves the whole class, so PRI jumps; with 10 or 20 per class one
  replacement moves little. This is a reading consistent with the data, not tested directly (the per-class counts are
  not recorded).

**Caveats.** One stream, one seed. The diagnosis does not change any result; it is not a new detector.

## INSECTS: explanation quality of the criticisms (2026-12-30, offline)

**Question.** Do the criticisms that variant C shows at an alarm point at what changed, on real data?

**Method.** `experiments/explain_quality.py` now reads INSECTS from its CSV (sha256 checked; 0 label mismatches over
71 138 recorded criticisms). INSECTS has no known changed region, so "region" is not scored. A new model-free target
fits its drift, which changes the feature distribution:
- **novelty**: the point is farther from every point of its class in the previous block than 95 % of that class's
  points are from each other (leave-one-out nearest neighbour), or its class is absent there.
- For INSECTS only, features are standardised by the previous block for both KNN targets (scales differ by up to 10^4).
- The synthetic streams stay unscaled; their earlier "region" and "surprise" results are reproduced exactly (checked
  against `results/configs_v1/explain_quality/`).
- Lift = criticisms that hit / expected hits of a random stratified pick (1 = random). "tp" = blocks of base's alarms
  that match a drift; "ctrl" = stable blocks 2–5 blocks before each drift.

**Results** (all criticisms; `criticisms` / `change_criticisms`; `results/insects_v2/explain_quality/`, synthetic
reference with novelty in `…/synthetic_ref/`, configs_v1 runs, seed 42):

| Setting | INSECTS novelty tp | ctrl | INSECTS surprise tp | ctrl | synthetic novelty tp | ctrl |
|---|---|---|---|---|---|---|
| G_KM 10 pc | 1.35 / 1.50 | 1.37 / 1.84 | 1.12 / 1.12 | 1.15 / 1.23 | 1.31 / 1.36 | 1.98 / 1.89 |
| G_KM 20 pc | 1.31 / 1.59 | 1.79 / 1.91 | 1.11 / 1.15 | 1.36 / 1.39 | 1.49 / 1.43 | 2.29 / 2.36 |
| A-PETE 2000 | 0.66 / 0.67 (2 blocks) | 0.31 / 0.33 | 0.79 / 0.67 | 0.66 / 0.70 | 1.11 / 1.07 | 1.55 / 1.39 |
| A-PETE 500, 1000 | no TP alarm | 0.32 / 0.45, 0.31 / 0.24 | — | 0.67 / 0.68, 0.68 / 0.67 | 0.95–1.06 | 1.22–1.73 |

**Reading.**
- With G_KM, criticisms do favour novel points at the drifts (1.3–1.6 times random). But they favour them as much or
  more in stable blocks (1.4–1.9). So they point at atypical points, not specifically at what changed. This is the
  same pattern as the synthetic streams, for surprise (configs_v1) and now for novelty.
- With A-PETE on INSECTS, criticisms avoid novel and surprising points (0.24–0.45 and 0.66–0.70 times random), unlike
  on the synthetic streams. A reading, not tested: with about one prototype per class, the witness function is large
  wherever the data are dense and the single prototype is far, so criticisms land in dense regions, not on outliers.

**Caveats.** One stream, one seed, 7–8 tp blocks with G_KM and 2 with A-PETE. novelty is our own target (not in the
paper or MMD-critic); its 95 % cut is a free choice made before looking at the results.

## Batch insects_seeds_v1: insects_v2 with ARF seeds 1 and 2 (2026-12-30, Colab)

**Why.** insects_v2 is one stream and one seed. The user asked for more evidence on INSECTS (2026-12-30) along three lines:
more seeds (this batch), an explanation-quality measure on INSECTS, and a diagnosis of why A-PETE fails there. No
conclusion goes into the thesis text yet (user's instruction).

**What a seed changes here.** INSECTS is a fixed file, so unlike seeds_v1 the data do not change with the seed; only the
ARF does (Poisson weights, feature subsets, and so the trees, prototypes and tree distance). The spread over seeds is
therefore model variance only.

**Configs.** `ins_crit_<setting>_s1` and `_s2` for four settings: chunk 500 (γ 80), 1000 (γ 40), 2000 (γ 20) with
A-PETE, and G_KM 10 per class. Each is the insects_v2 config plus `seed` and one deviation line; all other fields,
including the ARF cap (10 MB, period 6000), are equal (`tests/test_colab_runner_notebook.py`). The seed-42 configs keep
their hashes.

**G_KM 20 per class is left out** (Claude's choice under the delegated authority; it can be added back). Its PRI took
34 965 s at seed 42, more than half of the run, and it showed the same picture as 10 per class (all 5 drifts, base
21–23 FP, criticism signals far fewer). Without it one seed is about 31 000 s of compute (17 006 s ARF + 3 692 s for
the A-PETE settings + 10 293 s for 10 per class, insects_v2 times), about 9 h with checkpoints: two Colab sessions
per seed instead of four.

**Run.** `notebooks/colab_runner.ipynb`, batch insects_seeds_v1, one `SEED` at a time (Colab free allows one runtime).
Output goes to `MyDrive/racep_replication/insects_seeds_v1/seed<SEED>/s1/`. `SESSION_HOURS = 6`; Run all again after
each deadline to resume from the mid-stream checkpoint.

### Seed 1 results (2026-12-31, Google Colab)

**Run log.** Session 1 (15:33 → 21:33 VN, Dec 30) stopped cleanly at its deadline; session 2 (00:38 → 02:51 VN, Dec 31)
resumed from the checkpoint and finished all four settings. Commit `3377b30`, river 0.22.0, `random_seed` 1,
`resumed_from_checkpoint: 2`, `time_wall_s` 34 226 s (9.5 h; estimate 9 h). ARF learning 17 411 s (17 362 s at chunk
2000; seed 42: 17 006 s). Run JSONs in `results/runs/insects_seeds_v1/ins_crit_<setting>_s1/`, four registry rows.

**Derived variants.** 32 configs `<variant>_ins_<setting>_s1` (the insects_v2 variant config plus the seed line and
`seed: 1`) and 32 runs from `derive_criticism.py`; all pass its checks (config hash equal to the shipped config, PRI trace
reproducing the recorded alarms).

TP/FN/FP (paper rule, 5 drifts), seed 42 → seed 1:

| Variant | Chunk 500, γ 80 | Chunk 1000, γ 40 | Chunk 2000, γ 20 | 10 per class |
|---|---|---|---|---|
| base (= C) | 0/5/2 → 0/5/6 | 0/5/1 → 1/4/1 | 2/3/2 → 1/4/2 | 5/0/23 → 5/0/47 |
| A-OR | 0/5/18 → 2/3/32 | 1/4/13 → 1/4/15 | 3/2/9 → 4/1/14 | 5/0/25 → 5/0/58 |
| A-AND | 0/5/0 → 0/5/0 | 0/5/0 → 0/5/0 | 0/5/0 → 0/5/0 | 5/0/2 → 5/0/6 |
| B | 0/5/16 → 2/3/26 | 1/4/12 → 0/5/14 | 2/3/7 → 4/1/12 | 5/0/4 → 5/0/17 |
| Bn | 1/4/32 → 2/3/24 | 3/2/16 → 1/4/18 | 2/3/15 → 4/1/10 | 5/0/14 → 5/0/11 |
| Bf | 1/4/5 → 1/4/13 | 1/4/7 → 0/5/21 | 0/5/6 → 2/3/17 | 5/0/2 → 5/0/22 |
| MMD | 0/5/0 → 0/5/9 | 0/5/2 → 3/2/36 | 0/5/9 → 2/3/10 | 4/1/3 → 3/2/1 |

Detection time at seed 1 (s): base 1 028 / 879 / 821 / 10 425; C and A 1 433 / 1 258 / 1 175 / 10 842; B and Bn
761 / 737 / 736 / 772; Bf 767 / 741 / 738 / 764; MMD 748 / 730 / 732 / 742 (order: chunk 500, 1000, 2000, 10 per class).

**What holds at seed 1 and what does not** (one more seed; no conclusion for the thesis text yet).
- Holds: with A-PETE every signal stays weak (base 0–1 of 5 drifts; the TP of A-OR, B, Bn, Bf and MMD come with 10–36 FP), and
  A-AND finds nothing. With G_KM 10 per class base, A-OR, A-AND, B, Bn and Bf all find 5/5 and MMD 3/5. B, Bn, Bf and MMD
  stay 13–14× faster than base with G_KM.
- Changes: the false alarms with G_KM roughly double for base (23 → 47) and A-OR, and grow much more for B (4 → 17) and Bf
  (2 → 22). Every criticism signal still has fewer FP than base (A-AND 6, MMD 1, Bn 11, B 17, Bf 22 against 47), but the
  seed-42 order "Bf and A-AND best, then B" is not stable: at seed 1 A-AND and Bn lead and Bf is last of them.
- The FP counts move by a factor 2–10 between two seeds on the same data, so a single seed on INSECTS is not enough to
  rank the criticism signals by FP.

**PRI diagnosis at seed 1** (`results/insects_seeds_v1/seed1/pri_diagnosis/insects.csv`, medians over the 5 drifts):
reference std / rest MAD 4.8 / 5.4 / 3.9 for A-PETE 500 / 1000 / 2000 against 0.55 for G_KM; drift peak / p99 of the
non-drift PRI 0.38 / 0.96 / 0.66 against 1.30; A-PETE picks 6.4–6.8 prototypes per chunk. Same picture as seed 42: with
A-PETE the reference window is noisy and the drift peaks do not stand out.

**Explanation quality at seed 1** (`results/insects_seeds_v1/seed1/explain_quality/`, 0 label mismatches). Lift of the
criticisms on novel points, stable (ctrl) / TP blocks: G_KM 1.28 / 1.36 (seed 42: 1.37 / 1.35); A-PETE 0.09–0.49 in
stable blocks. The TP blocks of A-PETE are only 0–1 per setting. Same reading as seed 42: with G_KM the criticisms favour
novel points about equally at drifts and in stable blocks; with A-PETE they avoid them.

### Seed 2 results and the three seeds together (2026-12-31, Google Colab)

**Run log.** Session 1 (08:01 → 14:01 VN) stopped at its deadline (checkpoint 14:02). A resume at 15:35 lost its runtime
at 16:01, before its first checkpoint (about 25 min redone; the user's machine had run out of RAM earlier that day).
Session 2 (16:58 → 20:23 VN) resumed from the 14:02 checkpoint and finished all four settings. Commit `e3d922c` (adds
only seed-1 results to `3377b30`; no code change), river 0.22.0, `random_seed` 2, `resumed_from_checkpoint: 1` (the
15:35 resume saved nothing), `time_wall_s` 33 758 s (9.4 h). ARF learning 17 055 s (17 000 s at chunk 2000). Four
registry rows; 32 derived configs `<variant>_ins_<setting>_s2` and runs, all passing `derive_criticism.py`'s checks.

TP/FN/FP (paper rule, 5 drifts) at seeds 42 · 1 · 2, and F1 mean ± std over the three seeds:

| Variant | Chunk 500, γ 80 | Chunk 1000, γ 40 | Chunk 2000, γ 20 | 10 per class |
|---|---|---|---|---|
| base (= C) | 0/5/2 · 0/5/6 · 1/4/7 (0.05 ± 0.07) | 0/5/1 · 1/4/1 · 1/4/2 (0.18 ± 0.13) | 2/3/2 · 1/4/2 · 2/3/0 (0.42 ± 0.13) | 5/0/23 · 5/0/47 · 5/0/21 (0.27 ± 0.07) |
| A-OR | 0/5/18 · 2/3/32 · 1/4/12 (0.07 ± 0.05) | 1/4/13 · 1/4/15 · 1/4/6 (0.12 ± 0.03) | 3/2/9 · 4/1/14 · 2/3/3 (0.37 ± 0.02) | 5/0/25 · 5/0/58 · 5/0/33 (0.22 ± 0.06) |
| A-AND | 0/5/0 · 0/5/0 · 0/5/0 (0) | 0/5/0 · 0/5/0 · 0/5/0 (0) | 0/5/0 · 0/5/0 · 0/5/0 (0) | 5/0/2 · 5/0/6 · 5/0/5 (0.71 ± 0.09) |
| B | 0/5/16 · 2/3/26 · 0/5/5 (0.04 ± 0.06) | 1/4/12 · 0/5/14 · 0/5/4 (0.04 ± 0.05) | 2/3/7 · 4/1/12 · 0/5/3 (0.22 ± 0.16) | 5/0/4 · 5/0/17 · 5/0/17 (0.49 ± 0.16) |
| Bn | 1/4/32 · 2/3/24 · 1/4/13 (0.10 ± 0.03) | 3/2/16 · 1/4/18 · 0/5/4 (0.11 ± 0.10) | 2/3/15 · 4/1/10 · 0/5/2 (0.20 ± 0.17) | 5/0/14 · 5/0/11 · 5/0/9 (0.47 ± 0.04) |
| Bf | 1/4/5 · 1/4/13 · 1/4/2 (0.18 ± 0.06) | 1/4/7 · 0/5/21 · 0/5/2 (0.05 ± 0.07) | 0/5/6 · 2/3/17 · 0/5/2 (0.06 ± 0.08) | 5/0/2 · 5/0/22 · 5/0/11 (0.54 ± 0.22) |
| MMD | 0/5/0 · 0/5/9 · 1/4/0 (0.11 ± 0.16) | 0/5/2 · 3/2/36 · 1/4/1 (0.14 ± 0.12) | 0/5/9 · 2/3/10 · 0/5/0 (0.08 ± 0.11) | 4/1/3 · 3/2/1 · 4/1/1 (0.71 ± 0.06) |

Detection time at seed 2 (s; chunk 500 / 1000 / 2000 / 10 per class): base 1 004 / 896 / 817 / 10 237; C and A
1 396 / 1 261 / 1 173 / 10 637; B and Bn 733 / 724 / 738 / 753; Bf 738 / 727 / 740 / 745; MMD 720 / 717 / 734 / 725.

**What the three seeds show** (model variance only: the data are the same file; no conclusion for the thesis text yet).
- **G_KM 10 per class: every criticism signal except A-OR beats base on F1 at every seed** (A-AND, B, Bn, Bf, MMD;
  base F1 0.30 / 0.18 / 0.32), and B, Bn, Bf and MMD do it 13–14× faster than base. This is the one ranking that holds
  across seeds.
- Among them the order moves: by mean F1 A-AND and MMD lead (0.71), then Bf, B, Bn (0.47–0.54). Bn is the steadiest
  (± 0.04); Bf and B swing most (Bf FP 2 → 22 → 11). MMD trades one missed drift (3–4 of 5) for 1–3 FP.
- **A-PETE: every signal stays weak at every seed.** Base finds 0–2 of 5 drifts; the criticism signals either find
  nothing (A-AND) or buy 1–4 TP with many FP. Chunk 2000 base is the best A-PETE cell (F1 0.42 ± 0.13).
- **PRI diagnosis at seed 2** (`results/insects_seeds_v1/seed2/pri_diagnosis/insects.csv`): reference std / rest MAD
  4.5 / 6.6 / 6.1 for A-PETE against 0.76 for G_KM; drift peak / p99 0.49 / 0.45 / 1.32 against 1.37; 6.6–7.0
  prototypes per chunk. Same picture at all three seeds.
- **Explanation quality at seed 2** (`results/insects_seeds_v1/seed2/explain_quality/`, 0 label mismatches over 31 437
  criticisms): novelty lift G_KM 1.41 stable / 1.29 TP blocks; A-PETE 0.07–0.36 in stable blocks. Same reading at all
  three seeds: with G_KM the criticisms favour novel points as much in stable blocks as at drifts, so on INSECTS they
  are not shown to single out what changed.

## TP/FN/FP by the paper's definition, not the script's (2026-12-22)

**Finding.** The paper (Sec. 6.2.1, p. 8) counts a TP when an alarm falls at t ∈ [t_d − 1.5·C, t_d + D + 1.5·C].
`scripts/experiment-detect-drift.py` tests `(d_hat − 1.5·C) <= dp <= (d_hat + D + 1.5·C)`, i.e. alarm and drift swapped,
so its window is t ∈ [t_d − D − 1.5·C, t_d + 1.5·C]. Both agree for abrupt drifts (D = 1). For long drifts the script
counts alarms *during* the drift as FP and the drift as missed. Example: Plane5000, drift 43 000–48 000, alarms at
47 000 and 48 000: script 0 TP / 2 FP, paper definition 1 TP / 0 FP. Our runs used the script's rule (copied as is).

**Evidence.** Rescored from the recorded alarms (no rerun). `matching.score(..., "code")` reproduces the recorded
TP/FN/FP of all 264 runs. Baseline totals over 12 streams, paper rule (script rule):

| Group (paper) | Config | TP/FN/FP | Exact streams | Abs. error |
|---|---|---|---|---|
| 1000 dynamic (29/3/34) | γ40 · tree · α0.05 | 31/1/38 (29/3/47) | 5/12 (4/12) | 16 (23) |
| 3000 dynamic (30/2/2) | γ13 · tree · α0.05 | 31/1/7 (31/1/8) | 7/12 (6/12) | 11 (12) |
| 1000 fixed-5 (30/2/8) | G_KM · tree · γ40 | 30/2/22 (29/3/35) | 6/12 (5/12) | 18 (29) |
| | G_KM · tree · γ20 | 30/2/11 (29/3/23) | 5/12 (5/12) | 11 (21) |

All groups move closer to Table 4. The chunk-1000 FP excess drops from +13 to +4. We infer that Table 4 was scored by the
paper's definition (not stated anywhere; an inference from the fit). Merging consecutive alarms into one was also tried
and rejected: it fits fixed-5 exactly (30/2/8) but drops chunk 1000 to 22 FP (paper 34) and worsens chunk 3000, and
Algorithm 1 raises one alarm per chunk.

**Decision (approved by the user).** Tables use the paper's definition (`make_table.py --match-rule paper`, the default).
The script's rule is kept as `--match-rule code`; `results/table4_code_rule/` shows the baseline by it. Run JSONs keep
the recorded (script-rule) TP/FN/FP and the raw alarms. Baseline and criticism are always scored by the same rule.

**Ranking under the new rule** (`results/sweep_*/ranking_*.md`, exact streams first, then abs. error): the chunk-1000
and chunk-3000 winners are unchanged. In fixed-5, `sweep_5pc_g40_G_KM_tree` (6/12) now ranks above
`sweep_5pc_G_KM_tree` (5/12), although it has 11 more FP. Following the ranking rule fixed before the results, the
fixed-5 baseline becomes **G_KM · tree · γ40**. All chunk-1000 rows now share γ 40 (Fig. 4).

**Still open at chunk 1000 (+4 FP):** alarms far from any drift: RBF3000 13 vs 10, Random Tree20 3 vs 1, Sine500 2 vs
0, RBF1 8 vs 7, and Sine1 1 vs 4. These are PRI fluctuations above μ + 3σ. The paper itself reports that chunk 1000
gives false alarms from unstable A-PETE prototype counts (Sec. 6.2.2). Multi-seed runs will show whether ±4 is within
seed-to-seed variation.

## Baseline on river 0.22.0: all 12 streams (2026-12-22)

> Scored by the script's rule. Superseded in part by the section above: tables now use the paper's TP/FN/FP
> definition, and the fixed-5 baseline is G_KM · tree · γ40.

11 configs ran on Google Colab (`river022_v2/s1`, `s2`; commits `dac3d1d` and `e61b99a`, same `code_version`, river
0.22.0, seed 42). The other 11 configs (γ 40 at chunk 1000, γ 13 at chunk 3000, γ 40 for fixed-5) were derived from the
recorded PRI traces with `derive_grace.py`. For every run, the trace reproduces the recorded γ 20 alarms. Run JSONs:
`results/runs/`; registry: `experiments/registry.csv` (132 Colab rows); rankings: `results/sweep_{1000,3000,5pc}/`.

TP/FN/FP over 12 streams. Paper: 1000 dynamic 29/3/34, 3000 dynamic 30/2/2, 1000 fixed-5 30/2/8.

| Group | Config | TP/FN/FP | Exact streams | Abs. error | Detect time |
|---|---|---|---|---|---|
| 1000 dynamic | **γ40 · tree · α0.05** | 29/3/47 | 4/12 | **23** | 31 min |
| | γ40 · tree · α0.01 | 29/3/63 | 4/12 | 53 | 49 min |
| | γ20 · tree · α0.05 | 28/4/38 | 1/12 | 30 | 31 min |
| | γ20 · L2 · α0.05 (code default) | 25/7/76 | 0/12 | 62 | 15 min |
| | γ40 · L2 · α0.05 | 22/10/80 | 3/12 | 80 | 15 min |
| 3000 dynamic | **γ13 · tree · α0.05** | 31/1/8 | 6/12 | **12** | 32 min |
| | γ13 · tree · α0.01 | 31/1/7 | 6/12 | 15 | 41 min |
| | γ13 · L2 · α0.05 | 23/9/14 | 3/12 | 30 | 19 min |
| | γ20 · L2 · α0.05 (code default) | 9/23/6 | 1/12 | 50 | 19 min |
| | γ20 · tree · α0.05 | 9/23/1 | 0/12 | 45 | 32 min |
| 1000 fixed-5 | **G_KM · tree · γ20** | 29/3/23 | 5/12 | **21** | 40 min |
| | G_KM · tree · γ40 | 29/3/35 | 5/12 | 29 | 40 min |
| | SM_A · L2 · γ40 | 30/2/30 | 4/12 | 26 | 15 min |
| | G_KM · L2 · γ20 | 29/3/62 | 2/12 | 62 | 17 min |
| | SM_A · L2 · γ20 | 30/2/112 | 1/12 | 104 | 15 min |

The full 8 + 8 + 6 rankings are in the `ranking_*.md` files. Detection time is summed over 12 streams. ARF learning
(318–325 min per group, shared by all configs) is added to it to give the per-stream `Time [s]` column.

**Decision: baseline = tree distance, α = 0.05**, with γ 40 (chunk 1000), γ 13 (chunk 3000) and γ 20 with G_KM (fixed-5).
Each is the top-ranked config of its group. Built as `results/table4/` (Table 4 layout, Time [s] column, "—" for the
paper). This replaces the 2026-12-18 choice "keep L2 in RaceP" and the 2026-12-19 choice "γ = 20 for chunk 3000".

- **Tree distance.** It ranks first in all three groups and is the only setting that recovers the paper's TP.
  With L2, chunk 1000 finds 22–25 of 32 drifts. The paper script does not forward `--distance`, so the authors most
  likely ran Table 4 with tree in another way. This is an inference, not a documented fact.
- **γ 13 at chunk 3000, out of sample.** It was fixed on 3 streams (2026-12-22, below). On the 9 streams added later,
  it scores 23/1/8 against the paper's 22/2/0 (SEA1 accounts for 1 TP and 3 FP of that).
- **Fixed-5 keeps γ 20**, the top-ranked value: γ 40 has the same TP and exact streams but 12 more FP. All baseline rows
  therefore share tree and α 0.05 but not γ. The criticism variant reuses each group's settings unchanged.
- **Remaining gaps (open).** Chunk 1000 has 13 more FP than the paper: Plane5000 10 vs 6, RBF3000 16 vs 10, +1 or +2
  on Plane1000, Random Tree20, RBF1 and Sine500, and 3 fewer on Sine1. Plane5000 has TP 0 vs 1, the only lost drift. SEA1 gets 1 TP at both chunk sizes although
  the stream has no drift ("SEA1 contains no drift", below); it is a chance hit near a nominal position. The paper reports
  no times, so Time [s] is compared only between our own configs.
- **Limit.** Settings were chosen by closeness to the paper on these same 12 streams (see the 2026-12-21 note at the
  end). The criticism comparison must use these settings unchanged and one seed per run until the multi-seed runs.

## γ = 13 for chunk 3000 (2026-12-22)

**Problem.** With γ = 20 and chunk 3000, testing starts at sample 60 000. Drifts before that cannot be detected, and
their high PRI falls into the reference window (blocks 10–19) and raises the limit. On Mixed1, Plane100 and Random Tree20
the four chunk-3000 configs therefore found at most 1 of 8 drifts, although PRI rises at the drifts in the trace.
This replaces the 2026-12-19 choice of γ = 20.

**Decision.** Add γ = 13 (13 × 3000 ≈ 40 000 samples, the same span as Fig. 4's 40 chunks of 1000), derived from the
recorded traces with `derive_grace.py`. The paper does not state the value, so this is an inference. γ = 20 stays in the sweep.

All values tried, on the three streams finished so far (TP/FN/FP summed; paper: 8/0/2):

| Config (chunk 3000) | γ=6 | γ=8 | γ=10 | γ=13 | γ=16 | γ=20 |
|---|---|---|---|---|---|---|
| tree, α 0.05 | 8/0/5 | 8/0/6 | 8/0/7 | **8/0/0** | 5/3/0 | 1/7/0 |
| tree, α 0.01 | 8/0/17 | 8/0/5 | 8/0/5 | 8/0/2 | 5/3/4 | 0/8/0 |
| L2, α 0.05 | 5/3/0 | 6/2/0 | 6/2/2 | 6/2/2 | 3/5/2 | 1/7/0 |
| L2, α 0.01 | 8/0/19 | 8/0/7 | 8/0/8 | 7/1/2 | 3/5/2 | 1/7/0 |

The value was fixed after seeing these three streams; the other nine are the check. FP is sensitive to γ.

## SEA1 contains no drift (2026-12-21)

`protree/data/river_generators.py::Sea.take` never increments `_iter_counter`, so the drift positions are never reached.
Over 100 000 samples the counter stays 0, and a decision tree trained before each nominal drift scores the same after it
(0.98 → 0.99 and 0.98 → 0.98; on Random Tree it falls from 1.00 to 0.00). The paper's 0 TP on SEA1 is what this code must
give, apart from chance hits. The generator is left unchanged to reproduce the original experiment.

## First comparison (legacy batches, commit `0f431b8`)

| Group | TP total, ours (paper) | FN | FP |
|---|---|---|---|
| RACE-P / A-PETE / 1000 / dynamic, γ = 40 | 6 (29) | 26 (3) | 8 (34) |
| RACE-P / A-PETE / 3000 / dynamic, γ = 20 | 6 (30) | 26 (2) | 4 (2) |

Full tables: `results/table4/`. Leading hypothesis for the gap: the PRI distance (L2 vs tree). Next step: `probe_tree_distance_1000_g40`.

## Colab free: stop cleanly before the runtime limit (2026-12-20)

**Decision.** The runner notebook sets one `DEADLINE = start + SESSION_HOURS` (6 h, chosen by the user to save free-tier quota; the hard cap is about 12 h) in its first cell. `run_all.py --deadline` does not start a stream unless it still fits: the estimate is the longest finished stream of that config, or 15 min if none has finished yet (chunk 3000 with the tree distance takes about 12 min). When time is up it writes `summary.json` and `status.json` and exits with code 3. The queue cell then stops, instead of starting the next config, and runs `drive.flush_and_unmount()`.

**Why.** Colab free caps a runtime at about 12 h and may end it earlier. The old `--max_minutes` budget reset for every config and returned 0, so a queue kept starting new configs until the VM was killed. That lost the stream in progress, could lose unflushed Drive writes, and left the last config without `summary.json`.

**Not covered.** Earlier, unpredictable disconnects (idle timeout, quota) still kill the runtime. Resume handles them: each finished stream is an atomic JSON, so Run all again redoes only the unfinished stream. `code_version` hashes only `protree/` and `replicate_racep.py`, so this runner change does not split result groups that are resumed across it.

## Chunk 1000 (A-PETE, dynamic): ambiguity sweep result (2026-12-21)

All 8 combinations of γ ∈ {20, 40}, distance ∈ {original (= L2, not forwarded), tree} and α ∈ {0.05, 0.01} ran on Colab at the same code_version. They are ranked against `paper_racep_apete_1000_dynamic` (TP/FN/FP 29/3/34) in `results/sweep_1000/`.

| Config | TP/FN/FP | Abs. error | Time (12 streams) |
|---|---|---|---|
| **g20 · original · α0.05** (code default) | 9/23/41 | **71** | 55 min |
| g20 · original · α0.01 | 8/24/41 | 73 | 55 min |
| g40 · original · α0.05 | 6/26/8 | 78 | 54 min |
| g40 · original · α0.01 | 6/26/5 | 79 | 55 min |
| any γ, α · tree | 0/32/0 | 92 | 72–73 min |

**Winner: g20 · original · α=0.05.** It has the lowest absolute error and is also the code default. It is now the `winner` used by the fixed-5 arm (`sweep_5pc_G_KM`, `sweep_5pc_SM_A`). No config matches any stream exactly (0/12).

- **distance=tree is rejected.** It gave 0 alarms in all 48 runs (4 configs × 12 streams) and was about 30 % slower, the opposite of the paper's many detections.
- **γ is the only knob that moves results.** γ=20 detects more (TP 9 vs 6) and has far more FP (41 vs 8, mostly rbf1 and rbf3000). The paper's FP is high too (34).
- **α barely matters** (±1 TP, FP 8 → 5 at γ=40).
- **The TP gap (best 9 vs 29) is not explained by any documented option.** It stays an open replication difference, to report as such. Candidates not tested here are library versions (river 0.27 on Colab), generator seeds and the paper's exact matching window.

Baseline for the criticism comparison: `sweep_1000_g20_original_a0.05` (closest to the paper). `repro_apete_1000_g40` (γ=40 from Fig. 4) stays as the secondary reproduction.

## Fixed 5 prototypes per class, chunk 1000 (2026-12-21)

A-PETE in this code base has no fixed-count option, so both selectors that accept `n_prototypes` ran with the chunk-1000 winner settings (γ=20, L2). Reference: `paper_racep_apete_1000_5pc`, TP/FN/FP 30/2/8.

| Config | TP/FN/FP | Abs. error | Time (12 streams) |
|---|---|---|---|
| **sweep_5pc_G_KM** | 19/13/28 | **52** | 59 min |
| sweep_5pc_SM_A | 8/24/30 | 72 | 56 min |

**Used in the table: G_KM.** The header names the selector that actually ran (G_KM), not A-PETE. It detects 19 of 32 drifts, against 9 of 32 for the best dynamic A-PETE config. This is one run per stream with one seed, so it shows that the selector matters here, not by how much in general.

## Chunk 3000 (A-PETE, dynamic): ambiguity sweep result (2026-12-21)

Only γ=20 was run: with 33 chunks, γ=40 never leaves the reference window. Reference: `paper_racep_apete_3000_dynamic`, TP/FN/FP 30/2/2.

| Config | TP/FN/FP | Abs. error | Time (12 streams) |
|---|---|---|---|
| original · α0.01 | 6/26/3 | 53 | 103 min |
| **original · α0.05** (`repro_apete_3000_g20`) | 6/26/4 | 54 | 102 min |
| tree · α0.05 | 0/32/0 | 62 | 119 min |
| tree · α0.01 | 0/32/0 | 62 | 122 min |

**Used in the table: original · α=0.05**, although α=0.01 ranks first. The two differ by one false positive, and α=0.05 is the code default and the chunk-1000 winner, so all A-PETE rows share one setting.

The single "exact stream" of every chunk-3000 config is SEA1, where the paper itself reports no detection (0/2/0). It is not evidence of a successful replication.

distance=tree is now rejected at both chunk sizes: 0 alarms in all 72 runs (6 configs × 12 streams).

**Limit of this procedure.** Settings were chosen by closeness to the paper's reported numbers on the same 12 streams. That is right for a replication, but these totals are not an unbiased estimate of detector quality. The criticism variant must therefore be compared with a baseline that uses identical settings, and must not be tuned separately on these streams.
