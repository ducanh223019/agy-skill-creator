#!/usr/bin/env python3
"""Generate and serve the Antigravity Eval Viewer (Windows-first, UTF-8 safe).

Discovers all run directories containing `outputs/` inside `<workspace>/iteration-N`,
embeds outputs, grading, previous iteration outputs/feedback (`--previous-workspace`),
and `benchmark.json` into a self-contained HTML page.

Supports both:
  - Interactive localhost server (auto-saves feedback to `<workspace>/feedback.json`)
  - Static standalone HTML (`--static <out.html>`) for sandboxed/headless environments

Adapted from Anthropic skill-creator (Apache-2.0) with Windows port cleanup
(`netstat` + `taskkill` instead of POSIX-only `lsof`), UTF-8 file I/O for
Vietnamese text, and multi-run `eval_metadata.json` parent lookup.

Usage:
    python eval-viewer/generate_review.py <workspace>/iteration-1 --skill-name my-skill --benchmark <ws>/iteration-1/benchmark.json
    python eval-viewer/generate_review.py <workspace>/iteration-2 --skill-name my-skill --previous-workspace <ws>/iteration-1 --static review.html
"""

from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import os
import re
import signal
import subprocess
import sys
import time
import webbrowser
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

IS_WINDOWS = os.name == "nt"

METADATA_FILES = {"transcript.md", "user_notes.md", "metrics.json"}

TEXT_EXTENSIONS = {
    ".txt", ".md", ".json", ".csv", ".py", ".js", ".ts", ".tsx", ".jsx",
    ".yaml", ".yml", ".xml", ".html", ".css", ".sh", ".ps1", ".rb", ".go",
    ".rs", ".java", ".c", ".cpp", ".h", ".hpp", ".sql", ".r", ".toml",
}

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp"}

MIME_OVERRIDES = {
    ".svg": "image/svg+xml",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
}


def _ensure_utf8_console() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
        except (AttributeError, ValueError):
            pass


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig", errors="replace")


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)


