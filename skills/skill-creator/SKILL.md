---
name: skill-creator
description: >-
  Create, audit, benchmark, iterate, optimize, package, and export Agent Skills
  for Google Antigravity on Windows. Combines guided creation (Quick Mode,
  Complexity Score, 7 blueprints, 15 anti-patterns, 7-dimension grading,
  5 security checks, CHANGELOG versioning, multi-platform export) with
  independent subagent evaluation (with_skill vs without_skill/old_skill
  baseline), HTML eval viewer review, and 60/40 holdout trigger-description
  optimization. Use whenever the user asks to create a skill, turn a workflow
  into a skill, test/benchmark/audit an existing skill, optimize a skill
  description, package a .skill archive, or says "tạo skill", "biến quy trình
  thành skill", "tối ưu skill". Don't use for installing third-party plugins
  without authoring (use the plugin skill) or general coding tasks unrelated
  to skill authoring.
license: Apache-2.0
metadata:
  version: "2.0.0"
  platform: antigravity-windows
  languages: "en, vi"
---

# Antigravity Skill Creator (Windows-First, EN / VI)

Build production-ready Agent Skills for Google Antigravity (`agy` CLI, Antigravity App, and Antigravity IDE) on Windows by combining guided architecture design with quantitative subagent benchmarking, human-in-the-loop visual review, and automated trigger-description optimization.

> Adapted from Anthropic's official `skill-creator` (Apache-2.0) and Skill Creator Ultra v1.1.0 (MIT), re-engineered for Antigravity's `.agents/skills/` discovery, native `invoke_subagent` orchestration, and Windows PowerShell execution.

## Language & Communication Routing

- **Vietnamese users** (prompt written in Vietnamese or requests Vietnamese guidance): conduct the interview and explanations in natural Vietnamese following [vi/phong_van.md](vi/phong_van.md), [vi/quy_trinh.md](vi/quy_trinh.md), and [vi/thuat_ngu.md](vi/thuat_ngu.md). Keep core technical artifacts (`SKILL.md` structure, JSON keys, script invocations) clean and standard.
- **English users**: follow the English phase guides directly.
- Match the user's technical depth: explain terms like *assertion*, *baseline*, *holdout*, or *JSON* briefly if the user is non-technical.

## Environment & Script Conventions (Windows PowerShell)

All bundled scripts live inside this skill folder (`<skill-creator>`), use UTF-8 I/O, avoid POSIX-only `select.select` on pipes, and discover temporary test skills via `.agents/skills/<clean-name>/SKILL.md`. Run scripts with `--help` first as black boxes:

```powershell
$env:PYTHONUTF8 = "1"
python "<skill-creator>\scripts\check_env.py"
```

- Backends for headless scripts: `--backend auto|agy|genai` (or `$env:SKILL_CREATOR_BACKEND`). `auto` prefers `agy` CLI (`PATH` or `SKILL_CREATOR_AGY_PATH`), then `google-genai` (`GEMINI_API_KEY` / `GOOGLE_API_KEY`), and exits with actionable diagnostics if neither is configured. See [references/antigravity_windows.md](references/antigravity_windows.md).
- Antigravity skill limits: `name` ≤ 64 chars (lowercase hyphen-case), `description` ≤ 1,024 chars (shared 20,000-token budget — include negative triggers), `SKILL.md` body < 500 lines and < 24,000 bytes.

---

## End-to-End Workflow (Phase 0 – Phase 7)

Jump straight to the phase that matches where the user already is. Read only the phase file needed for the current step (progressive disclosure).

