#!/usr/bin/env python3
"""Package an Antigravity skill folder into a distributable .skill archive.

Runs quick_validate first, then zips `<skill-dir>` into `<output-dir>/<name>.skill`
using POSIX forward-slash entry paths so the archive unpacks cleanly on Windows,
macOS, and Linux.

Usage:
    python package_skill.py <skill-dir> [--output-dir dist] [--skip-validate]
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import sys
import zipfile
from pathlib import Path

_ROOT = str(Path(__file__).resolve().parent.parent)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from scripts.quick_validate import validate_skill
from scripts.utils import ensure_utf8_console, load_skill

EXCLUDE_DIRS = {"__pycache__", ".git", ".pytest_cache", "node_modules", "dist", "tests", "docs", ".venv", "venv"}
EXCLUDE_GLOBS = ("*.pyc", "*.pyo", "*.skill", ".gitignore", ".DS_Store", "Thumbs.db")


def should_exclude(rel_path: Path) -> bool:
    for part in rel_path.parts:
        if part in EXCLUDE_DIRS or part.endswith("-workspace"):
            return True
    name = rel_path.name
    return any(fnmatch.fnmatch(name, pat) for pat in EXCLUDE_GLOBS)


def package_skill(
    skill_path: Path | str,
    output_dir: Path | str | None = None,
    skip_validate: bool = False,
) -> dict:
    skill_dir = Path(skill_path).resolve()
    if not skill_dir.is_dir():
        raise FileNotFoundError(f"Skill directory not found: {skill_dir}")
    if not (skill_dir / "SKILL.md").exists():
        raise FileNotFoundError(f"SKILL.md not found in {skill_dir}")

    if not skip_validate:
        ok, errors, warnings = validate_skill(skill_dir)
        if not ok:
            raise ValueError("Skill failed validation:\n  - " + "\n  - ".join(errors))
    else:
        warnings = []

    meta = load_skill(skill_dir)
    archive_name = f"{meta['name']}.skill"
    out_root = Path(output_dir).resolve() if output_dir else Path.cwd().resolve()
    out_root.mkdir(parents=True, exist_ok=True)
    archive_path = out_root / archive_name

    archived_files: list[str] = []
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for file_path in sorted(skill_dir.rglob("*")):
            if not file_path.is_file():
                continue
            rel = file_path.relative_to(skill_dir)
            if should_exclude(rel):
                continue
            arcname = f"{meta['name']}/{rel.as_posix()}"
            zf.write(file_path, arcname)
            archived_files.append(arcname)

    return {
        "skill_name": meta["name"],
        "archive": str(archive_path),
        "size_bytes": archive_path.stat().st_size,
        "file_count": len(archived_files),
        "files": archived_files,
        "warnings": warnings,
    }


def main() -> int:
    ensure_utf8_console()
    parser = argparse.ArgumentParser(description="Validate and package an Antigravity skill into a .skill zip archive")
    parser.add_argument("skill_dir", type=Path, help="Path to skill directory")
    parser.add_argument("--output-dir", "-o", type=Path, default=None,
                        help="Destination directory for <name>.skill (default: current directory)")
    parser.add_argument("--skip-validate", action="store_true", help="Skip quick_validate check")
    parser.add_argument("--json", action="store_true", help="Output JSON summary")
    args = parser.parse_args()

    try:
        info = package_skill(args.skill_dir, args.output_dir, skip_validate=args.skip_validate)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(info, indent=2, ensure_ascii=False))
    else:
        print(f"Packaged '{info['skill_name']}' -> {info['archive']}")
        print(f"  Files : {info['file_count']} | Size: {info['size_bytes']:,} bytes")
        for w in info["warnings"]:
            print(f"  [WARN] {w}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
