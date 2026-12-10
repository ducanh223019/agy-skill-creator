# Skill Writing Guide

> Adapted from [Anthropic skill-creator](https://github.com/anthropics/skills) (Apache-2.0) and Skill Creator Ultra v1.1.0 (MIT).

Great skills are engineered like reliable software modules—clear contracts, tight context budgets, concrete examples, and graceful recovery when inputs go wrong.

## 1. Progressive Disclosure (3 Context Layers)

1. **Layer 1 — Metadata (`name` + `description`)**: Always in context on every turn. Shares the 20k-token budget (`<= 1,024` chars).
2. **Layer 2 — `SKILL.md` Body**: Loaded when triggered. Keep **< 500 lines** and **< 24,000 bytes** (truncated past 24 KB when preloaded). Target `120–350` lines covering 80% of runs cleanly.
3. **Layer 3 — Bundled Resources (`references/`, `examples/`, `scripts/`)**: Loaded only on demand. Keep each reference `< 400` lines (`read_file` ceiling is 800 lines / 46,080 bytes) and **one level deep** from `SKILL.md`. Never tell the agent to read all files—route to the exact file needed.

## 2. Required Anatomy & Harness Sections

- **`# Goal`**: 1–2 sentences stating *why* the skill exists and the measurable outcome (never copy-paste `description`, avoiding AP12).
- **`## Critical Invariants (Pinned)`**: Front-load 3–5 non-negotiable rules in the top 60 lines (avoiding AP18) so they survive context compaction.
- **`## Done Condition`**: One verifiable sentence defining when the task is complete (avoiding AP16).
- **`# Instructions`**: Numbered steps, explicit branches, verification step, error recovery. Max ~12 top-level steps.
- **`# Examples`**: At least 2 contrasting, complete examples (happy path + edge/error case).
- **`## Troubleshooting`**: Concrete recovery steps; for MCP skills, include **MCP isolation** (verify a raw MCP call without the skill before blaming skill instructions).
- **`# Constraints`**: Priority-tiered boundaries (Security > Operations > Conventions), concise and justified.

## 3. The 7 Core Writing Principles

1. **Atomic Logic**: One skill = one job. If the name or scope needs "and" between independent workflows, split into composable skills.
2. **Semantic Trigger**: `description` covers real phrasing + negative triggers (`references/description_guide.md`).
3. **4 Core Sections**: Always include `# Goal`, `# Instructions`, `# Examples`, `# Constraints`.
4. **Show, Don't Tell (The 3C Examples Rule)**: Two complete Input -> Output examples reduce format drift far more than 50 lines of prose. Make examples **Contrasting** (happy vs edge), **Complete** (real data, zero `TODO` placeholders), and **Contextual** (brief backstory).
5. **Semantic Precision (Microscope Verbs)**: Replace vague verbs with exact operations so two readers cannot interpret a step two different ways:

| Avoid (blurry) | Use instead (precise) |
|---|---|
| "Process" / "Handle" | `Parse`, `Normalize`, `Transform`, `Filter`, `Sanitize` |
| "Check" / "Look at" | `Validate against schema`, `Compare counts`, `Assert >= 0`, `Lint` |
| "Optimize" / "Improve" | `Minify JSON`, `Deduplicate by id`, `Trim under 400 words` |
| "Analyze" | `Classify`, `Measure`, `Decompose`, `Extract fields` |

6. **Explain the Why**: LLMs generalize better when they understand *why* a rule exists (e.g., *"Keep under 350 words because managers read these on mobile"*). Reserve all-caps bans strictly for irreversible security, secret, or data-loss risks.
7. **Black-Box Scripts & Structured Errors**: When bundling `scripts/*.py`, tell the agent to run `--help` first instead of reading source code, and emit structured JSON error objects (`error_code`, `field`, `expected`, `next_step`) on `stderr` (`AP17`).

## 4. Explicit Decision Trees & Output Contracts

Write MECE (Mutually Exclusive, Collectively Exhaustive) branches with an explicit fallback:

```markdown
2. Inspect file extension and route:
   - `.csv`  -> Run `python scripts/convert.py --input "<file>" --format json`
   - `.xlsx` -> List sheet names first; if > 1 sheet, ask user which sheet to export
   - `ELSE`  -> Stop and ask user: "Unsupported format; please export as CSV or XLSX."
```

Anchor output formatting with exact headings, tables, or JSON schemas—and state whether empty sections should print `"None"` instead of disappearing.

## 5. Error Recovery, Confidence Dial & Guardrails

- **3-Tier Recovery** (prevent AP14 Silent Failure):
  1. **Auto-fix** (safe deterministic fallback, e.g., try UTF-8 then CP1258 and report warning).
  2. **Ask user** (ambiguous intent, missing file path, medium confidence `50–84%`).
  3. **Bail out cleanly** (corrupted file, unrecoverable non-zero exit code, security violation—never hallucinate missing data).
- **Self-Check / Verify Step**: Add a final verification step (e.g., *"Verify output row count matches input row count; report delta before delivering"*).
- **Guardrails Stacking** (for `safety-first` skills): Layer **Step 0 Safety Check** -> **Dry-run / Impact Preview** -> **Explicit Confirmation Gate** -> **Hard Constraints**.
- **Cognitive Load Budget**: Keep `<= 12` steps, `<= 8` constraints, `<= 4` branches per step, `<= 3` inline examples, and `<= 3` simultaneous reference reads.
