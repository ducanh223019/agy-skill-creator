# Phase 5: Iterate & Blind Compare

> Adapted from [Anthropic skill-creator](https://github.com/anthropics/skills) (Apache-2.0) and Skill Creator Ultra v1.1.0 (MIT).

Goal: Improve the skill systematically based on user feedback, benchmark weaknesses, and execution transcripts—without overfitting—and verify progress across iterations.

## 1. Four Principles of Skill Improvement

1. **Generalize from feedback (avoid overfitting)**: A skill may run thousands of times across varied inputs. When a test case fails, diagnose *why* the model misunderstood the task and refine the underlying rule, example, or decision tree rather than patching for one narrow prompt.
2. **Keep the prompt lean**: Read `transcript.md` across runs, not just final outputs. If the skill pushes the agent into unproductive loops or reads unnecessary reference files, cut that instruction and observe whether accuracy stays equal or improves.
3. **Explain the why**: Modern models respond better when they understand the reasoning behind a rule. Replace rigid `ALWAYS` / `NEVER` caps lock with concise explanations (reserving hard bans for security, credentials, and irreversible actions).
4. **Bundle repeated work**: If multiple test transcripts show the agent independently writing the same helper script (e.g., an Excel parser or report formatter), write it once, place it in `scripts/`, document its `--help` usage, and point `SKILL.md` to it.

## 2. Feedback-to-Edit Mapping

| Signal from `feedback.json` / `benchmark.json` | Root fix | Target file |
|---|---|---|
| Wrong output structure or missing sections | Tighten Output Contract + contrasting Example | `SKILL.md` / `examples/` |
| Failed edge case or bad input crash | Add explicit IF/ELSE branch + 3-tier recovery | `SKILL.md` |
| Security check `warn` or `fail` | Add Step 0 Safety Gate + hard Constraints | `SKILL.md` / `references/` |
| Low **Efficiency** or high token bloat | Trim prose, enforce lazy loading (`references/`), black-box scripts | `SKILL.md` |
| Vague action ("process", "handle") caused drift | Rewrite with semantic verbs (Parse/Validate/Transform) | `SKILL.md` |
| Agent keeps inventing the same Python helper | Bundle reusable CLI script with `--help` & `--dry-run` | `scripts/*.py` + `SKILL.md` |
| Baseline beat `with_skill` | Skill instructions over-constrain or confuse; simplify & re-test | `SKILL.md` |

## 3. Run the Next Iteration

1. **Audit your edited skill** before re-running expensive evals:
   ```powershell
   python "<skill-creator>\scripts\quick_validate.py" "<skill-dir>"
   python "<skill-creator>\scripts\skill_audit.py" "<skill-dir>" --fail-under B
   ```

2. **Initialize `iteration-<N+1>`**:
   ```powershell
   python "<skill-creator>\scripts\workspace.py" new-iteration "<workspace>" --evals "<skill-dir>\evals\evals.json"
   ```
   (If improving an existing skill and you want to compare against the previous iteration rather than the original snapshot, snapshot the previous version before editing.)

3. **Rerun ALL evals + baseline** using Phase 4 (`invoke_subagent` or `run_benchmark.py`).
   - For new skills, keep `without_skill` as the baseline so progress remains anchored.
   - For existing skills, compare against `old_skill` (original snapshot or previous iteration).

4. **Grade, aggregate, and launch the viewer with `--previous-workspace`**:
   ```powershell
   python "<skill-creator>\scripts\aggregate_benchmark.py" "<workspace>\iteration-2" --skill-name "<skill-name>" --skill-path "<skill-dir>"
   python "<skill-creator>\eval-viewer\generate_review.py" "<workspace>\iteration-2" --skill-name "<skill-name>" --benchmark "<workspace>\iteration-2\benchmark.json" --previous-workspace "<workspace>\iteration-1" --port 3117
   ```
   The viewer shows **Previous Output** and **Previous Feedback** inline so the user can verify every complaint was resolved.

5. **Record the version bump** in `CHANGELOG.md` after each confirmed improvement:
   ```powershell
   python "<skill-creator>\scripts\changelog.py" "<skill-dir>" --bump minor --type Changed --message "Improve edge-case handling and add schema validation (pass rate 67% -> 92%)"
   ```

## 4. Stop Conditions

Stop iterating when any of these conditions hold:
- The user confirms they are satisfied.
- `feedback.json` comments are empty/positive and all critical security checks pass (`0 fail`).
- Target quality is reached (e.g., Grade `A` or `S`, `>= 90%` weighted 7D score, strong pass rate delta over baseline).
- Diminishing returns: two consecutive iterations show no meaningful improvement in pass rate, 7D score, or user feedback.

## 5. Optional: Blind A/B Comparison

Use blind comparison when the user asks *"Is v2 actually better than v1?"* or when two competing designs score closely:

1. Ensure both versions have run the same eval prompts (`eval-1-...\outputs\`).
2. Spawn a comparator subagent (`invoke_subagent`) reading `agents/comparator.md`. Randomize which directory is labeled **Output A** and which is **Output B** so the comparator does not know which skill produced which. Save output to `comparison-N.json`.
3. Spawn an analyzer subagent (`invoke_subagent`) reading `agents/analyzer.md`. Unblind the winner/loser paths, transcripts, and `comparison-N.json` to produce `analysis.json` with prioritized suggestions (`high|medium|low`).
4. Apply high-impact suggestions from `analysis.json` and run one confirmation check.

## Next Step

Once skill behavior and output quality are solid -> `phases/phase6_optimize_description.md`.
