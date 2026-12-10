# CLI & Module Reference (`v3.1.1`)

Reference for all **19 modules/scripts** under `skills/skill-creator/scripts/` plus `skills/skill-creator/eval-viewer/generate_review.py`.

Run any CLI with `python -B` (or `python3 -B`) on Windows, macOS, or Linux. On Windows, set `$env:PYTHONUTF8 = "1"` when piping or capturing non-ASCII text.

---

## Summary Index

| Script / Module | Role | Invocation |
|---|---|---|
| `check_env.py` | Diagnose `agy` CLI & `google-genai` readiness | `python -B skills/skill-creator/scripts/check_env.py [--probe] [--json]` |
| `complexity_score.py` | Score workflow complexity & suggest blueprint | `python -B skills/skill-creator/scripts/complexity_score.py [options]` |
| `scaffold_skill.py` | Create a new skill from 7 blueprints | `python -B skills/skill-creator/scripts/scaffold_skill.py <name> [options]` |
| `quick_validate.py` | Validate `SKILL.md` frontmatter, naming & limits | `python -B skills/skill-creator/scripts/quick_validate.py <skill_dir> [--strict] [--json]` |
| `skill_audit.py` | Audit 18 anti-patterns, 5 security checks & 7D grade | `python -B skills/skill-creator/scripts/skill_audit.py <skill_dir> [--fail-under S..F] [--json]` |
| `workspace.py` | Manage `iteration-N/` dirs and 4+1 harness state | `python -B skills/skill-creator/scripts/workspace.py {new-iteration,list,init-state} ...` |
| `run_benchmark.py` | Headless `with_skill` vs baseline execution | `python -B skills/skill-creator/scripts/run_benchmark.py --skill-path ... --evals ... --iteration-dir ...` |
| `grade_runs.py` | Grade programmatic/`--llm-judge` assertions + security | `python -B skills/skill-creator/scripts/grade_runs.py <iteration_dir> [options]` |
| `aggregate_benchmark.py` | Aggregate `pass@k`, `pass^k`, stats, 7D & security | `python -B skills/skill-creator/scripts/aggregate_benchmark.py <benchmark_dir> [options]` |
| `eval-viewer/generate_review.py` | Launch interactive HTML Eval Viewer or `--static` HTML | `python -B skills/skill-creator/eval-viewer/generate_review.py <workspace> [options]` |
| `generate_eval_review.py` | Generate `eval_review.html` trigger editor / import JSON | `python -B skills/skill-creator/scripts/generate_eval_review.py [options]` |
| `run_eval.py` | Evaluate trigger rate on positive & negative queries | `python -B skills/skill-creator/scripts/run_eval.py --eval-set ... --skill-path ...` |
| `improve_description.py` | Propose improved YAML `description` from eval results | `python -B skills/skill-creator/scripts/improve_description.py --eval-results ... --skill-path ...` |
| `run_loop.py` | 60/40 stratified train/holdout optimization loop | `python -B skills/skill-creator/scripts/run_loop.py --eval-set ... --skill-path ...` |
| `generate_report.py` | Render HTML summary report from `run_loop.py` JSON | `python -B skills/skill-creator/scripts/generate_report.py <input>` |
| `changelog.py` | Bump SemVer in `SKILL.md` & prepend `CHANGELOG.md` | `python -B skills/skill-creator/scripts/changelog.py <skill_dir> --bump ... --type ... --message ...` |
| `package_skill.py` | Validate & build `<name>.skill` ZIP archive | `python -B skills/skill-creator/scripts/package_skill.py <skill_dir> [options]` |
| `skill_export.py` | Export skill to 8 AI coding platforms | `python -B skills/skill-creator/scripts/skill_export.py <skill_dir> --platform ...` |
| `backends.py` | Shared `AgyBackend` & `GenaiBackend` library module | Imported as `scripts.backends` |
| `utils.py` | Shared UTF-8 I/O, JSON & frontmatter helper module | Imported as `scripts.utils` |

