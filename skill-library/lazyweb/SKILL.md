---
name: lazyweb
description: Use Lazyweb to find real product evidence, improve conversion, and turn research into clear product decisions.
router-exclude: true
allowed-tools:
  - Bash
  - Read
  - AskUserQuestion
---

# Lazyweb

This skill routes. It carries no schemas, scoring rules, taxonomies, or product
logic. Use the live Lazyweb MCP tool list as the source of truth for those.

Only this router is installed as a skill. The inner skills are NOT registered,
so the Skill tool cannot invoke them. Load one with the Read tool, using the
path in the table below. `$LW` means
`~/.lazyweb/repos/lazyweb-skill/skills`.

Lazyweb is set up on first use, not by the machine setup script. If the inner
skills, the MCP tools, or the browser are missing, follow "Setup" below before
you route.

Do not run the Lazyweb installer (`install.sh`, `./setup` in the repo root, or
the `lazyweb-update` skill), even if the MCP server suggests it. The installer
adds `lazyweb` as a global MCP server to every agent and writes skills into
the shared `~/.agents/skills` folder. This setup keeps `lazyweb` project-only.

## How to route

1. Match the user's request to a row in the table.
2. **Confirm the choice with the user before you do any work.** Name the skill
   you picked, say in one line what it will do, and wait for the user to agree.
   Use AskUserQuestion when two or more rows fit, or when no row is a clear
   match. Do not read an inner skill, call a data-bearing MCP tool, or start
   the task until the user confirms.
3. Read the inner skill's `SKILL.md` with the Read tool.
4. Follow that skill.

Skip the confirmation step only when the user named the skill themselves.

## Skills

| Skill | Use when the user wants to | Path |
|---|---|---|
| `lazyweb-search-screens` | See real product screens and UI patterns before making a design or conversion decision | `$LW/lazyweb-search-screens/SKILL.md` |
| `lazyweb-search-flows` | Study a complete multi-step journey — onboarding, checkout, paywall, signup, cancellation | `$LW/lazyweb-search-flows/SKILL.md` |
| `lazyweb-search-experiments` | See how other products tested pricing, trials, paywalls, or monetization, with the result | `$LW/lazyweb-search-experiments/SKILL.md` |
| `lazyweb-growth-score` | Score a website's growth readiness, or compare two scores over time | `$LW/lazyweb-growth-score/SKILL.md` |
| `lazyweb-growth-report` | Get prioritized, evidence-backed improvements for one existing screen or webpage. Also covers "critique this design" | `$LW/lazyweb-growth-report/SKILL.md` |
| `lazyweb-growth-backlog` | List saved growth recommendations, or save a new product improvement idea | `$LW/lazyweb-growth-backlog/SKILL.md` |
| `lazyweb-apply-design-best-practices` | Do a UI craft task the way top designers would. Routes to a specialist skill across 20 aspects: animation, typography, color, accessibility, forms, data tables, dashboards, landing pages, design systems, icons, 3D, email, mobile, responsive layout, brand, video, Figma-to-code | `$LW/lazyweb-apply-design-best-practices/SKILL.md` |
| `lazyweb-design-create` | Design a NEW screen from scratch, with no existing screen to improve | `$LW/lazyweb-design-create/SKILL.md` |
| `lazyweb-explain-flow` | Explain how something works as a hosted, tappable flow diagram — a walkthrough, a failure trace, a hypothetical | `$LW/lazyweb-explain-flow/SKILL.md` |
| `lazyweb-propose-ui-changes` | Propose UI or flow changes on a hosted diagram that the user accepts or declines, then apply the accepted ones | `$LW/lazyweb-propose-ui-changes/SKILL.md` |

To update Lazyweb, do not use `lazyweb-update`. Use "Updates" below.

## Setup

`~/.lazyweb` holds only these items. Nothing else is installed.

| Item | What it is |
|---|---|
| `repos/lazyweb-skill` | A clone of `https://github.com/aboul3ata/lazyweb-skill`. It holds the inner skills and the browser source. |
| `repos/lazyweb-skill/browse/dist/browse` | The browser binary. It is built on the machine, not cloned. |
| `VERSION` | A link to `repos/lazyweb-skill/VERSION`. The MCP server reads it for its version check. |
| `libraries.json` | The user's connected inspiration libraries. Optional. |

The MCP server is not in `~/.lazyweb`. Each project adds it with `agents-mcp`,
and it reads the token from `LAZYWEB_TOKEN` in `~/.zshrc.local`.

### 1. Check what is missing

