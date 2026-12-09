#!/usr/bin/env python3
"""Calculate Complexity Score and recommend skill folder structure.

Scoring (adapted from Skill Creator Ultra):
  +1 per workflow step
  +1 per constraint/rule
  +3 if executable scripts / shell commands are needed
  +2 per conditional branch (if/else)
  +5 if sensitive / production / destructive operations exist
  +2 if multiple templates or reference files are needed

Tiers:
   1-5  -> simple        (SKILL.md only)
   6-12 -> medium        (SKILL.md + examples/)
  13-20 -> complex       (SKILL.md + references/ + examples/)
  21+   -> very_complex  (SKILL.md + references/ + examples/ + scripts/)

Usage:
    python complexity_score.py --steps 4 --rules 3 --branches 1 --scripts
    python complexity_score.py --from-json interview.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_ROOT = str(Path(__file__).resolve().parent.parent)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from scripts.utils import ensure_utf8_console, read_json


def compute_complexity(
    steps: int = 0,
    rules: int = 0,
    branches: int = 0,
    scripts: bool = False,
    sensitive: bool = False,
    templates: bool = False,
) -> dict:
    breakdown = {
        "steps": max(0, int(steps)) * 1,
        "rules": max(0, int(rules)) * 1,
        "branches": max(0, int(branches)) * 2,
        "scripts": 3 if scripts else 0,
        "sensitive": 5 if sensitive else 0,
        "templates": 2 if templates else 0,
    }
    score = sum(breakdown.values())
    if score <= 5:
        tier = "simple"
        label = "Simple (Đơn giản)"
        structure = ["SKILL.md", "CHANGELOG.md"]
        recommended_blueprint = "basic"
    elif score <= 12:
        tier = "medium"
        label = "Medium (Trung bình)"
        structure = ["SKILL.md", "CHANGELOG.md", "examples/", "evals/evals.json"]
        recommended_blueprint = "script" if scripts else "basic"
    elif score <= 20:
        tier = "complex"
        label = "Complex (Phức tạp)"
        structure = ["SKILL.md", "CHANGELOG.md", "references/", "examples/", "evals/evals.json"]
        if scripts:
            structure.append("scripts/")
        recommended_blueprint = "safety-first" if sensitive else ("context-aware" if branches >= 2 else "multi-resource")
    else:
        tier = "very_complex"
        label = "Very Complex (Rất phức tạp)"
        structure = ["SKILL.md", "CHANGELOG.md", "references/", "examples/", "scripts/", "evals/evals.json"]
        recommended_blueprint = "safety-first" if sensitive else ("pipeline" if steps >= 5 else "script")

    if sensitive and recommended_blueprint not in ("safety-first",):
        recommended_blueprint = "safety-first"
    elif scripts and recommended_blueprint == "basic":
        recommended_blueprint = "script"

    return {
        "score": score,
        "tier": tier,
        "label": label,
        "structure": structure,
        "recommended_blueprint": recommended_blueprint,
        "recommend_eval": score > 5,
        "breakdown": breakdown,
    }


def main() -> int:
    ensure_utf8_console()
    parser = argparse.ArgumentParser(description="Compute Skill Complexity Score and recommended layout")
    parser.add_argument("--steps", type=int, default=0, help="Number of workflow steps (+1 each)")
    parser.add_argument("--rules", type=int, default=0, help="Number of rules/constraints (+1 each)")
    parser.add_argument("--branches", type=int, default=0, help="Number of conditional branches (+2 each)")
    parser.add_argument("--scripts", action="store_true", help="Needs executable scripts/commands (+3)")
    parser.add_argument("--sensitive", action="store_true", help="Production/sensitive operations (+5)")
    parser.add_argument("--templates", action="store_true", help="Needs multiple templates/resources (+2)")
    parser.add_argument("--from-json", type=Path, default=None,
                        help="Read factors from an interview JSON file")
    parser.add_argument("--text", action="store_true", help="Human-readable text instead of JSON")
    args = parser.parse_args()

    try:
        if args.from_json:
            data = read_json(args.from_json)
            if not isinstance(data, dict):
                raise ValueError(f"Expected JSON object in {args.from_json}")
            steps = len(data["steps"]) if isinstance(data.get("steps"), list) else int(data.get("steps", 0))
            rules = len(data["rules"]) if isinstance(data.get("rules"), list) else int(data.get("rules", 0))
            branches = len(data["branches"]) if isinstance(data.get("branches"), list) else int(data.get("branches", 0))
            result = compute_complexity(
                steps=steps,
                rules=rules,
                branches=branches,
                scripts=bool(data.get("scripts", False)),
                sensitive=bool(data.get("sensitive", False)),
                templates=bool(data.get("templates", False)),
            )
        else:
            result = compute_complexity(
                steps=args.steps,
                rules=args.rules,
                branches=args.branches,
                scripts=args.scripts,
                sensitive=args.sensitive,
                templates=args.templates,
            )
    except (FileNotFoundError, json.JSONDecodeError, ValueError, TypeError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if args.text:
        print(f"Complexity Score : {result['score']} ({result['label']})")
        print(f"Tier             : {result['tier']}")
        print(f"Blueprint        : {result['recommended_blueprint']}")
        print(f"Structure        : {', '.join(result['structure'])}")
        print(f"Quantitative Eval: {'Recommended' if result['recommend_eval'] else 'Optional'}")
    else:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
