# 18 Skill Anti-Patterns (AP01–AP18)

> Adapted from Skill Creator Ultra v1.1.0 (MIT) and upgraded with Agent Harness engineering invariants.

Use this catalog during Phase 3 (`skill_audit.py`), Phase 4 review, and Phase 5 iteration to spot structural and harness defects early.

| ID | English Name | Vietnamese Name | Severity | Audit signal |
|---|---|---|---|---|
| **AP01** | The Octopus | Skill Bạch Tuộc | Critical | Description chains > 2 "and"/"và" clauses or skill attempts unrelated jobs |
| **AP02** | The Ghost Description | Mô Tả Ma | Critical | Missing description, `< 30` chars, or no trigger phrasing |
| **AP03** | The Air Instructions | Hướng Dẫn Gió | Critical | Instructions rely on vague verbs ("process", "handle", "check", "xử lý") |
| **AP04** | The No-Example Skill | Skill Không Ví Dụ | Warning | Missing `# Examples` / no concrete Input -> Output samples |
| **AP05** | The Open Gate | Cổng Mở | Warning | Missing `# Constraints` / no explicit boundaries |
| **AP06** | The Novel | Skill Tiểu Thuyết | Warning | `SKILL.md` > 500 lines or body >= 24,000 bytes |
| **AP07** | The Jargon Bot | Bot Thuật Ngữ | Info | Dense unexplained buzzwords where plain operational steps belong |
| **AP08** | The Circus Trigger | Trigger Quá Rộng | Warning | Overly broad description without negative triggers (`"Don't use for ..."`) |
| **AP09** | The Scaffolding Only | Chỉ Có Khung | Warning | Empty subdirectories (`scripts/`, `references/`, `examples/`) or stub sections |
| **AP10** | The Crystal Ball | Quả Cầu Pha Lê | Warning | Instructions silently assume stack/paths/env without inspecting or asking |
| **AP11** | The YOLO Deployer | Deploy Bừa | Critical | Production/destructive commands with no Step 0 safety check or confirm gate |
| **AP12** | The Copy-Paste Goal | Goal Sao Chép | Info | `# Goal` merely repeats `description` verbatim instead of stating purpose/outcome |
| **AP13** | The Feature Creep | Phình Tính Năng | Warning | Scope expands iteratively into unrelated features instead of composing skills |
| **AP14** | The Silent Failure | Lỗi Im Lặng | Critical | No error-handling paths for missing files, bad encodings, or non-zero exits |
| **AP15** | The Frozen Skill | Skill Đóng Băng | Warning | Missing `CHANGELOG.md`, version tracking, or stale unmaintained instructions |
| **AP16** | The Open-Ended Loop | Vòng Lặp Vô Định | Warning | Missing both a 1-sentence Done Condition and an explicit verification step |
| **AP17** | The Blind Error | Lỗi Mù Mờ | Warning | Bundled scripts/MCP workflows lack structured actionable error recovery (`expected`, `next_step`, isolation check) |
| **AP18** | The Buried Rule | Quy Tắc Bị Chôn Vùi | Warning | `README.md` inside skill dir, or long `SKILL.md` (>150 lines) without front-loaded Critical/Pinned invariants |

---

## Detailed Breakdown & Fixes

### AP01 — The Octopus (*Skill Bạch Tuộc*)
- **Symptom**: One skill tries to lint, test, deploy, write release notes, and notify Slack.
- **Why it fails**: Dilutes triggering precision and blows up the instruction budget.
- **Fix**: Apply Single Responsibility (1 skill = 1 job). Split into focused skills (`code-reviewer`, `app-deployer`) and connect them via the `composable` blueprint.
- **Detection**: `name` contains `-and-` or `description` links >= 3 unrelated verbs.

