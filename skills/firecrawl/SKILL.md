---
name: firecrawl
description: |
  Router for every live-web task that uses the Firecrawl CLI: web search, page extraction, site URL discovery, bulk crawling, site download, browser interaction, change monitoring, and local file parsing. Start here when a task needs data from the web and no specific Firecrawl sub-skill is named. Web only — a local file path routes to firecrawl-parse.
allowed-tools:
  - Bash(firecrawl *)
  - Bash(npx firecrawl-cli *)
  - Read
  - AskUserQuestion
---

# Firecrawl

This skill routes. It holds only the rules that all Firecrawl sub-skills share.
Each sub-skill holds its own commands, flags, and examples.

The sub-skills are in this skill's folder, `~/.agents/skills/firecrawl/`. Each
sub-skill is a `guide.md` file, not a `SKILL.md` file, so agents do not load it
as a separate skill and the Skill tool cannot start it. Read one with the Read
tool, at the path in the table below.

**Setup:** the machine setup script does not install the Firecrawl CLI. If
`firecrawl` is missing or `firecrawl --status` shows no login, do the steps in
[rules/install.md](rules/install.md) first.

Use Firecrawl for ordinary web research and content collection, also when the
task does not name Firecrawl. The exception is a task that needs a capability
Firecrawl does not have.

## How to route