---

## 1. Environment & Scaffolding

### `check_env.py`
Diagnoses `agy` CLI availability, `google-genai` installation, `GEMINI_API_KEY`, fallback model chain, and `--pace-seconds` settings.

- `--backend {auto,agy,genai}` — Check a specific backend or `auto` (default).
- `--probe` — Run a minimal live completion probe on the selected backend.
- `--model MODEL` — Optional model override for `--probe`.
- `--json` — Output machine-readable JSON.

### `complexity_score.py`
Computes Skill Complexity Score and recommended architecture layout.

- `--steps STEPS` — Number of workflow steps (`+1` each).
- `--rules RULES` — Number of rules/constraints (`+1` each).
- `--branches BRANCHES` — Number of conditional branches (`+2` each).
- `--scripts` — Needs executable scripts/commands (`+3`).
- `--sensitive` — Production/sensitive operations (`+5`).
- `--templates` — Needs multiple templates/resources (`+2`).
- `--from-json FROM_JSON` — Read factors from an interview JSON file.
- `--text` — Human-readable text instead of JSON.

### `scaffold_skill.py`
Scaffolds a new Antigravity skill from one of 7 blueprints.

- `name` *(positional)* — Skill name in lowercase hyphen-case (e.g., `weekly-report`).
- `--blueprint {basic,script,multi-resource,context-aware,safety-first,pipeline,composable}` — Architecture blueprint (default: `basic`).
- `--scope {workspace,global,path}` — Placement (`workspace=.agents/skills/`, `global=~/.gemini/config/skills/`, `path=<root>/<name>`).
- `--root ROOT` — Workspace root (for `--scope workspace`) or target parent directory (for `--scope path`).
- `--description DESCRIPTION` — Initial YAML frontmatter description.
- `--with-harness-state` — Also create `harness-state/` (`SPEC.md`, `PLAN.md`, `PROGRESS.md`, `DECISIONS.md`, `features.json`).
- `--force` — Overwrite existing `SKILL.md`.
- `--json` — Emit JSON output.

---

## 2. Validation & Static Auditing

### `quick_validate.py`
Validates exact case-sensitive `SKILL.md` naming, frontmatter syntax, reserved names (`claude`/`anthropic`), XML `< >` absence across all frontmatter fields, `compatibility <= 500`, word/line/byte ceilings, inner `README.md`, and 1-level-deep reference links.

- `skill_dir` *(positional)* — Path to skill directory.
- `--json` — Output JSON.
- `--strict` — Treat warnings as errors.

### `skill_audit.py`
Audits a skill against 18 anti-patterns (`AP01–AP18`), 5 security checks (`SEC1–SEC5`), and static 7D score (`S`–`F`).

- `skill_dir` *(positional)* — Path to skill directory.
- `--json` — Output JSON report.
- `--fail-under {S,A,B,C,D,F}` — Exit non-zero if grade is below threshold (e.g., `B`).

---

## 3. Workspace, Benchmarking & Eval Viewer

### `workspace.py`
Manages `<skill-name>-workspace/iteration-N/` evaluation directories and 4+1 harness state files.

- `new-iteration <workspace> --evals <EVALS> [--snapshot <SNAPSHOT>]` — Create the next `iteration-N` directory with `eval_metadata.json` (and optional `old_skill` snapshot).
- `list <workspace>` — List existing iterations in workspace.
- `init-state <workspace> --skill-name <SKILL_NAME> [--done-condition <DONE_CONDITION>] [--force]` — Create `SPEC.md`, `PLAN.md`, `PROGRESS.md`, `DECISIONS.md`, and `features.json`.

### `run_benchmark.py`
Executes `with_skill` vs baseline runs headlessly across `evals.json`.

