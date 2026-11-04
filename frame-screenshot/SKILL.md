---
name: frame-screenshot
description: Wrap a screenshot OR screen recording (video) in a device frame — laptop, iPad Air 13, or plain black border. Use when the engineer says "frame this screenshot", "frame the latest", "frame this video/recording", "put a laptop/ipad frame on this", "add a device frame", or similar. Defaults to the most recent screenshot/recording on ~/Desktop and writes the framed file back to ~/Desktop.
---

# frame-screenshot

Composites screenshots and screen recordings inside a device frame using a self-contained Python tool. Videos are framed with `ffmpeg`; install via `brew install ffmpeg` if missing.

## Tool location

`~/code/frame_screenshot.py` — a `uv` script (PEP 723 inline deps); first run installs Pillow automatically.

## Default behavior

Unless the engineer specifies a file, frame the **most recently modified screenshot** in `~/Desktop` (or `~/Downloads`). Always write outputs to `~/Desktop` (this is what the engineer asked for — keep framed images on the Desktop).

## Frames

- `laptop` — MacBook style: dark bezel, camera dot, silver base/keyboard deck. Default.
- `laptop-bezel` — Same as `laptop` but without the keyboard base.
- `ipad` — iPad Air 13 style: uniform thick black bezel, generously rounded corners, no base.
- `black` — Minimal plain black border with slight corner rounding.

## How to invoke

Always run via Bash:

```bash
~/code/frame_screenshot.py --latest --frame <FRAME> --out-dir ~/Desktop
```

For a specific file:

```bash
~/code/frame_screenshot.py "/path/to/shot.png" --frame <FRAME> --out-dir ~/Desktop
```

For multiple files:

```bash
~/code/frame_screenshot.py shot1.png shot2.png --frame laptop --out-dir ~/Desktop
```

After running, **show the framed result** by reading the output path with the Read tool so the engineer can see it inline.

## Picking a frame from a vague request

- "frame this", "frame the screenshot", "frame the latest" → `laptop`
- "ipad", "tablet" → `ipad`
- "black frame", "minimal frame", "just a border" → `black`
- "no keyboard", "just the screen", "bezel only" → `laptop-bezel`

If the engineer asks for something else (Pixel, iPhone, browser chrome, etc.), tell them those aren't supported yet and offer to add them.

## Optional flags

- `--bg "#f4f4f5"` — solid background instead of transparent (also accepts `transparent`).
- `-o /path/out.png` — explicit output path (single input only). Otherwise output is `<stem>.<frame>.png` in `--out-dir`.

## Output filename convention

- Image input → `<source-stem>.<frame>.png`
- Video input → `<source-stem>.<frame>.mp4` (H.264, faststart, AAC audio passthrough)

The `--latest` finder excludes files whose name already contains `.laptop.`, `.ipad.`, `.black.`, etc., so re-running won't pick up its own outputs.

## Video specifics

- Inputs: any extension in `.mov .mp4 .m4v .mkv .webm .avi`. Latest mode finds `Screen Recording*.mov/.mp4` on Desktop/Downloads.
- Background defaults to white (since H.264 doesn't preserve alpha). Override with `--bg "#f4f4f5"` for a tinted background.
- Audio is re-encoded to AAC 192k. Output uses CRF 18 / preset medium.
- The frame template is sized to match the video's native dimensions (no scaling).

## Shell alias

The engineer has a shell alias `frame-latest` defined in `~/.aliases`:

```
alias frame-latest='~/code/frame_screenshot.py --latest --out-dir ~/Desktop'
```

So `frame-latest` (laptop), `frame-latest --frame ipad`, `frame-latest --frame black` all work from his terminal directly.
