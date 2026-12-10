#!/usr/bin/env bash
set -euo pipefail

# Install the Antigravity Skill Creator plugin or .skill archive on macOS / Linux.
# Supports:
#   - plugin          -> <HomeDir>/.gemini/config/plugins/skill-creator/
#   - global-skill    -> <HomeDir>/.gemini/config/skills/skill-creator/
#   - workspace-skill -> <WorkspacePath>/.agents/skills/skill-creator/

TARGET="plugin"
WORKSPACE_PATH=""
FROM_ARCHIVE=""
HOME_OVERRIDE=""
FORCE=0

usage() {
  cat <<'EOF'
Usage: ./install.sh [OPTIONS]

Install the Antigravity Skill Creator plugin or .skill archive on macOS / Linux.

Options:
  --target <plugin|global-skill|workspace-skill>  Install target (default: plugin)
  --workspace <path>                              Workspace directory (required for workspace-skill)
  --from-archive <path>                           Install from .skill archive (global-skill/workspace-skill only)
  --home-override <path>                          Override $HOME directory
  --force                                         Overwrite existing installation
  -h, --help                                      Show this help message
EOF
}

fail_install() {
  printf 'Error: %s\n' "$1" >&2
  exit 1
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target)
      [[ $# -ge 2 ]] || fail_install "Missing value for --target"
      TARGET="$2"
      shift 2
      ;;
    --workspace)
      [[ $# -ge 2 ]] || fail_install "Missing value for --workspace"
      WORKSPACE_PATH="$2"
      shift 2
      ;;
    --from-archive)
      [[ $# -ge 2 ]] || fail_install "Missing value for --from-archive"
      FROM_ARCHIVE="$2"
      shift 2
      ;;
    --home-override)
      [[ $# -ge 2 ]] || fail_install "Missing value for --home-override"
      HOME_OVERRIDE="$2"
      shift 2
      ;;
    --force)
      FORCE=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      fail_install "Unknown argument: $1"
      ;;
  esac
done

case "$TARGET" in
  plugin|global-skill|workspace-skill) ;;
  *) fail_install "Invalid --target '$TARGET'. Expected: plugin, global-skill, or workspace-skill." ;;
esac

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$SCRIPT_DIR"
HOME_DIR="${HOME_OVERRIDE:-$HOME}"

find_python() {
  if command -v python3 >/dev/null 2>&1; then
    printf 'python3'
  elif command -v python >/dev/null 2>&1; then
    printf 'python'
  else
    printf ''
  fi
}

is_excluded_relpath() {
  local rel="$1"
  local base
  base="$(basename "$rel")"

  case "$base" in
    social-preview.png|*.pyc|*.pyo|*.skill)
      return 0
      ;;
  esac

  local IFS='/'
  local part
  for part in $rel; do
    case "$part" in
      .git|__pycache__|tests|dist|docs|.gitignore|.gitattributes|.pytest_cache|node_modules|.context-pilot|.github|.claude-plugin|.codex-plugin|README.vi.md|NOTICE|CONTRIBUTING.md|SECURITY.md|install.sh|*-workspace)
        return 0
        ;;
    esac
  done
  return 1
}

copy_filtered_tree() {
  local src="$1"
  local dst="$2"
  mkdir -p "$dst"

  while IFS= read -r -d '' item; do
    local rel="${item#./}"
    if is_excluded_relpath "$rel"; then
      continue
    fi
    if [[ -d "$src/$rel" ]]; then
      mkdir -p "$dst/$rel"
    elif [[ -f "$src/$rel" ]]; then
      mkdir -p "$(dirname "$dst/$rel")"
      cp -p "$src/$rel" "$dst/$rel"
    fi
  done < <(cd "$src" && find . -mindepth 1 -print0)
}

