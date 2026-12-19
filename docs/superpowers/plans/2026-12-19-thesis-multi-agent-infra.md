# Thesis multi-agent infrastructure Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the shared state, the config-driven Colab runner, the paper-format results tables, and the Claude Code agents so that every RACE-P number is traceable and compared against the paper's Table 4 automatically.

**Architecture:** Plain Python scripts in `experiments/` (no package), driven by YAML configs. Runs execute on Google Colab and write JSON + `status.json` + `registry.csv` to Drive. A local analyst step (`make_table.py`) turns run JSONs plus `docs/reference/paper_table4.csv` into LaTeX, wide CSV and comparison tables with the paper's layout. Agents and the `/thesis-cycle` skill live in `.claude/`.

**Tech Stack:** Python 3.13 (Colab), river, protree (fork `dhlopilasi/protree`, branch `racep-replication-harness`), PyYAML, stdlib `unittest` (pytest is not installed locally; existing tests use `unittest`).

**Spec:** `docs/superpowers/specs/2026-12-19-thesis-multi-agent-design.md`

**Out of scope (separate plan):** the RACE-P + criticism variant itself. This plan only makes a `criticism` role slot in configs and tables.

## Global Constraints

- Experimental environment is **Google Colab**; every rendered table's notes state it, with Python version, library versions, commit, grace period, and the `np.in1d` → `np.isin` fix.
- Paper values are copied **verbatim as strings** from spec Appendix A (`.030`, `3.0`, `.999`, `.3`); never reformatted.
- Stream order and display names are exactly spec §6.1 (Mixed$_1$ … STAGGER$_1$).
- Group header labels are exactly `Algorithm`, `Prototype sel.`, `Chunk size`, `No. prototypes`; column labels `Data stream`, `TP`, `FN`, `FP`, `δ`, `λ`, `α`, `Time [s]†`.
- Paper groups show `—` in `Time [s]†` (spec §6.2); every group carries that column so columns stay aligned.
- Group order (spec §6.0/§6.1): for each paper RACE-P group in paper order → that paper group, its reproduced group, its criticism group; then ADWIN, then Page-Hinkley.
- No local test may run an ARF/A-PETE stream (local CPU overheats); heavy runs only on Colab.
- Commit to `racep-replication-harness` on remote `fork` only (`jkarolczak/protree` is read-only). Commit by path; never `git add -A` (the working tree has unrelated untracked files).
- Commit messages end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- CSV outputs are written `utf-8-sig` (opens correctly in Excel/Sheets with `—` and `†`).

## Review Focus

- Run JSONs from two configs dropped in one runs folder → `make_table` must refuse and name both configs (Task 4, `test_mixed_config_hash_rejected`).
- A group cut short by a Colab timeout (e.g. 7 of 12 streams) → refuse and list the missing streams, never render a short table (Task 4, `test_missing_stream_rejected`).
- Paper parameter strings losing their form (`.030` → `0.03`) when loaded or rendered (Task 1 `test_param_strings_verbatim`, Task 5 `test_latex_keeps_param_strings`).
- Re-running `run_all.py` after an interruption → finished streams skipped, no duplicate registry rows (Task 3, `test_resume_skips_and_no_duplicate_registry`).
- Legacy run JSONs (made before configs existed) fed straight to `make_table` → clear error pointing to `backfill_legacy.py` (Task 4, `test_legacy_json_error_mentions_backfill`).

---

### Task 1: Stream catalog and paper reference table

**Files:**
- Create: `experiments/streams.py`
- Create: `docs/reference/paper_table4.csv`
- Test: `tests/test_streams_reference.py`

**Interfaces:**
- Produces: `STREAMS: list[str]` (12 codes in paper order), `DISPLAY_LATEX: dict[str, str]`, `DISPLAY_PLAIN: dict[str, str]` (e.g. `"Plane_100"` → use `"Plane100"`), `N_DRIFTS: dict[str, int]`.
- Produces: `paper_table4.csv` columns `group_id,algorithm,prototype_sel,chunk_size,n_prototypes,stream,TP,FN,FP,delta,lambda,alpha` (60 rows = 12 streams × 5 groups; empty string where a parameter does not apply). Group ids: `paper_racep_apete_1000_dynamic`, `paper_racep_apete_3000_dynamic`, `paper_racep_apete_1000_5pc`, `paper_adwin_1000`, `paper_page_hinkley_1000`. Header-row values per group exactly as the paper: e.g. ADWIN → `ADWIN,n/a,1000,n/a`; 5 per class → `RACE-P,A-PETE,1000,5 per class`.

- [ ] **Step 1: Write the failing tests** (add `experiments/` to `sys.path` at the top of the test file)

