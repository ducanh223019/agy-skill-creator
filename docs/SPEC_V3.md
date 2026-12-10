# `skill-creator` v3.0.0 Specification & Traceability Matrix (`SPEC_V3.md`)

- **Date:** `2026-12-10`
- **Baseline:** `v2.0.0` (`ff868f2`, preserved in detached worktree during A/B benchmarking)
- **Target Version:** `3.0.0` (`d:\Skill Antigravity`)
- **Primary Research Basis:** `docs/RESEARCH_SYNTHESIS.md`

---

## 1. Upgrade Goals & Non-Goals

### Goals
1. Embed **Agent Harness engineering** (pinned invariants, 1-sentence done conditions, structured actionable errors, 4+1 persistent state files, cost-benefit gating) directly into how `skill-creator` designs, scaffolds, audits, and evaluates new skills.
2. Upgrade evaluation rigor from single-pass / average-only checks to **reliability & outcome verification** (`pass@k` vs `pass^k` / worst-of-k, outcome file assertions, word/length bounds, and automated **confident-failure detection**).
3. Harden `GenaiBackend` for real-world Gemini API behavior (JSON fence stripping + `response_mime_type`, transient `503`/`429` backoff retry, and ordered model fallback).
4. Enforce PDF #1 and `agentskills.io` structural/security compliance on Windows (case-sensitive `SKILL.md` check, XML `< >` scan across all frontmatter fields, reserved `claude`/`anthropic` name ban, `compatibility <= 500`, `< 5,000`-word ceiling, no `README.md` inside skill folders, one-level-deep reference links).

### Non-Goals
- Breaking existing v2 CLI flags or `grading.json` / `benchmark.json` keys (all schema additions are strictly additive).
- Forcing `gemini-4-hydrogen` as an unconditional default on 5-RPM Free Tier keys.
- Copying third-party repo prompts verbatim without adapting to Antigravity Windows semantics.

---

## 2. Traceability Matrix (`R-01` – `R-18`)

