#!/usr/bin/env bash
# Set up ~/.agents on this machine (macOS or Linux). You can run it again at any time.
#
#   git clone https://github.com/iAmAdheil/agents.git ~/.agents
#   ~/.agents/setup.sh
#
# Steps:
#   1. Check the system requirements. This script never installs them. If one is
#      missing, it lists the missing ones with an example install command, and stops
#      before it changes anything. Install them yourself, then run it again.
#   2. Link each agent's config folder to ~/.agents (~/.claude, ~/.claude.json,
#      ~/.codex, ~/.config/opencode, ~/.gemini). An existing folder is moved to
#      <name>.backup-<time>, never deleted.
#   3. Clone the public skill-library repo into ~/.agents/skill-library (a separate repo).
#   4. Link the agents-mcp command into ~/.local/bin.
#   5. Install the Claude Code plugins that settings.json turns on.
#   6. Write the global MCP servers into each agent (agents-mcp sync).
#
# Options:
#   --no-plugins   skip step 5
#   --no-mcp       skip step 6
#   -h, --help     show this help

# This script needs bash. "sh setup.sh" starts another shell (dash on Debian and Ubuntu),
# which stops with an error that does not tell you why.
if [ -z "${BASH_VERSION:-}" ]; then
  echo "setup.sh: run this script with bash: bash setup.sh, or ~/.agents/setup.sh" >&2
  exit 2
fi

set -euo pipefail

AGENTS="$HOME/.agents"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
ORIG_PATH="$PATH"
DO_PLUGINS=1
DO_MCP=1

while [ $# -gt 0 ]; do
  case "$1" in
    --no-plugins) DO_PLUGINS=0 ;;
    --no-mcp) DO_MCP=0 ;;
    -h|--help) awk 'NR == 1 { next } /^#/ { sub(/^# ?/, ""); print; next } { exit }' "$0"; exit 0 ;;
    *) echo "setup.sh: unknown option: $1 (see --help)" >&2; exit 2 ;;
  esac
  shift
done

step() { printf '\n==> %s\n' "$*"; }
info() { printf '    %s\n' "$*"; }
warn() { printf 'WARNING: %s\n' "$*" >&2; }
die()  { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
have() { command -v "$1" >/dev/null 2>&1; }
timestamp() { date +%Y%m%d-%H%M%S; }

# With sudo, HOME is often /root, and the links and files belong to root.
if [ "$(id -u)" -eq 0 ] && [ -n "${SUDO_USER:-}" ]; then
  die "Do not run this script with sudo. Run it as your own user: ~/.agents/setup.sh. It does not need sudo."
fi

# The links use relative paths such as .agents/claude/config, so the repo must be at ~/.agents.
if [ ! -d "$AGENTS" ] || [ "$(cd "$AGENTS" && pwd -P)" != "$SCRIPT_DIR" ]; then
  die "This repo must be at $AGENTS. Clone it there: git clone <repo url> ~/.agents, then run ~/.agents/setup.sh"
fi

# Find tools that the login shell adds to PATH (Homebrew, nvm, ~/.local/bin).
export PATH="$HOME/.local/bin:$PATH"
for b in /opt/homebrew/bin/brew /usr/local/bin/brew /home/linuxbrew/.linuxbrew/bin/brew; do
  if ! have brew && [ -x "$b" ]; then eval "$("$b" shellenv)"; fi
done
# rulesync (agents-mcp sync) needs Node.js 22 or later. Older versions fail.
node_ok() {
  local v
  have npx || return 1
  v="$(node -p 'process.versions.node.split(".")[0]' 2>/dev/null)" || return 1
  [ "${v:-0}" -ge 22 ] 2>/dev/null
}
load_nvm() {  # Use an installed nvm when PATH has no Node.js 22 or later. It never installs anything.
  export NVM_DIR="${NVM_DIR:-$HOME/.nvm}"
  if ! node_ok && [ -s "$NVM_DIR/nvm.sh" ]; then
    # nvm.sh does not work with "set -eu". Load the default Node.js version, also
    # when the current folder has an .nvmrc file.
    set +eu
    . "$NVM_DIR/nvm.sh" --no-use
    nvm use --silent default >/dev/null 2>&1
    set -eu
  fi
}
load_nvm

# ---------------------------------------------------------------------------
# 1. System requirements (check only: this script never installs them)
# ---------------------------------------------------------------------------
step "Check system requirements"

PM=""   # only for the example install commands
if have brew; then PM=brew
elif have apt-get; then PM=apt
elif have dnf; then PM=dnf
elif have pacman; then PM=pacman
elif [ "$(uname -s)" = Darwin ]; then PM=brew
fi

python_ok() { have python3 && python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))' 2>/dev/null; }

