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
