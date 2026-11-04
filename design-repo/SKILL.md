---
name: design-repo
description: The UX lead's design workspace lives at ~/code/<design-repo>. Use this skill when the engineer is implementing product features (especially in <repo>) and you need to check the intended design, layout, copy, tokens, or flow before writing code. Also use when the engineer says "what does the design say", "check the UX lead's design", "look at the mockup", "is there a walkthrough for X", "find the design for [feature]", or asks about visual/UX intent for a feature. Skip when the question is purely about backend/data logic with no UI surface.
---

# Design repo (the UX lead's workspace)

The product's hi-fi React mockups live in a separate repo from the production app:

- **Designs:** `~/code/<design-repo>` (this skill is about this repo)
- **Production app:** `~/code/<repo>` (where features get implemented)

The UX lead owns the designs. They are static React mockups served via Babel-in-browser — no build step. The workspace root is `docs/` (also serves as GitHub Pages root).

**Before implementing any UI-touching feature in `<repo>`, check whether a design exists here and follow it.** Drift between mockups and the live product is the bug this workspace is trying to prevent.

## How the workspace is organized

```
~/code/<design-repo>/docs/
├── projects.json                         top-level project manifest
├── design-system/
│   ├── colors_and_type.css              HSL tokens (light + dark), brand #6C7BFF, type/spacing scale
│   └── ui-kit.css                        primitive classes (.btn, .card, .badge, .inp, .kbd, …)
├── components/                           shared screen library (.jsx)
├── projects/<id>/
│   ├── workspace.json                    project manifest — lists canvases, walkthroughs, PRDs
│   ├── walkthroughs/walkthrough-<feature>.json   ← THE UNIT OF HANDOVER
│   ├── <canvas>.html                     exploratory artboards (Figma-style pan/zoom)
│   └── prd-<feature>.json + "<Feature> PRD.html" (legacy — ok to read, don't make new ones)
```

Current projects (check `docs/projects.json` for the live list):

- `ground-model-3d-viewer` — Material config, ground-model generation, 3D viewer tooling. Includes walkthroughs for: config, cross-sections, info-panel, inputs, layers, saved-views, toolbar, versioning.

## How to use the designs when implementing

1. **Start at the project manifest.** Read `docs/projects.json`, then the relevant `projects/<id>/workspace.json` to see what canvases and walkthroughs exist for the area you're touching.
2. **Prefer walkthroughs over PRDs.** Walkthroughs (`walkthroughs/walkthrough-<feature>.json`) are the current unit of handover — they sequence the feature with steps, pins, transitions, and `requirementRefs`. Each step has a `component` field naming the JSX file in `docs/components/`.
3. **Read the JSX components** in `docs/components/` to see the actual layout, copy, and structure the UX lead wants. These are the source of truth for what the screen should look like.
4. **Use design-system tokens.** When porting to the platform repo, mirror tokens/primitives from `docs/design-system/colors_and_type.css` and `docs/design-system/ui-kit.css`. Brand purple is `#6C7BFF` (`--brand`) — never invent another accent. The platform repo's `frontend/src/styles/themes/` is the production source of these same tokens.
5. **`status: "todo"` steps are placeholders** — the walkthrough exists before the design does. If a step you need is `todo`, flag this to the engineer rather than guessing.
6. **To preview a design in the browser:** `cd ~/code/<design-repo> && node docs/serve.js` then open `http://localhost:5173`. Each project has an `index.html` listing its canvases and walkthroughs. (Don't auto-start the server unless the engineer asks — he often has it running already.)

## Common requests

### "What does the design say for [feature]?" / "is there a mockup for X?"
1. `cat ~/code/<design-repo>/docs/projects.json` to find the right project.
2. Read that project's `workspace.json` to find a matching walkthrough or canvas.
3. Read the walkthrough JSON, then the referenced component JSX files.
4. Summarize the intended UX and cite the specific files (e.g. `docs/projects/ground-model-3d-viewer/walkthroughs/walkthrough-toolbar.json`, `docs/components/<Component>.jsx`).

### "I'm implementing X in the platform repo — check the design first"
Same as above, but end with concrete porting notes: which tokens/primitives from `design-system/` map to which platform components, what copy strings to use verbatim, what flow order to preserve.

### "What design tokens should I use for X?"
Read `docs/design-system/colors_and_type.css` and `docs/design-system/ui-kit.css` directly. These are the authoritative token names. The platform repo should already have matching tokens in `frontend/src/styles/themes/light.css` and `dark.css`.

## Don'ts

- Don't write to the design repo unless the engineer explicitly asks — it's the UX lead's surface.
- Don't promote new platform features to a PRD here. New design work goes through walkthroughs (the UX lead's job, not yours unless asked).
- Don't introduce a build step, TypeScript, or tests in the design repo.
- Don't switch absolute asset paths (`/components/...`, `/design-system/...`) to relative.
- The design repo's `CLAUDE.md` has the full conventions if you need more — read it when working *inside* that repo.