# name | why it is needed | check
REQS=(
  "git|clone and update this repo|have git"
  "python3|the agents-mcp command (Python 3.9 or later)|python_ok"
  "node|rulesync for agents-mcp (Node.js 22 or later)|node_ok"
  "jq|the Claude Code status line|have jq"
  "rsync|skill-add, and setup.sh backups|have rsync"
  "tmux|CAO agent sessions|have tmux"
  "uv|installs CAO, and Python tools of some skills|have uv"
  "cao|the cao-ops-mcp MCP server (cli-agent-orchestrator)|have cao-ops-mcp-server"
)

hint() {  # <requirement> -> an example install command. This script does not run it.
  local pkg=$1 found="not found"
  case "$1" in
    node)
      if have node; then found="$(node --version 2>/dev/null || echo "unknown version")"; fi
      echo "install or select it with your Node.js manager, e.g. nvm, fnm, volta (found: $found)"
      return ;;
    cao) echo "uv tool install cli-agent-orchestrator"; return ;;
    uv) if [ "$PM" != brew ]; then echo "curl -LsSf https://astral.sh/uv/install.sh | sh"; return; fi ;;
    python3) case "$PM" in brew|pacman) pkg=python ;; esac ;;
  esac
  case "$PM" in
    brew) echo "brew install $pkg" ;;
    apt) echo "sudo apt-get install $pkg" ;;
    dnf) echo "sudo dnf install $pkg" ;;
    pacman) echo "sudo pacman -S $pkg" ;;
    *) echo "install $pkg with your package manager" ;;
  esac
}

MISSING=()
for entry in "${REQS[@]}"; do
  IFS='|' read -r name why check <<<"$entry"
  if eval "$check"; then info "ok: $name"; else MISSING+=("$name|$why"); fi
done

