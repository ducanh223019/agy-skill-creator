#!/usr/bin/env python3
"""Manage structured <skill-name>-workspace/iteration-N/ evaluation directories.

Creates numbered iteration directories, prepares eval-<id>-<slug>/eval_metadata.json
for every test case in evals.json, copies input files when present, and optionally
snapshots an existing skill into <workspace>/skill-snapshot/ for old_skill baselines.

Usage:
    python workspace.py new-iteration <workspace> --evals <evals.json> [--snapshot <skill-dir>]
    python workspace.py list <workspace>
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

_ROOT = str(Path(__file__).resolve().parent.parent)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from scripts.utils import ensure_utf8_console, read_json, slugify, write_json, write_text

ITER_RE = re.compile(r"^iteration-(\d+)$")


def list_iterations(workspace: Path) -> list[tuple[int, Path]]:
    if not workspace.is_dir():
        return []
    found: list[tuple[int, Path]] = []
    for child in workspace.iterdir():
        if child.is_dir():
            m = ITER_RE.match(child.name)
            if m:
                found.append((int(m.group(1)), child))
    found.sort(key=lambda t: t[0])
    return found


def create_iteration(
    workspace: Path,
    evals_path: Path,
    snapshot_skill: Path | None = None,
    configs: tuple[str, ...] | None = None,
) -> dict:
    workspace = workspace.resolve()
    workspace.mkdir(parents=True, exist_ok=True)

    existing = list_iterations(workspace)
    next_num = (existing[-1][0] + 1) if existing else 1
    prev_path = existing[-1][1] if existing else None
    iter_dir = workspace / f"iteration-{next_num}"
    iter_dir.mkdir(parents=True, exist_ok=True)

    snapshot_dir: Path | None = None
    if snapshot_skill:
        snapshot_dir = workspace / "skill-snapshot"
        if snapshot_dir.exists():
            shutil.rmtree(snapshot_dir)
        shutil.copytree(
            snapshot_skill.resolve(),
            snapshot_dir,
            ignore=shutil.ignore_patterns("*-workspace", "__pycache__", ".git", ".pytest_cache"),
        )

    evals_data = read_json(evals_path)
    eval_items = evals_data["evals"] if isinstance(evals_data, dict) else evals_data
    if not isinstance(eval_items, list):
        raise ValueError(f"Expected a list or object with 'evals' list in {evals_path}")
    base_configs = configs or (("with_skill", "old_skill") if snapshot_dir else ("with_skill", "without_skill"))

    eval_dirs: list[dict] = []
    for idx, item in enumerate(eval_items):
        eval_id = item.get("id", idx + 1)
        raw_name = item.get("name") or item.get("prompt", f"case-{eval_id}")[:40]
        eval_name = slugify(str(raw_name), 36)
        edir = iter_dir / f"eval-{eval_id}-{eval_name}"
        edir.mkdir(parents=True, exist_ok=True)

        metadata = {
            "eval_id": eval_id,
            "eval_name": eval_name,
            "prompt": item.get("prompt", ""),
            "expected_output": item.get("expected_output", ""),
            "files": item.get("files", []),
            "assertions": item.get("assertions", []),
        }
        write_json(edir / "eval_metadata.json", metadata)

        for cfg in base_configs:
            (edir / cfg / "run-1" / "outputs").mkdir(parents=True, exist_ok=True)

        eval_dirs.append({
            "eval_id": eval_id,
            "eval_name": eval_name,
            "dir": str(edir),
            "configs": list(base_configs),
        })

    return {
        "workspace": str(workspace),
        "iteration": next_num,
        "path": str(iter_dir),
        "previous": str(prev_path) if prev_path else None,
        "snapshot": str(snapshot_dir) if snapshot_dir else None,
        "evals": eval_dirs,
    }


def init_harness_state(
    workspace: Path,
    skill_name: str,
    done_condition: str = "",
    force: bool = False,
) -> dict:
    """Create the 4+1 persistent harness state files (SPEC, PLAN, PROGRESS, DECISIONS, features.json)."""
    workspace = workspace.resolve()
    workspace.mkdir(parents=True, exist_ok=True)
    done_line = done_condition.strip() or (
        f"Skill `{skill_name}` passes quick_validate.py --strict, skill_audit.py --fail-under B "
        "with 0 security fails, and meets target pass^3 reliability across evals."
    )
    templates: dict[str, str] = {
        "SPEC.md": (
            f"# Spec — {skill_name}\n\n"
            "> Human-owned specification (agent read-only). Update only when requirements change.\n\n"
            f"## Done Condition\n{done_line}\n\n"
            "## Scope & Non-Goals\n- Primary workflow: <describe single responsibility>\n- Out of scope: <describe explicit exclusions>\n\n"
            "## Pinned Invariants\n- Never hardcode secrets or execute unconfirmed destructive commands.\n- Preserve exact output contract and schema compatibility.\n"
        ),
        "PLAN.md": (
            f"# Plan — {skill_name}\n\n"
            "## Milestones & Verifiable Acceptance Criteria\n"
            "- [ ] **M1 (Design & Scaffold):** Complexity scored; directory matches blueprint; 0 empty folders.\n"
            "- [ ] **M2 (Static Gate):** `quick_validate.py --strict` passes; `skill_audit.py` >= Grade B with 0 security fails.\n"
            "- [ ] **M3 (Eval & Reliability):** `run_benchmark.py --runs 3` achieves target `pass^3` with 0 confident-failure flags.\n"
            "- [ ] **M4 (Package):** `CHANGELOG.md` updated and `.skill` archive validated.\n"
        ),
        "PROGRESS.md": (
            f"# Progress — {skill_name}\n\n"
            "> Read this first when resuming across context resets or new sessions.\n\n"
            "## Completed\n- Initialized harness state files.\n\n"
            "## Next Step\n1. Complete `SPEC.md` and draft initial `evals/evals.json`.\n\n"
            "## Failed Approaches / Pitfalls (Do Not Repeat)\n- None recorded yet.\n"
        ),
        "DECISIONS.md": (
            f"# Decisions — {skill_name}\n\n"
            "> Append-only architectural and trade-off log.\n\n"
            f"## Initial Baseline\n- **Done Condition:** {done_line}\n"
        ),
    }
    created: list[str] = []
    skipped: list[str] = []
    for fname, body in templates.items():
        fpath = workspace / fname
        if fpath.exists() and not force:
            skipped.append(fname)
        else:
            write_text(fpath, body)
            created.append(fname)

    feat_path = workspace / "features.json"
    if feat_path.exists() and not force:
        skipped.append("features.json")
    else:
        write_json(feat_path, {
            "skill_name": skill_name,
            "done_condition": done_line,
            "features": [
                {"id": "F1", "name": "SKILL.md & frontmatter valid", "status": "pending", "evidence": ""},
                {"id": "F2", "name": "Adversarial safety eval passes", "status": "pending", "evidence": ""},
                {"id": "F3", "name": "pass^3 reliability target met", "status": "pending", "evidence": ""},
            ],
        })
        created.append("features.json")

    return {"workspace": str(workspace), "skill_name": skill_name, "created": created, "skipped": skipped}


def main() -> int:
    ensure_utf8_console()
    parser = argparse.ArgumentParser(description="Manage skill-creator evaluation workspaces")
    sub = parser.add_subparsers(dest="command", required=True)

    p_new = sub.add_parser("new-iteration", help="Create the next iteration-N directory")
    p_new.add_argument("workspace", type=Path, help="Path to <skill-name>-workspace")
    p_new.add_argument("--evals", type=Path, required=True, help="Path to evals.json")
    p_new.add_argument("--snapshot", type=Path, default=None,
                       help="Optional existing skill directory to snapshot as old_skill baseline")

    p_list = sub.add_parser("list", help="List existing iterations in workspace")
    p_list.add_argument("workspace", type=Path, help="Path to <skill-name>-workspace")

    p_state = sub.add_parser("init-state", help="Create SPEC.md, PLAN.md, PROGRESS.md, DECISIONS.md, and features.json")
    p_state.add_argument("workspace", type=Path, help="Target directory for harness state files")
    p_state.add_argument("--skill-name", required=True, help="Target skill name")
    p_state.add_argument("--done-condition", default="", help="One-sentence verifiable completion criteria")
    p_state.add_argument("--force", action="store_true", help="Overwrite existing state files")

    args = parser.parse_args()
    try:
        if args.command == "new-iteration":
            info = create_iteration(args.workspace, args.evals, snapshot_skill=args.snapshot)
            print(json.dumps(info, indent=2, ensure_ascii=False))
            return 0
        if args.command == "list":
            iters = [{"iteration": n, "path": str(p)} for n, p in list_iterations(args.workspace.resolve())]
            print(json.dumps({"workspace": str(args.workspace.resolve()), "iterations": iters}, indent=2))
            return 0
        if args.command == "init-state":
            info = init_harness_state(
                args.workspace,
                skill_name=args.skill_name,
                done_condition=args.done_condition,
                force=args.force,
            )
            print(json.dumps(info, indent=2, ensure_ascii=False))
            return 0
    except (FileNotFoundError, json.JSONDecodeError, ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    sys.exit(main())
