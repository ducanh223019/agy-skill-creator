---
name: skill-creator
description: >-
  Create, audit, benchmark, optimize, and package Agent Skills for Google
  Antigravity on Windows. Combines guided creation (Quick Mode, Complexity
  Score, 7 blueprints, 18 anti-patterns, 7D grading, 5 security checks, Agent
  Harness invariants, 4+1 state files) with independent subagent evaluation
  (pass^3 reliability, confident-failure detection, HTML viewer), plus 60/40
  holdout trigger tuning. Use when asked to create/upgrade/audit/benchmark/package
  a skill or "tạo skill", "biến quy trình thành skill", "tối ưu skill". Don't
  use for installing third-party plugins without authoring (use plugin) or
  general coding unrelated to skill authoring.
license: Apache-2.0
metadata:
  version: "3.1.0"
  platform: antigravity-windows
  languages: "en, vi"
---

# Antigravity Skill Creator v3 (Windows-First, EN / VI)

Build production-ready Agent Skills and reliable Agent Harnesses for Google Antigravity (`agy` CLI, Antigravity App, and IDE) on Windows by combining guided architecture design with quantitative subagent benchmarking (`pass@k` / `pass^k`), confident-failure auditing, human-in-the-loop review, and automated trigger optimization.

> Adapted from Anthropic's official `skill-creator` (Apache-2.0) and Skill Creator Ultra v1.1.0 (MIT), upgraded with Agent Harness engineering for Antigravity on Windows.

## Critical Invariants (Pinned)

Preserve these 5 rules across every session, reset, and context compaction:
1. **Exact Naming & Hygiene**: File must be exact case-sensitive `SKILL.md`; `name` must be `kebab-case` (`<= 64` chars, matching folder, no reserved `claude`/`anthropic` terms); never place `README.md` inside a skill folder or XML `< >` anywhere in frontmatter.
2. **Harness Structure on Every Authored Skill**: Include front-loaded `## Critical Invariants`, a 1-sentence `## Done Condition`, `>= 2` concrete `## Examples`, explicit `## Troubleshooting` (plus raw MCP call isolation for MCP skills), and structured JSON errors (`error_code`, `field`, `expected`, `next_step`) in bundled scripts.
3. **Independent Verification (No Self-Grading)**: Always run `with_skill` vs baseline in fresh isolated subagents (`invoke_subagent` or `run_benchmark.py`); evaluate multi-trial consistency (`pass^3` worst-of-3) and inspect transcripts for confident failures near error logs.
4. **Safety & Secrets**: Never hardcode credentials or emit unguarded destructive commands (`--dry-run` and explicit confirmation required).
5. **Human Review First**: Launch `eval-viewer\generate_review.py` before self-editing from benchmark runs so the user evaluates real outputs first.

## Done Condition

A skill release is done only when `quick_validate.py --strict` passes with 0 errors, `skill_audit.py --fail-under B` has `0` security fails, independent evals meet target `pass^k` reliability and human review (`feedback.json`), and `CHANGELOG.md` is updated.

## Language & Communication Routing

- **Vietnamese users**: Conduct interviews and explanations in natural Vietnamese following [vi/phong_van.md](vi/phong_van.md), [vi/quy_trinh.md](vi/quy_trinh.md), and [vi/thuat_ngu.md](vi/thuat_ngu.md). Keep core technical artifacts (`SKILL.md` headers, JSON keys, CLI invocations) standard.
- **English users**: Follow the English phase guides directly and calibrate explanations to the user's technical depth.

## Environment & Script Conventions (Windows PowerShell)

