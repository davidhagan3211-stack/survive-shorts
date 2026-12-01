"""~20 s ElevenLabs v3 samples of the Dave opening, same text + settings for every voice, so only the voice differs.

    python3 tools/voice_samples.py            # writes voice-samples/<n>_<name>.mp3, skips ones already made

Key: ELEVENLABS_API_KEY in keys.env (this key can only make speech: it can't list voices, so the library voices are
ElevenLabs' built-in "premade" voices by id). ELEVENLABS_VOICE_ID = the user's own custom voice.
"""
import json
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "voice-samples"
KEYS = {l.split("=", 1)[0]: l.split("=", 1)[1].strip() for l in (ROOT / "keys.env").read_text().splitlines()
        if "=" in l and not l.startswith("#")}

# The opening (first 9 sentences of test/story.json) with v3 audio tags. CAPS and "..." also steer v3.
TEXT = ("[whispers] Dave woke up... inside a volcano. "
        "[gasps] He had twenty-four hours to get out. "
        "[nervously] He stood on a rock... in a lake of lava. "
        "[excited] By hour three, his shoes had MELTED! "
        "[panicking] He wrapped his feet in his jacket. "
        "[hopeful] At noon, a helicopter flew over! "
        "[shouting] It didn't see him! "
        "[tense, whispering] By sunset... the lava was rising.")

VOICES = [  # (file name, voice id, why)
    ("1_liam", "TX3LPaxmHKxFdv7VOQHJ", "young, energetic social-media narrator"),
    ("2_charlie", "IKne3meq5aSn9XLyUdCD", "hyped, energetic Australian"),
    ("3_callum", "N2lVS1w4EtoT3dr4eOWO", "intense, husky, good for tension"),
    ("4_my_voice", KEYS.get("ELEVENLABS_VOICE_ID", ""), "your own custom voice"),
]
SETTINGS = {"stability": 0.5}   # v3 allows 0.0 Creative / 0.5 Natural / 1.0 Robust; Natural = expressive but steady


def tts(voice_id, path):
    body = json.dumps({"text": TEXT, "model_id": "eleven_v3", "voice_settings": SETTINGS}).encode()
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}?output_format=mp3_44100_128", body,
        {"xi-api-key": KEYS["ELEVENLABS_API_KEY"], "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        path.write_bytes(r.read())
        return r.headers.get("character-cost")


def main():
    OUT.mkdir(exist_ok=True)
    for name, vid, why in VOICES:
        p = OUT / f"{name}.mp3"
        if p.exists():
            print(f"{p.name}: already made"); continue
        if not vid:
            print(f"{name}: no voice id"); continue
        try:
            cost = tts(vid, p)
        except urllib.error.HTTPError as e:
            print(f"{name}: HTTP {e.code} {e.read()[:300].decode()}"); continue
        secs = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                              "-of", "csv=p=0", str(p)]).decode())
        print(f"{p.name}: {secs:.1f}s, {cost} credits ({why})")


if __name__ == "__main__":
    sys.exit(main())
