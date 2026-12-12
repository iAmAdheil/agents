# Skill library helpers. Sourced from ~/.zshrc.
#
# Layout:
#   ~/.agents/skills/         general skills, loaded in every project (each agent's global skills folder links here)
#   ~/.agents/skill-library/  specific skills, loaded nowhere until copied into a project
#
# In a project, skill-add makes 2 real copies of the skill (no links):
#   <project>/.agents/skills/<name>/  Codex, OpenCode and Antigravity read this folder
#   <project>/.claude/skills/<name>/  Claude Code reads this folder
# You can commit both. A copy does not include .git, .DS_Store, .venv, node_modules,
# __pycache__, or files that the skill's own .gitignore ignores.
# If you change a skill in a project, change both copies, or change the library
# copy and run skill-add -f <name> again.
#
#   skill-ls                  list library skills, and mark the ones in this project
#   skill-add [-f] <name>..   copy library skills into this project (-f: replace copies that have changes)
#   skill-rm  [-f] <name>..   remove them from this project (-f: also remove copies that have changes)

SKILL_LIBRARY="${SKILL_LIBRARY:-$HOME/.agents/skill-library}"

# Project root: the git top level, or the current folder outside git.
_skill_root() {
  local root
  root=$(git rev-parse --show-toplevel 2>/dev/null) || root=$PWD
  if [[ $root == $HOME ]]; then
    echo "skill: $HOME is not a project. Its skills folders are global. Run this inside a project." >&2
    return 1
  fi
  print -r -- $root
}

# The 2 skill folders of a project.
_skill_dirs() {  # <root>
  print -rl -- "$1/.agents/skills" "$1/.claude/skills"
}

# Local git exclude file for the project, or nothing outside git.
# Used only to remove entries that the old link-based skill-add added.
_skill_exclude() {
  local f
  f=$(git -C "$1" rev-parse --git-path info/exclude 2>/dev/null) || return 1
  [[ $f == /* ]] || f="$1/$f"
  print -r -- $f
}

_skill_unexclude() {  # <exclude file> <name>
  [[ -n $1 && -f $1 ]] && grep -qxF "/.claude/skills/$2" "$1" || return 0
  grep -vxF "/.claude/skills/$2" "$1" > "$1.tmp" && mv "$1.tmp" "$1"
}

_skill_name_ok() {
  [[ -n $1 && $1 != */* && $1 != .* ]] && return 0
  echo "skill: '$1' is not a valid skill name." >&2
  return 1
}

# Copy with checksums and times. Skip .git, .DS_Store, .venv, node_modules,
# __pycache__, and files that a .gitignore in the skill ignores.
# The rules from the skill's top-level .gitignore also keep these files in the
# project copy when --delete runs (for example a .venv made by uv sync). The
# rules of a .gitignore in a subfolder only control what is copied.
_skill_rsync() {  # <name> <rsync args>..
  local gi="$SKILL_LIBRARY/$1/.gitignore"; shift
  local -a ex=(--exclude=.git --exclude=.DS_Store --exclude=.venv --exclude=node_modules --exclude=__pycache__)
  [[ -f $gi ]] && ex+=(--exclude-from="$gi")
  rsync -rlct --filter=':- .gitignore' "${ex[@]}" "$@"
}

# True if the folder <copy> has the same files as the library copy of <name>.
# A dry run lists the changes that a copy would make. Lines that start with "."
# change only file times or modes, so they do not count.
_skill_same() {  # <name> <copy>
  [[ -d $SKILL_LIBRARY/$1 && -d $2 && ! -L $2 ]] || return 1
  local out
  out=$(_skill_rsync "$1" --dry-run --itemize-changes --delete "$SKILL_LIBRARY/$1/" "$2/" 2>&1) || return 1
  ! print -r -- "$out" | grep -qE '^([<>ch]|\*deleting)'
}

# Status of one project copy: missing, link, same, changed, or other (not in the library).
_skill_state() {  # <name> <copy>
  if [[ -L $2 ]]; then print link
  elif [[ ! -e $2 ]]; then print missing
  elif [[ ! -d $SKILL_LIBRARY/$1 ]]; then print other
  elif _skill_same "$1" "$2"; then print same
  else print changed; fi
}

