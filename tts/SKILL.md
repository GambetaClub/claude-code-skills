---
name: tts
description: Generate audio (MP3) from text using ElevenLabs — single-host monologue OR two-host podcast dialogue. Use when the engineer says "make a podcast about X", "TTS this", "audio brief of yesterday", "narrate my notes", "podcast version of [doc]", "tell me a story about X", or similar. Auto-invoked at end of `day-start` to produce an audio brief the engineer can listen to.
---

# tts — text to audio (ElevenLabs)

Generate listenable MP3 audio from any text content via the ElevenLabs API. Two output styles:

1. **Monologue** — single host narrates a piece of writing (good for note recap, brief, story).
2. **Two-host podcast** — male + female alternate, conversational style (good for meaty topics, walkthroughs).

API key is read from **macOS Keychain** (service: `elevenlabs-api-key`). Already populated.

## Tool location

`~/.claude/skills/tts/scripts/generate.py` — Python 3 stdlib + `ffmpeg`. No deps to install.

## Usage patterns

### "Daily brief audio" (most common — start-day routine)
1. From the user's daily note for *today*, build a monologue script with these sections in order:
	- Yesterday recap (what shipped, key decisions, meetings).
	- Today's plan (goal, agenda, top tasks).
	- Anything urgent / unresolved.
2. Write to `~/code/notes/Daily Notes/audio/YYYY-MM-DD-brief.mp3`.
3. Open the MP3 with `open <path>` so it starts playing.

### "Make a podcast about X"
1. If the engineer supplies content (file path, doc, conversation context), draft a 2-host script (~10 min, 40–60 lines, alternating, casual tone).
2. Write to `~/code/notes/Projects/attachments/<topic>-podcast.mp3` or wherever fits.
3. Open if requested.

### "Narrate this" / "TTS this"
1. Treat as monologue. Build a clean monologue script with light structural cues (pauses via paragraph breaks).
2. Save MP3 next to the source file.

## Script JSON format

The Python tool takes a JSON file with one of two shapes:

**Monologue:**
```json
{
	"title": "Daily brief — 2026-05-08",
	"voice": "female",
	"lines": ["Good morning. Yesterday you shipped...", "Today's plan...", "..."]
}
```

`voice` accepts `"female"` (Rachel — **default**) / `"male"` (Adam) or a raw ElevenLabs voice ID.

**Two-host dialogue:**
```json
{
	"title": "Example walkthrough title",
	"lines": [
		{"speaker": "male", "paragraph": "Hello! Today we're walking through..."},
		{"speaker": "female", "paragraph": "And the interesting twist is..."}
	]
}
```

`speaker` accepts `"male"` (Adam) / `"female"` (Rachel) or a raw ElevenLabs voice ID.

## Workflow

1. **Decide style** — monologue (default for briefs and short narration) or two-host (default for podcasts ≥5 min and topics with multiple angles).
2. **Draft the script** — adapt source content for spoken delivery:
	- Strip markdown formatting, link syntax, bullet markers.
	- Expand `#1234` → "issue twelve thirty four" or "ticket twelve thirty four".
	- Expand `&` → "and"; `vs.` → "versus"; `e.g.` → "for example".
	- Replace wikilinks `[[Name]]` with the plain name.
	- Keep sentences short. Spoken delivery breaks on long sentences.
	- For two-host: alternating turns, natural reactions, follow-up questions. Not strict alternation — let one host run for 2 turns if the content needs it.
	- For monologue daily briefs: ~150–200 words per minute; aim 2–3 minutes (~400 words) total.
3. **Write the JSON** to `/tmp/tts_<descriptive>.json`.
4. **Run the tool:**
	```bash
	python3 ~/.claude/skills/tts/scripts/generate.py \
	  --script /tmp/tts_<x>.json \
	  --out <output.mp3> \
	  --transcript <output-transcript.md>
	```
5. **Open the MP3** if appropriate (`open <path>`) and report the path.

## Cost awareness

- ElevenLabs Turbo v2.5 ~ €0.30 per 1K chars on standard plan, less on bigger plans.
- A 3-minute daily brief ≈ 2.5K chars ≈ ~€0.75 per day (~€20/month).
- A 10-minute two-host podcast ≈ 8K chars ≈ ~€2.50.
- Don't generate huge audio files without telling the engineer roughly how much it'll cost.

## Output locations (defaults)

- **Daily briefs:** `~/code/notes/Daily Notes/audio/YYYY-MM-DD-brief.mp3`
- **Project / topic podcasts:** `~/code/notes/Projects/attachments/<topic>-podcast.mp3` + `<topic>-podcast-transcript.md`
- **Quick TTS of arbitrary content:** alongside the source file, or `~/Desktop/` if no clear home.

## Voices

- **Female (Rachel):** `21m00Tcm4TlvDq8ikWAM` — calm, clear. **Default for monologues.**
- **Male (Adam):** `pNInz6obpgDQGcFmaJgB` — analytical, warm. Use when the engineer asks for it, or for the male host in two-host podcasts.
- The engineer can pass a custom voice ID per line if they've been experimenting on elevenlabs.io.

**Default behaviour:** unless the engineer explicitly asks for a male narrator (or the source content clearly calls for one — e.g. a male-voiced character in a story), use Rachel for monologues. Two-host podcasts continue to alternate male + female.

## Guardrails

- **Don't include the API key in any file.** It's in macOS Keychain (service `elevenlabs-api-key`). Tool reads it via `security find-generic-password`.
- **Don't generate over 20K chars** without confirming with the engineer — that's >€6 in one shot.
- **Always write a transcript markdown alongside MP3** — searchable, useful for skim-reading.
- **Don't fabricate content** for daily briefs. Pull from the actual daily note + git history. If something is missing, leave it out rather than invent.
- **Strip secrets** — if the source content has API keys / tokens / passwords visible, redact before TTS. Audio readout of a credential is still a leak.

## Updating the API key

If the engineer rotates the ElevenLabs key, update the keychain:

```bash
security add-generic-password -a elevenlabs -s elevenlabs-api-key -w 'sk_NEW...' -U
```

The `-U` flag updates if the entry exists.

## Common gotchas

- **`ffmpeg` missing** → `brew install ffmpeg`.
- **Quota exceeded** → key has per-key limit OR account out of credits. Tell the engineer, suggest they check elevenlabs.io.
- **Voice sounds off** → adjust `voice_settings` in the script (`stability`, `similarity_boost`, `style`). Defaults work for English; lower stability gives more emotion, higher gives more consistency.
- **Long paragraphs split awkwardly** → break into shorter sentences in the script. ElevenLabs will respect paragraph boundaries as natural pauses.
