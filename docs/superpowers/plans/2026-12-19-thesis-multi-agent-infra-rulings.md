# Rulings and deferred minors: multi-agent infrastructure plan

Copied from the execution ledger of `2026-12-19-thesis-multi-agent-infra.md`.

## Rulings

- T2→T4: RunConfig.chunk_size is int, Group.chunk_size is str. Ruling: loaders convert header values to str — Group mirrors printed table cells — cost if wrong: trivial.
- T3→T4: plan says "environment" without location. Ruling: environment lives in provenance (provenance.environment), next to commit/python/library_versions — T4 reads provenance only — cost if wrong: small refactor.
- T4↔T6: "missing provenance" check. Ruling: required = commit + environment; library_versions required unless run has legacy: true — spec §6.4 asks for commit/environment; legacy runs predate version capture — cost if wrong: a non-legacy run without versions would be caught anyway by the not-legacy rule.
- Task 2: Ruling: added test_bad_distance_rejected, test_other_configs_load, test_params_hash_ignores_streams beyond brief; YAML accepts 'streams: all' — explicit coverage of params_hash consumed by Task 4 — none if wrong (extra tests only).
- Task 3: Ruling: result JSON keeps "distance_effective" (now the detector's real distance, e.g. "l2" for original) next to "distance_setting", and adds "config_fields" (full RunConfig) — analyst/backfill can show both setting and effect without re-loading YAML — cost if wrong: extra keys only.
- Task 3: Ruling: replicate_racep CLI gains --distance (default original) — single-stream runs need the same switch as configs — none.
- Task 4: Ruling: Group.provenance also carries grace_period, distance (from config) and legacy flag — Task 5 build_notes prints "grace <g>, distance <d>" and the legacy-versions line but Group has no such fields — cost if wrong: notes read from provenance instead of dedicated fields.
- Task 4: Ruling: added tests/_fixtures.py (synthetic run JSONs/config copies) shared by Task 4/5/6 tests; extra checks: inconsistent provenance across runs → "provenance differs"; mixed-config message lists every (config, params_hash) incl. the requested config — Review Focus asks to name both configs.
- Task 5: Ruling: time rounding is ROUND_HALF_UP on the printed decimal (258.65 → 258.7, plain float formatting gives 258.6) — plan's own example expects 258.7 — cost if wrong: last digit of a time cell.
- Task 5: Ruling: added render.compare_markdown (used by make_table for compare_<id>.md; includes exact-stream count and the group's notes); deviation note lines are "<group_id> deviation: <text>"; note in compare() carries both alarm lists after "alarms differ: " — cost if wrong: formatting only.
- Task 6: Ruling: legacy JSONs rebuilt from the two Drive summary CSVs (table4_racep_replication.csv) + one full JSON per batch for batch-constant fields, instead of downloading all 24 JSONs (~8k tokens each via connector, mostly block_timings) — CSV is written by the same old run_all.py from those JSONs; drift positions re-checked against generators; times rounded to 0.01 s, block_timings omitted (flagged block_timings_omitted, legacy_reconstruction with Drive ids) — cost if wrong: per-block timings for legacy runs unavailable locally (still on Drive).
- Task 6: Ruling: connector account verified via private folder racep_replication owner = <user account> visible to the connector.
- Task 6: Ruling: parse_kw_args moved to config.py (replicate_racep._parse_kw aliases it) — backfill_legacy.py failed as a script because it imported replicate_racep → protree; test_cli_runs_as_script_without_protree RED→GREEN — none.
- Task 7: Ruling: notebook clone cell uses subprocess(shell) for clone inside if/else (IPython '!' in an indented block is fragile), nbformat 4.4 (4.5 needs cell ids); extra cell prints status.json; decisions.md adds legacy-rebuild and first-comparison sections — cost if wrong: none.
- Task 8: Ruling: verifier and literature-reviewer also get no Bash (read-only by construction); experiment-runner may also write results/runs/<name>/ (unchanged downloaded copies) — make_table needs local run dirs; implementer model inherit, others sonnet — cost if wrong: edit frontmatter. Suite 63/64, only pre-existing test_colab_checkpoint fails. Pushed: remote == HEAD a7df311.
- Task 9a: Ruling: fixed5 configs use prototype_sel = selector name (G_KM / SM_A), not the paper's "A-PETE" header — APete has no fixed-count option (only alpha); header must say what actually ran; deviation states it — cost if wrong: header text.
- Task 9a: Ruling: fixed5 winner placeholder (grace 40, original) in the spec; only dynamic_1000/3000 configs generated now (--arms) — plan says fill after ranking — none.
- Task 9a: Ruling: is_code_default from (grace 20, distance original, alpha 0.05) via sweep.is_code_default, computed from configs in make_table (deviations can't be used: repro_3000_g20 carries an explanatory deviation although it is the default) — cost if wrong: tie-break only.
- Task 9: Ruling: compare_markdown "Exact streams" now requires equal alarms when both groups record them (test_cli_pair_writes_compare RED→GREEN) — a repeat with the same counts but different alarm positions is not a repeat — cost if wrong: stricter count.
- Task 9: Ruling: probe_tree_distance_1000_g40 not run — plan's Task 9 preamble says it is superseded by sweep_1000_g40_tree_a0.05 (same params, 12 streams); Step 1/4 commands referencing it are replaced by the repeat check + sweep — cost if wrong: none (superset).
- Task 9: Ruling: dynamic_1000 has 7 new configs, not 6 (8 minus legacy-equivalent g40_original_a0.05; no full g20 legacy batch exists) — plan miscount — cost: ~1 extra Colab hour. Queue order puts sweep_1000_g40_tree_a0.05 first (leading hypothesis). Chrome extension disconnected → Colab run handed to user (Drive mount needs user consent anyway). Final reviewer dispatched in background on code (Tasks 1–9 code) while Colab runs.
- Final: Ruling: paper groups put Time after δ/λ/α — spec §6.2 speaks only of our groups (no params); plan fixed TP FN FP [δ λ α] Time — cost if wrong: column order in ADWIN/PH groups.
- Final: Ruling: compare files are markdown TP/FN/FP, not the four-header layout — they are diagnostic; the table itself is table4.tex/_wide.csv — cost: none.
- Final: Ruling: notebook clones the branch by name — fine until merge; update the URL when merging — cost: notebook edit after merge.
- Final: Ruling: science gap (TP 6 vs 29/30) is the experiment's question, not a harness defect — Task 9 sweep addresses it.
- Task 9: Ruling: user ran CONFIG=repro_apete_1000_g40 (12 streams, commit acf4d4b) instead of repeat (2 streams) — used as a full 12-stream repeatability check vs the legacy batch (0f431b8); repeat_apete_1000_g40 no longer needed. Added summary.json + import_summary.py (test_summary_written_and_importable RED→GREEN) so groups are read via connector at ~4 KB instead of ~100k tokens — cost: per-block timings only on Drive.
- Task 9: Ruling: chunk-3000 table row keeps alpha 0.05 although 0.01 ranks first by 1 FP — one shared setting for all A-PETE rows — cost if wrong: 1 FP in one row.

## Deferred minors

- Final: minor (deferred): registry row lost if session dies between JSON write and append_run (re-append on skip).
- Final: minor (deferred): run_all should warn when a YAML is edited without rename (now redone via config_hash, but silently).
- Final: minor (deferred): table4.tex not pdflatex-safe (γ in deviation text; $^~{}\ unescaped) — fine with XeLaTeX/LuaLaTeX.
- Final: minor (deferred): table4_wide.csv paper strings (.030) display as 0.03 in Excel/Sheets.
- Final: minor (deferred): legacy hint lacks --legacy/--out; stray status.json reported as legacy.
- Final: minor (deferred): backfill does not check n_trees/measure/strategy; duplicate legacy streams overwrite.
- Final: minor (deferred): spec §8 Plane1000 cell marking only in decisions.md, not in table notes.
- Final: minor (deferred): uncommitted_changes_in_protree not enforced (code_version now flags ";uncommitted").
- Final: minor (deferred): role: criticism config would run plain RACE-P — add guard when the variant plan starts.
- Final: minor (deferred): ranking denominator ignores --streams; unknown --rank-against checked after writing files.
- Final: minor (deferred): spec §5.3 lists seed but RunConfig has none (RANDOM_SEED fixed 42); adding it later changes every hash.
