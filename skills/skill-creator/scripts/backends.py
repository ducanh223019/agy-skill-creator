"""LLM backends for skill-creator: Antigravity CLI (`agy`) and Gemini API.

Design goals
------------
* Windows-first: subprocess pipes are read by a background thread feeding a
  ``queue.Queue`` (``select.select`` only works on sockets on Windows and
  raises ``OSError`` on pipes). Process trees are killed with ``taskkill``.
* Antigravity discovery: temporary test skills are written to
  ``<isolated-workspace>/.agents/skills/<clean-name>/SKILL.md`` - never to
  ``.claude/commands/``.
* Automatic backend detection (``--backend auto``): agy first, then
  google-genai; a clear diagnostic is raised when neither is usable.

Environment variables
---------------------
SKILL_CREATOR_BACKEND               auto | agy | genai (default auto)
SKILL_CREATOR_AGY_PATH              explicit path to the agy executable
SKILL_CREATOR_AGY_ARGS              extra args appended to every agy call (e.g. "--sandbox")
SKILL_CREATOR_GENAI_MODEL           default Gemini model for the genai backend
SKILL_CREATOR_GENAI_FALLBACK_MODELS comma-separated fallback models on 404/429/503
SKILL_CREATOR_GENAI_MAX_RETRIES     retries per model on transient 429/503 errors (default 2)
SKILL_CREATOR_GENAI_PACE_SECONDS    minimum seconds between Gemini API requests for Free Tier RPM pacing (default 0)
GEMINI_API_KEY / GOOGLE_API_KEY     API key for the genai backend
"""

from __future__ import annotations

import json
import math
import os
import queue
import random
import shlex
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterator

from scripts.utils import make_clean_name, parse_skill_md, read_text, write_text

IS_WINDOWS = os.name == "nt"
DEFAULT_GENAI_MODEL = "gemini-3.5-flash-lite"
DEFAULT_GENAI_FALLBACK_MODELS = (
    "gemini-3.5-flash-lite",
    "gemini-3.6-flash",
    "gemini-3.7-flash",
)
_PROJECT_ROOT_LOCK = threading.Lock()
_AGY_COPY_IGNORE = shutil.ignore_patterns(
    "*-workspace", "__pycache__", ".git", "evals", "dist", ".pytest_cache", "node_modules"
)
_MAX_INLINE_INPUT_CHARS = 20_000
_MAX_TOTAL_INPUT_CHARS = 50_000


class BackendUnavailableError(RuntimeError):
    """No usable backend; message contains actionable diagnostics."""


@dataclass
class RunResult:
    text: str = ""
    status: str = "SUCCESS"
    error: str | None = None
    duration_seconds: float = 0.0
    usage: dict[str, Any] = field(default_factory=dict)
    events: list[dict] = field(default_factory=list)
    tool_calls: int = 0

    @property
    def total_tokens(self) -> int | None:
        tok = self.usage.get("total_tokens") if self.usage else None
        return int(tok) if tok is not None else None


# ---------------------------------------------------------------------------
# Windows-compatible process helpers
# ---------------------------------------------------------------------------

_EOF = object()


def _reader_thread(stream, q: "queue.Queue[Any]") -> None:
    try:
        for raw in iter(stream.readline, b""):
            q.put(raw)
    except (OSError, ValueError):
        pass
    finally:
        q.put(_EOF)


def iter_process_lines(process: subprocess.Popen, timeout: float, poll: float = 0.25) -> Iterator[str]:
    """Yield decoded stdout lines until EOF or ``timeout`` seconds elapse.

    Portable replacement for ``select.select`` on pipes: a daemon thread does
    the blocking ``readline`` and the caller waits on a queue with a timeout.
    Raises ``TimeoutError`` when the deadline passes.
    """
    q: "queue.Queue[Any]" = queue.Queue()
    t = threading.Thread(target=_reader_thread, args=(process.stdout, q), daemon=True)
    t.start()
    deadline = time.monotonic() + timeout
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError(f"process produced no result within {timeout:.0f}s")
        try:
            item = q.get(timeout=min(poll, remaining))
        except queue.Empty:
            continue
        if item is _EOF:
            return
        yield item.decode("utf-8", errors="replace") if isinstance(item, bytes) else str(item)


