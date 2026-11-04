---
name: babysit-everything
description: Launch both `babysit-prs` (outgoing PRs) and `babysit-reviews` (incoming review queue) as a split-pane Ghostty window, each running its own Claude Code session. Use when the engineer says "babysit everything", "babysit it all", "split babysit", "dual babysit", "both babysits", "babysit-everything", or similar. Spawns two new Claude sessions side-by-side in one window — they run independently with their own crons and chat history.
---

# Babysit Everything (split-pane Ghostty window)

Launches two `claude` sessions as side-by-side panes inside one **new Ghostty window** — left pane running `babysit-prs` (the engineer's outgoing PRs), right pane running `babysit-reviews` (his incoming review queue). The two sessions are fully independent: separate context, separate crons, separate cost. Splitting panes keeps both visible at once without switching.

## When to use

The engineer says any of:
- "babysit everything" / "babysit it all"
- "split babysit" / "dual babysit"
- "both babysits" / "babysit both"
- "babysit-everything"
- Variants implying "run both babysit loops, side-by-side"

Skip if the engineer wants only one loop — use `babysit-prs` or `babysit-reviews` directly. Skip if the current Claude session is *already* one of the panes (don't recurse).

## How it works

Ghostty on macOS has **no socket/CLI scripting API** (unlike cmux). Its own keybinds are the only way to open a window and split it:

- `cmd+n` = `new_window`
- `cmd+d` = `new_split:right`

So we drive those keybinds through AppleScript **System Events**, which requires the terminal running this Claude to hold macOS **Accessibility** permission (System Settings → Privacy & Security → Accessibility). If keystrokes silently do nothing, that's the missing grant.

1. **Resolve working dir.** Use the current cwd if it's a git repo; otherwise default to `~/code/<repo>`. Both panes `cd` there so `babysit-prs` worktrees and `gh` calls work as expected.

2. **New Ghostty window** (`cmd+n`), type `cd <dir> && claude 'babysit my prs'`, Return.

3. **Split right** (`cmd+d`), type `cd <dir> && claude 'babysit my reviews'`, Return. `cmd+d` is handled by Ghostty itself, so it works even while the first pane's `claude` is still loading.

4. **Confirm in chat** — one short line, no full-screen status report.

## The launcher script

Run this block via the Bash tool.

```bash
WORKDIR="${WORKDIR:-$PWD}"
if [ ! -d "$WORKDIR/.git" ]; then
  WORKDIR="~/code/<repo>"
fi

osascript \
  -e 'tell application "Ghostty" to activate' \
  -e 'delay 1.2' \
  -e 'tell application "System Events"' \
  -e '  keystroke "n" using command down' \
  -e '  delay 1.5' \
  -e "  keystroke \"cd $WORKDIR && claude 'babysit my prs'\"" \
  -e '  key code 36' \
  -e '  delay 1.5' \
  -e '  keystroke "d" using command down' \
  -e '  delay 2.5' \
  -e "  keystroke \"cd $WORKDIR && claude 'babysit my reviews'\"" \
  -e '  key code 36' \
  -e 'end tell'
```

`key code 36` is Return. On success, reply with one short line, e.g.:

> Spawned a split Ghostty window — `babysit-prs` on the left, `babysit-reviews` on the right, both rooted at `<WORKDIR>`. Stop each by closing its pane or running `CronDelete <id>` inside it.

## Notes

- **One window, two panes, by design:** both sessions live in the same Ghostty window as a right-split, both visible at once — no tab-switching.
- **Accessibility grant required:** driving `cmd+n`/`cmd+d` uses System Events keystrokes. Without the Accessibility permission on the host terminal, nothing happens and no error is raised.
- **Cold-start stray window:** if Ghostty wasn't already running, `activate` launches it with a default window and `cmd+n` adds ours on top — the empty default window may linger. Harmless; close it.
- **Cost:** 2× a normal session — each pane is its own Claude with its own API bill. Don't leave them running overnight.
- **Independence:** the two panes don't know about each other. They'll never coordinate a finding across themselves.
- **Cron isolation:** each session has its own session-scoped crons. Closing the pane (or `/quit`) kills its cron.
- **Don't recurse:** if the current Claude is *already* one of the panes, refuse and tell the engineer — launching from inside would create a nested tangle.
