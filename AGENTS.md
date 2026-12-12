<!-- asd-ste100 -->
MANDATORY AT SESSION START: before you answer the first user message, invoke the `asd-ste100-skill` skill (`~/.agents/skills/asd-ste100-skill/SKILL.md`). Load it once per session, before any other tool call, skill, or reply. Do not skip it because the task looks unrelated or trivial. After it is loaded, write every user-facing reply, status report, commit message, tool description, and inter-agent instruction in ASD-STE100 Simplified Technical English. Exception: do not apply STE to creative or marketing copy, where voice is the point.
<!-- asd-ste100 -->

<!-- rules -->
On-demand rules: before you start a task, read each rule in `~/.agents/rules/` that applies to the task and that you did not read in this session. Do not read rules that do not apply. Rules: `Commits.md`, `Github.md`, `SpeakingStyle.md`, `WebAccess.md`.
<!-- rules -->