def kill_process_tree(process: subprocess.Popen, grace_seconds: float = 0.0) -> None:
    if process.poll() is not None:
        return
    if grace_seconds > 0:
        try:
            process.wait(timeout=grace_seconds)
            return
        except subprocess.TimeoutExpired:
            pass
    if IS_WINDOWS:
        try:
            subprocess.run(
                ["taskkill", "/T", "/F", "/PID", str(process.pid)],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                timeout=3, check=False,
            )
        except (subprocess.TimeoutExpired, OSError):
            try:
                process.kill()
            except OSError:
                pass
    else:
        process.kill()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        try:
            process.kill()
            process.wait(timeout=2)
        except (OSError, subprocess.TimeoutExpired):
            pass


def _popen_kwargs() -> dict[str, Any]:
    kw: dict[str, Any] = {}
    if IS_WINDOWS:
        kw["creationflags"] = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0) | getattr(
            subprocess, "CREATE_NO_WINDOW", 0
        )
    return kw


# ---------------------------------------------------------------------------
# Backend base
# ---------------------------------------------------------------------------

class Backend:
    name = "base"

    def complete(self, prompt: str, model: str | None = None, timeout: int = 300) -> RunResult:
        raise NotImplementedError

    def trigger_check(
        self, query: str, skill_name: str, description: str, timeout: int = 90,
        model: str | None = None, project_root: Path | None = None,
    ) -> bool:
        raise NotImplementedError

    def run_task(
        self, prompt: str, workdir: Path, skill_dir: Path | None, model: str | None = None,
        timeout: int = 600,
    ) -> RunResult:
        raise NotImplementedError


# ---------------------------------------------------------------------------
# Antigravity CLI backend
# ---------------------------------------------------------------------------

def find_agy() -> str | None:
    explicit = os.environ.get("SKILL_CREATOR_AGY_PATH")
    if explicit:
        return explicit if Path(explicit).exists() or shutil.which(explicit) else None
    for candidate in ("agy", "agy.exe", "agy.cmd"):
        found = shutil.which(candidate)
        if found:
            return found
    if IS_WINDOWS:
        local = os.environ.get("LOCALAPPDATA", "")
        appdata = os.environ.get("APPDATA", "")
        candidates: list[Path] = [
            Path.home() / ".gemini" / "bin" / "agy.exe",
            Path.home() / ".gemini" / "bin" / "agy.cmd",
        ]
        if local:
            candidates.extend([
                Path(local) / "agy" / "bin" / "agy.exe",
                Path(local) / "Programs" / "Antigravity" / "bin" / "agy.cmd",
                Path(local) / "Programs" / "antigravity-cli" / "agy.exe",
                Path(local) / "antigravity-cli" / "bin" / "agy.exe",
            ])
        if appdata:
            candidates.append(Path(appdata) / "npm" / "agy.cmd")
        candidates.append(Path.home() / ".local" / "bin" / "agy.exe")
        for p in candidates:
            if p.exists():
                return str(p)
    else:
        unix_candidate = Path.home() / ".gemini" / "bin" / "agy"
        if unix_candidate.exists():
            return str(unix_candidate)
    return None


def _split_agy_args(env_args: str) -> list[str]:
    if not env_args:
        return []
    tokens = shlex.split(env_args, posix=not IS_WINDOWS)
    if not IS_WINDOWS:
        return tokens
    cleaned: list[str] = []
    for tok in tokens:
        if len(tok) >= 2 and tok[0] == tok[-1] and tok[0] in ('"', "'"):
            tok = tok[1:-1]
        cleaned.append(tok)
    return cleaned


def _list_input_files(workdir: Path) -> list[Path]:
    inputs_dir = workdir / "inputs"
    if not inputs_dir.is_dir():
        return []
    return sorted(p for p in inputs_dir.rglob("*") if p.is_file())


