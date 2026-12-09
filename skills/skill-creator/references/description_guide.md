# Description Guide — Triggering in Antigravity

> Adapted from [Anthropic skill-creator](https://github.com/anthropics/skills) (Apache-2.0) and Skill Creator Ultra v1.1.0 (MIT).

The YAML `description` field is the **only text Antigravity reads on every turn** before deciding whether to load `SKILL.md`. Getting it right prevents both silent misses (under-triggering) and noisy misfires (over-triggering).

## 1. Antigravity Constraints & Budget

- **Required field**, hard maximum **1,024 characters**.
- **Shared 20,000-token customization budget**: Every enabled skill's `name`, path, and `description` share a single 20,000-token budget alongside custom subagents, workflows, and MCP tools.
- **Eviction behavior**: If the shared budget overflows, Antigravity evicts the largest descriptions first down to name-only entries. Concise, high-signal descriptions protect your skill from eviction.
- **Keep all "when to use" info in `description`**, not hidden inside `SKILL.md` body (which isn't read until after the skill triggers).

## 2. The 4-Part Description Formula

```text
[Primary action + object + standard] + [Secondary scope] + [Pushy trigger phrases (formal & casual)] + [Negative triggers: Don't use for ...]
```

### Example: Weak vs. Strong

```yaml
# BAD (AP02 Ghost Description — too vague, never triggers)
description: Helps with database work.

# BAD (AP08 Circus Trigger — over-triggers on every SQL question)
description: Runs SQL queries and manages databases.

# GOOD (Concise, pushy on real intent, explicit negative trigger)
description: >-
  Creates, validates, and applies PostgreSQL schema migrations using Prisma.
  Use when adding tables, altering columns, generating migration files, or
  fixing drift. Don't use for ad-hoc read queries, seed scripts, or ORM query
  debugging (use database-query instead).
```

## 3. Combatting Under-Triggering vs. Over-Triggering

1. **Be slightly "pushy"**: Agents often try to solve multi-step tasks with base tools instead of consulting a skill. Explicitly state phrases like *"Make sure to use this skill whenever the user mentions..."* or cover synonyms and casual phrasing (e.g., *"weekly update"*, *"report for my manager"*, *"summarize this sprint"*).
2. **Write in third person**: `"Generates pytest unit tests..."` rather than `"I help you generate..."`.
3. **Add brief negative triggers**: One sentence at the end—`"Don't use for ... (use <other-skill> instead)"`—blocks common look-alike tasks without wasting tokens.
4. **Match user vocabulary**: Include natural terms non-technical users say alongside exact file extensions (`csv`, `xlsx`, `pdf`) or tool names.
5. **Quote-safe YAML**: Use `description: >-` (folded) or `description: |` (literal block) so colons (`:`), quotes, or hashes (`#`) inside text never break frontmatter parsing.

## 4. Why Simple Queries Don't Trigger Skills

Antigravity skips reading a full `SKILL.md` for trivial one-step requests (e.g., `"read report.csv"`) that it can satisfy immediately with `read_file`. Skills reliably trigger on **substantive, multi-step, or format-constrained tasks**. When testing descriptions in Phase 6 (`run_eval.py` / `run_loop.py`), write realistic queries with concrete context, paths, and intent rather than 3-word stubs.

## 5. Quick Pre-Optimization Checklist

- [ ] `<= 1,024` characters (ideally `150–450` chars to preserve shared budget).
- [ ] States **what** the skill outputs and **when** Antigravity should invoke it.
- [ ] Covers both formal terms and casual phrasing.
- [ ] Includes at least one negative trigger (`"Don't use for ..."`).
- [ ] Validated with `python "<skill-creator>\scripts\quick_validate.py" "<skill-dir>"`.

For automated precision/recall tuning with a 20-query train/test split, follow `phases/phase6_optimize_description.md`.
