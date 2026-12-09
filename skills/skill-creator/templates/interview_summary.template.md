# Interview Confirmation Summary

Before scaffolding or writing `SKILL.md`, review and confirm these extracted requirements with the user:

- **Proposed Name**: `<skill-name-kebab-case>` (`<= 64` chars)
- **Scope & Path**: `<workspace: .agents\skills\<name>> | <global: %USERPROFILE%\.gemini\config\skills\<name>> | <custom path>`
- **Track / Mode**: `<Quick Mode | Standard | Full Interview | System Mode | Improve Mode>`

## 1. Goal (Why This Exists)
> <1–2 sentences describing the problem solved and measurable success outcome.>

## 2. Trigger & Boundaries
- **Should trigger when**: <User phrases, file types, events, formal & casual wording>
- **Should NOT trigger when (negative triggers)**: <Adjacent / near-miss tasks to exclude>

## 3. Workflow Steps
1. <Step 1 — concrete action + inputs>
2. <Step 2 — branching / script / transformation>
3. <Step 3 — verification + delivery>

## 4. Inputs & Output Contract
- **Inputs**: <Files, chat prompts, CLI stdout, API responses>
- **Output format**: <Exact schema, headings, file type, word/length constraints>

## 5. Rules & Constraints
- **Security / Safety (Priority 1)**: <Never leak secrets/PII; confirm destructive/prod ops>
- **Quality / Conventions (Priority 2)**: <Mandatory fields, encoding, tone, formatting rules>

## 6. Edge Cases & Recovery
- <Missing input / wrong format / empty result / non-zero exit handling>

## 7. Tools, Blueprint & Complexity Estimate
- **Tools / Scripts**: `<none | CLI tools | scripts/<name>.py>`
- **Selected Blueprint**: `<basic | script | multi-resource | context-aware | safety-first | pipeline | composable>`
- **Complexity Score**: `<score>` (`<simple | medium | complex | very_complex>`) -> `<structure>`

## 8. Evaluation Plan
- **Test cases planned**: `<2–4 prompts including >= 1 edge/adversarial case, OR qualitative review only>`

---
*Ask the user: "Does this match what you want? Any steps, rules, or edge cases to adjust before I build the skill?"*