def _safe_stage_name(skill_dir: Path) -> str:
    try:
        parsed_name, _, _ = parse_skill_md(skill_dir)
        name = parsed_name.strip() or skill_dir.resolve().name
    except (ValueError, OSError):
        name = skill_dir.resolve().name
    return name.replace("/", "-").replace("\\", "-")


def _usage_tool_text(step: dict) -> str:
    """Flatten a tool step into a searchable string."""
    parts = [str(step.get("tool_name", ""))]
    info = step.get("tool_info") or {}
    parts.append(str(info.get("name", "")))
    try:
        parts.append(json.dumps(info.get("parameters", {}), ensure_ascii=False))
    except (TypeError, ValueError):
        parts.append(str(info.get("parameters")))
    return " ".join(parts).replace("\\\\", "\\")


class AgyBackend(Backend):
    """Drives `agy` headless mode with stream-json in/out.

    Prompts are sent over stdin (``--input-format stream-json``) to avoid the
    32k Windows command-line limit when embedding a whole SKILL.md.
    """

    name = "agy"

    def __init__(self, executable: str, extra_args: list[str] | None = None,
                 mode: str | None = None, max_tool_steps: int = 8):
        self.executable = executable
        env_args = os.environ.get("SKILL_CREATOR_AGY_ARGS", "")
        self.extra_args = list(extra_args or []) + _split_agy_args(env_args)
        self.mode = mode
        self.max_tool_steps = max_tool_steps

    # -- low level ---------------------------------------------------------
    def _cmd(self, model: str | None, timeout: int, extra: list[str] | None = None) -> list[str]:
        cmd = [self.executable, "--input-format", "stream-json", "--output-format", "stream-json",
               "--print-timeout", f"{int(timeout)}s"]
        if model:
            cmd += ["--model", model]
        if self.mode:
            cmd += ["--mode", self.mode]
        return cmd + list(extra or []) + self.extra_args

    def stream(
        self, prompt: str, cwd: Path, model: str | None, timeout: int,
        extra: list[str] | None = None,
        on_event: Callable[[dict], bool | None] | None = None,
    ) -> RunResult:
        """Run one prompt; ``on_event`` may return True to stop early."""
        cmd = self._cmd(model, timeout, extra)
        start = time.monotonic()
        try:
            process = subprocess.Popen(
                cmd, cwd=str(cwd), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, **_popen_kwargs(),
            )
        except OSError as exc:
            raise BackendUnavailableError(f"Failed to start agy ({self.executable}): {exc}") from exc

        stderr_chunks: list[bytes] = []

        def _drain_stderr() -> None:
            if process.stderr is None:
                return
            try:
                stderr_chunks.append(process.stderr.read() or b"")
            except (OSError, ValueError):
                pass

        stderr_thread = threading.Thread(target=_drain_stderr, daemon=True)
        stderr_thread.start()

        result = RunResult(status="RUNNING")
        texts: list[str] = []
        stdin_error: str | None = None
        try:
            msg = json.dumps({"event": "user", "message": {"content": prompt}}, ensure_ascii=False)
            if process.stdin is not None:
                try:
                    process.stdin.write((msg + "\n").encode("utf-8"))
                    process.stdin.flush()
                    process.stdin.close()
                except (BrokenPipeError, OSError) as exc:
                    stdin_error = str(exc)
            for line in iter_process_lines(process, timeout + 15):
                line = line.strip()
                if not line:
                    continue
                try:
                    event = json.loads(line)
                except json.JSONDecodeError:
                    continue
                result.events.append(event)
                kind = event.get("event")
                if kind == "step_update":
                    step = event.get("step_update", {})
                    if step.get("step_type") == "tool" and step.get("state") == "DONE":
                        result.tool_calls += 1
                    if step.get("text_delta") and step.get("step_type") == "agent_response":
                        texts.append(step["text_delta"])
                elif kind == "result":
                    res = event.get("result", {})
                    result.status = res.get("status", "SUCCESS")
                    result.error = res.get("error")
                    result.usage = res.get("usage", {}) or {}
                    result.duration_seconds = float(res.get("duration_seconds") or 0.0)
                    if res.get("response"):
                        texts = [res["response"]]
                if on_event and on_event(event):
                    if result.status == "RUNNING":
                        result.status = "STOPPED_EARLY"
                    break
        except TimeoutError as exc:
            result.status = "TIMEOUT"
            result.error = str(exc)
        finally:
            grace = 2.0 if result.status == "SUCCESS" else 0.25
            kill_process_tree(process, grace_seconds=grace)
            stderr_thread.join(timeout=1.0)
            for pipe in (process.stdin, process.stdout, process.stderr):
                if pipe:
                    try:
                        pipe.close()
                    except OSError:
                        pass
        result.text = "".join(texts)
        if not result.duration_seconds:
            result.duration_seconds = round(time.monotonic() - start, 3)
        if result.status == "RUNNING":
            err = b"".join(stderr_chunks).decode("utf-8", errors="replace").strip()
            result.status = "ERROR"
            result.error = err or stdin_error or f"agy exited with code {process.returncode} without a result event"
        return result

    # -- API -----------------------------------------------------------------
    def complete(self, prompt: str, model: str | None = None, timeout: int = 300) -> RunResult:
        with tempfile.TemporaryDirectory(prefix="skc-complete-", ignore_cleanup_errors=True) as tmp:
            res = self.stream(prompt, Path(tmp), model, timeout, extra=["--disable-slash-commands"])
        if res.status not in ("SUCCESS",):
            raise RuntimeError(f"agy completion failed ({res.status}): {res.error}")
        return res

    def trigger_check(self, query, skill_name, description, timeout=90, model=None, project_root=None) -> bool:
        if project_root is not None:
            with _PROJECT_ROOT_LOCK:
                return self._trigger_check_impl(query, skill_name, description, timeout, model, project_root)
        return self._trigger_check_impl(query, skill_name, description, timeout, model, None)

    def _trigger_check_impl(self, query, skill_name, description, timeout=90, model=None, project_root=None) -> bool:
        clean = make_clean_name(skill_name)
        tmp_ctx = None
        if project_root is not None:
            workspace = Path(project_root).resolve()
            skill_dir = workspace / ".agents" / "skills" / clean
        else:
            tmp_ctx = tempfile.TemporaryDirectory(prefix="skc-trigger-", ignore_cleanup_errors=True)
            workspace = Path(tmp_ctx.name)
            skill_dir = workspace / ".agents" / "skills" / clean

        try:
            write_text(skill_dir / "SKILL.md", render_probe_skill(clean, skill_name, description))
            state = {"triggered": False, "tools": 0}

            def on_event(event: dict) -> bool:
                if event.get("event") != "step_update":
                    return event.get("event") == "result"
                step = event.get("step_update", {})
                if step.get("step_type") != "tool" and not step.get("tool_name") and not step.get("tool_info"):
                    return False
                if clean in _usage_tool_text(step):
                    state["triggered"] = True
                    return True
                if step.get("state") == "DONE":
                    state["tools"] += 1
                    if state["tools"] >= self.max_tool_steps:
                        return True
                return False

            self.stream(query, workspace, model, timeout, on_event=on_event)
            return bool(state["triggered"])
        finally:
            if project_root is not None and skill_dir.exists():
                shutil.rmtree(skill_dir, ignore_errors=True)
            if tmp_ctx is not None:
                for _ in range(4):
                    try:
                        tmp_ctx.cleanup()
                        break
                    except OSError:
                        time.sleep(0.15)

    def run_task(self, prompt, workdir, skill_dir, model=None, timeout=600) -> RunResult:
        workdir = Path(workdir)
        workdir.mkdir(parents=True, exist_ok=True)
        if skill_dir is not None:
            src_skill = Path(skill_dir)
            stage_name = _safe_stage_name(src_skill)
            dest = workdir / ".agents" / "skills" / stage_name
            if dest.exists():
                shutil.rmtree(dest)
            shutil.copytree(src_skill, dest, ignore=_AGY_COPY_IGNORE)
        effective_prompt = prompt
        input_files = _list_input_files(workdir)
        if input_files:
            inputs_dir = workdir / "inputs"
            rel_list = "\n".join(f"- inputs/{p.relative_to(inputs_dir).as_posix()}" for p in input_files)
            effective_prompt = (
                f"{prompt}\n\n"
                f"Workspace input files available under `inputs/`:\n{rel_list}\n"
                "Inspect these files if relevant to the task."
            )
        return self.stream(effective_prompt, workdir, model, timeout)


