---
name: review-prs
description: List open PRs the user could review on GitHub, sorted by how long they've been waiting, then let the user pick which to review. Use when the user asks "what PRs do I need to review?", "any PRs to review?", "show me open PRs", or similar. Defaults to the current repo; falls back to org-wide search when run outside a git repo.
---

# Review Open PRs

Surfaces PRs the user could review, with waiting time and review status flags. Then lets the user pick which one(s) to dive into — the actual review uses your normal workflow (worktree + read code).

## When to Use

- User asks: "any PRs to review?", "what's open on GH?", "show me PRs I need to review", "PR queue", "what's waiting on me?"
- After landing their own work and looking for what's next

## How to Execute

### Step 1: Resolve the user's GH login

```bash
gh api user --jq .login
```

If `gh auth status` shows multiple accounts, the active one is what `gh` will use. If the user mentions a specific account (e.g. work vs personal), call `gh auth switch -u <name>` first.

### Step 2: Determine scope

- **In a git repo:** scope to the current repo. Get owner/name from `git remote get-url origin` (parse `github.com/<owner>/<name>.git`).
- **Outside a repo, or user explicitly asks for org-wide:** use `gh search prs --owner <org>` with appropriate filters.

Confirm with the user if the scope is ambiguous.

### Step 3: Fetch PRs with reviews and review requests

Use the GraphQL API in one round-trip — REST is too chatty:

```bash
gh api graphql -f query='query {
  viewer { login }
  repository(owner: "<owner>", name: "<name>") {
    pullRequests(states: OPEN, first: 50, orderBy: {field: UPDATED_AT, direction: DESC}) {
      nodes {
        number title isDraft
        author { login }
        createdAt updatedAt
        reviews(first: 20) { nodes { author { login } state submittedAt } }
        reviewRequests(first: 10) { nodes { requestedReviewer { ... on User { login } } } }
      }
    }
  }
}'
```

For org-wide, swap `repository(...)` for a `search` query with `query: "is:pr is:open org:<org> -author:<viewer> draft:false"`.

### Step 4: Classify each PR

For the viewer's login `me`:

- **Skip** PRs authored by `me` — those aren't review work.
- **Actionable** = `isDraft == false`. List these in the main table.
- **Draft (FYI)** = `isDraft == true`. List separately so the user knows what's coming.
- **Already reviewed by me** = any review in `reviews.nodes` where `author.login == me`. Flag in notes.
- **Requested from me** = `me` appears in `reviewRequests.nodes[].requestedReviewer.login`. Highlight prominently (🔔).

### Step 5: Compute waiting time

Wait time = `now - updatedAt` (last activity, not creation — covers responsiveness on iterating PRs).

Format:
- `< 1h` → "just now"
- `< 24h` → "Nh ago" (e.g. "3h ago")
- `≥ 24h` → "Nd ago" (e.g. "4d ago")

**Convert in Python or `date` math, not string parsing.** Today is whatever `date -u +%Y-%m-%dT%H:%M:%SZ` says — don't hardcode.

### Step 6: Present the list

Two tables:

**Actionable PRs (non-draft, not yours)** — columns: `#`, Author, Title, Last activity, Notes.
- Sort by waiting time descending? No — sort by **explicit review request first**, then by recency descending (newest activity first). Stale PRs at the bottom are usually stale for a reason.
- Truncate titles to ~60 chars.

**Drafts (FYI only)** — bullet list. Mention if a draft has a review request from the user (worth surfacing).

After the tables, give a one-paragraph "my take" recommending which 1-2 PRs to prioritise (explicit requests > untouched PRs > already-touched).

Then ask: "Which one(s) do you want to review?"

### Step 7: On user selection

Once the user picks a PR (or PRs), kick off the review using the existing review flow:
1. Create a worktree (`EnterWorktree` if available, else `git worktree add`).
2. Fetch the PR branch (`git fetch origin pull/<n>/head:pr-<n>-review && git checkout pr-<n>-review`).
3. Read the PR description and the diff stats (`gh pr view <n>` and `gh pr diff <n> --stat`).
4. Walk the changed files in priority order, focusing on logic over tests/fixtures.

Don't auto-run tests or builds unless the user asks. Just review the code.

## Edge Cases

- **No open PRs:** say so and suggest checking other repos or the org.
- **All PRs are drafts:** still show them as FYI.
- **PR is huge (>2000 LOC):** flag it in the table (e.g. "⚠ 2.5k LOC") so the user knows what they're committing to.
- **`gh auth status` shows wrong active account:** offer to switch before fetching.
- **GraphQL returns empty:** check repo visibility; the active gh account may not have access. Offer to switch accounts.

## What NOT to Do

- Don't auto-pick a PR for the user — always show the list and let them choose.
- Don't review a PR you're not sure they want reviewed (e.g. one they explicitly skipped last time).
- Don't run the test suite or any build commands during the listing phase — this is just a triage tool.
