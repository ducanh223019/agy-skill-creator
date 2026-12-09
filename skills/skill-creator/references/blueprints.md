# Skill Blueprints (7 Architectural Archetypes)

> Adapted from Skill Creator Ultra v1.1.0 (MIT).

Pass `--blueprint` to `scaffold_skill.py` using one of these 7 archetypes. Complex skills may combine up to 3 patterns cleanly.

```powershell
python "<skill-creator>\scripts\scaffold_skill.py" "<skill-name>" --blueprint <name> --scope workspace --description "..."
```

---

## 1. `basic` — Simple Single-File Skill (Score 1–5)
**When to use**: Deterministic prose transform, checklist, or structured summary needing no scripts or extra reference files.
```text
<skill-name>/
├── SKILL.md
├── CHANGELOG.md
└── evals/evals.json
```
**Skeleton**:
```markdown
---
name: meeting-summarizer
description: Summarize raw meeting transcripts into decisions, owners, and deadlines. Use when user asks for meeting notes or action items. Don't use for writing formal emails.
---
# Goal
Turn noisy meeting notes into an actionable summary under 1 page.
# Instructions
1. Extract participants, key discussions, decisions, and action items (owner + due date).
2. Format using the exact output table in `# Examples`.
3. Verify every action item lists an owner (mark `[TBD]` and ask if missing).
# Examples
## Example 1: Happy Path / ## Example 2: Missing Owners
# Constraints
- Keep under 350 words; explain why (mobile readability).
```

---

## 2. `script` — Executable CLI / Deterministic Helper (Score 13–21+)
**When to use**: Math, financial/tax calculations, CSV/JSON/PDF parsing, API calls, or system automation where scripts beat LLM arithmetic.
```text
<skill-name>/
├── SKILL.md
├── CHANGELOG.md
├── scripts/
│   └── main.py          # argparse, --help, --dry-run, JSON stdout, stderr errors
├── examples/
│   └── usage.md
└── evals/evals.json
```
**Skeleton**:
```markdown
# Instructions
1. Treat `scripts/main.py` as a black box—run `python scripts/main.py --help` first; do not read source code unless debugging.
2. Map user request parameters to flags (e.g., `--input`, `--format`, `--dry-run`).
3. Run the script; check exit code:
   - `0` -> Parse stdout JSON and report summary.
   - `!= 0` -> Read stderr, diagnose input vs environment error, stop and ask user.
```

---

## 3. `multi-resource` — Template & Spec Heavy (Score 13–20)
**When to use**: Multiple output templates, company style guides, schemas, or domain glossaries (> 50 lines per variant or >= 3 variants).
```text
<skill-name>/
├── SKILL.md
├── CHANGELOG.md
├── references/
│   ├── templates/
│   │   ├── weekly.md
│   │   └── incident.md
│   └── style_guide.md
├── examples/
│   └── sample_report.md
└── evals/evals.json
```
**Skeleton**:
```markdown
# Instructions
1. Identify report type (`weekly` or `incident`).
2. Read ONLY the matching template in `references/templates/<type>.md` plus `references/style_guide.md` (lazy loading saves context).
3. Populate every required section; write `"None"` rather than deleting empty sections.
```

---

## 4. `context-aware` — Adaptive Strategy Router (Score 10–20)
**When to use**: Behavior adapts to project tech stack, framework, OS, or input format.
```text
<skill-name>/
├── SKILL.md
├── CHANGELOG.md
├── references/
│   └── strategies/
│       ├── react.md
│       ├── python.md
│       └── fallback_generic.md
├── examples/
└── evals/evals.json
```
**Skeleton**:
```markdown
# Instructions
1. Inspect workspace markers (`package.json`, `pyproject.toml`, `go.mod`) before acting—never assume stack (AP10).
2. Select one strategy file:
   - React/TS -> read `references/strategies/react.md`
   - Python -> read `references/strategies/python.md`
   - Unknown -> read `references/strategies/fallback_generic.md` or ask user.
```

---

## 5. `safety-first` — Guardrails & Confirmation Gates (Score 15–25+)
**When to use**: Production deployments, database writes/migrations, destructive file ops, PII, or credentials.
```text
<skill-name>/
├── SKILL.md
├── CHANGELOG.md
├── scripts/             # Optional; must implement --dry-run
├── references/
│   ├── dangerous_patterns.md   # Block / Confirm / Allow rules
│   └── rollback_guide.md
└── evals/evals.json
```
**Skeleton**:
```markdown
# Instructions
## Step 0: Safety Gate (Mandatory Before Execution)
1. Identify target environment (`dev`, `staging`, `prod`).
2. Check proposed commands against `references/dangerous_patterns.md`:
   - **Block**: `DROP DATABASE`, `rm -rf /`, un-scoped `DELETE` -> refuse and explain risk.
   - **Confirm**: Production writes or > 100 rows affected -> display exact impact + preview `--dry-run`, wait for explicit confirmation.
3. Verify backup/rollback readiness (`references/rollback_guide.md`) before proceeding.
```

---

## 6. `pipeline` — Multi-Stage Gated Workflow (Score 15–25+)
**When to use**: `>= 5` sequential stages where each stage depends on the prior gate passing.
```text
<skill-name>/
├── SKILL.md
├── CHANGELOG.md
├── scripts/             # Optional stage runners
├── references/
│   └── rollback_guide.md
└── evals/evals.json
```
**Skeleton**:
```markdown
# Instructions
Run stages strictly in order; halt immediately on any FAIL:
- **Stage 1 (Lint)** -> Run linter. FAIL? Report errors and stop.
- **Stage 2 (Test)** -> Run unit tests. FAIL? Report failing specs and stop.
- **Stage 3 (Build)** -> Build artifact. FAIL? Diagnose build log and stop.
- **Stage 4 (Release)** -> Require explicit user confirmation, publish, run health check. FAIL? Execute `references/rollback_guide.md`.
Print status progress after each stage: `[PASS] Lint -> [PASS] Test -> [RUN] Build -> [WAIT] Release`.
```

---

## 7. `composable` — Multi-Skill Orchestrator (System Mode)
**When to use**: Complex end-to-end workflows split into standalone single-purpose skills (`<= 5` child skills, depth `<= 2`, no cycles).
```text
<orchestrator-skill>/
├── SKILL.md
├── CHANGELOG.md
├── references/
│   └── io_contracts.md
└── evals/evals.json
```
**Skeleton**:
```markdown
# Instructions
1. Invoke `code-linter` on target paths; pass file list, wait for PASS/FAIL summary.
   - If FAIL -> stop pipeline and return lint issues.
2. In parallel (if independent), invoke `security-reviewer` and `test-writer`.
3. Merge findings sorted by severity (Critical > Warning > Info) using the format in `references/io_contracts.md`.
```

---

## Quick Domain Mapping

| Use case | Recommended blueprint / combo |
|---|---|
| Meeting notes / Commit formatter | `basic` |
| CSV/JSON/Invoice converter | `script` + `multi-resource` |
| Company weekly/monthly report writer | `multi-resource` + `context-aware` |
| PR code review assistant | `context-aware` + `composable` |
| Database migration / Prod deployer | `pipeline` + `safety-first` + `script` |
