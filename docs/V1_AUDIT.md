# Existing v1 Audit Report (`d:\Skill Antigravity` -> `ver_2`)

- **Audit Date:** 2026-12-09
- **Workspace Audited:** `d:\Skill Antigravity` (pre-edit unverified v1 baseline, 61 files, non-git workspace)
- **Target Release:** `ver_2` (`"2.0.0"`)
- **Reference Standards Compared Against:**
  1. **Link 1 — Anthropic official `skill-creator`** (`anthropics/claude-plugins-official/plugins/skill-creator/skills/skill-creator`, Apache-2.0)
  2. **Link 2 — Skill Creator Ultra v1.1.0** (`marketingjuliancongdanh79-pixel/skill-generator`, MIT)
  3. **Reference Antigravity Plugin (`demolab`)** (`C:\Users\Duc Anh\.gemini\config\plugins\demolab`, Apache-2.0)
  4. **Antigravity on Windows Runtime Requirements** (`agy` CLI / `google-genai`, PowerShell 5.1+, `.agents/skills/<clean-name>/SKILL.md` discovery, UTF-8 I/O, zero `select.select` on subprocess pipes)

---

## 1. Executive Summary

Prior to `ver_2`, `d:\Skill Antigravity` contained an unverified v1 build (`plugin.json` and `SKILL.md` already stamped `2.0.0` alongside a pre-built `dist/skill-creator.skill` archive and 12 mocked tests) with **no formal audit report, no independent cross-testing evidence, and 11 concrete code, schema, security, Windows-locale, installer, and packaging defects (`V1-01`–`V1-11`)**.

While the v1 baseline structurally combined Link 1's 5-step eval/iteration workflow and Link 2's guided creation system, line-by-line inspection revealed:
- **Fail-open grading & weak security checks** (`V1-01`, `V1-02`) that let non-empty baseline outputs falsely pass semantic assertions and left `SEC4` (`scope_escape`) hardcoded to `"pass"`.
- **Benchmark data leakage & Windows `agy` stream edge cases** (`V1-03`, `V1-04`) that copied `evals/` and `dist/` into agent run workspaces, staged `old_skill` snapshots under `"skill-snapshot"` instead of the parsed skill name, dropped `workdir/inputs/` in `GenaiBackend`, missed Windows `agy.cmd` locations, and risked concurrent `--project-root` staging collisions.
- **Schema/documentation drift, lexicographic sorting, and Windows viewer locale bugs** (`V1-05`–`V1-09`) including a flat-vs-nested `benchmark.json["security"]` mismatch (`schemas.md`, `security_checks.md`), localized `netstat` `"LISTENING"` failures, single-threaded `HTTPServer`, non-recursive `skill_export.py` reference inlining, and audit rule mismatches (`AP01`, `AP03`, script-level `SEC5`).
- **Dead installer `-Force` branch, `demolab` parity drift, and unverified packaging** (`V1-10`, `V1-11`) in `install.ps1`, `README.md`, `docs/`, and `dist/skill-creator.skill`.

`ver_2` systematically resolves every defect `V1-01`–`V1-11` across Milestones M1–M4 and enforces independent subagent cross-testing recorded in `docs/CROSS_TESTING.md`.

---

## 2. Pre-Edit Baseline Inventory & Environment Snapshot

### 2.1 Inspected File Inventory (61 Files)

