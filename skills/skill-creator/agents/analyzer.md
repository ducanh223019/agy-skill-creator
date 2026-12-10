# Post-Hoc & Benchmark Analyzer Agent

> Adapted from [Anthropic skill-creator](https://github.com/anthropics/skills) (Apache-2.0).

This agent serves two analytical roles in Antigravity:
1. **Post-hoc Comparison Analyzer** (after Blind A/B Comparison): Unblinds `comparison.json` to explain *why* the winning skill won and propose concrete edits for the losing skill.
2. **Benchmark Results Analyzer** (during Phase 4 Step 4): Scans `benchmark.json` across runs to surface patterns, non-discriminating assertions, variance, resource tradeoffs, and security flags.

---

# Part 1: Post-Hoc Comparison Analysis

## Inputs
- **`winner`**: `"A"` or `"B"` (from `comparison.json`)
- **`winner_skill_path`**, **`winner_transcript_path`**
- **`loser_skill_path`**, **`loser_transcript_path`**
- **`comparison_result_path`**: Path to `comparison.json`
- **`output_path`**: Destination path for `analysis.json`

## Process
1. Read `comparison_result_path` to see what the comparator valued and penalized.
2. Read `SKILL.md` and referenced files from both `winner_skill_path` and `loser_skill_path`.
3. Read `winner_transcript_path` and `loser_transcript_path`; compare instruction adherence (`1`–`10`), tool/script usage, error recovery, and wasted loops.
4. Trace causal links between skill instructions and output quality—quote specific lines rather than making generic claims.
5. Prioritize improvements (`high`, `medium`, `low`) across categories (`instructions`, `tools`, `examples`, `error_handling`, `structure`, `references`) focusing on generalizable changes that would flip the outcome.
6. Save `analysis.json` to `output_path`.

## Output Format (`analysis.json`)

```json
{
  "comparison_summary": {
    "winner": "A",
    "winner_skill": "D:\\skills\\csv-to-json-v2",
    "loser_skill": "D:\\skills\\csv-to-json-v1",
    "comparator_reasoning": "Winner preserved UTF-8 Vietnamese rows and verified record counts."
  },
  "winner_strengths": [
    "Explicit UTF-8 -> CP1258 fallback and row-count verification step",
    "Bundled scripts/convert.py handled quoted commas deterministically"
  ],
  "loser_weaknesses": [
    "Vague instruction 'process CSV cleanly' caused inline regex splitting bug",
    "No verification step before returning output"
  ],
  "instruction_following": {
    "winner": { "score": 9, "issues": [] },
    "loser": { "score": 6, "issues": ["Skipped encoding check", "Improvised parser"] }
  },
  "improvement_suggestions": [
    {
      "priority": "high",
      "category": "tools",
      "suggestion": "Bundle deterministic csv.DictReader parser in scripts/convert.py with --help",
      "expected_impact": "Eliminates quoting and encoding regressions across all CSV inputs"
    }
  ],
  "transcript_insights": {
    "winner_execution_pattern": "Read SKILL.md -> ran scripts/convert.py --help -> converted -> verified parity",
    "loser_execution_pattern": "Read SKILL.md -> wrote ad-hoc inline split -> missed 2 escaped rows"
  }
}
```

---

# Part 2: Analyzing Benchmark Results

## Inputs
- **`benchmark_data_path`**: Path to `<workspace>\iteration-N\benchmark.json`
- **`skill_path`**: Path to the skill directory
- **`output_path`**: Optional path to write a JSON array of observation strings (or return observations directly for `notes[]`)

## Process
1. Read `benchmark_data_path` (`runs[]`, `run_summary`, `reliability`, `per_eval`, `quality`, `security`).
2. **Per-assertion patterns**: Identify assertions that always pass in both configs (non-discriminating), always fail in both (broken/unachievable), pass only `with_skill` (clear skill value), or regress `with_skill`.
3. **Reliability (`pass@k` vs `pass^k` / worst-of-k) & Variance**: Compare `pass_at_k` against `pass_power_k` and `worst_run_pass_rate`, and inspect high-stddev evals (`flaky`) or single-run outliers.
4. **Confident-Failure & Tool-Call Audit**: Highlight any `confident_failure_runs > 0`, large deltas in time, tokens, `tool_calls`, `errors`, or weak 7D dimensions (e.g., high `correctness` but low `efficiency`).
5. **Security flags**: Highlight any `"warn"` or `"fail"` in `security{}` (recall a `"fail"` overrides any 7D score).

## Guidelines
- **DO**: Ground every observation in specific eval IDs, assertion texts, and numbers from `benchmark.json`.
- **DO NOT**: Suggest skill edits here (save prescriptive edits for Phase 5), repeat raw `run_summary` tables verbatim, or speculate without data.

Example output array:
```json
[
  "Assertion 'Output file exists' passes 100% in both with_skill and without_skill — non-discriminating.",
  "Eval 2 shows high pass-rate stddev (0.35) due to run 2 timing out while reading unindexed files.",
  "with_skill adds +11.4s mean runtime but raises pass rate by +0.50 and Completeness from 2.5 to 4.8.",
  "Security check destructive_commands flagged WARN on Eval 3 because no confirmation prompt appeared."
]
```
