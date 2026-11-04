---
name: log-ticket
description: Quick-log a ticket as a GitHub issue in <org>/<repo>. Defaults to the <project-name> project, no milestone (only if user names one). Labels, Status, and Sprint are all learned at runtime from the most recently created issues in the project — never hardcoded, since the label set and workflow conventions drift over time. Also creates the corresponding Tickets/<title>.md in the engineer's vault and writes the issue URL back. Use when the engineer says "log a ticket", "make a ticket for X", "push this to GH", "add a ticket about Y", "log [topic] to GitHub", or similar.
---

# log-ticket

The engineer's one-shot ticket workflow: a brief description → a GitHub issue (right project, sprint, status, labels) + a corresponding ticket file in the vault.

## When to use

Trigger phrases:
- "log a ticket: <title>"
- "make a ticket for <X>"
- "log [X] to GitHub"
- "push this to GH"
- "add a ticket about <X>"
- Variations like "create issue for <X>", "log [X] as ticket"

If the user only wants ticket-refinement notes captured from a meeting (no GitHub push), use `ticket-logging` instead. If they want to update an existing issue, use `gh issue edit` directly.

## Defaults (don't ask unless the user overrides)

- **Repo**: read `repo:` from `~/code/notes/GitHub.md` frontmatter. Default `<org>/<repo>`.
- **Project**: `<project-name>` — org `<org>`, project number `<N>`, project ID `<PROJECT_ID>`.
- **Milestone**: none, unless the user explicitly names one (e.g. "milestone: Automated Ground Modeling").
- **Assignee**: `@me`.
- **Labels, Status, Sprint**: NOT hardcoded. These three drift over time (labels get renamed/retired, Status option names change, sprint-at-creation conventions shift), so every run learns them fresh from the most recently created issues in the project — see [Step 0: Learn current conventions](#step-0-learn-current-conventions).

Field IDs (`Status` field `<STATUS_FIELD_ID>`, `Sprint` field `<SPRINT_FIELD_ID>`, project ID `<PROJECT_ID>`) are structurally stable — it's the *option names/values inside them* that drift. If a `gh` mutation 404s on the field ID itself, re-resolve via `gh project field-list 28 --owner <org> --format json`.

## Body content rules — IMPORTANT

The agent MUST NOT add content the engineer didn't provide. Tickets are intentionally thin — the engineer and the team refine them later (that's what the `to-refine` label is for).

Forbidden:
- No assumptions about scope, requirements, or constraints.
- No invented implementation details — API shapes, library choices, algorithm picks, architecture sketches.
- No "Refinement" / "Open Questions" sections seeded with guesses.
- No invented related-work links, milestones, or labels the user didn't mention.
- No padding the body to "look complete".

Allowed:
- The user's words, lightly cleaned (typos, punctuation, casing).
- Light Markdown structure (`## Decision` / `## TODO` / `## Context`) ONLY where the user's content naturally maps to those buckets.
- Wikilinks for vault references (people, projects) the user actually named.
- The attribution footer (added automatically in Step 4: Create the issue).

If the user gave only a title, the body is one sentence rephrasing it. Nothing else. The `to-refine` label is what signals "this needs filling in" — don't pre-fill.

The skill's job is to capture intent verbatim, not to design.

## Workflow

### Step 0: Learn current conventions

Do this first, every run — don't reuse conclusions from a past conversation, since labels/status options/sprint habits change.

```bash
# 1. Labels that currently exist (the only valid choices — never invent or reuse a retired name)
gh label list --repo <repo> --limit 100

# 2. Recent issues + their labels, to see current naming and co-occurrence patterns
gh issue list --repo <repo> --limit 30 --state all --json number,title,labels,createdAt

# 3. Status field's current option names (e.g. "Backlog" may since have been renamed "New")
gh api graphql -f query='
query {
  organization(login: "<org>") {
    projectV2(number: <N>) {
      field(name: "Status") { ... on ProjectV2SingleSelectField { id options { id name } } }
    }
  }
}'

# 4. Whether recent to-refine tickets get Status/Sprint set at creation, and which Status option
for n in <5-10 most recent issue numbers from step 2>; do
gh api graphql -f query='
query($n: Int!) {
  repository(owner: "<org>", name: "<repo>") {
    issue(number: $n) {
      projectItems(first: 5) {
        nodes {
          project { number }
          fieldValues(first: 10) {
            nodes {
              ... on ProjectV2ItemFieldSingleSelectValue { name field { ... on ProjectV2SingleSelectField { name } } }
              ... on ProjectV2ItemFieldIterationValue { title field { ... on ProjectV2IterationField { name } } }
            }
          }
        }
      }
    }
  }
}' -F n=$n --jq '.data.repository.issue.projectItems.nodes[] | select(.project.number==<N>) | .fieldValues.nodes[] | select(.field.name != null)'
done
```

