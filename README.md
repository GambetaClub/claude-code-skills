<p align="center"><img src=".github/icon.svg" width="96" height="96" alt="claude-code-skills icon"></p>

<div align="center">

# Claude Code skills starter pack

**17 reusable Claude Code skills for pull requests, reviews, tickets and local dev.**

<p><a href="#how-to-install"><img src="https://img.shields.io/badge/install-copy_a_folder-2b6cb0" alt="Install by copying a folder"></a></p>

<p>
  <a href="#how-it-works">How it works</a> ·
  <a href="#whats-in-the-bundle-17-skills">Skills</a> ·
  <a href="#how-to-install">Install</a> ·
  <a href="#before-you-use-them--adapt-to-your-setup">Setup</a> ·
  <a href="#privacy">Privacy</a>
</p>

</div>

## How it works

1. Copy the skill folders into `~/.claude/skills/`.
2. Replace the `<placeholders>` with your own values.
3. Ask for a skill by name in chat.

## What's in the bundle (17 skills)

### PR & review
- **`create-pr`** — opens a PR with a guaranteed `Closes #N` ticket link
- **`review-prs`** — lists PRs you could review, sorted by wait time
- **`test-pr`** — checks out a PR, starts dev, auto-logs in via Keychain, parks browser
- **`babysit-prs`** — background loop: addresses review comments, flags PRs ready for you to merge, resolves conflicts in a worktree
- **`babysit-reviews`** — same idea for your *incoming* review queue
- **`babysit-everything`** — both babysits side-by-side in Ghostty panes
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

```sh
git clone https://github.com/GambetaClub/claude-code-skills
mkdir -p ~/.claude/skills
cp -R claude-code-skills/*/ ~/.claude/skills/
```

On Linux, copy each folder without the trailing slash. Then restart Claude Code (or run `/help` in a session — it picks up new skills on session start) and invoke a skill by name: e.g. "use `create-pr`" or just say "log a ticket about X".

## Before you use them — adapt to your setup

- Skills use placeholders such as `<org>`, `<repo>`, `<your-gh-username>`, `<N>` (project number) and `~/code/...` paths — search for `<` and replace them with your own values
- `test-pr/repos.json` has `credentialAccount: "you@example.com"` placeholder — set to your login, then store the password in macOS Keychain (the SKILL.md has the `security add-generic-password` command)
- `prod-health` needs your AWS profile, account ID, region and prod domain filled in (`<prod-profile>`, `<PROD_ACCOUNT_ID>`, `<your-prod-domain>`)
- `tts` needs an ElevenLabs API key in Keychain (free tier works)

## Privacy

No secrets or personal identifiers are in the bundle. Treat it as a starter; fork freely.