def get_mime_type(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in MIME_OVERRIDES:
        return MIME_OVERRIDES[ext]
    mime, _ = mimetypes.guess_type(str(path))
    return mime or "application/octet-stream"


def _run_sort_key(run: dict) -> tuple[int, float, str, str]:
    eid = run.get("eval_id")
    if eid is None:
        return (2, 0.0, "", run["id"])
    if isinstance(eid, (int, float)) and not isinstance(eid, bool):
        return (0, float(eid), "", run["id"])
    return (1, 0.0, str(eid), run["id"])


def find_runs(workspace: Path) -> list[dict]:
    """Recursively find directories containing an `outputs/` subdirectory."""
    runs: list[dict] = []
    _find_runs_recursive(workspace, workspace, runs)
    runs.sort(key=_run_sort_key)
    return runs


def _find_runs_recursive(root: Path, current: Path, runs: list[dict]) -> None:
    if not current.is_dir():
        return
    if (current / "outputs").is_dir():
        run = build_run(root, current)
        if run:
            runs.append(run)
        return
    skip = {"node_modules", ".git", "__pycache__", "skill", "inputs", "skill-snapshot"}
    for child in sorted(current.iterdir()):
        if child.is_dir() and child.name not in skip:
            _find_runs_recursive(root, child, runs)


def build_run(root: Path, run_dir: Path) -> dict | None:
    """Build a run dict with prompt, outputs, and grading data."""
    prompt = ""
    eval_id = None

    # Check run_dir, config dir (parent), and eval dir (parent.parent) for eval_metadata.json
    meta_candidates = [
        run_dir / "eval_metadata.json",
        run_dir.parent / "eval_metadata.json",
        run_dir.parent.parent / "eval_metadata.json",
    ]
    for candidate in meta_candidates:
        if candidate.exists():
            try:
                metadata = json.loads(_read_text(candidate))
                prompt = metadata.get("prompt", "")
                eval_id = metadata.get("eval_id")
            except (json.JSONDecodeError, OSError):
                pass
            if prompt:
                break

    if not prompt:
        for candidate in [run_dir / "transcript.md", run_dir / "outputs" / "transcript.md"]:
            if candidate.exists():
                try:
                    text = _read_text(candidate)
                    match = re.search(r"## Eval Prompt\s*\n+([\s\S]*?)(?=\n## |$)", text)
                    if match:
                        prompt = match.group(1).strip()
                except OSError:
                    pass
                if prompt:
                    break

    if not prompt:
        prompt = "(No prompt found)"

    run_id = str(run_dir.relative_to(root)).replace("/", "-").replace("\\", "-")

    outputs_dir = run_dir / "outputs"
    output_files: list[dict] = []
    if outputs_dir.is_dir():
        for f in sorted(outputs_dir.rglob("*")):
            if f.is_file() and f.name not in METADATA_FILES:
                rel_name = str(f.relative_to(outputs_dir)).replace("\\", "/")
                output_files.append(embed_file(f, display_name=rel_name))

    grading = None
    for candidate in [run_dir / "grading.json", run_dir.parent / "grading.json"]:
        if candidate.exists():
            try:
                grading = json.loads(_read_text(candidate))
            except (json.JSONDecodeError, OSError):
                pass
            if grading:
                break

    return {
        "id": run_id,
        "prompt": prompt,
        "eval_id": eval_id,
        "outputs": output_files,
        "grading": grading,
    }


def embed_file(path: Path, display_name: str | None = None) -> dict:
    """Read a file and return an embedded JSON representation for viewer.html."""
    name = display_name or path.name
    ext = path.suffix.lower()
    mime = get_mime_type(path)

    if ext in TEXT_EXTENSIONS:
        try:
            content = _read_text(path)
        except OSError:
            content = "(Error reading file)"
        return {"name": name, "type": "text", "content": content}

    try:
        b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    except OSError:
        return {"name": name, "type": "error", "content": "(Error reading file)"}

    if ext in IMAGE_EXTENSIONS:
        return {"name": name, "type": "image", "mime": mime, "data_uri": f"data:{mime};base64,{b64}"}
    if ext == ".pdf":
        return {"name": name, "type": "pdf", "data_uri": f"data:{mime};base64,{b64}"}
    if ext == ".xlsx":
        return {"name": name, "type": "xlsx", "data_b64": b64}
    return {"name": name, "type": "binary", "mime": mime, "data_uri": f"data:{mime};base64,{b64}"}


def load_previous_iteration(workspace: Path) -> dict[str, dict]:
    """Load previous iteration's feedback.json and outputs keyed by run_id."""
    result: dict[str, dict] = {}
    feedback_map: dict[str, str] = {}
    feedback_path = workspace / "feedback.json"
    if feedback_path.exists():
        try:
            data = json.loads(_read_text(feedback_path))
            feedback_map = {
                r["run_id"]: r["feedback"]
                for r in data.get("reviews", [])
                if r.get("feedback", "").strip()
            }
        except (json.JSONDecodeError, OSError, KeyError):
            pass

    for run in find_runs(workspace):
        result[run["id"]] = {
            "feedback": feedback_map.get(run["id"], ""),
            "outputs": run.get("outputs", []),
        }

    for run_id, fb in feedback_map.items():
        if run_id not in result:
            result[run_id] = {"feedback": fb, "outputs": []}

    return result


def generate_html(
    runs: list[dict],
    skill_name: str,
    previous: dict[str, dict] | None = None,
    benchmark: dict | None = None,
) -> str:
    """Generate the complete standalone HTML page with embedded JSON data."""
    template_path = Path(__file__).parent / "viewer.html"
    template = _read_text(template_path)

    previous_feedback: dict[str, str] = {}
    previous_outputs: dict[str, list[dict]] = {}
    if previous:
        for run_id, data in previous.items():
            if data.get("feedback"):
                previous_feedback[run_id] = data["feedback"]
            if data.get("outputs"):
                previous_outputs[run_id] = data["outputs"]

    embedded: dict = {
        "skill_name": skill_name,
        "runs": runs,
        "previous_feedback": previous_feedback,
        "previous_outputs": previous_outputs,
    }
    if benchmark:
        embedded["benchmark"] = benchmark

    data_json = json.dumps(embedded, ensure_ascii=False).replace("</", "<\\/")
    return template.replace("/*__EMBEDDED_DATA__*/", f"const EMBEDDED_DATA = {data_json};")


def _kill_port(port: int) -> None:
    """Terminate an existing listener on `port` (Windows netstat+taskkill, POSIX lsof)."""
    my_pid = os.getpid()
    pids: set[int] = set()
    try:
        if IS_WINDOWS:
            res = subprocess.run(
                ["netstat", "-ano", "-p", "TCP"],
                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=5, check=False,
            )
            suffix = f":{port}"
            for line in res.stdout.splitlines():
                parts = line.split()
                if len(parts) >= 5 and parts[1].endswith(suffix):
                    state = parts[3].upper()
                    foreign = parts[2]
                    if state == "LISTENING" or foreign in ("0.0.0.0:0", "[::]:0"):
                        if parts[4].isdigit() and int(parts[4]) != my_pid:
                            pids.add(int(parts[4]))
            for pid in pids:
                subprocess.run(
                    ["taskkill", "/F", "/PID", str(pid)],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5, check=False,
                )
        else:
            res = subprocess.run(["lsof", "-ti", f":{port}"], capture_output=True, text=True, timeout=5, check=False)
            for s in res.stdout.splitlines():
                if s.strip().isdigit() and int(s.strip()) != my_pid:
                    pids.add(int(s.strip()))
            for pid in pids:
                try:
                    os.kill(pid, signal.SIGTERM)
                except OSError:
                    pass
        if pids:
            time.sleep(0.4)
    except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
        pass


class ReviewHandler(BaseHTTPRequestHandler):
    """Serves the eval viewer HTML and persists feedback to feedback.json."""

    def __init__(
        self,
        workspace: Path,
        skill_name: str,
        feedback_path: Path,
        previous: dict[str, dict],
        benchmark_path: Path | None,
        *args,
        **kwargs,
    ):
        self.workspace = workspace
        self.skill_name = skill_name
        self.feedback_path = feedback_path
        self.previous = previous
        self.benchmark_path = benchmark_path
        super().__init__(*args, **kwargs)

    def do_GET(self) -> None:
        if self.path in ("/", "/index.html"):
            runs = find_runs(self.workspace)
            benchmark = None
            if self.benchmark_path and self.benchmark_path.exists():
                try:
                    benchmark = json.loads(_read_text(self.benchmark_path))
                except (json.JSONDecodeError, OSError):
                    pass
            content = generate_html(runs, self.skill_name, self.previous, benchmark).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
        elif self.path == "/api/feedback":
            data = self.feedback_path.read_bytes() if self.feedback_path.exists() else b"{}"
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        else:
            self.send_error(404)

    def do_POST(self) -> None:
        if self.path == "/api/feedback":
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length)
            try:
                data = json.loads(body.decode("utf-8"))
                if not isinstance(data, dict) or "reviews" not in data:
                    raise ValueError("Expected JSON object with 'reviews' key")
                _write_text(self.feedback_path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")
                resp = b'{"ok":true}'
                self.send_response(200)
            except (json.JSONDecodeError, UnicodeDecodeError, OSError, ValueError) as exc:
                resp = json.dumps({"error": str(exc)}).encode("utf-8")
                self.send_response(500)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(resp)))
            self.end_headers()
            self.wfile.write(resp)
        else:
            self.send_error(404)

    def log_message(self, format: str, *args: object) -> None:
        pass


