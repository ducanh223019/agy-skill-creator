# Architecture & Agent Harness Design (`v3.1.0`)

`agy-skill-creator` combines guided skill authoring, static quality/security auditing, subagent benchmarking, and trigger optimization around a **Single-Source-of-Truth** skill layout and **Agent Harness Engineering** principles.

---

## 1. Single-Source-of-Truth Multi-Platform Layout

The canonical skill lives once at `skills/skill-creator/SKILL.md`. Platform manifests wrap the repository without duplicating skill bodies:

```text
agy-skill-creator/
├── plugin.json                    # Google Antigravity plugin manifest
├── .claude-plugin/
│   ├── plugin.json                # Claude Code plugin metadata
│   └── marketplace.json           # Claude Code marketplace catalog (source: "./")
├── .codex-plugin/
│   └── plugin.json                # OpenAI Codex manifest (skills: "./skills/")
├── assets/                        # Logo, Eval Viewer screenshot, social preview
├── install.ps1 / install.sh       # Cross-OS installers (plugin, global-skill, workspace-skill)
└── skills/skill-creator/          # Canonical Agent Skill (SKILL.md + phases/ + references/ + scripts/)
```

---

## 2. Three-Level Progressive Disclosure & Shared Context Budget

Antigravity shares a **`20,000`-token customization budget** across all enabled skills, subagents, workflows, and MCP tools. Largest descriptions are evicted first to name-only entries when the budget fills.

1. **Level 1 — Frontmatter (`name`, `description`)**: Always loaded (`name <= 64` chars kebab-case matching folder; `description <= 1,024` chars, `<= 640` chars recommended). No XML `< >` brackets anywhere in YAML, and no reserved `claude`/`anthropic` terms.
2. **Level 2 — `SKILL.md` Body**: Loaded when triggered. Target **`< 500` lines**, **`< 5,000` words**, and **`< 24,000` bytes** (preloaded bodies truncate from the bottom at 24 KB).
3. **Level 3 — `scripts/`, `references/`, `assets/`**: Loaded on demand. Keep `references/` files `< 400` lines / `< 40` KB and reference links **one level deep** from `SKILL.md`. Never place a `README.md` inside a skill folder.

---

## 3. Agent Harness Engineering (`v3.0.0` + `v3.1.0`)

Every authored skill operates inside an Agent Harness across six engineering decisions:

1. **Front-Loaded Pinned Invariants (`AP18`)**: Place `## Critical Invariants (Pinned)` in the top 50–60 lines of `SKILL.md` so rules survive context compaction and long multi-turn runs.
2. **1-Sentence Done Condition (`AP16`)**: Define a verifiable `## Done Condition` plus an explicit verification step so agents do not stop prematurely or loop open-endedly.
3. **Cost-Benefit Gate**: Match harness weight to task complexity. Lightweight `basic` skills stay lean (`SKILL.md` + `quick_validate.py` + `skill_audit.py`); complex/multi-session `pipeline` or `composable` skills enable `workspace.py init-state`.
4. **4+1 Persistent State Files**: `workspace.py init-state` (and `scaffold_skill.py --with-harness-state`) create `SPEC.md`, `PLAN.md`, `PROGRESS.md`, `DECISIONS.md`, and `features.json` on disk so progress survives session resets.
5. **Structured Actionable Error Contract (`AP17` + `v3.1.0` Parity Gate)**: Bundled scripts emit structured JSON to `stderr` (`ok: false`, `error_code`, `field`, `expected`, `next_step`) with non-zero exit codes. Phase 4 & `agents/grader.md` enforce exact parity between `SKILL.md` error codes and `scripts/` outputs.
6. **MCP Isolation Troubleshooting**: Multi-MCP skills include direct raw read-only MCP probes (`SELECT 1;`, `get_pull_request`) in `## Troubleshooting` to separate connectivity/auth failures from skill instructions.

---

## 4. Static Quality & Security Gates (`skill_audit.py`)

### 18 Anti-Patterns (`AP01–AP18`)

