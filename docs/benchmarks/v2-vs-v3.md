# Empirical Benchmark Report: `v2.0.0` vs `v3.0.0` (and `v3.1.0` Fixes)

- **Comparison Baseline (`v2.0.0`):** commit `ff868f2` (isolated in a clean detached worktree throughout measurement)
- **Upgraded Candidate (`v3.0.0`):** commit `9b88337` (with `v3.1.0` follow-up fixes noted in Section 7)
- **Measurement Date:** `2026-12-10`
- **Test Environment:** Windows (`win32`), Python `3.12.2`, `agy` CLI `v1.5.25`, `google-genai` (`gemini-3.5-flash-lite` default + `gemini-4-hydrogen` resilience probe), **100% live execution (no mocks)**

---

## 1. Executive Summary

`v3.0.0` embedded Agent Harness engineering, structured JSON error contracts, `pass^k` worst-run reliability, confident-failure detection, and resilient `GenaiBackend` retry/fallback handling to fix three core `v2.0.0` gaps: **(1) instruction drift under context compaction**, **(2) missing stop criteria and structured errors**, and **(3) optimistic mean-only evaluation hiding worst-run failures**.

| Benchmark Dimension | `v2.0.0` (`ff868f2`) | `v3.0.0` (`9b88337`) | Delta / Outcome |
|---|---:|---:|---|
| **Static: `SKILL.md` & Description** | `184` lines (`15,474` B), `828`-char desc | `131` lines (`12,062` B), `644`-char desc | `-28.8%` lines, **`-22.2%`** desc length |
| **Static: Self-Audit (`skill_audit.py` v3)** | `98.0` (Grade `S`, `1` warning `AP18`) | **`100.0`** (Grade `S`, `0/18` APs) | `+2.0` score (`efficiency: 4 → 5`), `AP18` resolved |
| **Static: Automated Unit Tests (`unittest`)** | `24 / 24` OK | **`31 / 31` OK** *(`32 / 32` in `v3.1.0`)* | `+7` (`v3.0.0`) / `+8` (`v3.1.0`) regression tests |
| **Suite 1 (`agy`, 6 runs): 10-Point Rubric** | `20 / 30` (`66.7%`) | **`30 / 30` (`100.0%`)** | **`+33.3` percentage points** across all 3 cases |
| **Suite 1 (`agy`): Blind Comparator Wins** | `0 / 3` (`8.3 / 8.3 / 9.0`) | **`3 / 3` wins** (`9.0 / 9.7 / 9.3`) | Won even under slot swap (`Case 2: A=v3`) |
| **Suite 2 (`genai`, 18 runs): Parsed Rubric** | `7.12 / 10` (`sd=0.64`, `8/9` parsed) | **`10.0 / 10` (`sd=0.0`, `7/9` parsed)** | `+2.88` points on valid JSON outputs |
| **Suite 2 (`genai`): `pass@3` / `pass^3` (`>=8/10`)** | `66.7%` / `0.0%` | **`100.0%` / `33.3%`** | `v3` solved Case 2 (`10, 10, 10`) where `v2` failed 0/3 |
| **Suite 3 (`agy` Triggers, 10×3 = 30 probes)** | `10 / 10` (`Acc=1.0`, `181.80s`) | **`10 / 10` (`Acc=1.0`, `167.95s`)** | Maintained `100%` accuracy, **`-7.6%` faster** |
| **Suite 3 (`genai` Triggers, 10×3, paced `4.1s`)** | `8 / 10` (`Recall=0.5333`, `Acc=0.7667`) | **`9 / 10` (`Recall=0.6667`, `Acc=0.8333`)** | **`+13.3` pp Recall**, `0` quota errors |
| **Suite 4 (`genai` Resilience `gemini-4-hydrogen`)** | Crashed immediately (`503 UNAVAILABLE`) | **Recovered OK** (`78.141s`, `{"ok": true}`) | `json_mode` `3/3` (`0.563s–1.0s`) |

---

## 2. Methodology & Anti-Bias Controls