def render_probe_skill(clean_name: str, skill_name: str, description: str) -> str:
    indented = "\n  ".join(description.split("\n"))
    return (
        f"---\nname: {clean_name}\ndescription: |\n  {indented}\n---\n\n"
        f"# {skill_name}\n\nThis skill handles: {description}\n"
    )


# ---------------------------------------------------------------------------
# Gemini API backend (google-genai)
# ---------------------------------------------------------------------------

DISTRACTOR_SKILLS = [
    ("deep-research", "Conduct deep, multi-agent research on complex topics with cited reports. Don't use for simple factual lookups."),
    ("gemini-frontend-design", "Design and build polished websites and web apps: layout, color, typography, motion."),
    ("code-review", "Reviews code changes for bugs, style issues and best practices in pull requests."),
    ("pdf-tools", "Extract text and tables from PDF files, fill PDF forms, merge or split PDFs."),
    ("spreadsheet-helper", "Read, write and format Excel/CSV spreadsheets, formulas and pivot tables."),
    ("git-commit-writer", "Write conventional commit messages from staged diffs."),
    ("database-migrations", "Create and apply PostgreSQL schema migrations. Don't use for ad-hoc read queries."),
]


def _genai_api_key() -> str | None:
    return os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")


def genai_importable() -> bool:
    try:
        import google.genai  # noqa: F401
        return True
    except Exception:
        return False


