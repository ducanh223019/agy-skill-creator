#!/usr/bin/env python3
"""Run the 60/40 train/holdout description optimization loop on Windows.

Combines run_eval.py and improve_description.py for up to 5 iterations:
  - Stratified 60% train / 40% holdout test split (prevents overfitting)
  - 3 runs per query by default to measure real trigger_rate
  - Test results blinded from the improver; best_description chosen by test score
  - Optional --apply updates SKILL.md frontmatter in place

Usage:
    python run_loop.py --eval-set trigger_evals.json --skill-path <skill-dir> --max-iterations 5 --verbose
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import tempfile
import time
import webbrowser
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
from scripts.generate_report import generate_html
from scripts.improve_description import improve_description
from scripts.run_eval import compute_metrics, run_eval, validate_eval_set
from scripts.utils import (
    ensure_utf8_console,
    parse_skill_md,
    read_json,
    replace_description,
    write_json,
    write_text,
)


def split_eval_set(
    eval_set: list[dict[str, Any]],
    holdout: float = 0.4,
    seed: int = 42,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Stratified train/test split preserving should_trigger balance."""
    rng = random.Random(seed)
    trigger = [e for e in eval_set if e.get("should_trigger")]
    no_trigger = [e for e in eval_set if not e.get("should_trigger")]
    rng.shuffle(trigger)
    rng.shuffle(no_trigger)

    def _n_test(group: list) -> int:
        if not group or holdout <= 0:
            return 0
        if len(group) == 1:
            return 0
        return max(1, min(len(group) - 1, int(round(len(group) * holdout))))

    n_trig = _n_test(trigger)
    n_notrig = _n_test(no_trigger)
    test_set = trigger[:n_trig] + no_trigger[:n_notrig]
    train_set = trigger[n_trig:] + no_trigger[n_notrig:]
    return train_set, test_set


