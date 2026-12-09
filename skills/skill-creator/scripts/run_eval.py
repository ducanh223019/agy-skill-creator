#!/usr/bin/env python3
"""Run Windows-safe trigger evaluation for an Antigravity skill description.

Tests whether a skill's YAML frontmatter description causes Antigravity (`agy`)
or Gemini API (`google-genai`) to trigger the skill for a set of queries.
Temporary skills are staged under `<workspace>/.agents/skills/<clean-name>/SKILL.md`
(never `.claude/commands/`) and pipes are read via a background thread + queue
(never POSIX-only `select.select`).

Usage:
    python run_eval.py --eval-set trigger_evals.json --skill-path <skill-dir> --runs-per-query 3
"""

from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

_ROOT = str(Path(__file__).resolve().parent.parent)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from scripts.backends import (
    Backend,
    BackendUnavailableError,
    add_backend_args,
    backend_from_args,
)
from scripts.utils import ensure_utf8_console, parse_skill_md, read_json


def validate_eval_set(eval_set: Any) -> list[dict[str, Any]]:
    """Validate eval_set schema and deduplicate queries predictably."""
    if not isinstance(eval_set, list):
        raise ValueError(f"eval_set must be a list of objects, got {type(eval_set).__name__}")
    deduped: list[dict[str, Any]] = []
    seen: set[str] = set()
    for idx, item in enumerate(eval_set):
        if not isinstance(item, dict):
            raise ValueError(f"eval_set[{idx}] must be an object, got {type(item).__name__}")
        query = item.get("query")
        if not isinstance(query, str) or not query.strip():
            raise ValueError(f"eval_set[{idx}] missing non-empty string 'query'")
        if "should_trigger" not in item or not isinstance(item["should_trigger"], bool):
            raise ValueError(f"eval_set[{idx}] missing boolean 'should_trigger'")
        if query in seen:
            continue
        seen.add(query)
        deduped.append({"query": query, "should_trigger": item["should_trigger"]})
    return deduped


def compute_metrics(results: list[dict[str, Any]]) -> dict[str, Any]:
    pos = [r for r in results if r["should_trigger"]]
    neg = [r for r in results if not r["should_trigger"]]
    tp = sum(r["triggers"] for r in pos)
    pos_runs = sum(r["runs"] for r in pos)
    fn = pos_runs - tp
    fp = sum(r["triggers"] for r in neg)
    neg_runs = sum(r["runs"] for r in neg)
    tn = neg_runs - fp
    total_runs = tp + tn + fp + fn

    precision = tp / (tp + fp) if (tp + fp) > 0 else 1.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 1.0
    accuracy = (tp + tn) / total_runs if total_runs > 0 else 0.0
    passed = sum(1 for r in results if r["pass"])
    total = len(results)
    return {
        "total": total,
        "passed": passed,
        "failed": total - passed,
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "accuracy": round(accuracy, 4),
    }


