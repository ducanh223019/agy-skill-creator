#!/usr/bin/env python3
"""Render assets/eval_review.html for human review of trigger eval queries.

Also provides --import-download to copy the newest eval_set*.json exported from
the browser in %USERPROFILE%\\Downloads into the skill workspace.

Usage:
    python generate_eval_review.py --eval-set trigger_evals.json --skill-path <dir> -o review.html
    python generate_eval_review.py --import-download --dest <workspace>\\trigger_evals.json
"""

from __future__ import annotations

import argparse
import html
import json
import shutil
import sys
import tempfile
import webbrowser
from pathlib import Path

_ROOT = str(Path(__file__).resolve().parent.parent)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from scripts.utils import (
    ensure_utf8_console,
    home_dir,
    parse_skill_md,
    read_json,
    read_text,
    skill_creator_root,
    write_text,
)


def render_eval_review(
    eval_set: list[dict],
    skill_name: str,
    description: str,
    template_path: Path | None = None,
) -> str:
    tpl_path = template_path or (skill_creator_root() / "assets" / "eval_review.html")
    template = read_text(tpl_path)
    # Prevent closing </script> inside JSON payload
    safe_json = json.dumps(eval_set, indent=2, ensure_ascii=False).replace("</", "<\\/")
    rendered = template.replace("__SKILL_NAME_PLACEHOLDER__", html.escape(skill_name))
    rendered = rendered.replace("__SKILL_DESCRIPTION_PLACEHOLDER__", html.escape(description))
    rendered = rendered.replace("__EVAL_DATA_PLACEHOLDER__", safe_json)
    return rendered


def import_latest_download(dest: Path, downloads_dir: Path | None = None) -> Path:
    dl = downloads_dir or (home_dir() / "Downloads")
    candidates = sorted(dl.glob("eval_set*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not candidates:
        raise FileNotFoundError(f"No eval_set*.json found in {dl}")
    newest = candidates[0]
    # Validate JSON before copying
    read_json(newest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(newest, dest)
    return newest


def main() -> int:
    ensure_utf8_console()
    parser = argparse.ArgumentParser(description="Generate trigger eval review HTML or import exported eval_set.json")
    parser.add_argument("--eval-set", type=Path, default=None, help="Path to trigger eval set JSON")
    parser.add_argument("--skill-path", type=Path, default=None, help="Path to skill directory")
    parser.add_argument("--skill-name", default=None, help="Override skill name")
    parser.add_argument("--description", default=None, help="Override skill description")
    parser.add_argument("-o", "--output", type=Path, default=None, help="Output HTML file path")
    parser.add_argument("--open", action="store_true", help="Open generated HTML in the default browser")
    parser.add_argument("--import-download", action="store_true",
                        help="Copy newest eval_set*.json from Downloads to --dest")
    parser.add_argument("--downloads-dir", type=Path, default=None, help="Override Downloads directory")
    parser.add_argument("--dest", type=Path, default=None, help="Destination path for --import-download")
    args = parser.parse_args()

    if args.import_download:
        if not args.dest:
            print("Error: --dest is required with --import-download", file=sys.stderr)
            return 1
        try:
            src = import_latest_download(args.dest, downloads_dir=args.downloads_dir)
        except (FileNotFoundError, json.JSONDecodeError) as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
        print(f"Imported {src} -> {args.dest}")
        return 0

    if not args.eval_set:
        print("Error: --eval-set is required unless --import-download is used", file=sys.stderr)
        return 1

    try:
        eval_set = read_json(args.eval_set)
        if not isinstance(eval_set, list):
            raise ValueError("eval_set JSON must be a list of query objects")
        name = args.skill_name or "skill"
        desc = args.description or ""
        if args.skill_path:
            p_name, p_desc, _ = parse_skill_md(args.skill_path)
            name = args.skill_name or p_name
            desc = args.description or p_desc
    except (FileNotFoundError, json.JSONDecodeError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    out_path = args.output or (Path(tempfile.gettempdir()) / f"eval_review_{name}.html")
    rendered = render_eval_review(eval_set, name, desc)
    write_text(out_path, rendered)
    print(f"Eval review page written to: {out_path}")

    if args.open:
        try:
            webbrowser.open(out_path.resolve().as_uri())
        except Exception:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
