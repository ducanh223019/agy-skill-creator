#!/usr/bin/env python3
"""Headless runner for with_skill vs baseline (without_skill / old_skill) evals.

Alternative to Antigravity's interactive `invoke_subagent` workflow when running
in CI or automated scripts. Executes both with_skill and baseline runs in
parallel via ThreadPoolExecutor, captures outputs/, timing.json, and
transcript.md into <iteration-dir>/eval-<id>-<slug>/<config>/run-<k>/.

Usage:
    python run_benchmark.py --skill-path <dir> --evals <evals.json> --iteration-dir <ws>/iteration-1
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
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
from scripts.utils import ensure_utf8_console, read_json, slugify, write_json, write_text


def _copy_outputs(src_workdir: Path, dest_outputs: Path) -> list[str]:
    dest_outputs.mkdir(parents=True, exist_ok=True)
    saved: list[str] = []
    # If backend wrote directly into workdir/outputs/, copy those files first.
    inner_outputs = src_workdir / "outputs"
    if inner_outputs.is_dir():
        for item in sorted(inner_outputs.rglob("*")):
            if item.is_file():
                rel = item.relative_to(inner_outputs)
                target = dest_outputs / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(item, target)
                saved.append(str(rel).replace("\\", "/"))
    # Also copy any new files produced at the root of workdir (excluding .agents/ and inputs/)
    for item in sorted(src_workdir.iterdir()):
        if item.name in (".agents", "outputs", "inputs"):
            continue
        if item.is_file():
            target = dest_outputs / item.name
            if not target.exists():
                shutil.copy2(item, target)
                saved.append(item.name)
    return saved


def _execute_one(
    backend: Backend,
    eval_item: dict,
    config_name: str,
    run_number: int,
    run_dir: Path,
    skill_dir: Path | None,
    model: str | None,
    timeout: int,
    evals_root: Path,
) -> dict[str, Any]:
    run_dir.mkdir(parents=True, exist_ok=True)
    outputs_dir = run_dir / "outputs"
    outputs_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix=f"skc-run-{config_name}-", ignore_cleanup_errors=True) as tmp:
        workdir = Path(tmp)
        # Copy any eval input files into workdir/inputs/
        input_files = eval_item.get("files") or []
        if input_files:
            in_dir = workdir / "inputs"
            in_dir.mkdir(parents=True, exist_ok=True)
            for fref in input_files:
                src = Path(fref)
                if not src.is_absolute():
                    src = evals_root / fref
                if src.exists():
                    shutil.copy2(src, in_dir / src.name)

        res = backend.run_task(
            prompt=eval_item["prompt"],
            workdir=workdir,
            skill_dir=skill_dir,
            model=model,
            timeout=timeout,
        )
        saved = _copy_outputs(workdir, outputs_dir)
        if not (outputs_dir / "response.md").exists() and res.text:
            write_text(outputs_dir / "response.md", res.text)
            if "response.md" not in saved:
                saved.append("response.md")

    duration_s = round(float(res.duration_seconds or 0.0), 3)
    timing = {
        "total_tokens": res.total_tokens,
        "input_tokens": res.usage.get("input_tokens") if res.usage else None,
        "output_tokens": res.usage.get("output_tokens") if res.usage else None,
        "duration_ms": int(round(duration_s * 1000)),
        "total_duration_seconds": duration_s,
        "tool_calls": res.tool_calls,
        "status": res.status,
        "error": res.error,
        "source": backend.name,
    }
    write_json(run_dir / "timing.json", timing)

    transcript = (
        f"# Run Transcript — {config_name} (run-{run_number})\n\n"
        f"## Eval Prompt\n\n{eval_item['prompt']}\n\n"
        f"## Metadata\n\n"
        f"- Backend: `{backend.name}`\n"
        f"- Status: `{res.status}`\n"
        f"- Duration: `{duration_s}s`\n"
        f"- Total Tokens: `{res.total_tokens}`\n"
        f"- Tool Calls: `{res.tool_calls}`\n"
        f"- Output Files: `{', '.join(saved) or 'none'}`\n\n"
        f"## Final Response\n\n{res.text or '(empty)'}\n"
    )
    write_text(run_dir / "transcript.md", transcript)

    return {
        "eval_id": eval_item["id"],
        "configuration": config_name,
        "run_number": run_number,
        "status": res.status,
        "duration_seconds": duration_s,
        "total_tokens": res.total_tokens,
        "outputs": saved,
        "run_dir": str(run_dir),
    }


def _eval_id_sort_key(eval_id: Any) -> tuple[int, Any]:
    if isinstance(eval_id, int) and not isinstance(eval_id, bool):
        return (0, eval_id)
    s = str(eval_id)
    if s.isdigit():
        return (0, int(s))
    return (1, s)


def run_benchmark(
    skill_path: Path,
    evals_path: Path,
    iteration_dir: Path,
    backend: Backend,
    baseline: str = "without_skill",
    old_skill_path: Path | None = None,
    runs: int = 1,
    model: str | None = None,
    timeout: int = 600,
    workers: int = 4,
) -> dict[str, Any]:
    skill_path = Path(skill_path).resolve()
    if not (skill_path / "SKILL.md").exists():
        raise FileNotFoundError(f"No SKILL.md found at {skill_path}")
    evals_data = read_json(evals_path)
    eval_items = evals_data["evals"] if isinstance(evals_data, dict) else evals_data
    if not isinstance(eval_items, list):
        raise ValueError("evals.json must contain a list or an object with an 'evals' list")
    evals_root = evals_path.resolve().parent
    iteration_dir = iteration_dir.resolve()
    iteration_dir.mkdir(parents=True, exist_ok=True)

    configs: list[tuple[str, Path | None]] = [("with_skill", skill_path)]
    if baseline == "old_skill":
        if not old_skill_path:
            raise ValueError("--old-skill-path is required when --baseline old_skill")
        old_resolved = Path(old_skill_path).resolve()
        if not (old_resolved / "SKILL.md").exists():
            raise FileNotFoundError(f"No SKILL.md found at --old-skill-path: {old_resolved}")
        configs.append(("old_skill", old_resolved))
    elif baseline == "without_skill":
        configs.append(("without_skill", None))

    jobs: list[tuple[dict, str, int, Path, Path | None]] = []
    for idx, item in enumerate(eval_items):
        eval_id = item.get("id", idx + 1)
        item = {**item, "id": eval_id}
        eval_name = slugify(str(item.get("name") or item.get("prompt", f"case-{eval_id}")[:40]), 36)
        edir = iteration_dir / f"eval-{eval_id}-{eval_name}"
        edir.mkdir(parents=True, exist_ok=True)
        meta_path = edir / "eval_metadata.json"
        if not meta_path.exists():
            write_json(meta_path, {
                "eval_id": eval_id,
                "eval_name": eval_name,
                "prompt": item.get("prompt", ""),
                "expected_output": item.get("expected_output", ""),
                "files": item.get("files", []),
                "assertions": item.get("assertions", []),
            })
        for cfg_name, cfg_skill in configs:
            for r_idx in range(1, runs + 1):
                run_dir = edir / cfg_name / f"run-{r_idx}"
                jobs.append((item, cfg_name, r_idx, run_dir, cfg_skill))

    completed: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        futs = {
            pool.submit(
                _execute_one, backend, item, cfg_name, r_idx, run_dir, cfg_skill, model, timeout, evals_root
            ): (item["id"], cfg_name, r_idx)
            for item, cfg_name, r_idx, run_dir, cfg_skill in jobs
        }
        for fut in as_completed(futs):
            completed.append(fut.result())

    completed.sort(key=lambda r: (_eval_id_sort_key(r["eval_id"]), r["configuration"], r["run_number"]))
    return {
        "iteration_dir": str(iteration_dir),
        "backend": backend.name,
        "runs_executed": len(completed),
        "results": completed,
    }


def main() -> int:
    ensure_utf8_console()
    parser = argparse.ArgumentParser(description="Execute with_skill vs baseline runs headlessly")
    parser.add_argument("--skill-path", type=Path, required=True, help="Path to the skill being tested")
    parser.add_argument("--evals", type=Path, required=True, help="Path to evals.json")
    parser.add_argument("--iteration-dir", type=Path, required=True, help="Target <workspace>/iteration-N directory")
    parser.add_argument("--baseline", default="without_skill", choices=["without_skill", "old_skill", "none"],
                        help="Baseline comparison mode (default: without_skill)")
    parser.add_argument("--old-skill-path", type=Path, default=None,
                        help="Snapshot path when --baseline old_skill")
    parser.add_argument("--runs", type=int, default=1, help="Runs per configuration per eval (default: 1)")
    parser.add_argument("--model", default=None, help="Model override")
    parser.add_argument("--timeout", type=int, default=600, help="Timeout per run in seconds")
    parser.add_argument("--workers", type=int, default=4, help="Parallel worker threads")
    add_backend_args(parser)
    args = parser.parse_args()

    try:
        backend = backend_from_args(args)
        summary = run_benchmark(
            skill_path=args.skill_path,
            evals_path=args.evals,
            iteration_dir=args.iteration_dir,
            backend=backend,
            baseline=args.baseline,
            old_skill_path=args.old_skill_path,
            runs=args.runs,
            model=args.model,
            timeout=args.timeout,
            workers=args.workers,
        )
    except (BackendUnavailableError, ValueError, FileNotFoundError, json.JSONDecodeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