- `--skill-path SKILL_PATH` *(required)* — Path to the skill being tested.
- `--evals EVALS` *(required)* — Path to `evals.json`.
- `--iteration-dir ITERATION_DIR` *(required)* — Target `<workspace>/iteration-N` directory.
- `--baseline {without_skill,old_skill,none}` — Baseline comparison mode (default: `without_skill`).
- `--old-skill-path OLD_SKILL_PATH` — Snapshot path when `--baseline old_skill`.
- `--runs RUNS` — Runs per configuration per eval (default: `1`).
- `--model MODEL` — Model override.
- `--timeout TIMEOUT` — Timeout per run in seconds.
- `--workers WORKERS` — Parallel worker threads.
- `--backend {auto,agy,genai}` — LLM backend (default: `$SKILL_CREATOR_BACKEND` or `auto`).
- `--agy-mode AGY_MODE` — `agy` execution mode for runs (e.g., `accept-edits`, `auto`, `plan`).
- `--pace-seconds PACE_SECONDS` — Minimum seconds between GenAI API requests for Free Tier RPM pacing (default: `$SKILL_CREATOR_GENAI_PACE_SECONDS` or `0`).

### `grade_runs.py`
Grades runs in `<iteration-dir>` (`contains`, `not_contains`, `regex`, `file_exists`, `min_length`, `max_length`, `max_words`, `outcome_file_nonempty`, `json_valid`, plus `--llm-judge`), detects confident failures (`confident_failure_flags[]`), and runs 5 security checks.

- `iteration_dir` *(positional)* — Path to `<workspace>/iteration-N`.
- `--llm-judge` — Use backend LLM for free-text / `type: "llm"` assertions and 7D scores.
- `--model MODEL` — Model override for `--llm-judge`.
- `--backend {auto,agy,genai}` — LLM backend.
- `--agy-mode AGY_MODE` — `agy` execution mode.
- `--pace-seconds PACE_SECONDS` — Minimum seconds between GenAI API requests.

### `aggregate_benchmark.py`
Aggregates `grading.json` and `timing.json` across runs into `benchmark.json` and `benchmark.md` (`mean`, `stddev`, `variance`, `min`, `max`, `pass@k`, `pass^k`, `worst_run_pass_rate`, 7D averages, and security rollup).

- `benchmark_dir` *(positional)* — Path to `<workspace>/iteration-N` directory.
- `--skill-name SKILL_NAME` — Name of the skill being benchmarked.
- `--skill-path SKILL_PATH` — Path to the skill directory.
- `--model MODEL` — Executor/analyzer model name for metadata.
- `--output OUTPUT, -o OUTPUT` — Output path for `benchmark.json` (default: `<benchmark_dir>/benchmark.json`).

### `eval-viewer/generate_review.py`
Serves the interactive HTML Eval Viewer (`viewer.html`) or writes a standalone static HTML snapshot.

- `workspace` *(positional)* — Path to `<skill-workspace>/iteration-N` directory.
- `--port PORT, -p PORT` — Server port (default: `3117`).
- `--skill-name SKILL_NAME, -n SKILL_NAME` — Skill name for header.
- `--previous-workspace PREVIOUS_WORKSPACE` — Path to previous iteration directory (embeds old outputs and feedback).
- `--benchmark BENCHMARK` — Path to `benchmark.json` to display in the Benchmark tab.
- `--static STATIC, -s STATIC` — Write standalone HTML to this path instead of starting a local HTTP server.
- `--no-open` — Do not launch browser automatically.

---

## 4. Trigger Description Optimization

### `generate_eval_review.py`
Generates the interactive `eval_review.html` query editor or imports exported `eval_set*.json` from Downloads.

- `--eval-set EVAL_SET` — Path to trigger eval set JSON.
- `--skill-path SKILL_PATH` — Path to skill directory.
- `--skill-name SKILL_NAME` — Override skill name.
- `--description DESCRIPTION` — Override skill description.
- `-o OUTPUT, --output OUTPUT` — Output HTML file path.
- `--open` — Open generated HTML in the default browser.
- `--import-download` — Copy newest `eval_set*.json` from Downloads to `--dest`.
- `--downloads-dir DOWNLOADS_DIR` — Override Downloads directory.
- `--dest DEST` — Destination path for `--import-download`.

