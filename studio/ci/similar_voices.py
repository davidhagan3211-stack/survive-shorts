"""Find ElevenLabs library voices that sound like a sample (POST /v1/similar-voices). Free: no characters used.

python3 studio/ci/similar_voices.py SAMPLE.mp3 OUT.json [top_k]
Prints voice_id, name and labels; the key comes from ELEVENLABS_API_KEY and is never printed.
"""
import json, os, sys, urllib.error, urllib.request, uuid

sample, out = sys.argv[1], sys.argv[2]
top_k = sys.argv[3] if len(sys.argv) > 3 else "12"
b = uuid.uuid4().hex
parts = [f'--{b}\r\nContent-Disposition: form-data; name="top_k"\r\n\r\n{top_k}\r\n'.encode(),
         f'--{b}\r\nContent-Disposition: form-data; name="audio_file"; filename="s.mp3"\r\nContent-Type: audio/mpeg\r\n\r\n'.encode()
         + open(sample, "rb").read() + b"\r\n", f"--{b}--\r\n".encode()]
req = urllib.request.Request("https://api.elevenlabs.io/v1/similar-voices", data=b"".join(parts), method="POST",
                             headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"],
                                      "Content-Type": f"multipart/form-data; boundary={b}"})
try:
    res = json.load(urllib.request.urlopen(req, timeout=120))
except urllib.error.HTTPError as e:
    print("similar-voices refused:", e.code, e.read().decode()[:400]); sys.exit(1)
keep = []
for v in res.get("voices", []):
    row = {k: v.get(k) for k in ("voice_id", "name", "category", "description", "labels", "language", "accent",
                                 "gender", "age", "descriptive", "use_case", "free_users_allowed", "preview_url")}
    keep.append(row)
    print(row["voice_id"], "|", row["name"], "|", row.get("gender"), row.get("age"), row.get("accent"),
          row.get("descriptive"), row.get("use_case"), "|", (row.get("description") or "")[:120])
json.dump(keep, open(out, "w"), indent=1)
