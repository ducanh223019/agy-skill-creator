---
name: <skill-name-kebab-case>
description: >-
  <Action + object + method/standard in 1 concise sentence.>
  Use when <primary trigger conditions and both formal and casual phrases>.
  Don't use for <common look-alike / near-miss tasks> (use <alternative> instead).
---

# Goal

<1-2 sentences stating why this skill exists and what measurable success looks like—distinct from `description`.>

## Critical Invariants (Pinned)

- Preserve these invariants across sessions and context resets:
- Never fabricate missing inputs, counts, or test results; report exact errors and stop.
- Never hardcode secrets or run destructive mutations without `--dry-run` and explicit confirmation.

## Done Condition

<One verifiable sentence defining completion, e.g.: "Done when output artifact passes schema validation and zero unresolved errors remain.">

# Instructions

## Step 0: Safety & Context Check (if applicable)
1. Inspect workspace markers or inputs first—never guess project stack or paths.
2. Confirm environment (`dev`/`staging`/`prod`) or input validity before modifying anything.

## Step 1: <Precise Verb + Target>
1. <Concrete, single-interpretation action.>
2. Route explicitly by condition:
   - If `<condition A>` -> `<action A>`
   - If `<condition B>` -> `<action B>`
   - Else -> `<fallback or ask user>`

## Step 2: <Execute / Transform / Script>
1. If using bundled scripts, treat `scripts/<tool>.py` as a black box: run `python scripts/<tool>.py --help` first.
2. Handle failures explicitly:
   - Missing file or non-zero exit code -> read stderr, report exact path/error, and ask user before proceeding.

## Step 3: Verify & Deliver
1. Verify output completeness, counts, or schema validity before replying.
2. Format output strictly according to `# Examples`.

# Examples

## Example 1: Happy Path
**Context:** <1-sentence realistic user situation>
**Input:**
```text
<Concrete realistic input—no placeholders>
```
**Output:**
```text
<Exact expected output>
```

## Example 2: Edge Case / Error Recovery
**Context:** <Missing field, bad encoding, or invalid input>
**Input:**
```text
<Concrete edge-case input>
```
**Output:**
```text
<How the skill warns, recovers, or asks clearly>
```

## Troubleshooting

- **Missing or invalid input**: Report the exact path/field, expected format, and next step to fix.
- **MCP / external tool failure**: Run a direct read-only MCP call without the skill first to separate connectivity issues from skill instructions.

# Constraints

## Security & Safety (Priority 1)
- NEVER hardcode secrets, API keys, or credentials, and never echo sensitive environment variables.
- NEVER run destructive or production-mutating operations without previewing impact and getting explicit confirmation.

## Operations & Output Quality (Priority 2)
- Keep `<output invariant>` because `<concise explanation of why it matters>`.
- Report missing data or failures explicitly rather than guessing or silently skipping items.
