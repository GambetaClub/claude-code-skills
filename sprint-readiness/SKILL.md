---
name: sprint-readiness
description: Audit sprint ticket readiness — fetches all issues in a sprint, checks completeness, and produces an actionable report with what's ready, what's blocked, and who needs to act. Use when preparing for sprint planning, mid-sprint checks, or before sprint starts.
---

# Sprint Readiness Audit

Audits all tickets in a sprint for readiness. Produces an actionable report showing what's ready to implement, what needs refinement, and who needs to provide missing information.

## When to Use

- Before sprint planning to assess backlog readiness
- At the start of a sprint to verify all tickets are actionable
- Mid-sprint to check if upcoming work is ready
- When asked: "are we ready for the sprint?", "what needs refinement?", "sprint status?"

## Invocation

```
/sprint-readiness              # Audit current sprint
/sprint-readiness Sprint 2     # Audit a specific sprint
/sprint-readiness next         # Audit the next upcoming sprint
```

## How to Execute

### Step 1: Identify the Sprint

Determine which sprint to audit from the argument. If no argument, use the current sprint (the one whose date range includes today). If "next", use the sprint after the current one.

The project is **<project-name>** (GitHub Projects V2, org: `<org>`, project number: **<N>**).

Run this GraphQL query to get sprint iterations and identify the target:

```bash
gh api graphql -f query='{ organization(login: "<org>") { projectV2(number: <N>) { fields(first: 30) { nodes { ... on ProjectV2IterationField { name id configuration { iterations { id title startDate duration } } } } } } } }'
```

### Step 2: Fetch All Issues in the Sprint

Fetch all project items and filter by the target sprint. Use pagination (fetch in batches of 100) to get all items:

```bash
gh api graphql -f query='{ organization(login: "<org>") { projectV2(number: <N>) { items(first: 100) { pageInfo { hasNextPage endCursor } nodes { content { ... on Issue { number title body url labels(first: 10) { nodes { name } } assignees(first: 5) { nodes { login } } milestone { title } } } fieldValues(first: 15) { nodes { ... on ProjectV2ItemFieldSingleSelectValue { field { ... on ProjectV2SingleSelectField { name } } name } ... on ProjectV2ItemFieldIterationValue { field { ... on ProjectV2IterationField { name } } title } ... on ProjectV2ItemFieldNumberValue { field { ... on ProjectV2Field { name } } number } } } } } } } }'
```

If `hasNextPage` is true, paginate with `items(first: 100, after: "<endCursor>")`.

Filter items where the Sprint field matches the target sprint title.

### Step 3: Evaluate Each Ticket

For each ticket in the sprint, check these **readiness criteria**:

#### Required for "Ready" status:
| Criterion | How to Check | Why it Matters |
|-----------|-------------|----------------|
| **Status = Ready** | Field value `Status` is `Ready` | Only "Ready" tickets can be picked up |
| **Clear problem statement** | Body has a section describing the problem/background (not just tasks) | Devs need to understand WHY, not just WHAT |
| **Acceptance criteria** | Body contains checkboxes or an "Acceptance Criteria" section | Defines "done" objectively |
| **Has assignee** | `assignees` is non-empty | Someone owns the work |
| **Has size estimate** | Field `Size` is set (XS/S/M/L/XL) | Sprint capacity planning |
| **Has priority** | Field `Priority` is set (P0-P3) | Work ordering |
| **Has milestone** | `milestone` is set | Required — every ticket must be linked to a milestone |

#### Flags (not blockers, but worth noting):
| Flag | Condition | Action |
|------|-----------|--------|
| **Needs discussion** | Has label `discussion` | Must be discussed before it can move to Ready |
| **No labels** | `labels` is empty | Hard to route to the right person |
| **Too large** | Size is XL | Consider scoping down to a smaller end-to-end slice (NOT splitting into sub-issues) |
| **Missing UX specs** | Has label `ux` but no design link/mockup in body | The UX lead (`<ux-lead-gh>`) needs to provide designs |

### Step 4: Produce the Report

Structure the output as follows:

