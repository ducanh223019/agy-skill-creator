#!/usr/bin/env python3
"""Check Antigravity (`agy`) and Gemini API (`google-genai`) backend readiness.

Usage:
    python check_env.py
    python check_env.py --json
    python check_env.py --backend auto|agy|genai
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_ROOT = str(Path(__file__).resolve().parent.parent)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from scripts.backends import BackendUnavailableError, diagnose, get_backend, unavailable_message
from scripts.utils import ensure_utf8_console


def main() -> int:
    ensure_utf8_console()
    parser = argparse.ArgumentParser(description="Diagnose skill-creator execution backends on Windows")
    parser.add_argument("--backend", default=None, choices=["auto", "agy", "genai"],
                        help="Check a specific backend or auto (default)")
    parser.add_argument("--probe", action="store_true",
                        help="Run a minimal live completion probe on the selected backend")
    parser.add_argument("--model", default=None, help="Optional model override for --probe")
    parser.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    args = parser.parse_args()

    diag = diagnose()
    requested = args.backend or diag["requested_backend"]
    selected = None
    backend_obj = None
    error = None
    try:
        backend_obj = get_backend(requested)
        selected = backend_obj.name
    except BackendUnavailableError as exc:
        error = str(exc)

    probe_info = None
    if args.probe:
        if backend_obj is None:
            probe_info = {"ok": False, "error": error or "No backend available"}
        else:
            try:
                res = backend_obj.complete("Reply with ONLY: OK", model=args.model, timeout=30)
                probe_info = {
                    "ok": bool(res.text.strip()),
                    "duration_seconds": res.duration_seconds,
                    "model": (res.usage or {}).get("model") or args.model,
                    "reply": res.text.strip()[:80],
                    "error": res.error,
                }
            except Exception as exc:
                probe_info = {"ok": False, "error": str(exc)}

    payload = {
        **diag,
        "requested_backend": requested,
        "selected_backend": selected,
        "ready": selected is not None,
        "error": error,
    }
    if probe_info is not None:
        payload["probe"] = probe_info

    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        print(f"Python         : {diag['python']} ({diag['platform']})")
        print(f"agy CLI        : {diag['agy_path'] if diag['agy_available'] else 'not found'}")
        print(f"google-genai   : {'installed' if diag['genai_installed'] else 'not installed'}")
        print(f"GEMINI_API_KEY : {'set' if diag['gemini_api_key_set'] else 'not set'}")
        print(f"Genai model    : {diag['genai_model']} (pace: {diag.get('genai_pace_seconds', 0.0)}s, fallback: {', '.join(diag.get('genai_fallback_models', []))})")
        print(f"Selected       : {selected or 'NONE'}")
        if probe_info is not None:
            print(f"Live probe     : {'PASS' if probe_info.get('ok') else 'FAIL'} ({probe_info})")
        if error:
            print()
            print(unavailable_message(diag, requested), file=sys.stderr)

    if args.probe and probe_info and not probe_info.get("ok"):
        return 1
    return 0 if selected else 1


if __name__ == "__main__":
    sys.exit(main())
