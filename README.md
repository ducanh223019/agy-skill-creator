# Antigravity Skill Creator Plugin (Windows-First, EN / VI)

An optimized `skill-creator` plugin and reusable `.skill` distribution for **Google Antigravity** (`agy` CLI, Antigravity App, and Antigravity IDE) on Windows.

It merges:
- **Anthropic's official `skill-creator` (Apache-2.0)**: 5-step evaluation/iteration loop, independent `with_skill` vs `without_skill`/`old_skill` subagent benchmarking, `aggregate_benchmark.py` (`pass@k` vs `pass^k` worst-of-k reliability, variance, tool-call deltas), `grade_runs.py` (confident-failure detection, outcome file assertions), interactive HTML Eval Viewer (`eval-viewer/generate_review.py`), and 20-query 60/40 holdout description tuning (`run_loop.py`, `run_eval.py`, `improve_description.py`, `assets/eval_review.html`).
- **Skill Creator Ultra (MIT) + Agent Harness Engineering (`v3.0.0`)**: Guided bilingual (EN / VI) creation, Fast Track / Quick Mode, Harness Cost-Benefit Gate, 4+1 persistent state files (`workspace.py init-state`), Complexity Score, 7 Blueprints, **18 Anti-Patterns (AP01–AP18)**, 7D grading (S–F), 5 Security Checks, structured JSON script errors, Keep-a-Changelog versioning, and 8-platform export.

All POSIX-only blockers (`select.select` on subprocess pipes, `lsof`, `.claude/commands/`, `nohup`, `/tmp`) have been replaced with Windows-native equivalents (background reader threads + queues, `taskkill` / `netstat`, UTF-8 everywhere, `.agents/skills/<clean-name>/SKILL.md`, and PowerShell commands).

---

## Plugin Layout

```text
d:\Skill Antigravity\
├── plugin.json                            # Antigravity plugin manifest (v3.0.0)
├── README.md                              # Documentation (EN / VI)
├── LICENSE                                # Apache-2.0 + MIT attribution
├── install.ps1                            # Windows PowerShell installer (-Force safe)
├── dist/
│   └── skill-creator.skill                # Packaged .skill archive (ZIP, POSIX paths)
├── docs/
│   ├── RESEARCH_SYNTHESIS.md              # PDF #1, PDF #2, Anthropic public + live probe synthesis
│   ├── SPEC_V3.md                         # v3.0.0 traceability specification
│   ├── V2_VS_V3_COMPARISON.md             # Live multi-threaded v2 vs v3 A/B comparison
│   ├── V1_AUDIT.md                        # Explicit v1 audit & V1-01..V1-11 fix log
│   └── CROSS_TESTING.md                   # Independent subagent cross-testing matrix
├── tests/
│   └── test_skill_creator.py              # Automated Windows test suite
└── skills/
    └── skill-creator/
        ├── SKILL.md                       # Core skill instructions (<24 KB, <500 lines)
        ├── CHANGELOG.md                   # Semantic versioning history
        ├── agents/                        # Subagent prompts: grader, comparator, analyzer
        ├── assets/                        # eval_review.html (trigger query editor)
        ├── eval-viewer/                   # generate_review.py + viewer.html
        ├── phases/                        # Phase 0–7 modular workflow guides
        ├── references/                    # Harness design, schemas, 18 anti-patterns, 7 blueprints, 7D, security, Windows notes
        ├── scripts/                       # 19 Windows-safe Python CLIs (stdlib-only core)
        ├── templates/                     # SKILL, CHANGELOG, evals, trigger_evals, interview templates
        └── vi/                            # Vietnamese guided interview, workflow & glossary
```

---

## Installation on Windows

### Option 1: Install as an Antigravity Plugin (Recommended)

Via Antigravity CLI (`agy`):

```powershell
agy plugin install "d:\Skill Antigravity"
```

Or using the included Windows PowerShell installer (copies the runtime plugin layout — `plugin.json`, `README.md`, `LICENSE`, `skills/`, excluding `docs/`, `tests/`, `dist/`, `.gitignore` — to `%USERPROFILE%\.gemini\config\plugins\skill-creator`):

```powershell
powershell -ExecutionPolicy Bypass -File "d:\Skill Antigravity\install.ps1" -Target plugin
```

If the destination already exists, `install.ps1` refuses to overwrite it unless `-Force` is passed:

```powershell
powershell -ExecutionPolicy Bypass -File "d:\Skill Antigravity\install.ps1" -Target plugin -Force
```

### Option 2: Install from the `.skill` Archive

> Note: `-FromArchive` is supported only for `-Target global-skill` and `-Target workspace-skill` (not `-Target plugin`). Pass `-Force` when upgrading an existing install.

Install globally for all workspaces (`%USERPROFILE%\.gemini\config\skills\skill-creator`):

```powershell
powershell -ExecutionPolicy Bypass -File "d:\Skill Antigravity\install.ps1" -Target global-skill -FromArchive "d:\Skill Antigravity\dist\skill-creator.skill" -Force
```

Install into a specific workspace (`<your-repo>\.agents\skills\skill-creator`):

