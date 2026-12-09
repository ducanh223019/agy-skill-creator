# Cross-Platform Export Reference

> Adapted from Skill Creator Ultra v1.1.0 (MIT).

Author every skill in **Antigravity multi-file format** as the single source of truth, then export to other AI coding platforms using `skill_export.py`:

```powershell
python "<skill-creator>\scripts\skill_export.py" "<skill-dir>" --platform <target> --output "<export-dir>"
```

Valid `--platform` options: `antigravity`, `claude`, `cursor`, `windsurf`, `cline`, `copilot`, `codex`, `gemini-cli`, `all`.

## Platform Matrix

| Platform flag | Target location in project / home | Multi-file? | Output format produced by `skill_export.py` |
|---|---|---|---|
| `antigravity` | `.agents\skills\<name>\` (or `%USERPROFILE%\.gemini\config\skills\<name>\`) | Yes | Full skill bundle (`SKILL.md`, `references/`, `examples/`, `scripts/`, `CHANGELOG.md`) |
| `claude` | `.claude\skills\<name>\SKILL.md` | Yes | Standard `SKILL.md` + bundled `references/`, `examples/`, `scripts/` |
| `cursor` | `.cursor\rules\<name>.mdc` | Limited | `.mdc` rule file with `description`, `globs`, `alwaysApply: false` frontmatter + flattened/inlined skill body |
| `windsurf` | `.windsurf\rules\<name>.md` | Limited | Markdown rule file with trigger header and flattened instructions |
| `cline` | `.clinerules\<name>.md` (or Custom Instructions paste) | Single-file | Self-contained Markdown rule file with references/examples inlined |
| `copilot` | `.github\instructions\<name>.instructions.md` | Single-file | GitHub Copilot custom instructions file (`applyTo` header + concise instructions) |
| `codex` | `.agents\skills\<name>\SKILL.md` (or `AGENTS.md` snippet) | Yes | Agent Skills `SKILL.md` layout compatible with Codex skill discovery |
| `gemini-cli` | `.gemini\skills\<name>\SKILL.md` (or `%USERPROFILE%\.gemini\skills\<name>\`) | Yes | Standard `SKILL.md` + bundled resources compatible with Gemini CLI |

## Export Notes & Caveats

1. **Single-file targets (`cline`, `copilot`, and flattened `cursor`/`windsurf`)**:
   - External links like *"Read `references/foo.md`"* do not auto-load in single-file instruction modes. `skill_export.py` inlines essential reference snippets when exporting to single-file targets.
   - Keep exported rules concise so they do not crowd host instruction token limits.
2. **Script paths after export**:
   - Multi-file targets (`antigravity`, `claude`, `codex`, `gemini-cli`) preserve `scripts/`, `references/`, and `examples/`.
   - On Windows, remind downstream users to run `python scripts\<name>.py` with UTF-8 enabled rather than assuming POSIX bash execution.
3. **Use standard skill directories**:
   - Use `.claude\skills\<name>\SKILL.md` for `--platform claude` exports rather than legacy command directories.
4. **Verify after export**:
   - Check `--output <dir>` contents before committing to a multi-tool repo.
   - Note that `agy plugin validate` warns on shadowed files from other tools if mixed inside an Antigravity plugin folder—keep cross-platform exports in their intended repo paths or a separate `dist\` export folder.