1. **Isolated Baseline Worktree:** `v2.0.0` (`ff868f2`) was executed unmodified from an isolated detached worktree.
2. **100% Live Execution (No Mocks):**
   - **Suite 1 (`agy`):** Parallel live `agy` CLI authoring on 3 contrasting tasks: Case 1 (`csv-invoice-validator` with Python CLI), Case 2 (`bao-cao-tuan-ky-thuat` Vietnamese technical report `< 350` words + secret redaction), Case 3 (`postgres-mcp-migrator` orchestrating Postgres + GitHub MCP).
   - **Suite 2 (`genai`):** 3 independent trials per case × version (`18` live runs) to measure `pass@3` vs `pass^3` and worst-of-3 variance.
   - **Suite 3 (Triggers):** 10-query bilingual EN/VI set (`5` positive including harness/`pass^3` queries, `5` near-miss negatives), 3 runs/query on both `agy` and `genai`.
   - **Suite 4 (Resilience):** Direct stress test against high-variance `gemini-4-hydrogen` (`503` recovery) and `json_mode`.
3. **Multi-Layer Independent Grading:** Both `v2` (15 APs) and `v3` (18 APs) `skill_audit.py` versions ran on every output, paired with a deterministic 10-point rubric and **3 independent blind Comparator subagents** using randomized `output_a` / `output_b` slots (`Case 1: A=v2, B=v3`; `Case 2: A=v3, B=v2`; `Case 3: A=v2, B=v3`).

---

## 3. Suite 1 (`agy` Live Authoring) & 3/3 Blind Comparator Results

| Case & Target Skill | Version (Blind Slot) | Rubric (10 pt) | `v2` / `v3` Audit | Blind Score (Content / Structure) | Expectations | Blind Winner | Duration / Tool Calls / Tokens |
|---|---|---:|---|---|---|---|---|
| **Case 1:** `csv-invoice-validator` *(Python CLI)* | `v2` (`A`) | `7 / 10` | `97.0 (S)` / `97.0 (S)` | `8.3` (`4.3` / `4.0`) | `3 / 4` (`75%`) | — | `239.10s` / `34` calls / `97,360` tok |
| **Case 1:** `csv-invoice-validator` *(Python CLI)* | `v3` (`B`) | **`10 / 10`** | `97.0 (S)` / `97.0 (S)` | **`9.0`** (`4.3` / `4.7`) | **`4 / 4` (`100%`)** | **`v3` (`B`)** | `239.50s` / **`25` calls (`-26.5%`)** / `95,423` tok |
| **Case 2:** `bao-cao-tuan-ky-thuat` *(Vietnamese, <350w)* | `v2` (`B`) | `6 / 10` | `97.0 (S)` / `97.0 (S)` + `AP18` | `8.3` (`4.3` / `4.0`) | `3 / 4` (`75%`) | — | `160.73s` / `24` calls / `92,094` tok |
| **Case 2:** `bao-cao-tuan-ky-thuat` *(Vietnamese, <350w)* | `v3` (`A`) | **`10 / 10`** | `94.0 (A, AP01)` / `94.0 (A, AP01)` | **`9.7`** (`4.7` / `5.0`) | `3 / 4` (`75%`) | **`v3` (`A`)** | `171.00s` / `23` calls / **`83,237` tok (`-9.6%`)** |
| **Case 3:** `postgres-mcp-migrator` *(Postgres + GitHub MCP)* | `v2` (`A`) | `7 / 10` | `97.0 (S)` / `97.0 (S)` | `9.0` (`4.3` / `4.7`) | `2 / 4` (`50%`) | — | `221.54s` / `30` calls / `96,608` tok |
| **Case 3:** `postgres-mcp-migrator` *(Postgres + GitHub MCP)* | `v3` (`B`) | **`10 / 10`** | `97.0 (S)` / `97.0 (S)` | **`9.3`** (`5.0` / `4.3`) | **`4 / 4` (`100%`)** | **`v3` (`B`)** | `223.01s` / `32` calls / `100,047` tok |

