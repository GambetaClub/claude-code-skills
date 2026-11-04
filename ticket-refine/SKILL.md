---
name: ticket-refine
description: Deep-dive a single GitHub issue for sprint readiness — analyzes completeness, identifies what's missing, who should provide it, and can draft improvements or post refinement questions. Use when refining tickets before or during sprint planning.
---

# Ticket Refinement

Analyzes a single GitHub issue for sprint readiness and helps get it to "Ready" status by identifying what's missing and who should provide it.

## When to Use

- When reviewing a specific ticket for completeness
- When a ticket is stuck in "Backlog" and needs to move to "Ready"
- When asked: "is this ticket ready?", "what's missing on #123?", "refine this ticket"
- After a `/sprint-readiness` audit identifies tickets that need work

## Invocation

```
/ticket-refine 668                    # Refine issue #668
/ticket-refine 668 --comment          # Refine and post a comment with questions
```

## How to Execute

### Step 1: Fetch the Issue

```bash
gh issue view <NUMBER> --repo <org>/<repo> --json number,title,body,labels,assignees,state,milestone,comments
```

Also fetch its project board fields:

```bash
gh api graphql -f query='{ repository(owner: "<org>", name: "<repo>") { issue(number: <NUMBER>) { projectItems(first: 5) { nodes { fieldValues(first: 15) { nodes { ... on ProjectV2ItemFieldSingleSelectValue { field { ... on ProjectV2SingleSelectField { name } } name } ... on ProjectV2ItemFieldIterationValue { field { ... on ProjectV2IterationField { name } } title } ... on ProjectV2ItemFieldNumberValue { field { ... on ProjectV2Field { name } } number } } } } } } } }'
```

### Step 2: Analyze Completeness

Evaluate the ticket against these criteria, scoring each as Pass / Fail / Warning:

#### Content Quality

| Criterion | Pass | Fail | How to Check |
|-----------|------|------|-------------|
| **Problem statement** | Body explains WHY this work is needed (background, user pain, business reason) | Body jumps straight to tasks/implementation | Look for a "Background", "Problem", "Context" section or opening paragraph explaining the why |
| **Not prescribing solution** | Describes the desired outcome, not HOW to build it | Body is a technical spec with implementation details | Tickets should describe what the user needs, not what code to write. Technical approach belongs in comments or sub-tasks |
| **Acceptance criteria** | Has explicit, testable acceptance criteria (checkboxes) | No acceptance criteria or vague ones ("it should work well") | Look for "Acceptance Criteria" section with `- [ ]` checkboxes |
| **Scope clarity** | Clear boundaries — what's in scope and what's not | Unbounded or ambiguous scope | Check if the ticket could mean different things to different people |
| **Testability** | Each acceptance criterion can be verified objectively | Subjective criteria ("looks good", "feels fast") | Can a reviewer say "yes/no" for each criterion? |

#### Metadata Completeness

| Field | Pass | Fail |
|-------|------|------|
| **Status** | Set to `Ready` | Still in `Backlog` |
| **Labels** | At least one domain label (ux, frontend, backend, groundhog, infra, etc.) | No labels |
| **Assignee** | At least one person assigned | Unassigned |
| **Size** | Size estimate set (XS/S/M/L/XL) | No size |
| **Priority** | Priority set (P0-P3) | No priority |
| **Milestone** | Linked to a milestone | No milestone — **required** |
| **Sprint** | Assigned to a sprint | No sprint |

#### Flags

| Condition | Flag |
|-----------|------|
| Has `discussion` label | Needs team discussion before it can be Ready |
| Size is XL | Consider scoping down to a smaller end-to-end slice |
| No milestone | **Required** — every ticket must be linked to a milestone |
| Body references external designs/docs | Verify links are accessible |
| Missing UX specs but has `ux` label | The UX lead needs to provide designs |
| Has `groundhog` label but no domain context | Prakash needs to clarify requirements |

### Step 3: Produce the Analysis

Structure the output as:

```markdown
## Ticket Refinement: #<NUMBER> — <Title>

**Current status:** <Status> | **Sprint:** <Sprint> | **Size:** <Size> | **Priority:** <Priority>
**Labels:** <labels> | **Assignees:** <assignees>

### Readiness Score: X/10

### Content Quality
- [x] Problem statement — <brief note>
- [ ] Acceptance criteria — **Missing.** The ticket has tasks but no clear "definition of done"
- [x] Scope clarity — ...
- [ ] Not prescribing solution — **Warning:** The ticket describes implementation details rather than the desired user outcome

### Metadata
- [x] Labels: frontend, ux
- [ ] **Missing assignee**
- [ ] **Missing size estimate**
- [x] Priority: P1

### What's Needed to Reach "Ready"

| # | What's missing | Who should provide | Why |
|---|---------------|-------------------|-----|
| 1 | Acceptance criteria | Product lead (`<product-gh>`) + You (`<your-gh-username>`) | Need testable definition of done |
| 2 | UX mockups | The UX lead (`<ux-lead-gh>`) | Has `ux` label but no designs linked |
| 3 | Size estimate | You (`<your-gh-username>`) | Tech lead estimates complexity |

### Suggested Improvements
(Concrete suggestions for improving the ticket body — e.g., rewrite problem statement, add acceptance criteria, remove implementation details)
```

### Step 4: Offer Actions

After the analysis, offer:

1. **Draft improvements** — "Want me to draft an improved ticket body?" (rewrite to separate problem from solution, add acceptance criteria structure)
2. **Post refinement questions** — "Want me to comment on the issue with questions for the team?" (only if `--comment` flag or user confirms)
3. **Update metadata** — "Want me to add missing labels/size/priority?"
4. **Tag people** — "Want me to @mention the right people in a comment?"
5. **If too large** — Suggest scoping down to a smaller end-to-end slice that still delivers user value, rather than splitting into backend/frontend/UX sub-issues

## Team Roster (for routing)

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

## Routing Logic

Determine who should provide missing information:

| Missing info | Who | Rationale |
|-------------|-----|-----------|
| Triage / prioritization / assignment | **Team** | Collective decision — no single owner |
| Problem statement / business context | Product lead (`<product-gh>`) | Understands customer needs and business value |
| UX designs / mockups | The UX lead (`<ux-lead-gh>`) | UX/Design lead |
| Technical feasibility / architecture | You (`<your-gh-username>`) | Tech lead |
| Size estimate | You (`<your-gh-username>`) | Tech lead estimates complexity |
| Priority | **Team** | Collective decision |
| Geotechnical domain requirements | Prakash (`SrinivasanPrakash`) | Domain expert |
| Infrastructure scope | Daan (`gdeigenraam`) | DevOps engineer |
| Acceptance criteria | **Team** + assignee | Team defines "done", assignee validates feasibility |
| Assignee | **Team** | Collective decision |

## What Makes a Good Ticket (reference)

A ticket ready for implementation should:

1. **Describe the problem, not the solution** — "Users can only view one report at a time, but projects often have multiple reports" (good) vs "Add a dropdown selector component" (too prescriptive)
2. **Have clear acceptance criteria** — Testable, objective checkboxes that a reviewer can verify
3. **Be appropriately scoped** — Can be completed in one sprint; if Size XL, consider scoping down
4. **Have all metadata** — Labels, assignee, size, priority, sprint
5. **Link dependencies** — If it depends on other tickets, they should be linked
6. **Be linked to a milestone** — Every ticket must belong to a milestone (milestones represent the roadmap)

## Important Notes

- **Never modify the issue** unless the user explicitly asks. Default to read-only analysis.
- When suggesting improvements, preserve the original author's intent — don't rewrite their entire ticket, suggest targeted additions.
- If a ticket already has good content but is in "Backlog", explain what's needed to move it to "Ready" specifically.
- When the ticket describes technical implementation, don't flag it as wrong — flag it as "consider separating the user problem from the technical approach" so both are captured.
- **Never suggest sub-issues.** Every ticket should be a complete, end-to-end unit of value. If too large, suggest scoping down to a smaller slice that still delivers value.
- **Milestone is mandatory.** Flag missing milestone as a readiness failure.
