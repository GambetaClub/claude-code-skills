---
name: babysit-prs
description: Monitor the engineer's open PRs on a recurring schedule — address new review comments, flag PRs that are ready to merge (approved + green + mergeable) for the engineer to merge themself, and resolve merge conflicts by pulling develop in via a git worktree. Use when the engineer says "babysit my PRs", "watch my PRs", "monitor PRs every Nm", "keep an eye on my PRs", or similar. Always works on git worktrees, never in the main working tree. Never merges PRs on its own.
---

# Babysit PRs

Recurring loop: poll the engineer's open PRs, surface what changed, act on safe items, ask before anything that needs judgment.

## How to invoke

When the engineer triggers `/babysit-prs` (or says "babysit my PRs"), **always start a recurring loop automatically** — run the first iteration immediately, then use `ScheduleWakeup` with `delaySeconds: 300` and `prompt: "/babysit-prs"` to schedule the next check. No need to ask; just confirm the cadence in the first report ("Checking every 5 min.").

## Each iteration

1. **List open PRs:** `gh pr list --author @me --state open --json number,title,isDraft,mergeable,mergeStateStatus,reviewDecision`
2. **For each non-draft PR**, fetch comments + reviews:
   ```bash
   gh api repos/<owner>/<repo>/pulls/<num>/comments
   gh api repos/<owner>/<repo>/issues/<num>/comments
   gh api repos/<owner>/<repo>/pulls/<num>/reviews
   ```
3. **Filter to events since the last iteration** — track timestamps to avoid re-flagging items already surfaced.
4. **Act per the rules below.** If no events and no eligible auto-merges, report a one-line "no change" and stop.

## Rules of engagement

### Skip
- Draft PRs (`isDraft: true`).
- Any PR the engineer has told you to hold this session (e.g. "don't merge the CRS one even if approved" — honor it for the whole session).

### Merge-ready flagging (never auto-merge)
Never run `gh pr merge`, under any circumstances, even when a PR looks fully eligible. Always let the engineer merge themself. Flag a PR as merge-ready in the report when all four hold:
- `reviewDecision == "APPROVED"` OR at least one APPROVED review with no REQUEST_CHANGES outstanding.
- `mergeStateStatus == "CLEAN"`.
- All `statusCheckRollup` entries are `SUCCESS`/`NEUTRAL`/`SKIPPED`.
- No unresolved teammate comments raising a product/architecture concern that hasn't been replied to.

Report it once when it first becomes eligible ("#1432 is approved + CI green + mergeable — ready for you to merge whenever."); don't re-flag it every subsequent loop unless something about it changed.

### Merge conflicts (`mergeStateStatus == "DIRTY"` or `mergeable == "CONFLICTING"`)
1. `git worktree add /tmp/pr-<num>-merge origin/<branch>` — **never** check out in the main tree.
2. `git fetch origin develop && git merge origin/develop --no-edit`.
3. If clean: push, clean up worktree.
4. If conflicts: **spawn an `Agent` (`model: "opus"`) to resolve them in that worktree.** Don't resolve them yourself in the main loop. **One agent per conflicted PR, each with its own worktree** — when several PRs conflict, spawn them all in a single message so they run in parallel. Give the agent the worktree path, the conflicted file list, and the PR's intent, and tell it to resolve, run the relevant checks, and report the resolution per file — **commit but never push**.
5. When the agent reports back: present the per-file resolution to the engineer and **ask before pushing**. Don't force-push without explicit OK.
6. After every worktree operation: `git worktree remove --force` to clean up.

### New review comments
Treat **self-reviews** (a `COMMENTED`/`REQUEST_CHANGES` review left by `<your-gh-username>` themself, e.g. "Self-review verdict: ...") as real actionable feedback, not noise — read them with the same scrutiny as a teammate's review and extract every concrete "key concern" / "suggested fix" / "nit" it raises.

- **Trivial / mechanical** (typos, rename, hasValue() swaps, dead-branch removal, import order, stale docstring/comment, reusing an existing helper instead of reimplementing it): fix in a worktree, push, comment on PR with what was addressed.
- **Non-trivial** (real logic changes, performance, leaks, architecture pushback): summarize for the engineer with proposed fix and ask before touching code. Never push speculative fixes. This applies even to self-reviews — a self-review flagging a real bug/race/missing test still needs a go-ahead before code changes, since the fix itself is a judgment call.
- **Product/direction pushback** (e.g. "should we remove the X concept entirely?"): always defer to the engineer; never reply autonomously.

After applying any fix (from a teammate or a self-review), always post a PR comment summarizing what was applied and from which comment/review it came (e.g. "Applied from self-review: delegate to `downloadBlob` instead of reimplementing blob-download in `triggerDownload`. Skipped: nit about missing test — flagging for you.") — don't let a fix land silently.

### After pushing fixes
- Wait for CI to go green before posting a re-review comment (`@reviewer — pushed <sha>, addresses X, Y, Z`).
- Use Bash `run_in_background` with an `until` loop on `gh pr view <num> --json statusCheckRollup` — do **not** poll with `sleep` chains.

## Model for implementation

Any subagent spawned to actually implement a fix (worktree edits, not just reading/reporting) must use `claude-opus-4-8` (`model: "opus"` on the `Agent` tool). Research/summary-only agents can use the default.

## Worktree hygiene

- Always `git worktree add /tmp/pr-<num>-<purpose>` (not under `.claude/worktrees` — those are for review).
- Symlink `node_modules` from the main repo for fast type-checks: `ln -s <main>/frontend/node_modules /tmp/pr-<num>/frontend/node_modules`.
- But if pre-commit hooks fail with subpath-resolution errors (`Cannot find module '@scope/pkg/subpath'`), `rm` the symlink and run `pnpm install` in the worktree — pnpm hoisting breaks under symlinks for some packages.
- Pre-existing `tsc -b` errors on develop (e.g. `@atlaskit/pragmatic-drag-and-drop` subpath imports) are tooling noise — verify by running tsc on main develop; if they're pre-existing, ignore.
- Never use `--no-verify` on commits unless the engineer explicitly asks.

## gh auth quirks

The active gh account can flip between `<your-gh-username>` and `<your-other-gh-account>` mid-session — `<your-other-gh-account>` cannot see your GitHub org repos. If `gh pr list --author @me --state open` returns `[]` unexpectedly:

```bash
gh auth status   # check active account
gh auth switch --user <your-gh-username>
```

Then retry. Note this in your update so the engineer knows.

## Reporting

Keep each iteration's output tight:
- **Acted:** "Fixed #1432's typo nit, pushed, commented."
- **Ready to merge:** "#1432 is approved + CI green + mergeable — ready for you to merge whenever."
- **Asked:** "PR #1427 — new <ux-lead-gh> review with 4 blocking items. Want me to fix 1+2+3 in a worktree, or hold?"
- **No-op:** "No change since last loop. #1427 still awaiting your call on the engineer's comment."

Do not narrate the polling. State only what changed and what (if anything) you did or are asking about.

## Lessons the engineer has reinforced

- **Never auto-merge.** Even fully green + approved PRs just get flagged as ready — the engineer merge them themself.
- **Conservative on judgment calls.** When in doubt, ask. They'd rather skip an iteration than have you push something they wouldn't have shipped.
- **Per-PR holds stick for the whole session.** "Don't merge X even if approved" is permanent until session end.
- **Drafts are explicitly off-limits** unless the engineer asks you to look at one.
- **They'll handle product-direction comments themself.** You can flag them; don't reply.
- **CI must be green before re-review comments** — posting "addressed your review" while CI is red wastes the reviewer's time.