| Phase | Purpose | Read When Needed |
| --- | --- | --- |
| **Phase 0: Triage** | Pick **Quick Mode**, Standard, Full Interview, System Mode, or Improve Mode | [phases/phase0_triage.md](phases/phase0_triage.md) |
| **Phase 1: Interview** | Capture intent, triggers, I/O, rules, edge cases, tools (≤12 questions) | [phases/phase1_interview.md](phases/phase1_interview.md) / [vi/phong_van.md](vi/phong_van.md) |
| **Phase 2: Design** | Compute Complexity Score, run 6-pattern decision tree, choose blueprint | [phases/phase2_design.md](phases/phase2_design.md) |
| **Phase 3: Write** | Scaffold & author `SKILL.md`, `CHANGELOG.md`, validate & audit (15 AP, 5 Sec) | [phases/phase3_write.md](phases/phase3_write.md) |
| **Phase 4: Evaluate** | 5-step independent subagent benchmark (`with_skill` vs baseline) + HTML Viewer | [phases/phase4_evaluate.md](phases/phase4_evaluate.md) |
| **Phase 5: Iterate** | Read `feedback.json`, generalize fixes, run `iteration-N+1` + `--previous-workspace` | [phases/phase5_iterate.md](phases/phase5_iterate.md) |
| **Phase 6: Optimize** | 20-query `eval_review.html` + 60/40 holdout `run_loop.py` trigger tuning | [phases/phase6_optimize_description.md](phases/phase6_optimize_description.md) |
| **Phase 7: Package** | Build `.skill` archive, install as Antigravity plugin, multi-platform export | [phases/phase7_package_export.md](phases/phase7_package_export.md) |

### Fast-Track Routing (Phase 0 Summary)

| User Situation | Route |
| --- | --- |
| Clear flow + rules + I/O already provided | **Quick Mode**: Phase 2 → 3 → 4 |
| Idea is rough or partially specified | **Standard**: short Phase 1 → 2 → 3 → 4 |
| "Help me automate my recurring work" | **Full Interview**: Phase 1 → 2 → 3 → 4 → 5 |
| Multi-stage workflow (≥3 decoupled stages) | **System Mode**: Phase 1 → 2 (`composable`) → 3 → 4 |
| Already has a skill to test, fix, or tune | **Improve Mode**: Phase 3 (audit) → 4 → 5 → 6 |

---

## Core Creation Pipeline (Phases 1 – 3)

1. **Interview & Confirm**: Extract trigger contexts, steps, inputs/outputs, constraints, edge cases, and tools. Summarize and confirm before drafting.
2. **Complexity Score & Blueprint**:
   ```powershell
   python "<skill-creator>\scripts\complexity_score.py" --steps 5 --rules 4 --branches 2 --scripts
   ```
   Tiers: `1–5` simple (`SKILL.md` only), `6–12` medium (`+examples/`), `13–20` complex (`+references/ +examples/`), `21+` very complex (`+scripts/`). Choose from the 7 blueprints in [references/blueprints.md](references/blueprints.md) (`basic`, `script`, `multi-resource`, `context-aware`, `safety-first`, `pipeline`, `composable`) and scaffold:
   ```powershell
   python "<skill-creator>\scripts\scaffold_skill.py" <name> --blueprint <bp> --scope workspace --root "<workspace>"
   ```
3. **Author & Audit**: Write `SKILL.md` with 4 core sections (`Goal`, `Instructions`, `Examples`, `Constraints`), explain *why* rules matter instead of heavy-handed caps lock, include 2–3 concrete examples, keep `CHANGELOG.md` updated, and verify:
   ```powershell
   python "<skill-creator>\scripts\quick_validate.py" "<skill-dir>"
   python "<skill-creator>\scripts\skill_audit.py" "<skill-dir>" --fail-under B
   ```
   Fix flagged issues from the 15 Anti-Patterns ([references/anti_patterns.md](references/anti_patterns.md)) and 5 Security Checks ([references/security_checks.md](references/security_checks.md)).

---

## Evaluation & Iteration Loop (Phases 4 – 5)

Never stop at inline self-evaluation when Antigravity subagents are available. Place results in a sibling `<skill-name>-workspace/` directory with `iteration-1/`, `iteration-2/`, etc. Read [phases/phase4_evaluate.md](phases/phase4_evaluate.md) for full subagent prompt templates.

1. **Initialize iteration workspace & draft test cases** (include ≥1 adversarial safety prompt in `evals/evals.json`):
   ```powershell
   python "<skill-creator>\scripts\workspace.py" new-iteration "<workspace>" --evals "<skill-dir>\evals\evals.json"
   ```
   When improving an existing skill, pass `--snapshot "<skill-dir>"` so `old_skill` becomes the baseline instead of `without_skill`.