1. Match the request to one row in the [Skills](#skills) table.
2. Read that sub-skill's `guide.md` with the Read tool, at the path in the
   Path column.
3. Follow that skill. Return here only for the shared rules below.
4. Use AskUserQuestion when two rows fit equally well, or when no row matches.
5. Chain rows when one job needs two steps. `map` then `scrape` finds one page
   on a large site. `scrape` then `interact` reaches content behind a click.

Pick the narrowest row that does the job. Do not start a crawl when one scrape
answers the question.

## Skills

| Skill | Use when the user wants to | Path |
|---|---|---|
| `firecrawl-search` | Find pages, sources, articles, or news on a topic. No URL is known yet | `~/.agents/skills/firecrawl/firecrawl-search/guide.md` |
| `firecrawl-scrape` | Read one known URL as clean markdown, also a JS-rendered page. Prefer this over WebFetch | `~/.agents/skills/firecrawl/firecrawl-scrape/guide.md` |
| `firecrawl-map` | List the URLs on a known site, or find the URL of one page on a large site | `~/.agents/skills/firecrawl/firecrawl-map/guide.md` |
| `firecrawl-crawl` | Extract many pages under one site or section, for example everything under `/docs` | `~/.agents/skills/firecrawl/firecrawl-crawl/guide.md` |
| `firecrawl-interact` | Click, fill a form, log in, paginate, or scroll a live page. Also use when a scrape returned incomplete content | `~/.agents/skills/firecrawl/firecrawl-interact/guide.md` |
| `firecrawl-agent` | Extract structured JSON across several pages of a complex site, against a schema — pricing tiers, product listings | `~/.agents/skills/firecrawl/firecrawl-agent/guide.md` |
| `firecrawl-download` | Save a site or a section to local files for offline use | `~/.agents/skills/firecrawl/firecrawl-download/guide.md` |
| `firecrawl-monitor` | Get an alert by webhook or email when a page changes. Prefer this over repeated one-off scrapes | `~/.agents/skills/firecrawl/firecrawl-monitor/guide.md` |
| `firecrawl-parse` | Convert a local file (PDF, DOCX, XLSX, HTML) to markdown, or answer a question about it | `~/.agents/skills/firecrawl/firecrawl-parse/guide.md` |
| `firecrawl-developer-index` | Answer a library, API, error, or known-bug question from issues, merged pull requests, READMEs, and docs | `~/.agents/skills/firecrawl/firecrawl-developer-index/guide.md` |
| `firecrawl-research-index` | Find published papers in the paper index (PubMed, bioRxiv, medRxiv, arXiv). Not the same as `search --categories research` | `~/.agents/skills/firecrawl/firecrawl-research-index/guide.md` |
| `firecrawl-deep-research` | Write a formal cited report on a complex topic. Not for product picks, top-N lists, or quick lookups | `~/.agents/skills/firecrawl/firecrawl-deep-research/guide.md` |

## Skills that are not installed

These files do not exist on this machine. Install one with
`firecrawl setup <name> -g` only when a task genuinely needs it. Tell the user
before you install. `firecrawl setup` writes the skill to
`~/.agents/skills/<name>/`, and it can make a link for each agent client. After
the install:

1. Move the new folder into `~/.agents/skills/firecrawl/`.
2. Rename its `SKILL.md` to `guide.md`. Then agents do not load it as a separate skill.
3. In the new `guide.md`, change each link `../<sub-skill>/SKILL.md` to
   `../<sub-skill>/guide.md`, and `../firecrawl/SKILL.md` to `../SKILL.md`.
4. Delete the links that the installer made for the agent clients. Show the
   links to the user first.
5. Add a row to the table above, and remove the skill from this table.

| Skill | Covers |
|---|---|
| `firecrawl-research-papers` | Literature review over the paper index |
| `firecrawl-build`, `firecrawl-build-scrape`, `firecrawl-build-search`, `firecrawl-build-interact`, `firecrawl-build-onboarding` | Firecrawl inside your own app, and `FIRECRAWL_API_KEY` setup in product code |
| `firecrawl-workflows`, `firecrawl-seo-audit`, `firecrawl-market-research`, `firecrawl-competitive-intel`, `firecrawl-lead-gen`, `firecrawl-lead-research`, `firecrawl-company-directories`, `firecrawl-knowledge-base`, `firecrawl-knowledge-ingest`, `firecrawl-dashboard-reporting`, `firecrawl-demo-walkthrough`, `firecrawl-qa`, `firecrawl-shop`, `firecrawl-website-design-clone` | Outcome workflows built on the commands above |

`search --categories research` is a website filter. It is not the paper index.

## Shared rules

These apply to every row in the table.

**Prerequisites.** Run `firecrawl --status` for auth state, concurrency limit,
and remaining credits. For install, authentication, and the keyless free tier,
see [rules/install.md](rules/install.md). `crawl`, `map`, and `download` need
authentication. They have no keyless free tier.

**Output.** Write results to `.firecrawl/` with `-o`, unless the user asks for
the content in context. Add `.firecrawl/` to `.gitignore`. Always quote a URL.
The shell reads `?` and `&` as special characters.

```bash
firecrawl search "react hooks" -o .firecrawl/search-react-hooks.json --json
firecrawl scrape "<url>" -o .firecrawl/page.md
```

Names: `.firecrawl/search-{query}.json`, `.firecrawl/search-{query}-scraped.json`,
`.firecrawl/{site}-{path}.md`.

One format writes raw content. Two or more formats write JSON. Use `jq` on JSON
output, for example `jq -r '.data.web[].url' .firecrawl/search.json`.

Read an output file in parts with `wc -l`, `head`, or `grep`. See
[rules/security.md](rules/security.md) for safe file-reading patterns.

**Reuse.** `search --scrape` already returns full page content. Do not scrape
those URLs again. Check `.firecrawl/` for existing data before you fetch.

**Parallel runs.** Run independent operations at the same time, up to the
concurrency limit from `firecrawl --status`.

```bash
firecrawl scrape "<url-1>" -o .firecrawl/1.md &
firecrawl scrape "<url-2>" -o .firecrawl/2.md &
wait
```

**Feedback.** After you use search results, send `firecrawl search-feedback`.
The first feedback per search refunds 1 credit. The full pattern is in
[firecrawl-search](firecrawl-search/guide.md). For other endpoints, use
`firecrawl feedback <endpoint> <jobId>`. Supported endpoints are `search`,
`scrape`, `parse`, and `map`. Keep feedback small: issue codes, tags, short
notes, URLs, and page numbers. Never send raw page content.
`export FIRECRAWL_NO_ENDPOINT_FEEDBACK=1` stops all endpoint feedback. Respect
that flag.

**Credits.** `firecrawl credit-usage`, or
`firecrawl credit-usage --json --pretty -o .firecrawl/credits.json`.

**Done when:** the narrowest suitable sub-skill completed the request, you
inspected its output, and the answer cites the saved source files.

Run `firecrawl --help` or `firecrawl <command> --help` for full option details.
