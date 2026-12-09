# Phase 7: Package, Install, Export & Release

> Adapted from [Anthropic skill-creator](https://github.com/anthropics/skills) (Apache-2.0) and Skill Creator Ultra v1.1.0 (MIT).

Goal: Verify release readiness, package the skill as a `.skill` bundle or plugin, install it in Antigravity, export to any requested third-party platforms, and set up versioning maintenance.

## 1. Final Pre-Release Checklist

Run the automated checks after your last edit (never rely on an earlier run):

```powershell
$env:PYTHONUTF8 = "1"
python "<skill-creator>\scripts\quick_validate.py" "<skill-dir>"
python "<skill-creator>\scripts\skill_audit.py" "<skill-dir>" --fail-under B
```

Verify manually before shipping:
- [ ] `SKILL.md` frontmatter has valid `name` (`<= 64` chars, kebab-case) and `description` (`<= 1024` chars, includes negative triggers).
- [ ] `SKILL.md` body is `< 500` lines and `< 24,000` bytes; every file in `references/` is `< 400` lines and `< 40` KB.
- [ ] No empty placeholder folders (`scripts/`, `references/`, `examples/`).
- [ ] Scripts accept `--help`, support `--dry-run` where destructive, and handle UTF-8 cleanly on Windows.
- [ ] Zero critical security issues (no hardcoded secrets, no unconfirmed destructive actions).
- [ ] `CHANGELOG.md` reflects the released version (`v1.0.0` or current SemVer).
- [ ] Tested in a fresh session/chat with a real trigger phrase.

## 2. Package as a `.skill` Bundle

Use `package_skill.py` to build a clean distributable zip (`<name>.skill`), excluding `*-workspace`, `__pycache__`, `.git`, and temporary artifacts:

```powershell
python "<skill-creator>\scripts\package_skill.py" "<skill-dir>" --output-dir "<out-dir>\dist"
```

This outputs `<out-dir>\dist\<skill-name>.skill`.

## 3. Install in Antigravity

Choose the scope matching how the skill will be used (see `references/antigravity_windows.md` for discovery precedence across App, CLI, and IDE):

| Scope | Destination path (Windows) | Notes |
|---|---|---|
| **Workspace** | `<repo>\.agents\skills\<skill-name>\` | Shared via Git with teammates; auto-loads in Remote Agents when committed |
| **Global** | `%USERPROFILE%\.gemini\config\skills\<skill-name>\` | Available across all local workspaces in Antigravity App, CLI, and IDE |
| **Plugin bundle** | `%USERPROFILE%\.gemini\config\plugins\<plugin-name>\skills\<skill-name>\` | Distributed with `plugin.json` via `agy plugin install` |

### Reloading & Plugin Commands
- In interactive **Antigravity CLI**, run `/skills reload` or start a new session for new skills to register as `/<skill-name>` slash commands.
- When packaging as an Antigravity plugin (directory containing `plugin.json` and `skills/<skill-name>/`), validate and install via CLI:
  ```powershell
  agy plugin validate "<path-to-plugin>"
  agy plugin install "<path-to-plugin>"
  agy plugin list --json
  ```

## 4. Cross-Platform Export

If the user works across multiple AI tools, export from the single canonical Antigravity skill folder using `skill_export.py` (see `references/export_platforms.md` for format differences):

```powershell
# Export to one platform
python "<skill-creator>\scripts\skill_export.py" "<skill-dir>" --platform cursor --output "<export-dir>"

# Export to all supported platforms at once
python "<skill-creator>\scripts\skill_export.py" "<skill-dir>" --platform all --output "<export-dir>"
```

Supported `--platform` values: `antigravity`, `claude`, `cursor`, `windsurf`, `cline`, `copilot`, `codex`, `gemini-cli`, `all`.

## 5. Versioning & Ongoing Maintenance (Prevent AP15: Frozen Skill)

Skills decay when APIs, schemas, or team workflows evolve. Maintain living documentation using `changelog.py` (see `references/versioning_changelog.md`):

```powershell
# Patch fix
python "<skill-creator>\scripts\changelog.py" "<skill-dir>" --bump patch --type Fixed --message "Handle CP1258 fallback when reading legacy CSVs"

# Minor feature
python "<skill-creator>\scripts\changelog.py" "<skill-dir>" --bump minor --type Added --message "Support quarterly summary format and strict schema check"

# Major breaking change
python "<skill-creator>\scripts\changelog.py" "<skill-dir>" --bump major --type Changed --message "Switch output schema from markdown prose to JSON table contract"
```

Allowed `--type` values: `Added`, `Changed`, `Fixed`, `Removed`, `Security`.

**Maintenance cadence**: Review production skills quarterly (or after 1 week of initial real-world usage) by running `skill_audit.py` and re-running `evals/evals.json` to catch drift early.
