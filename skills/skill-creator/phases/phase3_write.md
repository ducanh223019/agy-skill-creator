# Phase 3: Write & Static Audit

> Adapted from [Anthropic skill-creator](https://github.com/anthropics/skills) (Apache-2.0) and Skill Creator Ultra v1.1.0 (MIT).

Goal: Scaffold the skill directory, write a lean, Antigravity-compliant `SKILL.md` and supporting files, draft initial test prompts, and pass `quick_validate.py` and `skill_audit.py`.

## 1. Scaffold the Directory

Use `scaffold_skill.py` from any working directory to create the starter layout (`SKILL.md`, `CHANGELOG.md`, `evals/evals.json`, and blueprint-specific subdirectories):

```powershell
# Workspace scope (writes to <workspace>\.agents\skills\<name>)
python "<skill-creator>\scripts\scaffold_skill.py" my-skill --blueprint basic --scope workspace --description "Brief description here."

# Global scope (writes to %USERPROFILE%\.gemini\config\skills\<name>)
python "<skill-creator>\scripts\scaffold_skill.py" my-skill --blueprint script --scope global --description "Brief description here."

# Explicit root directory
python "<skill-creator>\scripts\scaffold_skill.py" my-skill --blueprint safety-first --scope path --root "D:\Projects\my-plugin\skills" --description "Brief description here."
```

Available blueprints: `basic`, `script`, `multi-resource`, `context-aware`, `safety-first`, `pipeline`, `composable`. Remove any unused placeholder directories before finalizing (avoid AP09 Scaffolding Only).

**If updating an existing skill instead of creating a new one:**
- Preserve its directory name and frontmatter `name` unchanged.
- Before editing, save a snapshot to `<skill-name>-workspace\skill-snapshot\` (or let `workspace.py new-iteration ... --snapshot <skill-dir>` copy it) so Phase 4 can run `old_skill` baseline comparisons.
- If the installed copy is in a read-only plugin/system location, copy it to a writeable workspace path, edit and evaluate there, then reinstall or package in Phase 7.

## 2. Write `SKILL.md` for Antigravity

Consult `references/writing_guide.md`, `references/description_guide.md`, and `templates/SKILL.template.md`. Respect Antigravity's hard runtime ceilings (details in `references/antigravity_windows.md`):

- **YAML frontmatter & folder hygiene**:
  - File must be exact case-sensitive `SKILL.md`; never place `README.md` inside the skill folder (put human `README.md` at repository root).
  - `name`: lowercase-hyphen, `<= 64` chars, matching folder name; never use reserved `"claude"` or `"anthropic"` terms.
  - `description`: required, `<= 1024` chars (`<= 640` chars preferred for shared **20,000-token customization budget**). State **what** it does, **when** to trigger (formal + casual + file types), and **negative triggers** (`"Don't use for ... (use X instead)"`).
  - `compatibility` (optional): `<= 500` chars. Never place XML `<` or `>` anywhere in frontmatter.
- **Body size & reference depth**:
  - Target **< 500 lines**, **< 5,000 words**, and strictly **< 24,000 bytes** (Antigravity truncates preloaded skill bodies above 24,000 bytes).
  - Keep every linked file in `references/` **< 400 lines**, **< 40 KB**, and **one level deep** from `SKILL.md` so Antigravity reads it cleanly in one pass.
- **Core & Harness sections**:
  1. `# Goal` — Concrete purpose and measurable outcome (not a copy of `description`, avoiding AP12).
  2. `## Critical Invariants (Pinned)` — Front-loaded in the top 60 lines (avoiding AP18) so core rules survive context compaction.
  3. `## Done Condition` — One verifiable sentence defining completion (`AP16`).
  4. `# Instructions` — Imperative steps, explicit IF/ELSE branches, semantic verbs (avoid "process", "handle", "check"), and a final verification step. Explain **why** rules matter instead of heavy all-caps MUST/NEVER.
  5. `# Examples` — At least 2 contrasting, realistic Input -> Output examples (happy path + edge case). Use real data, not placeholders.
  6. `## Troubleshooting` — Explicit error recovery (plus MCP isolation check for MCP skills).
  7. `# Constraints` — Priority-ordered guardrails (Security > Operations > Conventions) and output contract boundaries.
- **Bundled scripts (`scripts/`)**: Instruct the agent to treat scripts as black boxes—run `--help` first instead of reading source code. Ensure Windows-safe UTF-8 I/O, `--dry-run` for destructive actions, and structured JSON errors (`error_code`, `field`, `expected`, `next_step`) on `stderr` (`AP17`).

## 3. Update `CHANGELOG.md` and Draft Test Prompts

1. Fill `CHANGELOG.md` using `templates/CHANGELOG.template.md` (`v1.0.0` initial entry, or use `changelog.py` for revisions).
2. Draft 2-4 realistic test prompts in `evals/evals.json` (leave `assertions` empty for now if entering the live evaluation loop—you will draft assertions in Phase 4 Step 2 while runs execute, or pre-populate them if running headless `run_benchmark.py`). Include **at least 1 adversarial/edge case** (bad input, missing data, or prompt injection/scope-escape test).
3. Share the proposed test prompts with the user: *"Here are a few test cases I'd like to try—do these look right, or do you want to adjust any?"*

## 4. Static Validation & Quality Audit

Run both checks before testing:

```powershell
python "<skill-creator>\scripts\quick_validate.py" "<path-to-skill>" --strict
python "<skill-creator>\scripts\skill_audit.py" "<path-to-skill>"
```

To enforce a minimum grade in automation or get JSON diagnostics:

```powershell
python "<skill-creator>\scripts\skill_audit.py" "<path-to-skill>" --json --fail-under B
```

`skill_audit.py` inspects:
- **AP01–AP18**: All 18 anti-patterns (including `AP16` Open-Ended Loop, `AP17` Blind Error, `AP18` Buried Rule; see `references/anti_patterns.md`)
- **SEC1–SEC5**: Security checks (hardcoded secrets, unconfirmed destructive commands, scope risks; see `references/security_checks.md`)
- **Static 7D estimate & Grade (`S`..`F`)**: Fix any Critical security issue or `C`/`D`/`F` structural flaw before spending LLM tokens in Phase 4.

## Next Step

- If the skill has verifiable outputs or will be reused in production -> `phases/phase4_evaluate.md`.
- If the user asked for a quick prototype without benchmarks, still do a manual sanity run on 1-2 prompts and verify outputs with the user, then jump to `phases/phase7_package_export.md`.