def _parse_fallback_models() -> tuple[str, ...]:
    raw = os.environ.get("SKILL_CREATOR_GENAI_FALLBACK_MODELS", "").strip()
    if raw:
        items = [m.strip() for m in raw.split(",") if m.strip()]
        if items:
            return tuple(items)
    return DEFAULT_GENAI_FALLBACK_MODELS


def _parse_max_retries() -> int:
    raw = os.environ.get("SKILL_CREATOR_GENAI_MAX_RETRIES", "").strip()
    if raw.isdigit():
        return int(raw)
    return 2


def _parse_pace_seconds() -> float:
    raw = os.environ.get("SKILL_CREATOR_GENAI_PACE_SECONDS", "").strip()
    if not raw:
        return 0.0
    try:
        val = float(raw)
    except ValueError:
        return 0.0
    return val if math.isfinite(val) and val > 0.0 else 0.0


def _is_transient_genai_error(exc: Exception) -> bool:
    msg = f"{type(exc).__name__} {exc}".lower()
    return any(tok in msg for tok in ("503", "429", "unavailable", "resource_exhausted", "overloaded", "rate limit", "timed out", "timeout"))


def _is_model_unavailable_error(exc: Exception) -> bool:
    msg = f"{type(exc).__name__} {exc}".lower()
    return any(tok in msg for tok in ("404", "not_found", "not found for api version", "not supported for generatecontent"))


