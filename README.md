# agents

The config of all my coding agents in one place: Claude Code, Codex, OpenCode and Antigravity. It holds their instructions, rules, skills and MCP server lists. Secrets and runtime state stay out of git.

## Set up a new machine

```bash
git clone https://github.com/iAmAdheil/agents.git ~/.agents
~/.agents/setup.sh
```

The repo must be at `~/.agents`, because the links use paths relative to the home folder. `setup.sh` works on macOS and Linux, and you can run it again at any time. It does these steps:

1. **Requirements.** It checks for git, python3, Node.js 22 or later (npx), jq, rsync, tmux, uv and CAO (`cao-ops-mcp-server`). **The script never installs them.** If one is missing, it lists the missing ones with an example install command for your package manager, and stops before it changes anything. Install them yourself, open a new shell, then run the script again. For Node.js, use your own Node.js manager (for example nvm, fnm, volta, or your package manager). If nvm is installed, the script uses the nvm default version.
2. **Links.** It links each agent's config folder to this repo. If a real folder is already there, the script moves it to `<name>.backup-<time>` and copies the files that this repo does not have (logins, history) into the repo folder. It never deletes the old folder. If Antigravity has no settings file, the script copies `gemini/antigravity-settings.json` to `gemini/config/antigravity-cli/settings.json`.
3. **Skill library.** It clones the separate, public [skill-library](https://github.com/iAmAdheil/skill-library) repo into `~/.agents/skill-library`. If that folder is already there, it does not change it.
4. **Commands.** It links `agents-mcp` into `~/.local/bin`.
5. **Claude Code plugins.** It adds the marketplaces and installs the plugins that `claude/config/settings.json` turns on. `--no-plugins` skips this step.
6. **MCP servers.** It runs `agents-mcp sync --scope global`, which writes the global MCP servers into each agent's config. `--no-mcp` skips this step.

After the script:

- Log in to each agent that you use.
- Put the secrets in `~/.zshrc.local` (not in git), then run `agents-mcp sync --scope global` again if step 6 showed missing variables.

| Variable | Used by |
|---|---|
| `GITHUB_MCP_PAT` | global MCP server `github` |
| `LAZYWEB_TOKEN` | project MCP server `lazyweb` (only in projects that add it) |
| `SENTRY_ACCESS_TOKEN` | project MCP server `sentry` (only in projects that add it) |

## Layout

| Path | Contents | Linked from |
|---|---|---|
| `AGENTS.md` | Global instructions for all agents | `codex/config/AGENTS.md`, `opencode/config/AGENTS.md`, `gemini/config/AGENTS.md` |
| `rules/` | Rules that agents read when a task needs them | `claude/config/rules` |
| `skills/` | Skills that every agent loads in every project | `skills` in each agent config folder |
| `skill-library/` | Skills for some projects only. A separate public repo ([skill-library](https://github.com/iAmAdheil/skill-library)) that `setup.sh` clones. Git in this repo ignores it | |
| `.mcp.json` | Global MCP servers, with `${VAR}` placeholders | |
| `.mcp.project.json` | Catalog of project MCP servers, with `${VAR}` placeholders | |
| `bin/agents-mcp` | Adds MCP servers and writes them into each agent | `~/.local/bin/agents-mcp` |
| `claude/config/` | Claude Code config | `~/.claude` |
| `claude/.claude.json` | Claude Code state and MCP servers (not in git) | `~/.claude.json` |
| `codex/config/` | Codex config | `~/.codex` |
| `opencode/config/` | OpenCode config | `~/.config/opencode` |
| `gemini/config/` | Antigravity config | `~/.gemini` |
| `gemini/antigravity-settings.json` | Antigravity settings for a new machine. Git does not track the live file (`gemini/config/antigravity-cli/settings.json`), because Antigravity writes the folders that you trust into it | |

## MCP servers

`agents-mcp` keeps the server lists in `.mcp.json` (global) and `.mcp.project.json` (catalog for projects). The sources hold `${VAR}` placeholders. `agents-mcp sync` writes the real values into each agent's config file. These files are not in git:

- `claude/.claude.json`
- `codex/config/config.toml`
- `opencode/config/opencode.jsonc`
- `gemini/config/config/mcp_config.json`

```bash
agents-mcp list
agents-mcp add                      # asks: global or project
agents-mcp sync --scope global
agents-mcp sync --scope project     # in a project folder
```

## Skills in projects

`~/.zshrc` loads `skill-library/skill-tools.zsh` (from the skill-library repo):

```bash
skill-ls                 # library skills, and the ones in this project
skill-add <name>         # copy into <project>/.claude/skills and <project>/.agents/skills
skill-rm <name>          # remove both copies
```

Both copies are real folders, so you can commit them in the project.

## What is not in git

The `.gitignore` uses an allow list for the agent folders. Git ignores all files in them except the config files that it names. Logins, tokens, sessions, history, caches and plugin downloads stay on each machine. If an agent writes a new config file that you want to keep, add it to `.gitignore` with `!`.
