---
name: bugcatcher
description: When the engineer hits a crash or regression in his current branch (typically a JS error, infinite render loop, Python exception, or import failure) and asks for a hotfix, diagnose the root cause, confirm it's not from the engineer's branch, then ship a worktree-based hotfix PR against develop — tagged to the original author with explicit AI disclosure — while keeping the patch applied locally so the engineer can keep working. Use ONLY when the engineer asks ("hotfix this", "make a bugcatcher PR", "patch develop", "bugcatcher mode", "ship a hotfix", "auto-fix this regression"). NEVER autonomous.
---

# bugcatcher

The pattern: The engineer is working on a feature branch (e.g. `feat/...`), pulls develop into it, and immediately hits a crash that isn't his code. Rather than blocking on the original author, this skill diagnoses the regression, ships a minimal hotfix to develop via auto-merge, and keeps the engineer unblocked locally — with the original author tagged for review.

## When to invoke

Trigger phrases (must be one of these — never run autonomously):

- "hotfix this"
- "make a bugcatcher PR"
- "bugcatcher mode"
- "ship a hotfix"
- "auto-fix this regression"
- "patch develop for this"
- "fix this on develop"

**Do NOT** invoke when the engineer just asks "is this our bug?" or "look at this error" without explicitly asking for a hotfix. Those are diagnosis-only — answer the question and stop. The skill only fires when the engineer explicitly authorises shipping.

## When NOT to use

- The regression is in the engineer's branch (his code, not develop). → Fix locally on the feature branch as a regular commit.
- The fix touches > 50 lines or > 3 files. → Too large for a drive-by; suggest opening a normal PR with the engineer as author, or asking the original author to handle it.
- The original author is online and the engineer can ping them. → Default to a human handoff; only ship a bugcatcher when the author is unreachable or speed matters.
- The regression is in production-only code paths (e.g. CDK infra, secrets handling, billing). → Ask the engineer first; don't auto-fix prod-touching code.
- The fix requires a model/data migration, dep upgrade beyond a transitive lockfile bump, or any change that requires sequencing across services. → Out of scope; suggest a proper PR.

## Workflow

### 1. Diagnose

Always start by confirming the bug is not in the engineer's branch:

```bash
git status -s                       # confirm clean tree on the engineer's branch
git log --oneline -5                # what's on the engineer's branch
git log --oneline -5 origin/develop # what's on develop
```

For a frontend error message, grep the codebase for the *novel* part of it:

```bash
grep -rln "<distinctive error phrase>" ~/code/<repo>/frontend/src/ | head -5
```

For React infinite-loop crashes ("Maximum update depth exceeded"), the culprit is almost always:
- A Zustand selector returning a fresh object literal each render without `useShallow`.
- A `useEffect` whose dependency includes a fresh-each-render value (object/array/function not memoised).
- A child component that `setState`s during render.

Look at the *new* files merged from develop recently and follow consumers backwards from where the crash UI lives.

For Python exceptions, read the traceback to find the throwing line, then `git log --oneline -- <file>` to find the introducing commit:

```bash
git log --oneline -10 -- <suspect-file>
```

### 2. Identify the introducing PR + author

```bash
# Most recent commits touching the suspect file
git log --oneline -- <file> | head -5

# Map a commit back to its PR
gh pr list --search "<commit-sha-or-keywords>" --state merged --json number,title,author

# Or directly:
gh pr view <number> --json author,title
```

The author's GitHub login is what you'll tag in the new PR (`--assignee`, `--reviewer`, and the `@mention` in the body).

### 3. Fix locally first (validation)

The engineer's policy: fix locally before opening the PR, so they can verify the patch in his running dev env before anything goes to GitHub.

Apply the fix directly in the engineer's current working tree. Don't commit. Confirm:

- TypeScript compiles (`pnpm exec tsc -b` from `frontend/`)
- For backend: `uv run ruff check` + `uv run ruff format --check` in `backend/`
- The engineer visually verifies the crash is gone (they'll tell you "ok it works")

ONLY after the engineer confirms the fix works, proceed to step 4.

### 4. Worktree off develop + apply the fix

Always work in a worktree — never commit a develop hotfix to the engineer's feature branch.

```bash
git fetch origin develop --quiet
git worktree add /tmp/wt-<short-fix-name> -b fix/<short-fix-name> origin/develop
```

Re-apply the same fix in the worktree (the Edit tool's `file_path` must point at `/tmp/wt-<short-fix-name>/...`). Quick typecheck inside the worktree if frontend; for backend the CI will catch issues so local re-check is optional.

### 5. Commit + push

Commit message must:
- Use conventional commits (`fix(scope): one-line summary`).
- Reference the regression source in the body (the introducing PR number if known).
- Include the standard `Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>` footer.

```bash
cd /tmp/wt-<short-fix-name>
git add <file>
git commit -m "$(cat <<EOF
fix(<scope>): <one-line summary>

<2–4 sentences: what was happening, why, what this changes.>

Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>
EOF
)"
git push -u origin fix/<short-fix-name>
```

### 6. Open the PR — tagged author, AI disclosure, root cause, alternatives

The PR body is the most important part. Required sections:

1. **Author ping line** — opens with `Hey @<author> 👋 — heads-up, automated drive-by fix from the engineer's Claude Code agent.` Sets the tone immediately.
2. **What's happening** — code snippet of the offending block (file:line) plus a clear explanation of the bug.
3. **Fix** — the diff in narrative form + the one-liner code change.
4. **Alternatives considered** — at least two other ways the author might prefer to solve it. Shows respect for the author's preferences.
5. **Verified** — bullet list of what was confirmed (reproduced crash on the engineer's branch, applied fix locally, typecheck clean, hot-reload showed the route loading).
6. **Disclosure** — final paragraph: "I'm an AI agent (Claude Code) acting on the engineer's request. The fix and PR text are mine; the engineer approved the action before I opened this. Tagging you so the original author has eyes on the change to their code — feel free to push back, suggest an alternative, or just merge as-is."

Open with:

```bash
gh pr create --base develop \
  --title "fix(<scope>): <one-line summary>" \
  --body "<body per template above>" \
  --assignee <author-login> \
  --reviewer <author-login>
```

### 7. Enable auto-merge

```bash
gh pr merge <pr-number> --auto --squash
```

If branch protection requires an approval, auto-merge waits until the author approves. Surface that to the engineer: "If branch protection requires an approval, auto-merge will wait for <author> to ✅."

### 8. Re-apply locally on the engineer's branch (uncommitted)

After pushing the hotfix PR, re-apply the same fix to the engineer's current working tree as an **uncommitted** local change. This lets the engineer keep developing without waiting for develop to merge + propagate.

Note in the wrap-up message: when PR lands on develop and the engineer pulls develop into his feature branch, the merged file will match his local copy and `git checkout -- <file>` will revert his local diff cleanly.

### 9. Clean up worktree

```bash
git worktree remove /tmp/wt-<short-fix-name>
```

## PR body template

```markdown
Hey @<AUTHOR_LOGIN> 👋 — heads-up, automated drive-by fix from the engineer's Claude Code agent. They hit <ONE-LINE-DESCRIPTION-OF-CRASH> on <FEATURE/BRANCH-OR-ROUTE> and I traced it back to <INTRODUCING-PR-OR-COMMIT-LINK>. Posting the fix here so develop is unblocked; please review and adjust if you'd rather take a different approach.

## What's happening

`<file:line-range>` (today's `develop`):

\`\`\`<lang>
<offending code snippet>
\`\`\`

<2-3 sentence root-cause explanation. Be specific about the mechanism — e.g.
"Zustand uses Object.is for change detection; a fresh object literal on every
selector call schedules a re-render, which re-runs the selector, which returns
yet another new object — infinite loop until React bails.">

Triggers <when / where the bug manifests in real use>.

## Fix

<Narrative: what changed and why this resolves the loop / exception / crash.>

\`\`\`<lang>
<the one-line or few-line fix>
\`\`\`

## Alternatives considered

- <Alt 1 — one sentence>
- <Alt 2 — one sentence>

Went with `<chosen approach>` because <why, in one sentence>.

## Verified

- The engineer reproduced the crash on his branch (`<branch>`, PR #<number>) which has `develop` merged in.
- Applied this fix in his local working copy → Vite hot-reloaded → route loads without errors.
- `<typecheck/lint command>` clean.

## Disclosure

I'm an AI agent (Claude Code) acting on the engineer's request. The fix and PR text are mine; the engineer approved the action before I opened this. Tagging you so the original author has eyes on the change to their code — feel free to push back, suggest an alternative, or just merge as-is.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
```

## Reference: the canonical example

PR #1466 (`fix(viewer): wrap vertical-exaggeration actions selector in useShallow`) — followed every step of this skill end-to-end. Use it as the template if you want to see the exact tone and structure that the engineer approved.

## Gotchas

- **Celery workers don't hot-reload** — for backend hotfixes that touch Celery tasks, `docker compose restart celery-worker celery-heavy-worker` is required in step 3 before the engineer can verify. See the `run-branch` skill for details.
- **Don't fix in the c2 working copy and forget to revert** — step 3's local fix must be reverted before step 4 (worktree). Then re-applied as the uncommitted local change in step 8. Easy to miss; check `git status` between phases.
- **Author search can fail** — if `git log` doesn't show a clear introducing commit, fall back to `gh pr list --search "<filename>" --state merged --limit 5` to find recent PRs that touched the file. If still ambiguous, ask the engineer who to tag.
- **The fix grew too big mid-investigation** — if while writing the fix you realise it's > 50 lines or > 3 files, stop and tell the engineer. Hotfix scope is minimal; bigger work belongs in a normal PR with proper review.
- **Force-push or rewrite** — never. The hotfix branch is one commit; one push. If something needs amending after push, add a follow-up commit rather than force-pushing.
- **Mergify / branch protection** — if the org has Mergify or required reviews, `gh pr merge --auto` will queue but not merge until the requirements are met. That's expected; flag it to the engineer rather than trying to bypass.

## What NOT to put in the PR

- Apologies on the engineer's behalf — the AI authored the fix, not them.
- Speculation about why the original author wrote the bug — keep it neutral, focus on the mechanism not the person.
- Links to the engineer's local plan files or any path under `~/...` (private to his machine).
- Stack traces from production / live customer data.