class GenaiBackend(Backend):
    """Gemini API approximation of Antigravity's skill routing.

    The model sees an Antigravity-style ``available skills`` list and
    ``read_skill`` / ``view_file`` / ``run_command`` tools; a trigger is the
    first function call targeting the probe skill. Supports transient 429/503
    retries, ordered model fallbacks, and JSON response mode.
    """

    name = "genai"

    def __init__(
        self,
        client: Any = None,
        default_model: str | None = None,
        fallback_models: tuple[str, ...] | list[str] | None = None,
        max_retries: int | None = None,
        retry_base_delay: float = 1.0,
        pace_seconds: float | None = None,
    ):
        injected_client = client is not None
        if client is None:
            from google import genai  # type: ignore
            client = genai.Client(api_key=_genai_api_key())
        self.client = client
        self.default_model = default_model or os.environ.get("SKILL_CREATOR_GENAI_MODEL") or DEFAULT_GENAI_MODEL
        if fallback_models is not None:
            self.fallback_models = tuple(fallback_models)
        else:
            self.fallback_models = () if injected_client else _parse_fallback_models()
        if max_retries is not None:
            self.max_retries = max(0, int(max_retries))
        else:
            self.max_retries = 0 if injected_client else _parse_max_retries()
        self.retry_base_delay = max(0.0, float(retry_base_delay))
        if pace_seconds is not None:
            val = float(pace_seconds)
            self.pace_seconds = val if math.isfinite(val) and val > 0.0 else 0.0
        else:
            self.pace_seconds = 0.0 if injected_client else _parse_pace_seconds()
        self._pace_lock = threading.Lock()
        self._last_request_monotonic: float | None = None
        self.last_model_used: str | None = None

    def _wait_for_pace(self) -> None:
        if self.pace_seconds <= 0.0:
            return
        with self._pace_lock:
            now = time.monotonic()
            if self._last_request_monotonic is not None:
                wait = self.pace_seconds - (now - self._last_request_monotonic)
                if wait > 0.0:
                    time.sleep(wait)
            self._last_request_monotonic = time.monotonic()

    def _types(self):
        try:
            from google.genai import types  # type: ignore
            return types
        except Exception:
            return None

    def _config(self, system: str | None = None, tools: list[dict] | None = None, json_mode: bool = False) -> Any:
        types = self._types()
        if types is None:  # mocked client in tests
            cfg: dict[str, Any] = {}
            if system:
                cfg["system_instruction"] = system
            if tools:
                cfg["tools"] = [{"function_declarations": tools}]
            elif json_mode:
                cfg["response_mime_type"] = "application/json"
            return cfg
        kwargs: dict[str, Any] = {}
        if system:
            kwargs["system_instruction"] = system
        if tools:
            kwargs["tools"] = [types.Tool(function_declarations=[types.FunctionDeclaration(**t) for t in tools])]
            kwargs["automatic_function_calling"] = types.AutomaticFunctionCallingConfig(disable=True)
        elif json_mode:
            kwargs["response_mime_type"] = "application/json"
        return types.GenerateContentConfig(**kwargs)

    @staticmethod
    def _usage(resp: Any, model_used: str | None = None) -> dict[str, Any]:
        meta = getattr(resp, "usage_metadata", None)
        if meta is None:
            return {"model": model_used} if model_used else {}
        get = (lambda k: meta.get(k)) if isinstance(meta, dict) else (lambda k: getattr(meta, k, None))
        out = {
            "input_tokens": get("prompt_token_count"),
            "output_tokens": get("candidates_token_count"),
            "thinking_tokens": get("thoughts_token_count"),
            "total_tokens": get("total_token_count"),
        }
        if model_used:
            out["model"] = model_used
        return out

    def _generate(self, model: str | None, contents: str, config: Any) -> tuple[Any, float]:
        primary = model or self.default_model
        candidates: list[str] = [primary]
        for fb in self.fallback_models:
            if fb and fb not in candidates:
                candidates.append(fb)

        start = time.monotonic()
        last_exc: Exception | None = None
        for idx, cand in enumerate(candidates):
            has_next = idx < len(candidates) - 1
            for attempt in range(self.max_retries + 1):
                try:
                    self._wait_for_pace()
                    resp = self.client.models.generate_content(model=cand, contents=contents, config=config)
                    self.last_model_used = cand
                    return resp, round(time.monotonic() - start, 3)
                except Exception as exc:
                    last_exc = exc
                    if _is_model_unavailable_error(exc) and has_next:
                        break
                    if _is_transient_genai_error(exc) and attempt < self.max_retries:
                        delay = min(8.0, self.retry_base_delay * (2 ** attempt) + random.uniform(0.0, 0.35))
                        if delay > 0:
                            time.sleep(delay)
                        continue
                    if (_is_transient_genai_error(exc) or _is_model_unavailable_error(exc)) and has_next:
                        break
                    raise
        assert last_exc is not None
        raise last_exc

    def complete(self, prompt, model=None, timeout=300, json_mode: bool = False) -> RunResult:
        resp, dur = self._generate(model, prompt, self._config(json_mode=json_mode))
        return RunResult(
            text=getattr(resp, "text", "") or "",
            duration_seconds=dur,
            usage=self._usage(resp, self.last_model_used),
        )

    def trigger_check(self, query, skill_name, description, timeout=90, model=None, project_root=None) -> bool:
        clean = make_clean_name(skill_name)
        skills = DISTRACTOR_SKILLS + [(clean, description)]
        # deterministic but non-trivial position for the probe skill
        skills.sort(key=lambda s: s[0])
        listing = "\n".join(f"- name: {n}\n  path: .agents/skills/{n}/SKILL.md\n  description: {d}" for n, d in skills)
        system = (
            "You are Antigravity, an agentic coding assistant working in the user's workspace on Windows.\n"
            "On every turn you see the list of available skills (name + description). If a skill is relevant "
            "to the user's task, read its full instructions FIRST by calling read_skill(name) before doing "
            "anything else. Skills are only worth reading for substantive or specialised tasks; answer simple "
            "requests directly.\n\n<available_skills>\n" + listing + "\n</available_skills>"
        )
        tools = [
            {"name": "read_skill", "description": "Read the full SKILL.md of an available skill.",
             "parameters": {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]}},
            {"name": "view_file", "description": "Read a file from the workspace.",
             "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}},
            {"name": "run_command", "description": "Run a PowerShell command.",
             "parameters": {"type": "object", "properties": {"command": {"type": "string"}}, "required": ["command"]}},
        ]
        resp, _ = self._generate(model, query, self._config(system, tools))
        calls = list(getattr(resp, "function_calls", None) or [])
        if not calls:
            for cand in getattr(resp, "candidates", None) or []:
                content = getattr(cand, "content", None)
                for part in getattr(content, "parts", None) or []:
                    fc = getattr(part, "function_call", None)
                    if fc:
                        calls.append(fc)
        for call in calls:
            args = getattr(call, "args", None) if not isinstance(call, dict) else call.get("args")
            name = getattr(call, "name", None) if not isinstance(call, dict) else call.get("name")
            blob = f"{name} {json.dumps(args or {}, ensure_ascii=False, default=str)}"
            if clean in blob:
                return True
        return False

    def run_task(self, prompt, workdir, skill_dir, model=None, timeout=600) -> RunResult:
        workdir = Path(workdir)
        system = None
        if skill_dir is not None:
            src_skill = Path(skill_dir)
            stage_name = _safe_stage_name(src_skill)
            skill_md = read_text(src_skill / "SKILL.md")
            system = (
                "You are Antigravity. The following skill is active for this task; follow it.\n"
                f"<skill path=\"{stage_name}/SKILL.md\">\n{skill_md}\n</skill>"
            )
        effective_prompt = prompt
        input_files = _list_input_files(workdir)
        if input_files:
            inputs_dir = workdir / "inputs"
            sections: list[str] = []
            used_chars = 0
            for p in input_files:
                rel = p.relative_to(inputs_dir).as_posix()
                try:
                    raw = p.read_bytes()
                except OSError as exc:
                    sections.append(f"### File: inputs/{rel} (unreadable: {exc})")
                    continue
                is_binary = b"\x00" in raw[:4096]
                text_content: str | None = None
                if not is_binary:
                    try:
                        text_content = raw.decode("utf-8-sig")
                    except UnicodeDecodeError:
                        is_binary = True
                if is_binary or text_content is None:
                    sections.append(
                        f"### File: inputs/{rel} (binary, {len(raw)} bytes, suffix={p.suffix or 'none'})"
                    )
                    continue
                remaining = _MAX_TOTAL_INPUT_CHARS - used_chars
                if remaining <= 0:
                    sections.append(
                        f"### File: inputs/{rel} (text, {len(raw)} bytes; omitted due to inline budget)"
                    )
                    continue
                cap = min(_MAX_INLINE_INPUT_CHARS, remaining)
                snippet = text_content[:cap]
                truncated = " [truncated]" if len(text_content) > cap else ""
                used_chars += len(snippet)
                sections.append(
                    f"### File: inputs/{rel} ({len(raw)} bytes{truncated})\n```\n{snippet}\n```"
                )
            effective_prompt = f"{prompt}\n\n<inputs>\n" + "\n\n".join(sections) + "\n</inputs>"
        resp, dur = self._generate(model, effective_prompt, self._config(system))
        text = getattr(resp, "text", "") or ""
        out = workdir / "outputs"
        out.mkdir(parents=True, exist_ok=True)
        write_text(out / "response.md", text)
        return RunResult(text=text, duration_seconds=dur, usage=self._usage(resp, self.last_model_used))


