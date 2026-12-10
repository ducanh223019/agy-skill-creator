# Contributing to Antigravity Skill Creator

Thank you for contributing to [`ducanh223019/agy-skill-creator`](https://github.com/ducanh223019/agy-skill-creator) (`v3.1.0`)!

This project follows a **Single Source of Truth** architecture: `skills/skill-creator/SKILL.md` and its `phases/`, `references/`, `scripts/`, and `eval-viewer/` assets are canonical, while root `plugin.json`, `.claude-plugin/`, and `.codex-plugin/` expose platform-specific manifests without duplicating skill content.

---

## Development Setup

1. **Prerequisites**
   - Python `3.10`, `3.11`, or `3.12` (stdlib-only for all core scripts and unit tests)
   - Git with `.gitattributes` honored (`LF` for `.py`, `.sh`, `.md`, `.yml`, `.json`; `CRLF` for `.ps1`)
   - Optional: Google Antigravity CLI (`agy`) for `agy plugin validate --strict .`
   - Optional: `google-genai` SDK (`GEMINI_API_KEY`) for live API benchmark runs

2. **Clone & Verify Baseline**
   ```bash
   git clone https://github.com/ducanh223019/agy-skill-creator.git
   cd agy-skill-creator
   python -B -m unittest discover -s tests -v
   ```
   Always pass `-B` (or set `PYTHONDONTWRITEBYTECODE=1`) and `PYTHONUTF8=1` so `__pycache__/` never pollutes the repository and Vietnamese/Unicode text handles cleanly on Windows.

---

## Canonical Validation Commands

Every pull request must pass all automated checks run by [CI](.github/workflows/ci.yml):

```powershell
$env:PYTHONUTF8 = "1"
$env:PYTHONDONTWRITEBYTECODE = "1"

# 1. Full unit test suite
python -B -m unittest discover -s tests -v

# 2. Strict structural validation (0 errors, 0 warnings)
python -B skills/skill-creator/scripts/quick_validate.py skills/skill-creator --strict --json

# 3. Static quality & security audit (Grade A or S, 0 anti-patterns)
python -B skills/skill-creator/scripts/skill_audit.py skills/skill-creator --json --fail-under A

# 4. Antigravity strict plugin manifest validation (when agy CLI is installed)
agy plugin validate --strict .

# 5. PowerShell installer AST syntax check (Windows)
powershell -NoProfile -Command '$errs=$null; [void][System.Management.Automation.Language.Parser]::ParseFile((Resolve-Path "install.ps1"),[ref]$null,[ref]$errs); if($errs){$errs | ForEach-Object {Write-Error $_}; exit 1}; Write-Host "AST_OK"'
```

On macOS/Linux, also verify the Bash installer syntax:

```bash
bash -n install.sh
```

---

## Architecture & Engineering Standards

### 1. Single Source of Truth & Budget Ceilings
- Never duplicate `skills/skill-creator/SKILL.md` into `.claude-plugin/` or `.codex-plugin/`.
- Keep `skills/skill-creator/SKILL.md` under **500 lines** and **24,000 bytes** (Antigravity preloaded body ceiling). Move detailed workflows into `phases/` or `references/`.
- Keep `plugin.json` strictly aligned with the Antigravity schema (no top-level `license` or `keywords`; `1 <= len(suggestedPrompts) <= 3`; `"logo": "assets/logo.svg"`).
- Keep versions synchronized across `plugin.json`, `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `.codex-plugin/plugin.json`, `skills/skill-creator/SKILL.md` (`metadata.version`), and `CHANGELOG.md`.

### 2. Cross-OS Python & Windows Pipe Safety
- Use helpers from `skills/skill-creator/scripts/utils.py` (`read_text`, `write_text`, `read_json`, `write_json`, `ensure_utf8_console`) so Windows ANSI code pages (`cp1252`/`cp1258`) never corrupt UTF-8 or silently convert LF to CRLF.
- **Never** use `select.select()` on subprocess pipes (unsupported on Windows pipes). Use `queue.Queue` + daemon reader threads as implemented in `skills/skill-creator/scripts/backends.py`.
- Emit structured JSON diagnostics with deterministic `error_code` fields and actionable `next_step` guidance for CLI failures.

### 3. Quality & Security Discipline (`AP01–AP18` & `SEC1–SEC5`)
- New or updated skill instructions and scripts must maintain **Grade S / A** under `skill_audit.py` with zero flagged anti-patterns (`AP01–AP18`) and zero security failures (`SEC1–SEC5`).
- Never commit `.skill` archives under `dist/`, local session handoffs (`*handoff*.md`), API keys, or machine-specific local paths.

### 4. Bilingual Documentation Policy
- Keep `README.md` (100% English) and `README.vi.md` (100% Vietnamese, aside from standard technical/CLI identifiers) synchronized when adding features or changing installation commands.
- Follow the Diátaxis structure in `docs/` (`getting-started.md`, `platforms.md`, `cli-reference.md`, `architecture.md`, `benchmarks/v2-vs-v3.md`).

---

## Pull Request Process

1. Fork [`ducanh223019/agy-skill-creator`](https://github.com/ducanh223019/agy-skill-creator) and create a focused branch from `main`.
2. Add or update unit tests in `tests/test_skill_creator.py` covering your change on both Windows and POSIX where applicable.
3. Run the canonical validation commands above and fill out `.github/PULL_REQUEST_TEMPLATE.md`.
4. Ensure your changes comply with the [Apache License, Version 2.0](LICENSE) and preserve required attributions in [NOTICE](NOTICE).
