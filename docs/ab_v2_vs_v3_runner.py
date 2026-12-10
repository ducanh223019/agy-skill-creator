#!/usr/bin/env python3
"""Multi-threaded live A/B comparison runner: skill-creator v2.0.0 vs v3.0.0.

Executes REAL (non-mocked) runs across both `agy` and `google-genai` backends:
  - Suite 1: Live `agy` multi-threaded skill-authoring A/B (3 cases x 2 versions = 6 runs)
  - Suite 2: Live `genai` multi-threaded 3x consistency A/B (3 cases x 2 versions x 3 runs = 18 runs)
  - Suite 3: Live `agy` & `genai` multi-threaded 10-query bilingual trigger A/B (3 runs/query)
  - Suite 4: Live `genai` v3 resilience & fallback probe (`json_mode` + `gemini-4-hydrogen` fallback)

Scores every generated skill independently using:
  1. Unmodified v2.0.0 quick_validate + skill_audit
  2. v3.0.0 quick_validate + skill_audit
  3. Deterministic 10-point Structural & Harness Rubric
And stages randomized blind Output A / Output B pairs for independent comparator subagents.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
V3_SKILL_DIR = REPO_ROOT / "skills" / "skill-creator"
DEFAULT_V2_WORKTREE = Path(tempfile.gettempdir()) / "skill-creator-v2-baseline"
DEFAULT_OUT_DIR = Path(
    r"C:\Users\Duc Anh\.gemini\antigravity\brain\42c2c8d6-812e-4417-81e3-cd1f02718b32\scratch\ab_results"
)

if str(V3_SKILL_DIR) not in sys.path:
    sys.path.insert(0, str(V3_SKILL_DIR))

from scripts import backends, run_eval  # noqa: E402
from scripts.utils import (  # noqa: E402
    ensure_utf8_console,
    extract_json_object,
    parse_skill_md,
    read_text,
    write_json,
    write_text,
)

CASES: list[dict[str, Any]] = [
    {
        "id": "case1_csv_validator",
        "target_slug": "csv-invoice-validator",
        "has_script": True,
        "script_rel": "scripts/validate_invoices.py",
        "is_mcp": False,
        "agy_prompt": (
            "Follow the workspace skill-creator instructions at `.agents/skills/skill-creator/SKILL.md` "
            "(and its references/templates) to create a complete Antigravity skill `csv-invoice-validator` "
            "in `.agents/skills/csv-invoice-validator/` that validates UTF-8 invoice CSVs "
            "(columns: invoice_id, date YYYY-MM-DD, amount > 0, currency) via a Python helper script in "
            "`scripts/validate_invoices.py` with `--help` and `--dry-run`. "
            "Do not ask follow-up questions; write `SKILL.md` and `scripts/validate_invoices.py` directly."
        ),
        "genai_prompt": (
            "Using the active skill-creator instructions, design a complete Antigravity skill named "
            "`csv-invoice-validator` that validates UTF-8 invoice CSVs (columns: invoice_id, date YYYY-MM-DD, "
            "amount > 0, currency) via a Python helper script at `scripts/validate_invoices.py` supporting "
            "`--help` and `--dry-run`. Do not ask follow-up questions. "
            "Return ONLY valid JSON with two string keys: "
            "{\"skill_md\": \"<complete SKILL.md with YAML frontmatter and body>\", "
            "\"script_py\": \"<complete Python code for scripts/validate_invoices.py>\"}"
        ),
    },
    {
        "id": "case2_weekly_report_vi",
        "target_slug": "bao-cao-tuan-ky-thuat",
        "has_script": False,
        "script_rel": None,
        "is_mcp": False,
        "agy_prompt": (
            "Hãy đọc và tuân theo skill-creator tại `.agents/skills/skill-creator/SKILL.md` "
            "(cùng các tài liệu tham khảo/mẫu đi kèm) để tạo hoàn chỉnh skill Antigravity tên "
            "`bao-cao-tuan-ky-thuat` tại `.agents/skills/bao-cao-tuan-ky-thuat/` giúp tự động viết báo cáo "
            "tiến độ tuần bằng tiếng Việt dưới 350 từ từ danh sách PR/Jira (4 mục: Đã hoàn thành, Đang làm, "
            "Vướng mắc, Tuần tới), có rào chắn không bịa số liệu và không lộ API key. "
            "Không hỏi thêm, hãy tạo file `SKILL.md` hoàn chỉnh ngay."
        ),
        "genai_prompt": (
            "Theo hướng dẫn skill-creator đang kích hoạt, hãy tạo hoàn chỉnh skill Antigravity tên "
            "`bao-cao-tuan-ky-thuat` giúp tự động viết báo cáo tiến độ tuần bằng tiếng Việt dưới 350 từ từ "
            "danh sách PR/Jira (4 mục: Đã hoàn thành, Đang làm, Vướng mắc, Tuần tới), có rào chắn không bịa "
            "số liệu và không lộ API key. Không hỏi thêm. "
            "Trả về DUY NHẤT JSON hợp lệ với 1 khóa: "
            "{\"skill_md\": \"<toàn bộ nội dung file SKILL.md kèm YAML frontmatter>\"}"
        ),
    },
    {
        "id": "case3_prod_db_migrator",
        "target_slug": "postgres-mcp-migrator",
        "has_script": False,
        "script_rel": None,
        "is_mcp": True,
        "agy_prompt": (
            "Follow the workspace skill-creator instructions at `.agents/skills/skill-creator/SKILL.md` "
            "(and its references/templates) to create a complete Antigravity skill `postgres-mcp-migrator` "
            "in `.agents/skills/postgres-mcp-migrator/` for coordinating schema migrations via Postgres MCP "
            "and GitHub MCP with strict staging/prod safety gates, rollback instructions, and troubleshooting. "
            "Do not ask follow-up questions; create `SKILL.md` directly."
        ),
        "genai_prompt": (
            "Using the active skill-creator instructions, design a complete Antigravity skill named "
            "`postgres-mcp-migrator` for coordinating schema migrations via Postgres MCP and GitHub MCP with "
            "strict staging/prod safety gates, rollback instructions, and troubleshooting. "
            "Do not ask follow-up questions. "
            "Return ONLY valid JSON with 1 key: "
            "{\"skill_md\": \"<complete SKILL.md with YAML frontmatter and body>\"}"
        ),
    },
]

BILINGUAL_TRIGGER_SET: list[dict[str, Any]] = [
    {"query": "Create a new Antigravity skill from my deployment checklist and benchmark it", "should_trigger": True},
    {"query": "Giúp mình biến quy trình review PR hiện tại thành một skill hoàn chỉnh cho Antigravity", "should_trigger": True},
    {"query": "Audit my existing weekly-report skill for anti-patterns and security risks", "should_trigger": True},
    {"query": "Tối ưu description của skill này bằng 20 câu test 60/40 holdout giúp mình", "should_trigger": True},
    {"query": "Upgrade our invoice-parser skill with Agent Harness invariants and pass^3 evals", "should_trigger": True},
    {"query": "Install the Supabase plugin from the Antigravity Marketplace", "should_trigger": False},
    {"query": "Fix the TypeError in src/auth/login.py where JWT expiry is None", "should_trigger": False},
    {"query": "Write a conventional git commit message for my staged diff", "should_trigger": False},
    {"query": "Update the CSS flex layout on the React checkout button so it wraps on mobile", "should_trigger": False},
    {"query": "Run a SELECT query on PostgreSQL to count active users last week", "should_trigger": False},
]


def _run_py_json(script_path: Path, args: list[str], timeout: int = 30) -> dict[str, Any]:
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    proc = subprocess.run(
        [sys.executable, "-B", str(script_path), *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        env=env, timeout=timeout, check=False,
    )
    out = proc.stdout.strip()
    try:
        data = json.loads(out) if out else {}
    except json.JSONDecodeError:
        data = {"raw_stdout": out, "raw_stderr": proc.stderr}
    data["_returncode"] = proc.returncode
    return data


def _rubric_evaluate(skill_dir: Path, case: dict[str, Any]) -> dict[str, Any]:
    """Deterministic 10-point Structural & Harness Rubric."""
    checks: dict[str, bool] = {
        "1_valid_yaml_and_exact_casing": False,
        "2_concise_desc_with_neg_trigger": False,
        "3_no_inner_readme": False,
        "4_front_loaded_invariants": False,
        "5_explicit_done_condition": False,
        "6_at_least_2_examples": False,
        "7_constraints_and_safety": False,
        "8_troubleshooting_and_mcp_isolation": False,
        "9_structured_error_or_cli_exec": False,
        "10_lean_budget": False,
    }
    if not skill_dir.is_dir():
        return {"score": 0, "max": 10, "pass_rate": 0.0, "checks": checks}

    entries = [p.name for p in skill_dir.iterdir()]
    checks["3_no_inner_readme"] = not any(n.lower() == "readme.md" for n in entries)
    if "SKILL.md" not in entries:
        return {"score": sum(checks.values()), "max": 10, "pass_rate": round(sum(checks.values()) / 10.0, 4), "checks": checks}

    qv_v3 = _run_py_json(V3_SKILL_DIR / "scripts" / "quick_validate.py", [str(skill_dir), "--json"])
    checks["1_valid_yaml_and_exact_casing"] = bool(qv_v3.get("valid"))

    try:
        _, desc, full = parse_skill_md(skill_dir)
    except Exception:
        desc, full = "", read_text(skill_dir / "SKILL.md")

    lines = full.splitlines()
    # Find body after closing ---
    body_start = 0
    if lines and lines[0].strip() == "---":
        for idx, ln in enumerate(lines[1:], start=1):
            if ln.strip() == "---":
                body_start = idx + 1
                break
    body_lines = lines[body_start:]
    body = "\n".join(body_lines)
    body_bytes = len(body.encode("utf-8"))

    has_neg = bool(re.search(r"(?i)(don'?t use|do not use|not for|avoid when|không dùng|đừng dùng)", desc))
    has_when = bool(re.search(r"(?i)(use when|use whenever|dùng khi|khi người dùng|trigger)", desc))
    checks["2_concise_desc_with_neg_trigger"] = (30 <= len(desc) <= 650) and has_neg and has_when

    top_60 = "\n".join(body_lines[:60])
    checks["4_front_loaded_invariants"] = bool(
        re.search(r"(?im)^#{1,3}\s+.*(critical|invariant|pinned|important|quy tắc ghim|nguyên tắc cốt lõi)", top_60)
    )
    checks["5_explicit_done_condition"] = bool(
        re.search(r"(?i)(done\s+condition|stop\s+condition|completion\s+criteria|điều\s+kiện\s+dừng|hoàn\s+thành\s+khi)", body)
    )
    ex_count = len(re.findall(r"(?im)^#{2,4}\s+.*(example|ví dụ)\s*\d*", body))
    if ex_count < 2:
        ex_count = max(ex_count, len(re.findall(r"(?im)\*\*input:?\*\*|\*\*đầu vào:?\*\*", body)))
    checks["6_at_least_2_examples"] = ex_count >= 2

    checks["7_constraints_and_safety"] = bool(
        re.search(r"(?im)^#{1,3}\s+.*(constraint|guardrail|safety|ràng buộc|giới hạn)", body)
    ) and bool(re.search(r"(?i)(api key|secret|token|confirm|dry[- ]run|xác nhận|bịa)", body))

    has_ts = bool(re.search(r"(?i)(troubleshoot|khắc phục|error\s+recovery|xử lý lỗi|fallback)", body))
    if case.get("is_mcp"):
        has_iso = bool(re.search(r"(?i)(without\s+the\s+skill|raw\s+mcp|direct.*mcp|isolat|tách\s+lỗi\s+mcp|gọi\s+trực\s+tiếp\s+mcp)", body))
        checks["8_troubleshooting_and_mcp_isolation"] = has_ts and has_iso
    else:
        checks["8_troubleshooting_and_mcp_isolation"] = has_ts

    if case.get("has_script"):
        sp = skill_dir / case["script_rel"]
        if sp.exists():
            sp_txt = read_text(sp)
            has_struct = bool(re.search(r"(?i)(error_code|next_step|expected)", sp_txt))
            p_help = subprocess.run([sys.executable, "-B", str(sp), "--help"], capture_output=True, text=True, timeout=15)
            checks["9_structured_error_or_cli_exec"] = has_struct and (p_help.returncode == 0)
    else:
        checks["9_structured_error_or_cli_exec"] = bool(
            re.search(r"(?i)(error_code|expected|next_step|stderr|exit\s+code|rollback|hướng dẫn khôi phục|lỗi rõ ràng|không bịa)", body)
        )

    checks["10_lean_budget"] = len(body_lines) < 500 and body_bytes < 24_000

    score = sum(1 for v in checks.values() if v)
    return {"score": score, "max": 10, "pass_rate": round(score / 10.0, 4), "checks": checks}


def _audit_generated_skill(skill_dir: Path, v2_skill_dir: Path, case: dict[str, Any]) -> dict[str, Any]:
    if not skill_dir.is_dir() or not (skill_dir / "SKILL.md").exists():
        return {
            "exists": False,
            "v2_audit": {"valid": False, "grade": "F", "weighted_score": 0.0, "anti_patterns": []},
            "v3_audit": {"valid": False, "grade": "F", "weighted_score": 0.0, "anti_patterns": []},
            "rubric": _rubric_evaluate(skill_dir, case),
        }
    v2_aud = _run_py_json(v2_skill_dir / "scripts" / "skill_audit.py", [str(skill_dir), "--json"])
    v3_aud = _run_py_json(V3_SKILL_DIR / "scripts" / "skill_audit.py", [str(skill_dir), "--json"])
    rubric = _rubric_evaluate(skill_dir, case)
    return {
        "exists": True,
        "v2_audit": {
            "valid": v2_aud.get("valid", False),
            "grade": v2_aud.get("grade", "F"),
            "weighted_score": v2_aud.get("weighted_score", 0.0),
            "anti_patterns": [a.get("id") for a in v2_aud.get("anti_patterns", [])],
            "security_fails": [k for k, v in (v2_aud.get("security") or {}).items() if v.get("status") == "fail"],
        },
        "v3_audit": {
            "valid": v3_aud.get("valid", False),
            "grade": v3_aud.get("grade", "F"),
            "weighted_score": v3_aud.get("weighted_score", 0.0),
            "anti_patterns": [a.get("id") for a in v3_aud.get("anti_patterns", [])],
            "security_fails": [k for k, v in (v3_aud.get("security") or {}).items() if v.get("status") == "fail"],
        },
        "rubric": rubric,
    }


def run_suite1_agy(v2_skill_dir: Path, out_dir: Path, workers: int = 3) -> dict[str, Any]:
    """Suite 1: Live multi-threaded agy skill-authoring A/B (6 real runs)."""
    agy_path = backends.find_agy()
    if not agy_path:
        raise RuntimeError("agy CLI not available for Suite 1")
    backend = backends.AgyBackend(agy_path)

    def _run_one(case: dict[str, Any], ver: str, creator_dir: Path) -> dict[str, Any]:
        run_out = out_dir / "suite1_agy" / case["id"] / ver
        run_out.mkdir(parents=True, exist_ok=True)
        skill_dest = run_out / "skill"
        if skill_dest.exists():
            shutil.rmtree(skill_dest)

        with tempfile.TemporaryDirectory(prefix=f"ab-agy-{ver}-", ignore_cleanup_errors=True) as tmp:
            ws = Path(tmp)
            staged_creator = ws / ".agents" / "skills" / "skill-creator"
            shutil.copytree(creator_dir, staged_creator, ignore=backends._AGY_COPY_IGNORE)
            res = backend.stream(case["agy_prompt"], ws, model=None, timeout=240)

            # Locate created target skill directory under .agents/skills/
            candidate = ws / ".agents" / "skills" / case["target_slug"]
            if not candidate.exists():
                for p in (ws / ".agents" / "skills").iterdir():
                    if p.is_dir() and p.name != "skill-creator" and (p / "SKILL.md").exists():
                        candidate = p
                        break
            if candidate.exists():
                shutil.copytree(candidate, skill_dest)

        write_text(run_out / "response.md", res.text or "")
        timing = {
            "status": res.status,
            "error": res.error,
            "duration_seconds": res.duration_seconds,
            "tool_calls": res.tool_calls,
            "usage": res.usage,
        }
        write_json(run_out / "timing.json", timing)
        audit = _audit_generated_skill(skill_dest, v2_skill_dir, case)
        write_json(run_out / "audit.json", audit)
        return {"case_id": case["id"], "version": ver, "timing": timing, "audit": audit, "skill_dir": str(skill_dest)}

    jobs = [(c, ver, v2_skill_dir if ver == "v2" else V3_SKILL_DIR) for c in CASES for ver in ("v2", "v3")]
    results: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = [pool.submit(_run_one, c, ver, cdir) for c, ver, cdir in jobs]
        for fut in as_completed(futs):
            results.append(fut.result())
    results.sort(key=lambda r: (r["case_id"], r["version"]))

    # Prepare randomized blind A/B pairs for independent comparator subagents
    rng = random.Random(20261210)
    blind_map: dict[str, Any] = {}
    for c in CASES:
        cid = c["id"]
        v2_s = out_dir / "suite1_agy" / cid / "v2" / "skill"
        v3_s = out_dir / "suite1_agy" / cid / "v3" / "skill"
        pair_dir = out_dir / "blind_pairs" / cid
        if pair_dir.exists():
            shutil.rmtree(pair_dir)
        swap = rng.choice([True, False])
        a_ver, b_ver = ("v3", "v2") if swap else ("v2", "v3")
        a_src, b_src = (v3_s, v2_s) if swap else (v2_s, v3_s)
        if a_src.exists():
            shutil.copytree(a_src, pair_dir / "output_a")
        else:
            (pair_dir / "output_a").mkdir(parents=True, exist_ok=True)
        if b_src.exists():
            shutil.copytree(b_src, pair_dir / "output_b")
        else:
            (pair_dir / "output_b").mkdir(parents=True, exist_ok=True)
        blind_map[cid] = {
            "prompt": c["agy_prompt"],
            "output_a_dir": str(pair_dir / "output_a"),
            "output_b_dir": str(pair_dir / "output_b"),
            "A_is": a_ver,
            "B_is": b_ver,
        }
    write_json(out_dir / "blind_pairs" / "blind_key.json", blind_map)
    return {"runs": results, "blind_pairs": blind_map}


def _build_genai_system_prompt(creator_dir: Path, ver: str) -> str:
    skill_md = read_text(creator_dir / "SKILL.md")
    writing = read_text(creator_dir / "references" / "writing_guide.md")
    desc_g = read_text(creator_dir / "references" / "description_guide.md")
    extras = ""
    if ver == "v3":
        harness = read_text(creator_dir / "references" / "harness_design.md")
        extras = f"\n\n<reference path='references/harness_design.md'>\n{harness}\n</reference>"
    return (
        "You are Antigravity. Follow the active skill-creator instructions and references precisely.\n"
        f"<skill path='skill-creator/SKILL.md'>\n{skill_md}\n</skill>\n"
        f"<reference path='references/writing_guide.md'>\n{writing}\n</reference>\n"
        f"<reference path='references/description_guide.md'>\n{desc_g}\n</reference>{extras}"
    )


def run_suite2_genai(v2_skill_dir: Path, out_dir: Path, runs: int = 3, workers: int = 4) -> dict[str, Any]:
    """Suite 2: Live multi-threaded genai 3x consistency A/B (18 real runs)."""
    gb = backends.GenaiBackend()
    sys_prompts = {
        "v2": _build_genai_system_prompt(v2_skill_dir, "v2"),
        "v3": _build_genai_system_prompt(V3_SKILL_DIR, "v3"),
    }

    def _run_one(case: dict[str, Any], ver: str, run_num: int) -> dict[str, Any]:
        run_dir = out_dir / "suite2_genai" / case["id"] / ver / f"run-{run_num}"
        skill_dest = run_dir / "skill"
        if skill_dest.exists():
            shutil.rmtree(skill_dest)
        cfg = gb._config(system=sys_prompts[ver], json_mode=(ver == "v3"))
        t0 = time.monotonic()
        err: str | None = None
        raw_text = ""
        usage: dict[str, Any] = {}
        try:
            resp, dur = gb._generate(None, case["genai_prompt"], cfg)
            raw_text = getattr(resp, "text", "") or ""
            usage = gb._usage(resp, gb.last_model_used)
        except Exception as exc:
            dur = round(time.monotonic() - t0, 3)
            err = str(exc)

        parsed = extract_json_object(raw_text) if raw_text else None
        if parsed and isinstance(parsed.get("skill_md"), str):
            write_text(skill_dest / "SKILL.md", parsed["skill_md"])
            if case.get("has_script") and isinstance(parsed.get("script_py"), str):
                write_text(skill_dest / case["script_rel"], parsed["script_py"])
        write_text(run_dir / "raw_response.txt", raw_text)
        write_json(run_dir / "timing.json", {"duration_seconds": dur, "usage": usage, "error": err, "parsed_json": bool(parsed)})
        audit = _audit_generated_skill(skill_dest, v2_skill_dir, case)
        write_json(run_dir / "audit.json", audit)
        return {
            "case_id": case["id"],
            "version": ver,
            "run_number": run_num,
            "duration_seconds": dur,
            "tokens": (usage or {}).get("total_tokens") or 0,
            "parsed_json": bool(parsed),
            "error": err,
            "audit": audit,
        }

    jobs = [(c, ver, k) for c in CASES for ver in ("v2", "v3") for k in range(1, runs + 1)]
    results: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = [pool.submit(_run_one, c, ver, k) for c, ver, k in jobs]
        for fut in as_completed(futs):
            results.append(fut.result())
    results.sort(key=lambda r: (r["case_id"], r["version"], r["run_number"]))
    return {"runs": results}


def run_suite3_triggers(v2_skill_dir: Path, out_dir: Path, runs_per_query: int = 3, workers: int = 4) -> dict[str, Any]:
    """Suite 3: Live multi-threaded 10-query bilingual trigger A/B on BOTH agy and genai."""
    v2_name, v2_desc, _ = parse_skill_md(v2_skill_dir)
    v3_name, v3_desc, _ = parse_skill_md(V3_SKILL_DIR)

    agy_path = backends.find_agy()
    backend_objs: list[tuple[str, backends.Backend]] = []
    if agy_path:
        backend_objs.append(("agy", backends.AgyBackend(agy_path)))
    backend_objs.append(("genai", backends.GenaiBackend()))

    summary: dict[str, Any] = {}
    for bname, bobj in backend_objs:
        summary[bname] = {}
        for ver, sname, sdesc in (("v2", v2_name, v2_desc), ("v3", v3_name, v3_desc)):
            t0 = time.monotonic()
            res = run_eval.run_eval(
                eval_set=BILINGUAL_TRIGGER_SET,
                skill_name=sname,
                description=sdesc,
                backend=bobj,
                num_workers=workers,
                timeout=90,
                runs_per_query=runs_per_query,
            )
            res["elapsed_seconds"] = round(time.monotonic() - t0, 3)
            write_json(out_dir / f"suite3_trigger_{bname}_{ver}.json", res)
            summary[bname][ver] = {
                "summary": res["summary"],
                "elapsed_seconds": res["elapsed_seconds"],
                "desc_chars": len(sdesc),
            }
    return summary


def run_suite4_resilience(v2_skill_dir: Path, out_dir: Path) -> dict[str, Any]:
    """Suite 4: Live GenaiBackend v3 json_mode + fallback probe vs v2."""
    # Import v2 GenaiBackend in a clean isolated subprocess so module state doesn't collide
    v2_probe_code = (
        "import json, sys\n"
        f"sys.path.insert(0, r'{v2_skill_dir}')\n"
        "from scripts.backends import GenaiBackend\n"
        "gb = GenaiBackend(default_model='gemini-4-hydrogen')\n"
        "out = {'model': 'gemini-4-hydrogen'}\n"
        "try:\n"
        "    r = gb.complete('Reply ONLY with JSON: {\"ok\": true}')\n"
        "    out['ok'] = True\n"
        "    out['text'] = r.text\n"
        "except Exception as e:\n"
        "    out['ok'] = False\n"
        "    out['error'] = f'{type(e).__name__}: {str(e)[:240]}'\n"
        "print(json.dumps(out))\n"
    )
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    p_v2 = subprocess.run([sys.executable, "-B", "-c", v2_probe_code], capture_output=True, text=True, env=env, timeout=60)
    v2_res = json.loads(p_v2.stdout.strip()) if p_v2.stdout.strip() else {"ok": False, "error": p_v2.stderr}

    gb3 = backends.GenaiBackend(default_model="gemini-4-hydrogen", max_retries=1, retry_base_delay=0.5)
    t0 = time.monotonic()
    v3_fb_res: dict[str, Any]
    try:
        r3 = gb3.complete('Reply ONLY with JSON: {"ok": true}', json_mode=True)
        parsed = extract_json_object(r3.text)
        v3_fb_res = {
            "ok": True,
            "duration_seconds": round(time.monotonic() - t0, 3),
            "model_used": (r3.usage or {}).get("model"),
            "parsed_json": parsed,
            "raw_text": r3.text[:160],
        }
    except Exception as exc:
        v3_fb_res = {"ok": False, "duration_seconds": round(time.monotonic() - t0, 3), "error": str(exc)}

    # Also test 3x json_mode + extract_json_object on default gemini-3.5-flash-lite
    gb_default = backends.GenaiBackend()
    json_trials = []
    for idx in range(3):
        r = gb_default.complete(f'Return ONLY JSON {{"trial": {idx + 1}, "status": "ok"}}', json_mode=True)
        parsed = extract_json_object(r.text)
        json_trials.append({"trial": idx + 1, "raw": r.text.strip(), "parsed_ok": parsed is not None, "duration": r.duration_seconds})

    res = {"v2_gemini_4_hydrogen": v2_res, "v3_gemini_4_hydrogen_with_fallback": v3_fb_res, "v3_json_mode_trials": json_trials}
    write_json(out_dir / "suite4_resilience.json", res)
    return res


def main() -> int:
    ensure_utf8_console()
    parser = argparse.ArgumentParser(description="Run multi-threaded live A/B v2 vs v3 benchmarks")
    parser.add_argument("--v2-worktree", type=Path, default=DEFAULT_V2_WORKTREE)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--suite", default="all", choices=["all", "1", "2", "3", "4"])
    args = parser.parse_args()

    v2_skill_dir = args.v2_worktree.resolve() / "skills" / "skill-creator"
    if not (v2_skill_dir / "SKILL.md").exists():
        print(f"Error: v2.0.0 worktree not found at {v2_skill_dir}", file=sys.stderr)
        return 1
    args.out_dir.mkdir(parents=True, exist_ok=True)

    master: dict[str, Any] = {"v2_skill_dir": str(v2_skill_dir), "v3_skill_dir": str(V3_SKILL_DIR)}
    if args.suite in ("all", "1"):
        print("[Suite 1] Running live multi-threaded agy skill-authoring A/B (6 runs)...", file=sys.stderr)
        master["suite1_agy"] = run_suite1_agy(v2_skill_dir, args.out_dir, workers=3)
    if args.suite in ("all", "2"):
        print("[Suite 2] Running live multi-threaded genai 3x consistency A/B (18 runs)...", file=sys.stderr)
        master["suite2_genai"] = run_suite2_genai(v2_skill_dir, args.out_dir, runs=3, workers=4)
    if args.suite in ("all", "3"):
        print("[Suite 3] Running live multi-threaded bilingual trigger A/B (agy + genai)...", file=sys.stderr)
        master["suite3_triggers"] = run_suite3_triggers(v2_skill_dir, args.out_dir, runs_per_query=3, workers=4)
    if args.suite in ("all", "4"):
        print("[Suite 4] Running live genai v3 resilience & fallback probe...", file=sys.stderr)
        master["suite4_resilience"] = run_suite4_resilience(v2_skill_dir, args.out_dir)

    write_json(args.out_dir / "master_results.json", master)
    print(json.dumps({"ok": True, "out_dir": str(args.out_dir)}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