skill-ls() {
  local root s d mark st line in_project=0
  local -a dirs names states
  root=$(git rev-parse --show-toplevel 2>/dev/null) || root=$PWD
  [[ $root != $HOME ]] && in_project=1
  dirs=(${(f)"$(_skill_dirs $root)"})
  echo "Library: $SKILL_LIBRARY"
  for s in "$SKILL_LIBRARY"/*(/N:t); do
    mark="  "
    if (( in_project )); then
      states=()
      for d in $dirs; do states+=$(_skill_state $s "$d/$s"); done
      if [[ ${states[1]} == same && ${states[2]} == same ]]; then mark="✔ "
      elif [[ ${states[1]} != missing || ${states[2]} != missing ]]; then mark="≠ "; fi
    fi
    echo "  $mark$s"
  done
  (( in_project )) || return 0
  echo "  (✔ in this project, both copies same as library   ≠ in this project, with changes or a missing copy)"
  names=()
  for d in $dirs; do names+=("$d"/*(N:t)); done
  names=(${(u)names})
  (( ${#names} )) || return 0
  echo "Project skills in $root:"
  for s in $names; do
    line="  $s:"
    for d in $dirs; do
      st=$(_skill_state $s "$d/$s")
      [[ $st == other ]] && st="not from the library"
      [[ $st == link ]] && st="old link (run skill-add $s)"
      line+="  ${d#$root/} $st;"
    done
    echo "${line%;}"
  done
}

skill-add() {
  local force=0
  [[ $1 == -f ]] && { force=1; shift }
  (( $# )) || { echo "usage: skill-add [-f] <name>..." >&2; return 1; }
  local root ex s d t blocked rc=0
  local -a dirs
  root=$(_skill_root) || return 1
  ex=$(_skill_exclude "$root")
  dirs=(${(f)"$(_skill_dirs $root)"})
  for s in "$@"; do
    _skill_name_ok "$s" || { rc=1; continue; }
    if [[ ! -d $SKILL_LIBRARY/$s ]]; then
      echo "skill-add: '$s' is not in $SKILL_LIBRARY" >&2; rc=1; continue
    fi
    # Check both copies first. If one copy is blocked, change neither.
    blocked=0
    for d in $dirs; do
      t="$d/$s"
      if [[ -L $t ]]; then
        :  # A link from the old skill-add. It is replaced with a copy.
      elif [[ -e $t && ! -d $t ]]; then
        echo "skill-add: $t is a file. Not replaced." >&2; blocked=1
      elif [[ -d $t ]] && (( ! force )) && ! _skill_same $s $t; then
        echo "skill-add: $t has changes that are not in the library. Not replaced. To replace it, use: skill-add -f $s" >&2
        blocked=1
      fi
    done
    (( blocked )) && { rc=1; continue; }
    for d in $dirs; do
      t="$d/$s"
      [[ -L $t ]] && rm -- "$t"
      mkdir -p "$t"
      if _skill_rsync "$s" --delete "$SKILL_LIBRARY/$s/" "$t/"; then
        echo "copied $SKILL_LIBRARY/$s -> $t"
      else
        rc=1
      fi
    done
    _skill_unexclude "$ex" "$s"
  done
  return $rc
}

skill-rm() {
  local force=0
  [[ $1 == -f ]] && { force=1; shift }
  (( $# )) || { echo "usage: skill-rm [-f] <name>..." >&2; return 1; }
  local root ex s d t found blocked rc=0
  local -a dirs
  root=$(_skill_root) || return 1
  ex=$(_skill_exclude "$root")
  dirs=(${(f)"$(_skill_dirs $root)"})
  for s in "$@"; do
    _skill_name_ok "$s" || { rc=1; continue; }
    # Check both copies first. If one copy is blocked, remove neither.
    found=0; blocked=0
    for d in $dirs; do
      t="$d/$s"
      if [[ -L $t ]]; then
        found=1
      elif [[ -e $t ]]; then
        found=1
        if (( ! force )) && ! _skill_same $s $t; then
          echo "skill-rm: $t has changes that are not in the library, or the skill is not in the library. Not removed. To remove it, use: skill-rm -f $s" >&2
          blocked=1
        fi
      fi
    done
    (( found )) || { echo "skill-rm: '$s' is not in this project." >&2; rc=1; continue; }
    (( blocked )) && { rc=1; continue; }
    for d in $dirs; do
      t="$d/$s"
      if [[ -L $t ]]; then rm -- "$t"
      elif [[ -e $t ]]; then rm -rf -- "$t"; fi
    done
    _skill_unexclude "$ex" "$s"
    echo "removed $s"
  done
  for d in $dirs; do rmdir "$d" 2>/dev/null; done
  return $rc
}

# Tab completion: library names for skill-add, project skill names for skill-rm.
_skill_add_complete() { compadd -- "$SKILL_LIBRARY"/*(/N:t) }
_skill_rm_complete() {
  local root d; local -a names
  root=$(git rev-parse --show-toplevel 2>/dev/null) || root=$PWD
  for d in ${(f)"$(_skill_dirs $root)"}; do names+=("$d"/*(N:t)); done
  compadd -- ${(u)names}
}
if (( $+functions[compdef] )); then
  compdef _skill_add_complete skill-add
  compdef _skill_rm_complete skill-rm
fi
