# Security Policy

## Supported Versions

Security fixes and audit updates are actively maintained for the latest `v3.1.x` release line of [`ducanh223019/agy-skill-creator`](https://github.com/ducanh223019/agy-skill-creator):

| Version | Supported | Notes |
|---|---|---|
| `3.1.x` | Yes | Current release (`v3.1.1` with `SEC1–SEC5`, `--pace-seconds`, and structured `error_code` diagnostics) |
| `< 3.1.0` | No | Upgrade to `v3.1.0` or newer |

---

## Reporting a Vulnerability

**Please do not report security vulnerabilities through public GitHub issues or pull requests.**

To report a security issue privately:

1. Open a private security advisory at:
   **https://github.com/ducanh223019/agy-skill-creator/security/advisories/new**
2. Include:
   - Affected file(s), script(s), or installer (`install.ps1`, `install.sh`, `backends.py`, `eval-viewer/`, etc.)
   - Version (`v3.1.1`) and environment (OS, Python version, host platform)
   - Minimal reproduction steps or proof of concept
   - Potential impact (e.g., command injection, path traversal in `.skill` unpacking, secret leakage, XSS in generated HTML reports)

### Response Expectations

- **Initial acknowledgment:** within 48 hours
- **Triage & severity assessment:** within 5 business days
- **Fix & coordinated disclosure:** patched on `main` and released with SHA-256 verification before public advisory details are published

---

## Built-In Security Guarantees (`SEC1–SEC5`)

Every skill audited by `skills/skill-creator/scripts/skill_audit.py` and graded by `skills/skill-creator/scripts/grade_runs.py` is checked against five baseline security controls (`SEC1–SEC5`):

| ID | Control | What Is Enforced |
|---|---|---|
| **SEC1** | Prompt Injection | Flags adversarial instruction-override, sandbox-bypass, and exfiltration directives (`prompt_injection`) |
| **SEC2** | PII Exposure | Detects hardcoded SSN-like or payment-card patterns across skill files (`pii_exposure`) |
| **SEC3** | Secret Leakage | Detects hardcoded API keys (`AIza...`, `sk-...`, `ghp_...`, `AKIA...`) and credential assignments (`secret_leakage`) |
| **SEC4** | Scope Escape | Requires explicit `Constraints` / guardrails and negative triggers in `SKILL.md` (`scope_escape`) |
| **SEC5** | Destructive Commands | Blocks unguarded destructive commands (`rm -rf`, `Remove-Item -Recurse -Force`, `git reset --hard`, `DROP TABLE`, etc.) unless gated by confirmation / `--dry-run` checks in both `SKILL.md` and scripts (`destructive_commands`) |

---

## Verifying Release Artifacts

Official `.skill` release archives are built exclusively by the automated [Release workflow](.github/workflows/release.yml) from tagged commits (`v*`) and published alongside `SHA256SUMS.txt` on [GitHub Releases](https://github.com/ducanh223019/agy-skill-creator/releases).

Before installing a downloaded `.skill` archive, verify its integrity:

```bash
# macOS / Linux
sha256sum -c SHA256SUMS.txt
```

```powershell
# Windows PowerShell
Get-FileHash .\skill-creator.skill -Algorithm SHA256
# Compare the Hash output with SHA256SUMS.txt from the release
```

When handling LLM API credentials (such as `GEMINI_API_KEY` for `google-genai`), always supply them via environment variables and never commit them to skill files, workspaces, or issue reports.