def run_loop(
    eval_set: list[dict[str, Any]],
    skill_path: Path,
    backend: Backend,
    description_override: str | None = None,
    num_workers: int = 4,
    timeout: int = 90,
    max_iterations: int = 5,
    runs_per_query: int = 3,
    trigger_threshold: float = 0.5,
    holdout: float = 0.4,
    model: str | None = None,
    verbose: bool = False,
    live_report_path: Path | None = None,
    log_dir: Path | None = None,
    project_root: Path | None = None,
    seed: int = 42,
) -> dict[str, Any]:
    """Execute the full eval + improve loop and return the summary dictionary."""
    eval_set = validate_eval_set(eval_set)
    name, original_description, content = parse_skill_md(skill_path)
    current_description = description_override or original_description

    if holdout > 0 and len(eval_set) >= 2:
        train_set, test_set = split_eval_set(eval_set, holdout=holdout, seed=seed)
        if verbose:
            print(f"Split: {len(train_set)} train, {len(test_set)} test (holdout={holdout})", file=sys.stderr)
    else:
        train_set = list(eval_set)
        test_set = []

    train_queries_set = {q["query"] for q in train_set}
    history: list[dict[str, Any]] = []
    exit_reason = "unknown"

    for iteration in range(1, max_iterations + 1):
        if verbose:
            print(f"\n{'=' * 60}", file=sys.stderr)
            print(f"Iteration {iteration}/{max_iterations} (backend={backend.name})", file=sys.stderr)
            print(f"Description: {current_description}", file=sys.stderr)
            print(f"{'=' * 60}", file=sys.stderr)

        t0 = time.monotonic()
        all_results = run_eval(
            eval_set=train_set + test_set,
            skill_name=name,
            description=current_description,
            backend=backend,
            num_workers=num_workers,
            timeout=timeout,
            runs_per_query=runs_per_query,
            trigger_threshold=trigger_threshold,
            model=model,
            project_root=project_root,
        )
        eval_elapsed = time.monotonic() - t0

        train_result_list = [r for r in all_results["results"] if r["query"] in train_queries_set]
        test_result_list = [r for r in all_results["results"] if r["query"] not in train_queries_set]

        train_summary = compute_metrics(train_result_list)
        train_results = {"results": train_result_list, "summary": train_summary}

        test_summary = compute_metrics(test_result_list) if test_set else None
        test_results = {"results": test_result_list, "summary": test_summary} if test_set else None

        history.append({
            "iteration": iteration,
            "description": current_description,
            "train_passed": train_summary["passed"],
            "train_failed": train_summary["failed"],
            "train_total": train_summary["total"],
            "train_precision": train_summary["precision"],
            "train_recall": train_summary["recall"],
            "train_accuracy": train_summary["accuracy"],
            "train_results": train_result_list,
            "test_passed": test_summary["passed"] if test_summary else None,
            "test_failed": test_summary["failed"] if test_summary else None,
            "test_total": test_summary["total"] if test_summary else None,
            "test_precision": test_summary["precision"] if test_summary else None,
            "test_recall": test_summary["recall"] if test_summary else None,
            "test_accuracy": test_summary["accuracy"] if test_summary else None,
            "test_results": test_result_list if test_set else None,
            # Backwards-compat fields for report generator & improver history
            "passed": train_summary["passed"],
            "failed": train_summary["failed"],
            "total": train_summary["total"],
            "results": train_result_list,
        })

        if live_report_path:
            partial = {
                "backend": backend.name,
                "original_description": original_description,
                "best_description": current_description,
                "best_score": "in progress",
                "iterations_run": len(history),
                "holdout": holdout,
                "train_size": len(train_set),
                "test_size": len(test_set),
                "history": history,
            }
            write_text(live_report_path, generate_html(partial, auto_refresh=True, skill_name=name))

        if verbose:
            def _print_split(label: str, sm: dict, res_list: list, elapsed: float) -> None:
                print(
                    f"{label}: {sm['passed']}/{sm['total']} queries passed | "
                    f"precision={sm['precision']:.0%} recall={sm['recall']:.0%} "
                    f"accuracy={sm['accuracy']:.0%} ({elapsed:.1f}s)",
                    file=sys.stderr,
                )
                for r in res_list:
                    st = "PASS" if r["pass"] else "FAIL"
                    print(
                        f"  [{st}] rate={r['triggers']}/{r['runs']} expected={r['should_trigger']}: {r['query'][:60]}",
                        file=sys.stderr,
                    )
            _print_split("Train", train_summary, train_result_list, eval_elapsed)
            if test_summary and test_results:
                _print_split("Test ", test_summary, test_result_list, 0.0)

        if train_summary["failed"] == 0:
            exit_reason = f"all_passed (iteration {iteration})"
            if verbose:
                print(f"\nAll train queries passed on iteration {iteration}!", file=sys.stderr)
            break

        if iteration == max_iterations:
            exit_reason = f"max_iterations ({max_iterations})"
            if verbose:
                print(f"\nReached max_iterations ({max_iterations}).", file=sys.stderr)
            break

        if verbose:
            print("\nGenerating improved description...", file=sys.stderr)

        t1 = time.monotonic()
        blinded_history = [
            {k: v for k, v in h.items() if not k.startswith("test_")}
            for h in history
        ]
        new_description = improve_description(
            skill_name=name,
            skill_content=content,
            current_description=current_description,
            eval_results=train_results,
            history=blinded_history,
            backend=backend,
            model=model,
            log_dir=log_dir,
            iteration=iteration,
        )
        if verbose:
            print(f"Proposed ({time.monotonic() - t1:.1f}s): {new_description}", file=sys.stderr)
        current_description = new_description

    # Choose best by held-out TEST score (tie-break by test_accuracy, train_passed, shorter length)
    if test_set:
        best = max(
            history,
            key=lambda h: (
                h["test_passed"] or 0,
                h["test_accuracy"] or 0.0,
                h["train_passed"],
                -len(h["description"]),
            ),
        )
        best_score = f"{best['test_passed']}/{best['test_total']}"
    else:
        best = max(
            history,
            key=lambda h: (h["train_passed"], h["train_accuracy"], -len(h["description"])),
        )
        best_score = f"{best['train_passed']}/{best['train_total']}"

    if verbose:
        print(f"\nExit reason: {exit_reason}", file=sys.stderr)
        print(f"Best score : {best_score} (iteration {best['iteration']})", file=sys.stderr)

    return {
        "skill_name": name,
        "backend": backend.name,
        "exit_reason": exit_reason,
        "original_description": original_description,
        "best_description": best["description"],
        "best_iteration": best["iteration"],
        "best_score": best_score,
        "best_train_score": f"{best['train_passed']}/{best['train_total']}",
        "best_test_score": f"{best['test_passed']}/{best['test_total']}" if test_set else None,
        "final_description": current_description,
        "iterations_run": len(history),
        "runs_per_query": runs_per_query,
        "holdout": holdout,
        "train_size": len(train_set),
        "test_size": len(test_set),
        "history": history,
    }


