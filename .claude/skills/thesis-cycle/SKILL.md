---
name: thesis-cycle
description: Use when advancing the RACE-P + criticism thesis by one research step - a question to answer, a hypothesis to test on Google Colab, or results to fold into the paper-format table and the decision log.
---

# Thesis cycle

One pass of the research loop. The main session orchestrates; agents in `.claude/agents/` do the parts.
Only the main session writes `docs/decisions.md`.
The experimental environment is Google Colab (the project's Google account). Nothing heavy runs locally.

## Loop

1. **Question.** State it in one sentence. Example: "Does PRI with tree distance close the gap to Table 4?"
2. **Literature** (`literature-reviewer`, parallel per paper). Save the returned notes to `docs/literature/<key>.md`.
3. **Hypothesis.** Write the expected outcome and what would refute it. Where the paper is ambiguous, plan one config per option and rank them by how well they match the paper (spec §7b).
4. **Config** (`experiment-runner`). Writes `experiments/configs/<name>.yaml`. Each deviation from the paper must be listed in the config and have a row in `docs/decisions.md`.
5. **Colab run.** The user adds the config to `CONFIGS` and picks a `SESSION` in the first cell of `notebooks/colab_runner.ipynb` and runs all. If Colab disconnects, run all again; finished streams are skipped.
6. **Monitor.** `experiment-runner` reads `MyDrive/racep_replication/river022_v2/s<SESSION>/<name>/status.json` through the Drive connector, not screenshots. When `remaining` is empty, it copies the run JSONs to `results/runs/<name>/` and merges `registry.csv`.
7. **Analyse** (`results-analyst`). Run `make_table.py` (use `backfill_legacy.py` first for runs that have no config hash). Output goes to `results/<name>/`: `table4.tex`, `table4_wide.csv`, `compare_*.md`. Compare criticism groups with the reproduced baseline; the paper serves as the sanity reference.
8. **Verify** (`verifier`). Every number that will be quoted must trace to a `run_id`.
9. **Decide.** The main session appends date, decision, reason and evidence to `docs/decisions.md`, then commits by path.

## Human gates (stop and ask the user)

- Any parameter that differs from the paper or the original code.
- Pushing code (fork `dhlopilasi/protree` only; `jkarolczak/protree` is read-only).
- Granting account access: Colab Drive mount and OAuth dialogs are clicked by the user, never by Claude.
- Putting a conclusion into the thesis text.

## Rules

- The paper reference `docs/reference/paper_table4.csv` is never edited.
- Unreported paper times are shown as "—", never left blank.
- Commit by path; never `git add -A`.
