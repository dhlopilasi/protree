# Legacy Colab batches (before YAML configs)

> Backfilled runs predate version recording; Colab installed the newest river then, so treat them as invalid too (see `docs/decisions.md`, "River version").

Environment: Google Colab, Python 3.13.18, commit `0f431b8`. Originals stay on Drive:
`MyDrive/racep_replication/{chunk1000_grace40,chunk3000_grace20}/runs/*.json`.

`results/runs/repro_apete_{1000_g40,3000_g20}/` were rebuilt from:

- `chunk1000_grace40.csv`, `chunk3000_grace20.csv`: the summary CSVs that the old `run_all.py` wrote
  from those JSONs (copied from Drive unchanged, except the UTF-8 BOM).
- Fields that are the same for the whole batch (explainer `APete`, `alpha=0.05`, Python, command):
  read from one full JSON per batch (`dynamic_1000__mixed1.json`, `dynamic_3000__mixed1.json`).

`rebuild_legacy.py <dir with the two CSVs>` writes legacy-format JSONs, then
`experiments/backfill_legacy.py` adds config identity. Differences from the originals:

- Times are rounded to 0.01 s, as in the CSV.
- Per-block timings are not copied (`block_timings_omitted: true`).

Reading 24 full JSONs through the Drive connector would cost far more than the table needs.
New runs (`run_all.py --config ...`) keep everything.
