#!/usr/bin/env bash
# Set up ~/.agents on this machine (macOS or Linux). You can run it again at any time.
#
#   git clone https://github.com/iAmAdheil/agents.git ~/.agents
#   ~/.agents/setup.sh
#
# Steps:
#   1. Find missing system requirements. If some are missing, show a warning,
#      list what it will install, and ask before it installs anything.
#      The script never installs Node.js. Install Node.js 22 or later yourself
#      (with nvm, fnm, volta, or your package manager) before you run it.
#   2. Link each agent's config folder to ~/.agents (~/.claude, ~/.claude.json,
#      ~/.codex, ~/.config/opencode, ~/.gemini). An existing folder is moved to
#      <name>.backup-<time>, never deleted.
#   3. Clone the public skill-library repo into ~/.agents/skill-library (a separate repo).
#   4. Link the agents-mcp command into ~/.local/bin.
#   5. Install the Claude Code plugins that settings.json turns on.
#   6. Write the global MCP servers into each agent (agents-mcp sync).
#
# Options:
#   -y, --yes      install missing requirements without a question
#   --no-plugins   skip step 5
#   --no-mcp       skip step 6
#   -h, --help     show this help

set -euo pipefail

AGENTS="$HOME/.agents"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
ORIG_PATH="$PATH"
YES=0
DO_PLUGINS=1
DO_MCP=1

while [ $# -gt 0 ]; do
  case "$1" in
    -y|--yes) YES=1 ;;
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
# 1. System requirements
# ---------------------------------------------------------------------------
step "Check system requirements"

OS="$(uname -s)"
PM=""
if have brew; then PM=brew
elif have apt-get; then PM=apt
elif have dnf; then PM=dnf
elif have pacman; then PM=pacman
fi

SUDO=""
if [ "$PM" != brew ] && [ -n "$PM" ] && [ "$(id -u)" -ne 0 ]; then
  if have sudo; then SUDO="sudo"; else SUDO="__none__"; fi
fi

python_ok() { have python3 && python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))' 2>/dev/null; }

# name | why it is needed | check. The script installs them in this order (cao needs uv).
REQS=(
  "curl|downloads the uv installer|have curl"
  "git|clone and update this repo|have git"
  "python3|the agents-mcp command (Python 3.9 or later)|python_ok"
  "node|rulesync for agents-mcp (Node.js 22 or later)|node_ok"
  "jq|the Claude Code status line|have jq"
  "rsync|skill-add, and setup.sh backups|have rsync"
  "tmux|CAO agent sessions|have tmux"
  "uv|installs CAO, and Python tools of some skills|have uv"
  "cao|the cao-ops-mcp MCP server (cli-agent-orchestrator)|have cao-ops-mcp-server"
)

pkg_name() {  # <requirement> -> package name for $PM, or empty
  case "$PM:$1" in
    brew:python3) echo python ;;
    pacman:python3) echo python ;;
    apt:uv|dnf:uv) echo "" ;;           # not in these package lists: use the official installer
    *:cao) echo "" ;;
    *:node) echo "" ;;                  # the user installs Node.js: see MANUAL below
    *) echo "$1" ;;
  esac
}

install_cmd() {  # <requirement> -> the command that installs it
  local r=$1 pkg
  if [ "$r" = cao ]; then echo "uv tool install cli-agent-orchestrator"; return; fi
  pkg="$(pkg_name "$r")"
  if [ "$r" = uv ] && [ -z "$pkg" ]; then echo "curl -LsSf https://astral.sh/uv/install.sh | sh"; return; fi
  if [ "$r" = node ]; then echo ""; return; fi
  case "$PM" in
    brew) echo "brew install $pkg" ;;
    apt) echo "$SUDO apt-get install -y $pkg" ;;
    dnf) echo "$SUDO dnf install -y $pkg" ;;
    pacman) echo "$SUDO pacman -S --needed --noconfirm $pkg" ;;
    *) echo "" ;;
  esac
}

# MANUAL: the requirements that this script never installs (Node.js).
MANUAL="node"
MISSING=()
for entry in "${REQS[@]}"; do
  IFS='|' read -r name why check <<<"$entry"
  if eval "$check"; then info "ok: $name"; else MISSING+=("$name|$why"); fi
done

# Stop before any question or install when a manual requirement is missing.
for m in "${MISSING[@]+"${MISSING[@]}"}"; do
  case " $MANUAL " in *" ${m%%|*} "*) ;; *) continue ;; esac
  found="not found"
  if have node; then found="$(node --version 2>/dev/null || echo "unknown version") at $(command -v node)"; fi
  die "Node.js 22 or later is necessary (rulesync, for agents-mcp sync). Found: $found.
       This script does not install Node.js. Install or select Node.js 22 or later with
       your Node.js manager (for example nvm, fnm, volta, or your package manager),
       open a new shell, then run this script again. Nothing was installed."
