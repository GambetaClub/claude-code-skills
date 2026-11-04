---
name: create-pr
description: Open a GitHub pull request with a guaranteed ticket link. Discovers the related issue (branch name, recent commits, conversation), or asks the user to pick / create one before pushing. Always includes a `Closes #N` line so the ticket auto-closes on merge. Use when the user says "make a PR", "open a PR", "create PR", "ship this", "push as PR", or similar. Skip when the user only wants a draft PR with no review and explicitly says no ticket is needed.
---

# create-pr

The engineer's PR creation workflow. The non-negotiable rule: **every PR links a ticket** so the issue auto-closes on merge. No PR ships without one.

## When to use

Trigger phrases:
- "make a PR" / "make me a PR"
- "open a PR" / "create PR" / "create a pr"
- "ship this as a PR"
- "push this as a PR"
- "PR this"

Skip when:
- The user is asking *about* a PR (review, status, comments) — not creating one.
- The user explicitly waives the ticket requirement ("no ticket needed, this is a hotfix"). Even then, double-check before skipping.

## Workflow

### Step 1 — Confirm there are changes worth a PR

Run in parallel:
- `git status`
- `git diff` (staged + unstaged) and `git diff <base>...HEAD`
- `git log <base>..HEAD --oneline` — full commit list since branch diverged
- Check whether the branch is pushed and up to date with its remote tracking branch.

If the branch is `main` / `develop` / repo default, **stop and ask** — the user almost certainly wants a feature branch first. Offer to create one named after the work.

### Step 2 — Discover the ticket

Search in this order, stop at the first hit:

1. **Branch name** — extract any `#?\d+` (e.g. `feat/sidebar-1207-avatars` → 1207, `fix/938` → 938).
2. **Commit messages** on the branch — grep for `(closes|fixes|resolves|refs)\s+#\d+` (case-insensitive) and bare `#\d+`.
3. **Conversation context** — the user often pasted a ticket URL or said "implement #N" earlier. Look for it.
4. **Working directory artefacts** — e.g. an Obsidian-style `Tickets/<title>.md` with a GitHub URL inside.

If found: **verify the issue exists and is open** — `gh issue view <N>`. Confirm with the user in one short sentence: *"Linking to #1207 (feat(sidebar): project initials avatars) — correct?"* and proceed unless they object.

### Step 3 — No ticket found: discuss

**Do not open the PR yet.** Ask the user — concisely — which path:

- **(a) Existing ticket I missed** — they name it or give a search term. Run `gh issue list --search "<term>" --state open` and offer matches.
- **(b) Create a ticket first** — invoke the most appropriate skill:
  - In `<org>/<repo>`: use the `log-ticket` skill (auto-fills project board, sprint, labels).
  - Other repos with a `create-issue` skill: use that.
  - Otherwise: `gh issue create` with a one-line summary derived from the diff, then return its number.
- **(c) Skip ticket linking** — only on explicit confirmation, and only for things like dependency bumps, doc typos, or hotfixes the user calls out as exceptional. If chosen, note in the PR body **why** there's no ticket.

Resume the workflow once a ticket number (or explicit waiver) is in hand.

### Step 4 — Draft title and body

- **Title** — under 70 chars, conventional-commit style if the repo uses it (look at recent merges via `git log --oneline -20`). Bias toward the ticket's title if it's already crisp.
- **Body** — use this skeleton:

  ```markdown
  Closes #<N>

  ## Summary

  - <2-4 bullets on what changed and why, derived from the full diff (not just the latest commit)>

  ## Test plan

  - [ ] <bullets the reviewer can run / observe>

  🤖 Generated with [Claude Code](https://claude.com/claude-code)
  ```

  Rules:
  - `Closes #N` is the **first line** of the body. Use `Closes` (preferred), `Fixes`, or `Resolves` — GitHub treats them identically. Multiple tickets → one line each: `Closes #1207\nCloses #1208`.
  - Summary reflects *all* commits on the branch, not only HEAD. Pull from `git diff <base>...HEAD`.
  - Test plan: concrete, reproducible bullets — what a reviewer should click, run, or verify.
  - Skip the Co-Authored-By trailer in the PR body (that goes on commits, not PRs).

### Step 5 — Push and create

Run in parallel where safe:
- `git push -u origin <branch>` (only if not already tracking).
- `gh pr create --title "<title>" --body "$(cat <<'EOF' ... EOF)"` — heredoc to preserve formatting.

Return the PR URL to the user.

## Defaults

- **Base branch**: repo default (usually `main` or `develop`). Detect with `gh repo view --json defaultBranchRef -q .defaultBranchRef.name`.
- **Draft**: false unless the user says "draft" or the work is clearly mid-flight.
- **Reviewers / labels / projects**: don't auto-set. The user picks these later or hooks/Actions handle them.

## Verification before pushing

- `gh issue view <N>` returned a valid issue (not 404, not a PR).
- Branch is not the repo default.
- Body starts with `Closes #<N>`.
- All commits since the base look intentional — flag any "WIP", "fixup", or empty-message commits and suggest `git rebase -i` before pushing if they look unintentional.

## Anti-patterns

- ❌ Opening the PR first, then editing the body to add the ticket. Do it right the first time.
- ❌ Burying the closing keyword in the middle of the body where GitHub may miss it. First line.
- ❌ Inventing a ticket number when one isn't found. Discuss with the user.
- ❌ Skipping the discussion in Step 3 because "it's a small change". The rule is universal; small changes still need tickets (or an explicit waiver).
- ❌ Force-pushing or rewriting commits on a branch that already has a PR open without asking.
