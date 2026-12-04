"""Narrator audition (2026-12-04): the same excerpt with each candidate voice -> OUT/NN_label.mp3 + takes.json.
Key + voice IDs: ELEVENLABS_API_KEY from the environment (GitHub secret); the key is never printed.
python3 studio/ci/audition.py studio/voice_audition/candidates.json OUT_DIR"""
import json, os, re, sys, urllib.request, urllib.error, subprocess
from pathlib import Path

cfg = json.load(open(sys.argv[1])); out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
K = os.environ["ELEVENLABS_API_KEY"]
takes = []
ONLY = {int(x) for x in os.environ.get("ONLY", "").split(",") if x.strip()}
for c in cfg["candidates"]:
    if ONLY and c["n"] not in ONLY:
        continue
    body = json.dumps({"text": c.get("text", cfg["text"]), "model_id": cfg["model"],
                       "voice_settings": c.get("settings", cfg["settings"])}).encode()
    req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{c['voice_id']}?output_format=mp3_44100_128",
                                 body, headers={"xi-api-key": K, "Content-Type": "application/json"})
    name = f"{c['n']:02d}_" + re.sub(r"[^a-z0-9]+", "_", c["label"].lower()).strip("_") + ".mp3"
    try:
        data = urllib.request.urlopen(req, timeout=180).read()
    except urllib.error.HTTPError as e:
        print(f"candidate {c['n']} ({c['name']}): HTTP {e.code} {e.read()[:300]!r}")
        takes.append(dict(c, file=None, error=e.code)); continue
    (out / name).write_bytes(data)
    try:
        d = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(out / name)],
                           capture_output=True, text=True).stdout.strip()
    except FileNotFoundError:                                  # no ffprobe on the runner: 128 kbit/s CBR
        d = f"{len(data) * 8 / 128000:.2f}"
    print(f"candidate {c['n']} ({c['name']}): {name} {d} s")
    takes.append(dict(c, file=name, duration=float(d or 0)))
json.dump(takes, open(out / "takes.json", "w"), indent=1)