def main() -> int:
    _ensure_utf8_console()
    parser = argparse.ArgumentParser(description="Generate and serve Antigravity Eval Viewer")
    parser.add_argument("workspace", type=Path, help="Path to <skill-workspace>/iteration-N directory")
    parser.add_argument("--port", "-p", type=int, default=3117, help="Server port (default: 3117)")
    parser.add_argument("--skill-name", "-n", type=str, default=None, help="Skill name for header")
    parser.add_argument(
        "--previous-workspace", type=Path, default=None,
        help="Path to previous iteration directory (embeds old outputs and feedback)",
    )
    parser.add_argument(
        "--benchmark", type=Path, default=None,
        help="Path to benchmark.json to display in the Benchmark tab",
    )
    parser.add_argument(
        "--static", "-s", type=Path, default=None,
        help="Write standalone HTML to this path instead of starting a local HTTP server",
    )
    parser.add_argument("--no-open", action="store_true", help="Do not launch browser automatically")
    args = parser.parse_args()

    workspace = args.workspace.resolve()
    if not workspace.is_dir():
        print(f"Error: {workspace} is not a directory", file=sys.stderr)
        return 1

    runs = find_runs(workspace)
    if not runs:
        print(f"Error: No runs with outputs/ found in {workspace}", file=sys.stderr)
        return 1

    skill_name = args.skill_name or workspace.parent.name.replace("-workspace", "")
    feedback_path = workspace / "feedback.json"

    previous: dict[str, dict] = {}
    if args.previous_workspace:
        previous = load_previous_iteration(args.previous_workspace.resolve())

    benchmark_path = args.benchmark.resolve() if args.benchmark else (workspace / "benchmark.json" if (workspace / "benchmark.json").exists() else None)
    benchmark = None
    if benchmark_path and benchmark_path.exists():
        try:
            benchmark = json.loads(_read_text(benchmark_path))
        except (json.JSONDecodeError, OSError):
            pass

    if args.static:
        html_out = generate_html(runs, skill_name, previous, benchmark)
        _write_text(args.static, html_out)
        print(f"Static eval viewer written to: {args.static.resolve()}")
        return 0

    port = args.port
    _kill_port(port)
    handler = partial(ReviewHandler, workspace, skill_name, feedback_path, previous, benchmark_path)
    try:
        server = ThreadingHTTPServer(("127.0.0.1", port), handler)
    except OSError:
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        port = server.server_address[1]

    url = f"http://127.0.0.1:{port}"
    print("\n  Antigravity Eval Viewer")
    print("  ---------------------------------")
    print(f"  URL:       {url}")
    print(f"  Workspace: {workspace}")
    print(f"  Feedback:  {feedback_path}")
    if previous:
        print(f"  Previous:  {args.previous_workspace} ({len(previous)} runs)")
    if benchmark_path:
        print(f"  Benchmark: {benchmark_path}")
    print("\n  Press Ctrl+C to stop.\n")

    if not args.no_open:
        try:
            webbrowser.open(url)
        except Exception:
            pass

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
