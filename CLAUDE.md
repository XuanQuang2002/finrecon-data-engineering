# CLAUDE.md

FinRecon — payment reconciliation data pipeline (Python, SQLite warehouse, SQL, Spark, Airflow).
Starter project: functions marked `TODO (Buổi N)` are to be completed; tests in `tests/` define "done".

## Rules (always follow)

1. **Always ask permission first.** Before creating, editing, or deleting any file, or running any
   command that changes state (installing packages, writing to `data/`, `output/`, `checkpoints/`, the
   warehouse DB, git operations), describe the change briefly and wait for my approval.
   Reading files and running read-only commands (e.g. `ls`, `cat`, `pytest`) is fine without asking.
2. **Generate only necessary code.** Implement exactly what is asked. No extra features, helpers,
   abstractions, config options, or refactors of unrelated code. No new dependencies unless approved.
3. **Keep solutions simple.** Prefer the most straightforward, readable approach (plain Python /
   standard SQL) over clever or generic ones. Short functions, clear names, minimal comments.
4. **Stay in scope.** Don't touch files outside the task. Don't modify tests, fixtures, or
   `checkpoints/` to make things pass.
5. **Verify.** After changes, run the relevant test, e.g. `python -m pytest tests/test_b02_pipeline.py -q`,
   and report the result honestly.

## Project notes

- Business times are Vietnam time (UTC+7); raw data is UTC.
- SQL in `sql/` targets SQLite; SQL agent access must stay read-only.
- Prompts for each task live in `prompt_library/`.