```markdown
## Sprint Readiness: [Sprint Name]
**Date range:** [start] - [end]
**Total tickets:** X | **Ready:** Y | **Needs work:** Z | **Discussion:** W

### Ready to Implement
| # | Title | Assignee | Size | Priority |
|---|-------|----------|------|----------|
(list tickets with Status = Ready that pass all criteria)

### Needs Refinement (Status: Backlog)
| # | Title | Missing | Who should act |
|---|-------|---------|---------------|
(list tickets in Backlog with what's missing and who should fix it)

### Needs Discussion
| # | Title | Why | Who to involve |
|---|-------|-----|---------------|
(list tickets with `discussion` label)

### Warnings
- (any XL tickets that should be broken down)
- (any tickets with no labels)
- (any tickets assigned but still in Backlog)

### Action Items
**Team:** Triage/prioritize/assign #A, #B, #C
**@<ux-lead-gh> (UX lead):** Provide UX specs for #X, #Y
**@<your-gh-username> (you):** Review technical feasibility of #C
**@<product-gh> (product lead):** Provide customer context for #D
**@SrinivasanPrakash (Prakash):** Clarify requirements for #E (groundhog)
**@gdeigenraam (Daan):** Estimate infra work for #F
**@<engineer-gh> (engineer):** ...
**@<engineer-2-gh>:** ...
```

### Step 5: Offer Next Steps

After presenting the report, offer:
1. "Want me to refine any of these tickets? (`/ticket-refine <number>`)"
2. "Want me to post this report as a comment on the sprint milestone?"
3. "Want me to flag unassigned tickets for the team to decide?"

## Team Roster (for routing action items)

### Core Team

Triage, prioritization, and assignment are **team decisions** — no single person owns these.

| GitHub Username | Person | Role | Domain |
|----------------|--------|------|--------|
| `<your-gh-username>` | You | Tech Lead | Technical feasibility, architecture, sizing |
| `<ux-lead-gh>` | The UX lead | UX/Design Lead | Design specs, UX research, wireframes |
| `<product-gh>` | Product lead | Product (Customer Voice) | Customer needs, product context, business value |

### Specialists

| GitHub Username | Person | Role | Ask them about... |
|----------------|--------|------|-------------------|
| `<engineer-gh>` | Engineer | Product Engineer | Implementation, product features |
| `<engineer-2-gh>` | Engineer 2 | Product Engineer | Implementation, product features |
| `gdeigenraam` | Daan Eigenraam | DevOps Engineer | Infrastructure, CI/CD, AWS |
| `SrinivasanPrakash` | Prakash | Geotech Scientist | Groundhog, geotechnical domain |

## Routing Logic for Action Items

When a ticket is missing information, determine who should act based on:

| What's missing | Who | Reason |
|---------------|-----|--------|
| Triage / prioritization / assignment | **Team** | Collective decision |
| UX design specs | The UX lead (`<ux-lead-gh>`) | Needs design specs |
| Technical feasibility / architecture | You (`<your-gh-username>`) | Needs technical spec |
| Customer context / business value | Product lead (`<product-gh>`) | Understands customer needs |
| Geotechnical domain requirements | Prakash (`SrinivasanPrakash`) | Domain expert |
| Infrastructure scope | Daan (`gdeigenraam`) | Needs infra sizing/feasibility |
| No labels | **Team** | Needs triage (collective decision) |
| Missing priority/size | **Team** | Collective decision |
| Missing assignee | **Team** | Collective decision |

## Status Definitions (for context)

| Status | Meaning |
|--------|---------|
| **Backlog** | Needs more information before it can be worked on |
| **Ready** | Fully specified, can be picked up for implementation |
| **In progress** | Someone is actively working on it |
| **To review** | Implementation done, waiting for code review |
| **Done** | Shipped and verified |

## Important Notes

- This skill only READS from GitHub. It never modifies issues unless the user explicitly asks.
- Focus the report on actionable next steps, not just status reporting.
- When a ticket is in "Backlog", always explain specifically WHAT information is missing — don't just say "needs refinement".
- Tickets should describe the PROBLEM, not the technical solution. Flag tickets that jump straight to implementation details without explaining why.
- **Never suggest sub-issues.** Every ticket should be a complete, end-to-end unit of value. If a ticket is too large, suggest scoping it down to a smaller slice that still delivers value — not splitting into backend/frontend/UX sub-tasks.
- **Milestone is mandatory.** Every ticket must be linked to a milestone. Flag missing milestones as a readiness failure.
