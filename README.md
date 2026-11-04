# 🤖 Claude Code skills — starter pack

A set of "skills" (reusable Claude Code prompts) for common GitHub, review, ticket and local-dev workflows.

## What's in the bundle (17 skills)

### PR & review
- **`create-pr`** — opens a PR with a guaranteed `Closes #N` ticket link
- **`review-prs`** — lists PRs you could review, sorted by wait time
- **`test-pr`** — checks out a PR, starts dev, auto-logs in via Keychain, parks browser
- **`babysit-prs`** — background loop: addresses review comments, auto-merges when green, resolves conflicts in a worktree
- **`babysit-reviews`** — same idea for your *incoming* review queue
- **`babysit-everything`** — both babysits side-by-side in iTerm panes
- **`bugcatcher`** — on-demand hotfix PR against develop for a regression

### Tickets & sprint
- **`log-ticket`** — one-shot GH issue with sane defaults (project / sprint / labels)
- **`ticket-refine`** — deep-dives a single issue for sprint readiness
- **`sprint-readiness`** — audits a whole sprint: ready / blocked / who owns what

### Local dev / ops
- **`run-branch`** — brings a branch up locally (docker mount swap, migrations, reachability)
- **`prod-health`** — read-only AWS prod check (ECS / ALB / RDS / Redis / alarms)
- **`design-repo`** — pulls intended design / copy / tokens from a separate design repo before you code UI

### Notes & sharing (personal-workflow — more inspiration than drop-in)
- **`notes-vault`** — read / write an Obsidian vault from any cwd
- **`share-as-gist`** — publish a markdown note as a secret GitHub Gist
- **`frame-screenshot`** — wrap screenshots / recordings in laptop / iPad frames
- **`tts`** — generate MP3s (monologue or two-host podcast) via ElevenLabs

## How to install

1. Unzip into `~/.claude/skills/`
2. Restart Claude Code (or run `/help` in a session — it picks up new skills on session start)
3. Invoke by name in chat: e.g. "use `create-pr`" or just say "log a ticket about X"

## Before you use them — adapt to your setup

- Skills use placeholders such as `<org>`, `<repo>`, `<your-gh-username>`, `<N>` (project number) and `~/code/...` paths — search for `<` and replace them with your own values
- `test-pr/repos.json` has `credentialAccount: "you@example.com"` placeholder — set to your login, then store the password in macOS Keychain (the SKILL.md has the `security add-generic-password` command)
- `prod-health` needs your AWS profile, account ID, region and prod domain filled in (`<prod-profile>`, `<PROD_ACCOUNT_ID>`, `<your-prod-domain>`)
- `tts` needs an ElevenLabs API key in Keychain (free tier works)

No secrets or personal identifiers are in the bundle. Treat it as a starter; fork freely.