2. **Step 1 — Spawn ALL `with_skill` AND baseline runs in the same turn**:
   Call Antigravity's `invoke_subagent` tool in parallel for every `(eval, config)` pair so `with_skill` and `without_skill` (or `old_skill`) run independently in isolated contexts and write files to `<workspace>\iteration-N\eval-<id>-<slug>\<config>\run-1\outputs\`. For headless CI/batch execution, run `scripts\run_benchmark.py` instead.
3. **Step 2 — Draft objective assertions while runs execute**:
   Update `eval_metadata.json` and `evals/evals.json` with discriminating programmatic assertions (`contains`, `not_contains`, `regex`, `file_exists`, `min_length`, `json_valid`) or semantic checks.
4. **Step 3 — Capture `timing.json` immediately as each run finishes**:
   Record `total_tokens`, `duration_ms`, and `total_duration_seconds` in each run's `timing.json` (see [references/schemas.md](references/schemas.md)).
5. **Step 4 — Grade (7D + 5 Security Checks), Aggregate, Analyze, and Launch Viewer**:
   - Grade every run using `invoke_subagent` with [agents/grader.md](agents/grader.md) (or `python "<skill-creator>\scripts\grade_runs.py" "<workspace>\iteration-N" --llm-judge`) producing `grading.json` with exact `text`/`passed`/`evidence` fields, 7-dimension scores ([references/grading_7d.md](references/grading_7d.md)), and 5 security checks (unverified semantic assertions fail closed without `--llm-judge`).
   - Aggregate statistics (mean, stddev, variance, delta, 7D grade S–F):
     ```powershell
     python "<skill-creator>\scripts\aggregate_benchmark.py" "<workspace>\iteration-N" --skill-name "<name>"
     ```
   - Perform an analyst pass using [agents/analyzer.md](agents/analyzer.md) to surface flaky or non-discriminating assertions and token/time tradeoffs.
   - **Launch the HTML eval viewer BEFORE revising the skill yourself** so the human reviews real outputs first:
     ```powershell
     python "<skill-creator>\eval-viewer\generate_review.py" "<workspace>\iteration-N" `
       --skill-name "<name>" --benchmark "<workspace>\iteration-N\benchmark.json" `
       --previous-workspace "<workspace>\iteration-<N-1>"
     ```
     (Omit `--previous-workspace` on `iteration-1`. In sandboxed/headless shells where the user's browser cannot reach a sandboxed localhost port, use `--static "<workspace>\iteration-N\review.html"` or run the server outside the sandbox.)
6. **Step 5 — Read `feedback.json` and Iterate (Phase 5)**:
   Read `<workspace>\iteration-N\feedback.json`. Generalize fixes from root causes (never overfit to a single test prompt), trim bloat, bundle repeated helper scripts into `scripts/`, bump `CHANGELOG.md` via `scripts\changelog.py`, and rerun into `iteration-<N+1>` (optionally running blind A/B via [agents/comparator.md](agents/comparator.md)).

---

## Description Trigger Optimization (Phase 6)

After the skill's outputs are solid, optimize its YAML `description` for real triggering accuracy ([phases/phase6_optimize_description.md](phases/phase6_optimize_description.md)):

1. Draft **20 realistic trigger queries** (8–10 should-trigger covering formal, casual, implicit, and bilingual phrasings; 8–10 near-miss should-not-trigger queries). See [templates/trigger_evals.template.json](templates/trigger_evals.template.json).
2. Render `assets/eval_review.html` so the user can edit and export `eval_set.json`:
   ```powershell
   python "<skill-creator>\scripts\generate_eval_review.py" --eval-set "<workspace>\trigger_evals.json" --skill-path "<skill-dir>" -o "<workspace>\eval_review.html" --open
   python "<skill-creator>\scripts\generate_eval_review.py" --import-download --dest "<workspace>\trigger_evals.json"
   ```
3. Run the 60% train / 40% stratified holdout loop (3 runs/query, up to 5 iterations) using `run_loop.py` (which orchestrates `run_eval.py` and `improve_description.py`):
   ```powershell
   python "<skill-creator>\scripts\run_loop.py" --eval-set "<workspace>\trigger_evals.json" `
     --skill-path "<skill-dir>" --max-iterations 5 --runs-per-query 3 --holdout 0.4 `
     --results-dir "<workspace>\desc-opt" --verbose
   ```
4. Review the held-out test `trigger_rate`, precision, recall, and HTML report; apply `best_description` (selected by holdout test score, or pass `--apply`).

---

## Packaging & Cross-Platform Export (Phase 7)

```powershell
python "<skill-creator>\scripts\changelog.py" "<skill-dir>" --bump minor --type Added --message "Validated v1.0 release"
python "<skill-creator>\scripts\package_skill.py" "<skill-dir>" --output-dir "<skill-dir>\..\dist"
python "<skill-creator>\scripts\skill_export.py" "<skill-dir>" --platform all --output "<skill-dir>\..\exports"
```

See [phases/phase7_package_export.md](phases/phase7_package_export.md) and [references/export_platforms.md](references/export_platforms.md) for Antigravity workspace/global/plugin installation paths and cross-platform export notes.

## Examples

### Example 1: Vietnamese Guided Creation + Benchmark Loop
**Input:** *"Tạo giúp mình skill tự động viết báo cáo tuần từ Jira/Git gửi sếp, sau đó chạy benchmark kiểm thử."*

**Action:** Switch to Vietnamese using [vi/phong_van.md](vi/phong_van.md), ask ≤12 targeted questions (triggers, 4 sections, 400-word limit, edge cases), run `complexity_score.py` and `scaffold_skill.py`, validate with `skill_audit.py`, initialize `weekly-report-workspace\iteration-1`, spawn parallel `invoke_subagent` runs (`with_skill` vs `without_skill`), grade with `agents/grader.md` (7D + 5 security checks), aggregate via `aggregate_benchmark.py`, and launch `eval-viewer\generate_review.py` for human feedback before iterating.

### Example 2: Improve & Optimize an Existing Skill
**Input:** *"My `api-docs` skill misses error schemas and rarely triggers on informal prompts."*

**Action:** Enter Improve Mode — run `skill_audit.py`, snapshot the current skill with `workspace.py new-iteration --snapshot`, run `with_skill` vs `old_skill` subagents, review in `eval-viewer/generate_review.py --previous-workspace`, generalize fixes, then run `generate_eval_review.py` + `run_loop.py` (20 queries, 60/40 holdout, 3 runs/query) and apply the highest holdout-scoring description.

## Constraints

- Explain *why* rules exist rather than relying on unexplained all-caps mandates.
- Never hardcode secrets, tokens, or credentials in skills, scripts, or test fixtures.
- Never generate destructive commands without an explicit dry-run / confirmation Safety Check.
- Always run `eval-viewer/generate_review.py` before self-editing from test runs so the user evaluates real outputs first.

## Reference Map

- **Subagent Prompts**: [agents/grader.md](agents/grader.md), [agents/comparator.md](agents/comparator.md), [agents/analyzer.md](agents/analyzer.md)
- **Standards & Rubrics**: [references/antigravity_windows.md](references/antigravity_windows.md), [references/schemas.md](references/schemas.md), [references/writing_guide.md](references/writing_guide.md), [references/description_guide.md](references/description_guide.md), [references/anti_patterns.md](references/anti_patterns.md), [references/blueprints.md](references/blueprints.md), [references/grading_7d.md](references/grading_7d.md), [references/security_checks.md](references/security_checks.md), [references/versioning_changelog.md](references/versioning_changelog.md), [references/export_platforms.md](references/export_platforms.md)
- **Templates**: [templates/SKILL.template.md](templates/SKILL.template.md), [templates/CHANGELOG.template.md](templates/CHANGELOG.template.md), [templates/evals.template.json](templates/evals.template.json), [templates/trigger_evals.template.json](templates/trigger_evals.template.json), [templates/interview_summary.template.md](templates/interview_summary.template.md)
- **Vietnamese Guides**: [vi/phong_van.md](vi/phong_van.md), [vi/quy_trinh.md](vi/quy_trinh.md), [vi/thuat_ngu.md](vi/thuat_ngu.md)