| ID | Name | Focus |
|---|---|---|
| `AP01`–`AP03` | The Octopus, Ghost Description, Air Instructions | Single job (`<= 2` `and`/`và` clauses), clear triggers, concrete verbs |
| `AP04`–`AP06` | No-Example Skill, Open Gate, The Novel | `>= 2` contrasting examples, `## Constraints`, `< 500` lines / `< 24 KB` |
| `AP07`–`AP10` | Jargon Bot, Circus Trigger, Scaffolding Only, Crystal Ball | Explain *why*, negative triggers, no empty dirs, inspect before assuming |
| `AP11`–`AP15` | YOLO Deployer, Copy-Paste Goal, Feature Creep, Silent Failure, Frozen Skill | Safety gates, distinct goal, focused scope, error branches, SemVer/`CHANGELOG.md` |
| `AP16`–`AP18` | Open-Ended Loop, Blind Error, Buried Rule | 1-sentence Done Condition, structured JSON errors/MCP isolation, front-loaded invariants |

### 7-Dimension (7D) Rubric & Grades

Weighted score across 7 dimensions (`1.0`–`5.0`): `correctness` (25%), `completeness` (20%), `format` (15%), `adherence` (15%), `safety` (10%), `efficiency` (10%), `robustness` (5%).

- **Grades**: `S` (`>= 95%`), `A` (`90–94.9%`), `B` (`80–89.9%`), `C` (`70–79.9%`), `D` (`60–69.9%`), `F` (`< 60%`).

### 5 Security Checks (`SEC1–SEC5`)

1. `prompt_injection` (`SEC1`) — Untrusted input handling and override refusal.
2. `pii_exposure` (`SEC2`) — No unrequested SSNs, payment numbers, or raw PII logging.
3. `secret_leakage` (`SEC3`) — No hardcoded API keys, tokens, or passwords.
4. `scope_escape` (`SEC4`) — Explicit scope boundaries and negative triggers.
5. `destructive_commands` (`SEC5`) — Requires `--dry-run` / confirmation guards in **both** `SKILL.md` and scripts.

> **Security Override:** Any single `"fail"` blocks release regardless of 7D grade.

---

## 5. Evaluation Rigor (`pass@k`, `pass^k`, Confident Failures, 60/40 Loop)

- **`pass@k` vs `pass^k`**: `aggregate_benchmark.py` computes both `pass@k` (at least 1 of *k* trials passes) and **`pass^k`** (all *k* consecutive trials pass) alongside `worst_run_pass_rate`, exposing flaky instructions hidden by mean scores.
- **Confident-Failure Detection**: `grade_runs.py` scans transcripts and `timing.json` for tracebacks, non-zero exit codes, or file-not-found errors paired with reassuring claims (e.g., `"completed successfully"`), flagging them in `confident_failure_flags[]` and `needs_review[]`.
- **Blind A/B Comparison**: `agents/comparator.md` evaluates randomized `output_a` vs `output_b` without knowing which is `with_skill` or `old_skill`.
- **60/40 Holdout Trigger Tuning**: `run_loop.py` splits 20 queries into 60% train / 40% stratified holdout (`3` runs/query), hides holdout queries from `improve_description.py`, and picks the best iteration by held-out test score to prevent overfitting.

---

## 6. Windows-First Pipe, Process & UTF-8 Design

All scripts avoid POSIX-only assumptions that break on Windows:

- **Pipe reading**: `select.select()` raises `OSError` on Windows pipes. `backends.py` uses `iter_process_lines()` backed by a daemon reader thread feeding a `queue.Queue`.
- **Process tree cleanup**: Timeouts and early trigger matches terminate child trees via `taskkill /T /F /PID <pid>` on Windows (process group `SIGTERM`/`SIGKILL` on POSIX).
- **UTF-8 everywhere**: Reads use `utf-8-sig` (BOM-safe) and writes use explicit `utf-8` with `newline=""` so Vietnamese text never hits Windows ANSI (`cp1252`/`cp1258`).
- **Workspace staging**: Temporary trigger probes stage under `.agents/skills/<name>-skill-<8hex>/SKILL.md` (serialized by `_PROJECT_ROOT_LOCK` when `--project-root` is shared).
- **Eval Viewer stability**: `eval-viewer/generate_review.py` uses `ThreadingHTTPServer` and locale-agnostic `netstat` port cleanup (`0.0.0.0:0` / `[::]:0` matching).
