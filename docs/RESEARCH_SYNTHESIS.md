# Deep Research Synthesis: Agent Skills & Agent Harness Engineering (`skill-creator` v2 → v3)

- **Date:** `2026-12-10`
- **Target Repository:** `d:\Skill Antigravity` (`v2.0.0` baseline @ `ff868f2`)
- **Synthesized Sources:**
  1. **PDF #1:** *Hướng dẫn đầy đủ để xây dựng Skills cho Claude* (Anthropic guide, translated by Bùi Thuỷ Lực, 37 pages — complete extraction in `pdf1_synthesis.md`)
  2. **PDF #2:** *Cẩm nang thực hành Agent Harness — Cách để thiết kế Agent Harness: 6 quyết định để bạn có thể yên tâm giao việc cho AI agent* (8-page handbook OCR)
  3. **Public Anthropic Technical Materials:** Engineering blog posts, `anthropics/skills`, `agentskills.io`, and public talks/posts by Barry Zhang, Mahesh Murag, and Thariq Shihipar
  4. **Empirical Live Backend Probe:** 29 Gemini models listed on configured `GEMINI_API_KEY` + live `agy` CLI `v1.5.25` (`BASELINE_V2.md`)

---

## 1. Source 1 — PDF #1: *Hướng dẫn đầy đủ để xây dựng Skills cho Claude* (37 Pages)

Key concrete rules and optimization techniques extracted from PDF #1 (citing printed Doc pages):