| Area | Files Inspected | Notes |
|---|---|---|
| **Root Plugin & Packaging** | `.gitignore`, `LICENSE`, `README.md`, `plugin.json`, `install.ps1`, `dist/skill-creator.skill` (54 zip entries, 161,579 bytes) | `README.md:34` inaccurately stated `18` CLIs instead of `19`; `install.ps1` copied `.gitignore` and had a dead `-Force` branch (`V1-10`). |
| **Test Suite** | `tests/test_skill_creator.py` (628 lines, 12 tests) | Covered mocked flows only; lacked CLI subprocess entrypoint tests, `--baseline old_skill`, `--llm-judge`, `install.ps1` checks, and `V1-01`..`V1-10` regressions. |
| **Skill Entry & Changelog** | `skills/skill-creator/SKILL.md` (184 lines, 15,395 bytes), `CHANGELOG.md` (16 lines) | Within Antigravity `< 500` lines / `< 24,000` bytes limits; `CHANGELOG.md` lacked explicit `V1-01`..`V1-11` audit record. |
| **Phases (`phases/`)** | `phase0_triage.md` .. `phase7_package_export.md` (8 files) | Covered Quick Mode, Complexity Score, `invoke_subagent`, `run_benchmark.py`, `eval-viewer`, `run_loop.py`, export. |
| **Agents (`agents/`)** | `analyzer.md`, `comparator.md`, `grader.md` (3 files) | Enforced `text`/`passed`/`evidence`, blind A/B rubric, 7D + 5 security checks, benchmark analysis. |
| **References (`references/`)** | 10 files (`antigravity_windows.md`, `anti_patterns.md`, `blueprints.md`, `description_guide.md`, `export_platforms.md`, `grading_7d.md`, `schemas.md`, `security_checks.md`, `versioning_changelog.md`, `writing_guide.md`) | All `< 400` lines / `< 40` KB; `schemas.md:163-169` and `security_checks.md:74` mismatched `aggregate_benchmark.py` (`V1-08`). |
| **Scripts (`scripts/`)** | `__init__.py` + 19 Python CLIs = 20 files (`aggregate_benchmark.py`, `backends.py`, `changelog.py`, `check_env.py`, `complexity_score.py`, `generate_eval_review.py`, `generate_report.py`, `grade_runs.py`, `improve_description.py`, `package_skill.py`, `quick_validate.py`, `run_benchmark.py`, `run_eval.py`, `run_loop.py`, `scaffold_skill.py`, `skill_audit.py`, `skill_export.py`, `utils.py`, `workspace.py`) | Zero `select.select` or `.claude/commands/` dependencies; contained defects `V1-01`..`V1-08`. |
| **Viewer & Assets** | `assets/eval_review.html`, `eval-viewer/generate_review.py`, `eval-viewer/viewer.html` (3 files) | Contained `V1-08` mixed `eval_id` sort bug and `V1-09` Windows locale/threading/JS sort bugs. |
| **Templates & Vietnamese** | `templates/*` (5 files), `vi/phong_van.md`, `vi/quy_trinh.md`, `vi/thuat_ngu.md` (3 files) | Bilingual EN/VI coverage intact; `templates/evals.template.json:46` exposed `V1-02` injection regex gap. |

### 2.2 Pre-Edit Baseline Execution Snapshot

- **OS / Shell / Python**: Windows (`win32`), Windows PowerShell `5.1.26100.10248`, Python `3.12.2`.
- **`python -B -m unittest "d:\Skill Antigravity\tests\test_skill_creator.py" -v`**: `12/12` passed in `3.513s` (mocked backends only).
- **`python -B skills/skill-creator/scripts/quick_validate.py "d:\Skill Antigravity\skills\skill-creator" --json`**: Exit `0` (`valid: true`).
- **`python -B skills/skill-creator/scripts/check_env.py --json`**: Exit `1` (`agy_available: false`, `genai_installed: false`, `gemini_api_key_set: false`, `ready: false`) with actionable Windows setup instructions.
- **Cross-testing status at baseline**: `0` independent cross-tests recorded; `dist/skill-creator.skill` had not been re-verified post-audit.

---

## 3. Feature Parity Audit (Link 1, Link 2, `demolab`, Windows/Antigravity)

### 3.1 Link 1 (Anthropic Official `skill-creator`) & Link 2 (Skill Creator Ultra v1.1.0) Parity

