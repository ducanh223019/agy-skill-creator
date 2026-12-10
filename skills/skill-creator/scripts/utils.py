"""Shared utilities for skill-creator scripts (Windows-first, UTF-8 everywhere).

Every file read/write goes through these helpers so that Vietnamese text and
other non-ASCII content never hits the Windows ANSI code page (cp1252/cp1258).
"""

from __future__ import annotations

import json
import os
import re
import sys
import uuid
from pathlib import Path
from typing import Any

SKILL_NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
MAX_NAME_LEN = 64
MAX_DESCRIPTION_LEN = 1024
MAX_COMPATIBILITY_LEN = 500
MAX_BODY_BYTES = 24_000  # Antigravity preloaded body limit
RECOMMENDED_MAX_LINES = 500
RECOMMENDED_MAX_WORDS = 5000
RESERVED_SKILL_NAME_TERMS = ("claude", "anthropic")


def ensure_utf8_console() -> None:
    """Make stdout/stderr UTF-8 so printing Vietnamese never raises on Windows."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
        except (AttributeError, ValueError, OSError):
            pass


def read_text(path: Path | str) -> str:
    return Path(path).read_text(encoding="utf-8-sig", errors="replace")


def write_text(path: Path | str, content: str) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    # newline="" keeps "\n" as-is on Windows (no silent CRLF conversion).
    with open(p, "w", encoding="utf-8", newline="") as fh:
        fh.write(content)
    return p


def read_json(path: Path | str) -> Any:
    return json.loads(read_text(path))


def write_json(path: Path | str, data: Any) -> Path:
    return write_text(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def extract_json_object(raw_text: str) -> dict[str, Any] | None:
    """Parse a JSON object from raw text, stripping markdown code fences if present."""
    if not raw_text:
        return None
    text = raw_text.strip()
    for match in re.finditer(r"```(?:json)?\s*([\s\S]*?)```", text, re.IGNORECASE):
        candidate = match.group(1).strip()
        try:
            parsed = json.loads(candidate)
            if isinstance(parsed, dict):
                return parsed
        except (json.JSONDecodeError, ValueError):
            pass
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
    except (json.JSONDecodeError, ValueError):
        pass
    decoder = json.JSONDecoder()
    for idx, ch in enumerate(text):
        if ch == "{":
            try:
                parsed, _ = decoder.raw_decode(text[idx:])
                if isinstance(parsed, dict):
                    return parsed
            except (json.JSONDecodeError, ValueError):
                continue
    return None


# ---------------------------------------------------------------------------
# SKILL.md parsing (no PyYAML dependency)
# ---------------------------------------------------------------------------

_LIST_KEYS = frozenset({"keywords", "allowed-tools", "tags"})


def split_frontmatter(content: str) -> tuple[list[str], str]:
    """Return (frontmatter_lines, body). Raises ValueError if missing."""
    lines = content.lstrip("\ufeff").replace("\r\n", "\n").split("\n")
    if not lines or lines[0].strip() != "---":
        raise ValueError("SKILL.md missing frontmatter (no opening ---)")
    for i, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            return lines[1:i], "\n".join(lines[i + 1:])
    raise ValueError("SKILL.md missing frontmatter (no closing ---)")


def _unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        inner = value[1:-1]
        if value[0] == '"':
            inner = inner.replace('\\"', '"').replace("\\\\", "\\")
        else:
            inner = inner.replace("''", "'")
        return inner
    return value


def parse_frontmatter(lines: list[str]) -> dict[str, Any]:
    """Parse the small YAML subset used by skills.

    Supports scalars, quoted scalars, block scalars (|, |-, >, >-) and one
    level of nested mappings (e.g. ``metadata:`` with indented keys).
    """
    data: dict[str, Any] = {}
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip() or line.lstrip().startswith("#") or line[:1] in (" ", "\t"):
            i += 1
            continue
        if ":" not in line:
            i += 1
            continue
        key, _, value = line.partition(":")
        key = key.strip()
        value = value.strip()
        if value in ("|", "|-", "|+", ">", ">-", ">+"):
            block: list[str] = []
            i += 1
            while i < len(lines) and (lines[i].startswith((" ", "\t")) or not lines[i].strip()):
                block.append(lines[i].strip())
                i += 1
            while block and not block[-1]:
                block.pop()
            if value.startswith("|"):
                data[key] = "\n".join(block)
            else:
                data[key] = " ".join(b for b in block if b)
            continue
        if value == "":
            nested: dict[str, Any] = {}
            items: list[str] = []
            i += 1
            while i < len(lines) and (lines[i].startswith((" ", "\t")) or not lines[i].strip()):
                sub = lines[i].strip()
                if sub.startswith("- "):
                    items.append(_unquote(sub[2:]))
                elif ":" in sub:
                    sk, _, sv = sub.partition(":")
                    nested[sk.strip()] = _unquote(sv)
                i += 1
            data[key] = items if items and not nested else nested
            continue
        if key in _LIST_KEYS and value.startswith("[") and value.endswith("]"):
            data[key] = [_unquote(v) for v in value[1:-1].split(",") if v.strip()]
        else:
            data[key] = _unquote(value)
        i += 1
    return data


def parse_skill_md(skill_path: Path | str) -> tuple[str, str, str]:
    """Parse SKILL.md, returning (name, description, full_content).

    Name falls back to the folder name, mirroring Antigravity's behaviour.
    """
    skill_path = Path(skill_path)
    content = read_text(skill_path / "SKILL.md")
    fm_lines, _ = split_frontmatter(content)
    fm = parse_frontmatter(fm_lines)
    name = str(fm.get("name") or skill_path.resolve().name)
    description = str(fm.get("description") or "")
    return name, " ".join(description.split()) if "\n" in description else description, content


def load_skill(skill_path: Path | str) -> dict[str, Any]:
    skill_path = Path(skill_path)
    content = read_text(skill_path / "SKILL.md")
    fm_lines, body = split_frontmatter(content)
    fm = parse_frontmatter(fm_lines)
    return {
        "path": skill_path,
        "frontmatter": fm,
        "frontmatter_lines": fm_lines,
        "body": body,
        "content": content,
        "name": str(fm.get("name") or skill_path.resolve().name),
        "description": str(fm.get("description") or ""),
    }


def yaml_block(key: str, text: str, indent: str = "  ") -> str:
    """Render ``key: >-`` folded block that is safe for any quotes/colons."""
    words = " ".join(text.split())
    out_lines: list[str] = []
    current = ""
    for word in words.split(" "):
        if current and len(current) + 1 + len(word) > 78:
            out_lines.append(current)
            current = word
        else:
            current = f"{current} {word}".strip()
    if current:
        out_lines.append(current)
    return f"{key}: >-\n" + "\n".join(indent + l for l in out_lines)


def replace_description(content: str, new_description: str) -> str:
    """Return SKILL.md content with the frontmatter description replaced."""
    fm_lines, body = split_frontmatter(content)
    out: list[str] = []
    i = 0
    replaced = False
    while i < len(fm_lines):
        line = fm_lines[i]
        if line.startswith("description:"):
            i += 1
            while i < len(fm_lines) and (fm_lines[i].startswith((" ", "\t")) or not fm_lines[i].strip()):
                i += 1
            out.extend(yaml_block("description", new_description).split("\n"))
            replaced = True
            continue
        out.append(line)
        i += 1
    if not replaced:
        out.extend(yaml_block("description", new_description).split("\n"))
    return "---\n" + "\n".join(out) + "\n---\n" + body


def update_frontmatter_version(content: str, new_version: str) -> str:
    """Update or insert ``metadata.version`` in SKILL.md YAML frontmatter."""
    fm_lines, body = split_frontmatter(content)
    out: list[str] = []
    i = 0
    found_metadata = False
    updated_version = False
    while i < len(fm_lines):
        line = fm_lines[i]
        if line.strip() == "metadata:":
            found_metadata = True
            out.append(line)
            i += 1
            while i < len(fm_lines) and (fm_lines[i].startswith((" ", "\t")) or not fm_lines[i].strip()):
                sub = fm_lines[i]
                if sub.strip().startswith("version:"):
                    indent = sub[: len(sub) - len(sub.lstrip())] or "  "
                    out.append(f'{indent}version: "{new_version}"')
                    updated_version = True
                else:
                    out.append(sub)
                i += 1
            if not updated_version:
                out.append(f'  version: "{new_version}"')
                updated_version = True
            continue
        out.append(line)
        i += 1
    if not found_metadata:
        out.append("metadata:")
        out.append(f'  version: "{new_version}"')
    return "---\n" + "\n".join(out) + "\n---\n" + body


# ---------------------------------------------------------------------------
# Naming / paths
# ---------------------------------------------------------------------------

def slugify(text: str, max_len: int = 40) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return (s[:max_len].rstrip("-")) or "item"


def make_clean_name(skill_name: str) -> str:
    """Unique, Antigravity-safe folder name for a temporary test skill."""
    base = slugify(skill_name, 40)
    return f"{base}-skill-{uuid.uuid4().hex[:8]}"


def find_project_root(start: Path | None = None) -> Path:
    """Walk up looking for an Antigravity workspace marker (.agents/ or .git/)."""
    current = (start or Path.cwd()).resolve()
    for parent in [current, *current.parents]:
        if (parent / ".agents").is_dir() or (parent / ".git").exists():
            return parent
    return current


def home_dir() -> Path:
    return Path(os.environ.get("USERPROFILE") or os.environ.get("HOME") or Path.home())


def global_skills_dir() -> Path:
    return home_dir() / ".gemini" / "config" / "skills"


def plugins_dir() -> Path:
    return home_dir() / ".gemini" / "config" / "plugins"


def skill_creator_root() -> Path:
    return Path(__file__).resolve().parent.parent