if [[ "$TARGET" == "plugin" ]]; then
  if [[ -n "$FROM_ARCHIVE" ]]; then
    fail_install "--from-archive cannot be used with --target plugin. Use --target global-skill or --target workspace-skill."
  fi

  DEST="$HOME_DIR/.gemini/config/plugins/skill-creator"
  if [[ -e "$DEST" ]]; then
    if [[ "$FORCE" -ne 1 ]]; then
      fail_install "Destination already exists: $DEST. Re-run with --force to overwrite."
    fi
    rm -rf "$DEST"
  fi

  copy_filtered_tree "$REPO_ROOT" "$DEST"
  printf 'Installed Antigravity plugin -> %s\n' "$DEST"

  PLUGIN_JSON="$DEST/plugin.json"
  [[ -f "$PLUGIN_JSON" ]] || fail_install "Verification failed: missing $PLUGIN_JSON"

  PY_BIN="$(find_python)"
  [[ -n "$PY_BIN" ]] || fail_install "Verification failed: python3 or python is required to verify plugin.json"

  MANIFEST_INFO="$("$PY_BIN" - "$PLUGIN_JSON" <<'PY'
import json, sys
p = sys.argv[1]
try:
    with open(p, "r", encoding="utf-8") as fh:
        data = json.load(fh)
except Exception as exc:
    sys.stderr.write(f"Invalid JSON in {p}: {exc}\n")
    sys.exit(2)
name = data.get("name")
version = data.get("version")
if not name or not version:
    sys.stderr.write("plugin.json must define non-empty 'name' and 'version'\n")
    sys.exit(3)
print(f"{name}\t{version}")
PY
)" || fail_install "Verification failed: invalid plugin.json at $PLUGIN_JSON"

  PLUGIN_NAME="${MANIFEST_INFO%%$'\t'*}"
  PLUGIN_VERSION="${MANIFEST_INFO#*$'\t'}"

  SKILL_MD="$DEST/skills/skill-creator/SKILL.md"
  [[ -f "$SKILL_MD" ]] || fail_install "Verification failed: missing $SKILL_MD"

  printf "Verified plugin '%s' v%s -> %s\n" "$PLUGIN_NAME" "$PLUGIN_VERSION" "$SKILL_MD"
  exit 0
fi

if [[ "$TARGET" == "global-skill" ]]; then
  SKILLS_ROOT="$HOME_DIR/.gemini/config/skills"
else
  [[ -n "$WORKSPACE_PATH" ]] || fail_install "--workspace is required when --target workspace-skill"
  SKILLS_ROOT="$WORKSPACE_PATH/.agents/skills"
fi

if [[ -n "$FROM_ARCHIVE" && ! -f "$FROM_ARCHIVE" ]]; then
  fail_install "Archive not found: $FROM_ARCHIVE"
fi

SKILL_DEST="$SKILLS_ROOT/skill-creator"
if [[ -e "$SKILL_DEST" ]]; then
  if [[ "$FORCE" -ne 1 ]]; then
    fail_install "Destination already exists: $SKILL_DEST. Re-run with --force to overwrite."
  fi
  rm -rf "$SKILL_DEST"
fi

mkdir -p "$SKILLS_ROOT"

if [[ -n "$FROM_ARCHIVE" ]]; then
  PY_BIN="$(find_python)"
  if [[ -n "$PY_BIN" ]]; then
    "$PY_BIN" -m zipfile -e "$FROM_ARCHIVE" "$SKILLS_ROOT"
  elif command -v unzip >/dev/null 2>&1; then
    unzip -oq "$FROM_ARCHIVE" -d "$SKILLS_ROOT"
  else
    fail_install "Cannot extract archive: neither python3/python nor unzip is available."
  fi
  printf 'Unpacked %s -> %s\n' "$FROM_ARCHIVE" "$SKILL_DEST"
else
  SRC_SKILL="$REPO_ROOT/skills/skill-creator"
  [[ -d "$SRC_SKILL" ]] || fail_install "Source skill directory not found: $SRC_SKILL"
  copy_filtered_tree "$SRC_SKILL" "$SKILL_DEST"
  printf 'Installed skill -> %s\n' "$SKILL_DEST"
fi

VERIFY_MD="$SKILL_DEST/SKILL.md"
[[ -f "$VERIFY_MD" ]] || fail_install "Verification failed: missing $VERIFY_MD"
printf 'Verified: %s\n' "$VERIFY_MD"