def run_eval(
    eval_set: list[dict[str, Any]],
    skill_name: str,
    description: str,
    backend: Backend,
    num_workers: int = 4,
    timeout: int = 90,
    runs_per_query: int = 3,
    trigger_threshold: float = 0.5,
    model: str | None = None,
    project_root: Path | None = None,
) -> dict[str, Any]:
    """Run trigger evaluation across ``eval_set`` using ``ThreadPoolExecutor``."""
    deduped = validate_eval_set(eval_set)
    runs_per_query = max(1, int(runs_per_query))
    query_order = [item["query"] for item in deduped]
    query_items = {item["query"]: item for item in deduped}
    query_triggers: dict[str, list[bool]] = {q: [] for q in query_order}

    with ThreadPoolExecutor(max_workers=max(1, int(num_workers))) as pool:
        future_to_query = {}
        for item in deduped:
            for _ in range(runs_per_query):
                fut = pool.submit(
                    backend.trigger_check,
                    item["query"],
                    skill_name,
                    description,
                    timeout,
                    model,
                    project_root,
                )
                future_to_query[fut] = item["query"]

        for fut in as_completed(future_to_query):
            q = future_to_query[fut]
            try:
                query_triggers[q].append(bool(fut.result()))
            except Exception as exc:
                print(f"Warning: trigger probe failed for '{q[:50]}': {exc}", file=sys.stderr)
                query_triggers[q].append(False)

    results: list[dict[str, Any]] = []
    for q in query_order:
        item = query_items[q]
        triggers_list = query_triggers[q]
        triggers_count = sum(1 for t in triggers_list if t)
        runs_count = len(triggers_list)
        trigger_rate = round(triggers_count / runs_count, 4) if runs_count else 0.0
        should_trigger = bool(item["should_trigger"])
        did_pass = (trigger_rate >= trigger_threshold) if should_trigger else (trigger_rate < trigger_threshold)
        results.append({
            "query": q,
            "should_trigger": should_trigger,
            "trigger_rate": trigger_rate,
            "triggers": triggers_count,
            "runs": runs_count,
            "pass": did_pass,
        })

    return {
        "skill_name": skill_name,
        "description": description,
        "backend": backend.name,
        "runs_per_query": runs_per_query,
        "trigger_threshold": trigger_threshold,
        "results": results,
        "summary": compute_metrics(results),
    }


def main() -> int:
    ensure_utf8_console()
    parser = argparse.ArgumentParser(description="Run trigger evaluation for an Antigravity skill description")
    parser.add_argument("--eval-set", type=Path, required=True, help="Path to trigger eval set JSON")
    parser.add_argument("--skill-path", type=Path, required=True, help="Path to skill directory")
    parser.add_argument("--description", default=None, help="Override description to test")
    parser.add_argument("--num-workers", type=int, default=4, help="Parallel worker threads (default: 4)")
    parser.add_argument("--timeout", type=int, default=90, help="Timeout per query in seconds (default: 90)")
    parser.add_argument("--runs-per-query", type=int, default=3, help="Runs per query (default: 3)")
    parser.add_argument("--trigger-threshold", type=float, default=0.5, help="Trigger rate threshold (default: 0.5)")
    parser.add_argument("--model", default=None, help="Model override (e.g. from `agy models`)")
    parser.add_argument("--project-root", type=Path, default=None,
                        help="Optional workspace root for .agents/skills/ staging (default: isolated temp workspace)")
    parser.add_argument("--verbose", action="store_true", help="Print progress to stderr")
    add_backend_args(parser)
    args = parser.parse_args()

    skill_path = args.skill_path.resolve()
    if not (skill_path / "SKILL.md").exists():
        print(f"Error: No SKILL.md found at {skill_path}", file=sys.stderr)
        return 1

    try:
        backend = backend_from_args(args)
    except BackendUnavailableError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    try:
        eval_set = validate_eval_set(read_json(args.eval_set))
        name, original_desc, _ = parse_skill_md(skill_path)
    except (FileNotFoundError, json.JSONDecodeError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    description = args.description or original_desc

    if args.verbose:
        print(f"Backend    : {backend.name}", file=sys.stderr)
        print(f"Skill      : {name}", file=sys.stderr)
        print(f"Evaluating : {description}", file=sys.stderr)

    output = run_eval(
        eval_set=eval_set,
        skill_name=name,
        description=description,
        backend=backend,
        num_workers=args.num_workers,
        timeout=args.timeout,
        runs_per_query=args.runs_per_query,
        trigger_threshold=args.trigger_threshold,
        model=args.model,
        project_root=args.project_root,
    )

    if args.verbose:
        s = output["summary"]
        print(
            f"Results: {s['passed']}/{s['total']} passed "
            f"(precision={s['precision']:.0%} recall={s['recall']:.0%} accuracy={s['accuracy']:.0%})",
            file=sys.stderr,
        )
        for r in output["results"]:
            status = "PASS" if r["pass"] else "FAIL"
            print(
                f"  [{status}] rate={r['triggers']}/{r['runs']} ({r['trigger_rate']:.2f}) "
                f"expected={r['should_trigger']}: {r['query'][:70]}",
                file=sys.stderr,
            )

    print(json.dumps(output, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