```powershell
powershell -ExecutionPolicy Bypass -File "d:\Skill Antigravity\install.ps1" -Target workspace-skill -WorkspacePath "C:\path\to\your-repo" -FromArchive "d:\Skill Antigravity\dist\skill-creator.skill" -Force
```

Or simply unzip `dist\skill-creator.skill` into `<your-repo>\.agents\skills\` (or `%USERPROFILE%\.gemini\config\skills\`).

---

## Backend Setup (for Automated Trigger Optimization & Headless Runs)

All execution scripts (`run_eval.py`, `improve_description.py`, `run_loop.py`, `run_benchmark.py`, `grade_runs.py --llm-judge`) automatically detect the best available backend (`--backend auto|agy|genai`):

1. **Antigravity CLI (`agy`)** *(preferred)*: Install `agy`, sign in once interactively (`agy`), or set `$env:SKILL_CREATOR_AGY_PATH = "C:\path\to\agy.exe"`.
2. **Gemini API (`google-genai`)**:
   ```powershell
   pip install google-genai
   $env:GEMINI_API_KEY = "your-api-key"
   ```

Verify readiness anytime:

```powershell
$env:PYTHONUTF8 = "1"
python "d:\Skill Antigravity\skills\skill-creator\scripts\check_env.py"
```

---

## Quick Usage (EN / VI)

Once installed, invoke `/skill-creator` or just describe what you want in English or Vietnamese:
- *"Create a skill that generates weekly engineering status reports from Jira and Git commits."*
- *"Tạo một skill tự động viết báo cáo tuần gửi sếp, sau đó chạy benchmark và tối ưu description giúp em."*

### Key Scripts

```powershell
# 1. Complexity score & scaffold
python skills\skill-creator\scripts\complexity_score.py --steps 5 --rules 4 --branches 2 --scripts
python skills\skill-creator\scripts\scaffold_skill.py weekly-report --blueprint basic --scope workspace --root .

# 2. Validate & audit (18 anti-patterns, 5 security checks, static 7D score)
python skills\skill-creator\scripts\quick_validate.py .agents\skills\weekly-report --strict
python skills\skill-creator\scripts\skill_audit.py .agents\skills\weekly-report --fail-under B

# 3. Evaluation workspace (plus optional 4+1 harness state), grading, pass^k benchmark, and HTML Eval Viewer
python skills\skill-creator\scripts\workspace.py init-state weekly-report-workspace --skill-name weekly-report
python skills\skill-creator\scripts\workspace.py new-iteration weekly-report-workspace --evals .agents\skills\weekly-report\evals\evals.json
python skills\skill-creator\scripts\grade_runs.py weekly-report-workspace\iteration-1
python skills\skill-creator\scripts\aggregate_benchmark.py weekly-report-workspace\iteration-1 --skill-name weekly-report
python skills\skill-creator\eval-viewer\generate_review.py weekly-report-workspace\iteration-1 --skill-name weekly-report --benchmark weekly-report-workspace\iteration-1\benchmark.json

# 4. Trigger description optimization (20 queries, 60/40 holdout, 3 runs/query, up to 5 iterations)
python skills\skill-creator\scripts\generate_eval_review.py --eval-set weekly-report-workspace\trigger_evals.json --skill-path .agents\skills\weekly-report -o weekly-report-workspace\eval_review.html --open
python skills\skill-creator\scripts\run_loop.py --eval-set weekly-report-workspace\trigger_evals.json --skill-path .agents\skills\weekly-report --max-iterations 5 --runs-per-query 3 --holdout 0.4 --verbose

# 5. Version bump, .skill packaging & cross-platform export
python skills\skill-creator\scripts\changelog.py .agents\skills\weekly-report --bump minor --type Added --message "Initial benchmarked release"
python skills\skill-creator\scripts\package_skill.py .agents\skills\weekly-report --output-dir dist
python skills\skill-creator\scripts\skill_export.py .agents\skills\weekly-report --platform all --output exports
```

---

## Running Tests & Audit Documentation

```powershell
$env:PYTHONUTF8 = "1"
python -B -m unittest discover -s tests -v
```

For full engineering traceability:
- **v3 Research & Spec**: [`docs/RESEARCH_SYNTHESIS.md`](docs/RESEARCH_SYNTHESIS.md), [`docs/SPEC_V3.md`](docs/SPEC_V3.md), and [`docs/V2_VS_V3_COMPARISON.md`](docs/V2_VS_V3_COMPARISON.md) — deep research synthesis, v3 traceability matrix, and live multi-threaded `v2` vs `v3` A/B benchmark report.
- **v1 Audit & v2 Cross-Testing**: [`docs/V1_AUDIT.md`](docs/V1_AUDIT.md) and [`docs/CROSS_TESTING.md`](docs/CROSS_TESTING.md) — baseline audit (`V1-01`–`V1-11`) and verification matrix.

## License

Licensed under the [Apache License 2.0](LICENSE). Portions adapted from Anthropic's `skill-creator` (Apache-2.0) and Skill Creator Ultra v1.1.0 (MIT).