### `run_eval.py`
Evaluates whether a skill description triggers on positive and near-miss negative queries.

- `--eval-set EVAL_SET` *(required)* — Path to trigger eval set JSON.
- `--skill-path SKILL_PATH` *(required)* — Path to skill directory.
- `--description DESCRIPTION` — Override description to test.
- `--num-workers NUM_WORKERS` — Parallel worker threads (default: `4`).
- `--timeout TIMEOUT` — Timeout per query in seconds (default: `90`).
- `--runs-per-query RUNS_PER_QUERY` — Runs per query (default: `3`).
- `--trigger-threshold TRIGGER_THRESHOLD` — Trigger rate threshold (default: `0.5`).
- `--model MODEL` — Model override (e.g., from `agy models`).
- `--project-root PROJECT_ROOT` — Optional workspace root for `.agents/skills/` staging (default: isolated temp workspace).
- `--verbose` — Print progress to stderr.
- `--backend {auto,agy,genai}` — LLM backend.
- `--agy-mode AGY_MODE` — `agy` execution mode.
- `--pace-seconds PACE_SECONDS` — Minimum seconds between GenAI API requests.

### `improve_description.py`
Generates an improved YAML `description` (`<= 1024` chars) from `run_eval.py` results.

- `--eval-results EVAL_RESULTS` *(required)* — Path to `run_eval.py` JSON output.
- `--skill-path SKILL_PATH` *(required)* — Path to skill directory.
- `--history HISTORY` — Optional path to previous attempts JSON.
- `--model MODEL` — Model override.
- `--log-dir LOG_DIR` — Optional directory to save prompt/response logs.
- `--verbose` — Print diagnostics to stderr.
- `--backend {auto,agy,genai}` — LLM backend.
- `--agy-mode AGY_MODE` — `agy` execution mode.
- `--pace-seconds PACE_SECONDS` — Minimum seconds between GenAI API requests.

### `run_loop.py`
Runs the 60/40 stratified train/holdout description optimization loop and selects the best iteration by held-out test score.

- `--eval-set EVAL_SET` *(required)* — Path to trigger eval set JSON (20 queries recommended).
- `--skill-path SKILL_PATH` *(required)* — Path to skill directory.
- `--description DESCRIPTION` — Override starting description.
- `--num-workers NUM_WORKERS` — Parallel worker threads (default: `4`).
- `--timeout TIMEOUT` — Timeout per query in seconds (default: `90`).
- `--max-iterations MAX_ITERATIONS` — Max iterations (default: `5`).
- `--runs-per-query RUNS_PER_QUERY` — Runs per query (default: `3`).
- `--trigger-threshold TRIGGER_THRESHOLD` — Trigger rate threshold (default: `0.5`).
- `--holdout HOLDOUT` — Holdout test fraction (default: `0.4` for 60/40 split).
- `--seed SEED` — Random seed for stratified train/test split.
- `--model MODEL` — Model override.
- `--project-root PROJECT_ROOT` — Optional workspace root for `.agents/skills/` staging.
- `--report REPORT` — HTML report path (`'auto'` for temp file, `'none'` to disable).
- `--no-open` — Do not launch default browser for HTML report.
- `--results-dir RESULTS_DIR` — Save `results.json`, `report.html`, and `logs/` into a timestamped subdirectory.
- `--apply` — Write `best_description` directly into `SKILL.md` frontmatter when done.
- `--verbose` — Print iteration progress to stderr.
- `--backend {auto,agy,genai}` — LLM backend.
- `--agy-mode AGY_MODE` — `agy` execution mode.
- `--pace-seconds PACE_SECONDS` — Minimum seconds between GenAI API requests.

### `generate_report.py`
Renders an HTML iteration comparison report from `run_loop.py` JSON output.

- `input` *(positional)* — Path to `run_loop.py` JSON output (or `-` for stdin).
- `-o OUTPUT, --output OUTPUT` — Output HTML path (default: stdout).
- `--skill-name SKILL_NAME` — Skill name for the title.