```python
def test_stream_order(self):
    self.assertEqual(STREAMS, ["mixed1","plane100","plane1000","plane5000","random_tree20",
        "random_tree500","rbf1","rbf3000","sea1","sine1","sine500","stagger1"])
def test_n_drifts_match_generators(self):
    from protree.data.named_stream import NamedStreamGeneratorFactory
    for s in STREAMS:
        self.assertEqual(N_DRIFTS[s], len(NamedStreamGeneratorFactory.create(name=s).drift_position))
def test_reference_shape_and_spot_values(self):
    rows = list(csv.DictReader(open(REF, encoding="utf-8")))
    self.assertEqual(len(rows), 60)
    get = lambda g, s: next(r for r in rows if r["group_id"] == g and r["stream"] == s)
    self.assertEqual([get("paper_racep_apete_1000_dynamic","mixed1")[k] for k in ("TP","FN","FP")], ["1","0","1"])
    self.assertEqual(get("paper_racep_apete_1000_dynamic","rbf3000")["FP"], "10")
    self.assertEqual([get("paper_racep_apete_3000_dynamic","plane5000")[k] for k in ("TP","FN","FP")], ["2","0","0"])
    self.assertEqual(get("paper_page_hinkley_1000","plane1000")["TP"], "4")   # paper inconsistency kept as printed
def test_param_strings_verbatim(self):
    r = get("paper_page_hinkley_1000","mixed1")
    self.assertEqual((r["delta"], r["lambda"], r["alpha"]), (".005", "3.0", ".999"))
    self.assertEqual(get("paper_adwin_1000","mixed1")["delta"], ".030")
```

- [ ] **Step 2: Run to verify failure** — `python3 -m unittest tests.test_streams_reference -v` → FAIL (`ModuleNotFoundError: streams`).
- [ ] **Step 3: Create `experiments/streams.py` and `docs/reference/paper_table4.csv`** — CSV values typed from spec Appendix A only; `N_DRIFTS` = 1,4,3,2,3,3,3,2,2,4,3,2 in `STREAMS` order.
- [ ] **Step 4: Run to verify pass** — same command → all PASS.
- [ ] **Step 5: Commit** — `git add -- experiments/streams.py docs/reference/paper_table4.csv tests/test_streams_reference.py` then commit "Add stream catalog and paper Table 4 reference".

---

### Task 2: Run configs

**Files:**
- Create: `experiments/config.py`
- Create: `experiments/configs/repro_apete_1000_g40.yaml`, `experiments/configs/repro_apete_3000_g20.yaml`, `experiments/configs/probe_tree_distance_1000_g40.yaml`, `experiments/configs/repeat_apete_1000_g40.yaml`
- Test: `tests/test_config.py`

