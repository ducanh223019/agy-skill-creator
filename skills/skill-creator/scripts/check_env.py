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
    parser.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    args = parser.parse_args()

    diag = diagnose()
    requested = args.backend or diag["requested_backend"]
    selected = None
    error = None
    try:
        selected = get_backend(requested).name
    except BackendUnavailableError as exc:
        error = str(exc)

    payload = {
        **diag,
        "requested_backend": requested,
        "selected_backend": selected,
        "ready": selected is not None,
        "error": error,
    }

    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        print(f"Python         : {diag['python']} ({diag['platform']})")
        print(f"agy CLI        : {diag['agy_path'] if diag['agy_available'] else 'not found'}")
        print(f"google-genai   : {'installed' if diag['genai_installed'] else 'not installed'}")
        print(f"GEMINI_API_KEY : {'set' if diag['gemini_api_key_set'] else 'not set'}")
        print(f"Selected       : {selected or 'NONE'}")
        if error:
            print()
            print(unavailable_message(diag, requested), file=sys.stderr)

    return 0 if selected else 1


if __name__ == "__main__":
    sys.exit(main())