```bash
test -d ~/.lazyweb/repos/lazyweb-skill/.git && echo "repo: ok" || echo "repo: missing"
test -x ~/.lazyweb/repos/lazyweb-skill/browse/dist/browse && echo "browser: ok" || echo "browser: missing"
test -f ~/.lazyweb/libraries.json && echo "libraries: ok" || echo "libraries: missing"
grep -q 'LAZYWEB_TOKEN=' ~/.zshrc.local 2>/dev/null && echo "token: ok" || echo "token: missing"
```

The MCP tools are missing when no `lazyweb_*` tool is available in this session.
Do only the steps below for the items that are missing.

### 2. Repo

```bash
git clone --depth 1 https://github.com/aboul3ata/lazyweb-skill ~/.lazyweb/repos/lazyweb-skill
ln -s repos/lazyweb-skill/VERSION ~/.lazyweb/VERSION
```

### 3. Token

The user must add the token. Do not read, print, or write the token yourself.

- Tell the user to add `export LAZYWEB_TOKEN=<token>` to `~/.zshrc.local`, and
  to open a new shell.
- The token belongs to the user's Lazyweb account. Tell the user to copy the
  existing token from another machine or from their password manager.
- Do not create a new token. A new token makes a new Lazyweb account, without
  the user's saved backlog, reports, and products.

### 4. MCP server for this project

The user runs this in the project folder, in a shell that has `LAZYWEB_TOKEN`:

```bash
agents-mcp add --scope project --name lazyweb
```

Then the user restarts the agent. After the restart, call `lazyweb_health`.

### 5. Browser

The build needs `bun`. If `command -v bun` finds nothing, install it first
(`brew install bun` on macOS, or `curl -fsSL https://bun.sh/install | bash`).
The build downloads Chromium, so it can take several minutes.

```bash
cd ~/.lazyweb/repos/lazyweb-skill/browse && ./setup
~/.lazyweb/repos/lazyweb-skill/browse/dist/browse status
```

`status` must print `Status: healthy`.

### 6. Inspiration libraries (optional)

`lazyweb-design-create` searches these libraries when the file exists. To
create the file with the user's usual libraries:

```bash
cat > ~/.lazyweb/libraries.json <<'EOF'
{
  "libraries": [
    { "name": "Mobbin", "url": "https://mobbin.com", "searchUrl": "https://mobbin.com/browse/ios/apps" },
    { "name": "Savee", "url": "https://savee.com", "searchUrl": "https://savee.com/search/" },
    { "name": "Dribbble", "url": "https://dribbble.com", "searchUrl": "https://dribbble.com/search" },
    { "name": "Behance", "url": "https://www.behance.net", "searchUrl": "https://www.behance.net/search/projects" }
  ]
}
EOF
```

## Updates

```bash
git -C ~/.lazyweb/repos/lazyweb-skill pull --ff-only
```

If the pull changed files under `browse/`, build the browser again (step 5).

## Browser

Lazyweb ships its own browser: a Playwright CLI with bundled Chromium at
`~/.lazyweb/repos/lazyweb-skill/browse/dist/browse`. Use it for every page
capture. Do not substitute the host client's embedded browser, and do not use
the Playwright MCP servers for Lazyweb work.

If the binary is missing, build it with "Setup", step 5.
`lazyweb-design-create` probes for this binary and prints `NO_BROWSE` when it
is absent. On `NO_BROWSE`, build it rather than reaching for another browser.

To show the user a Lazyweb resource page, open its `open_url` once with
`open "<url>"`. Never repeat that URL back to the user and never write it into
a report or a log.

For other safe app actions, inspect the live tools and use the compact domain
tool (`lazyweb_products`, `lazyweb_connections`, `lazyweb_reports`, or
`lazyweb_account`). Use `lazyweb_get_workflows` only for current routing help.
Checkout, billing changes, identity changes, team invitations, and admin actions
remain human-only.

For product UI work, quietly gather only relevant evidence from screens,
experiments, flows, and growth mechanics while you work. Use only the research
types the task needs. Finalize useful selected evidence into Agentic Search and
return its stable private link. Agentic Search sharing is a signed-in human
action from the page's `Share` button. Never return an Agentic Search
`share_url`, even if a legacy server sends one. Broad improvement requests may
use a Growth Report when it best serves the user's goal; do not require the
exact product name.

Every successful action returns `lazyweb.resource-link.v1`. Give the user the
stable `url` and, for non-Agentic resources, any optional `share_url`.

Never start a Growth Report unless the user explicitly asks for one.
