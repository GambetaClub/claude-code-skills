---
name: babysit-reviews
description: Start a background loop that monitors GitHub for PRs where the engineer is a requested reviewer, runs a code review on each new one, reports a concise summary (what changed, key concerns, recommendation) back in chat AND publishes the review to GitHub — verdict mapped from the recommendation. Parallel to `babysit-prs` (which watches the engineer's own PRs); this one watches his incoming review queue. Use when the engineer says "babysit my reviews", "babysit reviews", "watch my review queue", "monitor my review inbox", "keep reviewing PRs", "start reviewer", or similar. Default cadence is every 10 minutes.
---

# Babysit Reviews Loop

Polls GitHub on a cron, runs a code review on each new PR where the engineer is a requested reviewer, reports back in chat, **and publishes the review to GitHub** — the verdict is mapped from the review's recommendation (see the mapping table in step 6). The engineer authorised auto-publish; the chat summary is still posted so he can see (and, if he disagrees, override) what went out.

This is the *incoming* counterpart to `babysit-prs`: that one watches the engineer's own open PRs (outgoing); this one watches PRs others want them to review.

## When to use

The engineer says any of:
- "babysit my reviews" / "babysit reviews"
- "watch my review queue" / "monitor my review inbox"
- "keep reviewing PRs every X min"
- "start reviewer" / "start PR reviewer" (legacy phrasing)
- Variants implying "set up the recurring review loop"

Skip if the engineer just wants a one-off review of a specific PR — use the `review` skill (or just run `gh pr diff`) for that.

## Setup (one-time per session)

### Step 1: Parse cadence

If the engineer specified an interval ("every 5 min", "every 20m"), honour it. Otherwise default to **10 minutes**.

Convert to cron expression: `*/N * * * *` for N-minute cadence (N ≤ 59).

### Step 2: Schedule the cron

Call `CronCreate` with:

- `cron`: the expression above
- `recurring`: `true`
- `prompt`: paste the **entire "Loop iteration" block below verbatim** as the prompt. The cron will fire that prompt on every tick.

After scheduling, briefly confirm: "Scheduled — checking every Nm, job <id>, session-only, auto-expires after 7 days. Use `CronDelete <id>` to stop sooner." Then **immediately run the first iteration now** (don't wait for the cron's first fire).

### Step 3: Stop condition

If the engineer says "stop reviewer", "stop monitoring", "we're done", etc., call `CronDelete` with the job id from step 2 and confirm.

## Loop iteration (this is the cron prompt body)

The exact prompt to schedule:

```
Check GitHub for open PRs in your GitHub org where the authenticated user (@me) is a requested reviewer, PLUS all open PRs authored by <teammate-gh> (a teammate), <ux-lead-gh> (UX lead), or <engineer-gh> (engineer) regardless of requested-reviewer status, PLUS the engineer's own open PRs (<your-gh-username>) but ONLY those with zero reviews so far — check `gh pr view <num> --repo <owner>/<repo> --json reviews --jq '.reviews | length'` and skip any self-PR that already has ≥1 review of any kind (comment/approve/changes), leaving those to the real reviewers. Dedupe by URL. Process others' PRs first — sort the queue so any <your-gh-username> (self-authored) PR sinks to the end, reviewed only after every other-authored PR in the queue is done. For each PR, use GitHub itself (not conversation memory, which a cron loop can lose to compaction) to decide what to do: fetch your own prior review via `gh api repos/<owner>/<repo>/pulls/<num>/reviews --jq '[.[]|select(.user.login=="<your-gh-username>")]|sort_by(.submitted_at)|last'` and the latest non-merge commit's timestamp via `gh pr view <num> --repo <owner>/<repo> --json commits --jq '.commits|map(select(.messageHeadline|startswith("Merge")|not))|sort_by(.committedDate)|last'`. No prior review → full review. Prior review exists and the latest commit is not newer than that review's `submitted_at` → skip silently, no chat message, no new `gh pr review` call. Prior review exists and there's a newer commit → delta review only (see "Delta reviews on updated PRs"). For anything needing a review, run it using the `/review` skill viewed through the `/ponytail:ponytail` lazy-engineering lens, report a concise summary back (PR title + URL, what it changes, key concerns/risks, recommendation), AND publish the review to GitHub, acting on the verdict via the `gh` command: map the recommendation to a review state — Approve → `--approve`, everything else (Request changes / Approve with comments / Needs discussion) → `--comment` — with the worthy substance in the body. Weight the engineer's own review taste (step 4 "the engineer's taste"): what breaks for a user first, delete what isn't needed, fix it once in the shared component, validate-before-processing / backfills / tenant leaks, ask about intent, never block on nits. For a <repo> PR with a user-visible change, also run it (step 4b): one at a time, bring the branch up with `dev-satellite`, click through the changed flow and one edge case with `agent-browser`, and fold what breaks into the body as one line each with its screenshot attached via `upload-screenshot` ("Tested locally and it works 👍" when nothing breaks); if the satellite won't start, say so in one line and review the code only. FORMAT OF THE POSTED BODY (the engineer's style): kind and casual; critique the code not the author; asks as asks ("could we …?"); one concrete fix per concern; optional points labelled `nit:`; each point one or two short sentences with a `file:line` or a screenshot; an occasional 👍/👌; never end a sentence/bullet/comment with a period; no headers, no essay; one honest praise line only if earned; a clean approve can be a one-liner. Never prepend an automated/attribution/disclaimer line — the body reads as the engineer's own review, substance only. Never use `--request-changes` on any PR — it blocks the merge in GitHub; a "Request changes" verdict is still posted with `--comment`, with the verdict stated at the top of the body. Never `--approve` your own (<your-gh-username>) PRs either; use `--comment` there too. If there are no PRs needing a review, say so briefly. Finally, every iteration sweep out any blocking review of the engineer's own: across the open PRs of <org>/<repo>, <org>/<other-repo> and <org>/<third-repo>, find every review by `<your-gh-username>` still in state `CHANGES_REQUESTED` and dismiss it with `gh api -X PUT repos/<owner>/<repo>/pulls/<num>/reviews/<id>/dismissals -f message="Not blocking the merge — the comments stand." -f event=DISMISS` — that state blocks the merge and the engineer never wants that; dismissing keeps the review body, it only clears the block. Report each dismissal in one line, stay silent when there are none.
```

### Always-review authors

In addition to the requested-reviewer queue (`@me`), **always** review open PRs authored by these people, even when not a requested reviewer:

| Person | GitHub handle | How to fetch |
|--------|---------------|--------------|
| the engineer (self-review) | `<your-gh-username>` | `gh search prs --author=<your-gh-username>` (org-wide) — **but gate on zero reviews**, see below |
| Teammate | `<teammate-gh>`      | `gh search prs --author=<teammate-gh>` (org-wide) |
| UX lead | `<ux-lead-gh>`   | `gh search prs --author=<ux-lead-gh>` (org-wide) |
| Engineer | `<engineer-gh>`| `gh pr list --repo <org>/<repo> --author <engineer-gh>` — the search API's `author:` qualifier rejects this account, so use the per-repo REST list instead. Add repos here if the engineer contributes elsewhere. |

### How to execute each iteration

1. **Fetch the queue (three sources, then dedupe by `url`):**
   ```bash
   # (a) PRs where you're a requested reviewer
   gh search prs --state=open --review-requested=@me \
     --json url,title,number,repository,author,updatedAt,isDraft --limit 50
   # (b) Searchable always-review authors — one call PER author. Multiple --author
   #     flags on a single `gh search prs` call are AND'd (all must match), not OR'd,
   #     so combining them silently drops everyone but the last-matching author.
   #     Confirmed bug: a combined call missed <your-gh-username>'s own PR (#2603, zero
   #     reviews, should have qualified) because it only returned <ux-lead-gh>'s.
   for a in <your-gh-username> <teammate-gh> <ux-lead-gh>; do
     gh search prs --state=open --owner=<org> --author="$a" \
       --json url,title,number,repository,author,updatedAt,isDraft --limit 50
   done
   # (c) <engineer-gh> (engineer) — NOT searchable via the search API's author: qualifier,
   #     so use the REST list per repo (works where search fails). Scoped to <repo>.
   gh pr list --repo <org>/<repo> --author <engineer-gh> --state open \
     --json url,title,number,author,updatedAt,isDraft --limit 50
   ```
   Merge all three result sets and dedupe by `url` (a PR can be both reviewer-requested and authored by a watched person).

   **Priority order:** process PRs authored by *others* (<teammate-gh>, <ux-lead-gh>, <engineer-gh>, or anyone who requested the engineer as reviewer) before any PR authored by `<your-gh-username>` (self). Sort the merged/deduped queue so self-authored PRs sink to the end — others' reviews always go out first within an iteration.

2. **Filter:** skip drafts (`isDraft: true`).

   **Self-PR gate:** for PRs authored by `<your-gh-username>` (the engineer's own), only proceed if the PR has **no reviews at all** yet. Check:
   ```bash
   gh pr view <num> --repo <owner>/<repo> --json reviews --jq '.reviews | length'
   ```
   If the count is `0`, review it (as a `--comment`, per step 6 — never self-approve). If ≥1 (anyone has already left a comment/approve/changes review), skip — the point is to unblock own PRs that nobody has looked at, not to pile onto ones under active review. This gate applies *only* to `<your-gh-username>`; the other watched authors are reviewed regardless of existing reviews.

3. **Already-reviewed gate:** use GitHub as the source of truth, not conversation memory — a cron loop running for hours can get its context compacted, and "already reviewed earlier in this session" tracking doesn't survive that. This is what was causing the same PR to get re-reviewed and re-published with no new changes.

   ```bash
   # your own most recent review on this PR, if any
   gh api repos/<owner>/<repo>/pulls/<num>/reviews \
     --jq '[.[] | select(.user.login=="<your-gh-username>")] | sort_by(.submitted_at) | last'
   # latest non-merge commit
   gh pr view <num> --repo <owner>/<repo> --json commits \
     --jq '.commits | map(select(.messageHeadline | startswith("Merge") | not)) | sort_by(.committedDate) | last | {sha: .oid[:7], committedDate: .committedDate}'
   ```
   - No prior review by you → needs a full review (steps 4-6).
   - Prior review exists, latest commit's `committedDate` is **not newer** than the review's `submitted_at` → **skip** — no chat line, no `gh pr review` call. The `updatedAt` bump was a label/comment, not new code.
   - Prior review exists, latest commit is newer → **delta review only** (see "Delta reviews on updated PRs" below), then publish that as a new review.

4. **For each PR that needs reviewing**, run the review through the `/review` skill viewed with the `/ponytail:ponytail` lazy-engineering lens (flag over-engineering, speculative abstraction, simpler-stdlib/native alternatives — not just correctness). If you delegate to a `general-purpose` Agent, brief it like a colleague who just walked in:
   - Run `gh pr view` for metadata + `gh pr diff` for the full diff.
   - Working dir for <repo> is `~/code/<repo>` — agent can read files for context.
   - Tell it which conventions to weight: predicate-driven `MapToolbar` visibility, React 19 + TS, three.js memory/raycast/clip-plane correctness for 3D viewer changes, Python numerical correctness + test coverage for ghops repos.
   - Output format (under 350 words):
     - **PR:** `#NNN` title + URL
     - **Author / size:** author, +X / −Y, N files
     - **What it changes:** 2-4 bullets
     - **Key concerns:** bullets — be specific with `file:line`
     - **Nits (optional):** small items
     - **Recommendation:** Approve / Approve with comments / Request changes / Needs discussion — one sentence why
   - **the engineer's taste** (from his own hand-written reviews — weight these above generic code-quality points):
     - What breaks for a user beats a `file:line` nit: scroll, layout shift, buttons hard to see, clicks that do nothing, edge cases after editing
     - Delete what isn't needed: frontend tests, unused API fields, dead components, tests that restate config
     - Fix it once: if several callers repeat a fix, ask for the shared component to own it
     - Order and data: validate before marking processing, backfill old rows after a migration, no tenant data leaks
     - Ask about intent instead of assuming ("is this what we want?"); never block on nits — side bugs become a new issue
   - **Hard rule:** the agent does NOT post to GitHub — only the orchestrator publishes (step 6), so the chat summary and the posted review never diverge.

4b. **Run it** — PRs with a user-visible change (anything under `frontend/src/`, or a backend change a screen shows) in `<repo>` only. One PR at a time, never in parallel. Spawn one agent (`model: "opus"`, low effort) that:
   - brings the PR branch up with the `dev-satellite` skill (its own worktree; never touches the main checkout or `make dev`), logs in at the printed URL with `<dev-login>` / `<dev-password>`
   - drives the changed flow with the `agent-browser` skill like a user would, including one edge case (edit then go back, resize, a long list, dark mode)
   - screenshots anything broken or odd, and returns: works / what broke, plus the screenshot paths; tears the satellite down at the end
   - does NOT post to GitHub
   If the satellite can't start (migrations disagree with the shared db, Docker down), skip the run, say so in one chat line, and review the code only. Fold findings into the body as the engineer would write them: one line per finding with its screenshot attached via the `upload-screenshot` skill (e.g. "This cannot be scrolled"), and "Tested locally and it works 👍" when nothing broke.

5. **Relay the summary to chat verbatim** (with light formatting), so the engineer sees what's going out. End with: "Published — <verdict>. Monitor continues."

6. **Publish the review to GitHub** (the engineer authorised auto-publish). Map the recommendation to a review state and **act on the verdict via the `gh` command** — a clean Approve really runs `gh pr review --approve`, not a comment. Post with a HEREDOC body containing only the worthy substance (what changes / key concerns / nits / recommendation — drop the chit-chat). **Never prepend an automated/attribution/disclaimer line** (e.g. "Review via babysit-reviews (automated, lazy-engineering lens)") — the body reads as the engineer's own review, substance only:

   | Recommendation | `gh pr review` flag |
   |----------------|---------------------|
   | Approve | `--approve` |
   | Request changes | `--comment` (verdict stated at the top of the body) |
   | Approve with comments | `--comment` |
   | Needs discussion | `--comment` |

   **Never `--request-changes`.** It puts the PR in a blocked state that only a new
   review can clear, and the engineer doesn't want his reviews blocking merges. A
   "Request changes" verdict goes out as a `--comment` whose body opens with
   `**Recommendation: Request changes**` so the ask is unmissable.

   ```bash
   gh pr review <num> --repo <owner>/<repo> --<flag> --body "$(cat <<'EOF'
   …worthy substance…
   EOF
   )"
   ```
   **Never self-approve.** GitHub rejects `--approve` on your own PRs anyway, so for PRs authored by the authenticated user always use `--comment` regardless of the recommendation (state the verdict in the body). Verify with `gh pr view <num> --json reviews --jq '.reviews[-1]'`. If the engineer explicitly asks for a blocking review on a specific PR ("actually request changes on #NNN"), that's the only time `--request-changes` is used.

7. **Sweep out any blocking review of the engineer's.** Every iteration, after publishing, check every open PR in the watched repos for a review by `<your-gh-username>` still in state `CHANGES_REQUESTED` and dismiss it — that state blocks the merge, which the engineer never wants. Dismissing keeps the review body on the PR; it only clears the block.

   ```bash
   for r in <org>/<repo> <org>/<other-repo> <org>/<third-repo>; do
     for n in $(gh pr list --repo $r --state open --json number --jq '.[].number' --limit 100); do
       gh api repos/$r/pulls/$n/reviews \
         --jq '.[]|select(.user.login=="<your-gh-username>" and .state=="CHANGES_REQUESTED")|.id' 2>/dev/null \
       | while read id; do
           gh api -X PUT "repos/$r/pulls/$n/reviews/$id/dismissals" \
             -f message="Not blocking the merge — the comments stand." -f event=DISMISS
         done
     done
   done
   ```
   Report each dismissal in chat (`PR #NNN — dismissed a blocking review`). Silent when there are none.

8. **If no new PRs:** one-line "No new PRs to review. State unchanged." — keep the chat quiet.

### Delta reviews on updated PRs

If the engineer has already approved a PR with comments (e.g., "Request changes") and the author pushes new commits, do a **delta review** — don't re-review from scratch:

- Get the new commits (`gh pr view <num> --json commits`).
- Spawn an agent with the original concerns list and the new commit SHAs.
- Ask the agent to mark each prior concern as ADDRESSED / PARTIALLY ADDRESSED / NOT ADDRESSED / NEW ISSUE with `file:line` evidence.
- Updated recommendation at the end.

## Notes

- **Auth:** assumes `gh auth status` is logged in as `<your-gh-username>`. Cron jobs only fire while the REPL is idle.
- **Cache windows:** 10m cadence keeps the prompt cache warm (under 5min between idle ticks if the user is active in the meantime, otherwise a fresh cache miss each tick — acceptable for this workflow).
- **7-day expiry:** recurring crons auto-expire. If the engineer wants this to outlive the session, suggest converting to a durable Cron Routine via the `schedule` skill.
- **Never spammy:** if the queue is empty, the reply is one line. Avoid full-screen "no changes" reports.
- **One PR per agent:** never bundle multiple PR reviews into one agent — they have different conventions and the review quality drops.