done

if [ ${#MISSING[@]} -eq 0 ]; then
  info "All requirements are installed."
else
  if [ "$OS" = Darwin ] && [ "$PM" != brew ]; then
    die "Homebrew is not installed. Install it from https://brew.sh, then run this script again."
  fi
  if [ -z "$PM" ]; then
    printf '\n'; warn "No known package manager (brew, apt-get, dnf, pacman). Install these yourself, then run this script again:"
    for m in "${MISSING[@]}"; do IFS='|' read -r name why <<<"$m"; printf '      %-8s %s\n' "$name" "$why" >&2; done
    exit 1
  fi
  if [ "$SUDO" = "__none__" ]; then
    die "Some requirements are missing, and sudo is not available. Run this script as root, or install them yourself."
  fi

  printf '\n'
  warn "These system requirements are missing. This script will install them on this machine:"
  for m in "${MISSING[@]}"; do
    IFS='|' read -r name why <<<"$m"
    printf '      %-8s %-48s %s\n' "$name" "$why" "$(install_cmd "$name")" >&2
  done
  uses_sudo=0
  for m in "${MISSING[@]}"; do
    case "$(install_cmd "${m%%|*}")" in sudo\ *) uses_sudo=1 ;; esac
  done
  [ "$uses_sudo" -eq 1 ] && info "Some commands use sudo and can ask for your password."

  if [ "$YES" -ne 1 ]; then
    if [ ! -t 0 ]; then
      die "No terminal to ask for permission. Run again with --yes to install them, or install them yourself."
    fi
    printf 'Install them now? [y/N] '
    read -r answer || answer=""
    case "$answer" in
      y|Y|yes|YES) ;;
      *) die "Nothing was installed. Install them yourself, then run this script again." ;;
    esac
  fi

  # sudo cannot ask for a password when there is no terminal.
  if [ "$uses_sudo" -eq 1 ] && [ ! -t 0 ] && ! sudo -n true 2>/dev/null; then
    die "Some installs need sudo, and sudo needs a password, but there is no terminal to ask for it. Run this script in a terminal."
  fi

  # MISSING has the order of REQS.
  apt_updated=0
  for m in "${MISSING[@]}"; do
    name="${m%%|*}"
    cmd="$(install_cmd "$name")"
    case "$cmd" in
      *"apt-get install"*)
        if [ "$apt_updated" -eq 0 ]; then $SUDO apt-get update || die "apt-get update failed."; apt_updated=1; fi ;;
    esac
    info "install $name: $cmd"
    bash -c "$cmd" || die "Could not install $name. Install it yourself, then run this script again."
    export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
    hash -r
  done

  # Check again. An install can complete and still not put the command in PATH.
  still=""
  for entry in "${REQS[@]}"; do
    IFS='|' read -r name why check <<<"$entry"
    eval "$check" || still="$still $name"
  done
  [ -z "$still" ] || die "These requirements are still missing after the install:$still. Install them yourself, then run this script again."
fi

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
    # Keep logins and history from the old folder. Files from the repo win.
    rsync -a --ignore-existing "$backup/" "$abs/"
    info "copied the files that ~/.agents does not have from $backup"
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
  elif [ -f "$link" ]; then
    if [ ! -e "$abs" ]; then
      mv "$link" "$abs"
      info "moved the old $link into ~/.agents (git ignores it)"
    else
      backup="$link.backup-$(timestamp)"
      mv "$link" "$backup"
      info "moved the old $link to $backup"
    fi
  fi
  [ -e "$abs" ] || echo '{}' > "$abs"
  ln -s "$rel" "$link"
  info "linked $link -> $rel"
}

link_dir  "$HOME/.claude"          ".agents/claude/config"      "$AGENTS/claude/config"
link_file "$HOME/.claude.json"     ".agents/claude/.claude.json" "$AGENTS/claude/.claude.json"
link_dir  "$HOME/.codex"           ".agents/codex/config"       "$AGENTS/codex/config"
link_dir  "$HOME/.config/opencode" "../.agents/opencode/config" "$AGENTS/opencode/config"
link_dir  "$HOME/.gemini"          ".agents/gemini/config"      "$AGENTS/gemini/config"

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
      mv "$link" "$link.backup-$(timestamp)"; info "moved the old $link to $link.backup-*"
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
    zsh -c 'source "$HOME/.zshrc.local" >/dev/null 2>&1; exec "$HOME/.agents/bin/agents-mcp" sync --scope global' || rc=$?
  else
    "$AGENTS/bin/agents-mcp" sync --scope global || rc=$?
  fi
  if [ "$rc" -ne 0 ]; then
    warn "agents-mcp sync did not complete. Add the missing variables to ~/.zshrc.local (see README.md), then run: agents-mcp sync --scope global"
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