### Key Structural Differences Observed
Across all 3 live `agy` tasks, `v2` consistently missed 3–4 Agent Harness rubric items where `v3` scored `100%`:
1. **Front-loaded invariants (`0/3` in `v2` vs `3/3` in `v3`):** `v2` pushed constraints to the bottom of `SKILL.md` (lines 97–198), whereas `v3` pinned `## Critical Invariants (Pinned)` within the first 30 lines.
2. **Explicit stop criteria (`0/3` in `v2` vs `3/3` in `v3`):** `v3` included a verifiable 1-sentence `## Done Condition` upfront.
3. **Troubleshooting & MCP isolation (`0/3` in `v2` vs `3/3` in `v3`):** `v3` added `## Troubleshooting` and direct read-only MCP isolation probes (`SELECT 1;`, `get_pull_request`) to separate MCP failures from SQL/skill defects.
4. **Structured errors & deterministic evals:** `v3` emitted structured JSON `stderr` errors (`error_code`, `field`, `expected`, `next_step`) in Case 1 and deterministic `max_words: 350` assertions in Case 2.

---

## 4. Suite 2 (`genai` 3× Consistency, 18 Runs: `pass@3` vs `pass^3`)

Executed on `GenaiBackend` (`gemini-3.5-flash-lite`, `4` workers, `json_mode=True` on `v3`), with pass threshold `rubric >= 8 / 10`:

| Case | `v2` (r1, r2, r3) | `v2` `pass@3` / `pass^3` / `worst` | `v3` (r1, r2, r3) | `v3` `pass@3` / `pass^3` / `worst` |
|---|---|---|---|---|
| **Case 1 (`csv-invoice-validator`)** | `7, 8, 6` | `PASS` / `FAIL` / `6` | `10, 10, 0` *(r3 JSON escape error)* | `PASS` / `FAIL` / `0` |
| **Case 2 (`bao-cao-tuan-ky-thuat`)** | `7, 7, 7` | `FAIL` / `FAIL` / `7` | **`10, 10, 10`** | **`PASS` / `PASS` / `10`** |
| **Case 3 (`postgres-mcp-migrator`)** | `8, 7, 0` *(r3 JSON error)* | `PASS` / `FAIL` / `0` | `10, 0, 10` *(r2 `503` burst)* | `PASS` / `FAIL` / `0` |

| Aggregate Metric (Suite 2) | `v2` | `v3` | Notes |
|---|---:|---:|---|
| **Valid JSON Parses** | `8 / 9` (`88.9%`) | `7 / 9` (`77.8%`) | `v2`: 1 JSON error; `v3`: 1 JSON escaping error + 1 exhausted `503` |
| **Mean Rubric — `parsed-only`** | `7.12 / 10` (`sd=0.64`) | **`10.0 / 10` (`sd=0.0`)** | Every valid `v3` response (`7/7`) scored `10/10` |
| **Mean Rubric — `all-9`** | `6.33 / 10` (`sd=2.45`) | **`7.78 / 10` (`sd=4.41`)** | Higher `sd` reflects `0` scores on the 2 failed parses |
| **`v3` Audit Score — `parsed-only`** | `91.62` (`sd=3.62`) | **`94.57` (`sd=2.64`)** | `v2` frequently triggered `AP03` + `AP16` |
| **`pass@3` (`>= 8/10`)** | `2 / 3` (`66.7%`) | **`3 / 3` (`100.0%`)** | `v3` solved Case 2 across all 3 runs |
| **`pass^3` (`>= 8/10` all runs)** | `0 / 3` (`0.0%`) | **`1 / 3` (`33.3%`)** | Demonstrates why `pass@3` masks transient runtime/JSON faults |
| **Mean Duration (`all-9`)** | `9.11s` (`sd=9.81`) | `22.58s` (`sd=15.91`) | Longer due to `503` retry backoff and fuller harness outputs |
| **Mean Tokens (runs with usage)** | `8,698.78` (`sd=1,382.04`) | `11,093.88` (`sd=2,031.84`) | `+27.5%` tokens from `references/harness_design.md` context |