**Interfaces:**
- Consumes: `STREAMS` (Task 1).
- Produces: `@dataclass(frozen=True) RunConfig(name: str, role: str, pairs_with: str, algorithm: str, prototype_sel: str, chunk_size: int, n_prototypes: str, explainer: str, kw_args: str, grace_period: int, distance: str, n_trees: int, measure: str, strategy: str, streams: tuple[str, ...], deviations: tuple[str, ...])`; `load_config(path: str | Path) -> RunConfig`; `config_hash(cfg: RunConfig) -> str` (first 12 hex of sha256 over canonical JSON of every field except `name` and `deviations`).
- Allowed values: `role ∈ {"reproduced","criticism"}`; `distance ∈ {"original","l2","tree"}` (`original` = the paper script's behaviour: not forwarded to `RaceP`); `streams` defaults to all `STREAMS`.

Config contents:
- `repro_apete_1000_g40`: role reproduced, pairs_with `paper_racep_apete_1000_dynamic`, RACE-P / A-PETE / 1000 / dynamic, explainer `APete`, kw_args `alpha=0.05`, grace 40, distance original, n_trees 100, measure `prototype_reassignment_impact`, strategy `total`, deviations: `["grace_period=40 from Fig. 4 (code default is 20)"]`.
- `repro_apete_3000_g20`: same but chunk 3000, pairs_with `paper_racep_apete_3000_dynamic`, grace 20, deviations: `["grace_period=20: with 33 chunks γ=40 cannot detect; paper value for chunk 3000 unknown"]`.
- `probe_tree_distance_1000_g40`: as `repro_apete_1000_g40` but distance `tree`, streams `[mixed1, plane100]`, deviations add `"distance=tree passed to RaceP (hypothesis test)"`.
- `repeat_apete_1000_g40`: identical fields to `repro_apete_1000_g40` except name and streams `[mixed1, plane100]` (same hash by construction).

- [ ] **Step 1: Write the failing tests**

```python
def test_load_repro_config(self):
    c = load_config(CFG / "repro_apete_1000_g40.yaml")
    self.assertEqual((c.role, c.chunk_size, c.grace_period, c.distance), ("reproduced", 1000, 40, "original"))
    self.assertEqual(c.streams, tuple(STREAMS))
def test_unknown_stream_rejected(self):   # write temp yaml with streams: [mixed2]
    with self.assertRaisesRegex(ValueError, "mixed2"): load_config(tmp)
def test_bad_role_rejected(self):          # role: baseline
    with self.assertRaisesRegex(ValueError, "role"): load_config(tmp)
def test_hash_ignores_name_and_deviations(self):
    a = load_config(CFG / "repro_apete_1000_g40.yaml"); r = load_config(CFG / "repeat_apete_1000_g40.yaml")
    self.assertNotEqual(config_hash(a), config_hash(dataclasses.replace(a, grace_period=20)))
    self.assertEqual(config_hash(a), config_hash(dataclasses.replace(a, name="x", deviations=())))
    self.assertEqual(config_hash(dataclasses.replace(a, streams=r.streams)), config_hash(r))
```

Note: `streams` is part of the hash; the repeat check compares per-stream results, so Task 4 compares groups by hash of the config **with streams normalised** — use `config_hash(dataclasses.replace(cfg, streams=()))` there and name it `params_hash`.

- [ ] **Step 2: Run to verify failure** — `python3 -m unittest tests.test_config -v` → FAIL.
- [ ] **Step 3: Implement `experiments/config.py` and the four YAML files.** Also add `params_hash(cfg) -> str` = `config_hash` with `streams=()`.
- [ ] **Step 4: Run to verify pass.**
- [ ] **Step 5: Commit** "Add YAML run configs and loader".

---

### Task 3: Config-driven runner with status.json and registry

**Files:**
- Create: `experiments/registry.py`
- Modify: `experiments/replicate_racep.py`
- Modify: `experiments/run_all.py`
- Test: `tests/test_registry.py`, `tests/test_runner.py`

**Interfaces:**
- Consumes: `RunConfig`, `load_config`, `config_hash`, `params_hash` (Task 2).
- Produces (`registry.py`): `REGISTRY_FIELDS = ["run_id","config","config_hash","params_hash","commit","environment","library_versions","stream","results_path","status"]`; `append_run(path: Path, row: dict) -> bool` (creates header; returns False and writes nothing if `run_id` exists); `read_registry(path: Path) -> list[dict]`; `merge_registry(src: Path, dst: Path) -> int` (rows added).
- Produces (`replicate_racep.py`): `build_detector(model, explainer_name: str, kw: dict, measure: str, strategy: str, grace_period: int, distance: str) -> RaceP` — `distance == "original"` omits the argument; otherwise passes it. `run_experiment(...)` gains `distance: str = "original"` and uses `build_detector`. Result dict gains `"distance_setting"` (replaces the hard-coded `distance_effective` text) and `provenance.library_versions: dict[str,str]` for `numpy, pandas, river, scikit-learn` via `importlib.metadata.version`, plus `"environment": "Google Colab"` when `/content` exists else `"local"`.
- Produces (`run_all.py`): `main(argv: list[str] | None = None) -> int`; CLI `--config PATH --out ROOT [--max_minutes M]`. Writes `ROOT/<cfg.name>/runs/<cfg.name>__<stream>.json` (run_id = `<cfg.name>__<stream>`), each JSON adding `config, config_hash, params_hash, role, pairs_with, run_id`; `ROOT/<cfg.name>/status.json` = `{"config", "done": [...], "remaining": [...], "current": str|None, "updated_at": ISO}` rewritten before and after each stream; appends to `ROOT/registry.csv`. Remove the CSV-table building from `run_all.py` (the analyst owns tables). Print with `flush=True`.

- [ ] **Step 1: Write the failing tests**

```python
# test_registry.py
def test_append_creates_header_and_rejects_duplicate(self):
    self.assertTrue(append_run(p, row("a"))); self.assertFalse(append_run(p, row("a")))
    self.assertEqual([r["run_id"] for r in read_registry(p)], ["a"])
def test_merge_adds_only_new(self):
    append_run(src, row("a")); append_run(src, row("b")); append_run(dst, row("a"))
    self.assertEqual(merge_registry(src, dst), 1)
# test_runner.py  (monkeypatch run_all.run_experiment with a fake returning TP/FN/FP/time/alarms/provenance)
def test_build_detector_distance(self):
    self.assertEqual(build_detector(m, "APete", {}, "prototype_reassignment_impact", "total", 40, "original").distance, "l2")
    self.assertEqual(build_detector(m, "APete", {}, "prototype_reassignment_impact", "total", 40, "tree").distance, "tree")
    self.assertEqual(build_detector(m, "APete", {}, "prototype_reassignment_impact", "total", 40, "tree").grace_period, 40)
def test_run_writes_json_status_registry(self):
    main(["--config", str(probe_cfg), "--out", str(tmp)])
    j = json.load(open(tmp/"probe_tree_distance_1000_g40/runs/probe_tree_distance_1000_g40__mixed1.json"))
    self.assertEqual((j["role"], j["pairs_with"]), ("reproduced", "paper_racep_apete_1000_dynamic"))
    s = json.load(open(tmp/"probe_tree_distance_1000_g40/status.json"))
    self.assertEqual((s["done"], s["remaining"], s["current"]), (["mixed1","plane100"], [], None))
    self.assertEqual(len(read_registry(tmp/"registry.csv")), 2)
def test_resume_skips_and_no_duplicate_registry(self):
    main([...]); calls.clear(); main([...])
    self.assertEqual(calls, []); self.assertEqual(len(read_registry(tmp/"registry.csv")), 2)
```

`m` = `river.forest.ARFClassifier(n_models=2, seed=1)` (construction only; no learning).

- [ ] **Step 2: Run to verify failure** — `python3 -m unittest tests.test_registry tests.test_runner -v` → FAIL.
- [ ] **Step 3: Implement `registry.py`, then the `replicate_racep.py` and `run_all.py` changes.**
- [ ] **Step 4: Run to verify pass.**
- [ ] **Step 5: Commit** "Config-driven runner with status.json and run registry".

---

### Task 4: Table model, loading and validation

**Files:**
- Create: `experiments/tables.py`
- Test: `tests/test_tables.py`

**Interfaces:**
- Consumes: `STREAMS`, `N_DRIFTS`, `DISPLAY_LATEX` (Task 1); run JSON fields (Task 3).
- Produces:
  - `@dataclass Cell(tp: int, fn: int, fp: int, time_s: float | None, params: dict[str, str], alarms: tuple[int, ...] | None)`
  - `@dataclass Group(group_id: str, role: str, algorithm: str, prototype_sel: str, chunk_size: str, n_prototypes: str, param_names: list[str], cells: dict[str, Cell], pairs_with: str | None, provenance: dict, deviations: list[str])` — `role ∈ {"paper","reproduced","criticism"}`; `param_names` is `[]`, `["delta"]` or `["delta","lambda","alpha"]`.
  - `load_paper_groups(csv_path: Path) -> list[Group]` (paper order).
  - `load_run_group(runs_dir: Path, config_path: Path) -> Group` — header values from the config; `provenance` = commit, environment, python, library_versions (must be identical across runs, else error).
  - `order_groups(paper: list[Group], ours: list[Group]) -> list[Group]` — Global Constraints order.
  - `validate(groups: list[Group]) -> None` raising `TableValidationError(problems: list[str])`.
- Validation messages (exact substrings tested): `"missing streams: "`, `"TP+FN != drifts"`, `"mixed configs: "`, `"missing provenance: "`, `"unknown pairs_with: "`, `"run backfill_legacy.py"`.

- [ ] **Step 1: Write the failing tests** (build run JSONs in a temp dir with a helper; no ARF)

```python
def test_order(self):
    ids = [g.group_id for g in order_groups(paper, [crit_1000, repro_3000, repro_1000])]
    self.assertEqual(ids, ["paper_racep_apete_1000_dynamic", "repro_apete_1000_g40", "crit_1000",
        "paper_racep_apete_3000_dynamic", "repro_apete_3000_g20", "paper_racep_apete_1000_5pc",
        "paper_adwin_1000", "paper_page_hinkley_1000"])
def test_missing_stream_rejected(self):      # runs dir with 7 streams
    with self.assertRaises(TableValidationError) as e: validate([...])
    self.assertIn("missing streams: plane5000", str(e.exception))
def test_tp_fn_checked_for_ours_not_paper(self):
    validate(paper)   # Plane1000 Page-Hinkley TP=4 passes
    with self.assertRaisesRegex(TableValidationError, "TP\\+FN != drifts"): validate([bad_ours])
def test_mixed_config_hash_rejected(self):  # two JSONs with different params_hash in one dir
    with self.assertRaisesRegex(TableValidationError, "mixed configs: "): load_run_group(d, cfg)
def test_missing_provenance_rejected(self):
    with self.assertRaisesRegex(TableValidationError, "missing provenance: "): load_run_group(d_nocommit, cfg)
def test_legacy_json_error_mentions_backfill(self):  # JSON without "config_hash"
    with self.assertRaisesRegex(TableValidationError, "run backfill_legacy.py"): load_run_group(d_legacy, cfg)
def test_paper_time_is_none(self):
    self.assertIsNone(paper[0].cells["mixed1"].time_s)
```

- [ ] **Step 2: Run to verify failure** — `python3 -m unittest tests.test_tables -v` → FAIL.
- [ ] **Step 3: Implement `experiments/tables.py`.** Time comes from `time_total_s`; alarms from `alarms`.
- [ ] **Step 4: Run to verify pass.**
- [ ] **Step 5: Commit** "Results table model with paper-order validation".

---

### Task 5: Renderers and `make_table.py`

**Files:**
- Create: `experiments/render.py`
- Create: `experiments/make_table.py`
- Test: `tests/test_render.py`

**Interfaces:**
- Consumes: `Group`, `Cell`, `load_paper_groups`, `load_run_group`, `order_groups`, `validate` (Task 4).
- Produces:
  - `HEADER_LABELS = ["Algorithm", "Prototype sel.", "Chunk size", "No. prototypes"]`
  - `to_latex(groups: list[Group]) -> str` — booktabs `tabular`; four header rows, `\cmidrule` under each group, column row, 12 data rows with `DISPLAY_LATEX`, then a notes paragraph from `build_notes`.
  - `to_wide_csv(groups: list[Group], path: Path) -> None` — rows 1–4 = header rows (label in col 1, group value in each group's first column), row 5 = column labels, rows 6–17 = data (plain names), then a blank row and the notes, `utf-8-sig`.
  - `compare(ours: Group, ref: Group) -> list[dict]` — per stream `{"stream", "TP": "1 (1)", "FN": ..., "FP": "3 (1)*", "mismatch": bool, "note": str}` (`*` marks a differing value), plus a `"Total"` row; `note` is `"alarms differ"` when both groups have `alarms` and they differ, else `""`.
  - `build_notes(groups: list[Group]) -> list[str]` — first line `"† Time [s]: total wall-clock time per stream (ARF learning + prototype selection + detection); — = not reported in the paper."`; then one line per non-paper group: `"<group_id>: Google Colab, Python <v>, numpy <v>, pandas <v>, river <v>, scikit-learn <v>, commit <short>, grace <g>, distance <d>; np.in1d→np.isin compatibility fix."` followed by each deviation.
  - CLI `make_table.py --reference docs/reference/paper_table4.csv --group RUNS_DIR CONFIG [--group ...] --out DIR` writes `table4.tex`, `table4_wide.csv`, and for each non-paper group `compare_<group_id>.md` against its `pairs_with` group (criticism groups compare against the reproduced group with the same `pairs_with`; reproduced groups against the paper). Exit code 1 and print every problem on `TableValidationError`.
- Formatting: integers as-is; `time_s` with one decimal; paper `Time [s]†` cell `—`; paper params verbatim.

- [ ] **Step 1: Write the failing tests**

```python
def test_latex_header_rows(self):
    tex = to_latex(order_groups(paper, [repro]))
    for label in HEADER_LABELS: self.assertIn(label, tex)
    self.assertIn("Time [s]$^\\dagger$", tex)
def test_latex_first_row(self):
    line = next(l for l in to_latex(order_groups(paper, [repro])).splitlines() if l.startswith("Mixed$_1$"))
    self.assertTrue(line.startswith("Mixed$_1$ & 1 & 0 & 1 & — & 1 & 0 & 3 & 258.7"))
def test_latex_keeps_param_strings(self):
    self.assertIn(".030", to_latex(paper)); self.assertIn("3.0", to_latex(paper))
def test_wide_csv_layout(self):
    to_wide_csv(groups, p); raw = p.read_bytes(); self.assertTrue(raw.startswith(b"\xef\xbb\xbf"))
    rows = list(csv.reader(open(p, encoding="utf-8-sig")))
    self.assertEqual([r[0] for r in rows[:5]], HEADER_LABELS + ["Data stream"])
    self.assertEqual(rows[5][0], "Mixed1")
def test_compare_marks_mismatch_and_totals(self):
    rows = compare(repro, paper_1000)
    self.assertEqual(rows[0]["FP"], "3 (1)*"); self.assertTrue(rows[0]["mismatch"])
    self.assertEqual(rows[-1]["stream"], "Total")
def test_compare_alarms_differ(self):
    self.assertIn("alarms differ", rows_for_repeat_with_different_alarms[0]["note"])
def test_notes_mention_colab_and_fix(self):
    n = "\n".join(build_notes([repro])); self.assertIn("Google Colab", n); self.assertIn("np.in1d→np.isin", n)
def test_cli_exit_code_on_invalid(self):
    self.assertEqual(make_table.main([... incomplete runs dir ...]), 1)
```

- [ ] **Step 2: Run to verify failure** — `python3 -m unittest tests.test_render -v` → FAIL.
- [ ] **Step 3: Implement `render.py` and `make_table.py`.**
- [ ] **Step 4: Run to verify pass**, then `python3 -m unittest discover -s tests -p "test_*.py" -v` → all PASS (existing `test_numpy_compat` included).
- [ ] **Step 5: Commit** "Paper-format LaTeX/CSV tables and comparison".

---

### Task 6: Backfill the two existing Colab batches and produce the first table

**Files:**
- Create: `experiments/backfill_legacy.py`
- Create: `results/runs/repro_apete_1000_g40/*.json`, `results/runs/repro_apete_3000_g20/*.json` (backfilled copies)
- Create: `results/table4/` outputs
- Test: `tests/test_backfill.py`

**Interfaces:**
- Consumes: `load_config`, `config_hash`, `params_hash` (Task 2); `make_table.main` (Task 5).
- Produces: `backfill(legacy_dir: Path, config_path: Path, out_dir: Path) -> int` (files written). Each copy gains `config, config_hash, params_hash, role, pairs_with, run_id, "legacy": true`; `provenance.library_versions = {}` and `environment = "Google Colab"` if absent. Raises `ValueError` naming the field when the JSON's `block_size`, `racep_grace_period`, `explainer` or `explainer_kwargs` disagree with the config. Never modifies `legacy_dir`.
- Missing library versions are allowed only for `legacy: true` runs; `build_notes` then prints `"library versions not recorded (legacy run)"`. (Add this branch and its test to Task 5's `build_notes` while doing this task.)

- [ ] **Step 1: Write the failing tests** — `test_backfill_adds_fields`, `test_backfill_rejects_grace_mismatch` (`assertRaisesRegex(ValueError, "racep_grace_period")`), `test_backfill_leaves_source_untouched` (compare source bytes before/after), `test_notes_legacy_versions`.
- [ ] **Step 2: Run to verify failure.**
- [ ] **Step 3: Implement `backfill_legacy.py`.**
- [ ] **Step 4: Run to verify pass.**
- [ ] **Step 5: Fetch the legacy JSONs** from Drive `MyDrive/racep_replication/chunk1000_grace40/runs/` and `chunk3000_grace20/runs/` with the Google Drive connector (`search_files`, then `download_file_content`) into the scratchpad; confirm the connector account is `bachtruongtanphat@gmail.com` first — if it is another account, stop and ask the user.
- [ ] **Step 6: Backfill and render**

```bash
python3 experiments/backfill_legacy.py --legacy <scratch>/chunk1000_grace40/runs --config experiments/configs/repro_apete_1000_g40.yaml --out results/runs/repro_apete_1000_g40
python3 experiments/backfill_legacy.py --legacy <scratch>/chunk3000_grace20/runs --config experiments/configs/repro_apete_3000_g20.yaml --out results/runs/repro_apete_3000_g20
python3 experiments/make_table.py --reference docs/reference/paper_table4.csv \
  --group results/runs/repro_apete_1000_g40 experiments/configs/repro_apete_1000_g40.yaml \
  --group results/runs/repro_apete_3000_g20 experiments/configs/repro_apete_3000_g20.yaml --out results/table4
```

Expected: exit 0; `compare_repro_apete_1000_g40.md` Total row TP `6 (29)`; `compare_repro_apete_3000_g20.md` Total row TP `6 (30)`; Mixed1 row in the 1000 comparison `1 (1) | 0 (0) | 3 (1)*`.
- [ ] **Step 7: Commit** the script, test, backfilled runs and `results/table4/`.

---

### Task 7: Decision log and fixed Colab runner notebook

**Files:**
- Create: `docs/decisions.md`
- Create: `notebooks/colab_runner.ipynb`
- Test: `tests/test_colab_runner_notebook.py`

**Interfaces:**
- Consumes: `run_all.py` CLI (Task 3).
- Produces: a notebook whose first code cell is exactly `CONFIG = "repro_apete_1000_g40"  # file name in experiments/configs/, without .yaml` and whose cells, in order: mount Drive; `git clone -b racep-replication-harness https://github.com/dhlopilasi/protree.git /content/protree` (or `git pull` if present); `pip install -q -e . imbalanced-learn tqdm icecream pyyaml`; `!python -u experiments/run_all.py --config experiments/configs/{CONFIG}.yaml --out /content/drive/MyDrive/racep_replication --max_minutes 200` (no `tail`, so progress streams).
- `docs/decisions.md` entries (date, decision, reason, evidence): grace 40 for chunk 1000 (Fig. 4; Mixed1 TP 0→1); grace 20 for chunk 3000 (33 chunks); `np.isin` fix (current numpy removed `in1d`); original script does not forward `--distance` (so reproduced runs use L2 unless configured); paper Plane$_{1000}$ inconsistency kept as printed; environment is Google Colab.

- [ ] **Step 1: Write the failing test** — notebook is valid JSON (`nbformat` not required: `json.load`), first code cell source starts with `CONFIG = "`, some cell contains `python -u experiments/run_all.py --config`, no cell contains `| tail`.
- [ ] **Step 2: Run to verify failure.**
- [ ] **Step 3: Write the notebook JSON and `docs/decisions.md`.**
- [ ] **Step 4: Run to verify pass.**
- [ ] **Step 5: Commit** "Decision log and fixed Colab runner notebook".

---

### Task 8: Agents and the `/thesis-cycle` skill

**Files:**
- Create: `.claude/agents/literature-reviewer.md`, `.claude/agents/experiment-runner.md`, `.claude/agents/results-analyst.md`, `.claude/agents/implementer.md`, `.claude/agents/verifier.md`
- Create: `.claude/skills/thesis-cycle/SKILL.md`
- Test: `tests/test_agents.py`

**Interfaces:**
- Consumes: every script and path above (agents reference them by path).
- Produces: each agent file has YAML frontmatter `name` (= file stem), `description` (when to use it), `tools` (comma list), `model`; body = role, inputs, outputs, and the "must not" list from spec §5.1.
  - `literature-reviewer`: tools `Read, Grep, Glob, WebFetch, WebSearch`; writes nothing itself — returns notes for the orchestrator to save under `docs/literature/` (it has no Write).
  - `experiment-runner`: `Read, Grep, Glob, Write, Bash` + Drive read tools `mcp__claude_ai_Google_Drive__search_files, mcp__claude_ai_Google_Drive__download_file_content, mcp__claude_ai_Google_Drive__read_file_content`; body restricts writes to `experiments/configs/` and `experiments/registry.csv` and forbids changing algorithm code.
  - `results-analyst`: `Read, Grep, Glob, Bash, Write`; body: only runs `make_table.py`/`backfill_legacy.py`, writes only under `results/`, never edits `docs/reference/`.
  - `implementer`: `Read, Grep, Glob, Edit, Write, Bash`; body: TDD via `superpowers:test-driven-development`; never runs full streams locally.
  - `verifier`: `Read, Grep, Glob`; body: for each number in a draft, cite the `run_id` and registry row or flag it.
  - `SKILL.md` frontmatter `name: thesis-cycle`, `description`; body = the loop question → literature → hypothesis → config → Colab run (notebook `CONFIG`) → `status.json` via Drive → backfill/make_table → `docs/decisions.md`, with the four human gates of spec §5.4 and the rule "only the main session writes `docs/decisions.md`".

- [ ] **Step 1: Write the failing test** — parse frontmatter of each agent: `name == stem`; `tools` present; `"Write" not in tools and "Edit" not in tools` for `verifier` and `literature-reviewer`; `"Edit" not in tools` for `experiment-runner` and `results-analyst`; skill file has `name: thesis-cycle` and mentions `docs/decisions.md`, `status.json`, `make_table.py`.
- [ ] **Step 2: Run to verify failure.**
- [ ] **Step 3: Write the six files.**
- [ ] **Step 4: Run to verify pass**, then full suite `python3 -m unittest discover -s tests -p "test_*.py" -v` → all PASS.
- [ ] **Step 5: Commit and push** — commit by path, then `git push fork racep-replication-harness`; verify `git ls-remote --heads fork racep-replication-harness` equals `git rev-parse HEAD`.

---

### Task 9a: Ambiguity sweep tooling (spec §7b)

**Files:**
- Create: `experiments/sweep.py`, `experiments/sweeps/table4_ambiguity.yaml`
- Create: generated `experiments/configs/sweep_*.yaml`
- Modify: `experiments/render.py` (add `match_score`), `experiments/make_table.py` (add `--rank-against`)
- Test: `tests/test_sweep.py`

**Interfaces:**
- Consumes: `RunConfig`, `load_config` (Task 2); `compare`, `Group` (Tasks 4–5).
- Produces: `expand(spec_path: Path) -> list[RunConfig]` and CLI `sweep.py expand SPEC --out experiments/configs` (writes one YAML per combination, name `sweep_<chunk>_g<grace>_<distance>_a<alpha>` or `sweep_5pc_<selector>`; deviations list each non-code-default choice with its source). Spec file: `base` (the repro_apete_1000 fields) + `arms`:
  - `dynamic_1000`: grace {20, 40} × distance {original, tree} × alpha {0.05, 0.01}, pairs_with `paper_racep_apete_1000_dynamic` (8 configs).
  - `dynamic_3000`: grace {20} × distance {original, tree} × alpha {0.05, 0.01}, chunk 3000, pairs_with `paper_racep_apete_3000_dynamic` (4 configs).
  - `fixed5_1000`: explainer {G_KM, SM_A} with `n_prototypes=5`, grace/distance = the dynamic_1000 winner (filled in after that arm is ranked), pairs_with `paper_racep_apete_1000_5pc` (2 configs).
- Produces: `match_score(ours: Group, ref: Group) -> dict` = `{"exact_streams": int, "exact_cells": int, "abs_error": int}` over TP/FN/FP; ranking key `(-exact_streams, abs_error, not is_code_default)`.
- `make_table.py --rank-against PAPER_GROUP_ID --group ...` writes `ranking_<PAPER_GROUP_ID>.md`: one row per config with the three scores and its deviations, best first.
- The existing legacy batch equals `sweep_1000_g40_original_a0.05` (same `params_hash`) and `sweep_3000_g20_original_a0.05`; backfill reuses them — those two are not rerun.

- [ ] **Step 1: Write the failing tests** — `test_expand_counts` (8/4/2), `test_names_and_hash_unique`, `test_legacy_equivalence` (`params_hash` of `sweep_1000_g40_original_a0.05` == `repro_apete_1000_g40`), `test_match_score` (Mixed1 ours 1/0/3 vs paper 1/0/1 → exact_streams 0, exact_cells 2, abs_error 2), `test_ranking_order_and_tiebreak`.
- [ ] **Step 2: Run to verify failure.**
- [ ] **Step 3: Implement; generate the dynamic_1000 and dynamic_3000 configs.**
- [ ] **Step 4: Run to verify pass.**
- [ ] **Step 5: Commit and push.**

### Task 9: Repeatability, distance hypothesis and ambiguity sweep on Colab

Order matters: **repeatability first**. If `repeat_apete_1000_g40` differs from `repro_apete_1000_g40` (any `*` or `alarms differ`), stop the sweep, record it in `docs/decisions.md`, and report — rankings would be noise.

After repeatability holds: run the 6 new `dynamic_1000` configs (≈50 min each), rank against `paper_racep_apete_1000_dynamic`, record the winner and why; set grace/distance for `fixed5_1000` from that winner, generate and run its 2 configs, rank against `paper_racep_apete_1000_5pc`; run the 3 new `dynamic_3000` configs (≈95 min each), rank against `paper_racep_apete_3000_dynamic`. Each config: notebook `CONFIG = "<name>"`, monitor `status.json` via Drive, download into `results/runs/<name>/`, merge registry. The probe config `probe_tree_distance_1000_g40` is superseded by `sweep_1000_g40_tree_a0.05` and is not run separately.

**Files:**
- Modify: `docs/decisions.md`
- Create: `results/runs/probe_tree_distance_1000_g40/*.json`, `results/runs/repeat_apete_1000_g40/*.json`, `results/probe/` outputs

**Interfaces:**
- Consumes: notebook (Task 7), configs (Task 2), `make_table.py` (Task 5).

- [ ] **Step 1: Run on Colab** — open `notebooks/colab_runner.ipynb` under `bachtruongtanphat@gmail.com`, set `CONFIG = "probe_tree_distance_1000_g40"`, run all; then `CONFIG = "repeat_apete_1000_g40"`, run the last cell. The user approves the Drive permission prompt; the agent never clicks it.
- [ ] **Step 2: Monitor via Drive** — read `racep_replication/<config>/status.json` with the Drive connector until `remaining == []` (no screenshots).
- [ ] **Step 3: Download runs into `results/runs/<config>/`, merge `registry.csv`** with `merge_registry`.
- [ ] **Step 4: Render comparisons**

```bash
python3 experiments/make_table.py --reference docs/reference/paper_table4.csv \
  --group results/runs/probe_tree_distance_1000_g40 experiments/configs/probe_tree_distance_1000_g40.yaml \
  --group results/runs/repeat_apete_1000_g40 experiments/configs/repeat_apete_1000_g40.yaml --out results/probe
```

`make_table` validation requires all 12 streams; for these 2-stream probes pass `--streams mixed1 plane100`. Add in this task, test first: `validate(groups, streams: list[str] = STREAMS)` with `test_validate_subset_streams`, and a `--pair GROUP_ID REF_GROUP_ID` option (repeatable) that writes `compare_<GROUP_ID>_vs_<REF_GROUP_ID>.md`, with `test_cli_pair_writes_compare`. Run the command above with `--streams mixed1 plane100 --group results/runs/repro_apete_1000_g40 experiments/configs/repro_apete_1000_g40.yaml --pair repeat_apete_1000_g40 repro_apete_1000_g40`.
Expected: exit 0. Repeatability holds if `compare_repeat_apete_1000_g40_vs_repro_apete_1000_g40.md` shows no `*` and no `alarms differ` on mixed1 and plane100.
- [ ] **Step 5: Record outcomes in `docs/decisions.md`** (distance hypothesis supported or not, with Mixed1/Plane100 TP/FN/FP vs paper; repeatability yes/no) and commit + push.

---

## Next plan (not here)

RACE-P + criticism (MMD-critic witness function, kernel choice L2 vs d^TE, k criticisms), written after Task 9 decides whether the reproduced baseline uses `distance=tree`.
