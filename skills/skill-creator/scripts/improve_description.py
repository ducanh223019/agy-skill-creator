#!/usr/bin/env python3
"""Propose an improved Antigravity skill description from trigger eval results.

Uses the auto-detected backend (`agy` CLI or `google-genai` API) to rewrite the
skill's YAML description to maximize trigger accuracy on held-out queries while
respecting Antigravity's 1,024-character limit and shared 20k-token budget.

Usage:
    python improve_description.py --eval-results results.json --skill-path <skill-dir>
"""

from __future__ import annotations

import argparse
import json
import re
import sys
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
from scripts.utils import MAX_DESCRIPTION_LEN, ensure_utf8_console, parse_skill_md, read_json, write_json


def _extract_description(raw_text: str) -> str:
    match = re.search(r"<new_description>([\s\S]*?)</new_description>", raw_text)
    desc = match.group(1) if match else raw_text
    desc = " ".join(desc.strip().split())
    if len(desc) >= 2 and desc[0] == desc[-1] and desc[0] in "\"'":
        desc = desc[1:-1].strip()
    return desc


def improve_description(
    skill_name: str,
    skill_content: str,
    current_description: str,
    eval_results: dict[str, Any],
    history: list[dict[str, Any]],
    backend: Backend,
    model: str | None = None,
    test_results: dict[str, Any] | None = None,
    log_dir: Path | None = None,
    iteration: int | None = None,
    timeout: int = 300,
) -> str:
    """Ask the configured backend for an improved triggering description."""
    failed_triggers = [r for r in eval_results["results"] if r["should_trigger"] and not r["pass"]]
    false_triggers = [r for r in eval_results["results"] if not r["should_trigger"] and not r["pass"]]

    train_score = f"{eval_results['summary']['passed']}/{eval_results['summary']['total']}"
    if test_results:
        test_score = f"{test_results['summary']['passed']}/{test_results['summary']['total']}"
        scores_summary = f"Train: {train_score}, Test: {test_score}"
    else:
        scores_summary = f"Train: {train_score}"

    prompt = (
        f'You are optimizing a skill description for a Google Antigravity skill called "{skill_name}". '
        "In Antigravity, skills live in `.agents/skills/<name>/SKILL.md` and use progressive disclosure: "
        "on every turn the agent sees only each skill's name and description inside its shared 20,000-token "
        "customization budget, and activates the skill only when the description clearly matches the user's intent.\n\n"
        "Your goal is to write a description that triggers reliably on relevant queries (including informal, "
        "implicit, or bilingual phrasings) while NOT triggering on near-miss or out-of-scope queries.\n\n"
        f"Here is the current description:\n<current_description>\n\"{current_description}\"\n</current_description>\n\n"
        f"Current scores ({scores_summary}):\n<scores_summary>\n"
    )

    if failed_triggers:
        prompt += "FAILED TO TRIGGER (should have triggered but didn't):\n"
        for r in failed_triggers:
            prompt += f'  - "{r["query"]}" (triggered {r["triggers"]}/{r["runs"]}, rate={r["trigger_rate"]:.2f})\n'
        prompt += "\n"

    if false_triggers:
        prompt += "FALSE TRIGGERS (triggered but shouldn't have):\n"
        for r in false_triggers:
            prompt += f'  - "{r["query"]}" (triggered {r["triggers"]}/{r["runs"]}, rate={r["trigger_rate"]:.2f})\n'
        prompt += "\n"

    if history:
        prompt += "PREVIOUS ATTEMPTS (do NOT repeat these — try a structurally different phrasing):\n\n"
        for h in history:
            train_s = f"{h.get('train_passed', h.get('passed', 0))}/{h.get('train_total', h.get('total', 0))}"
            prompt += f"<attempt train={train_s}>\n"
            prompt += f'Description: "{h["description"]}"\n'
            for r in h.get("results", []):
                status = "PASS" if r["pass"] else "FAIL"
                prompt += f'  [{status}] "{r["query"][:80]}" ({r["triggers"]}/{r["runs"]})\n'
            prompt += "</attempt>\n\n"

    prompt += (
        "</scores_summary>\n\n"
        f"Skill content (for context on what the skill actually does):\n<skill_content>\n{skill_content[:12000]}\n</skill_content>\n\n"
        "Guidelines for the improved description:\n"
        "1. Follow the formula: [What the skill produces] + [When to use it: formal/casual phrases & file types] + [Key capabilities] + [Negative trigger].\n"
        "2. Generalize from the failures to broader user intents and domain cues — NEVER list the literal test queries.\n"
        "3. Keep it concise (ideally <= 640 chars to protect the shared 20k budget, strictly <= 1,024 chars hard limit) and avoid chaining >2 'and'/'và' clauses.\n"
        "4. Include a brief negative trigger sentence at the end ('Don't use for ...') to block near-miss false triggers.\n"
        "5. Never include angle brackets (< or >) or reserved terms ('claude', 'anthropic') inside the description text.\n\n"
        "Respond with ONLY the new description wrapped in <new_description>...</new_description> tags."
    )

    res = backend.complete(prompt, model=model, timeout=timeout)
    description = _extract_description(res.text)

    transcript: dict[str, Any] = {
        "iteration": iteration,
        "backend": backend.name,
        "prompt": prompt,
        "response": res.text,
        "parsed_description": description,
        "char_count": len(description),
        "over_limit": len(description) > MAX_DESCRIPTION_LEN,
    }

    if len(description) > MAX_DESCRIPTION_LEN:
        shorten_prompt = (
            f"The following Antigravity skill description is {len(description)} characters, "
            f"which exceeds the {MAX_DESCRIPTION_LEN}-character hard limit:\n\n"
            f'"{description}"\n\n'
            f"Rewrite it to be under {MAX_DESCRIPTION_LEN - 64} characters while keeping the core capabilities, "
            "key positive triggers, and a brief negative trigger ('Don't use for...'). "
            "Respond with ONLY the rewritten description inside <new_description>...</new_description> tags."
        )
        short_res = backend.complete(shorten_prompt, model=model, timeout=timeout)
        shortened = _extract_description(short_res.text)
        transcript["rewrite_prompt"] = shorten_prompt
        transcript["rewrite_response"] = short_res.text
        transcript["rewrite_description"] = shortened
        transcript["rewrite_char_count"] = len(shortened)
        description = shortened[:MAX_DESCRIPTION_LEN].rstrip()

    # Strip any stray angle brackets so quick_validate passes
    description = description.replace("<", "").replace(">", "").strip()
    transcript["final_description"] = description

    if log_dir:
        log_dir.mkdir(parents=True, exist_ok=True)
        write_json(log_dir / f"improve_iter_{iteration or 'manual'}.json", transcript)

    return description