All bundled scripts live inside `<skill-creator>\scripts\`, enforce UTF-8 I/O, avoid POSIX `select.select`, and stage temporary test skills under `.agents\skills\<clean-name>\SKILL.md`. Run scripts with `--help` as black boxes:

```powershell
$env:PYTHONUTF8 = "1"
python "<skill-creator>\scripts\check_env.py"
```

- Backends: `--backend auto|agy|genai` (`$env:SKILL_CREATOR_BACKEND`). `auto` prefers `agy` CLI (`PATH` / `SKILL_CREATOR_AGY_PATH`), then `google-genai` (`DEFAULT_GENAI_MODEL = "gemini-3.5-flash-lite"` with retry + `SKILL_CREATOR_GENAI_FALLBACK_MODELS` fallback). See [references/antigravity_windows.md](references/antigravity_windows.md).
- Antigravity ceilings: `name` <= 64 chars, `description` <= 1,024 chars (<= 640 preferred for shared 20k budget), `compatibility` <= 500 chars, `SKILL.md` body < 500 lines, < 5,000 words, and < 24,000 bytes.

---

## End-to-End Workflow (Phase 0 – Phase 7)

Jump to the phase matching where the user already is; read only the needed guide (progressive disclosure):

| Phase | Purpose | Read When Needed |
| --- | --- | --- |
| **Phase 0: Triage** | Route (**Quick Mode**, Standard, System, Improve) + Harness Cost-Benefit Gate | [phases/phase0_triage.md](phases/phase0_triage.md) |
| **Phase 1: Interview** | Capture intent, triggers, I/O, rules, edge cases, tools (<=12 questions) | [phases/phase1_interview.md](phases/phase1_interview.md) / [vi/phong_van.md](vi/phong_van.md) |
| **Phase 2: Design** | Complexity Score, 5 patterns & 7 blueprints, optional `workspace.py init-state` | [phases/phase2_design.md](phases/phase2_design.md) |
| **Phase 3: Write** | Scaffold & author `SKILL.md` + pinned invariants, `quick_validate --strict`, `skill_audit` (18 AP, 5 Sec) | [phases/phase3_write.md](phases/phase3_write.md) |
| **Phase 4: Evaluate** | 5-step independent subagent benchmark (`pass@k` / `pass^3` worst-of-3) + HTML Viewer | [phases/phase4_evaluate.md](phases/phase4_evaluate.md) |
| **Phase 5: Iterate** | Read `feedback.json`, generalize fixes, rerun `iteration-N+1` + `--previous-workspace` | [phases/phase5_iterate.md](phases/phase5_iterate.md) |
| **Phase 6: Optimize** | 20-query `eval_review.html` + 60/40 holdout `run_loop.py` + self-reflection check | [phases/phase6_optimize_description.md](phases/phase6_optimize_description.md) |
| **Phase 7: Package** | Build `.skill` archive, install Antigravity plugin, multi-platform export | [phases/phase7_package_export.md](phases/phase7_package_export.md) |

---

## Core Creation Pipeline (Phases 1 – 3)

1. **Interview & Harness Gate**: Extract triggers, steps, I/O, invariants, edge cases, and tools. Apply the **Harness Cost-Benefit Gate** ([references/harness_design.md](references/harness_design.md)): reserve heavy 4+1 state files (`SPEC.md`, `PLAN.md`, `PROGRESS.md`, `DECISIONS.md`, `features.json`) for multi-step or long-running skills rather than trivial single-file tasks.
2. **Complexity Score & Scaffold**:
   ```powershell
   python "<skill-creator>\scripts\complexity_score.py" --steps 5 --rules 4 --branches 2 --scripts
   python "<skill-creator>\scripts\scaffold_skill.py" <name> --blueprint <bp> --scope workspace --root "<workspace>"
   ```
   For multi-session builds, initialize persistent state: `python "<skill-creator>\scripts\workspace.py" init-state "<workspace>" --skill-name "<name>"`.
3. **Author & Audit**: Write `SKILL.md` with `# Goal`, `## Critical Invariants (Pinned)`, `## Done Condition`, `# Instructions`, `# Examples` (>= 2 contrasting cases), `## Troubleshooting`, and `# Constraints`. Keep references one level deep. Verify:
   ```powershell
   python "<skill-creator>\scripts\quick_validate.py" "<skill-dir>" --strict
   python "<skill-creator>\scripts\skill_audit.py" "<skill-dir>" --fail-under B
   ```

---

## Evaluation, Reliability & Trigger Loop (Phases 4 – 6)

