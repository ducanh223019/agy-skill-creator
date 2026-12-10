# Phase 2: Knowledge Extraction & Architecture Design

> Adapted from Skill Creator Ultra v1.1.0 (MIT) and [Anthropic skill-creator](https://github.com/anthropics/skills) (Apache-2.0).

Goal: Translate the confirmed interview into a single-purpose skill architecture—name, description boundaries, pattern selection, blueprint choice, complexity tier, and directory plan—before writing `SKILL.md`.

## 1. Extract Core Components

Map interview answers into skill elements:

| Interview pillar | Target skill artifact |
|---|---|
| Core purpose & success metric | `# Goal` (1-2 clear sentences answering "why this exists") |
| Non-negotiable rules surviving resets | `## Critical Invariants (Pinned)` (top of `SKILL.md`, `AP18`) |
| Verifiable completion gate | `## Done Condition` (1 concrete sentence, `AP16`) |
| Trigger situations & near-misses | YAML `description` (with negative triggers `"Don't use for ..."`) |
| Ordered actions & decision points | `# Instructions` (actionable steps + explicit IF/ELSE branches) |
| Real input/output samples | `# Examples` + `examples/` (happy path + edge case) |
| Error recovery & MCP isolation | `## Troubleshooting` + structured script errors (`AP17`) |
| Hard guardrails & reasoning | `# Constraints` (explain why; reserve strict bans for safety/data) |
| Large schemas, templates, domain specs | `references/` (loaded on demand, <= 1 level deep) |
| Deterministic transforms, math, parsers | `scripts/` (called as black boxes via `--help`) |

### Atomic Scope Check
One skill must do **one job well**. Split into multiple skills (System Mode) if any of these hold:
- The name or goal naturally requires "and" between unrelated actions (e.g., `review-and-deploy`).
- The workflow has > 12 top-level steps or > 3 distinct sub-workflows.
- The user wants different triggers for separate stages.

When splitting, design each skill to run standalone and define explicit inputs/outputs between them (Sequential Chain, Parallel Fan-Out, Conditional Router, or Fallback Chain) with no circular calls or nesting deeper than 2 levels.

## 2. Name the Skill

Antigravity naming rules:
- Lowercase letters, digits, and single hyphens (`^[a-z0-9]+(?:-[a-z0-9]+)*$`)
- Maximum **64 characters** (prefer <= 30 for readability)
- Pattern: `[verb]-[noun]` or `[noun]-[role]` (e.g., `weekly-report-writer`, `csv-to-json`, `pr-security-reviewer`)
- Folder name must match `name` in YAML frontmatter.

## 3. Run the 6-Pattern Decision Tree

Evaluate the workflow through these six questions (a skill may combine up to 3 patterns; >= 4 signals you should split skills):

1. **Needs terminal commands, deterministic math, API calls, or repeatable parsing?** -> **Script (`script`)**: Plan `scripts/*.py` with `argparse`, `--help`, `--dry-run`, JSON/text stdout, stderr errors, and non-zero exit codes.
2. **Needs multiple templates, schemas, or style specs?** -> **Multi-Resource (`multi-resource`)**: Plan `references/` sub-files so `SKILL.md` only loads the relevant file per request.
3. **Behavior changes by framework, language, OS, or scenario?** -> **Context-Aware (`context-aware`)**: Plan an explicit detection step + decision tree pointing to `references/strategies/<variant>.md` plus a generic fallback.
4. **Touches production, destructive commands, secrets, or sensitive PII?** -> **Safety-First (`safety-first`)**: Add Step 0 Safety Check, Block/Confirm/Allow tiers, `--dry-run`, and explicit confirmation gates.
5. **Has >= 5 sequential stages where failure halts the chain?** -> **Pipeline (`pipeline`)**: Define PASS/FAIL gates per stage, status tracking, and rollback/recovery guidance.
6. **Can reuse existing skills?** -> **Composable (`composable`)**: Specify exact skill name, inputs passed, wait/parallel behavior, and branch on output.

If none of Q1-Q6 apply, use **Basic (`basic`)**.

## 4. Map to Implementation Patterns, Blueprint & State Files

Pair the 7 blueprints in `references/blueprints.md` with Anthropic's 5 implementation patterns in `references/harness_design.md`:
- **Sequential Workflow Orchestration** -> `pipeline`
- **Multi-MCP Coordination** -> `pipeline` + `composable` (add explicit MCP isolation troubleshooting)
- **Iterative Refinement** -> `script` + verification loop
- **Context-Aware Tool Selection** -> `context-aware`
- **Domain-Specific Intelligence** -> `safety-first` + `multi-resource`

Review `references/blueprints.md` for directory trees and starter skeletons across all 7 blueprints (`basic`, `script`, `multi-resource`, `context-aware`, `safety-first`, `pipeline`, `composable`). For multi-session or complex builds (`score >= 13`), plan `workspace.py init-state` (or `scaffold_skill.py --with-harness-state`) to maintain `SPEC.md`, `PLAN.md`, `PROGRESS.md`, `DECISIONS.md`, and `features.json`.

Compute the exact complexity score using `complexity_score.py`:

```powershell
# Flag mode
python "<skill-creator>\scripts\complexity_score.py" --steps 6 --rules 4 --branches 2 --scripts --sensitive

# Or JSON mode (if interview.json was saved)
python "<skill-creator>\scripts\complexity_score.py" --from-json interview.json
```

JSON output fields: `{ "score": N, "tier": "simple|medium|complex|very_complex", "structure": [...] }`.

| Score | Tier | Structure to create |
|---|---|---|
| `1-5` | `simple` | `SKILL.md` only |
| `6-12` | `medium` | `SKILL.md` + `examples/` |
| `13-20` | `complex` | `SKILL.md` + `references/` + `examples/` |
| `21+` | `very_complex` | `SKILL.md` + `scripts/` + `references/` + `examples/` |

**Rule against empty scaffolding (AP09)**: Never create empty `scripts/`, `references/`, or `examples/` directories. Only create folders that contain real, non-placeholder files.

## 5. Decide Scope & Target Path

Ask the user where the skill should live (see `references/antigravity_windows.md` for discovery rules):
- **Workspace** (default for project-specific workflows): `<workspace>/.agents/skills/<skill-name>/`
- **Global** (available across all projects): `%USERPROFILE%\.gemini\config\skills\<skill-name>\`
- **Custom path** (e.g., inside a plugin bundle or repository folder): pass `--root <dir>` with `--scope path`

Wait to pick cross-platform exports (`cursor`, `windsurf`, `claude`, `cline`, `copilot`, `codex`, `gemini-cli`) until Phase 7 unless the user wants single-file packaging constraints upfront.

## Next Step

Proceed to `phases/phase3_write.md` to scaffold, author `SKILL.md` and resources, and run static validation + audit.
