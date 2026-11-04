#!/usr/bin/env python3
"""Generate audio (single-host monologue OR two-host dialogue) via ElevenLabs.

Usage:
    generate.py --script <script.json> --out <output.mp3> [--transcript <out.md>]

Script JSON format — single-host monologue:
    { "title": "...", "voice": "male"|"female"|"<voice_id>", "lines": ["paragraph 1", "paragraph 2", ...] }

Script JSON format — two-host dialogue:
    { "title": "...", "lines": [{"speaker": "male", "paragraph": "..."}, {"speaker": "female", "paragraph": "..."}] }

API key is read from macOS Keychain (service: elevenlabs-api-key) or ELEVENLABS_API_KEY env var.
"""
import argparse, json, os, pathlib, subprocess, sys, time, urllib.error, urllib.request

VOICES = {
    "male":   "pNInz6obpgDQGcFmaJgB",   # Adam — analytical, warm
    "female": "21m00Tcm4TlvDq8ikWAM",   # Rachel — calm, clear
}
MODEL = "eleven_turbo_v2_5"

def get_api_key() -> str:
    if env := os.environ.get("ELEVENLABS_API_KEY"):
        return env
    try:
        r = subprocess.run(
            ["security", "find-generic-password", "-s", "elevenlabs-api-key", "-w"],
            capture_output=True, text=True, check=True, timeout=5,
        )
        return r.stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        sys.exit(
            "No ElevenLabs API key. Set ELEVENLABS_API_KEY env var, or store in macOS keychain:\n"
            "  security add-generic-password -a elevenlabs -s elevenlabs-api-key -w 'sk_...' -U"
        )

def tts(text: str, voice_id: str, api_key: str, speed: float = 1.0, attempt: int = 1) -> bytes:
    body = json.dumps({
        "text": text,
        "model_id": MODEL,
        "voice_settings": {
            "stability": 0.45, "similarity_boost": 0.75,
            "style": 0.15, "use_speaker_boost": True,
            "speed": speed,
        },
    }).encode()
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}",
        data=body, method="POST",
        headers={
            "xi-api-key": api_key,
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            return resp.read()
    except urllib.error.HTTPError as e:
        msg = e.read().decode("utf-8", errors="replace")
        if attempt < 3 and e.code in (429, 500, 502, 503, 504):
            time.sleep(2 * attempt)
            return tts(text, voice_id, api_key, attempt + 1)
        sys.exit(f"ElevenLabs error {e.code}: {msg}")

def resolve_voice(spec: str) -> str:
    return VOICES.get(spec, spec)  # if not a key, assume it's a raw voice_id

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--script", required=True, help="JSON script file")
    ap.add_argument("--out", required=True, help="Output MP3 path")
    ap.add_argument("--transcript", help="Optional transcript markdown output path")
    args = ap.parse_args()

    api_key = get_api_key()
    with open(args.script) as f:
        script = json.load(f)

    title = script.get("title", "Audio")
    raw_lines = script.get("lines", [])
    if not raw_lines:
        sys.exit("Script has no lines")

    # Normalize: monologue lines become {speaker: "male"|"female", paragraph}
    if isinstance(raw_lines[0], str):
        default_voice = script.get("voice", "female")
        lines = [{"speaker": default_voice, "paragraph": p} for p in raw_lines if p.strip()]
    else:
        lines = raw_lines

    out_path = pathlib.Path(args.out).expanduser().resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    chunks_dir = pathlib.Path(f"/tmp/tts_chunks_{os.getpid()}")
    chunks_dir.mkdir(exist_ok=True)
    try:
        total_chars = 0
        for i, line in enumerate(lines):
            text = line["paragraph"].strip()
            if not text:
                continue
            voice_id = resolve_voice(line["speaker"])
            audio = tts(text, voice_id, api_key, speed=script.get("speed", 1.0))
            (chunks_dir / f"{i:04d}.mp3").write_bytes(audio)
            total_chars += len(text)
            print(f"[{i+1}/{len(lines)}] {line['speaker'][:6]:6s} {len(text):4d}c → {len(audio)}b")

        concat_list = chunks_dir / "concat.txt"
        with open(concat_list, "w") as f:
            for p in sorted(chunks_dir.glob("[0-9]*.mp3")):
                f.write(f"file '{p.absolute()}'\n")

        subprocess.run(
            ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list),
             "-c:a", "libmp3lame", "-b:a", "128k", str(out_path)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )

        if args.transcript:
            tpath = pathlib.Path(args.transcript).expanduser().resolve()
            tpath.parent.mkdir(parents=True, exist_ok=True)
            with open(tpath, "w") as f:
                f.write(f"# {title}\n\n")
                for line in lines:
                    speaker = line["speaker"]
                    label = {"male": "Host A", "female": "Host B"}.get(speaker, speaker)
                    f.write(f"**{label}:** {line['paragraph']}\n\n")

        print(f"\n{total_chars} chars → {out_path}")
    finally:
        for f in chunks_dir.glob("*"):
            f.unlink()
        chunks_dir.rmdir()

if __name__ == "__main__":
    main()
