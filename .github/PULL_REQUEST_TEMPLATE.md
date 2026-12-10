## Summary

<!-- Describe what this PR changes and why. Link any related issue (`Fixes #123`). -->

## Type of Change

- [ ] Bug fix (non-breaking fix for an issue)
- [ ] Feature (new capability, check, or platform integration)
- [ ] Documentation / Bilingual (`README.md`, `README.vi.md`, `docs/`)
- [ ] CI / Build / Hygiene

## Verification Checklist

Run these checks locally before marking ready for review:

- [ ] `python -B -m unittest discover -s tests -v` passes with 0 failures
- [ ] `python -B skills/skill-creator/scripts/quick_validate.py skills/skill-creator --strict --json` reports `"valid": true` and 0 warnings
- [ ] `python -B skills/skill-creator/scripts/skill_audit.py skills/skill-creator --json --fail-under A` passes with Grade `S` or `A`
- [ ] `agy plugin validate --strict .` exits `0` (when Antigravity CLI is available)
- [ ] Multi-platform manifests (`plugin.json`, `.claude-plugin/*.json`, `.codex-plugin/plugin.json`) remain valid JSON with synchronized versions
- [ ] No hardcoded local paths, secrets, `__pycache__/`, or tracked `dist/*.skill` binaries were added
- [ ] Documentation and `CHANGELOG.md` updated if user-facing behavior or CLI flags changed