def main() -> int:
    ensure_utf8_console()
    parser = argparse.ArgumentParser(description="Run 60/40 train/holdout description optimization loop")
    parser.add_argument("--eval-set", type=Path, required=True, help="Path to trigger eval set JSON (20 queries recommended)")
    parser.add_argument("--skill-path", type=Path, required=True, help="Path to skill directory")
    parser.add_argument("--description", default=None, help="Override starting description")
    parser.add_argument("--num-workers", type=int, default=4, help="Parallel worker threads (default: 4)")
    parser.add_argument("--timeout", type=int, default=90, help="Timeout per query in seconds (default: 90)")
    parser.add_argument("--max-iterations", type=int, default=5, help="Max iterations (default: 5)")
    parser.add_argument("--runs-per-query", type=int, default=3, help="Runs per query (default: 3)")
    parser.add_argument("--trigger-threshold", type=float, default=0.5, help="Trigger rate threshold (default: 0.5)")
    parser.add_argument("--holdout", type=float, default=0.4, help="Holdout test fraction (default: 0.4 for 60/40 split)")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for stratified train/test split")
    parser.add_argument("--model", default=None, help="Model override (e.g. session model from `agy models`)")
    parser.add_argument("--project-root", type=Path, default=None,
                        help="Optional workspace root for .agents/skills/ staging")
    parser.add_argument("--report", default="auto",
                        help="HTML report path ('auto' for temp file, 'none' to disable)")
    parser.add_argument("--no-open", action="store_true", help="Do not launch default browser for HTML report")
    parser.add_argument("--results-dir", type=Path, default=None,
                        help="Save results.json, report.html, and logs/ into a timestamped subdirectory")
    parser.add_argument("--apply", action="store_true",
                        help="Write best_description directly into SKILL.md frontmatter when done")
    parser.add_argument("--verbose", action="store_true", help="Print iteration progress to stderr")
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
        name, _, orig_content = parse_skill_md(skill_path)
    except (FileNotFoundError, json.JSONDecodeError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    live_report_path: Path | None = None
    if args.report != "none":
        if args.report == "auto":
            ts = time.strftime("%Y%m%d_%H%M%S")
            live_report_path = Path(tempfile.gettempdir()) / f"skill_description_report_{skill_path.name}_{ts}.html"
        else:
            live_report_path = Path(args.report)
        write_text(
            live_report_path,
            "<!doctype html><html><head><meta charset='utf-8'><meta http-equiv='refresh' content='5'></head>"
            "<body><h1>Starting Antigravity description optimization loop...</h1></body></html>",
        )
        if not args.no_open:
            try:
                webbrowser.open(live_report_path.resolve().as_uri())
            except Exception:
                pass

    results_dir: Path | None = None
    if args.results_dir:
        ts = time.strftime("%Y-%m-%d_%H%M%S")
        results_dir = args.results_dir.resolve() / ts
        results_dir.mkdir(parents=True, exist_ok=True)
    log_dir = (results_dir / "logs") if results_dir else None

    try:
        output = run_loop(
            eval_set=eval_set,
            skill_path=skill_path,
            backend=backend,
            description_override=args.description,
            num_workers=args.num_workers,
            timeout=args.timeout,
            max_iterations=args.max_iterations,
            runs_per_query=args.runs_per_query,
            trigger_threshold=args.trigger_threshold,
            holdout=args.holdout,
            model=args.model,
            verbose=args.verbose,
            live_report_path=live_report_path,
            log_dir=log_dir,
            project_root=args.project_root,
            seed=args.seed,
        )
    except (ValueError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if args.apply and output.get("best_description"):
        updated = replace_description(orig_content, output["best_description"])
        write_text(skill_path / "SKILL.md", updated)
        output["applied"] = True
        if args.verbose:
            print(f"Applied best_description to {skill_path / 'SKILL.md'}", file=sys.stderr)

    print(json.dumps(output, indent=2, ensure_ascii=False))

    final_html = generate_html(output, auto_refresh=False, skill_name=name)
    if live_report_path:
        write_text(live_report_path, final_html)
        print(f"Report: {live_report_path}", file=sys.stderr)
    if results_dir:
        write_json(results_dir / "results.json", output)
        write_text(results_dir / "report.html", final_html)
        print(f"Results saved to: {results_dir}", file=sys.stderr)

    return 0


if __name__ == "__main__":
    sys.exit(main())
