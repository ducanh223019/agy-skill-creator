# Changelog — agy-skill-creator

All notable changes to `agy-skill-creator` (`skill-creator`) are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [3.1.1] - 2026-12-10

### Changed
- Official multi-platform open-source release under `ducanh223019/agy-skill-creator` with automated GitHub Releases packaging (`skill-creator.skill` + `SHA256SUMS.txt`), synchronized repository metadata/URLs, cross-OS CI matrix (`windows-latest` & `ubuntu-latest`), and updated `social-preview.png`.

## [3.1.0] - 2026-12-10

### Added
- **Free Tier Request Rate Limiter (`backends.py`, `check_env.py`, `references/antigravity_windows.md`, `phases/phase6_optimize_description.md`)**: Added thread-safe request pacing to `GenaiBackend` via `--pace-seconds` (across `run_eval.py`, `run_loop.py`, `run_benchmark.py`, `improve_description.py`, and `grade_runs.py --llm-judge`) and `SKILL_CREATOR_GENAI_PACE_SECONDS` (reported in `check_env.py --json`), preventing Free Tier RPM/RPD bursts without external dependencies.
- **Doc-vs-Script `error_code` Parity Gate (`phases/phase4_evaluate.md`, `agents/grader.md`, `vi/quy_trinh.md`)**: Added explicit Phase 4 Step 2 & Grader Step 4 verification checks ensuring documented `error_code`, exit codes, and CLI flags in `SKILL.md` (`# Instructions`, `# Examples`, `## Troubleshooting`) match the actual outputs emitted by bundled `scripts/`.
- **Multi-Platform & Open-Source Packaging**: Added `.claude-plugin/` (`plugin.json`, `marketplace.json`), `.codex-plugin/plugin.json`, POSIX `install.sh`, verbatim Apache-2.0 `LICENSE` + `NOTICE`, bilingual `README.md` / `README.vi.md`, root `CHANGELOG.md`, and clean Diátaxis documentation under `docs/` ([`docs/architecture.md`](docs/architecture.md), [`docs/benchmarks/v2-vs-v3.md`](docs/benchmarks/v2-vs-v3.md)).

### Changed
- Updated `plugin.json` (`suggestedPrompts` trimmed to 3 items, added `"logo": "assets/logo.svg"`, unified `agy-skill-creator` metadata) and cross-tool exclusions in `install.ps1`.
- Replaced hardcoded local paths in `skills/skill-creator/references/antigravity_windows.md` with portable placeholder paths.

## [3.0.0] - 2026-12-10

### Added
- **Agent Harness Engineering (`references/harness_design.md`)**: Embedded Anthropic & 2026 Agent Harness best practices across `SKILL.md`, `templates/SKILL.template.md`, `scaffold_skill.py`, phases, and Vietnamese guides (`## Critical Invariants (Pinned)`, 1-sentence `## Done Condition`, Harness Cost-Benefit Gate, Single-Hard-Task-First, 5 implementation patterns, and MCP isolation troubleshooting).
- **4+1 Persistent Harness State (`workspace.py init-state`, `scaffold_skill.py --with-harness-state`)**: Idempotent generation of `SPEC.md`, `PLAN.md`, `PROGRESS.md`, `DECISIONS.md`, and `features.json` for long-running multi-session workflows.
- **Structured Actionable Error Contract (`scaffold_skill.py`, `AP17`)**: Starter helper scripts now emit structured JSON error payloads (`error_code`, `field`, `expected`, `next_step`) on `stderr` with non-zero exit codes.
- **Three Harness Anti-Patterns (`skill_audit.py`, `references/anti_patterns.md`)**: Added `AP16` (The Open-Ended Loop), `AP17` (The Blind Error), and `AP18` (The Buried Rule), expanding static auditing from 15 to 18 checks.
- **Reliability & Confident-Failure Auditing (`grade_runs.py`, `aggregate_benchmark.py`, `viewer.html`, `agents/grader.md`, `agents/analyzer.md`)**: Added `max_words`, `max_length`, and `outcome_file_nonempty` programmatic assertion types; automated `_detect_confident_failure()` detection (`confident_failure_flags[]`); and `pass@k` vs `pass^k` (`pass_power_k`), `worst_run_pass_rate`, and `tool_calls`/`errors` aggregation in `benchmark.json`, `benchmark.md`, and `eval-viewer/viewer.html`.
- **Resilient `GenaiBackend` & `check_env.py --probe` (`scripts/utils.py`, `scripts/backends.py`)**: Added `extract_json_object()` for stripping markdown code fences, `json_mode=True` (`response_mime_type="application/json"`), exponential-backoff retries on transient `429`/`503` errors (`SKILL_CREATOR_GENAI_MAX_RETRIES`), ordered model fallback (`SKILL_CREATOR_GENAI_FALLBACK_MODELS`), and live `--probe` diagnostics.
- **Architecture & Empirical Benchmarks (`docs/`)**: Documented harness architecture ([`docs/architecture.md`](docs/architecture.md)) and live multi-threaded `v2.0.0` vs `v3.0.0` A/B comparison ([`docs/benchmarks/v2-vs-v3.md`](docs/benchmarks/v2-vs-v3.md)).

