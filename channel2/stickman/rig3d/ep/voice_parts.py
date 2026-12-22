"""One narrator take recorded in parts (each its own direction) -> vo.mp3 + words.json.  voice_parts.py DIR (plan.json: "parts": [text]).
Natural speed, nothing cut: the parts are only joined with GAP seconds of silence. A part already on disk is never paid for again."""
import base64, json, os, subprocess, sys, urllib.request
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "free"))
import voice as V
D = sys.argv[1]; GAP = 0.3; t = 0; words = []; parts = json.load(open(D + "/plan.json"))["parts"]; cmd = ["ffmpeg", "-v", "error", "-y"]
for k, text in enumerate(parts):
    f = f"{D}/part{k + 1}"
    if not os.path.exists(f + ".mp3"):
        r = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{V.key('ELEVENLABS_VOICE_ID')}/with-timestamps?output_format=mp3_44100_128",
                                   json.dumps({"text": text, "model_id": V.MODEL, "voice_settings": V.SETTINGS}).encode(), {"xi-api-key": V.key("ELEVENLABS_API_KEY"), "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(r, timeout=300) as h: res = json.loads(h.read()); print("part", k + 1, "credits", h.headers.get("character-cost"))
        except urllib.error.HTTPError as e: sys.exit(f"ElevenLabs said no (HTTP {e.code}): {e.read()[:300]!r}")
        open(f + ".mp3", "wb").write(base64.b64decode(res["audio_base64"])); json.dump(V.words_from_alignment(res.get("alignment") or res["normalized_alignment"]), open(f + ".json", "w"))
    for w in json.load(open(f + ".json")): words.append({**w, "s": round(w["s"] + t, 3), "e": round(w["e"] + t, 3)})
    n = len(subprocess.run(["ffmpeg", "-v", "error", "-i", f + ".mp3", "-f", "s16le", "-ac", "1", "-ar", "44100", "-"], capture_output=True, check=True).stdout) / 88200
    t += n + GAP; cmd += ["-i", f + ".mp3"]
fl = "".join(f"[{k}]aresample=44100,aformat=channel_layouts=mono,apad=pad_dur={GAP if k < len(parts) - 1 else 0}[p{k}];" for k in range(len(parts)))
subprocess.run(cmd + ["-filter_complex", fl + "".join(f"[p{k}]" for k in range(len(parts))) + f"concat=n={len(parts)}:v=0:a=1", "-b:a", "192k", D + "/vo.mp3"], check=True)
json.dump(words, open(D + "/words.json", "w"), indent=0); print(len(words), "words", round(t, 1), "s")