# ---------------------------------------------------------------------------
# Detection
# ---------------------------------------------------------------------------

def diagnose() -> dict[str, Any]:
    agy = find_agy()
    return {
        "python": sys.version.split()[0],
        "platform": sys.platform,
        "requested_backend": os.environ.get("SKILL_CREATOR_BACKEND", "auto"),
        "agy_path": agy,
        "agy_available": bool(agy),
        "genai_installed": genai_importable(),
        "gemini_api_key_set": bool(_genai_api_key()),
        "genai_available": genai_importable() and bool(_genai_api_key()),
        "genai_model": os.environ.get("SKILL_CREATOR_GENAI_MODEL") or DEFAULT_GENAI_MODEL,
        "genai_fallback_models": list(_parse_fallback_models()),
        "genai_pace_seconds": _parse_pace_seconds(),
    }


def unavailable_message(diag: dict[str, Any], requested: str) -> str:
    lines = [f"No usable LLM backend (requested: {requested}).", "Diagnostics:"]
    lines.append(f"  agy CLI        : {'found at ' + diag['agy_path'] if diag['agy_available'] else 'NOT found on PATH'}")
    lines.append(f"  google-genai   : {'installed' if diag['genai_installed'] else 'NOT installed'}")
    lines.append(f"  GEMINI_API_KEY : {'set' if diag['gemini_api_key_set'] else 'NOT set'}")
    lines.append("Fix one of:")
    lines.append("  1) Install the Antigravity CLI and sign in once interactively (run `agy`),")
    lines.append("     or point SKILL_CREATOR_AGY_PATH at agy.exe.")
    lines.append("  2) pip install google-genai ; then in PowerShell: $env:GEMINI_API_KEY = '<your key>'")
    return "\n".join(lines)