From this, derive:

- **Valid labels**: only from the `gh label list` output — never a label from memory that might have been retired (e.g. `<priority-label>`). Pick the subset matching this ticket's content by looking at what similar recent issues used — domain/team routing labels (commonly named `team: <name>`, but confirm the current naming from the list), tech-surface labels (`frontend`/`backend`/`ux`-style, if still present), and a bug-vs-feature signal (`bug` label, or whatever the recent issues use for regressions) if this ticket is a defect. ALWAYS also apply `to-refine` (or its current equivalent — check it still exists in step 1; if renamed, use the renamed one and note the rename to the user).
- **Status**: find the option that recent freshly-logged `to-refine` tickets actually got (majority pattern from step 4). Use that option's *current* `id` from step 3 — don't hardcode a display name like "Backlog", since the name attached to the same ID can change.
- **Sprint**: check whether those same recent to-refine tickets had a Sprint set at creation. If most did NOT (i.e. sprint gets assigned later during refinement, not at logging time), leave Sprint unset by default. Only set a sprint if most recent tickets do have one at creation, or the user explicitly asks for a sprint (e.g. "log to sprint 4").
- If the pattern is ambiguous or step 4 returns too few comparable tickets, ask the user rather than guessing.

Only fall back to resolving a specific current sprint iteration (below) if you determined tickets like this one *do* get a sprint at creation, or the user asked for one.

```bash
gh api graphql -f query='
query {
  organization(login: "<org>") {
    projectV2(number: <N>) {
      field(name: "Sprint") {
        ... on ProjectV2IterationField {
          configuration { iterations { id title startDate duration } }
        }
      }
    }
  }
}' --jq '.data.organization.projectV2.field.configuration.iterations'
```

Pick the iteration where today is in `[startDate, startDate + duration days)`. If today falls outside any iteration ("between sprints"), stop and ask the user which sprint to use. User may override: "log to sprint 4" → parse + match by title.

### 1. Gather

Required: a **title** (one short imperative line).
Optional: a body. If the user gave a description, **preserve their voice** — light typo cleanup only. Structure as `## Decision` / `## TODO` / `## Context` where natural; otherwise just prose.

If the title is missing, ask. If only a title is given, generate a one-line body from it and proceed.

### 2. Vault ticket file

Write to `~/code/notes/Tickets/<Title>.md`. Title-case the filename, no trailing punctuation.

```yaml
---
tags: [ticket]
status: ready
related: []
milestone: <name or omit field>
sprint: <fill after Step 0's resolution, or omit if this ticket doesn't get one at creation>
---

# <Title>

<body>
```

Use `[[wikilinks]]` for vault references (people, projects). On GitHub these become plain text — that's fine.

### 3. Confirm

Briefly preview: **title** · **labels** (and why, per Step 0's pattern-match) · target repo · sprint (or "none — assigned during refinement") · status · milestone (if any) · first ~300 chars of body. Default to proceed unless the engineer objects — the engineer usually wants speed, not ceremony.

### 4. Create the issue

```bash
gh issue create --repo "<repo>" \
  --title "<title>" \
  --assignee @me \
  --milestone "<milestone>" \   # omit flag if no milestone
  --label "<l1>,<l2>" \         # omit flag if no labels
  --body "$(cat <<'EOF'
<body>

---
_Generated by Claude Code from `Tickets/<Title>.md`. Needs human refinement (label: `to-refine`)._
EOF
)"
```

`gh issue create` prints the issue URL on success. Capture it.

### 5. Add to project

```bash
gh project item-add <N> --owner <org> --url "<issue-url>" --format json | jq -r .id
```

Capture the project item ID.

### 6. Set Status (and Sprint, if applicable) fields

Use the option IDs resolved live in Step 0 — never a remembered ID from a past run, since option names (and in principle their IDs, if a field gets recreated) can change.

```bash
# Status — opt is the option id you resolved in Step 0 as the current "fresh to-refine ticket" status
gh api graphql -f query='
mutation($pid:ID!, $iid:ID!, $fid:ID!, $opt:String!) {
  updateProjectV2ItemFieldValue(input: {
    projectId: $pid, itemId: $iid, fieldId: $fid,
    value: { singleSelectOptionId: $opt }
  }) { projectV2Item { id } }
}' \
-f pid="<PROJECT_ID>" \
-f iid="<item-id>" \
-f fid="<STATUS_FIELD_ID>" \
-f opt="<status-option-id-from-step-0>"

# Sprint — ONLY run this if Step 0 determined tickets like this one get a sprint at creation,
# or the user explicitly asked for one.
gh api graphql -f query='
mutation($pid:ID!, $iid:ID!, $fid:ID!, $iter:String!) {
  updateProjectV2ItemFieldValue(input: {
    projectId: $pid, itemId: $iid, fieldId: $fid,
    value: { iterationId: $iter }
  }) { projectV2Item { id } }
}' \
-f pid="<PROJECT_ID>" \
-f iid="<item-id>" \
-f fid="<SPRINT_FIELD_ID>" \
-f iter="<current-iteration-id>"
```

### 7. Update the vault ticket frontmatter

Add / update:
- `status: synced`
- `github: <issue-url>`
- `synced_at: <today YYYY-MM-DD>`
- `sprint: <current iteration title>` — only if you actually set a Sprint in Step 6; otherwise omit the field.

### 8. Report

One short summary: **#NNNN** + URL · status (current option name) · sprint (name, or "none — set during refinement") · labels (and the recent-issue pattern they were matched from) · milestone (if any). Done.

## Label heuristics

There is no fixed label list — resolve it fresh each run from Step 0's `gh label list` output plus what similar recent issues actually used. As a rough, non-exhaustive guide to the *kinds* of labels this project tends to have (confirm current names, don't assume these exact strings still exist):

