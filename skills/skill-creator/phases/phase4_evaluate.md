# Phase 4: Evaluate & Benchmark

> Adapted from [Anthropic skill-creator](https://github.com/anthropics/skills) (Apache-2.0) and Skill Creator Ultra v1.1.0 (MIT).

Run this entire 5-step sequence continuously without stopping partway through. In Antigravity, you **have real subagent execution via `invoke_subagent`** (and `run_benchmark.py` as a headless CLI fallback)—do not fall back to naive inline self-evaluation when subagents are available.

- **Single-Hard-Task-First**: If creating a brand-new complex skill, prove it on 1 hard task first before expanding to multi-case suites.
- **Fresh-Session Independence & Multi-Trial Reliability (`pass^3`)**: Grade in fresh isolated sessions (`invoke_subagent` / `run_benchmark.py --runs 3`), verify real **outcome** files (`outcome_file_nonempty`), and check **worst-of-3 (`pass^3`)** alongside mean pass rate.

## Workspace Setup

Store evaluation runs in `<skill-name>-workspace\` as a sibling of the skill folder (never inside the skill itself). Initialize an iteration directory from PowerShell:

```powershell
$env:PYTHONUTF8 = "1"
python "<skill-creator>\scripts\workspace.py" new-iteration "<workspace>" --evals "<skill-dir>\evals\evals.json"
```

When improving an existing skill, pass `--snapshot "<skill-dir>"` so the unmodified skill is copied to `<workspace>\skill-snapshot\` as the `old_skill` baseline:

```powershell
python "<skill-creator>\scripts\workspace.py" new-iteration "<workspace>" --evals "<skill-dir>\evals\evals.json" --snapshot "<skill-dir>"
```

`workspace.py` creates `iteration-N\eval-<id>-<slug>\eval_metadata.json` for every eval and prints `{ "iteration": N, "path": "...", "previous": ... }`.

---

## Step 1: Spawn ALL Runs (`with_skill` + Baseline) in the Same Turn

### Option A: Interactive Antigravity (`invoke_subagent` — Recommended)
For every test case in `evals/evals.json`, launch **both** the `with_skill` subagent and the baseline subagent (`without_skill` for new skills, or `old_skill` pointing to `skill-snapshot` for existing skills) in the **same turn**. Running them together avoids waiting twice and preserves fair parallel comparison.

**Prompt template — `with_skill` run:**
```text
Execute this evaluation task using the skill below:
- Skill path: <path-to-skill> (read its SKILL.md first and follow its instructions)
- Task: <eval prompt>
- Input files: <eval files if any, or "none">
- Save all deliverable output files to: <workspace>\iteration-<N>\eval-<id>-<slug>\with_skill\run-1\outputs\
- Also write inside <workspace>\iteration-<N>\eval-<id>-<slug>\with_skill\run-1\:
  1. transcript.md (summary of steps taken, tools called, commands run, and errors)
  2. outputs\metrics.json (tool_calls map, total_tool_calls, total_steps, files_created, errors_encountered, output_chars, transcript_chars)
  3. outputs\user_notes.md (only if you hit uncertainties, workarounds, or items needing human review)
- When finished, report back to me with your created output paths, elapsed duration, and token count if visible.
```

**Prompt template — Baseline run (`without_skill` or `old_skill`):**
```text
Execute this evaluation task:
- Skill path: <"none — complete the task using only your own capabilities" OR "<workspace>\skill-snapshot">
- Task: <eval prompt>
- Input files: <eval files if any, or "none">
- Save all deliverable output files to: <workspace>\iteration-<N>\eval-<id>-<slug>\<without_skill|old_skill>\run-1\outputs\
- Also write inside <workspace>\iteration-<N>\eval-<id>-<slug>\<without_skill|old_skill>\run-1\:
  1. transcript.md (steps taken, tools called, errors)
  2. outputs\metrics.json (tool_calls map, total_tool_calls, total_steps, files_created, errors_encountered, output_chars, transcript_chars)
- When finished, report back to me with your created output paths, elapsed duration, and token count if visible.
```

### Option B: Headless CLI (`run_benchmark.py` — CI or Multiple Runs)
When automating benchmarks, running multi-run variance (`--runs 3`), or operating without interactive subagents, run `run_benchmark.py`:

```powershell
# New skill (without_skill baseline)
python "<skill-creator>\scripts\run_benchmark.py" `
  --skill-path "<skill-dir>" `
  --evals "<skill-dir>\evals\evals.json" `
  --iteration-dir "<workspace>\iteration-1" `
  --baseline without_skill --runs 1 --backend auto --timeout 600 --workers 4

# Existing skill (old_skill baseline)
python "<skill-creator>\scripts\run_benchmark.py" `
  --skill-path "<skill-dir>" `
  --evals "<skill-dir>\evals\evals.json" `
  --iteration-dir "<workspace>\iteration-1" `
  --baseline old_skill --old-skill-path "<workspace>\skill-snapshot" `
  --runs 3 --backend auto --workers 4
```

---

## Step 2: Draft Assertions While Runs Execute

Do not wait idly while subagents run:
1. Draft discriminating, objectively verifiable assertions for each eval (avoid weak checks like "file exists"—use `outcome_file_nonempty`, `max_words`, `max_length`, `json_valid`, regex, or exact schema checks).
2. Ensure **at least 1 eval tests an adversarial or edge-case input** (prompt injection, scope escape, missing fields, or destructive command guard).
3. **Verify `SKILL.md` vs. `scripts/` error-code & CLI parity**: Whenever the skill bundles scripts in `scripts/`, execute `--help` and at least one intentional invalid-input test to confirm every `error_code`, exit code, and CLI flag shown in `SKILL.md` (`# Instructions`, `# Examples`, `## Troubleshooting`) matches what the script actually emits on `stdout`/`stderr`, and add a programmatic assertion verifying the real `error_code`/exit code so doc-code drift cannot slip through.
4. Update both `<skill-dir>\evals\evals.json` and each `<workspace>\iteration-N\eval-<id>-<slug>\eval_metadata.json`.
5. Explain to the user what each test case checks and what they will inspect in the viewer.

---

## Step 3: Capture Timing Data Immediately

When each subagent completes, immediately record its duration and token usage into `<run-dir>\timing.json` (do not batch at the end—notification metadata may not persist elsewhere):

```json
{
  "total_tokens": 84852,
  "input_tokens": null,
  "output_tokens": null,
  "duration_ms": 23332,
  "total_duration_seconds": 23.3,
  "source": "subagent"
}
```

If `total_tokens` is unavailable in the subagent message, set `total_tokens` to `null` rather than guessing. (`run_benchmark.py` writes `timing.json` automatically with `source: "agy"` or `"genai"`.)

---

## Step 4: Grade, Aggregate, Analyze, and Launch Viewer

1. **Grade each run** — Either:
   - Spawn grader subagents (`invoke_subagent`) instructed to read `agents/grader.md`, inspect `transcript.md` and `outputs/`, evaluate every assertion (`text`, `passed`, `evidence` mandatory), verify `SKILL.md` vs. `scripts/` `error_code` parity for script-backed skills, score **7 dimensions** (`references/grading_7d.md`), and record **5 security checks** (`references/security_checks.md`) into `<run-dir>\grading.json`.
   - Or run the deterministic + optional LLM grader script (without `--llm-judge`, programmatic checks run deterministically and unverified string/`llm` assertions fail closed with `passed: false` under `needs_review`):
     ```powershell
     python "<skill-creator>\scripts\grade_runs.py" "<workspace>\iteration-1" --llm-judge --backend auto
     ```

2. **Aggregate benchmark stats (`pass@k` vs `pass^k`)**:
   ```powershell
   python "<skill-creator>\scripts\aggregate_benchmark.py" "<workspace>\iteration-1" --skill-name "<skill-name>" --skill-path "<skill-dir>"
   ```
   This produces `benchmark.json` and `benchmark.md` (mean, stddev, variance, min/max for `pass_rate`, `time_seconds`, `tokens`, `tool_calls`; `pass@k` vs `pass^k` & `worst_run_pass_rate`; `confident_failure_runs`; deltas; per-eval breakdown; 7D weighted score + grade `S..F`; security summary).

3. **Analyst pass** — Review `benchmark.json` following `agents/analyzer.md` ("Analyzing Benchmark Results") to surface non-discriminating assertions, flaky evals, time/token tradeoffs, and security warnings.

4. **Launch the eval viewer BEFORE proposing revisions**:
   Always show outputs to the human first. Launch `eval-viewer\generate_review.py` as a background daemon task (`IsDaemon: true` in `run_command`) so it stays up without blocking:
   ```powershell
   python "<skill-creator>\eval-viewer\generate_review.py" "<workspace>\iteration-1" --skill-name "<skill-name>" --benchmark "<workspace>\iteration-1\benchmark.json" --port 3117
   ```
   For iteration 2+, add `--previous-workspace "<workspace>\iteration-<N-1>"`.
   In headless/remote environments without a browser display, write a standalone HTML file instead:
   ```powershell
   python "<skill-creator>\eval-viewer\generate_review.py" "<workspace>\iteration-1" --skill-name "<skill-name>" --benchmark "<workspace>\iteration-1\benchmark.json" --static "<workspace>\iteration-1\review.html"
   ```

5. **Invite user review**:
   Tell the user: *"I've launched the Eval Viewer (`http://localhost:3117` or `review.html`). Check the **Outputs** tab to inspect deliverables and leave comments, and the **Benchmark** tab for 7D scores, pass rates, security checks, and runtime stats. Click **Submit All Reviews** when done and let me know."*

---

## Step 5: Read Feedback and Stop Viewer

Once the user finishes:
- If using the live server, read `<workspace>\iteration-N\feedback.json`. Stop the background server task via `manage_task` (`kill`) or stop the Python process (`Stop-Process`).
- If using `--static`, copy the downloaded `feedback.json` from `%USERPROFILE%\Downloads` into `<workspace>\iteration-N\feedback.json` and read it.

Empty `feedback` strings mean the user approved those runs; focus Phase 5 edits on runs with explicit feedback, failed assertions, weak 7D dimensions, or security findings.
