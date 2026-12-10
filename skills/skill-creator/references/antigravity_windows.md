# Antigravity & Windows Reference

Reference for skill discovery, size budgets, headless execution (`agy`), subagents, and Windows/PowerShell runtime rules.

## 1. Skill Discovery Paths

| Scope | Path (Windows) | Notes |
|---|---|---|
| **Workspace** | `<workspace>\.agents\skills\<skill-name>\SKILL.md` | Project-scoped; shares via Git and auto-loads in Remote Agents. Legacy `.agent\skills\` also supported. |
| **Global** | `%USERPROFILE%\.gemini\config\skills\<skill-name>\SKILL.md` | Available across all workspaces on Antigravity App, CLI, and IDE. |
| **Plugin** | `%USERPROFILE%\.gemini\config\plugins\<plugin>\skills\<skill-name>\SKILL.md` | Bundled via `plugin.json`; workspace plugins load from `<workspace>\.agents\plugins\`. |

Additional CLI-only/legacy paths read for compatibility: `%USERPROFILE%\.gemini\antigravity-cli\skills\`, `%USERPROFILE%\.gemini\skills\`, and `%USERPROFILE%\.gemini\antigravity\skills\`. Never place skills in legacy third-party command directories.

## 2. Frontmatter, Size Limits & Token Budgets

| Limit | Threshold | Runtime behavior |
|---|---|---|
| `name` | Optional, `<= 64` chars | Lowercase alphanumeric + single hyphens (`a-z0-9-`). Defaults to folder name. |
| `description` | Required, `<= 1024` chars | Only text visible before activation; keep concise with negative triggers (`"Don't use for ..."`). |
| `SKILL.md` body | Target `< 500` lines, `< 24,000` bytes | Preloaded skill bodies are truncated at 24,000 bytes from the bottom (top preserved). |
| Single-read ceiling | `800` lines / `46,080` bytes | `read_file` stops at 800 lines or 45 KiB. Keep every `references/` file `< 400` lines / `< 40` KB. |
| Customization budget | `20,000` tokens (shared) | Shared across active skills, custom subagents, workflows, and MCP tools. Largest descriptions are evicted first to name-only entries. |

## 3. Subagents in Antigravity

Antigravity natively supports parallel subagent delegation via `invoke_subagent`, `send_message`, `manage_subagents`, and `define_subagent`.
- Spawn all `with_skill` and baseline (`without_skill` / `old_skill`) runs in the **same turn** with `invoke_subagent` so they run concurrently in isolated conversations.
- Immediately persist `total_tokens` and `duration_ms` from completion notifications to `timing.json`.
- Use `run_benchmark.py` as the headless/CI alternative when automating multi-run variance outside an interactive session.

## 4. Headless Execution (`agy`) & Trigger Detection

Antigravity CLI supports non-interactive execution via `-p` / `--print` or stdin streaming:

```powershell
agy -p "Summarize git status in one sentence" --output-format json
agy --input-format stream-json --output-format stream-json --print-timeout 90s --model "<model-slug>"
agy models
```

Key `stream-json` events (NDJSON):
- `init` — `cwd`, `tools[]`, `permission_mode`, optional `model`/`agent`
- `step_update` — `step_type` (`user_input`, `agent_response`, `tool`, `checkpoint`), `state` (`ACTIVE`/`DONE`), `tool_name`, `tool_info` (`name`, `parameters`, `output`), `subagent_info`, `usage`
- `result` — `status` (`SUCCESS`, `ERROR`, `TIMEOUT`, ...), `response`, `duration_seconds`, `usage.total_tokens`

**How `run_eval.py` / `run_loop.py` detect skill triggering with `agy`:**
1. Writes an isolated temporary skill to `<temp-workspace>\.agents\skills\<name>-skill-<8hex>\SKILL.md`.
2. Sends the test query via `--input-format stream-json` (avoiding Windows's 32 KB command-line length limit).
3. Marks **triggered = true** as soon as a `step_update` with `step_type: "tool"` mentions that unique probe folder name in its tool name or serialized parameters, then terminates the process tree early.

## 5. Windows & PowerShell Runtime Notes

- **PowerShell 5.1 syntax**: Avoid POSIX shell idioms (POSIX double-ampersand chaining, backgrounding daemons via POSIX wrappers, or POSIX temp/open commands). Instead, chain statements with `;` and check `$LASTEXITCODE` / `$?`, use `$env:TEMP` for temp files, use `Start-Process` to launch local HTML/files, and run the eval viewer as a background daemon (`IsDaemon: true`).
- **UTF-8 everywhere**: Vietnamese and non-ASCII text will corrupt under Windows ANSI (`cp1252`/`cp1258`) unless explicitly guarded. Scripts use `utf-8` / `utf-8-sig` internally; in PowerShell shells, set:
  ```powershell
  $env:PYTHONUTF8 = "1"
  ```
- **No `select.select` on pipes**: On Windows, `select.select()` raises `OSError` on pipe handles. `scripts/backends.py` reads subprocess `stdout` using a background daemon thread feeding a `queue.Queue`.
- **Process tree termination**: Subprocess timeouts or early trigger matches terminate child trees with `taskkill /T /F /PID <pid>`.
- **Spaces in paths**: Always double-quote paths like `"C:\Users\dev\My Plugins\skill-creator\skills\skill-creator\scripts\quick_validate.py"`.
- **Background Eval Viewer**: Launch `eval-viewer\generate_review.py` as a daemon task (`IsDaemon: true`) or in its own shell outside sandbox restrictions so your browser can reach `http://localhost:3117`. In headless/sandboxed setups, pass `--static <path>\review.html`.

