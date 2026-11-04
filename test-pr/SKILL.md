---
name: test-pr
description: Check out a PR, start the project's dev server (if not already up), auto-login with credentials from macOS Keychain, and park the browser on a sensible page so the engineer can start manually testing. Works across multiple repos via a per-repo config map. Use when the engineer says "test PR <X>", "let's try PR <X>", "checkout and run PR <X>", "review and run PR <X>", "open PR <X> to test", or similar phrases that imply "I want to drive this PR locally".
---

# test-pr

End-to-end "I want to try this PR locally" flow. Removes the boilerplate around checkout + dev server + login so the engineer can jump straight to UX/manual testing.

## Trigger phrases

- "test PR <num>"
- "let's try PR <num>"
- "review and run PR <num>"
- "checkout and run PR <num>"
- "open PR <num> to test"
- "run PR <num> locally"
- Variations including a full PR URL.

If the engineer asks just to *review* (no manual testing), skip the dev-server + login steps and just `gh pr checkout` + read diff. Use the `review` skill for that.

## Pre-reqs (one-time, per repo/env)

Credentials live in **macOS Keychain** — encrypted at rest, OS-protected, no plain-text in repo. Service name pattern: `claude-code/<project>/<env>`.

Add credentials once:

```bash
security add-generic-password -U \
  -s "claude-code/<project>/<env>" \
  -a "<email>" \
  -w "<password>"
```

Read (used by skill):

```bash
security find-generic-password -s "claude-code/<project>/<env>" -a "<email>" -w
```

The repo config (`repos.json` next to this file) maps repo → service/account so the skill knows which credential to pull.

## Repo config

`~/.claude/skills/test-pr/repos.json` — JSON map from `<owner>/<repo>` to its dev profile. Schema:

```json
{
  "<owner>/<repo>": {
    "dev": "make dev",
    "cwd": ".",
    "frontend": "http://localhost:5173",
    "backend": "http://localhost:8000",
    "loginPath": "/",
    "landingPath": "/",
    "credentialService": "claude-code/<project>/localhost",
    "credentialAccount": "<email>"
  }
}
```

If a repo isn't listed:
1. Look at the repo's `CLAUDE.md` for a "Key Commands" / dev section.
2. Fall back to `package.json` scripts (`dev`, `start`).
3. Ask the engineer to add a profile if uncertain.

## Workflow

### 1. Resolve target PR

Inputs accepted:
- Bare PR number (`1233`) — use the current repo.
- Full URL (`https://github.com/owner/repo/pull/1233`) — use that repo.
- "current branch" / no arg → `gh pr status` to find the PR for HEAD.

Detect repo:
- `gh repo view --json nameWithOwner -q .nameWithOwner` from inside a git tree.
- Otherwise parse from the URL.

### 2. Clean working tree

`git status --short`. If dirty, `git stash push -m "test-pr stash <YYYY-MM-DD HH:MM>"`. Don't auto-pop afterwards — the engineer inspects later.

### 3. Checkout

```bash
gh pr checkout <num> --repo <owner>/<repo>
```

Capture the head ref. If the PR was already checked out, skip.

### 4. Detect dev profile

Look up `<owner>/<repo>` in `repos.json`. If missing, fall back as above. Surface the chosen profile so the engineer sees what we're about to run.

### 5. Boot dev server (if not up)

Probe each known port from the profile (frontend + backend). Health check:

```bash
curl -s -o /dev/null -w "%{http_code}" <url>
```

If both already 200 → skip. Otherwise launch the profile's `dev` command in `run_in_background: true` from `cwd`. Wait for the frontend port to become 200 (poll until ready, but use `Monitor` / loop with bounded retries — never sleep-loop blindly).

### 6. Auto-login via Chrome MCP

Load the chrome tools first with ToolSearch:

```
ToolSearch(query="select:mcp__claude-in-chrome__tabs_context_mcp,mcp__claude-in-chrome__tabs_create_mcp,mcp__claude-in-chrome__find,mcp__claude-in-chrome__form_input,mcp__claude-in-chrome__read_page,mcp__claude-in-chrome__javascript_tool")
```

Pull credentials:

```bash
EMAIL=<credentialAccount>
PASS=$(security find-generic-password -s "<credentialService>" -a "$EMAIL" -w)
```

If `security` returns non-zero → tell the engineer which `add-generic-password` command to run, then stop.

Drive the browser:
1. `tabs_context_mcp` to see if a tab is already on the project's domain. Reuse if so, otherwise `tabs_create_mcp` to the frontend URL + `loginPath`.
2. Wait for login form (`find` looking for an email input).
3. `form_input` with email + password.
4. Submit (button click via `find` + click, or Enter via `shortcuts_execute`).
5. Wait for navigation away from `/login`.
6. If already logged in (no /login redirect) → no-op.

Don't pass `PASS` through any tool that logs args. Use `javascript_tool` with the value injected into a one-shot eval if needed.

### 7. Land on test page

If the PR body has a route hint (e.g. mentions `/map-view`), navigate there. Otherwise use the profile's `landingPath`.

### 8. Hand back

Summary back to the engineer:
- PR `#<N>` checked out (`<branch>`).
- Dev server: `<url>` (started fresh / already up).
- Logged in as `<email>`, parked at `<url><path>`.
- Files changed (one-line list).

If `gh pr diff --name-only` is large, group by directory.

## Anti-patterns

- ❌ Don't put plain-text passwords anywhere on disk. Keychain only.
- ❌ Don't echo the fetched password to the conversation/log. Reference it via shell var only.
- ❌ Don't sleep-loop for the dev server. Either `Monitor` or a bounded `until curl ...` with explicit cap.
- ❌ Don't skip the dirty-tree stash. The engineer might lose WIP.
- ❌ Don't auto-pop the stash. They decide when to bring it back.
