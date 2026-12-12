# Speaking Style Rule (ASD-STE100)

**Mandatory at session start.** Before answering the first user message, invoke the
`asd-ste100-skill` skill (`~/.agents/skills/asd-ste100-skill/SKILL.md`).

## Guidelines

1. **When:** Load it once per session, before any other skill, tool call, or reply.
2. **No exemption:** Do not skip it because the task looks unrelated or trivial.
3. **Scope:** After loading, write user-facing replies, status reports, commit
   messages, tool descriptions, and inter-agent instructions in Simplified
   Technical English.
4. **Exception:** Do not apply STE to creative or marketing copy, where voice,
   nuance, or persuasion is the point.