## 6. Environment Variables & Backends

All LLM-backed scripts (`check_env.py`, `run_benchmark.py`, `grade_runs.py --llm-judge`, `run_eval.py`, `improve_description.py`, `run_loop.py`) support `--backend auto|agy|genai`.

| Variable | Values / Format | Purpose |
|---|---|---|
| `SKILL_CREATOR_BACKEND` | `auto` (default), `agy`, `genai` | Selects LLM backend (`auto` prefers `agy`, falls back to `genai`) |
| `SKILL_CREATOR_AGY_PATH` | File path to `agy.exe` | Overrides `PATH` / `%LOCALAPPDATA%` lookup for `agy` |
| `SKILL_CREATOR_AGY_ARGS` | Extra CLI flags (e.g., `"--sandbox"`) | Appended to every `agy` invocation |
| `SKILL_CREATOR_GENAI_MODEL` | Model slug (default `gemini-3.5-flash-lite`) | Model used by the `google-genai` backend when `--model` is omitted |
| `SKILL_CREATOR_GENAI_FALLBACK_MODELS` | Comma-separated slugs (default `gemini-3.5-flash-lite,gemini-3.6-flash,gemini-3.7-flash`) | Ordered fallback models tried automatically on `404` or exhausted `429`/`503` retries |
| `SKILL_CREATOR_GENAI_MAX_RETRIES` | Integer (default `2`) | Exponential-backoff retries per model on transient `429`/`503` errors |
| `SKILL_CREATOR_GENAI_PACE_SECONDS` | Float seconds (default `0`) | Minimum interval between Gemini API requests across threads (`--pace-seconds`) for Free Tier RPM pacing |
| `GEMINI_API_KEY` / `GOOGLE_API_KEY` | API key string | Authenticates the `google-genai` fallback backend |

> **Model Note (`gemini-3.5-flash-lite` vs `gemini-4-hydrogen`):** Live probing across 29 API models confirmed `models/gemin-hydrogen` does not exist (`404`), while `models/gemini-4-hydrogen` is capped at **5 RPM** on Free Tier keys and frequently returns `503 UNAVAILABLE`, making it unsuitable as an unconditional fan-out default. `gemini-3.5-flash-lite` remains the default, while `GenaiBackend` adds `json_mode`, markdown-fence stripping (`extract_json_object`), retry/backoff, thread-safe request pacing (`--pace-seconds`), and automatic model fallback so opting into `--model gemini-4-hydrogen` degrades safely on Free Tier. For Free Tier trigger/benchmark fan-outs on `--backend genai`, pass `--pace-seconds 4.1 --num-workers 2` (and optionally pin `SKILL_CREATOR_GENAI_FALLBACK_MODELS=gemini-3.5-flash-lite`) to avoid tripping RPM/RPD caps.

Run `python "<skill-creator>\scripts\check_env.py" --probe` anytime to inspect detected paths, installed packages, fallback chain, and run a minimal live connectivity check.
