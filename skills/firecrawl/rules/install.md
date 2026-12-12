---
name: firecrawl-cli-installation
description: |
  Install the official Firecrawl CLI and handle authentication.
  Package: https://www.npmjs.com/package/firecrawl-cli
  Source: https://github.com/firecrawl/cli
  Docs: https://docs.firecrawl.dev/sdks/cli
---

# Firecrawl CLI Installation

## Setup on a new machine

The sub-skills are already in `~/.agents/skills/firecrawl/`. Install only the
CLI, then log in.

```bash
npm install -g firecrawl-cli@latest   # needs Node.js and npm
firecrawl login --browser             # the user logs in in the browser
```

Do not run these commands. They install skills into `~/.agents/skills`, and
they can change the MCP servers and the web tool settings of each agent:

- `firecrawl init` or `npx firecrawl-cli init` (about 20 skills)
- `firecrawl -y` (the same as `firecrawl init --all --browser`)
- `firecrawl setup` without a skill name, or with `core`, `skills`, `build` or
  `workflows`
- `firecrawl launch <agent>` (it installs skills for that agent; with
  `--skip-skills` it does not)

All other commands (`search`, `scrape`, `login`, `--status`, `firecrawl` with no
arguments, and the others) do not install skills. The update message only
shows a command. It does not run it. To add one sub-skill, use the steps in "Skills that are
not installed" in `../SKILL.md`.

The CLI keeps its login in its own folder (`~/Library/Application
Support/firecrawl-cli/` on macOS). This folder is not in git.

**Updates:** `npm update -g firecrawl-cli`. The sub-skill guides do not update
with the CLI.

## Verify

First check status:

```bash
firecrawl --status
```

`--status` shows auth state, concurrency (max parallel jobs — run parallel operations up to that limit), and remaining API credits.

Then run one small real request to prove install, auth, and output all work:

```bash
mkdir -p .firecrawl
firecrawl scrape "https://firecrawl.dev" -o .firecrawl/install-check.md
```

The install is healthy when both commands succeed.

## Authentication

Authenticate using the built-in login flow:

```bash
firecrawl login --browser
```

This opens the browser for OAuth authentication. Credentials are stored securely by the CLI.

### Auth and credit errors are terminal

An `Unauthorized: Invalid token` or insufficient-credits error is terminal for that call: verify config once with `firecrawl --status`, then report the blocking reason and stop. Retrying the same call yields the same error.

### If authentication fails

Ask the user how they'd like to authenticate:

1. **Login with browser (Recommended)** - Run `firecrawl login --browser`
2. **Enter API key manually** - Run `firecrawl login --api-key "<key>"` with a key from firecrawl.dev

If you cannot obtain a key and the user cannot sign up, search, scrape, and interact still work without an API key on the keyless free tier (rate-limited). Commands that need an account — `crawl`, `map`, `download`, `agent`, `monitor`, `credit-usage`, and the feedback commands — prompt an interactive login when no credentials are set. Browser login or an API key remains preferred for the best results. See [agent onboarding](https://www.firecrawl.dev/agent-onboarding/SKILL.md) for the full set of onboarding paths.

### Command not found

If `firecrawl` is not found after installation:

1. Ensure npm global bin is in PATH
2. Try: `npx firecrawl-cli@latest --version`
3. Reinstall: `npm install -g firecrawl-cli@latest`
