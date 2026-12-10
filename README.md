English | [Tiếng Việt](README.vi.md)

<div align="center">
  <img src="assets/logo.svg" alt="Antigravity Skill Creator logo" width="96">
  <h1>Antigravity Skill Creator</h1>
  <p>Bilingual (EN/VI) Agent Skill authoring, <code>pass^3</code> subagent benchmarking, HTML Eval Viewer, and 60/40 trigger optimization for Google Antigravity, Claude Code, and Codex.</p>

  [![CI](https://github.com/ducanh223019/agy-skill-creator/actions/workflows/ci.yml/badge.svg)](https://github.com/ducanh223019/agy-skill-creator/actions/workflows/ci.yml)
  [![Release v3.1.1](https://img.shields.io/badge/release-v3.1.1-D97757)](https://github.com/ducanh223019/agy-skill-creator/releases/tag/v3.1.1)
  [![License Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-2563EB)](LICENSE)
  [![Platforms](https://img.shields.io/badge/platform-Antigravity%20%C2%B7%20Claude%20Code%20%C2%B7%20Codex-1E293B)](docs/platforms.md)
</div>

---

![Antigravity HTML Eval Viewer preview](assets/eval-viewer-preview.png)

```mermaid
flowchart LR
  P01["0–1. Triage & Interview"] --> P2["2. Design & Scaffold"]
  P2 --> P3["3. Audit 18 AP / 5 Sec"]
  P3 --> P4["4. Benchmark pass^3"]
  P4 --> P5["5. HTML Eval Viewer"]
  P5 --> P6["6. 60/40 Trigger Loop"]
  P6 --> P7["7. Package & Export"]
```

---

## Why `v3.1.1`?

Measured across live `agy` CLI and `google-genai` runs against `v2.0.0` (see full methodology and trade-offs in [`docs/benchmarks/v2-vs-v3.md`](docs/benchmarks/v2-vs-v3.md)):

| Metric | `v2.0.0` | `v3.1.1` / `v3` | Impact |
|---|---:|---:|---|
| **10-Point Harness Rubric (`agy`, 6 runs)** | `20 / 30` (`66.7%`) | **`30 / 30` (`100%`)** | `+33.3` pp across CLI, VI & multi-MCP tasks |
| **Blind Comparator Wins** | `0 / 3` | **`3 / 3`** | Won every randomized blind A/B comparison |
| **`pass@3` Consistency (`genai`)** | `66.7%` | **`100.0%`** | `10.0 / 10` on all valid parsed JSON runs |
| **`agy` Trigger Accuracy & Description** | `10 / 10` (`828` chars) | **`10 / 10` (`644` chars)** | **`-22.2%`** shorter description, **`-7.6%`** faster |
| **Static Anti-Patterns (`AP01–AP18`)** | `1 / 18` (`AP18`) | **`0 / 18`** | `100.0` Grade **S** with 5/5 security passes |

---

## Quickstart

### Google Antigravity (Recommended)

Clone the repository and install with `agy` CLI or the OS installer:

```bash
git clone https://github.com/ducanh223019/agy-skill-creator.git
cd agy-skill-creator
agy plugin install .
```

Or use the cross-OS installers:

- **Windows (PowerShell):**
  ```powershell
  powershell -ExecutionPolicy Bypass -File .\install.ps1 -Target plugin -Force
  ```
- **macOS / Linux (bash):**
  ```bash
  ./install.sh --target plugin --force
  ```

### Claude Code

```text
/plugin marketplace add ducanh223019/agy-skill-creator
/plugin install skill-creator@agy-skill-creator-marketplace
```

### Codex & Universal (`npx skills`)

```bash
npx skills add ducanh223019/agy-skill-creator
```

<details>
<summary>Manual &amp; <code>.skill</code> Archive Installation (Global or Workspace Skill)</summary>

Download `skill-creator.skill` from [GitHub Releases (`v3.1.1`)](https://github.com/ducanh223019/agy-skill-creator/releases/tag/v3.1.1), then install globally or into a workspace:

**Windows (PowerShell):**

```powershell
# Global skill (%USERPROFILE%\.gemini\config\skills\skill-creator)
powershell -ExecutionPolicy Bypass -File .\install.ps1 -Target global-skill -FromArchive .\dist\skill-creator.skill -Force

# Workspace skill (<repo>\.agents\skills\skill-creator)
powershell -ExecutionPolicy Bypass -File .\install.ps1 -Target workspace-skill -WorkspacePath "C:\path\to\repo" -FromArchive .\dist\skill-creator.skill -Force
```

**macOS / Linux (bash):**

```bash
# Global skill (~/.gemini/config/skills/skill-creator)
./install.sh --target global-skill --from-archive ./dist/skill-creator.skill --force

# Workspace skill (<repo>/.agents/skills/skill-creator)
./install.sh --target workspace-skill --workspace /path/to/repo --from-archive ./dist/skill-creator.skill --force
```

</details>

### Verify (2 Steps)

1. Confirm plugin and backend readiness:
   ```bash
   agy plugin list
   python -B skills/skill-creator/scripts/check_env.py
   ```
2. Try a prompt in Antigravity, Claude Code, or Codex:
   > *"Create a new skill that turns weekly Git commits and Jira tickets into an executive status report, then audit and benchmark it."*

---

## Phase 0–7 Workflow

| Phase | Purpose | Key Outputs &amp; Gates |
|---|---|---|
| **0. Triage** | Route Quick Mode vs Standard/System/Improve | Harness Cost-Benefit Gate |
| **1. Interview** | Capture triggers, I/O, invariants, edge cases (`<= 12` questions) | Bilingual EN/VI interview spec |
| **2. Design** | Compute complexity score &amp; pick from 7 blueprints | Optional `workspace.py init-state` (`4+1` files) |
| **3. Write** | Scaffold `SKILL.md`, pinned invariants, structured JSON errors | `quick_validate.py --strict`, `skill_audit.py` (`18` AP, `5` Sec) |
| **4. Evaluate** | Run `with_skill` vs baseline in isolated subagents | `pass@k` &amp; `pass^3`, confident-failure scan |
| **5. Iterate** | Inspect real outputs in HTML Eval Viewer (`feedback.json`) | Generalize fixes, re-run with `--previous-workspace` |
| **6. Optimize** | 20-query `eval_review.html` + 60/40 holdout `run_loop.py` | Held-out trigger score (`>= 90%`) + self-reflection |
| **7. Package** | Bump SemVer, build `.skill` archive, export to 8 tools | `CHANGELOG.md`, `<name>.skill`, multi-platform bundles |

All **19 scripts** under `skills/skill-creator/scripts/` plus `eval-viewer/generate_review.py` are documented with exact flags in [`docs/cli-reference.md`](docs/cli-reference.md).

---

## Documentation Map

| Diátaxis Quadrant | Guide | Focus |
|---|---|---|
| **Tutorial** | [`docs/getting-started.md`](docs/getting-started.md) | End-to-end first skill creation, benchmark &amp; packaging walkthrough |
| **How-to** | [`docs/platforms.md`](docs/platforms.md) | Antigravity, Claude Code, Codex, `npx skills`, 8-tool export &amp; `genai` pacing |
| **Reference** | [`docs/cli-reference.md`](docs/cli-reference.md) | Full flag reference for all 19 scripts, Eval Viewer, env vars &amp; `error_code` |
| **Explanation &amp; Data** | [`docs/architecture.md`](docs/architecture.md) · [`docs/benchmarks/v2-vs-v3.md`](docs/benchmarks/v2-vs-v3.md) | Agent Harness architecture, Windows pipe design &amp; empirical `v2` vs `v3` data |

---

## License &amp; Credits

Licensed under the [Apache License 2.0](LICENSE). See [`NOTICE`](NOTICE) for attributions to Anthropic's official `skill-creator` (Apache-2.0) and Skill Creator Ultra v1.1.0 (MIT).
