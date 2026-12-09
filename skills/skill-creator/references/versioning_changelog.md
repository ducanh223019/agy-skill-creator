# Versioning & Changelog Guide

> Adapted from Skill Creator Ultra v1.1.0 (MIT).

Maintaining version history and a structured `CHANGELOG.md` prevents **AP15 (The Frozen Skill)**—where tools, APIs, or model behaviors shift underneath an unmaintained skill.

## 1. Semantic Versioning (`vX.Y.Z`) for Skills

| Bump | Segment | When to use | Examples |
|---|---|---|---|
| **MAJOR** | `X.0.0` | Breaking change to output contract, inputs, flags, or core architecture | Switching output from prose to strict JSON schema; splitting 1 skill into 2; removing a supported input type |
| **MINOR** | `0.Y.0` | Backward-compatible new capability, branch, script option, or example | Adding quarterly report template; bundling a helper script; expanding trigger coverage |
| **PATCH** | `0.0.Z` | Bug fix, typo, clarifying wording, or tightening an existing guardrail | Fixing CP1258 encoding fallback; tightening regex assertion; fixing YAML quote escaping |

## 2. Keep a Changelog Format

Every non-trivial skill includes `CHANGELOG.md` at its root (`templates/CHANGELOG.template.md`), following [Keep a Changelog](https://keepachangelog.com/) categories:
- **Added**: New capabilities, branches, templates, scripts, or examples
- **Changed**: Updated workflow steps, tone, or behavior
- **Fixed**: Bug fixes, edge-case repairs, wording clarifications
- **Removed**: Deleted steps or deprecated behaviors removed in a MAJOR release
- **Security**: Hardened constraints, secret/PII protections, or confirmation gates

## 3. Using `changelog.py`

Automate version bumps and timestamped entries from PowerShell:

```powershell
# Bump patch version and prepend entry under Fixed
python "<skill-creator>\scripts\changelog.py" "<skill-dir>" --bump patch --type Fixed --message "Add UTF-8/CP1258 fallback when parsing Windows CSV exports"

# Bump minor version with Added entry
python "<skill-creator>\scripts\changelog.py" "<skill-dir>" --bump minor --type Added --message "Bundle scripts/validate_invoice.py and edge-case example"

# Bump major version with Changed entry
python "<skill-creator>\scripts\changelog.py" "<skill-dir>" --bump major --type Changed --message "Enforce strict JSON output schema (breaking change from Markdown prose)"

# Security hardening entry
python "<skill-creator>\scripts\changelog.py" "<skill-dir>" --bump minor --type Security --message "Add Step 0 destructive command gate and injection refusal constraint"
```

## 4. Safe Upgrade Workflow

1. **Snapshot before editing** (if improving an existing production skill):
   `workspace.py new-iteration "<workspace>" --evals "<skill-dir>\evals\evals.json" --snapshot "<skill-dir>"`.
2. **Edit & static audit**: Update `SKILL.md` / `references/` / `scripts/`, then run `quick_validate.py` and `skill_audit.py --fail-under B`.
3. **Evaluate against baseline**: Compare `with_skill` vs `old_skill` in Phase 4/5 to confirm no regressions.
4. **Update changelog**: Run `changelog.py` with clear impact notes (and pass-rate delta if evaluated).
5. **Deprecate gracefully**: Mark deprecated steps or flags in a `MINOR` release (`[DEPRECATED — removing in v2.0]`) before deleting them in the next `MAJOR` release.

## 5. Preventing AP15 (Maintenance Cadence)

- **1-week check-in** after deploying a new skill: ask the user what worked, what drifted, and what rules are still missing.
- **Quarterly review**: re-run `skill_audit.py` and `evals/evals.json` when CLI tools, dependencies, or default Antigravity models update.