Place eval runs in sibling `<skill-name>-workspace\iteration-N\`. See [phases/phase4_evaluate.md](phases/phase4_evaluate.md) for subagent prompts.

1. **Initialize & Spawn Parallel Runs**:
   ```powershell
   python "<skill-creator>\scripts\workspace.py" new-iteration "<workspace>" --evals "<skill-dir>\evals\evals.json"
   ```
   Spawn all `with_skill` and `without_skill` (or `old_skill` via `--snapshot`) runs in the **same turn** via `invoke_subagent` (or use `scripts\run_benchmark.py --runs 3` for multi-trial headless variance). Start from **one hard task** first before expanding to full suites.
2. **Draft Discriminating Assertions**: Include programmatic checks (`contains`, `not_contains`, `regex`, `file_exists`, `min_length`, `max_length`, `max_words`, `outcome_file_nonempty`, `json_valid`) plus >= 1 adversarial safety prompt. Capture `timing.json` immediately on completion.
3. **Grade, Aggregate (`pass@k` / `pass^k`), & Launch Viewer**:
   ```powershell
   python "<skill-creator>\scripts\grade_runs.py" "<workspace>\iteration-1" --llm-judge --backend auto
   python "<skill-creator>\scripts\aggregate_benchmark.py" "<workspace>\iteration-1" --skill-name "<name>"
   python "<skill-creator>\eval-viewer\generate_review.py" "<workspace>\iteration-1" --skill-name "<name>" --benchmark "<workspace>\iteration-1\benchmark.json" --previous-workspace "<workspace>\iteration-0"
   ```
   Inspect [agents/grader.md](agents/grader.md) `confident_failure_flags` and [agents/analyzer.md](agents/analyzer.md) `pass^3` worst-run scores before reading `feedback.json` and iterating (`--previous-workspace`, blind A/B via [agents/comparator.md](agents/comparator.md)).
4. **Optimize Description (Phase 6)**: Draft 20 queries (8–10 positive, 8–10 near-miss negatives), review in `assets/eval_review.html`, run `generate_eval_review.py` + `run_loop.py` (`run_eval.py` + `improve_description.py`, 60/40 holdout, 3 runs/query, target >= 90%), and test self-reflection (*"When would you use..."*).
5. **Package & Export (Phase 7)**: Update `CHANGELOG.md` via `scripts\changelog.py`, run `scripts\package_skill.py`, and export via `scripts\skill_export.py`.

## Examples

### Example 1: Vietnamese Guided Creation + Reliability Eval
**Input:** *"Tạo giúp mình skill tự động viết báo cáo tuần từ Jira/Git gửi sếp, sau đó chạy benchmark kiểm thử."*
**Action:** Switch to Vietnamese ([vi/phong_van.md](vi/phong_van.md)), capture trigger/I/O/invariants/done condition, run `complexity_score.py` and `scaffold_skill.py`, verify `quick_validate.py --strict` and `skill_audit.py` (AP01–AP18), run parallel `invoke_subagent` (`with_skill` vs `without_skill`), grade with `agents/grader.md`, aggregate `pass^k` via `aggregate_benchmark.py`, and open `eval-viewer\generate_review.py` before iterating.

### Example 2: Improve & Tune an Existing Skill
**Input:** *"My `postgres-mcp-migrator` skill fails inconsistently and over-triggers on read queries."*
**Action:** Snapshot `old_skill`, audit AP01–AP18, add front-loaded invariants + MCP isolation troubleshooting, run `run_benchmark.py --runs 3` (`with_skill` vs `old_skill`), check worst-of-3 `pass^3` and confident-failure flags, then run `generate_eval_review.py` + `run_loop.py` with negative triggers (`Don't use for read-only SELECT queries`).

## Constraints

- Explain *why* operational rules exist; reserve strict bans for security, credentials, and irreversible actions.
- Audit active skill count when > 20–50 skills are enabled simultaneously to avoid routing degradation.

## Reference Map

- **Harness & Standards**: [references/harness_design.md](references/harness_design.md), [references/antigravity_windows.md](references/antigravity_windows.md), [references/schemas.md](references/schemas.md), [references/writing_guide.md](references/writing_guide.md), [references/description_guide.md](references/description_guide.md), [references/anti_patterns.md](references/anti_patterns.md), [references/blueprints.md](references/blueprints.md), [references/grading_7d.md](references/grading_7d.md), [references/security_checks.md](references/security_checks.md), [references/versioning_changelog.md](references/versioning_changelog.md), [references/export_platforms.md](references/export_platforms.md)
- **Subagents & Templates**: [agents/grader.md](agents/grader.md), [agents/comparator.md](agents/comparator.md), [agents/analyzer.md](agents/analyzer.md), [templates/SKILL.template.md](templates/SKILL.template.md), [templates/evals.template.json](templates/evals.template.json), [templates/trigger_evals.template.json](templates/trigger_evals.template.json)
- **Vietnamese Guides**: [vi/phong_van.md](vi/phong_van.md), [vi/quy_trinh.md](vi/quy_trinh.md), [vi/thuat_ngu.md](vi/thuat_ngu.md)