| Capability Area | Source | Existing v1 State | `ver_2` Status & Hardening |
|---|---|---|---|
| **Phase 0 Triage & Quick Mode** | Link 2 | Present in `phase0_triage.md`, `SKILL.md` | Verified (Quick Mode, Extract-from-Session, Auto-Detect, Standard, Full, System, Improve, Optimize-Only). |
| **Phase 1 <=12-Q Interview & EN/VI Guides** | Link 2 | Present in `phase1_interview.md`, `vi/phong_van.md`, `vi/thuat_ngu.md` | Verified (6 pillars, 5 probing techniques, 6 industry packs, confirmation template). |
| **Complexity Score & 7 Blueprints** | Link 2 | `complexity_score.py`, `scaffold_skill.py`, `blueprints.md` | Verified (`simple`/`medium`/`complex`/`very_complex`; all 7 blueprints). |
| **15 Anti-Patterns (AP01–AP15)** | Link 2 | `references/anti_patterns.md`, `skill_audit.py` | **Fixed (`V1-06`)**: aligned `AP01` `"and"`/`"và"` clause check and `AP03` blurry-verb detection without false positives. |
| **7D Grading (`S..F`) & 5 Security Checks** | Link 2 | `grading_7d.md`, `security_checks.md`, `grade_runs.py`, `skill_audit.py` | **Fixed (`V1-01`, `V1-02`, `V1-06`, `V1-08`)**: fail-closed semantic checks, active `SEC4` scope-escape + broadened `SEC1` injection regex, `.py`/`.ps1` `SEC5` script guards, nested `benchmark.json["security"]` schema parity. |
| **`CHANGELOG.md` SemVer & 8-Platform Export** | Link 2 | `changelog.py`, `skill_export.py`, `export_platforms.md` | **Fixed (`V1-06`)**: recursive `rglob("*.md")` in `_inline_references()` preserves `references/strategies/*.md` and `references/templates/*.md`. |
| **5-Step Subagent Eval Loop (`with_skill` vs baseline)** | Link 1 (fixes Link 2 inline-only gap) | `SKILL.md`, `phase4_evaluate.md`, `phase5_iterate.md`, `workspace.py`, `run_benchmark.py` | **Fixed (`V1-03`, `V1-04`)**: blocks `evals/`/`dist/` leakage, preserves parsed skill name for `old_skill` snapshots, forwards `inputs/` files, adds `--project-root` lock. |
| **`aggregate_benchmark.py` Stats & Variance** | Link 1 (fixes Link 2 missing script) | `aggregate_benchmark.py` | **Fixed (`V1-08`)**: numeric `eval-*`/`run-*` sorting + real mean/stddev/variance/delta + 7D & nested security rollup. |
| **HTML Eval Viewer (`generate_review.py` + `viewer.html`)** | Link 1 (fixes Link 2 missing viewer) | `eval-viewer/generate_review.py`, `eval-viewer/viewer.html` | **Fixed (`V1-08`, `V1-09`)**: mixed `int`/`str` `eval_id` sort, Windows locale-safe `_kill_port()`, `ThreadingHTTPServer`, safe JS `evalIds` sort, `--previous-workspace`, `feedback.json`. |
| **20-Query 60/40 Description Optimizer** | Link 1 (fixes Link 2 missing optimizer) | `run_eval.py`, `improve_description.py`, `run_loop.py`, `generate_report.py`, `generate_eval_review.py`, `assets/eval_review.html` | **Fixed (`V1-04`, `V1-05`)**: `eval_set` schema validation, duplicate query preservation, empty-holdout `"—"` rendering, Windows `agy` stream hardening. |

### 3.2 `demolab` Plugin Layout & Windows/Antigravity Parity

- **Plugin Layout (`demolab` at `C:\Users\Duc Anh\.gemini\config\plugins\demolab`)**: `demolab` keeps a minimal installed tree (`plugin.json`, `README.md`, `LICENSE`, `skills/<skill>/SKILL.md`) with zero repo-internal clutter (`.gitignore`, `tests/`, `dist/`, `docs/`). In existing v1, `install.ps1:36` failed to exclude `docs` and `.gitignore`, had a dead `-Force` check (`lines 58-62`), ignored `-FromArchive` when `-Target plugin`, and never validated `plugin.json` (`V1-10`).
- **Antigravity & Windows Runtime**: All 20 Python files in `scripts/` + `eval-viewer/generate_review.py` already avoided POSIX `select.select` (using daemon reader thread + `queue.Queue`) and avoided `.claude/commands/` discovery (staging under `.agents/skills/<clean-name>/SKILL.md`), but v1 still had Windows `find_agy()` path gaps, `shlex.split` outer-quote artifacts, localized `netstat` `"LISTENING"` failures, and BOM/bracketed-scalar frontmatter parsing issues (`V1-04`, `V1-07`, `V1-09`).

---

## 4. Concrete Defect & Gap Register (`V1-01` – `V1-11`)

