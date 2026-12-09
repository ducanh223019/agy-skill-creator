# Phase 1: Capture Intent & Deep Interview

> Adapted from Skill Creator Ultra v1.1.0 (MIT) and [Anthropic skill-creator](https://github.com/anthropics/skills) (Apache-2.0).

Goal: Extract the real workflow, triggers, inputs/outputs, rules, edge cases, and tools from the user in <= 12 focused questions, ending with a confirmed specification before writing any skill files.

For Vietnamese-language interviews (including grouped question banks and industry packs), read and follow `vi/phong_van.md`.

## 1. Extract Before Asking

### Case A: Workflow Already Exists in This Conversation
If the user says "turn this into a skill", extract from the chat history first:
- Tools and commands actually used
- Sequence of steps that succeeded
- Corrections the user made along the way
- Observed input files and final output format

Present what you extracted and ask only about the missing gaps (especially trigger phrases, negative triggers, and edge cases).

### Case B: Auto-Detect Mode (Scanning a Codebase)
If the user isn't sure what to automate in an existing repo, inspect key project files (`package.json`, `pyproject.toml`, `requirements.txt`, `.github/workflows/`, `scripts/`, `README.md`) and propose up to 5 concrete skill candidates with complexity estimates. Once the user picks one, continue below.

### Case C: Quick Mode (3/4+ Elements Already Known)
If the prompt already specifies trigger, steps, rules, and output format, skip the full interview, fill `templates/interview_summary.template.md`, ask the user to confirm or tweak, and proceed to Phase 2/3.

## 2. The 6 Information Pillars

Group questions naturally rather than interrogating one field at a time. Keep total interview questions **<= 12** (typically 5-9 for standard skills) and **stop early** once all 6 pillars are clear:

1. **TRIGGER (When should Antigravity invoke it?)**
   - What user phrases, events, or file types indicate this task?
   - What similar-sounding requests should **NOT** trigger it (negative triggers)?
2. **STEPS (What happens in what order?)**
   - What is step 1, step 2, ... and what depends on an earlier result?
   - Are there setup checks before starting or verification checks at the end?
3. **INPUT / OUTPUT (What goes in and what comes out?)**
   - Where does input come from (files, chat, CLI output, APIs)?
   - What exact format should the output have? Ask for a real sample if available.
   - Are test cases with verifiable outputs appropriate? (Recommend test cases for file transforms, extraction, code generation, fixed pipelines; offer qualitative review for purely subjective style skills.)
4. **RULES & CONSTRAINTS (What must always or never happen?)**
   - What mistakes have people or AI made before?
   - What is the worst-case failure? (Secrets exposure, destructive commands, production mutations?)
5. **EDGE CASES (Where does the happy path break?)**
   - Missing inputs, malformed encodings (e.g., UTF-8 vs Windows CP1258), empty files, oversized inputs, or cases where the agent must stop and ask the user.
6. **TOOLS & ENVIRONMENT (What software or scripts are needed?)**
   - Any CLI tools, Python scripts, MCP servers, or external APIs?
   - Does a task need deterministic calculation or file transformation (`scripts/`)?

## 3. Handling Vague Answers

Use these five probing techniques when answers are underspecified:
- **Paraphrase & Probe**: "So step 1 checks [which fields specifically?] and step 2 sends [to whom, in what format?]?"
- **Concrete Example**: "Walk me through the last time you did this—what was the input and what did the finished result look like?"
- **Binary Narrowing**: "Does this read local files? Output a file or chat text? Touch production?"
- **Show & Tell**: Show a brief analogous example from `references/blueprints.md` and ask what differs.
- **Timeline Walk**: "From the moment you open your workspace to do this, what is the very first command or file you open?"

Watch for signals during the interview:
- "Must follow this exact template" -> Output format contract + `examples/` + `references/templates/`
- "Depends on the framework/environment" -> Explicit decision tree + `context-aware` blueprint
- "One mistake breaks production / deletes data" -> `safety-first` blueprint (Step 0 check + confirmation gate)
- "Needs math, parsing, or repeatable file I/O" -> `script` blueprint (`scripts/`)
- "> 12 steps or two unrelated goals" -> Split into composable skills (System Mode)

## 4. Industry Follow-Ups (Pick Only 2-4 When Relevant)

- **Software / DevOps**: Tech stack, test/lint commands, CI/CD target, staging vs production rules, git workflow.
- **Data / Finance**: File formats, encoding requirements, rounding/currency rules, PII/confidentiality constraints, reconciliation checks.
- **Content / Marketing / Ops**: Target audience, tone, required sections, word limits, approval gates before sending/publishing.

## 5. Research Before Designing

If the skill depends on unfamiliar tools, APIs, or workspace conventions, inspect the codebase or check available MCPs/docs before finalizing the design. Coming prepared reduces follow-up questions.

## 6. Confirm Before Phase 2

Always present a concise summary using `templates/interview_summary.template.md` (Goal, Trigger + Negative Triggers, Steps, I/O, Rules, Edge Cases, Tools, Eval Plan) and get explicit confirmation. Fixing misunderstandings here takes seconds; fixing them after evaluation takes iterations.

Optionally save the structured interview summary to `interview.json` inside your working notes or workspace if you want to pass `--from-json interview.json` to `complexity_score.py`.

## Next Step

Once confirmed -> `phases/phase2_design.md`.
