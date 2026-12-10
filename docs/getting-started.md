# Getting Started — Your First Benchmarked Skill (`v3.1.1`)

This tutorial walks you through installing `agy-skill-creator`, verifying your environment, scaffolding a skill, running static validation and security audits, executing a benchmark iteration, reviewing outputs in the HTML Eval Viewer, and packaging a `.skill` archive.

All commands below work with Python `3.10+` on **Windows (PowerShell)** and **macOS / Linux (bash)**.

---

## 1. Install the Plugin

Clone the repository and install using your platform's installer:

**Windows (PowerShell):**

```powershell
git clone https://github.com/ducanh223019/agy-skill-creator.git
Set-Location agy-skill-creator
$env:PYTHONUTF8 = "1"
powershell -ExecutionPolicy Bypass -File .\install.ps1 -Target plugin -Force
```

**macOS / Linux (bash):**

```bash
git clone https://github.com/ducanh223019/agy-skill-creator.git
cd agy-skill-creator
chmod +x install.sh
./install.sh --target plugin --force
```

> Using Antigravity CLI directly? Run `agy plugin install .` inside the cloned directory.

---

## 2. Verify Your Environment

Check Python, `agy` CLI detection, `google-genai` fallback configuration, and pacing settings:

**Windows (PowerShell):**

```powershell
python -B skills\skill-creator\scripts\check_env.py
```

**macOS / Linux (bash):**

```bash
python3 -B skills/skill-creator/scripts/check_env.py
```

If you want a minimal live connectivity test against the active backend, add `--probe`:

```bash
python3 -B skills/skill-creator/scripts/check_env.py --probe --json
```

---

## 3. Score Complexity & Scaffold a Skill

Before writing `SKILL.md`, score your workflow to choose an appropriate architecture blueprint (`basic`, `script`, `multi-resource`, `context-aware`, `safety-first`, `pipeline`, or `composable`):

```powershell
python -B skills\skill-creator\scripts\complexity_score.py --steps 5 --rules 4 --branches 2 --scripts
```

Create a `weekly-report` skill in your current workspace (`.agents/skills/weekly-report/`):

```powershell
python -B skills\skill-creator\scripts\scaffold_skill.py weekly-report --blueprint script --scope workspace --root .
```

On macOS / Linux, swap `\` for `/`:

```bash
python3 -B skills/skill-creator/scripts/scaffold_skill.py weekly-report --blueprint script --scope workspace --root .
```

> For multi-session or complex `pipeline` / `composable` skills, pass `--with-harness-state` (or run `workspace.py init-state`) to create `SPEC.md`, `PLAN.md`, `PROGRESS.md`, `DECISIONS.md`, and `features.json`.

---

## 4. Edit `SKILL.md`, Then Validate & Audit

Customize `.agents/skills/weekly-report/SKILL.md` (and `scripts/run.py` / `evals/evals.json`) with your real inputs, pinned invariants, 1-sentence `## Done Condition`, concrete examples, and `## Troubleshooting` steps.

Run the strict structural validator and 18-anti-pattern / 5-security-check static auditor:

**Windows (PowerShell):**

```powershell
python -B skills\skill-creator\scripts\quick_validate.py .agents\skills\weekly-report --strict
python -B skills\skill-creator\scripts\skill_audit.py .agents\skills\weekly-report --fail-under B
```

**macOS / Linux (bash):**

```bash
python3 -B skills/skill-creator/scripts/quick_validate.py .agents/skills/weekly-report --strict
python3 -B skills/skill-creator/scripts/skill_audit.py .agents/skills/weekly-report --fail-under B
```

Fix any reported warnings, anti-patterns (`AP01–AP18`), or security failures (`SEC1–SEC5`) before proceeding.

---

## 5. Run an Evaluation Iteration (`pass@k` & `pass^k`)

Create a sibling evaluation workspace (`weekly-report-workspace/iteration-1/`):

```powershell
python -B skills\skill-creator\scripts\workspace.py new-iteration weekly-report-workspace --evals .agents\skills\weekly-report\evals\evals.json
```

Execute `with_skill` vs `without_skill` runs headlessly with `run_benchmark.py` (using `--runs 3` to measure multi-trial reliability), or spawn parallel `invoke_subagent` runs inside Antigravity:

```powershell
python -B skills\skill-creator\scripts\run_benchmark.py `
  --skill-path .agents\skills\weekly-report `
  --evals .agents\skills\weekly-report\evals\evals.json `
  --iteration-dir weekly-report-workspace\iteration-1 `
  --baseline without_skill `
  --runs 3
```

Grade outputs, inspect confident-failure flags, and aggregate `pass@k` / `pass^k` statistics:

```powershell
python -B skills\skill-creator\scripts\grade_runs.py weekly-report-workspace\iteration-1 --llm-judge --backend auto
python -B skills\skill-creator\scripts\aggregate_benchmark.py weekly-report-workspace\iteration-1 --skill-name weekly-report --skill-path .agents\skills\weekly-report
```

---

## 6. Review Real Outputs in the HTML Eval Viewer

Launch the local HTML Eval Viewer to inspect outputs, diffs, `pass^3` reliability metrics, 7D scores, and security rollups, and submit `feedback.json`:

```powershell
python -B skills\skill-creator\eval-viewer\generate_review.py `
  weekly-report-workspace\iteration-1 `
  --skill-name weekly-report `
  --benchmark weekly-report-workspace\iteration-1\benchmark.json
```

In headless or sandboxed environments, export a self-contained static HTML file instead:

```bash
python3 -B skills/skill-creator/eval-viewer/generate_review.py \
  weekly-report-workspace/iteration-1 \
  --skill-name weekly-report \
  --benchmark weekly-report-workspace/iteration-1/benchmark.json \
  --static weekly-report-workspace/iteration-1/review.html
```

---

## 7. Package & Export

Once validation, auditing, reliability checks, and human review pass, bump your skill version, package a `.skill` archive, or export to other AI coding platforms:

```powershell
python -B skills\skill-creator\scripts\changelog.py .agents\skills\weekly-report --bump minor --type Added --message "Initial benchmarked release"
python -B skills\skill-creator\scripts\package_skill.py .agents\skills\weekly-report --output-dir dist
python -B skills\skill-creator\scripts\skill_export.py .agents\skills\weekly-report --platform all --output exports
```

---

## Next Steps

- Multi-platform installs, 8-target export, and Free Tier `google-genai` pacing: [`platforms.md`](platforms.md)
- Complete flag reference for all 19 scripts + Eval Viewer: [`cli-reference.md`](cli-reference.md)
- Agent Harness design, 18 anti-patterns, and Windows pipe architecture: [`architecture.md`](architecture.md)
- Empirical `v2.0.0` vs `v3.0.0` benchmark results: [`benchmarks/v2-vs-v3.md`](benchmarks/v2-vs-v3.md)
