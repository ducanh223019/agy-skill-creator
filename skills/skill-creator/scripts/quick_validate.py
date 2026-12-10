#!/usr/bin/env python3
"""Fast structural validator for Antigravity skills.

Checks frontmatter syntax, naming conventions, description length, Antigravity
size limits (<500 lines / <24,000 bytes preloaded body ceiling), negative
trigger / legacy path hints, and broken local links.

Usage:
    python quick_validate.py <skill-dir> [--json] [--strict]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

_ROOT = str(Path(__file__).resolve().parent.parent)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from scripts.utils import (
    MAX_BODY_BYTES,
    MAX_COMPATIBILITY_LEN,
    MAX_DESCRIPTION_LEN,
    MAX_NAME_LEN,
    RECOMMENDED_MAX_LINES,
    RECOMMENDED_MAX_WORDS,
    RESERVED_SKILL_NAME_TERMS,
    SKILL_NAME_RE,
    ensure_utf8_console,
    load_skill,
)

ALLOWED_FRONTMATTER_KEYS = {
    "name",
    "description",
    "license",
    "compatibility",
    "metadata",
    "allowed-tools",
}

LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")


def _iter_frontmatter_strings(value: object, prefix: str = "") -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    if isinstance(value, str):
        out.append((prefix, value))
    elif isinstance(value, dict):
        for k, v in value.items():
            key_path = f"{prefix}.{k}" if prefix else str(k)
            out.extend(_iter_frontmatter_strings(v, key_path))
    elif isinstance(value, list):
        for idx, item in enumerate(value):
            out.extend(_iter_frontmatter_strings(item, f"{prefix}[{idx}]"))
    return out


def validate_skill(skill_path: Path | str) -> tuple[bool, list[str], list[str]]:
    """Validate a skill directory.

    Returns ``(ok, errors, warnings)``.
    """
    skill_dir = Path(skill_path).resolve()
    errors: list[str] = []
    warnings: list[str] = []

    if not skill_dir.is_dir():
        return False, [f"Skill directory does not exist: {skill_dir}"], []

    entry_names = [p.name for p in skill_dir.iterdir()]
    if "SKILL.md" not in entry_names:
        case_hits = [n for n in entry_names if n.lower() == "skill.md"]
        if case_hits:
            return False, [
                f"Skill file must be named exact case-sensitive 'SKILL.md' (found '{case_hits[0]}')"
            ], []
        return False, [f"Missing required file: {skill_dir / 'SKILL.md'}"], []

    if any(n.lower() == "readme.md" for n in entry_names):
        warnings.append(
            "Found README.md inside skill folder; keep human README.md at repository root and use SKILL.md or references/ inside the skill"
        )

    try:
        data = load_skill(skill_dir)
    except ValueError as exc:
        return False, [str(exc)], []

    fm = data["frontmatter"]
    body = data["body"]
    content = data["content"]

    unknown = sorted(set(fm.keys()) - ALLOWED_FRONTMATTER_KEYS)
    if unknown:
        warnings.append(
            f"Non-standard frontmatter keys: {', '.join(unknown)} "
            f"(standard: {', '.join(sorted(ALLOWED_FRONTMATTER_KEYS))})"
        )

    name = str(fm.get("name") or "").strip()
    if name:
        if len(name) > MAX_NAME_LEN:
            errors.append(f"name '{name}' exceeds {MAX_NAME_LEN} chars ({len(name)})")
        if not SKILL_NAME_RE.match(name):
            errors.append(
                f"name '{name}' must be lowercase hyphen-case (a-z, 0-9, single hyphens)"
            )
        if any(term in name.lower() for term in RESERVED_SKILL_NAME_TERMS):
            errors.append(
                f"name '{name}' uses reserved term ('claude' or 'anthropic')"
            )
        if name != skill_dir.name:
            warnings.append(
                f"Frontmatter name '{name}' differs from folder name '{skill_dir.name}'"
            )
    else:
        warnings.append("Frontmatter 'name' omitted (Antigravity defaults to folder name)")

    desc = str(fm.get("description") or "").strip()
    if not desc:
        errors.append("Missing required frontmatter field: 'description'")
    else:
        if len(desc) > MAX_DESCRIPTION_LEN:
            errors.append(
                f"description exceeds {MAX_DESCRIPTION_LEN} chars ({len(desc)} chars)"
            )
        if "<" in desc or ">" in desc:
            errors.append("description contains angle brackets (< or >), which break XML prompts")
        if len(desc) < 30:
            warnings.append(f"description is very short ({len(desc)} chars); may under-trigger")

    for fm_key, fm_val in _iter_frontmatter_strings(fm):
        if fm_key == "description":
            continue
        if "<" in fm_val or ">" in fm_val:
            errors.append(
                f"frontmatter '{fm_key}' contains angle brackets (< or >), which risk prompt injection"
            )

    compat = str(fm.get("compatibility") or "").strip()
    if compat and len(compat) > MAX_COMPATIBILITY_LEN:
        errors.append(
            f"compatibility exceeds {MAX_COMPATIBILITY_LEN} chars ({len(compat)} chars)"
        )

    body_lines = body.splitlines()
    body_bytes = len(body.encode("utf-8"))
    body_words = len(body.split())
    if len(body_lines) > RECOMMENDED_MAX_LINES:
        warnings.append(
            f"SKILL.md body has {len(body_lines)} lines (recommended < {RECOMMENDED_MAX_LINES}); "
            "move details into references/"
        )
    if body_words > RECOMMENDED_MAX_WORDS:
        warnings.append(
            f"SKILL.md body has {body_words} words (recommended < {RECOMMENDED_MAX_WORDS}); "
            "offload detail into references/"
        )
    if body_bytes > MAX_BODY_BYTES:
        errors.append(
            f"SKILL.md body is {body_bytes:,} bytes, exceeding Antigravity's {MAX_BODY_BYTES:,}-byte "
            "preloaded body ceiling"
        )
    elif body_bytes > int(MAX_BODY_BYTES * 0.85):
        warnings.append(
            f"SKILL.md body is {body_bytes:,} bytes (near the {MAX_BODY_BYTES:,}-byte preloaded limit)"
        )

    if ".claude/commands/" in content:
        errors.append(
            "Found legacy '.claude/commands/' path in SKILL.md; use '.agents/skills/<name>/SKILL.md'"
        )

    # Check relative links point to real files inside the skill directory
    # Strip fenced code blocks first to avoid false positives on example snippets
    stripped = re.sub(r"```[\s\S]*?```", "", body)
    for match in LINK_RE.finditer(stripped):
        target = match.group(1).strip()
        if not target or target.startswith(("http://", "https://", "mailto:", "#", "file://")):
            continue
        target_path = target.split("#", 1)[0]
        if not target_path or "<" in target_path or ">" in target_path:
            continue
        resolved = (skill_dir / target_path).resolve()
        if not resolved.exists():
            warnings.append(f"Broken relative link in SKILL.md: {target}")
        else:
            rel_parts = Path(target_path).parts
            if rel_parts and rel_parts[0] == "references" and len(rel_parts) > 3:
                warnings.append(
                    f"Deeply nested reference link ({target_path}); keep references one level deep for reliable discovery"
                )

    # Validate JSON files inside evals/ if present
    evals_dir = skill_dir / "evals"
    if evals_dir.is_dir():
        for jf in sorted(evals_dir.glob("*.json")):
            try:
                json.loads(jf.read_text(encoding="utf-8-sig"))
            except json.JSONDecodeError as exc:
                errors.append(f"Invalid JSON in {jf.relative_to(skill_dir)}: {exc}")

    return len(errors) == 0, errors, warnings


def main() -> int:
    ensure_utf8_console()
    parser = argparse.ArgumentParser(description="Validate an Antigravity skill directory")
    parser.add_argument("skill_dir", type=Path, help="Path to skill directory")
    parser.add_argument("--json", action="store_true", help="Output JSON")
    parser.add_argument("--strict", action="store_true", help="Treat warnings as errors")
    args = parser.parse_args()

    ok, errors, warnings = validate_skill(args.skill_dir)
    if args.strict and warnings:
        ok = False

    if args.json:
        print(json.dumps({
            "valid": ok,
            "skill_dir": str(args.skill_dir.resolve()),
            "errors": errors,
            "warnings": warnings,
        }, indent=2, ensure_ascii=False))
    else:
        if ok:
            print(f"OK: {args.skill_dir} passed validation ({len(warnings)} warning(s))")
        else:
            print(f"FAIL: {args.skill_dir} failed validation ({len(errors)} error(s), {len(warnings)} warning(s))")
        for e in errors:
            print(f"  [ERROR] {e}")
        for w in warnings:
            print(f"  [WARN]  {w}")

    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
