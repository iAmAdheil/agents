# GitHub Rule

Prefer using the GitHub CLI (`gh`) for all GitHub-related tasks (repositories, issues, pull requests, releases, etc.).

## Guidelines

1. **Authentication:** If `gh` is not authenticated or setup, explicitly ask the user to run `gh auth login` and complete the setup.
2. **Preference:** Always prefer `gh` commands even if GitHub MCP tools are available.
3. **Exploration:** If you are unsure of a command, use `gh --help` or `gh <command> --help` to explore available options and syntax.
4. **Fallback:** Only fallback to using GitHub MCP tools if a specific task is not possible or supported by the `gh` CLI.

## Common Commands Reference

- **Repo:** `gh repo view`, `gh repo create`, `gh repo clone`, `gh repo fork`
- **Issue:** `gh issue list`, `gh issue view`, `gh issue create`, `gh issue comment`
- **PR:** `gh pr list`, `gh pr view`, `gh pr create`, `gh pr checkout`, `gh pr merge`
- **Gist:** `gh gist create`, `gh gist list`, `gh gist view`
- **Release:** `gh release list`, `gh release create`, `gh release download`