- Tech-surface labels — frontend/browser-side vs. backend/server-side work (React/TS/CSS/visualization vs. Python/Django/API/pipelines).
- A UX-design label — for UI/UX/wireframe/accessibility work.
- Domain/team-routing labels — often shaped like `team: <name>` (e.g. geophysics, workspace, predict, assess) for which product area/team owns it.
- A defect/regression label (e.g. `bug`) vs. leaving it unlabeled for new-feature asks.
- Infra/deployment labels for CI/CD, AWS, Docker, environments.
- ALWAYS also apply the ticket-needs-refinement label (currently `to-refine`) — confirm it's still present in the label list; if it was renamed, use the renamed one and tell the user.

Multi-label is fine — apply all that fit. If a ticket spans frontend + backend, apply both.

**On a bug-triage / priority-queue label**: there was once a dedicated `<priority-label>` label with its own board view for triaging launch-blocking bugs; later it no longer existed in the repo. If Step 0's label list shows something that looks like an equivalent (a bug-priority or launch-triage label, a `P0`-`P3` priority label, or a filtered project view mentioned in recent issues), apply it the same way: it signals the bug should surface in that queue for a small group (previously the engineer/Product lead/the UX lead) to prioritize, engineers pull from it as secondary priority to sprint work, and it moves to normal sprint priority once assigned a sprint. If nothing like this exists anymore, don't invent one — just apply the ordinary labels and mention to the engineer that the old bug-queue mechanism seems to be gone.

## Common milestones

Only set if the user names one. Recent open milestones (as of 2026-04-29):
- `Automated Ground Modeling` (#13) — automated model creation work
- `Client Project Delivery Platform` (#15)
- `Lab Data Integration` (#18)
- `Borehole Integration` (#19)
- `BIM Integration` (#14)
- `Desk study` (#16)
- `PlatformOps` (#17)

Re-fetch if needed: `gh api repos/<org>/<repo>/milestones?state=open --jq '.[] | {number, title, due_on}'`.

## Guardrails

- **Never push without a title** — ask first.
- **Don't auto-set milestones** — only on explicit user mention.
- **Don't push twice**: if `Tickets/<Title>.md` already has `github:` in frontmatter, stop and tell the user (offer `gh issue edit <num>` to update the body instead).
- **Sprint resolution failure**: if today is between iterations, ask the user — don't guess.
- **`gh` auth account**: must be `<your-gh-username>` (which has org access + `project` scope). The `<your-other-gh-account>` account lacks your GitHub org access and will fail with "Could not resolve to a Repository". Check with `gh auth status`; switch with `gh auth switch -u <your-gh-username>` if needed.
- **`gh` auth errors** (other than account): surface verbatim and stop. Don't retry.
- **Preserve voice**: light typo cleanup only. Don't aggressively rewrite the engineer's wording.
- **Labels**: only from Step 0's live `gh label list` output — never a label remembered from a previous conversation or an earlier version of this skill. If the user wants a genuinely new label, point them to `gh label create` first.
- **Don't skip Step 0**: even for a trivial one-line ticket, resolve labels/status/sprint live. This skill previously hardcoded a label set, a "Backlog" status name, and an always-set-current-sprint rule; all three turned out to be stale within a few months (a label was retired, the status option was renamed, and sprint-at-creation stopped being the norm). Treat that as a standing reason not to hardcode these again.

## Optional: manual overrides

The user may say:
- "log to next sprint" / "log to sprint 4" → parse + use that iteration
- "milestone: <name>" → set milestone
- "labels: <a>, <b>" → use those labels exactly (skip Step 0's pattern-matching)
- "no preview, just push" → skip the Confirm step