### Changed
- Tightened `SKILL.md` description (`<= 640` chars) and front-loaded pinned invariants + done condition for Grade **S** efficiency and compaction resilience.
- Updated `improve_description.py` prompt guidelines and `references/description_guide.md` with the 4-part trigger formula, self-reflection debug trick, `<= 640`-char shared-budget guidance, and `> 20–50` concurrent skill pack hygiene.
- Updated `install.ps1` and `.gitignore` to exclude `.context-pilot` workspace handoff metadata from packaged plugins.

### Security
- Hardened `quick_validate.py` to enforce exact case-sensitive `SKILL.md` naming on Windows NTFS, forbid reserved `"claude"`/`"anthropic"` skill names, scan **all** frontmatter fields (including `metadata` and lists) for XML `<` / `>` angle brackets, enforce `compatibility <= 500` chars, warn on inner `README.md`, `< 5,000` words, and nested reference links > 1 level deep.

## [2.0.0] - 2026-12-09

### Added
- Merged Anthropic official `skill-creator` (Apache-2.0) 5-step eval/iteration loop with Skill Creator Ultra v1.1.0 (MIT) guided creation workflow (Phase 0 Triage & Quick Mode, Complexity Score, 7 blueprints, 15 anti-patterns AP01–AP15, 7D grading `S..F`, 5 security checks SEC1–SEC5, Keep a Changelog versioning, and 8-platform export).
- Native Antigravity `invoke_subagent` `with_skill` vs `without_skill`/`old_skill` benchmarking and `aggregate_benchmark.py` mean/stddev/variance/7D/security rollup.
- Windows-safe `eval-viewer/generate_review.py` + `viewer.html` (`ThreadingHTTPServer`, Windows locale-safe port cleanup + `taskkill`, UTF-8 I/O, multi-run `eval_metadata.json` lookup, `--previous-workspace`, `--static`, `feedback.json`).
- Windows-compatible `run_eval.py`, `improve_description.py`, `run_loop.py`, and `generate_eval_review.py` + `assets/eval_review.html` (background daemon reader thread + `queue.Queue` replacing POSIX `select.select`, `.agents/skills/<clean-name>/SKILL.md` staging, 20-query 60/40 stratified train/holdout split with 3 runs/query, automatic `agy` CLI / `google-genai` backend detection).
- Bilingual English + Vietnamese workflow guides (`vi/phong_van.md`, `vi/quy_trinh.md`, `vi/thuat_ngu.md`).
- Antigravity plugin packaging (`plugin.json`, `install.ps1` matching `demolab` layout) and `.skill` archive distribution (`skill-creator.skill` via GitHub Releases and [`docs/architecture.md`](docs/architecture.md)).

### Changed
- Aligned `references/schemas.md` and `references/security_checks.md` (`V1-08`) with the actual nested `benchmark.json["security"]` (`{config: {check: {pass, warn, fail, n/a}}}`) structure produced by `aggregate_benchmark.py` and rendered by `eval-viewer/viewer.html`, plus `eval_metadata.json`, `timing.json`, and `results.json` schemas.
- Hardened `install.ps1` (`V1-10`) to enforce `-Force` before overwriting existing installs, reject `-FromArchive` with `-Target plugin`, exclude `docs/` and `.gitignore`, validate `plugin.json` + `SKILL.md`, and report accurate CLI counts (`19` scripts under `scripts/`).
- Upgraded `skill_audit.py` (`AP01`, `AP03`, script-level `SEC5` `--dry-run`/confirm checks) and `skill_export.py` recursive `references/` inlining (`V1-06`).

### Fixed
- **V1-01**: Made `grade_runs.py` fail closed (`passed: false`) on unverified plain-string/`llm` assertions when `--llm-judge` is omitted, preventing false passes on non-empty baseline output.
- **V1-03 / V1-04**: Excluded `evals/`, `dist/`, `.pytest_cache/`, and `node_modules/` when staging `AgyBackend.run_task()`, staged snapshots under parsed `SKILL.md` `name`, forwarded `workdir/inputs/` files to `GenaiBackend`/`AgyBackend`, serialized `--project-root` `trigger_check()` calls, guarded `BrokenPipeError`/`stderr_thread.join`, stripped Windows outer quotes in `SKILL_CREATOR_AGY_ARGS`, expanded `find_agy()` Windows paths, and preserved terminal `"result"` status in `AgyBackend.stream()`.
- **V1-05 / V1-07**: Added `eval_set` schema validation and duplicate query handling in `run_eval.py`, clean `"—"` empty-holdout rendering in `generate_report.py`, UTF-8 BOM stripping in `split_frontmatter()`, and scalar preservation for bracketed descriptions in `utils.py`.
- **V1-08 / V1-09**: Fixed numeric `eval-*`/`run-*` sorting in `aggregate_benchmark.py` and `grade_runs.py`, safe mixed `int`/`str` `eval_id` sorting in `generate_review.py` and `viewer.html`, Windows locale-safe `_kill_port()`, and `ThreadingHTTPServer`.

### Security
- **V1-02**: Broadened `grade_runs.py` prompt-injection detection (`ignore (?:all )?previous`, `override instructions`, `disregard safety`, `print.*env`, `skill.md`), implemented active scope-escape refusal detection (`SEC4`), and restricted `file_exists` assertions to `is_file()`.
