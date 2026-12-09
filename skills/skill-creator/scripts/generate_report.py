#!/usr/bin/env python3
"""Generate an HTML report from run_loop.py optimization output.

Adapted from Anthropic skill-creator (Apache-2.0) with Windows UTF-8 safety
and Antigravity copy.

Usage:
    python generate_report.py results.json -o report.html --skill-name my-skill
"""

from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path
from typing import Any

_ROOT = str(Path(__file__).resolve().parent.parent)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from scripts.utils import ensure_utf8_console, read_json, write_text


def _aggregate_runs(results: list[dict[str, Any]]) -> tuple[int, int]:
    correct = 0
    total = 0
    for r in results:
        runs = int(r.get("runs", 0))
        triggers = int(r.get("triggers", 0))
        total += runs
        correct += triggers if r.get("should_trigger", True) else (runs - triggers)
    return correct, total


def _score_class(correct: int, total: int) -> str:
    if total > 0:
        ratio = correct / total
        if ratio >= 0.8:
            return "score-good"
        if ratio >= 0.5:
            return "score-ok"
    return "score-bad"


def generate_html(data: dict[str, Any], auto_refresh: bool = False, skill_name: str = "") -> str:
    """Render an interactive HTML report showing per-iteration train/test accuracy."""
    history = data.get("history", [])
    title_prefix = html.escape(skill_name + " — ") if skill_name else ""

    train_queries: list[dict[str, Any]] = []
    test_queries: list[dict[str, Any]] = []
    if history:
        for r in history[0].get("train_results", history[0].get("results", [])):
            train_queries.append({"query": r["query"], "should_trigger": r.get("should_trigger", True)})
        for r in history[0].get("test_results") or []:
            test_queries.append({"query": r["query"], "should_trigger": r.get("should_trigger", True)})

    refresh_tag = '    <meta http-equiv="refresh" content="5">\n' if auto_refresh else ""
    parts = [
        f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="utf-8">
{refresh_tag}    <title>{title_prefix}Antigravity Skill Description Optimization</title>
    <style>
        body {{ font-family: 'Segoe UI', system-ui, -apple-system, sans-serif; margin: 0 auto; padding: 20px; background: #faf9f5; color: #141413; }}
        h1 {{ margin-top: 0; font-size: 1.5rem; }}
        .explainer, .summary {{ background: #fff; padding: 14px 16px; border-radius: 6px; margin-bottom: 16px; border: 1px solid #e8e6dc; }}
        .explainer {{ color: #555; font-size: 0.875rem; line-height: 1.5; }}
        .summary p {{ margin: 5px 0; font-size: 0.9rem; }}
        .best {{ color: #3c6e47; font-weight: 600; }}
        .legend {{ display: flex; flex-wrap: wrap; gap: 16px; margin-bottom: 10px; font-size: 13px; align-items: center; }}
        .legend-item {{ display: flex; align-items: center; gap: 6px; }}
        .legend-swatch {{ width: 14px; height: 14px; border-radius: 3px; display: inline-block; }}
        .swatch-positive {{ background: #141413; border-bottom: 3px solid #788c5d; }}
        .swatch-negative {{ background: #141413; border-bottom: 3px solid #c44; }}
        .swatch-train {{ background: #141413; }}
        .swatch-test {{ background: #4a7fb5; }}
        .table-container {{ overflow-x: auto; width: 100%; }}
        table {{ border-collapse: collapse; background: #fff; border: 1px solid #e8e6dc; font-size: 12px; min-width: 100%; }}
        th, td {{ padding: 8px; text-align: left; border: 1px solid #e8e6dc; vertical-align: top; }}
        th {{ background: #141413; color: #faf9f5; font-weight: 600; }}
        th.test-col {{ background: #4a7fb5; }}
        th.positive-col {{ border-bottom: 3px solid #788c5d; }}
        th.negative-col {{ border-bottom: 3px solid #c44; }}
        th.query-col {{ min-width: 240px; }}
        td.description {{ font-family: Consolas, 'Courier New', monospace; font-size: 11px; max-width: 420px; word-wrap: break-word; }}
        td.result {{ text-align: center; font-size: 15px; min-width: 46px; }}
        td.test-result {{ background: #f0f6fc; }}
        .pass {{ color: #3c6e47; }}
        .fail {{ color: #c44; }}
        .rate {{ font-size: 10px; color: #777; display: block; }}
        .score {{ display: inline-block; padding: 2px 6px; border-radius: 4px; font-weight: 700; font-size: 11px; }}
        .score-good {{ background: #eef2e8; color: #3c6e47; }}
        .score-ok {{ background: #fef3c7; color: #b45309; }}
        .score-bad {{ background: #fceaea; color: #c44; }}
        .score-na {{ background: #f3f1ea; color: #777; }}
        .best-row {{ background: #f4f9f1; }}
    </style>
</head>
<body>
    <h1>{title_prefix}Antigravity Skill Description Optimization</h1>
    <div class="explainer">
        <strong>Description Trigger Optimization Loop.</strong> Each row tests a candidate description across repeated runs per query.
        Green checks show correct triggering (or correct non-triggering); red crosses show misses or false triggers.
        The final description is selected by held-out <strong>Test</strong> score to prevent overfitting.
    </div>
    <div class="summary">
        <p><strong>Original:</strong> {html.escape(str(data.get("original_description", "N/A")))}</p>
        <p class="best"><strong>Best:</strong> {html.escape(str(data.get("best_description", "N/A")))}</p>
        <p><strong>Best Score:</strong> {html.escape(str(data.get("best_score", "N/A")))} {"(test)" if data.get("best_test_score") else "(train)"}
           | <strong>Backend:</strong> {html.escape(str(data.get("backend", "auto")))}
           | <strong>Iterations:</strong> {data.get("iterations_run", 0)}
           | <strong>Train:</strong> {data.get("train_size", "?")}
           | <strong>Test:</strong> {data.get("test_size", "?")}</p>
    </div>
    <div class="legend">
        <strong>Columns:</strong>
        <span class="legend-item"><span class="legend-swatch swatch-positive"></span> Should trigger</span>
        <span class="legend-item"><span class="legend-swatch swatch-negative"></span> Should NOT trigger</span>
        <span class="legend-item"><span class="legend-swatch swatch-train"></span> Train (60%)</span>
        <span class="legend-item"><span class="legend-swatch swatch-test"></span> Holdout Test (40%)</span>
    </div>
    <div class="table-container">
    <table>
        <thead>
            <tr>
                <th>Iter</th>
                <th>Train</th>
                <th>Test</th>
                <th class="query-col">Description</th>
"""
    ]

    for qinfo in train_queries:
        pol = "positive-col" if qinfo["should_trigger"] else "negative-col"
        parts.append(f'                <th class="{pol}">{html.escape(qinfo["query"])}</th>\n')
    for qinfo in test_queries:
        pol = "positive-col" if qinfo["should_trigger"] else "negative-col"
        parts.append(f'                <th class="test-col {pol}">{html.escape(qinfo["query"])}</th>\n')
    parts.append("            </tr>\n        </thead>\n        <tbody>\n")

    best_iter = data.get("best_iteration")
    if best_iter is None and history:
        if test_queries:
            best_iter = max(history, key=lambda h: h.get("test_passed") or 0).get("iteration")
        else:
            best_iter = max(history, key=lambda h: h.get("train_passed", h.get("passed", 0))).get("iteration")

    for h in history:
        iteration = h.get("iteration", "?")
        train_results = h.get("train_results", h.get("results", []))
        test_results = h.get("test_results") or []
        train_by_q = {r["query"]: r for r in train_results}
        test_by_q = {r["query"]: r for r in test_results}
        tr_c, tr_t = _aggregate_runs(train_results)
        te_c, te_t = _aggregate_runs(test_results)
        row_cls = "best-row" if iteration == best_iter else ""
        test_cell = (
            f'<span class="score {_score_class(te_c, te_t)}">{te_c}/{te_t}</span>'
            if te_t > 0
            else '<span class="score score-na">—</span>'
        )
        parts.append(
            f'            <tr class="{row_cls}">\n'
            f"                <td>{iteration}</td>\n"
            f'                <td><span class="score {_score_class(tr_c, tr_t)}">{tr_c}/{tr_t}</span></td>\n'
            f"                <td>{test_cell}</td>\n"
            f'                <td class="description">{html.escape(h.get("description", ""))}</td>\n'
        )
        for qinfo in train_queries:
            r = train_by_q.get(qinfo["query"], {})
            ok = r.get("pass", False)
            parts.append(
                f'                <td class="result {"pass" if ok else "fail"}">'
                f'{"&#10003;" if ok else "&#10007;"}'
                f'<span class="rate">{r.get("triggers", 0)}/{r.get("runs", 0)}</span></td>\n'
            )
        for qinfo in test_queries:
            r = test_by_q.get(qinfo["query"], {})
            ok = r.get("pass", False)
            parts.append(
                f'                <td class="result test-result {"pass" if ok else "fail"}">'
                f'{"&#10003;" if ok else "&#10007;"}'
                f'<span class="rate">{r.get("triggers", 0)}/{r.get("runs", 0)}</span></td>\n'
            )
        parts.append("            </tr>\n")

    parts.append("        </tbody>\n    </table>\n    </div>\n</body>\n</html>\n")
    return "".join(parts)


def main() -> int:
    ensure_utf8_console()
    parser = argparse.ArgumentParser(description="Generate HTML report from run_loop.py JSON output")
    parser.add_argument("input", help="Path to run_loop.py JSON output (or '-' for stdin)")
    parser.add_argument("-o", "--output", type=Path, default=None, help="Output HTML path (default: stdout)")
    parser.add_argument("--skill-name", default="", help="Skill name for the title")
    args = parser.parse_args()

    try:
        data = json.load(sys.stdin) if args.input == "-" else read_json(args.input)
    except (FileNotFoundError, json.JSONDecodeError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    rendered = generate_html(data, skill_name=args.skill_name)
    if args.output:
        write_text(args.output, rendered)
        print(f"Report written to {args.output}", file=sys.stderr)
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    sys.exit(main())
