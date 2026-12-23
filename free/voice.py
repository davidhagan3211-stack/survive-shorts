"""Narration for a story: the user's ElevenLabs voice on Eleven v3, with audio tags, plus word timings.

    python free/voice.py free/stories/<story>          # -> vo.mp3 + words.json in that folder (skips if both exist)
    python free/voice.py free/stories/<story> --redo   # make it again (costs credits again)

Reads "voice_text" from the story's plan.json: the script with v3 tags like [whispers] [gasps] [excited] [shouting].
Tags steer the delivery and never reach the captions. words.json = [{"w": word, "s": start, "e": end, "end":
true if a sentence ends here}], from ElevenLabs' character timings ("..." inside a sentence is not an end).
Key: ELEVENLABS_API_KEY + ELEVENLABS_VOICE_ID (environment, or keys.env next to the repo root).
"""
import base64
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODEL = os.environ.get("ELEVENLABS_MODEL") or "eleven_v3"      # env = a channel's own model (additive; default unchanged)
SETTINGS = {"stability": 0.5}          # "Natural": the setting of the sample the user picked (4_my_voice)
if os.environ.get("ELEVENLABS_SETTINGS"):     # (2026-12-04, additive) studio narrator settings from studio/narrator.json
    SETTINGS = json.loads(os.environ["ELEVENLABS_SETTINGS"])


def key(name):
    if os.environ.get(name):
        return os.environ[name].strip()
    f = ROOT / "keys.env"
    if f.exists():
        for line in f.read_text().splitlines():
            if line.startswith(name + "=") and line.split("=", 1)[1].strip():
                return line.split("=", 1)[1].strip()
    sys.exit(f"{name} is missing (keys.env or environment)")


def words_from_alignment(al):
    """Characters + times -> spoken words (tags skipped) with sentence ends marked."""
    chars, starts, ends = al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]
    words, cur, in_tag = [], None, False
    for c, s, e in zip(chars, starts, ends):
        if c == "[":
            in_tag = True
            continue
        if in_tag:
            in_tag = c != "]"
            continue
        if c.isspace():
            if cur:
                words.append(cur); cur = None
            continue
        if cur is None:
            cur = {"raw": "", "s": s, "e": e}
        cur["raw"] += c
        cur["e"] = e
    if cur:
        words.append(cur)
    out = []
    for i, w in enumerate(words):
        raw = w["raw"]
        text = raw.strip(".,!?…;:\"'").replace("...", "")
        if not text:                      # a lone "..." or punctuation: glue onto the word before
            if out:
                out[-1]["e"] = w["e"]
                out[-1]["raw"] += raw
            continue
        out.append({"w": text, "s": round(w["s"], 3), "e": round(w["e"], 3), "raw": raw})
    for i, w in enumerate(out):
        nxt = out[i + 1]["w"] if i + 1 < len(out) else ""
        ends_sentence = re.search(r"[.!?]$", w["raw"]) and not w["raw"].endswith("...")
        w["end"] = bool(ends_sentence) or i == len(out) - 1
        w["comma"] = w["raw"].endswith(",") or w["raw"].endswith("...")
        if nxt and ends_sentence and not nxt[:1].isupper():
            w["end"] = False
        del w["raw"]
    return out


def main():
    story = Path(sys.argv[1])
    plan = json.loads((story / "plan.json").read_text())
    mp3, wj = story / "vo.mp3", story / "words.json"
    if mp3.exists() and wj.exists() and "--redo" not in sys.argv:
        print("voice already made (use --redo to pay for a new one)")
        return
    body = json.dumps({"text": plan["voice_text"], "model_id": MODEL, "voice_settings": SETTINGS}).encode()
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{key('ELEVENLABS_VOICE_ID')}/with-timestamps"
        "?output_format=mp3_44100_128", body,
        {"xi-api-key": key("ELEVENLABS_API_KEY"), "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            res = json.loads(r.read())
            cost = r.headers.get("character-cost")
    except urllib.error.HTTPError as e:
        sys.exit(f"ElevenLabs said no (HTTP {e.code}): {e.read()[:400].decode(errors='replace')}")
    mp3.write_bytes(base64.b64decode(res["audio_base64"]))
    words = words_from_alignment(res.get("alignment") or res["normalized_alignment"])
    wj.write_text(json.dumps(words, indent=0))
    n_sent = sum(1 for w in words if w["end"])
    print(f"voice -> {mp3} ({len(words)} words, {n_sent} sentences, {cost} credits)")


if __name__ == "__main__":
    main()
