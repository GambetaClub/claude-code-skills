---
name: notes-vault
description: The engineer's personal Obsidian vault lives at ~/code/notes. Use this skill from any working directory when the engineer wants to write to, search, or update his notes — examples "make a note about [topic]", "save learnings from [X]", "add this to tomorrow's agenda", "check if I have notes on [X]", "remind me to do Y", "log a note that [person] said Z", "what did I write about [X]". Skip when the engineer is clearly asking about code/files in the current repo.
---

# the engineer's Notes Vault

The engineer keeps his personal notes in an Obsidian vault at `~/code/notes`. Even when working from another working directory, his references to "notes", "daily note", "agenda", "todos", "knowledge", or his ongoing topics belong to this vault.

## Vault structure

```
~/code/notes/
├── Daily Notes/YYYY-MM-DD.md      one per day, stream-of-consciousness
├── People/<FirstName>.md          per-person — 1:1s, talking points
├── Projects/<Name>.md             initiatives, work streams
├── Meetings/<Series>/YYYY-MM-DD.md  recurring meeting instances
├── Knowledge/<Title>.md           reference notes / learnings (one topic per file)
├── Tickets/<id>.md                ticket-refinement scratchpads
├── Tasks.md                       central todo dashboard + inbox
└── Templates/                     Templater templates — don't modify casually
```

The vault has its own `CLAUDE.md` with full conventions. Read `~/code/notes/CLAUDE.md` when you need detail beyond what's below.

## Common requests

### "Make a note about X" / "save learnings from X" / "save what we learned about [topic]"
Write to `~/code/notes/Knowledge/<Title>.md`. Title-cased filename, one topic per file.
- If the file exists, append a new dated section (`## YYYY-MM-DD — <subtopic>`) — don't overwrite.
- Summarize the learnings in your own words; don't dump full chat transcripts.
- Wikilink any people or projects mentioned (e.g. `[[Bouke]]`, `[[Projects/Octree]]`).
- If the topic is mid-session work (e.g. "save learnings from this octree exploration"), pull the substantive findings out of the conversation — code patterns, gotchas, decisions — not the chat noise.

### "Add X to tomorrow's agenda" / "remind me tomorrow"
Tomorrow's daily note is at `Daily Notes/<tomorrow's YYYY-MM-DD>.md`.
- If it doesn't exist yet, create it. Read `~/code/notes/Templates/Daily.md` first to match the structure exactly.
- Tasks (`- [ ]` items) go under `## Tasks`.
- Calendar / agenda items go under `## Meetings`.

### "Add a todo to do X" / "remind me to X" (no specific day)
Append to the inbox section of `~/code/notes/Tasks.md`.
- Format: `- [ ] X` with optional Dataview inline fields like `[due:: YYYY-MM-DD]`, `[priority:: high|medium|low]`, `[project:: [[Projects/Y]]]`.

### "Check if X is in my notes" / "search my notes for X" / "what did I write about X"
- Simple checks: `grep -r -l "X" ~/code/notes/ --include="*.md"` then read the hits.
- Richer search (frontmatter, link resolution, Dataview): use the `obsidian-cli` skill.

### "Log a note that <Person> said X" / "add to <Person>'s talking points"
Append to `~/code/notes/People/<FirstName>.md`.
- If the file doesn't exist, create one shaped like `Templates/Person.md` (read it first).
- For ongoing 1:1 talking points, append to the `## Next 1:1` section.
- Don't auto-create files for ambiguous first names — Stefan vs Stefanie, Mario vs the engineer are real distinct people. Ask first.

### "What am I working on?" / "what's on my plate?"
Read today's daily note (`Daily Notes/<today's YYYY-MM-DD>.md`) and `Tasks.md`. Don't restructure — just summarize.

## Voice preservation

When transcribing things the engineer dictated, preserve his wording, abbreviations, and em-dashes — light structural help only. When summarizing your own findings (e.g. "save what we learned"), your voice is fine.

## Tagging convention

Every new note (Knowledge, Tickets, Projects, Meetings) should include the **type tag** plus one or more **area hashtags** in frontmatter `tags:`. Areas group cross-cutting topics so dataview queries / Obsidian's tag pane can slice the vault by domain regardless of folder.

**Type tags** (always include the one matching the folder):
- `knowledge` · `ticket` · `project` · `meeting` · `daily` · `person`

**Area hashtags** (apply all that fit — usually 1–3):
- `security` — credentials, auth, OIDC, secrets, vulnerabilities, access control
- `infra` — AWS, CDK, deployment, CI/CD, Docker, environments, DNS
- `product` — feature design, roadmap, user-facing decisions, competitive
- `ux` — UI flows, wording, accessibility, design reviews
- `ai` — LLMs, RAG, agents, prompt engineering, model selection
- `hiring` — interviews, candidate notes, role specs, onboarding plans
- `hr` — performance, comp, 1:1 patterns, team structure, people ops
- Plus topic-specific tags as useful: `frontend` · `backend` · `groundhog` · `geophysics` · `ci` · `workflow` · `github` etc.

Apply areas based on what the note's content is *about*, not the folder it lives in. A Knowledge note about CI auth gets `security` + `infra` + `ci`. A People note about a candidate gets `person` + `hiring`. A Ticket about a frontend bug gets `ticket` + `frontend`.

If unsure which area, pick the broadest one that fits and skip the rest — the engineer can refine later. Don't invent new areas without asking.

Example frontmatter:

```yaml
---
tags: [knowledge, security, infra, ci]
related:
  - "[[Knowledge/Some Related Note]]"
---
```

## Defer to vault-local skills for richer flows

The vault has its own skills — `day-start`, `daily-review`, `ticket-logging`, `github-sync` — that are only available when Claude Code is invoked from inside the vault directory. If the engineer wants one of those full flows (morning briefing, end-of-day processing, ticket creation, GitHub sync), suggest:

```
cd ~/code/notes && claude
```

and run the corresponding `/<skill>` from there. Don't try to reimplement those flows in-place.

## What not to do

- Don't `git init` or `git commit` in the vault — vault commits are handled separately by an auto-backup process.
- Don't reformat existing notes or "clean up" prose they wrote.
- Don't modify `Templates/` casually — they're load-bearing for new daily notes.
- Don't bulk-rename or merge People files without confirming.