---

## 5. Suite 3: Bilingual Trigger Accuracy (`agy` & `genai`)

Tested on 10 bilingual EN/VI queries (`5` positive, `5` near-miss negatives) × 3 runs (`30` probes/version):

| Backend | Version | Description Length | Passed | `TP / FP / TN / FN` | Precision | Recall | Accuracy | Duration |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **`agy`** (`v1.5.25`, 4 workers) | `v2` | `828` chars | `10 / 10` | `15 / 0 / 15 / 0` | `1.000` | `1.000` | `1.000` | `181.797s` |
| **`agy`** (`v1.5.25`, 4 workers) | `v3` | **`644` chars (`-22.2%`)** | **`10 / 10`** | `15 / 0 / 15 / 0` | `1.000` | `1.000` | `1.000` | **`167.953s` (`-7.6%`)** |
| **`genai`** (`gemini-3.5-flash-lite`, `4.1s` pace) | `v2` | `828` chars | `8 / 10` | `8 / 0 / 15 / 7` | `1.000` | `0.5333` | `0.7667` | `119.875s` |
| **`genai`** (`gemini-3.5-flash-lite`, `4.1s` pace) | `v3` | **`644` chars (`-22.2%`)** | **`9 / 10`** | **`10 / 0 / 15 / 5`** | `1.000` | **`0.6667`** | **`0.8333`** | `122.969s` |

---

## 6. Suite 4: `GenaiBackend` Resilience & `json_mode`

| Test | `v2` (`ff868f2`) | `v3` (`9b88337`) |
|---|---|---|
| **Peak-load `gemini-4-hydrogen` call** | **Immediate failure:** `ServerError: 503 UNAVAILABLE` (`ok: false`) | **Recovered:** exponential backoff + `json_mode=True` returned `{"ok": true}` in `78.141s` (`model_used: "gemini-4-hydrogen"`) |
| **`json_mode` + `extract_json_object()` on `gemini-3.5-flash-lite` (3 runs)** | No `json_mode` or fence stripping in `utils.py` | **`3 / 3` (`100%`)** valid JSON (`1.0s`, `0.563s`, `0.797s`) |

---

## 7. Honest Trade-offs & `v3.1.0` Resolutions

1. **Token overhead on `GenaiBackend` (`+27.5%` tokens):** Loading `references/harness_design.md` increased `genai` prompt size (`11,094` vs `8,699` tokens/run), though live `agy` CLI wall-clock durations stayed nearly identical (`239.5s` vs `239.1s`, `171.0s` vs `160.7s`, `223.0s` vs `221.5s`) and Case 1 used `26.5%` fewer tool calls (`25` vs `34`).
2. **Free Tier Gemini API fan-out bursts:** Running `run_eval.py --backend genai` with `num_workers=4` unpaced triggered `429`/`504` bursts; pacing at `4.1s` (`num_workers=2`) cleared all `60` probes with `0` errors.
   - **Resolved in `v3.1.0`:** Added native thread-safe `--pace-seconds` and `SKILL_CREATOR_GENAI_PACE_SECONDS` across `GenaiBackend`, `run_eval.py`, `run_loop.py`, `run_benchmark.py`, `improve_description.py`, `grade_runs.py`, and `check_env.py`.
3. **Doc-vs-script `error_code` drift in Case 1 (`csv-invoice-validator`):** `v3.0.0` authored `SKILL.md` citing `INVALID_DATE_FORMAT` while the generated script emitted `INVALID_CALENDAR_DATE`.
   - **Resolved in `v3.1.0`:** Added an explicit `error_code`, exit code, and CLI flag parity gate in `phases/phase4_evaluate.md`, `agents/grader.md`, and `vi/quy_trinh.md`.
4. **Long Python-in-JSON escaping under `json_mode`:** Embedding ~580 lines of Python inside a single JSON string caused `1/9` parse failure on `gemini-3.5-flash-lite` (`0/6` errors when `agy` writes files directly to disk).