### AP02 — The Ghost Description (*Mô Tả Ma*)
- **Symptom**: `description: Helpful coding assistant` or `< 30` chars.
- **Why it fails**: `description` is the only text seen before activation—vague descriptions never trigger.
- **Fix**: State **[Action] + [Object/Standard] + [When to trigger] + [Don't use for ...]**.
- **Detection**: Length `< 30` chars or missing trigger context (`use when`, `dùng khi`, etc.).

### AP03 — The Air Instructions (*Hướng Dẫn Gió*)
- **Symptom**: `1. Analyze request. 2. Process data. 3. Check output.`
- **Why it fails**: Every agent interprets "process" or "check" differently, producing inconsistent outputs.
- **Fix**: Use concrete semantic verbs: `Parse`, `Validate against schema`, `Transform columns`, `Count output rows`.
- **Detection**: High ratio of blurry verbs (`process`, `handle`, `optimize`, `check`, `xử lý`, `kiểm tra`) without concrete targets.

### AP04 — The No-Example Skill (*Skill Không Ví Dụ*)
- **Symptom**: Zero examples or placeholders (`Input: data -> Output: result`).
- **Why it fails**: Examples anchor format and tone far better than prose rules alone.
- **Fix**: Provide >= 2 contrasting examples (1 Happy Path + 1 Edge/Error Case) with realistic data.
- **Detection**: Missing `# Examples` heading and no `examples/` directory.

### AP05 — The Open Gate (*Cổng Mở*)
- **Symptom**: No `# Constraints` section or zero boundary conditions.
- **Why it fails**: Without clear limits, the agent may overwrite inputs, leak PII, or improvise risky commands.
- **Fix**: Ask *"What is the worst failure?"* and add prioritized constraints (Security > Operations > Conventions) explaining **why**.
- **Detection**: Missing `# Constraints` or zero prohibition/guardrail rules.

### AP06 — The Novel (*Skill Tiểu Thuyết*)
- **Symptom**: `SKILL.md` spans 700+ lines with every template and edge case inline.
- **Why it fails**: Exceeds Antigravity's 500-line recommendation and risks hitting the 24,000-byte preloaded truncation ceiling.
- **Fix**: Keep core workflow in `SKILL.md` (`150-350` lines) and offload templates, schemas, and domain variants to `references/` (loaded on demand).
- **Detection**: Line count `>= 500` or body size `>= 24,000` bytes.

### AP07 — The Jargon Bot (*Bot Thuật Ngữ*)
- **Symptom**: `"Implement idempotent CAP-aware pipeline with exactly-once semantics"` when simple steps suffice.
- **Why it fails**: Unexplained buzzwords add ambiguity for both users and models.
- **Fix**: Spell out the concrete invariant (`"Deduplicate rows by id before inserting so reruns never create duplicates"`).
- **Detection**: Dense buzzword phrases without operational definitions.

### AP08 — The Circus Trigger (*Trigger Quá Rộng*)
- **Symptom**: `description: Helps write code and debug apps` (no boundaries).
- **Why it fails**: Fires on unrelated prompts, stealing context and frustrating users.
- **Fix**: Narrow the domain and append `"Don't use for ... (use <other-skill> instead)"`.
- **Detection**: Broad generic phrases lacking negative triggers (`Don't use for` / `KHÔNG dùng cho`).

### AP09 — The Scaffolding Only (*Chỉ Có Khung*)
- **Symptom**: Empty `scripts/`, `references/`, or `examples/` directories, or `TODO` stubs left in `SKILL.md`.
- **Why it fails**: Wastes filesystem clutter and misleads the agent into trying to read empty files.
- **Fix**: Only create directories with real content; delete unused scaffold folders.
- **Detection**: Empty subdirectories or `TODO` / `<placeholder>` markers left behind.

### AP10 — The Crystal Ball (*Quả Cầu Pha Lê*)
- **Symptom**: `"Read package.json and build with webpack"` without verifying if the project uses Python or Vite.
- **Why it fails**: Guessing tools or file paths fails silently or breaks unrelated repos.
- **Fix**: Inspect project files first (`package.json`, `pyproject.toml`), branch explicitly, and ask the user when uncertain.
- **Detection**: Hardcoded framework/tool assumptions without a detection or ask-back branch.

### AP11 — The YOLO Deployer (*Deploy Bừa*)
- **Symptom**: Runs `deploy`, `DROP TABLE`, `DELETE`, or `rm -rf` directly with no environment check or confirmation.
- **Why it fails**: Irreversible actions cannot be undone once executed.
- **Fix**: Add Step 0 Safety Check, distinguish Block / Confirm / Allow, support `--dry-run`, and require explicit user confirmation before production changes.
- **Detection**: Destructive/production keywords without confirmation or safety gate instructions.

### AP12 — The Copy-Paste Goal (*Goal Sao Chép*)
- **Symptom**: `# Goal` repeats the YAML `description` sentence word-for-word.
- **Why it fails**: Wastes tokens without telling the model the *why* or measurable success state.
- **Fix**: `description` = what + when to trigger; `# Goal` = why + measurable outcome (`"Cut weekly reporting from 30m to 2m with 0 missing blockers"`).
- **Detection**: High lexical overlap between `description` and `# Goal`.

### AP13 — The Feature Creep (*Phình Tính Năng*)
- **Symptom**: A formatter skill grows into git branching, PR creation, code review, and Jira syncing.
- **Why it fails**: Increases regressions and instruction drift across edits.
- **Fix**: Keep the core skill focused; split new workflows into separate skills connected via `composable` orchestration.
- **Detection**: `SKILL.md` step count > 12 or unrelated section proliferation across versions.

### AP14 — The Silent Failure (*Lỗi Im Lặng*)
- **Symptom**: Instructions never mention missing files, empty outputs, encoding mismatches, or non-zero script exit codes.
- **Why it fails**: The agent masks errors or hallucinates data instead of stopping or asking.
- **Fix**: Add explicit failure branches (`If file missing -> report path and ask`, `If exit code != 0 -> read stderr and halt`).
- **Detection**: Zero error-handling keywords (`error`, `fail`, `stderr`, `missing`, `fallback`, `lỗi`) in `# Instructions`.

### AP15 — The Frozen Skill (*Skill Đóng Băng*)
- **Symptom**: Skill has no `CHANGELOG.md`, no version history, and relies on deprecated flags or tools.
- **Why it fails**: Undocumented edits break downstream users and hide regressions.
- **Fix**: Maintain `CHANGELOG.md` via `changelog.py`, bump SemVer on meaningful changes, and review skills quarterly.
- **Detection**: Missing `CHANGELOG.md` and missing version metadata.

### AP16 — The Open-Ended Loop (*Vòng Lặp Vô Định*)
- **Symptom**: `SKILL.md` gives steps to execute but never defines a verifiable completion criterion or final verification step.
- **Why it fails**: Agents either stop prematurely after partial work or keep looping without knowing when "done" holds.
- **Fix**: Add a 1-sentence `## Done Condition` and a final deterministic verification step (`validate`, `verify`, `test`).
- **Detection**: Missing both done/stop criteria and verification keywords in `SKILL.md`.

### AP17 — The Blind Error (*Lỗi Mù Mờ*)
- **Symptom**: Scripts exit non-zero with `"Invalid request"` or MCP workflows omit troubleshooting/isolation steps.
- **Why it fails**: Models guess randomly when error messages omit what field failed, what format was expected, and what to do next.
- **Fix**: Return structured JSON errors (`error_code`, `field`, `expected`, `next_step`) on `stderr`, and document raw MCP isolation checks.
- **Detection**: Script raises/exits without structured error guidance, or mentions MCP without troubleshooting steps.

### AP18 — The Buried Rule (*Quy Tắc Bị Chôn Vùi*)
- **Symptom**: A `README.md` sits inside the skill folder, or critical invariants are buried past line 150 where compaction drops them.
- **Why it fails**: Compaction erases unpinned mid-file rules; inner `README.md` clutters skill discovery.
- **Fix**: Place `## Critical Invariants (Pinned)` in the top 60 lines of `SKILL.md` and keep `README.md` at the repo root only.
- **Detection**: `README.md` inside skill folder, or >150-line `SKILL.md` with no top-60 invariant heading.