| ID | Source Technique & Citation | Concrete `v3.0.0` Implementation | Target File(s) | Verification Gate |
|---|---|---|---|---|
| **R-01** | Empirical 29-model probe (`BASELINE_V2.md`): `gemini-3.5-flash-lite` reliable (6/6) but emits ```` ```json ```` fences; `gemini-4-hydrogen` hits `503`/`429` (5 RPM); `gemin-hydrogen` 404 | Keep `DEFAULT_GENAI_MODEL = "gemini-3.5-flash-lite"`; add `extract_json_object()`, `json_mode=True` (`response_mime_type`), transient `503`/`429` exponential backoff retry, and `SKILL_CREATOR_GENAI_FALLBACK_MODELS` fallback chain + `check_env.py --probe` | `scripts/utils.py`, `scripts/backends.py`, `scripts/check_env.py`, `references/antigravity_windows.md` | Unit tests (`TestV3HarnessAndReliabilityUpgrades`) + Live Suite 4 |
| **R-02** | PDF #1 (Doc pp. 10, 20, 25, 30–31) + `agentskills.io`: exact `SKILL.md` casing, no `claude`/`anthropic` names, no `< >` anywhere in YAML, `compatibility <= 500`, no `README.md` inside skill dir, `< 5,000` words, 1-level-deep refs | Enforce all checks in `quick_validate.py` (NTFS real casing inspection, recursive frontmatter XML scan, reserved name error, compatibility cap, README/word-count/ref-depth warnings) | `scripts/quick_validate.py`, `phases/phase3_write.md`, `references/description_guide.md` | Unit tests + `quick_validate.py --strict` |
| **R-03** | PDF #2 Decision 3 (pp. 4–5): **Pin mandatory rules** at top & external file (0% vs 30–59% violation after compaction) | Add `## Critical Invariants (Pinned)` right after header in `SKILL.md`, `templates/SKILL.template.md`, `scaffold_skill.py`, and flag buried rules via **AP18 (The Buried Rule)** | `SKILL.md`, `templates/SKILL.template.md`, `scripts/scaffold_skill.py`, `scripts/skill_audit.py`, `references/anti_patterns.md` | `skill_audit.py` AP18 test + Live Suite 1/2 A/B |
| **R-04** | PDF #2 Decision 1 (pp. 3–4): **1-sentence Done Condition** + hard bounds + verification step | Add `## Done Condition` to `SKILL.md`, `templates/SKILL.template.md`, `scaffold_skill.py`, and flag open-ended skills via **AP16 (The Open-Ended Loop)** | `SKILL.md`, `templates/SKILL.template.md`, `scripts/scaffold_skill.py`, `scripts/skill_audit.py`, `references/anti_patterns.md` | `skill_audit.py` AP16 test + Live Suite 1/2 A/B |
| **R-05** | PDF #2 Decision 2 (p. 4): **Structured actionable errors** (`error_code`, `field`, `expected`, `next_step`) + PDF #1 MCP isolation (p. 26) | Upgrade `scaffold_skill.py` `_starter_script()` to emit structured JSON error payloads on stderr; document structured errors & MCP isolation; add **AP17 (The Blind Error)** | `scripts/scaffold_skill.py`, `scripts/skill_audit.py`, `references/anti_patterns.md`, `references/writing_guide.md` | `skill_audit.py` AP17 test + Live Suite 1 Case 1 & 3 |
| **R-06** | PDF #2 Decision 4 (p. 5) + Anthropic *Long-Running Harnesses*: **4+1 Persistent State Files** (`SPEC.md`, `PLAN.md`, `PROGRESS.md`, `DECISIONS.md`, `features.json`) | Add `workspace.py init-state` subcommand and `scaffold_skill.py --with-harness-state` flag | `scripts/workspace.py`, `scripts/scaffold_skill.py`, `phases/phase2_design.md`, `references/harness_design.md` | Unit test verifying 5 files created idempotently |
| **R-07** | PDF #2 Decision 6 (pp. 6–7) + Anthropic *Demystifying Evals*: **`pass@k` vs `pass^k` (worst-of-3)** multi-trial reliability | Add `_calculate_reliability()` (`pass_at_k`, `pass_power_k`, `worst_run_pass_rate`, `trials_per_eval`) + `tool_calls`/`errors` stats to `aggregate_benchmark.py` and render in `benchmark.md` + `eval-viewer/viewer.html` | `scripts/aggregate_benchmark.py`, `eval-viewer/viewer.html`, `phases/phase4_evaluate.md`, `agents/analyzer.md` | Unit test + Live Suite 2 multi-run consistency |
| **R-08** | PDF #2 Decision 6 (p. 6): **Confident-Failure Detection** near error handling (~70% human-only catches) | Add `_detect_confident_failure()` in `grade_runs.py` emitting `confident_failure_flags[]`, adding to `needs_review[]`, and penalizing `robustness`; update `agents/grader.md` | `scripts/grade_runs.py`, `agents/grader.md`, `references/schemas.md` | Unit test with traceback + `"completed successfully"` |
| **R-09** | Anthropic *Demystifying Evals* + PDF #1: **Outcome-first & word/length bounds** | Add `max_words`, `max_length`, `outcome_file_nonempty` programmatic assertion types in `grade_runs.py`; upgrade `_eval_llm_assertion` to `json_mode` + `extract_json_object()` | `scripts/grade_runs.py`, `agents/grader.md`, `references/schemas.md` | Unit tests for all 3 types + fenced LLM judge |
| **R-10** | PDF #2 Cost-Benefit Gate (p. 8) + PDF #1 *Single-Hard-Task-First* (p. 15) | Add Harness Cost-Benefit Gate & Single-Hard-Task-First routing to `phase0_triage.md` and `references/harness_design.md` | `phases/phase0_triage.md`, `phases/phase4_evaluate.md`, `references/harness_design.md` | Doc review + workflow wiring test |
| **R-11** | PDF #1 *5 Implementation Patterns* (Doc pp. 22–24) + *Skills+MCP* (pp. 5–6) | Map the 5 implementation patterns & MCP troubleshooting into `phase2_design.md`, `references/harness_design.md`, and `writing_guide.md` | `phases/phase2_design.md`, `references/harness_design.md`, `references/writing_guide.md` | Doc review + Live Suite 1 Case 3 |
| **R-12** | PDF #1 Trigger formula, self-reflection diagnostic (`"When would you use..."`), >20–50 skill pack audit, concise shared budget (<= 640 chars) | Update `SKILL.md` description (`<= 640` chars, EN+VI triggers, `<= 2` `and`/`và` clauses), `improve_description.py` prompt, `description_guide.md`, `phase6_optimize_description.md` | `SKILL.md`, `scripts/improve_description.py`, `references/description_guide.md`, `phases/phase6_optimize_description.md` | `skill_audit.py` Grade S + Live Suite 3 (`agy` & `genai`) |
| **R-13** | Bilingual EN/VI parity & repo hygiene | Update `vi/quy_trinh.md`, `vi/thuat_ngu.md`, `plugin.json`, `CHANGELOG.md`, `README.md`, `.gitignore` (`.context-pilot/`), `install.ps1` (exclude `.context-pilot`) | `vi/*.md`, `plugin.json`, `CHANGELOG.md`, `README.md`, `.gitignore`, `install.ps1` | `tests/test_skill_creator.py` + `install.ps1` + `package_skill.py` |

---

## 3. Acceptance Criteria

1. `python -B -m unittest discover -s "d:\Skill Antigravity\tests" -v` passes 100% (including all v2 regressions and new v3 tests).
2. `quick_validate.py --strict` passes with 0 errors and 0 warnings on `skills\skill-creator`.
3. `skill_audit.py --fail-under A` achieves **Grade S** with 0 anti-patterns (`AP01–AP18`) and 5/5 security checks `"pass"`.
4. Live multi-threaded A/B testing (`v2.0.0` worktree vs `v3.0.0`) completes across **both `agy` and `genai`** (no mocks), graded by dual auditors (`v2` + `v3`), an objective 10-point rubric, and fresh blind `comparator` subagents, documented in `docs/V2_VS_V3_COMPARISON.md`.
5. `dist\skill-creator.skill` is rebuilt, `C:\Users\Duc Anh\.gemini\config\plugins\skill-creator` is updated to `3.0.0` and verified enabled, and tag `v3.0.0` is pushed to `origin/main`.