if [ ${#MISSING[@]} -gt 0 ]; then
  printf '\n'
  warn "Some system requirements are missing. This script does not install them."
  printf '    Install them yourself, open a new shell, then run this script again.\n' >&2
  printf '    The commands are examples. Nothing was changed on this machine.\n\n' >&2
  for m in "${MISSING[@]}"; do
    IFS='|' read -r name why <<<"$m"
    printf '      %-8s %-52s %s\n' "$name" "$why" "$(hint "$name")" >&2
  done
  if [ "$(uname -s)" = Darwin ] && ! have brew; then
    printf '\n    Homebrew is not installed. To use the brew commands, install it first: https://brew.sh\n' >&2
  fi
  exit 1
fi
info "All requirements are installed."

# ---------------------------------------------------------------------------
# 2. Agent config links
# ---------------------------------------------------------------------------
step "Link agent config folders to ~/.agents"

same_place() { [ -e "$1" ] && [ -e "$2" ] && [ "$(cd "$1" 2>/dev/null && pwd -P)" = "$(cd "$2" 2>/dev/null && pwd -P)" ]; }

link_dir() {  # <link path> <relative target> <absolute target>
  local link=$1 rel=$2 abs=$3 backup
  mkdir -p "$abs"
  if [ -L "$link" ]; then
    if [ "$(readlink "$link")" = "$rel" ] || same_place "$link" "$abs"; then
      info "ok: $link -> $rel"; return
    fi
    rm "$link"   # a link to some other place. A link holds no data.
  elif [ -e "$link" ]; then
    backup="$link.backup-$(timestamp)"
    mv "$link" "$backup"
    info "moved the old $link to $backup"
    if [ -d "$backup" ]; then
      # Keep logins and history from the old folder. Files from the repo win.
      rsync -a --ignore-existing "$backup/" "$abs/"
      info "copied the files that ~/.agents does not have from $backup"
    fi
  fi
  mkdir -p "$(dirname "$link")"
  ln -s "$rel" "$link"
  info "linked $link -> $rel"
}

link_file() {  # <link path> <relative target> <absolute target>
  local link=$1 rel=$2 abs=$3 backup
  mkdir -p "$(dirname "$abs")"
  if [ -L "$link" ]; then
    if [ "$(readlink "$link")" = "$rel" ]; then info "ok: $link -> $rel"; return; fi
    rm "$link"
  elif [ -e "$link" ]; then
    # A file goes into the repo folder. A folder or a second file goes to a backup.
    if [ -f "$link" ] && [ ! -e "$abs" ]; then
      mv "$link" "$abs"
      info "moved the old $link into ~/.agents (git ignores it)"
    else
      backup="$link.backup-$(timestamp)"
      mv "$link" "$backup"
      info "moved the old $link to $backup"
    fi
  fi
  # The file gets secrets from agents-mcp sync. Only the user can read it.
  [ -e "$abs" ] || echo '{}' > "$abs"
  chmod 600 "$abs"
  ln -s "$rel" "$link"
  info "linked $link -> $rel"
}

link_dir  "$HOME/.claude"          ".agents/claude/config"      "$AGENTS/claude/config"
link_file "$HOME/.claude.json"     ".agents/claude/.claude.json" "$AGENTS/claude/.claude.json"
link_dir  "$HOME/.codex"           ".agents/codex/config"       "$AGENTS/codex/config"
link_dir  "$HOME/.config/opencode" "../.agents/opencode/config" "$AGENTS/opencode/config"
link_dir  "$HOME/.gemini"          ".agents/gemini/config"      "$AGENTS/gemini/config"

# Antigravity writes the folders that you trust into its settings file, so git does not
# track that file. A new machine starts from the shared settings in the repo.
AGY_SETTINGS="gemini/config/antigravity-cli/settings.json"
if [ -e "$AGENTS/$AGY_SETTINGS" ]; then
  info "ok: $AGY_SETTINGS"
else
  mkdir -p "$(dirname "$AGENTS/$AGY_SETTINGS")"
  cp "$AGENTS/gemini/antigravity-settings.json" "$AGENTS/$AGY_SETTINGS"
  info "made $AGY_SETTINGS from gemini/antigravity-settings.json"
fi

# ---------------------------------------------------------------------------
# 3. Skill library (separate repo)
# ---------------------------------------------------------------------------
step "Skill library (~/.agents/skill-library)"
LIB="$AGENTS/skill-library"
if [ -z "${SKILL_LIBRARY_URL:-}" ]; then
  # Same owner and protocol as the agents repo: .../agents(.git) -> .../skill-library.git
  origin="$(git -C "$AGENTS" remote get-url origin 2>/dev/null || true)"
  case "$origin" in
    */agents.git|*/agents) SKILL_LIBRARY_URL="${origin%/agents*}/skill-library.git" ;;
    *) SKILL_LIBRARY_URL="https://github.com/iAmAdheil/skill-library.git" ;;
  esac
fi
if [ -d "$LIB/.git" ]; then
  info "ok: $LIB is a git repo ($(git -C "$LIB" remote get-url origin 2>/dev/null || echo 'no remote'))"
elif [ -e "$LIB" ]; then
  warn "$LIB exists, but it is not a git repo. Not changed. Move it away, then run this script again to clone $SKILL_LIBRARY_URL."
elif git clone -q "$SKILL_LIBRARY_URL" "$LIB"; then
  info "cloned $SKILL_LIBRARY_URL -> $LIB"
else
  warn "Could not clone $SKILL_LIBRARY_URL. Check the network and the URL (set SKILL_LIBRARY_URL to use another one), then run this script again."
fi

# ---------------------------------------------------------------------------
# 4. Commands
# ---------------------------------------------------------------------------
step "Link commands into ~/.local/bin"
mkdir -p "$HOME/.local/bin"
for cmd in agents-mcp; do
  link="$HOME/.local/bin/$cmd"
  rel="../../.agents/bin/$cmd"
  if [ -L "$link" ] && [ "$(readlink "$link")" = "$rel" ]; then
    info "ok: $link"
  else
    if [ -e "$link" ] || [ -L "$link" ]; then
      backup="$link.backup-$(timestamp)"
      mv "$link" "$backup"; info "moved the old $link to $backup"
    fi
    ln -s "$rel" "$link"; info "linked $link -> $rel"
  fi
done

# ---------------------------------------------------------------------------
# 5. Claude Code plugins
# ---------------------------------------------------------------------------
step "Claude Code plugins"
if [ "$DO_PLUGINS" -ne 1 ]; then
  info "skipped (--no-plugins)"
