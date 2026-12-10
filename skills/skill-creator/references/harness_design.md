# Agent Harness & Implementation Patterns Reference

> Synthesized from Anthropic's engineering guides (*Effective Harnesses for Long-Running Agents*, *Effective Context Engineering*, *Demystifying Evals*, *Equipping Agents with Agent Skills*), the 2026 *Complete Guide to Building Claude Skills*, and the *Agent Harness Practical Handbook*.

Every skill runs inside an Agent Harness—the surrounding loop, tools, context lifecycle, state files, sandbox, and verification layer. Designing these six decisions intentionally makes agent outputs reliable across sessions and model updates.

---

## 1. The 6 Agent Harness Decisions

| # | Decision | Concrete Practice in `skill-creator` |
|---|---|---|
| **1. Loop Stop Conditions** | Define exact done criteria, mid-run failure policy, hard turn/time caps, and step logs upfront | Add a 1-sentence `## Done Condition` + final verification step to every `SKILL.md` (`AP16` flags open-ended loops) |
| **2. Tool Interface & Errors** | Load tool docs on demand; return **structured actionable errors** naming invalid field, valid format, and next step | Bundled `scripts/*.py` expose `--help` and emit JSON errors (`error_code`, `field`, `expected`, `next_step`) on stderr (`AP17`) |
| **3. Context Lifecycle & Pinned Rules** | Leave context headroom; compact intentionally at phase boundaries; **pin mandatory rules** at the top of `SKILL.md` and in external files | Put `## Critical Invariants (Pinned)` in the top 50 lines (`AP18`) and repeat critical constraints in subagent prompts |
| **4. Persistent State & Git** | Persist durable artifacts on disk instead of relying on chat memory across resets | For multi-session or `pipeline`/`composable` builds, initialize `SPEC.md`, `PLAN.md`, `PROGRESS.md`, `DECISIONS.md`, and `features.json` via `workspace.py init-state` |
| **5. Permissions & Sandbox** | Enforce filesystem/network bounds and short-lived credentials; reserve user prompts for truly risky operations | Support `--dry-run`, preview blast radius before mutation (`SEC5`), and never store raw secrets in skills or logs (`SEC3`) |
| **6. Independent Verification** | Evaluate in a **fresh session** without the generator's reasoning trace; run real commands; test 3x and judge worst-of-3; inspect logs for confident failures | Use `invoke_subagent` / `run_benchmark.py --runs 3`, `aggregate_benchmark.py` (`pass@k` vs `pass^k`), `grade_runs.py` (`confident_failure_flags`), and blind `agents/comparator.md` |

---

## 2. Harness Cost-Benefit Gate (When NOT to Over-Harness)

Full multi-agent harnesses (Planner + Generator + Evaluator + state files) can multiply token/time cost by >10–20x. Match rigor to the task:
- **Lightweight Skill (`basic`, score 1–5)**: Use lean `SKILL.md` (`Goal`, `Critical Invariants`, `Done Condition`, `Instructions`, `Examples`, `Constraints`) + `quick_validate.py --strict` + `skill_audit.py`. Skip `init-state`.
- **Production / Multi-Step / Sensitive Skill (score >= 13, `script`, `safety-first`, `pipeline`, `composable`)**: Add `workspace.py init-state`, `--runs 3` (`pass^3` worst-run gate), structured JSON script errors, and blind A/B comparison.

---

## 3. Five Skill Implementation Patterns

1. **Sequential Workflow Orchestration**: Ordered steps with explicit inter-step data contracts, per-stage validation gates, and rollback instructions on failure.
2. **Multi-MCP Coordination**: Separate MCP phases clearly, pass typed IDs/records between MCP servers, centralize error handling, and document **MCP isolation debugging** (test a direct read-only MCP call without the skill to separate MCP connectivity issues from skill bugs).
3. **Iterative Refinement**: Pair draft generation with a deterministic verification script (`scripts/validate_*.py`), loop until the script returns exit `0` or a hard iteration cap is reached.
4. **Context-Aware Tool Selection**: Use an explicit MECE decision tree (`IF/ELSE` + fallback) explaining why each tool or strategy file under `references/` is chosen.
5. **Domain-Specific Intelligence**: Embed compliance thresholds, audit trails, and explicit Block/Confirm/Allow gates before any external action executes.

---

## 4. Structured Actionable Error Contract (`scripts/*.py`)

Instead of vague strings like `"Invalid request"`, script failures should return actionable JSON to `stderr` with a non-zero exit code:

```json
{
  "ok": false,
  "error_code": "INVALID_DATE_FORMAT",
  "field": "--date",
  "expected": "ISO date YYYY-MM-DD (e.g., 2026-12-10)",
  "next_step": "Reformat the date column to YYYY-MM-DD and re-run with --dry-run"
}
```

---

## 5. Independent Evaluation Metrics (`pass@k` vs `pass^k` & Confident Failures)

- **`pass@k`**: Fraction of evals where **at least 1** of *k* independent trials passes (useful when a human picks among candidate outputs).
- **`pass^k` (`pass-power-k`)**: Fraction of evals where **all *k* consecutive trials** pass (essential for autonomous production reliability—75% per-trial success yields only ~42% `pass^3`).
- **`worst_run_pass_rate`**: Mean of `min(pass_rate across k runs)` per eval, spotlighting flaky instructions.
- **Confident-Failure Spot-Check**: Flag runs where `transcript.md` or `timing.json` records a traceback, non-zero exit code, or file-not-found error right beside reassuring prose claiming `"no impact"` or `"completed successfully"`.
