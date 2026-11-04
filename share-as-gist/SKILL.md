---
name: share-as-gist
description: Publish a markdown note as a GitHub Gist (secret by default) so the engineer can share the URL in Teams / Slack / email. Updates the file's frontmatter with the gist URL so the note tracks where it was shared. Use when the engineer says "share as gist", "make a gist", "give me a teams-shareable link", "publish this to gist", "make a secret gist of X", or similar. Defaults to secret + the file currently being discussed (or the most recently modified vault note).
---

# share-as-gist

Publish a markdown file as a GitHub Gist via `gh gist create`, capture the URL, and write it back into the file's frontmatter. Default is **secret** (URL-only access, not indexed) — that's the right choice for internal company docs being shared in Teams.

## Defaults

- **Visibility:** secret. Only set `--public` if the engineer explicitly says "public gist" / "open gist" / "publish publicly".
- **File:** if the engineer doesn't name one, use the file currently being discussed in the conversation. If ambiguous, fall back to the most recently modified `.md` in `~/code/notes/` (excluding `.obsidian/`, `.claude/`, `Daily Notes/` unless he asks).
- **Description:** the file's H1 (first `# ` line). If missing, use the filename without extension.
- **GitHub account:** uses the active `gh auth` user. If you have separate work and personal accounts, gists default to the personal one (work orgs usually disable gists). Whichever `gh auth` user is active will own the gist. Don't switch accounts unless asked.

## Workflow

1. **Resolve the target file.** Prefer the file currently being discussed. Confirm the path with the engineer only if there are multiple plausible candidates.
2. **Check frontmatter for an existing gist URL.** If `gist:` is already populated, ask whether to:
	- (a) **update** the existing gist (`gh gist edit <id> <file>`) — keeps the same URL, preserves anyone bookmarking it.
	- (b) **create new** — new URL, old gist still exists.
	- Default to (a) update.
3. **Pre-flight check the content.** Briefly note anything that won't render well on Gist:
	- Obsidian wikilinks (`[[Note Name]]`) — Gist renders them as plain text. Flag if there are many.
	- Embedded images via wikilink (`![[image.png]]`) — won't render. Flag.
	- Dataview blocks — won't execute on Gist. Flag.
	- The engineer doesn't always need to fix these (the bullet content is still readable), just call them out so they know.
4. **Create or update the gist.**
	- Create: `gh gist create "<path>" --desc "<description>"` (no `--public` flag = secret).
	- Update: `gh gist edit <gist-id> "<path>"`.
	- Add `--public` only if the engineer explicitly asked.
5. **Write the URL back to the file's frontmatter.**
	- Add or update: `gist: <url>` and `gist_at: YYYY-MM-DD` (today, in ISO).
	- Preserve all other frontmatter. Don't reorder fields unnecessarily.
6. **Report back** with:
	- The gist URL on its own line (so the engineer can copy it cleanly).
	- One line confirming visibility (secret / public).
	- Any rendering warnings from step 3.
	- That's it — no extra commentary unless asked.

## Examples

### the engineer: "share this as a gist"
- Resolve to the file currently being discussed.
- No existing `gist:` in frontmatter → create new.
- Run `gh gist create "<path>" --desc "<H1>"`.
- Capture URL, write to frontmatter, report URL back.

### the engineer: "update the gist"
- Resolve to the file currently being discussed.
- Existing `gist:` in frontmatter → `gh gist edit <id> <path>`.
- Update `gist_at:` to today.
- Report the same URL back (it didn't change).

### the engineer: "make this a public gist"
- Same as default, but pass `--public` to `gh gist create`.
- Note in the report: visibility is **public** (URL-discoverable; ranked by search engines).

### the engineer: "share my last note as a gist"
- Find the most recently modified `.md` in the vault (excluding `Daily Notes/`, `Templates/`, `.obsidian/`, `.claude/`, `.agents/`).
- Confirm the resolved path with the engineer before publishing.
- Then publish per default workflow.

## Guardrails

- **Don't publish daily notes by default.** They contain personal stuff (1:1 prep, raw thoughts). If the engineer asks to gist a daily note, confirm explicitly first.
- **Don't push public gists without explicit confirmation.** Default secret. Public is a different blast radius.
- **Don't create a new gist if one already exists for the file** — update it. Multiple gist URLs for the same logical doc creates confusion ("which one is current?").
- **Never include API keys, secrets, or credentials.** Quick scan of the file content before publishing — if anything looks like a token (`sk_...`, `xoxb-...`, AWS access keys, JWT-shaped strings), stop and flag to the engineer.
- **Never strip the file's frontmatter or modify its body.** Only add the `gist:` and `gist_at:` fields to frontmatter.

## Common gotchas

- **`gh` not authenticated** → `gh auth status` returns error. Tell the engineer to run `gh auth login`.
- **Filename has special characters** (em-dash `—`, etc.) — `gh gist create` handles these fine when the path is quoted, but note the gist filename will match the source filename. Em-dashes render correctly.
- **Large files** — Gist limit is 100 MB per file but rendering on the web caps lower. For >1 MB notes, mention this to the engineer.
- **Updating gists clears file additions** — `gh gist edit` with a single file replaces the gist content with that file. If the gist contains multiple files, this can drop the others. Use `gh gist view <id> --files` first to check.
