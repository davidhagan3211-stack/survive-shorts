"""One narrator take recorded in parts (each its own direction) -> vo.mp3 + words.json.  voice_parts.py DIR (plan.json: "parts": [text]).
Optional: "use": [n] = only these parts; "reuse_run" (workflow) = parts already paid for; "holds": [[word index, seconds]] = at least that
much silence after the word (silence is only ever ADDED, at the quietest point between two words). Natural speed, nothing cut: the parts are only joined with GAP seconds of silence. A part already on disk is never paid for again."""
import array, base64, json, os, subprocess, sys, urllib.request
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "free"))
import voice as V
D = sys.argv[1]; GAP = 0.3; plan = json.load(open(D + "/plan.json")); parts = plan["parts"]; use = plan.get("use") or list(range(1, len(parts) + 1)); words = []; pcm = b""; R = 44100
for k, text in enumerate(parts):
    f = f"{D}/part{k + 1}"
    if not os.path.exists(f + ".mp3"):
        r = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{V.key('ELEVENLABS_VOICE_ID')}/with-timestamps?output_format=mp3_44100_128",
                                   json.dumps({"text": text, "model_id": V.MODEL, "voice_settings": V.SETTINGS}).encode(), {"xi-api-key": V.key("ELEVENLABS_API_KEY"), "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(r, timeout=300) as h: res = json.loads(h.read()); print("part", k + 1, "credits", h.headers.get("character-cost"))
        except urllib.error.HTTPError as e: sys.exit(f"ElevenLabs said no (HTTP {e.code}): {e.read()[:300]!r}")
        open(f + ".mp3", "wb").write(base64.b64decode(res["audio_base64"])); json.dump(V.words_from_alignment(res.get("alignment") or res["normalized_alignment"]), open(f + ".json", "w"))
    if k + 1 not in use: continue
    if pcm: pcm += bytes(int(GAP * R) * 2)
    t = len(pcm) / 2 / R
    for w in json.load(open(f + ".json")): words.append({**w, "s": round(w["s"] + t, 3), "e": round(w["e"] + t, 3)})
    pcm += subprocess.run(["ffmpeg", "-v", "error", "-i", f + ".mp3", "-f", "s16le", "-ac", "1", "-ar", str(R), "-"], capture_output=True, check=True).stdout


def level(t0, n=0.03):                                                  # mean absolute level of 30 ms
    a = array.array("h", pcm[int(t0 * R) * 2:int((t0 + n) * R) * 2]); return sum(map(abs, a)) / max(1, len(a))


for i, need in sorted(plan.get("holds", []), reverse=True):              # last first: the earlier times stay valid
    a, b = words[i], words[i + 1]; ts = [a["e"] - 0.15 + 0.01 * q for q in range(int((b["s"] - a["e"] + 0.65) / 0.01))]; lv = [level(x) for x in ts]
    runs, st = [], None                                                 # the LONGEST quiet stretch (a "k" or "d" closure inside a word is short)
    for q, v in enumerate(lv + [1e9]):
        if v < 200 and st is None: st = q
        elif v >= 200 and st is not None: runs.append((q - st, st, q - 1)); st = None
    if not runs or max(runs)[0] < 6: sys.exit(f'no clear gap after "{a["w"]}": pick another hold')
    _, lo, hi = max(runs)
    have = ts[hi] + 0.03 - ts[lo]; add = max(0, need - have); cut = (ts[lo] + ts[hi] + 0.03) / 2; print(f'hold after "{a["w"]}": {have:.2f} + {add:.2f} s')
    pcm = pcm[:int(cut * R) * 2] + bytes(int(add * R) * 2) + pcm[int(cut * R) * 2:]
    a["e"] = min(a["e"], round(ts[lo] + 0.03, 3)); b["s"] = max(b["s"], round(ts[hi], 3))
    for w in words[i + 1:]: w["s"] = round(w["s"] + add, 3); w["e"] = round(w["e"] + add, 3)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(R), "-ac", "1", "-i", "-", "-b:a", "192k", D + "/vo.mp3"], input=pcm, check=True)
json.dump(words, open(D + "/words.json", "w"), indent=0); print(len(words), "words", round(len(pcm) / 2 / R, 1), "s")