elif ! have claude; then
  info "Claude Code is not installed. Install it, then run this script again to get the plugins."
else
  # Lines from settings.json: "market <name> <owner/repo>" and "plugin <plugin@market>".
  wanted="$(python3 - "$AGENTS/claude/config/settings.json" <<'EOF'
import json, sys
s = json.load(open(sys.argv[1]))
for name, m in (s.get("extraKnownMarketplaces") or {}).items():
    src = m.get("source", {})
    if src.get("source") == "github" and src.get("repo"):
        print("market", name, src["repo"])
for pid, on in (s.get("enabledPlugins") or {}).items():
    if on:
        print("plugin", pid)
EOF
)"
  have_markets="$(claude plugin marketplace list --json 2>/dev/null | python3 -c 'import json,sys; [print(m["name"]) for m in json.load(sys.stdin)]' 2>/dev/null || true)"
  have_plugins="$(claude plugin list --json 2>/dev/null | python3 -c 'import json,sys; [print(p["id"]) for p in json.load(sys.stdin)]' 2>/dev/null || true)"
  while read -r kind a b; do
    [ -n "$kind" ] || continue
    if [ "$kind" = market ]; then
      if printf '%s\n' "$have_markets" | grep -qxF "$a"; then info "ok: marketplace $a"
      else info "add marketplace $a ($b)"; claude plugin marketplace add "$b" || warn "could not add marketplace $a"; fi
    else
      if printf '%s\n' "$have_plugins" | grep -qxF "$a"; then info "ok: plugin $a"
      else info "install plugin $a"; claude plugin install "$a" || warn "could not install plugin $a"; fi
    fi
  done <<<"$wanted"
fi

# ---------------------------------------------------------------------------
# 6. Global MCP servers
# ---------------------------------------------------------------------------
step "Global MCP servers (agents-mcp sync)"
if [ "$DO_MCP" -ne 1 ]; then
  info "skipped (--no-mcp)"
else
  # The MCP servers need secrets such as GITHUB_MCP_PAT. They are in ~/.zshrc.local (not in git).
  rc=0
  if [ -f "$HOME/.zshrc.local" ] && have zsh; then
    # A syntax error stops the file before it sets all variables. Do not show the
    # error here, because the line can hold a secret.
    if ! zsh -n "$HOME/.zshrc.local" >/dev/null 2>&1; then
      warn "~/.zshrc.local has a syntax error, so some variables can be missing. To see the error, run: zsh -n ~/.zshrc.local"
    fi
    zsh -c 'source "$HOME/.zshrc.local" >/dev/null 2>&1; exec "$HOME/.agents/bin/agents-mcp" sync --scope global' || rc=$?
  else
    "$AGENTS/bin/agents-mcp" sync --scope global || rc=$?
  fi
  if [ "$rc" -ne 0 ]; then
    warn "agents-mcp sync did not complete. Read the error above. If variables are missing, add them to ~/.zshrc.local (see README.md). Then run: agents-mcp sync --scope global"
  fi
fi

# ---------------------------------------------------------------------------
# Checks and next steps
# ---------------------------------------------------------------------------
step "Checks"
case ":$ORIG_PATH:" in
  *":$HOME/.local/bin:"*) info "ok: ~/.local/bin is in PATH" ;;
  *) warn "~/.local/bin is not in PATH. Add it in your shell config, so that agents-mcp and cao work." ;;
esac
if grep -qs 'skill-library/skill-tools.zsh' "$HOME/.zshrc"; then
  info "ok: ~/.zshrc loads skill-ls, skill-add and skill-rm"
else
  warn "~/.zshrc does not load the skill commands. Add this line to it:"
  printf '      source "$HOME/.agents/skill-library/skill-tools.zsh"\n' >&2
fi
missing_agents=""
for a in claude codex opencode agy; do have "$a" || missing_agents="$missing_agents $a"; done
if [ -n "$missing_agents" ]; then
  info "Agents that are not installed:$missing_agents. Their config is linked, so install the ones you use."
fi

step "Done. Next steps"
info "1. Log in to each agent that you use (claude, codex, opencode, agy)."
info "2. If step 6 showed missing variables, add them to ~/.zshrc.local, then run: agents-mcp sync --scope global"
info "3. Skills set up their own tools the first time you use them (Playwright, Firecrawl, Lazyweb, Excalidraw renderer, Agent Reach, Bruno)."
