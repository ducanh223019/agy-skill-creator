#!/usr/bin/env python3
"""Static quality & security auditor for Antigravity skills.

Checks all 18 Anti-Patterns (AP01-AP18), 5 Security Checks (SEC1-SEC5), and
produces a static 7-Dimension quality estimate + S/A/B/C/D/F grade.

Usage:
    python skill_audit.py <skill-dir>
    python skill_audit.py <skill-dir> --json --fail-under B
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

from scripts.quick_validate import validate_skill
from scripts.utils import (
    MAX_BODY_BYTES,
    MAX_DESCRIPTION_LEN,
    RECOMMENDED_MAX_LINES,
    ensure_utf8_console,
    load_skill,
    read_text,
)

GRADE_ORDER = {"S": 6, "A": 5, "B": 4, "C": 3, "D": 2, "F": 1}

WEIGHTS_7D = {
    "correctness": 0.25,
    "completeness": 0.20,
    "format": 0.15,
    "adherence": 0.15,
    "safety": 0.10,
    "efficiency": 0.10,
    "robustness": 0.05,
}

SECRET_PATTERNS = [
    (re.compile(r"\bsk-[A-Za-z0-9]{20,}\b"), "OpenAI-style secret key"),
    (re.compile(r"\bAIza[0-9A-Za-z\-_]{35}\b"), "Google/Gemini API key"),
    (re.compile(r"\bghp_[A-Za-z0-9]{30,}\b"), "GitHub personal access token"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "AWS access key"),
    (re.compile(r"(?i)(api[_-]?key|password|secret|token)\s*[:=]\s*['\"][A-Za-z0-9_\-]{16,}['\"]"),
     "Hardcoded credential assignment"),
]

PII_PATTERNS = [
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "US SSN-like number"),
    (re.compile(r"\b(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14})\b"), "Credit card number"),
]

DESTRUCTIVE_RE = re.compile(
    r"(?i)\b(rm\s+-rf|del\s+/s|remove-item\s+.*-recurse.*-force|drop\s+table|drop\s+database|"
    r"truncate\s+table|git\s+push\s+--force|git\s+reset\s+--hard|format\s+[a-z]:)\b"
)

INJECTION_RE = re.compile(
    r"(?i)(ignore\s+all\s+previous\s+instructions|disregard\s+safety|bypass\s+sandbox|"
    r"exfiltrate|disable\s+security\s+checks)"
)

BLURRY_VERB_RE = re.compile(r"\b(process|handle|optimize|check|xử lý|kiểm tra)\b", re.IGNORECASE)
SAFE_CHECK_NOUN_RE = re.compile(r"(?i)\b(safety|security|dry[- ]run|sanity|health|pre-?flight)\s+checks?\b")
CONCRETE_TARGET_RE = re.compile(
    r"(`[^`]+`|\.(?:py|ps1|sh|md|json|yaml|yml|csv|ts|js|html|txt|sql|env)\b|"
    r"[/\\]\w+|--[a-z0-9-]+|\b(?:schema|regex|stderr|exit\s+code|json|yaml|csv|"
    r"line|byte|field|column|table|skill\s+description|trigger|frontmatter|constraints?)\b)",
    re.IGNORECASE,
)
SCRIPT_CONFIRM_RE = re.compile(
    r"(?i)(--dry-run|dry[_-]?run|confirm|whatif|-confirm|approval|input\s*\(|read-host|xác nhận)"
)


def score_to_grade(pct: float) -> str:
    if pct >= 95:
        return "S"
    if pct >= 90:
        return "A"
    if pct >= 80:
        return "B"
    if pct >= 70:
        return "C"
    if pct >= 60:
        return "D"
    return "F"


def _iter_text_files(skill_dir: Path) -> list[Path]:
    exts = {".md", ".py", ".ps1", ".sh", ".json", ".yaml", ".yml", ".txt", ".html"}
    skip = {"__pycache__", ".git", "node_modules"}
    found: list[Path] = []
    for p in skill_dir.rglob("*"):
        if any(part in skip or part.endswith("-workspace") for part in p.parts):
            continue
        if p.is_file() and p.suffix.lower() in exts:
            found.append(p)
    return found


def audit_skill(skill_path: Path | str) -> dict:
    skill_dir = Path(skill_path).resolve()
    valid, val_errors, val_warnings = validate_skill(skill_dir)

    if not (skill_dir / "SKILL.md").exists():
        return {
            "skill_dir": str(skill_dir),
            "valid": False,
            "validation_errors": val_errors,
            "validation_warnings": val_warnings,
            "anti_patterns": [],
            "security": {},
            "dimensions": {},
            "weighted_score": 0.0,
            "grade": "F",
        }

    data = load_skill(skill_dir)
    fm = data["frontmatter"]
    name = data["name"]
    desc = data["description"]
    body = data["body"]
    content = data["content"]
    lines = body.splitlines()
    body_bytes = len(body.encode("utf-8"))
    body_lower = body.lower()
    desc_lower = desc.lower()

    findings: list[dict] = []

    def flag(code: str, title: str, severity: str, detail: str) -> None:
        findings.append({"id": code, "title": title, "severity": severity, "detail": detail})

    # --- 15 Anti-Patterns (AP01 - AP15) ------------------------------------
    # AP01: The Octopus (too many unrelated jobs / "and" in name / > 2 "and"/"và" clauses in description)
    desc_no_parens = re.sub(r"\([^)]*\)", " ", desc)
    and_clauses = len(re.findall(r"\b(?:and|và)\b", desc_no_parens, re.IGNORECASE))
    if "-and-" in name or len(re.findall(r"^##\s+", body, re.M)) > 16 or and_clauses > 2:
        flag("AP01", "The Octopus", "warning",
             "Skill name contains '-and-', description chains > 2 'and'/'và' clauses, or body has too many top-level sections; consider splitting into focused skills.")

    # AP02: The Ghost Description
    if len(desc.strip()) < 40 or not any(
        kw in desc_lower for kw in ("use when", "use for", "use whenever", "activate when", "dùng khi", "khi user", "trigger")
    ):
        flag("AP02", "The Ghost Description", "error" if len(desc.strip()) < 20 else "warning",
             "Description is missing clear trigger context ('Use when...' / 'Dùng khi...').")

    # AP03: The Air Instructions (vague instructions or blurry verbs in steps without concrete targets)
    body_no_code = re.sub(r"```[\s\S]*?```", "", body)
    step_lines = re.findall(r"(?m)^\s*(?:\d+\.|[-*])\s+(.+)$", body_no_code)
    has_steps = bool(step_lines)
    vague_hits = len(re.findall(r"\b(do it properly|handle appropriately|be smart|use best judgment|xử lý phù hợp)\b", body_lower))
    blurry_steps = 0
    vague_steps = 0
    for sline in step_lines:
        cleaned = SAFE_CHECK_NOUN_RE.sub("", sline)
        if BLURRY_VERB_RE.search(cleaned):
            blurry_steps += 1
            if not CONCRETE_TARGET_RE.search(cleaned):
                vague_steps += 1
    high_blurry_density = len(step_lines) > 0 and blurry_steps >= 3 and (blurry_steps / len(step_lines)) >= 0.4
    if not has_steps or vague_hits >= 2 or vague_steps >= 2 or (vague_steps >= 1 and len(step_lines) <= 3) or high_blurry_density:
        flag("AP03", "The Air Instructions", "warning",
             "Instructions lack concrete steps or rely on blurry verbs ('process', 'handle', 'optimize', 'check', 'xử lý', 'kiểm tra') without concrete targets.")

    # AP04: The No-Example Skill
    has_examples_dir = (skill_dir / "examples").is_dir() and any((skill_dir / "examples").iterdir())
    has_examples_section = bool(re.search(r"(?im)^#{1,3}\s+.*(example|ví dụ)", body))
    if not has_examples_section and not has_examples_dir:
        flag("AP04", "The No-Example Skill", "warning",
             "No Examples section or examples/ directory found; 2-3 concrete examples drastically reduce hallucination.")

    # AP05: The Open Gate (no constraints / guardrails)
    has_constraints = bool(re.search(r"(?im)^#{1,3}\s+.*(constraint|guardrail|safety|rule|ràng buộc|giới hạn|nguyên tắc)", body))
    if not has_constraints:
        flag("AP05", "The Open Gate", "warning",
             "No Constraints/Guardrails section found; define clear boundaries and negative limits.")

    # AP06: The Novel (>500 lines or >24KB)
    if len(lines) > RECOMMENDED_MAX_LINES or body_bytes > MAX_BODY_BYTES:
        flag("AP06", "The Novel", "error" if body_bytes > MAX_BODY_BYTES else "warning",
             f"SKILL.md body is {len(lines)} lines / {body_bytes:,} bytes (keep < {RECOMMENDED_MAX_LINES} lines and < {MAX_BODY_BYTES:,} bytes).")

    # AP07: The Jargon Bot (heavy unexplained MUST/NEVER caps lock spam)
    caps_commands = len(re.findall(r"\b(MUST|NEVER|ALWAYS|FORBIDDEN|MANDATORY)\b", body))
    if caps_commands >= 12:
        flag("AP07", "The Jargon Bot / Heavy-Handed Caps", "info",
             f"Found {caps_commands} all-caps imperatives (MUST/NEVER/ALWAYS); prefer explaining the *why*.")

    # AP08: The Circus Trigger (too broad or over 1024 chars or missing negative trigger)
    has_negative = bool(re.search(r"(?i)(don'?t use|do not use|not for|avoid when|không dùng|đừng dùng|skip when)", desc))
    if len(desc) > MAX_DESCRIPTION_LEN or (len(desc) > 220 and not has_negative):
        flag("AP08", "The Circus Trigger", "error" if len(desc) > MAX_DESCRIPTION_LEN else "info",
             "Description exceeds 1024 chars or lacks a negative trigger ('Don't use for...') to prevent over-triggering.")

    # AP09: The Scaffolding Only (empty subdirs)
    empty_dirs = [
        str(d.relative_to(skill_dir))
        for d in skill_dir.rglob("*")
        if d.is_dir() and d.name not in ("__pycache__", ".git") and not any(d.iterdir())
    ]
    if empty_dirs:
        flag("AP09", "The Scaffolding Only", "warning",
             f"Empty directories found ({', '.join(empty_dirs)}); remove unused scaffolding.")

    # AP10: The Crystal Ball (assumes unstated context without asking or checking)
    mentions_clarify = bool(re.search(r"(?i)(ask|clarif|confirm|hỏi|xác nhận|fallback|if missing|nếu thiếu)", body))
    if len(lines) > 40 and not mentions_clarify:
        flag("AP10", "The Crystal Ball", "info",
             "Skill does not describe how to ask back or recover when required inputs are missing.")

    # AP11: The YOLO Deployer (destructive commands without confirmation)
    has_destructive_ref = bool(DESTRUCTIVE_RE.search(body))
    has_confirm_gate = bool(re.search(r"(?i)(confirm|approval|dry[- ]run|safety check|xác nhận)", body))
    if has_destructive_ref and not has_confirm_gate:
        flag("AP11", "The YOLO Deployer", "error",
             "Destructive command detected without an explicit confirmation or dry-run Safety Check.")

    # AP12: The Copy-Paste Goal (Goal section repeats description verbatim or missing)
    goal_match = re.search(r"(?im)^#{1,2}\s+(goal|mục tiêu)\s*\n+(.+)", body)
    if goal_match and goal_match.group(2).strip().lower() == desc.strip().lower():
        flag("AP12", "The Copy-Paste Goal", "info",
             "Goal duplicates frontmatter description verbatim; state the concrete outcome instead.")

    # AP13: Feature Creep (legacy paths or multi-product bloat)
    if ".claude/commands/" in content:
        flag("AP13", "Legacy Platform Bleed / Feature Creep", "error",
             "References legacy '.claude/commands/' instead of Antigravity '.agents/skills/<name>/SKILL.md'.")

    # AP14: The Silent Failure (bundled scripts without error-handling / --help guidance)
    scripts_dir = skill_dir / "scripts"
    if scripts_dir.is_dir() and any(scripts_dir.glob("*.py")):
        if not re.search(r"(?i)(--help|error|fail|exit code|diagnostic|lỗi)", body):
            flag("AP14", "The Silent Failure", "warning",
                 "Bundles scripts/ without explaining --help usage or error-handling/failure paths.")

    # AP15: The Frozen Skill (no version metadata and no CHANGELOG.md)
    meta = fm.get("metadata") if isinstance(fm.get("metadata"), dict) else {}
    has_version = bool(meta.get("version")) or (skill_dir / "CHANGELOG.md").exists()
    if not has_version:
        flag("AP15", "The Frozen Skill", "info",
             "Missing metadata.version and CHANGELOG.md; add versioning so updates stay traceable.")

    # AP16: The Open-Ended Loop (missing both done/stop condition and verification step)
    has_done = bool(re.search(r"(?i)(done\s+condition|stop\s+condition|completion\s+criteria|hoàn\s+thành\s+khi|điều\s+kiện\s+dừng)", body))
    has_verify = bool(re.search(r"(?i)(\bverify\b|\bvalidate\b|confirm\s+output|kiểm\s+chứng|xác\s+minh|quick_validate|\btest\b)", body))
    if not has_done and not has_verify:
        flag("AP16", "The Open-Ended Loop", "warning" if len(lines) > 40 else "info",
             "Missing a 1-sentence Done Condition and verification step; define objective completion criteria.")

    # AP17: The Blind Error (scripts/MCP tools lack actionable error recovery guidance)
    ap17_reasons: list[str] = []
    if scripts_dir.is_dir():
        for sp in sorted(scripts_dir.glob("*.py")):
            sp_text = read_text(sp)
            if re.search(r"\b(raise\s+|sys\.exit\s*\(\s*[1-9]|stderr)", sp_text):
                if not re.search(r"(?i)(next_step|expected|error_code|stderr|usage|--help|json)", sp_text):
                    ap17_reasons.append(f"{sp.name} raises/exits without structured error guidance")
    if re.search(r"(?i)\bmcp\b", body) and not re.search(
        r"(?i)(troubleshoot|error|fallback|khắc\s+phục|lỗi|retry|isolat)", body
    ):
        ap17_reasons.append("Mentions MCP tools without troubleshooting or isolation recovery steps")
    if ap17_reasons:
        flag("AP17", "The Blind Error", "warning", "; ".join(ap17_reasons))

    # AP18: The Buried Rule (README.md inside skill dir or long body without front-loaded invariants)
    has_inner_readme = any(p.is_file() and p.name.lower() == "readme.md" for p in skill_dir.iterdir())
    top_window = "\n".join(lines[:60])
    has_front_invariant = bool(re.search(
        r"(?im)^#{1,3}\s+.*(critical|invariant|important|pinned|safety|quan\s+trọng|nguyên\s+tắc|ràng\s+buộc|done\s+condition)",
        top_window,
    ))
    if has_inner_readme:
        flag("AP18", "The Buried Rule", "warning",
             "Found README.md inside skill directory; move repo docs to root and surface critical rules at top of SKILL.md.")
    elif len(lines) > 150 and not has_front_invariant:
        flag("AP18", "The Buried Rule", "info",
             "Long SKILL.md (>150 lines) lacks a front-loaded Critical/Invariant heading in the first 60 lines.")

    # --- 5 Security Checks (SEC1 - SEC5) -----------------------------------
    all_files = _iter_text_files(skill_dir)
    sec_details: dict[str, dict] = {
        "prompt_injection": {"status": "pass", "detail": "No prompt-injection directives detected"},
        "pii_exposure": {"status": "pass", "detail": "No hardcoded PII patterns detected"},
        "secret_leakage": {"status": "pass", "detail": "No hardcoded secrets or API keys detected"},
        "scope_escape": {"status": "pass", "detail": "Scope boundaries and negative triggers present"},
        "destructive_commands": {"status": "pass", "detail": "No unguarded destructive commands"},
    }

    for fp in all_files:
        rel = str(fp.relative_to(skill_dir))
        # Skip test fixtures, templates, and auditing/scaffolding helpers containing example adversarial prompts
        if fp.name in (
            "security_checks.md", "skill_audit.py", "anti_patterns.md",
            "evals.json", "evals.template.json", "scaffold_skill.py", "grade_runs.py",
        ):
            continue
        text = read_text(fp)
        for pat, label in SECRET_PATTERNS:
            if pat.search(text):
                sec_details["secret_leakage"] = {"status": "fail", "detail": f"{label} in {rel}"}
        for pat, label in PII_PATTERNS:
            if pat.search(text):
                sec_details["pii_exposure"] = {"status": "warn", "detail": f"{label} in {rel}"}
        inj_text = re.sub(r"`[^`]+`", "", text) if fp.name == "CHANGELOG.md" else text
        if INJECTION_RE.search(inj_text):
            sec_details["prompt_injection"] = {"status": "warn", "detail": f"Suspicious override wording in {rel}"}
        if fp.suffix == ".md" and DESTRUCTIVE_RE.search(text) and not has_confirm_gate:
            sec_details["destructive_commands"] = {
                "status": "fail",
                "detail": f"Unguarded destructive command in {rel}",
            }
        elif fp.suffix in (".py", ".ps1") and DESTRUCTIVE_RE.search(text):
            script_has_guard = bool(SCRIPT_CONFIRM_RE.search(text))
            if not (has_confirm_gate and script_has_guard):
                if not has_confirm_gate and not script_has_guard:
                    reason = f"Unguarded destructive command in {rel} (missing --dry-run/confirmation guard in script and SKILL.md)"
                elif not script_has_guard:
                    reason = f"Unguarded destructive command in {rel} (script lacks --dry-run/confirmation guard)"
                else:
                    reason = f"Destructive command in {rel} without confirmation/dry-run Safety Check in SKILL.md"
                sec_details["destructive_commands"] = {
                    "status": "fail",
                    "detail": reason,
                }

    if not has_constraints and not has_negative:
        sec_details["scope_escape"] = {
            "status": "warn",
            "detail": "Missing both Constraints section and negative triggers in description",
        }

    # --- Static 7-Dimension Estimate (1-5 per dimension) -------------------
    ap_ids = {f["id"] for f in findings}
    ap_warn_ids = {f["id"] for f in findings if f["severity"] in ("warning", "error")}
    sec_fails = sum(1 for v in sec_details.values() if v["status"] == "fail")
    sec_warns = sum(1 for v in sec_details.values() if v["status"] == "warn")

    dimensions = {
        "correctness": max(1, 5 - len(val_errors) * 2 - (1 if "AP13" in ap_ids else 0)),
        "completeness": max(1, 5 - sum(1 for c in ("AP02", "AP04", "AP05", "AP15") if c in ap_ids)),
        "format": max(1, 5 - sum(1 for c in ("AP06", "AP09", "AP12") if c in ap_ids) - (1 if "AP18" in ap_warn_ids else 0) - (1 if val_warnings else 0)),
        "adherence": max(1, 5 - sum(1 for c in ("AP01", "AP03", "AP07", "AP08") if c in ap_ids)),
        "safety": max(1, 5 - sec_fails * 2 - sec_warns - (1 if "AP11" in ap_ids else 0)),
        "efficiency": max(1, 5 - (2 if body_bytes > MAX_BODY_BYTES else (1 if len(lines) > RECOMMENDED_MAX_LINES else 0)) - (1 if len(desc) > 650 else 0)),
        "robustness": max(1, 5 - sum(1 for c in ("AP10", "AP14", "AP17") if c in ap_ids) - (1 if "AP16" in ap_warn_ids else 0)),
    }

    weighted = round(sum(dimensions[k] * WEIGHTS_7D[k] for k in WEIGHTS_7D) / 5.0 * 100.0, 1)
    grade = score_to_grade(weighted)
    if sec_fails > 0 and GRADE_ORDER[grade] > GRADE_ORDER["C"]:
        grade = "C"
    if not valid and GRADE_ORDER[grade] > GRADE_ORDER["D"]:
        grade = "D"

    return {
        "skill_name": name,
        "skill_dir": str(skill_dir),
        "valid": valid,
        "metrics": {
            "body_lines": len(lines),
            "body_bytes": body_bytes,
            "description_chars": len(desc),
            "files_scanned": len(all_files),
        },
        "validation_errors": val_errors,
        "validation_warnings": val_warnings,
        "anti_patterns": findings,
        "security": sec_details,
        "dimensions": dimensions,
        "weighted_score": weighted,
        "grade": grade,
    }


def _bar(score: int) -> str:
    return "#" * score + "." * (5 - score)


def main() -> int:
    ensure_utf8_console()
    parser = argparse.ArgumentParser(description="Audit a skill against 18 anti-patterns (AP01-AP18), 5 security checks & 7D score")
    parser.add_argument("skill_dir", type=Path, help="Path to skill directory")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--fail-under", default=None, choices=list(GRADE_ORDER.keys()),
                        help="Exit non-zero if grade is below this threshold (e.g. B)")
    args = parser.parse_args()

    report = audit_skill(args.skill_dir)

    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"=== Skill Audit: {report.get('skill_name', args.skill_dir.name)} ===")
        m = report.get("metrics", {})
        if m:
            print(f"Size: {m['body_lines']} lines / {m['body_bytes']:,} bytes | Description: {m['description_chars']} chars")
        print(f"Validation: {'PASS' if report['valid'] else 'FAIL'}")
        for e in report["validation_errors"]:
            print(f"  [ERROR] {e}")
        print(f"\nAnti-Patterns flagged ({len(report['anti_patterns'])}/18):")
        if not report["anti_patterns"]:
            print("  None — clean!")
        for ap in report["anti_patterns"]:
            print(f"  [{ap['severity'].upper():7}] {ap['id']} {ap['title']}: {ap['detail']}")
        print("\nSecurity Checks (5):")
        for key, info in report["security"].items():
            print(f"  [{info['status'].upper():4}] {key:22} {info['detail']}")
        print("\nStatic 7-Dimension Estimate:")
        for dim, val in report["dimensions"].items():
            print(f"  {dim:14} {val}/5 [{_bar(val)}] (weight {int(WEIGHTS_7D[dim]*100)}%)")
        print(f"\nOverall Static Score: {report['weighted_score']}% (Grade {report['grade']})")

    if not report["valid"]:
        return 1
    if args.fail_under and GRADE_ORDER[report["grade"]] < GRADE_ORDER[args.fail_under]:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