---

## 5. Versioning, Packaging & Export

### `changelog.py`
Bumps `metadata.version` in `SKILL.md` and prepends a Keep a Changelog entry to `CHANGELOG.md`.

- `skill_dir` *(positional)* — Path to skill directory.
- `--bump {patch,minor,major}` *(required)* — Semantic version component to bump.
- `--type {Added,Changed,Fixed,Removed,Security}` *(required)* — Keep a Changelog category.
- `--message MESSAGE` *(required)* — Summary of the change.
- `--json` — Output JSON.

### `package_skill.py`
Runs `quick_validate.py` (unless `--skip-validate`) and builds `<name>.skill` (ZIP archive with POSIX `/` paths).

- `skill_dir` *(positional)* — Path to skill directory.
- `--output-dir OUTPUT_DIR, -o OUTPUT_DIR` — Destination directory for `<name>.skill` (default: current directory).
- `--skip-validate` — Skip `quick_validate` check.
- `--json` — Output JSON summary.

### `skill_export.py`
Exports an Antigravity skill to one or all 8 target AI coding platforms.

- `skill_dir` *(positional)* — Path to skill directory.
- `--platform {antigravity,claude,cursor,windsurf,cline,copilot,codex,gemini-cli,all}` *(required)* — Target platform or `'all'`.
- `--output OUTPUT, -o OUTPUT` — Output directory (default: `./exports`).
- `--json` — Output JSON summary.

---

## 6. Shared Library Modules & Structured Error Contract

### `backends.py` & `utils.py`
Internal shared modules imported via `scripts.backends` and `scripts.utils`:
- `backends.py`: Implements `AgyBackend`, `GenaiBackend` (`json_mode`, exponential backoff on `429`/`503`, fallback model chain, thread-safe `--pace-seconds` limiter), `iter_process_lines()` (`queue.Queue` + daemon reader thread), and `kill_process_tree()` (`taskkill /T /F /PID`).
- `utils.py`: Implements UTF-8/BOM-safe file I/O (`utf-8-sig`), `extract_json_object()`, YAML frontmatter parser/updater without PyYAML dependency, and `.agents/skills/` path helpers.

### Structured JSON `error_code` Contract
Scripts scaffolded with `scaffold_skill.py --blueprint script` (and `v3.1.0` Phase 4 parity checks) emit structured actionable errors to `stderr` with non-zero exit codes:

```json
{
  "ok": false,
  "error_code": "INPUT_NOT_FOUND",
  "field": "--input",
  "expected": "Existing readable UTF-8 file path",
  "next_step": "Verify the file path or run with --dry-run first"
}
```

### Environment Variables

| Variable | Values / Default | Purpose |
|---|---|---|
| `PYTHONUTF8` | `"1"` (recommended on Windows) | Forces UTF-8 console and file I/O |
| `SKILL_CREATOR_BACKEND` | `auto` (default), `agy`, `genai` | Selects LLM backend |
| `SKILL_CREATOR_AGY_PATH` | Path to `agy` / `agy.exe` | Overrides `PATH` lookup |
| `SKILL_CREATOR_AGY_ARGS` | Extra flags (e.g., `"--sandbox"`) | Appended to every `agy` invocation |
| `SKILL_CREATOR_GENAI_MODEL` | `gemini-3.5-flash-lite` | Default Gemini model |
| `SKILL_CREATOR_GENAI_FALLBACK_MODELS` | `gemini-3.5-flash-lite,gemini-3.6-flash,gemini-3.7-flash` | Comma-separated fallback models |
| `SKILL_CREATOR_GENAI_MAX_RETRIES` | `2` | Retries per model on `429`/`503` |
| `SKILL_CREATOR_GENAI_PACE_SECONDS` | `0` | Minimum seconds between Gemini API requests |
| `GEMINI_API_KEY` / `GOOGLE_API_KEY` | API key string | Authenticates `google-genai` backend |