def main() -> int:
    ensure_utf8_console()
    parser = argparse.ArgumentParser(description="Improve an Antigravity skill description from eval results")
    parser.add_argument("--eval-results", type=Path, required=True, help="Path to run_eval.py JSON output")
    parser.add_argument("--skill-path", type=Path, required=True, help="Path to skill directory")
    parser.add_argument("--history", type=Path, default=None, help="Optional path to previous attempts JSON")
    parser.add_argument("--model", default=None, help="Model override")
    parser.add_argument("--log-dir", type=Path, default=None, help="Optional directory to save prompt/response logs")
    parser.add_argument("--verbose", action="store_true", help="Print diagnostics to stderr")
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
        eval_results = read_json(args.eval_results)
        history = read_json(args.history) if args.history else []
        if not isinstance(history, list):
            raise ValueError("history JSON must be a list")
        name, _, content = parse_skill_md(skill_path)
        current_desc = eval_results["description"]
    except (FileNotFoundError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if args.verbose:
        print(f"Backend : {backend.name}", file=sys.stderr)
        print(f"Current : {current_desc}", file=sys.stderr)
        print(f"Score   : {eval_results['summary']['passed']}/{eval_results['summary']['total']}", file=sys.stderr)

    try:
        new_desc = improve_description(
            skill_name=name,
            skill_content=content,
            current_description=current_desc,
            eval_results=eval_results,
            history=history,
            backend=backend,
            model=args.model,
            log_dir=args.log_dir,
        )
    except (RuntimeError, ValueError, KeyError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if args.verbose:
        print(f"Improved ({len(new_desc)} chars): {new_desc}", file=sys.stderr)

    output = {
        "description": new_desc,
        "char_count": len(new_desc),
        "backend": backend.name,
        "history": history + [{
            "description": current_desc,
            "passed": eval_results["summary"]["passed"],
            "failed": eval_results["summary"]["failed"],
            "total": eval_results["summary"]["total"],
            "results": eval_results["results"],
        }],
    }
    print(json.dumps(output, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
