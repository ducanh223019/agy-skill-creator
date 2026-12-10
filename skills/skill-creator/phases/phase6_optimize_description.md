# Phase 6: Optimize Trigger Description

> Adapted from [Anthropic skill-creator](https://github.com/anthropics/skills) (Apache-2.0) and Skill Creator Ultra v1.1.0 (MIT).

Run this phase **after** the skill's instructions and outputs are in good shape. The YAML `description` is the only metadata Antigravity sees on every turn before deciding whether to read `SKILL.md`.

## 1. How Skill Triggering Works in Antigravity

- **On every turn**, Antigravity sees `name`, path, and `description` of every active skill inside its shared **20,000-token customization budget** (also shared with subagents, workflows, and MCP tools).
- **Concurrent skill pack hygiene**: Evaluating/running **> 20–50 concurrently enabled skills** degrades routing accuracy and latency—bundle related workflows into packs or disable unused skills.
- **Under-triggering & Self-Reflection Debug**: Ask the agent *"When would you use the [skill-name] skill?"*—it will quote/interpret your `description` directly so you can spot missing formal/casual cues or file extensions.
- **Over-triggering risk**: Vague keywords pull in the wrong skill and waste budget. Include concise **negative triggers** (`"Don't use for ..."`).
- **Target benchmark**: Aim for **>= 90% trigger accuracy** across 10–20 realistic positive + near-miss negative queries (`runs-per-query 3`).

## 2. Draft 20 Trigger Eval Queries

Create a JSON file (e.g., `<workspace>\trigger_evals.json`, modeled on `templates/trigger_evals.template.json`) with **20 realistic queries**:
- **8–10 positive (`"should_trigger": true`)**: Diverse phrasing—formal, casual, lowercase/typos, implicit requests that never mention the skill name, and cases competing with adjacent skills. Include realistic details (file paths, column names, context/backstory).
- **8–10 near-miss negative (`"should_trigger": false`)**: Queries sharing keywords or domain vocabulary with the skill that actually need another tool or workflow. Avoid obviously unrelated negatives like `"write a fibonacci function"` for a report skill.

```json
[
  {
    "query": "boss wants our weekly update in markdown before 5pm, I merged 4 PRs in auth-api and we're still blocked on Redis credentials",
    "should_trigger": true
  },
  {
    "query": "draft a polite reply to ACME Corp explaining why Tuesday's deployment was delayed and proposing a reschedule",
    "should_trigger": false
  }
]
```

## 3. Review the Query Set With the User

Generate the interactive review page using `generate_eval_review.py` (which populates `assets/eval_review.html`):

```powershell
$reviewHtml = Join-Path $env:TEMP "eval_review_<skill-name>.html"
python "<skill-creator>\scripts\generate_eval_review.py" `
  --eval-set "<workspace>\trigger_evals.json" `
  --skill-path "<skill-dir>" `
  -o $reviewHtml
Start-Process $reviewHtml
```

Ask the user to review, edit queries, toggle `Should Trigger`, and click **Export Eval Set** (downloads `eval_set.json` to `%USERPROFILE%\Downloads`). Then import the newest download into the workspace:

```powershell
python "<skill-creator>\scripts\generate_eval_review.py" --import-download --dest "<workspace>\trigger_evals.json"
```

## 4. Run the Optimization Loop

Before running, find the exact model slug matching your current session so trigger measurements reflect real usage:

```powershell
agy models
```

Tell the user the optimization loop runs in the background and takes a few minutes, then run `run_loop.py`:

```powershell
$env:PYTHONUTF8 = "1"
python "<skill-creator>\scripts\run_loop.py" `
  --eval-set "<workspace>\trigger_evals.json" `
  --skill-path "<skill-dir>" `
  --max-iterations 5 `
  --runs-per-query 3 `
  --holdout 0.4 `
  --backend auto `
  --model "<session-model-slug>" `
  --results-dir "<workspace>\desc-opt" `
  --report auto `
  --apply
```

What `run_loop.py` does automatically:
1. Splits the 20 queries using a **60% train / 40% test stratified split** (preserving positive/negative balance).
2. Evaluates each query **3 times** (`--runs-per-query 3`) to compute reliable `trigger_rate`.
3. Calls `improve_description.py` using only train failures and blinded history (never leaking test queries) to propose a sharper description (`<= 1024` chars).
4. Iterates up to **5 times**, updates a live HTML report (`--report auto`), and selects **`best_description` by held-out test score** to prevent overfitting.
5. With `--apply`, writes `best_description` safely into `<skill-dir>\SKILL.md` using a YAML folded block (`description: >-`). (Omit `--apply` if you want to preview before editing.)

## 5. Interpret Metrics and Apply

Check the JSON summary and `report.html` saved under `<workspace>\desc-opt\`:
- **`trigger_rate`**: Fraction of runs per query where the skill fired (target `>= 0.67` for positives, `0.0` for negatives).
- **`precision`**: `TP / (TP + FP)` — high precision means minimal false triggers on near-misses.
- **`recall`**: `TP / (TP + FN)` — high recall means the skill catches diverse real requests.
- **`accuracy`**: `(TP + TN) / total` across held-out test runs.

Show the user the **before** and **after** descriptions plus train/test scores, then re-run `quick_validate.py` to confirm frontmatter stays `<= 1024` chars and valid YAML.

## 6. Backend Notes: `agy` vs. `genai`

- **`agy` backend (default when `agy` CLI is available)**: Stages a temporary isolated workspace at `<temp>\.agents\skills\<name>-skill-<8hex>\SKILL.md` and runs `agy --input-format stream-json --output-format stream-json`. Triggering is detected from real Antigravity tool steps whose parameters reference that probe skill name. This measures true end-to-end Antigravity behavior.
- **`genai` backend (fallback via `google-genai` + `GEMINI_API_KEY`)**: Simulates Antigravity's `<available_skills>` prompt alongside distractor skills and checks whether the model's first function call invokes `read_skill` on the probe skill. Useful when `agy` CLI isn't installed or in headless CI, though slightly less faithful than `agy`. On Free Tier API keys, pass `--pace-seconds 4.1 --num-workers 2` (or set `$env:SKILL_CREATOR_GENAI_PACE_SECONDS = "4.1"`) to stay safely under RPM/RPD limits.

## Next Step

Proceed to `phases/phase7_package_export.md` to package, install, export across platforms, and run the final release checklist.
