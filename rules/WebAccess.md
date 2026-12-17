# Web Access Rule (Firecrawl and Playwright)

Use this rule when a task needs information from the web or needs a browser.

- **Firecrawl** reads the web. Use it to search, scrape, map, or crawl public pages.
- **Playwright** operates a real browser. Use it when a task must interact with a page, see a page, or use the user's login.

## Firecrawl

- Use Firecrawl for information that does not come from memory. Examples: current documentation, a specific web page, a library's API reference, prices, or news.
- Prefer the Firecrawl CLI or a Firecrawl skill over `WebFetch` or `WebSearch` for these tasks.
- Match the task to a specific Firecrawl skill or CLI subcommand instead of a generic search. Installed skills: `firecrawl-scrape` (known URL), `firecrawl-search` (no URL known), `firecrawl-map` (find a URL on a known site), `firecrawl-crawl` (many pages under one site), `firecrawl-parse` (local file to markdown), `firecrawl-interact` (click, log in, paginate on a live page), `firecrawl-download` (save a site or section locally), `firecrawl-monitor` (recurring checks on a known URL), `firecrawl-developer-index` (library, API, or error question), `firecrawl-deep-research` (full cited report). Other Firecrawl skills (lead-gen, SEO audit, market research, QA, shop, design-clone, research-papers, etc.) are not installed. Install one with `firecrawl setup <skill-name> -g` only if a task needs it.
- For one page, request `formats: ["markdown"]` with `onlyMainContent: true`. For structured data, request `formats: ["json"]` with a schema instead of markdown, to keep the output small.
- Pass `maxAge` (for example 172800000 ms / 2 days) on a scrape when the page does not need to be current. This serves a cached copy and returns much faster.
- Before a crawl, run `firecrawl-map` first to see the URL list, then set `maxDiscoveryDepth` and a page limit. Do not crawl a full site without a scope.
- Scrape one URL per call. Do not pass a list of URLs to one scrape call.

## Playwright

Use the `playwright-cli` skill (`~/.agents/skills/playwright-cli/SKILL.md`) when a task needs a real browser. The skill needs Google Chrome on the machine. If Chrome is missing, tell the user to install it.

### Route to Playwright when

1. **Local app:** The page runs on `localhost` or a dev server. Use Playwright to see a change, click through a flow, or read console and network errors.
2. **Tests:** The task is to write, run, or debug Playwright tests, or to record a trace or video.
3. **Logged-in session:** The page needs the user's own login, and the user asks for a profile.
4. **Multi-step interaction:** The task needs a sequence of clicks, form fills, uploads, downloads, or drag-and-drop, and the result depends on page state.
5. **Visual check:** The task needs a screenshot or a check of layout, rendering, or element attributes.
6. **Firecrawl failed:** Firecrawl (including `firecrawl-interact`) cannot load or operate the page, for example because of heavy JavaScript or bot protection.

### Do not route to Playwright when

- The task only reads a public page or searches the web. Use Firecrawl.
- The task asks a question about a library or API. Use Firecrawl or documentation tools.
- A CLI or API does the same job (for example `gh` for GitHub, `curl` for a JSON endpoint).

### Safety

1. Open a new browser in anonymous mode (no `--profile`, no `--persistent`).
2. Load a profile only when the user asks for one. If the user does not name the profile, ask which one. Do not select a profile yourself.
3. Before an action that sends, posts, buys, deletes, or submits data on a live site, ask the user to confirm.
4. Close the browser when the task is complete.
