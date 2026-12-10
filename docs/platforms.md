# Platforms, Backends & Multi-Target Export

`agy-skill-creator` keeps a single canonical skill at `skills/skill-creator/SKILL.md` and exposes native manifests for **Google Antigravity**, **Claude Code**, **OpenAI Codex**, and universal **Agent Skills (`npx skills`)**, plus an exporter for 8 coding tools.

---

## 1. Platform Installation Paths

### Google Antigravity (`agy` CLI, App & IDE)

`install.ps1` (Windows) and `install.sh` (macOS / Linux) support three targets:

| Target | Windows Destination | macOS / Linux Destination | Notes |
|---|---|---|---|
| `plugin` *(default)* | `%USERPROFILE%\.gemini\config\plugins\skill-creator\` | `~/.gemini/config/plugins/skill-creator/` | Installs full plugin (`plugin.json`, `assets/`, `skills/`) |
| `global-skill` | `%USERPROFILE%\.gemini\config\skills\skill-creator\` | `~/.gemini/config/skills/skill-creator/` | Available across all workspaces; accepts `--from-archive` / `-FromArchive` |
| `workspace-skill` | `<workspace>\.agents\skills\skill-creator\` | `<workspace>/.agents/skills/skill-creator/` | Project-scoped for Git sharing; requires `--workspace` / `-WorkspacePath` |

Alternatively, install directly from a local clone via the Antigravity CLI:

```bash
agy plugin install .
```

### Claude Code

Install from the bundled `.claude-plugin/marketplace.json` and `.claude-plugin/plugin.json`:

```text
/plugin marketplace add ducanh223019/agy-skill-creator
/plugin install skill-creator@agy-skill-creator-marketplace
```

### OpenAI Codex

The repository includes `.codex-plugin/plugin.json` pointing `"skills": "./skills/"` for Codex plugin discovery.

### Universal (`npx skills`)

Install the skill directly into supported agent skill directories:

```bash
npx skills add ducanh223019/agy-skill-creator
```

---

## 2. Exporting Your Authored Skills to 8 Platforms (`skill_export.py`)

Use `skill_export.py` to convert any skill you author with `skill-creator` into native rule/skill formats for other AI coding assistants:

```bash
python3 -B skills/skill-creator/scripts/skill_export.py <skill-dir> --platform all --output exports
```

| `--platform` | Output Path Generated | Format / Behavior |
|---|---|---|
| `antigravity` | `<out>/antigravity/.agents/skills/<name>/` | Full skill bundle (`SKILL.md` + `scripts/` + `references/`) |
| `claude` | `<out>/claude/.claude/skills/<name>/` | Full skill bundle |
| `gemini-cli` | `<out>/gemini-cli/.gemini/skills/<name>/` | Full skill bundle |
| `codex` | `<out>/codex/.agents/skills/<name>/` + `AGENTS.snippet.md` | Full skill bundle plus `AGENTS.md` routing snippet |
| `cursor` | `<out>/cursor/.cursor/rules/<name>.mdc` | Single `.mdc` rule with frontmatter and inlined `references/` + `examples/` |
| `windsurf` | `<out>/windsurf/.windsurf/rules/<name>.md` | Single Windsurf rule with inlined `references/` + `examples/` |
| `cline` | `<out>/cline/.clinerules/<name>.md` | Single Cline rule with inlined `references/` + `examples/` |
| `copilot` | `<out>/copilot/.github/instructions/<name>.instructions.md` | GitHub Copilot instruction file with `applyTo: "**"` |

---

## 3. Execution Backends (`agy` vs `google-genai`)

Scripts that invoke an LLM (`check_env.py`, `run_benchmark.py`, `grade_runs.py --llm-judge`, `run_eval.py`, `improve_description.py`, `run_loop.py`) accept `--backend auto|agy|genai`.

### Option A: Antigravity CLI (`agy`) — Recommended

1. Install Antigravity CLI (`agy`) and sign in once interactively (`agy`).
2. If `agy` is not on `PATH`, point `SKILL_CREATOR_AGY_PATH` to the executable (`agy.exe` on Windows or `agy` on POSIX).
3. Pass extra CLI flags (such as `--sandbox`) via `SKILL_CREATOR_AGY_ARGS`.

### Option B: Gemini API (`google-genai`) Fallback

Install the SDK and configure your API key:

**Windows (PowerShell):**

```powershell
pip install google-genai
$env:GEMINI_API_KEY = "<your-api-key>"
```

**macOS / Linux (bash):**

```bash
pip install google-genai
export GEMINI_API_KEY="<your-api-key>"
```

#### Free Tier Rate-Limit Pacing (`v3.1.0`)

Free Tier Gemini API keys enforce tight RPM/RPD limits. Without pacing, multi-worker trigger evaluations (`--num-workers 4`) can hit `429 RESOURCE_EXHAUSTED` or `503 UNAVAILABLE` bursts.

Use `--pace-seconds 4.1` and `--num-workers 2` (or set `SKILL_CREATOR_GENAI_PACE_SECONDS=4.1`):

```powershell
$env:SKILL_CREATOR_GENAI_PACE_SECONDS = "4.1"
python -B skills\skill-creator\scripts\run_eval.py `
  --eval-set my-skill-workspace\trigger_evals.json `
  --skill-path .agents\skills\my-skill `
  --backend genai `
  --num-workers 2 `
  --pace-seconds 4.1
```

#### Backend Environment Variables

| Variable | Default | Purpose |
|---|---|---|
| `SKILL_CREATOR_BACKEND` | `auto` | Backend selection (`auto`, `agy`, `genai`) |
| `SKILL_CREATOR_AGY_PATH` | Auto-detected | Explicit path to `agy` / `agy.exe` |
| `SKILL_CREATOR_AGY_ARGS` | Empty | Extra CLI arguments appended to `agy` calls |
| `GEMINI_API_KEY` / `GOOGLE_API_KEY` | Unset | Gemini API key for `genai` backend |
| `SKILL_CREATOR_GENAI_MODEL` | `gemini-3.5-flash-lite` | Default Gemini model when `--model` is omitted |
| `SKILL_CREATOR_GENAI_FALLBACK_MODELS` | `gemini-3.5-flash-lite,gemini-3.6-flash,gemini-3.7-flash` | Ordered fallback models on `404` or exhausted `429`/`503` retries |
| `SKILL_CREATOR_GENAI_MAX_RETRIES` | `2` | Exponential-backoff retries per model on transient `429`/`503` errors |
| `SKILL_CREATOR_GENAI_PACE_SECONDS` | `0` | Minimum interval in seconds between Gemini API requests across threads |