1. **Three-Level Progressive Disclosure & Shared Context Budget** (*Ch. 1, Doc pp. 5–6; Ch. 5, Doc p. 27*):
   - Level 1 (`YAML frontmatter`: `name`, `description`) is always loaded; Level 2 (`SKILL.md` body) loads on trigger; Level 3 (`scripts/`, `references/`, `assets/`) loads on demand.
   - Keep `SKILL.md` **under 5,000 words** (and under Antigravity's 500-line / 24 KB preloaded cap). Evaluate when **> 20–50 skills** are concurrently enabled and group related skills into packs.
2. **Skills + MCP Separation & Troubleshooting** (*Ch. 1, Doc pp. 5–6; Ch. 5, Doc p. 26*):
   - MCP provides connectivity ("what Claude can do"); Skills provide workflow knowledge ("how Claude should do it").
   - When debugging MCP-backed skills, isolate MCP faults from skill faults by testing direct raw MCP tool calls without the skill, and verify case-sensitive MCP tool names.
3. **Strict Anatomy, Naming & Security Restrictions** (*Ch. 2, Doc pp. 10–11; Appendix A & B, Doc pp. 30–31; Ch. 5, Doc p. 25*):
   - Exact case-sensitive `SKILL.md` filename (variants like `skill.md` or `SKILL.MD` fail).
   - Folder and `name` must be `kebab-case` and match; **forbid `"claude"` or `"anthropic"`** in skill names (reserved).
   - **No `README.md` inside the skill folder** (human `README.md` belongs at the Git repo root, outside the skill folder; Doc pp. 10, 20).
   - **No XML angle brackets `<` or `>` anywhere in frontmatter** (not only `description`, because frontmatter is injected into the system prompt; Doc pp. 11, 30–31).
   - Support optional `compatibility` (1–500 chars), `license`, `allowed-tools`, and `metadata`.
4. **Instruction Reliability & Anti-Burial** (*Ch. 2, Doc pp. 12–13; Ch. 5, Doc pp. 26–27*):
   - Put critical invariants at the **top** of `SKILL.md` under explicit `## Important` / `## Critical` headings so they are never buried mid-file.
   - Prefer **deterministic scripts** (`scripts/`) over prose for critical validations ("Code is deterministic; language interpretation isn't").
   - Explicitly tell the agent *when* to read each file in `references/` and what it contains.
5. **Trigger Formula, Self-Reflection & Baseline Metrics** (*Ch. 2–3, Doc pp. 9, 11–12, 15–17, 25*):
   - `description` formula: `[What it does] + [When to use (phrases, file types)] + [Key capabilities] + [Negative trigger]`.
   - **Self-reflection debug trick** (Doc p. 25): ask the agent *"When would you use the [name] skill?"* to verify what the model actually infers from `description`.
   - **Single-Hard-Task-First** (Doc p. 15): solve one difficult task in-context until it succeeds, extract into a skill, then expand to **10–20 trigger queries** (target **≥ 90%**) and **3–5 repeated runs** for consistency, tracking turns, tokens, tool calls, and API errors against baseline.
   - **Explicit `skill-creator` Limitation Note** (Doc p. 17): design/review alone cannot replace automated quantitative eval suites.
6. **Five Implementation Patterns** (*Ch. 5, Doc pp. 22–24*):
   - Pattern 1: *Sequential Workflow Orchestration* (ordered steps, dependencies, stage validation, rollback).
   - Pattern 2: *Multi-MCP Coordination* (phase boundaries, data handoff, centralized error handling).
   - Pattern 3: *Iterative Refinement* (draft → deterministic verification script → fix loop → stop condition).
   - Pattern 4: *Context-Aware Tool Selection* (decision tree + fallback + transparency).
   - Pattern 5: *Domain-Specific Intelligence* (compliance gates + audit trail).

---

## 2. Source 2 — PDF #2: *Cẩm nang thực hành Agent Harness* (8 Pages)

Key concrete harness engineering decisions extracted from the 8-page handbook OCR:

1. **Three Production Harness Archetypes** (*pp. 2–3*):
   - DoorDash (isolated VM + YAML playbooks interleaving script steps & agent steps + single tool gateway), OpenAI (`AGENTS.md` ~100-line TOC pointing to structured docs + custom linters enforcing architectural rules), Anthropic (Planner → Generator → Browser Evaluator communicating purely via files; >20x cost tradeoff for complex apps).
2. **Decision 1 — Loop Stop Conditions** (*pp. 3–4*):
   - Survey of 50 public agent loops: 74% state end-state clearly, only 32% persist state across runs.
   - Always write a **1-sentence verifiable Done Condition** before starting, define mid-run failure handling upfront, set hard turn/time limits, and log every step to disk.
3. **Decision 2 — Tool Interface & Structured Actionable Errors** (*p. 4*):
   - Load tool docs on demand from disk (Anthropic example: 150,000 → 2,000 tokens).
   - Return **structured actionable errors** naming the invalid field, valid format/expected value, and next step (Siemens measurement: +37–40 percentage point task completion and ~50% fewer tokens per success).
   - Prune unused/ambiguous tools and name/namespace tools intentionally.
4. **Decision 3 — Context Lifecycle & Pinned Rules** (*pp. 4–5*):
   - Leave headroom in the context window (stop/reset at ~30–40% capacity on long tasks).
   - Compact/reset intentionally at phase boundaries (`research -> plan -> implement`) via clean external handoff files rather than relying on surprise mid-task compaction.
   - **Pin mandatory rules**: separate descriptive notes from hard invariants; record pinned rules in an external file re-read after resets AND repeat in the prompt (cited experiment: 0% rule violations when visible → 30–59% after unpinned compaction → 0% when pinned).
   - Open a fresh session if the agent agrees 5 consecutive times without pushback (sycophancy reset).
5. **Decision 4 — Persistent State & Git Checkpoints** (*p. 5*):
   - Maintain 4 repository state files with clear ownership: `SPEC.md` (human-owned, agent read-only), `PLAN.md` (verifiable acceptance criteria), `PROGRESS.md` (done, next, failed attempts), `DECISIONS.md` (append-only), plus a 5th `features.json` pass/fail tracker for multi-feature builds and small verified commits.
6. **Decision 5 — OS-Level Permissions & Sandbox** (*p. 6*):
   - Enforce filesystem/network boundaries at OS/sandbox level (inheriting to child processes) rather than relying on approval popups (93% blind-click rate; Anthropic internal sandboxing cut permission prompts by 84%). Use short-lived task-scoped credentials.
7. **Decision 6 — Independent Verification & Reliability** (*pp. 6–7*):
   - Evaluate in a **fresh session** without the generator's reasoning history; execute real commands/browsers instead of just reading diffs.
   - Run **3 independent trials per task and judge by the worst run** (75% single-run reliability → ~42% across 3 runs).
   - Audit transcripts for **confident failures** (agent hits an error and smoothly writes *"no impact / completed successfully"* right next to error handling — ~70% caught only by human log inspection).
8. **Weekend Priorities & Cost-Benefit Gate** (*pp. 7–8*):
   - Don't force a >20x multi-agent harness onto a simple 20-minute task; apply harness rigor proportionally.

---

## 3. Source 3 — Public Anthropic Technical Materials

1. ***Effective context engineering for AI agents*** (`https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents`):
   - Shift from prompt wording to context curation against context rot; compaction, structured note-taking (`NOTES.md`/progress files), sub-agent context isolation (subagents consume 10k+ tokens privately and return condensed 1k–2k summaries), and token-efficient tool design.
2. ***Effective harnesses for long-running agents*** (`https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents`) & ***Harness design for long-running application development*** (`https://www.anthropic.com/engineering/harness-design-for-long-running-application-development`):
   - Initializer vs. coding agent split across context resets; persistent artifacts (`feature_list.json`, progress logs, git commits) to defeat the "shift-change problem" and "context anxiety"; GAN-inspired Generator-Evaluator separation to overcome self-evaluation bias.
3. ***Demystifying evals for AI agents*** (`https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents`):
   - Distinguish **Transcript** (full reasoning + tool trace) from **Outcome** (actual final artifact/environment state on disk); combine **code-based**, **model-based**, and **human** graders; report both **`pass@k`** (at least 1 of *k* succeeds) and **`pass^k`** (all *k* consecutive trials succeed).
4. ***Equipping agents for the real world with Agent Skills*** (`https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills`), **`anthropics/skills`** (`https://github.com/anthropics/skills`), and **`agentskills.io`** (`https://agentskills.io`):
   - Open `SKILL.md` standard (`name <= 64`, `description <= 1024`, `compatibility <= 500`, `license`, `metadata`, `allowed-tools`); keep reference links **one level deep** from `SKILL.md`; execute bundled scripts rather than reading source into context; pair `grader.md`, blind `comparator.md`, and `analyzer.md`.
5. ***Building effective agents*** (`https://www.anthropic.com/engineering/building-effective-agents`), ***Writing effective tools for agents*** (`https://www.anthropic.com/engineering/writing-tools-for-agents`), ***The "think" tool*** (`https://www.anthropic.com/engineering/claude-think-tool`), and **Barry Zhang / Mahesh Murag / Thariq Shihipar** (*"Don't Build Agents, Build Skills Instead"*):
   - Prefer composable skills on a general runtime over bespoke single-purpose agents; treat tool interfaces and descriptions as non-deterministic agent contracts calibrated by automated evals.

---

## 4. Source 4 — Live Model & Environment Empirical Findings (`BASELINE_V2.md`)

Measured directly against the configured Windows environment (`agy` v1.5.25 + `google-genai` 3.8.0 + `GEMINI_API_KEY`):

| Model ID Tested | Pass / Attempts | Latency | Observed Behavior |
|---|---:|---|---|
| `models/gemin-hydrogen` | `0 / 5` (`0%`) | `0.09s–0.13s` | **Does not exist** (`404 NOT_FOUND`) |
| `models/gemini-4-hydrogen` | `0 / 8` (`0%`) | `0.11s–6.84s` | Actual Hydrogen model ID, but **7/8 `503 UNAVAILABLE`** + **1/8 `429 RESOURCE_EXHAUSTED`** (**5 RPM Free Tier cap**) |
| `models/gemini-3.5-flash-lite` | `6 / 6` (`100%`) | `0.53s–1.75s` | Fastest & most reliable on Free Tier; occasionally wraps JSON in ```` ```json ```` markdown fences |
| `models/gemini-3.6-flash` | `1 / 1` (`100%`) | `25.00s` | Valid raw JSON (`thinking_tokens=395`) |
| `models/gemini-3.7-flash` | `1 / 1` (`100%`) | `19.02s` | Valid content wrapped in ```` ```json ```` markdown fences (`thinking_tokens=304`) |
| `models/gemini-3.5-flash` | `1 / 2` (`50%`) | `12.86s–22.59s` | 1st OK (fenced JSON), 2nd `503 UNAVAILABLE` |
| `models/gemini-4-carbon` / `gemini-4-neon` | `0 / 2` (`0%`) | `0.23s–0.25s` | `429 RESOURCE_EXHAUSTED` (Free Tier quota `limit: 0`) |
| `models/gemini-2.5-flash` / `gemini-4-argon` | `0 / 2` (`0%`) | `0.11s–0.13s` | `404 NOT_FOUND` (deprecated) |

**Engineering Decision:**
- Do **not** set `models/gemin-hydrogen` (`404`) or `models/gemini-4-hydrogen` (5 RPM Free Tier cap + `503`) as an unconditional fan-out default.
- Keep `DEFAULT_GENAI_MODEL = "gemini-3.5-flash-lite"` for reliable high-fanout execution (`run_eval.py`, `run_loop.py`), and upgrade `GenaiBackend` with **JSON-mode + markdown-fence stripping**, **exponential backoff retry on `503`/`429`**, and **ordered fallback (`SKILL_CREATOR_GENAI_FALLBACK_MODELS`)** so users can safely opt into `--model gemini-4-hydrogen` (or Paid Tier keys) with automatic fallback if `503`/`429`/`404` occurs.