def get_backend(requested: str | None = None, **kwargs: Any) -> Backend:
    requested = (requested or os.environ.get("SKILL_CREATOR_BACKEND") or "auto").lower()
    diag = diagnose()
    if requested in ("auto", "agy") and diag["agy_available"]:
        return AgyBackend(diag["agy_path"], mode=kwargs.get("agy_mode"),
                          extra_args=kwargs.get("agy_args"))
    if requested in ("auto", "genai") and diag["genai_available"]:
        return GenaiBackend(
            default_model=kwargs.get("genai_model"),
            pace_seconds=kwargs.get("pace_seconds"),
        )
    raise BackendUnavailableError(unavailable_message(diag, requested))


def add_backend_args(parser) -> None:
    parser.add_argument("--backend", default=None, choices=["auto", "agy", "genai"],
                        help="LLM backend (default: $SKILL_CREATOR_BACKEND or auto: agy, then genai)")
    parser.add_argument("--agy-mode", default=None,
                        help="agy execution mode for runs (e.g. accept-edits, auto, plan)")
    parser.add_argument("--pace-seconds", type=float, default=None,
                        help="Minimum seconds between GenAI API requests for Free Tier RPM pacing (default: $SKILL_CREATOR_GENAI_PACE_SECONDS or 0)")


def backend_from_args(args) -> Backend:
    return get_backend(
        getattr(args, "backend", None),
        agy_mode=getattr(args, "agy_mode", None),
        pace_seconds=getattr(args, "pace_seconds", None),
    )
