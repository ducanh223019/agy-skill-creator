#!/usr/bin/env python3
"""Export an Antigravity skill to multiple AI coding platforms.

Supported platforms:
  antigravity -> <out>/antigravity/.agents/skills/<name>/
  claude      -> <out>/claude/.claude/skills/<name>/
  cursor      -> <out>/cursor/.cursor/rules/<name>.mdc
  windsurf    -> <out>/windsurf/.windsurf/rules/<name>.md
  cline       -> <out>/cline/.clinerules/<name>.md
  copilot     -> <out>/copilot/.github/instructions/<name>.instructions.md
  codex       -> <out>/codex/.agents/skills/<name>/ (+ AGENTS.snippet.md)
  gemini-cli  -> <out>/gemini-cli/.gemini/skills/<name>/
  all         -> exports all platforms above

Adapted from Skill Creator Ultra v1.1.0 (MIT) for Antigravity on Windows.

Usage:
    python skill_export.py <skill-dir> --platform cursor --output ./exports
    python skill_export.py <skill-dir> --platform all --output ./exports
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

_ROOT = str(Path(__file__).resolve().parent.parent)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from scripts.utils import ensure_utf8_console, load_skill, read_text, write_text

PLATFORMS = (
    "antigravity",
    "claude",
    "cursor",
    "windsurf",
    "cline",
    "copilot",
    "codex",
    "gemini-cli",
)

IGNORE_DIRS = {"__pycache__", ".git", ".pytest_cache", "node_modules", "dist"}


def _copy_skill_bundle(src_dir: Path, dest_dir: Path) -> list[str]:
    if dest_dir.exists():
        shutil.rmtree(dest_dir)

    def _ignore(directory: str, names: list[str]) -> set[str]:
        ignored = set()
        for n in names:
            if n in IGNORE_DIRS or n.endswith(("-workspace", ".pyc", ".skill")):
                ignored.add(n)
        return ignored

    shutil.copytree(src_dir, dest_dir, ignore=_ignore)
    return sorted(str(p.relative_to(dest_dir)).replace("\\", "/") for p in dest_dir.rglob("*") if p.is_file())


def _inline_references(skill_dir: Path, max_chars: int = 8000) -> str:
    """Collect concise reference/example snippets for single-file platforms."""
    chunks: list[str] = []
    used = 0
    for folder in ("references", "examples"):
        if used >= max_chars:
            break
        d = skill_dir / folder
        if not d.is_dir():
            continue
        md_files = sorted(
            d.rglob("*.md"),
            key=lambda p: str(p.relative_to(skill_dir)).replace("\\", "/"),
        )
        for md in md_files:
            text = read_text(md).strip()
            if not text:
                continue
            snippet = text[:2000]
            if used + len(snippet) > max_chars:
                break
            rel = str(md.relative_to(skill_dir)).replace("\\", "/")
            chunks.append(f"### Inlined from `{rel}`\n\n{snippet}")
            used += len(snippet)
    return ("\n\n---\n\n## Bundled References (Inlined)\n\n" + "\n\n".join(chunks)) if chunks else ""


def export_platform(skill_dir: Path, platform: str, output_root: Path) -> dict:
    skill_dir = skill_dir.resolve()
    data = load_skill(skill_dir)
    name = data["name"]
    desc = " ".join(data["description"].split())
    body = data["body"].strip()
    inlined = _inline_references(skill_dir)
    plat_root = output_root / platform

    if platform == "antigravity":
        dest = plat_root / ".agents" / "skills" / name
        files = _copy_skill_bundle(skill_dir, dest)
        return {"platform": platform, "target": str(dest), "files": files}

    if platform == "claude":
        dest = plat_root / ".claude" / "skills" / name
        files = _copy_skill_bundle(skill_dir, dest)
        return {"platform": platform, "target": str(dest), "files": files}

    if platform == "gemini-cli":
        dest = plat_root / ".gemini" / "skills" / name
        files = _copy_skill_bundle(skill_dir, dest)
        return {"platform": platform, "target": str(dest), "files": files}

    if platform == "codex":
        dest = plat_root / ".agents" / "skills" / name
        files = _copy_skill_bundle(skill_dir, dest)
        snippet_path = plat_root / "AGENTS.snippet.md"
        write_text(
            snippet_path,
            f"## Skill: {name}\n\n{desc}\n\nRead `.agents/skills/{name}/SKILL.md` when this task applies.\n",
        )
        return {"platform": platform, "target": str(dest), "files": files + ["AGENTS.snippet.md"]}

    if platform == "cursor":
        dest = plat_root / ".cursor" / "rules" / f"{name}.mdc"
        content = (
            f"---\n"
            f'description: "{desc.replace(chr(34), chr(39))}"\n'
            f'globs: ""\n'
            f"alwaysApply: false\n"
            f"---\n\n"
            f"{body}{inlined}\n"
        )
        write_text(dest, content)
        return {"platform": platform, "target": str(dest), "files": [dest.name]}

    if platform == "windsurf":
        dest = plat_root / ".windsurf" / "rules" / f"{name}.md"
        content = (
            f"---\n"
            f"trigger: model_decision\n"
            f'description: "{desc.replace(chr(34), chr(39))}"\n'
            f"---\n\n"
            f"{body}{inlined}\n"
        )
        write_text(dest, content)
        return {"platform": platform, "target": str(dest), "files": [dest.name]}

    if platform == "cline":
        dest = plat_root / ".clinerules" / f"{name}.md"
        content = f"# {name}\n\n> **Trigger / Scope:** {desc}\n\n{body}{inlined}\n"
        write_text(dest, content)
        return {"platform": platform, "target": str(dest), "files": [dest.name]}

    if platform == "copilot":
        dest = plat_root / ".github" / "instructions" / f"{name}.instructions.md"
        content = (
            f"---\n"
            f'applyTo: "**"\n'
            f'description: "{desc.replace(chr(34), chr(39))}"\n'
            f"---\n\n"
            f"{body}{inlined}\n"
        )
        write_text(dest, content)
        return {"platform": platform, "target": str(dest), "files": [dest.name]}

    raise ValueError(f"Unsupported platform: {platform}")


def main() -> int:
    ensure_utf8_console()
    parser = argparse.ArgumentParser(description="Export an Antigravity skill to other AI coding platforms")
    parser.add_argument("skill_dir", type=Path, help="Path to skill directory")
    parser.add_argument("--platform", required=True, choices=[*PLATFORMS, "all"],
                        help="Target platform or 'all'")
    parser.add_argument("--output", "-o", type=Path, default=Path("exports"),
                        help="Output directory (default: ./exports)")
    parser.add_argument("--json", action="store_true", help="Output JSON summary")
    args = parser.parse_args()

    targets = PLATFORMS if args.platform == "all" else (args.platform,)
    try:
        results = [export_platform(args.skill_dir, p, args.output.resolve()) for p in targets]
    except (FileNotFoundError, ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps({"skill_dir": str(args.skill_dir.resolve()), "exports": results}, indent=2, ensure_ascii=False))
    else:
        for r in results:
            print(f"[{r['platform']:11}] -> {r['target']} ({len(r['files'])} file(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())
