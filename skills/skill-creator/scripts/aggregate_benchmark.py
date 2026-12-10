#!/usr/bin/env python3
"""Aggregate evaluation run results into benchmark.json and benchmark.md.

Reads grading.json and timing.json across an iteration directory and computes:
  - mean, stddev, variance, min, max, n for pass_rate, time_seconds, tokens
  - primary-vs-baseline delta (with_skill/new_skill always ordered before baseline)
  - per-eval breakdown across configurations
  - 7-Dimension weighted quality score + S/A/B/C/D/F grade (when dimensions present)
  - 5-check security rollup (when security fields present)

Supports three directory layouts:
  1. Workspace multi-run : <dir>/eval-*/<config>/run-*/grading.json
  2. Workspace single-run: <dir>/eval-*/<config>/grading.json
  3. Legacy layout       : <dir>/runs/eval-*/<config>/run-*/grading.json

Adapted from Anthropic skill-creator (Apache-2.0) and extended with variance,
7D scoring, security summary, and Windows UTF-8 safety.

Usage:
    python aggregate_benchmark.py <workspace>/iteration-1 --skill-name my-skill
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_ROOT = str(Path(__file__).resolve().parent.parent)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from scripts.skill_audit import WEIGHTS_7D, score_to_grade
from scripts.utils import ensure_utf8_console, read_json, write_json, write_text

CONFIG_PRIORITY = {
    "with_skill": 0,
    "new_skill": 1,
    "candidate": 2,
    "without_skill": 10,
    "old_skill": 11,
    "baseline": 12,
}


def calculate_stats(values: list[float]) -> dict[str, Any]:
    """Calculate mean, stddev, sample variance, min, max, and sample count n."""
    clean = [float(v) for v in values if v is not None]
    n = len(clean)
    if n == 0:
        return {"mean": 0.0, "stddev": 0.0, "variance": 0.0, "min": 0.0, "max": 0.0, "n": 0}
    mean = sum(clean) / n
    if n > 1:
        variance = sum((x - mean) ** 2 for x in clean) / (n - 1)
        stddev = math.sqrt(variance)
    else:
        variance = 0.0
        stddev = 0.0
    return {
        "mean": round(mean, 4),
        "stddev": round(stddev, 4),
        "variance": round(variance, 4),
        "min": round(min(clean), 4),
        "max": round(max(clean), 4),
        "n": n,
    }


def _config_sort_key(config_name: str) -> tuple[int, str]:
    return (CONFIG_PRIORITY.get(config_name, 5), config_name)


def _numeric_dir_key(prefix: str):
    def _key(p: Path) -> tuple[int, int, str]:
        m = re.match(rf"^{re.escape(prefix)}(\d+)", p.name)
        if m:
            return (0, int(m.group(1)), p.name)
        return (1, 0, p.name)
    return _key


def _eval_id_sort_key(x: Any) -> tuple[int, float, str]:
    if x is None:
        return (2, 0.0, "")
    if isinstance(x, (int, float)) and not isinstance(x, bool):
        return (0, float(x), "")
    return (1, 0.0, str(x))


def _read_single_run(eval_id: Any, eval_name: str, run_number: int, run_dir: Path) -> dict[str, Any] | None:
    grading_file = run_dir / "grading.json"
    if not grading_file.exists():
        print(f"Warning: grading.json not found in {run_dir}", file=sys.stderr)
        return None
    try:
        grading = read_json(grading_file)
    except (json.JSONDecodeError, OSError) as exc:
        print(f"Warning: Invalid JSON in {grading_file}: {exc}", file=sys.stderr)
        return None

    summary = grading.get("summary", {})
    result: dict[str, Any] = {
        "eval_id": eval_id,
        "eval_name": eval_name,
        "run_number": run_number,
        "pass_rate": float(summary.get("pass_rate", 0.0)),
        "passed": int(summary.get("passed", 0)),
        "failed": int(summary.get("failed", 0)),
        "total": int(summary.get("total", 0)),
    }

    # Timing & tokens: check grading.json first, then sibling timing.json
    timing_in_grading = grading.get("timing", {}) or {}
    time_s = timing_in_grading.get("total_duration_seconds")
    tokens = timing_in_grading.get("total_tokens")

    timing_file = run_dir / "timing.json"
    if timing_file.exists():
        try:
            tdata = read_json(timing_file)
            if not time_s:
                time_s = tdata.get("total_duration_seconds")
                if not time_s and tdata.get("duration_ms") is not None:
                    time_s = float(tdata["duration_ms"]) / 1000.0
            if tokens is None:
                tokens = tdata.get("total_tokens")
        except (json.JSONDecodeError, OSError):
            pass

    metrics = grading.get("execution_metrics", {}) or {}
    result["time_seconds"] = round(float(time_s or 0.0), 4)
    result["tokens"] = int(tokens) if tokens is not None else int(metrics.get("total_tokens") or 0)
    result["tool_calls"] = int(metrics.get("total_tool_calls") or 0)
    result["errors"] = int(metrics.get("errors_encountered") or 0)

    raw_expectations = grading.get("expectations", [])
    for exp in raw_expectations:
        if "text" not in exp or "passed" not in exp:
            print(f"Warning: expectation in {grading_file} missing text/passed/evidence: {exp}", file=sys.stderr)
    result["expectations"] = raw_expectations

    notes_summary = grading.get("user_notes_summary", {}) or {}
    notes: list[str] = []
    for k in ("uncertainties", "needs_review", "workarounds"):
        notes.extend(notes_summary.get(k, []) or [])
    result["notes"] = notes

    if isinstance(grading.get("dimensions"), dict):
        result["dimensions"] = grading["dimensions"]
    if isinstance(grading.get("security"), dict):
        result["security"] = grading["security"]
    result["confident_failure_flags"] = list(grading.get("confident_failure_flags") or [])

    return result


def load_run_results(benchmark_dir: Path) -> dict[str, list[dict[str, Any]]]:
    """Load all graded runs grouped by configuration name."""
    runs_dir = benchmark_dir / "runs"
    if runs_dir.is_dir() and list(runs_dir.glob("eval-*")):
        search_dir = runs_dir
    elif list(benchmark_dir.glob("eval-*")):
        search_dir = benchmark_dir
    else:
        print(f"Warning: No eval-* directories found in {benchmark_dir}", file=sys.stderr)
        return {}

    raw: dict[str, list[dict[str, Any]]] = {}

    for eval_idx, eval_dir in enumerate(sorted(search_dir.glob("eval-*"), key=_numeric_dir_key("eval-")), start=1):
        if not eval_dir.is_dir():
            continue
        meta_path = eval_dir / "eval_metadata.json"
        eval_id: Any = eval_idx
        eval_name = eval_dir.name
        if meta_path.exists():
            try:
                meta = read_json(meta_path)
                eval_id = meta.get("eval_id", eval_idx)
                eval_name = meta.get("eval_name", eval_dir.name)
            except (json.JSONDecodeError, OSError):
                pass
        else:
            parts = eval_dir.name.split("-")
            if len(parts) >= 2 and parts[1].isdigit():
                eval_id = int(parts[1])

        for config_dir in sorted(eval_dir.iterdir()):
            if not config_dir.is_dir() or config_dir.name in ("inputs", "outputs"):
                continue
            config = config_dir.name
            run_subs = sorted(config_dir.glob("run-*"), key=_numeric_dir_key("run-"))
            if run_subs:
                for rd in run_subs:
                    if not rd.is_dir():
                        continue
                    try:
                        run_num = int(rd.name.split("-")[1])
                    except (IndexError, ValueError):
                        run_num = 1
                    rec = _read_single_run(eval_id, eval_name, run_num, rd)
                    if rec:
                        raw.setdefault(config, []).append(rec)
            elif (config_dir / "grading.json").exists():
                rec = _read_single_run(eval_id, eval_name, 1, config_dir)
                if rec:
                    raw.setdefault(config, []).append(rec)

    # Order configurations so primary (with_skill / new_skill) always precedes baseline
    ordered = {k: raw[k] for k in sorted(raw.keys(), key=_config_sort_key)}
    return ordered


def aggregate_results(results: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    run_summary: dict[str, Any] = {}
    configs = list(results.keys())

    for config in configs:
        runs = results.get(config, [])
        run_summary[config] = {
            "pass_rate": calculate_stats([r["pass_rate"] for r in runs]),
            "time_seconds": calculate_stats([r["time_seconds"] for r in runs]),
            "tokens": calculate_stats([r["tokens"] for r in runs]),
            "tool_calls": calculate_stats([r["tool_calls"] for r in runs]),
            "errors": calculate_stats([r["errors"] for r in runs]),
        }

    primary = run_summary.get(configs[0], {}) if len(configs) >= 1 else {}
    baseline = run_summary.get(configs[1], {}) if len(configs) >= 2 else {}

    delta_pr = primary.get("pass_rate", {}).get("mean", 0.0) - baseline.get("pass_rate", {}).get("mean", 0.0)
    delta_t = primary.get("time_seconds", {}).get("mean", 0.0) - baseline.get("time_seconds", {}).get("mean", 0.0)
    delta_tok = primary.get("tokens", {}).get("mean", 0.0) - baseline.get("tokens", {}).get("mean", 0.0)
    delta_tc = primary.get("tool_calls", {}).get("mean", 0.0) - baseline.get("tool_calls", {}).get("mean", 0.0)

    run_summary["delta"] = {
        "pass_rate": f"{delta_pr:+.2f}",
        "time_seconds": f"{delta_t:+.1f}",
        "tokens": f"{delta_tok:+.0f}",
        "tool_calls": f"{delta_tc:+.1f}",
    }
    return run_summary


def _calculate_reliability(results: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    """Compute pass@k (at least 1 trial passes), pass^k (all trials pass), and worst-run pass rate."""
    reliability: dict[str, Any] = {}
    for config, runs in results.items():
        by_eval: dict[Any, list[dict[str, Any]]] = {}
        for r in runs:
            by_eval.setdefault(r["eval_id"], []).append(r)
        if not by_eval:
            continue
        pass_at_k_vals: list[float] = []
        pass_power_k_vals: list[float] = []
        worst_vals: list[float] = []
        max_k = 0
        for eruns in by_eval.values():
            max_k = max(max_k, len(eruns))
            pass_at_k_vals.append(1.0 if any(r["pass_rate"] >= 1.0 for r in eruns) else 0.0)
            pass_power_k_vals.append(1.0 if all(r["pass_rate"] >= 1.0 for r in eruns) else 0.0)
            worst_vals.append(min(r["pass_rate"] for r in eruns))
        cf_runs = sum(1 for r in runs if r.get("confident_failure_flags"))
        reliability[config] = {
            "pass_at_k": round(sum(pass_at_k_vals) / len(pass_at_k_vals), 4),
            "pass_power_k": round(sum(pass_power_k_vals) / len(pass_power_k_vals), 4),
            "worst_run_pass_rate": round(sum(worst_vals) / len(worst_vals), 4),
            "trials_per_eval": max_k,
            "confident_failure_runs": cf_runs,
        }
    return reliability


def _aggregate_quality_and_security(results: dict[str, list[dict[str, Any]]]) -> tuple[dict[str, Any], dict[str, Any]]:
    quality: dict[str, Any] = {}
    security: dict[str, Any] = {}

    for config, runs in results.items():
        dim_buckets: dict[str, list[float]] = {k: [] for k in WEIGHTS_7D}
        for r in runs:
            dims = r.get("dimensions")
            if isinstance(dims, dict):
                for k in WEIGHTS_7D:
                    if k in dims and dims[k] is not None:
                        dim_buckets[k].append(float(dims[k]))

        if any(dim_buckets.values()):
            dim_means = {k: round(sum(v) / len(v), 2) if v else 0.0 for k, v in dim_buckets.items()}
            weighted = round(sum(dim_means[k] * WEIGHTS_7D[k] for k in WEIGHTS_7D) / 5.0 * 100.0, 1)
            quality[config] = {
                "weighted_score": weighted,
                "grade": score_to_grade(weighted),
                "dimensions": dim_means,
            }

        sec_counts: dict[str, dict[str, int]] = {}
        for r in runs:
            sec = r.get("security")
            if isinstance(sec, dict):
                for check, status in sec.items():
                    s = str(status).lower()
                    sec_counts.setdefault(check, {"pass": 0, "warn": 0, "fail": 0, "n/a": 0})
                    sec_counts[check][s if s in sec_counts[check] else "n/a"] += 1
        if sec_counts:
            security[config] = sec_counts

    return quality, security


def _per_eval_breakdown(results: dict[str, list[dict[str, Any]]]) -> list[dict[str, Any]]:
    by_eval: dict[Any, dict[str, Any]] = {}
    for config, runs in results.items():
        for r in runs:
            eid = r["eval_id"]
            entry = by_eval.setdefault(eid, {"eval_id": eid, "eval_name": r["eval_name"], "configs": {}})
            entry["configs"].setdefault(config, []).append(r)

    out: list[dict[str, Any]] = []
    for eid in sorted(by_eval.keys(), key=_eval_id_sort_key):
        entry = by_eval[eid]
        cfg_stats = {}
        for cfg, cruns in entry["configs"].items():
            cfg_stats[cfg] = {
                "pass_rate": calculate_stats([r["pass_rate"] for r in cruns]),
                "time_seconds": calculate_stats([r["time_seconds"] for r in cruns]),
                "tokens": calculate_stats([r["tokens"] for r in cruns]),
                "pass_at_k": 1.0 if any(r["pass_rate"] >= 1.0 for r in cruns) else 0.0,
                "pass_power_k": 1.0 if cruns and all(r["pass_rate"] >= 1.0 for r in cruns) else 0.0,
                "worst_run_pass_rate": round(min((r["pass_rate"] for r in cruns), default=0.0), 4),
            }
        out.append({"eval_id": eid, "eval_name": entry["eval_name"], "configs": cfg_stats})
    return out


def generate_benchmark(
    benchmark_dir: Path,
    skill_name: str = "",
    skill_path: str = "",
    executor_model: str = "",
    analyzer_model: str = "",
) -> dict[str, Any]:
    results = load_run_results(benchmark_dir)
    run_summary = aggregate_results(results)
    reliability = _calculate_reliability(results)
    quality, security = _aggregate_quality_and_security(results)
    per_eval = _per_eval_breakdown(results)

    runs_list: list[dict[str, Any]] = []
    for config, cruns in results.items():
        for r in cruns:
            runs_list.append({
                "eval_id": r["eval_id"],
                "eval_name": r["eval_name"],
                "configuration": config,
                "run_number": r["run_number"],
                "result": {
                    "pass_rate": r["pass_rate"],
                    "passed": r["passed"],
                    "failed": r["failed"],
                    "total": r["total"],
                    "time_seconds": r["time_seconds"],
                    "tokens": r["tokens"],
                    "tool_calls": r["tool_calls"],
                    "errors": r["errors"],
                },
                "expectations": r["expectations"],
                "notes": r["notes"],
            })

    eval_ids = sorted({r["eval_id"] for cruns in results.values() for r in cruns}, key=_eval_id_sort_key)
    runs_per_cfg = max(
        (len([r for r in cruns if r["eval_id"] == eid]) for cruns in results.values() for eid in eval_ids),
        default=0,
    )

    benchmark: dict[str, Any] = {
        "metadata": {
            "skill_name": skill_name or benchmark_dir.parent.name.replace("-workspace", ""),
            "skill_path": skill_path or "",
            "executor_model": executor_model or "antigravity",
            "analyzer_model": analyzer_model or "antigravity",
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "evals_run": eval_ids,
            "runs_per_configuration": runs_per_cfg,
        },
        "runs": runs_list,
        "run_summary": run_summary,
        "per_eval": per_eval,
        "notes": [],
    }
    if reliability:
        benchmark["reliability"] = reliability
    if quality:
        benchmark["quality"] = quality
    if security:
        benchmark["security"] = security
    return benchmark


def generate_markdown(benchmark: dict[str, Any]) -> str:
    meta = benchmark["metadata"]
    summary = benchmark["run_summary"]
    configs = [k for k in summary if k != "delta"]
    cfg_a = configs[0] if len(configs) >= 1 else "with_skill"
    cfg_b = configs[1] if len(configs) >= 2 else "without_skill"
    label_a = cfg_a.replace("_", " ").title()
    label_b = cfg_b.replace("_", " ").title()
    a = summary.get(cfg_a, {})
    b = summary.get(cfg_b, {})
    delta = summary.get("delta", {})

    lines = [
        f"# Skill Benchmark: {meta['skill_name']}",
        "",
        f"- **Model**: {meta['executor_model']}",
        f"- **Timestamp**: {meta['timestamp']}",
        f"- **Evals**: {', '.join(map(str, meta['evals_run']))} ({meta['runs_per_configuration']} run(s) per configuration)",
        "",
        "## Summary",
        "",
        f"| Metric | {label_a} | {label_b} | Delta |",
        "| --- | --- | --- | --- |",
    ]

    def fmt(stat: dict, pct: bool = False, unit: str = "") -> str:
        if not stat or stat.get("n", 0) == 0:
            return "—"
        if pct:
            return f"{stat['mean']*100:.1f}% ± {stat['stddev']*100:.1f}% (var {stat['variance']:.4f})"
        return f"{stat['mean']:.1f}{unit} ± {stat['stddev']:.1f}{unit} (var {stat['variance']:.2f})"

    lines.append(f"| Pass Rate | {fmt(a.get('pass_rate', {}), pct=True)} | {fmt(b.get('pass_rate', {}), pct=True)} | {delta.get('pass_rate', '—')} |")
    lines.append(f"| Time | {fmt(a.get('time_seconds', {}), unit='s')} | {fmt(b.get('time_seconds', {}), unit='s')} | {delta.get('time_seconds', '—')}s |")
    lines.append(f"| Tokens | {fmt(a.get('tokens', {}))} | {fmt(b.get('tokens', {}))} | {delta.get('tokens', '—')} |")
    lines.append(f"| Tool Calls | {fmt(a.get('tool_calls', {}))} | {fmt(b.get('tool_calls', {}))} | {delta.get('tool_calls', '—')} |")

    if benchmark.get("reliability"):
        lines.extend([
            "",
            "## Reliability (`pass@k` vs `pass^k` / Worst-of-k)",
            "",
            "| Config | Trials (k) | pass@k | pass^k | Worst-Run Pass Rate | Confident-Failure Runs |",
            "| --- | ---: | ---: | ---: | ---: | ---: |",
        ])
        for cfg, rel in benchmark["reliability"].items():
            lines.append(
                f"| {cfg.replace('_', ' ').title()} | {rel['trials_per_eval']} | "
                f"{rel['pass_at_k']*100:.1f}% | {rel['pass_power_k']*100:.1f}% | "
                f"{rel['worst_run_pass_rate']*100:.1f}% | {rel['confident_failure_runs']} |"
            )

    if benchmark.get("per_eval"):
        lines.extend(["", "## Per-Eval Breakdown", "", f"| Eval | {label_a} Pass Rate | {label_b} Pass Rate |", "| --- | --- | --- |"])
        for pe in benchmark["per_eval"]:
            ca = pe["configs"].get(cfg_a, {}).get("pass_rate")
            cb = pe["configs"].get(cfg_b, {}).get("pass_rate")
            sa = f"{ca['mean']*100:.0f}% ± {ca['stddev']*100:.0f}%" if ca else "—"
            sb = f"{cb['mean']*100:.0f}% ± {cb['stddev']*100:.0f}%" if cb else "—"
            lines.append(f"| `{pe['eval_id']}` {pe['eval_name']} | {sa} | {sb} |")

    if benchmark.get("quality"):
        lines.extend(["", "## 7-Dimension Quality Summary", ""])
        for cfg, q in benchmark["quality"].items():
            lines.append(f"### {cfg.replace('_', ' ').title()}: **{q['weighted_score']}% (Grade {q['grade']})**")
            lines.append("")
            lines.append("| Dimension | Avg (1-5) | Weight |")
            lines.append("| --- | --- | --- |")
            for dim, avg in q["dimensions"].items():
                lines.append(f"| {dim} | {avg:.2f} | {int(WEIGHTS_7D[dim]*100)}% |")
            lines.append("")

    if benchmark.get("security"):
        lines.extend(["## Security Summary", ""])
        for cfg, checks in benchmark["security"].items():
            lines.append(f"### {cfg.replace('_', ' ').title()}")
            lines.append("")
            lines.append("| Check | Pass | Warn | Fail | N/A |")
            lines.append("| --- | --- | --- | --- | --- |")
            for cname, counts in checks.items():
                lines.append(f"| {cname} | {counts['pass']} | {counts['warn']} | {counts['fail']} | {counts['n/a']} |")
            lines.append("")

    if benchmark.get("notes"):
        lines.extend(["## Analyst Notes", ""])
        for n in benchmark["notes"]:
            lines.append(f"- {n}")

    return "\n".join(lines).rstrip() + "\n"


def main() -> int:
    ensure_utf8_console()
    parser = argparse.ArgumentParser(description="Aggregate benchmark run results into summary statistics")
    parser.add_argument("benchmark_dir", type=Path, help="Path to <workspace>/iteration-N directory")
    parser.add_argument("--skill-name", default="", help="Name of the skill being benchmarked")
    parser.add_argument("--skill-path", default="", help="Path to the skill directory")
    parser.add_argument("--model", default="", help="Executor/analyzer model name for metadata")
    parser.add_argument("--output", "-o", type=Path, default=None,
                        help="Output path for benchmark.json (default: <benchmark_dir>/benchmark.json)")
    args = parser.parse_args()

    if not args.benchmark_dir.exists():
        print(f"Error: Directory not found: {args.benchmark_dir}", file=sys.stderr)
        return 1

    benchmark = generate_benchmark(
        args.benchmark_dir.resolve(),
        skill_name=args.skill_name,
        skill_path=args.skill_path,
        executor_model=args.model,
        analyzer_model=args.model,
    )

    out_json = args.output or (args.benchmark_dir / "benchmark.json")
    out_md = out_json.with_suffix(".md")
    write_json(out_json, benchmark)
    write_text(out_md, generate_markdown(benchmark))

    print(f"Generated: {out_json}")
    print(f"Generated: {out_md}")
    summary = benchmark["run_summary"]
    for cfg in [k for k in summary if k != "delta"]:
        pr = summary[cfg]["pass_rate"]
        print(f"  {cfg:15}: {pr['mean']*100:.1f}% ± {pr['stddev']*100:.1f}% (n={pr['n']})")
    print(f"  Delta          : pass_rate={summary['delta']['pass_rate']}, time={summary['delta']['time_seconds']}s, tokens={summary['delta']['tokens']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
