# Phase 0: Triage & Routing

> Adapted from [Anthropic skill-creator](https://github.com/anthropics/skills) (Apache-2.0) and Skill Creator Ultra v1.1.0 (MIT).

Your job at entry is to locate the user in the skill-creation loop, pick the lightest track that still protects quality, and verify the local environment before running scripts.

## 1. Locate the User in the Loop

Do not force every user through a long interview. Check the conversation history and opening prompt first:

| User situation | Track | Phases to run |
|---|---|---|
| Prompt already covers trigger, steps, rules, and output format (3/4+ elements) | **Quick Mode / Fast Track** | Confirm summary -> Phase 3 -> Light Phase 4/7 |
| Conversation already contains a completed workflow ("turn this into a skill") | **Extract-from-Session** | Extract history -> Confirm gaps -> Phase 2 -> 3 -> 4 |
| Clear idea, missing edge cases, rules, or format details | **Standard Track** | Phase 1 (short, 4-6 Qs) -> Phase 2 -> 3 -> 4 -> 5 -> 6 -> 7 |
| Vague goal ("automate my Monday work") or multi-domain domain rules | **Full Interview** | Phase 1 (6-12 Qs) -> Phase 2 -> 3 -> 4 -> 5 -> 6 -> 7 |
| Workflow has >= 3 independent stages or distinct responsibilities | **System Mode** | Phase 1 -> Phase 2 (split skills + orchestrator) -> Phase 3 -> 4 -> 7 |
| User brings an existing skill to fix, benchmark, or harden | **Improve Mode** | Snapshot skill -> `skill_audit.py` -> Phase 4 -> Phase 5 -> Phase 6 -> 7 |
| User only wants to tune when a skill triggers | **Optimize Only** | Phase 6 -> Phase 7 |

## 2. Quick Mode vs. Standard Decision

Before asking interview questions, test the user's opening prompt against four elements:
1. **Trigger**: When should Antigravity activate the skill?
2. **Steps**: What sequence of actions does it perform?
3. **Rules / Constraints**: What must never happen or always hold?
4. **Output format**: What file, message, or structure is produced?

- **3 or 4 elements present**: Propose **Quick Mode**, summarize what you inferred using `templates/interview_summary.template.md`, ask for quick confirmation, and move straight to Phase 2/3.
- **1 or 2 elements present**: Enter **Phase 1** (`phases/phase1_interview.md`). If the user prefers Vietnamese, follow `vi/phong_van.md`.
- **User asks to skip heavy evals** ("just vibe with me" or subjective creative output): Respect that preference—still run `quick_validate.py` and `skill_audit.py` in Phase 3, and offer qualitative review instead of a full benchmark loop.

## 3. Harness Cost-Benefit Gate & Preliminary Complexity Check

Do not apply heavy multi-session harness machinery to a 20-minute one-shot task. Use complexity scoring to scale both folder layout and harness rigor:

- **Lightweight (`simple` / `medium`, score 1–12)**: Keep a lean `SKILL.md` with `## Critical Invariants (Pinned)` and a 1-sentence `## Done Condition`. Skip `workspace.py init-state`.
- **Harness-Worthy (`complex` / `very_complex`, score 13+, or multi-session / production / MCP workflows)**: Initialize persistent state files (`SPEC.md`, `PLAN.md`, `PROGRESS.md`, `DECISIONS.md`, `features.json`) via `workspace.py init-state`, require structured error contracts in scripts, and benchmark with `--runs 3` (`pass^3` worst-of-3).
- **Single-Hard-Task-First Rule**: When designing a complex workflow, solve one hard realistic task in-context until it succeeds before generalizing into full multi-case eval suites.

Estimate complexity early so you don't over-engineer a 1-file skill or under-engineer a production workflow. Once you know approximate counts, run `complexity_score.py`:

```powershell
python "<skill-creator>\scripts\complexity_score.py" --steps 4 --rules 3 --branches 1
```

Scoring formula:
- `+1` per workflow step
- `+1` per rule or constraint
- `+3` if any executable scripts are required (`--scripts`)
- `+2` per conditional branch (`--branches N`)
- `+5` if touching sensitive data or production systems (`--sensitive`)
- `+2` if multiple templates or reference variants are needed (`--templates`)

| Score | Tier | Target structure |
|---|---|---|
| `1-5` | `simple` | `SKILL.md` only |
| `6-12` | `medium` | `SKILL.md` + `examples/` |
| `13-20` | `complex` | `SKILL.md` + `references/` + `examples/` |
| `21+` | `very_complex` | `SKILL.md` + `scripts/` + `references/` + `examples/` |

## 4. Environment Check (When Scripts or LLM Eval Are Needed)

Static creation (`scaffold_skill.py`, `quick_validate.py`, `skill_audit.py`, `changelog.py`, `package_skill.py`) requires only Python 3.10+. Headless LLM benchmarks (`run_benchmark.py`, `run_eval.py`, `run_loop.py`) require either `agy` CLI or `google-genai` with an API key.

Run diagnostics from any directory in PowerShell:

```powershell
python "<skill-creator>\scripts\check_env.py"
```

- **Interactive Antigravity sessions** have `invoke_subagent`, which Phase 4 uses directly for parallel `with_skill` and baseline runs.
- **Headless / CI / fallback runs** use `--backend auto|agy|genai` (`auto` tries `agy` first via `PATH` or `SKILL_CREATOR_AGY_PATH`, then `google-genai` via `GEMINI_API_KEY` or `GOOGLE_API_KEY`). See `references/antigravity_windows.md` for Windows setup.

## 5. Communication Calibration

Users range from veteran engineers to non-coders opening a terminal for the first time:
- Default to plain, concrete language during interviews.
- Briefly define terms like "evaluation", "benchmark", or "assertion" the first time you use them unless the user clearly speaks in engineering terms.
- Never show raw JSON schemas unless the user asks or needs to edit an eval file directly.

## Next Step

- New skill -> `phases/phase1_interview.md` (or `vi/phong_van.md` for Vietnamese).
- Existing workflow in current chat -> extract steps/tools/corrections first, confirm, then `phases/phase2_design.md`.
- Existing skill to improve -> snapshot it first, run `skill_audit.py`, then `phases/phase4_evaluate.md`.
