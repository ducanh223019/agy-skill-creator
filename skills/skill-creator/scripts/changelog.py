#!/usr/bin/env python3
"""Update CHANGELOG.md (Keep a Changelog) and bump metadata.version in SKILL.md.

Usage:
    python changelog.py <skill-dir> --bump minor --type Added --message "Added 7D grading rubric"
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

_ROOT = str(Path(__file__).resolve().parent.parent)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from scripts.utils import (
    ensure_utf8_console,
    load_skill,
    read_text,
    update_frontmatter_version,
    write_text,
)

CHANGE_TYPES = ("Added", "Changed", "Fixed", "Removed", "Security")
SEMVER_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")


def bump_semver(version: str, bump: str) -> str:
    m = SEMVER_RE.match(version.strip())
    if not m:
        major, minor, patch = 0, 1, 0
    else:
        major, minor, patch = map(int, m.groups())
    if bump == "major":
        return f"{major + 1}.0.0"
    if bump == "minor":
        return f"{major}.{minor + 1}.0"
    if bump == "patch":
        return f"{major}.{minor}.{patch + 1}"
    raise ValueError(f"Unknown bump type: {bump}")


def record_change(
    skill_dir: Path,
    bump: str,
    change_type: str,
    message: str,
    entry_date: str | None = None,
) -> dict:
    skill_dir = skill_dir.resolve()
    data = load_skill(skill_dir)
    fm = data["frontmatter"]
    meta = fm.get("metadata") if isinstance(fm.get("metadata"), dict) else {}
    old_version = str(meta.get("version") or "0.1.0")
    new_version = bump_semver(old_version, bump)
    today = entry_date or date.today().isoformat()

    updated_skill = update_frontmatter_version(data["content"], new_version)
    write_text(skill_dir / "SKILL.md", updated_skill)

    changelog_path = skill_dir / "CHANGELOG.md"
    entry = f"## [{new_version}] - {today}\n\n### {change_type}\n- {message.strip()}\n"

    if changelog_path.exists():
        existing = read_text(changelog_path)
        m = re.search(r"(?m)^## \[", existing)
        if m:
            updated_cl = existing[: m.start()] + entry + "\n" + existing[m.start() :]
        else:
            updated_cl = existing.rstrip() + "\n\n" + entry
    else:
        header = (
            f"# Changelog — {data['name']}\n\n"
            "All notable changes to this skill are documented in this file.\n\n"
            "The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),\n"
            "and this skill adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).\n\n"
        )
        updated_cl = header + entry

    write_text(changelog_path, updated_cl)
    return {
        "skill_name": data["name"],
        "old_version": old_version,
        "new_version": new_version,
        "type": change_type,
        "message": message.strip(),
        "changelog": str(changelog_path),
    }


def main() -> int:
    ensure_utf8_console()
    parser = argparse.ArgumentParser(description="Bump skill version and prepend a CHANGELOG.md entry")
    parser.add_argument("skill_dir", type=Path, help="Path to skill directory")
    parser.add_argument("--bump", required=True, choices=["patch", "minor", "major"],
                        help="Semantic version component to bump")
    parser.add_argument("--type", required=True, choices=CHANGE_TYPES,
                        help="Keep a Changelog category")
    parser.add_argument("--message", required=True, help="Summary of the change")
    parser.add_argument("--json", action="store_true", help="Output JSON")
    args = parser.parse_args()

    try:
        result = record_change(args.skill_dir, args.bump, args.type, args.message)
    except (FileNotFoundError, ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(f"Updated {result['skill_name']}: {result['old_version']} -> {result['new_version']}")
        print(f"Recorded [{result['type']}] in {result['changelog']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
