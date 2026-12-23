"""One take of the PROPOSED narrator + the same lines cut from earlier takes (free controls), matched loudness.
narrator_audition.py take OUT     one paid take (ELEVENLABS_API_KEY), never twice: skipped if OUT/take.mp3 exists
narrator_audition.py mix OUT CONTROL_DIR...   OUT/1_new.mp3, 2_*.mp3 ...   (a control dir holds vo.mp3 + words.json)"""
import base64, json, os, re, subprocess, sys, urllib.error, urllib.request
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."); sys.path.insert(0, R + "/free")
import voice as V
C = json.load(open(R + "/channel2/narrator_proposed.json")); cmd, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
if cmd == "take":
    if os.path.exists(out + "/take.mp3"): print("take already made"); sys.exit()
    q = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{C['voice_id']}/with-timestamps?output_format=mp3_44100_128",
                               json.dumps({"text": C["voice_text"], "model_id": C["model"], "voice_settings": C["settings"]}).encode(),
                               {"xi-api-key": os.environ["ELEVENLABS_API_KEY"], "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(q, timeout=300) as r: res = json.loads(r.read()); print("credits", r.headers.get("character-cost"))
    except urllib.error.HTTPError as e: sys.exit(f"ElevenLabs said no (HTTP {e.code}): {e.read()[:500]!r}")
    open(out + "/take.mp3", "wb").write(base64.b64decode(res["audio_base64"])); al = res.get("alignment") or res.get("normalized_alignment")
    json.dump(al, open(out + "/alignment.json", "w")); w = V.words_from_alignment(al) if al else []
    json.dump(w, open(out + "/words.json", "w")); print(len(w), "timed words; captions:", " ".join(x["w"] for x in w))
else:
    def level(src, dst, flt="anull"):
        t = subprocess.run(["ffmpeg", "-hide_banner", "-i", src, "-af", flt + ",loudnorm=print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
        g = -18 - float(re.search(r'"input_i" : "(-?[\d.]+)"', t)[1]); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-map_metadata", "-1", "-af", f"{flt},volume={g}dB,alimiter=limit=0.89:level=0", "-ar", "44100", "-b:a", "192k", dst], check=True)
    level(out + "/take.mp3", out + "/1_new.mp3")
    for k, d in enumerate(sys.argv[3:], 2):                       # the first 25 words + the last 45 = the audition's script
        w = json.load(open(d + "/words.json")); a, b = w[25]["s"] - .1, w[-45]["s"] - .06
        t = " ".join(x["w"] for x in w[:25] + w[-45:]); n = lambda s: re.sub(r"[^a-z0-9 ]", "", s.lower()).split(); assert n(t) == n(C["narration"]), t
        level(d + "/vo.mp3", f"{out}/{k}_control.mp3", f"aselect='lt(t,{a})+gt(t,{b})',asetpts=N/SR/TB")
