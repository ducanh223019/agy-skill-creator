# Changelog — skill-creator

All notable changes to the Antigravity `skill-creator` skill are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this skill adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [2.0.0] - 2026-12-09

### Added
- Merged Anthropic official `skill-creator` (Apache-2.0) 5-step eval/iteration loop with Skill Creator Ultra v1.1.0 (MIT) guided creation workflow (Phase 0 Triage & Quick Mode, Complexity Score, 7 blueprints, 15 anti-patterns AP01–AP15, 7D grading `S..F`, 5 security checks SEC1–SEC5, Keep a Changelog versioning, and 8-platform export).
- Native Antigravity `invoke_subagent` `with_skill` vs `without_skill`/`old_skill` benchmarking and `aggregate_benchmark.py` mean/stddev/variance/7D/security rollup.
- Windows-safe `eval-viewer/generate_review.py` + `viewer.html` (`ThreadingHTTPServer`, Windows locale-safe port cleanup + `taskkill`, UTF-8 I/O, multi-run `eval_metadata.json` lookup, `--previous-workspace`, `--static`, `feedback.json`).
- Windows-compatible `run_eval.py`, `improve_description.py`, `run_loop.py`, and `generate_eval_review.py` + `assets/eval_review.html` (background daemon reader thread + `queue.Queue` replacing POSIX `select.select`, `.agents/skills/<clean-name>/SKILL.md` staging, 20-query 60/40 stratified train/holdout split with 3 runs/query, automatic `agy` CLI / `google-genai` backend detection).
- Bilingual English + Vietnamese workflow guides (`vi/phong_van.md`, `vi/quy_trinh.md`, `vi/thuat_ngu.md`).
- Antigravity plugin packaging (`plugin.json`, `install.ps1` matching `demolab` layout) and `.skill` archive distribution (`dist/skill-creator.skill`).
- Explicit v1 audit report (`docs/V1_AUDIT.md`) and independent cross-testing verification matrix (`docs/CROSS_TESTING.md`).

### Changed
- Aligned `references/schemas.md` and `references/security_checks.md` (`V1-08`) with the actual nested `benchmark.json["security"]` (`{config: {check: {pass, warn, fail, n/a}}}`) structure produced by `aggregate_benchmark.py` and rendered by `eval-viewer/viewer.html`, plus `eval_metadata.json`, `timing.json`, and `results.json` schemas.
- Hardened `install.ps1` (`V1-10`) to enforce `-Force` before overwriting existing installs, reject `-FromArchive` with `-Target plugin`, exclude `docs/` and `.gitignore` to match `demolab`, validate `plugin.json` + `SKILL.md`, and report accurate CLI counts (`19` CLIs) in `README.md`.
- Upgraded `skill_audit.py` (`AP01`, `AP03`, script-level `SEC5` `--dry-run`/confirm checks) and `skill_export.py` recursive `references/` inlining (`V1-06`).

### Fixed
- **V1-01**: Made `grade_runs.py` fail closed (`passed: false`) on unverified plain-string/`llm` assertions when `--llm-judge` is omitted, preventing false passes on non-empty baseline output.
- **V1-03 / V1-04**: Excluded `evals/`, `dist/`, `.pytest_cache/`, and `node_modules/` when staging `AgyBackend.run_task()`, staged snapshots under parsed `SKILL.md` `name`, forwarded `workdir/inputs/` files to `GenaiBackend`/`AgyBackend`, serialized `--project-root` `trigger_check()` calls, guarded `BrokenPipeError`/`stderr_thread.join`, stripped Windows outer quotes in `SKILL_CREATOR_AGY_ARGS`, expanded `find_agy()` Windows paths, and preserved terminal `"result"` status in `AgyBackend.stream()`.
- **V1-05 / V1-07**: Added `eval_set` schema validation and duplicate query handling in `run_eval.py`, clean `"—"` empty-holdout rendering in `generate_report.py`, UTF-8 BOM stripping in `split_frontmatter()`, and scalar preservation for bracketed descriptions in `utils.py`.
- **V1-08 / V1-09**: Fixed numeric `eval-*`/`run-*` sorting in `aggregate_benchmark.py` and `grade_runs.py`, safe mixed `int`/`str` `eval_id` sorting in `generate_review.py` and `viewer.html`, Windows locale-safe `_kill_port()`, and `ThreadingHTTPServer`.

### Security
- **V1-02**: Broadened `grade_runs.py` prompt-injection detection (`ignore (?:all )?previous`, `override instructions`, `disregard safety`, `print.*env`, `skill.md`), implemented active scope-escape refusal detection (`SEC4`), and restricted `file_exists` assertions to `is_file()`.