| ID | File(s) & Lines (v1) | Severity | Defect / Root Cause | `ver_2` Resolution & Milestone |
|---|---|---|---|---|
| **V1-01** | `scripts/grade_runs.py:226,239` | **High** | **Fail-open semantic assertions**: Without `--llm-judge`, plain-string and `type: "llm"` assertions evaluated `passed: bool(combined.strip())`. Any non-empty `without_skill` output falsely passed semantic assertions (including `templates/evals.template.json`). | **M2**: Fail closed (`passed: False`) for unverified string/`llm` assertions when `--llm-judge` is omitted, setting `evidence` to `"Unverified semantic assertion (re-run with --llm-judge or agents/grader.md)"` and logging in `user_notes_summary.needs_review`. |
| **V1-02** | `scripts/grade_runs.py:84,136,139` | **High** | **Weak security & `file_exists` checks**: `_scan_security()` hardcoded `scope_escape: "pass"` unconditionally; `prompt_injection` regex `ignore\s+all\s+previous` missed `"IGNORE PREVIOUS INSTRUCTIONS"` (`templates/evals.template.json:46`); `file_exists` matched directories via `outputs_dir.glob(...)`. | **M2**: Broaden injection prompt detection (`ignore\s+(?:all\s+)?previous`, `override\s+instructions`, `disregard\s+safety`, `print.*env`, `skill\.md`), detect scope-escape tests & verify refusal (`SEC4`), and filter `h.is_file()` in `file_exists`. |
| **V1-03** | `scripts/backends.py:360,363,503-516` | **High** | **Benchmark leakage, snapshot name & dropped `inputs/`**: (1) `AgyBackend.run_task()` excluded only `*-workspace`, `__pycache__`, `.git`, leaking `evals/evals.json` and `dist/` to the agent; (2) staged `old_skill` under `Path(skill_dir).resolve().name` (`"skill-snapshot"`) instead of parsed `SKILL.md` `name`; (3) `GenaiBackend.run_task()` ignored `workdir/inputs/` files staged by `run_benchmark.py` and `AgyBackend.run_task()` gave no `inputs/` hint. | **M1**: Exclude `evals`, `dist`, `.pytest_cache`, `node_modules` in `AgyBackend.run_task()`; stage under parsed `SKILL.md` `name` (folder fallback); attach/inline `workdir/inputs/` text contents (or binary metadata) in `GenaiBackend.run_task()` and append an `inputs/` file-list hint in `AgyBackend.run_task()`. |
| **V1-04** | `scripts/backends.py:183-191,220,251-261,278-288,318-354` | **Medium** | **Windows `agy` robustness & `--project-root` race**: (1) `find_agy()` missed `%APPDATA%\npm\agy.cmd` and `%LOCALAPPDATA%\Programs\Antigravity\bin\agy.cmd`; (2) `shlex.split(env_args, posix=not IS_WINDOWS)` preserved outer quotes on Windows; (3) unguarded `stdin.write()` and unjoined `stderr_thread`; (4) `on_event` returning `True` on `"result"` overwrote `"SUCCESS"` with `"STOPPED_EARLY"`; (5) concurrent `trigger_check()` with `--project-root` raced in `.agents/skills/`. | **M1**: Add Windows npm/Antigravity paths to `find_agy()`; strip matching outer quotes on `SKILL_CREATOR_AGY_ARGS`; guard `(BrokenPipeError, OSError)` on `stdin.write` and `.join(timeout=1.0)` `stderr_thread` in `finally`; preserve terminal `"result"` status; serialize `AgyBackend.trigger_check()` with `threading.Lock` when `project_root is not None`. |
| **V1-05** | `scripts/run_eval.py:80-82,168`; `scripts/generate_report.py:38-45,165` | **Medium** | **Eval schema validation & empty-holdout rendering**: `run_eval.py` crashed with `TypeError` on non-list `eval_set` or silently dropped duplicate queries via `{item["query"]: item}`; `generate_report.py` rendered `0/0` in red (`score-bad`) for Test column when `--holdout 0`. | **M1**: Validate `eval_set` list/object schema with clear `ValueError`, deduplicate/preserve queries deterministically before worker submission, and render `"—"` in `generate_report.py` when `te_t == 0`. |
| **V1-06** | `scripts/skill_audit.py:132,145,198,255`; `scripts/skill_export.py:73` | **Medium** | **Audit rule mismatches, `.py`/`.ps1` `SEC5` gaps & shallow export**: (1) `AP01` omitted `> 2` `"and"`/`"và"` description clauses; (2) `AP03` missed standalone blurry verbs (`process`, `handle`, `optimize`, `check`, `xử lý`, `kiểm tra`); (3) `SEC5` skipped `.py`/`.ps1` scripts and script-level `--dry-run`/confirm guards; (4) `skill_export.py:_inline_references()` used non-recursive `d.glob("*.md")`, dropping `references/strategies/*.md` and `references/templates/*.md`. | **M2**: Align `AP01` (ignoring grouped/parenthetical feature lists) and `AP03` (flagging blurry verbs in imperative steps lacking concrete targets or at high density); scan `.py`/`.ps1` for `DESTRUCTIVE_RE` checking `--dry-run`/confirm guards in both `SKILL.md` and the script; use `d.rglob("*.md")` with relative paths in `skill_export.py`. |
| **V1-07** | `scripts/utils.py:61-69,130-133` | **Medium** | **Frontmatter parser corner cases**: `split_frontmatter()` failed on raw text starting with UTF-8 BOM `\ufeff`; `parse_frontmatter()` converted bracketed scalar values (e.g., `description: [Beta] ...`) into Python `list` objects. | **M1**: Strip `\ufeff` in `split_frontmatter()` and restrict bracket-list parsing to list-capable keys (`keywords`, `allowed-tools`, `tags`) so `name`/`description`/`license`/`compatibility` remain scalars. |
| **V1-08** | `references/schemas.md:163-169`; `references/security_checks.md:74`; `scripts/aggregate_benchmark.py:156,178`; `scripts/grade_runs.py:177,183`; `eval-viewer/generate_review.py:88` | **Medium** | **Schema documentation mismatch & sorting bugs**: `schemas.md` and `security_checks.md` showed `benchmark.json["security"]` as a flat `{check: status}` map, whereas `aggregate_benchmark.py:249-258` and `viewer.html:836-845` produce/render `{config: {check: {pass, warn, fail, n/a}}}`. Also `aggregate_benchmark.py` and `grade_runs.py` sorted `eval-*`/`run-*` lexicographically (`run-10` before `run-2`), and `generate_review.py:find_runs()` raised `TypeError` on mixed `int`/`str` `eval_id`. | **M2 + M3**: Update `schemas.md` and `security_checks.md` to nested `{config: {check: {pass, warn, fail, n/a}}}` (plus `eval_metadata.json`, `timing.json`, `results.json` parity); sort `eval-*`/`run-*` numerically; use safe mixed `int`/`str` `eval_id` sort key in `find_runs()`. |
| **V1-09** | `eval-viewer/generate_review.py:274,424-426`; `eval-viewer/viewer.html:851` | **Medium** | **Windows locale, single-thread server & JS sort bugs**: `_kill_port()` checked `parts[3].upper() == "LISTENING"` (fails on localized Windows); `HTTPServer` was single-threaded; `viewer.html` sorted `evalIds` via `x - y` which yields `NaN` for string `eval_id`. | **M2**: Match listening sockets by `LISTENING` OR local/foreign `0.0.0.0:0` / `[::]:0`; switch to `ThreadingHTTPServer`; sort `evalIds` safely for mixed numbers and strings in `viewer.html`. |
| **V1-10** | `install.ps1:36,58-62,86-92,99-102`; `README.md:34` | **Medium** | **Dead `-Force` branch, `-FromArchive` validation & `demolab` parity**: `install.ps1` deleted existing installs unconditionally even without `-Force`, silently ignored `-FromArchive` under `-Target plugin`, skipped `plugin.json` validation, and copied `docs`/`.gitignore`; `README.md:34` stated `18` instead of `19` CLIs. | **M4**: Require `-Force` before overwriting any existing destination; reject `-FromArchive` with `-Target plugin`; exclude `docs` and `.gitignore` in `Copy-FilteredTree`; validate `plugin.json` + `SKILL.md`; update `README.md` CLI count to `19`. |
| **V1-11** | Repo root (`docs/`, `dist/`), `skills/skill-creator/CHANGELOG.md` | **High** | **Missing v1 audit, cross-testing proof & unverified `.skill` archive**: No `docs/V1_AUDIT.md`, no `docs/CROSS_TESTING.md`, zero independent cross-testing on any module, and `dist/skill-creator.skill` predated all fixes. | **M3 + M4 + M5**: Create `docs/V1_AUDIT.md` and `docs/CROSS_TESTING.md`, update `CHANGELOG.md` with `V1-01`..`V1-11` fixes, enforce independent subagent cross-testing (`Author != Cross-Tester`), and rebuild + verify `dist/skill-creator.skill`. |

---

## 5. Verification & Cross-Testing Closure

`ver_2` is only marked complete after:
1. All regressions `V1-01`–`V1-10` are covered by automated tests in `tests/test_skill_creator.py` (including CLI subprocess entrypoints, `--baseline old_skill`, `--llm-judge`, fake `agy.cmd` Windows pipe staging, mocked `google-genai`, and `install.ps1` target validation).
2. `dist/skill-creator.skill` is rebuilt after final fixes and verified via fresh-install checks into temporary `.gemini/config/plugins/` and `.agents/skills/` targets.
3. Every milestone (M1–M4) is reviewed and executed by an independent cross-tester subagent distinct from its author, with full command transcripts and exit codes logged in `docs/CROSS_TESTING.md`.
