"""Channel 2 FREE animatic builder: still illustrations + composited moves, timed to placeholder narration.

python3 channel2/animatic/build.py BEATS.json IMG_DIR TTS_DIR OUT_DIR
BEATS.json: {"segments": [{"line": "L01" | "gap": seconds, "after": seconds, "beats": [beat, ...]}], "music": {...},
             "beds": [[seg_index, kind], ...], "end_black": s}
beat: {"img": id, "dur": s (absolute) | "w": weight (shares what is left of the segment), "move": push|pull|panl|panr|
       shake|still, "fx": dream|flash, "sfx": [[offset_s, type, gain?], ...], "at_end": "sneeze"}
Images: IMG_DIR/<id>.png (any size, 9:16). Output: OUT_DIR/animatic.mp4 (720x1280, 30 fps)."""
import json, pathlib, subprocess, sys, wave

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from studio.director.pop_captions import write_ass   # noqa: E402

beats_f, imgs, tts, out = map(pathlib.Path, sys.argv[1:5])
out.mkdir(parents=True, exist_ok=True)
B = json.load(open(beats_f))
dur = json.load(open(tts / "durations.json"))
lines = {k: v for k, v in json.load(open(B["lines"]))["lines"]}
FPS, W, H = 30, 720, 1280
run = lambda *c: subprocess.run([str(x) for x in c], check=True)

# 1. timeline
t = 0.0; shots = []; voice = []; words = []; sfx = []; seg_t = []
for seg in B["segments"]:
    seg_t.append(t)
    if "line" in seg:
        L = dur[seg["line"]]; voice.append((t + seg.get("lead", 0.0), seg["line"]))
        txt = lines[seg["line"]].replace("...", "…").split()
        n = sum(len(w) + 1 for w in txt); c = t + seg.get("lead", 0.0) + 0.05; Ls = L - 0.3
        for i, w in enumerate(txt):
            d = Ls * (len(w) + 1) / n
            words.append({"w": w.strip(".,!?:…"), "s": c, "e": c + d, "end": w[-1] in ".!?…" or i == len(txt) - 1,
                          "comma": w[-1] in ",:"}); c += d
        total = seg.get("lead", 0.0) + L + seg.get("after", 0.25)
    else:
        total = seg["gap"]
    fixed = sum(b.get("dur", 0) for b in seg["beats"]); ws = sum(b.get("w", 0) for b in seg["beats"]) or 1
    for b in seg["beats"]:
        d = b["dur"] if "dur" in b else (total - fixed) * b.get("w", 1) / ws
        frames = max(2, round(d * FPS))
        shots.append(dict(b, frames=frames, t=t))
        for s in b.get("sfx", []):
            sfx.append({"f": int(round((t + s[0]) * FPS)) + 1, "type": s[1], "gain": s[2] if len(s) > 2 else 1.0})
        if b.get("at_end") == "sneeze":
            sfx.append({"f": int(round((t + frames / FPS - 0.05) * FPS)) + 1, "type": "sneeze"})
        t += frames / FPS
end_black = float(B.get("end_black", 0.6)); total_t = t + end_black

# 2. picture: each beat rendered with its move
parts = []
for i, s in enumerate(shots):
    N = s["frames"]; mv = s.get("move", "still"); img = imgs / f"{s['img']}.png"
    z = {"push": f"1.0+0.10*on/{N}", "pull": f"1.10-0.10*on/{N}", "panl": "1.12", "panr": "1.12",
         "shake": "1.07", "still": f"1.0+0.025*on/{N}"}[mv]
    cx, cy = "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    if mv == "panl": cx = f"(iw-iw/zoom)*(1-on/{N})"
    if mv == "panr": cx = f"(iw-iw/zoom)*on/{N}"
    if mv == "shake":
        cx = f"iw/2-(iw/zoom/2)+38*sin(on*2.7)*exp(-on/9)"; cy = f"ih/2-(ih/zoom/2)+30*cos(on*3.1)*exp(-on/9)"
    vf = (f"scale=1440:2560:force_original_aspect_ratio=increase,crop=1440:2560,"
          f"zoompan=z='{z}':x='{cx}':y='{cy}':d={N}:s={W}x{H}:fps={FPS},setsar=1")
    if s.get("fx") == "dream":
        vf += ",eq=saturation=0.45:brightness=0.05,gblur=sigma=2.5,vignette=angle=PI/3.2"
    if s.get("fx") == "flash" or s.get("flash"):
        vf += ",fade=t=in:st=0:d=0.22:color=white"
    p = out / f"b{i:03d}.mp4"
    run("ffmpeg", "-loglevel", "error", "-y", "-loop", "1", "-i", img, "-vf", vf, "-frames:v", N, "-r", FPS,
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", p)
    parts.append(p)
nb = int(round(end_black * FPS))
run("ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"color=c=black:s={W}x{H}:r={FPS}", "-frames:v", nb,
    "-c:v", "libx264", "-pix_fmt", "yuv420p", out / "black.mp4")
(out / "list.txt").write_text("".join(f"file '{p.name}'\n" for p in parts + [out / "black.mp4"]))
run("ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", out / "list.txt", "-c", "copy", out / "pic.mp4")

# 3. captions (smaller, calmer than the studio's pop captions) + composited text
write_ass(words, str(out / "cap.ass"), size=58, margin_v=300)
ass = (out / "cap.ass").read_text().replace("PlayResX: 1080\nPlayResY: 1920", f"PlayResX: {W}\nPlayResY: {H}")
ts = lambda x: f"{int(x // 3600)}:{int(x % 3600 // 60):02d}:{x % 60:05.2f}"
extra = []
for s in shots:
    if s.get("text"):
        tx = s["text"]
        extra.append(f"Dialogue: 1,{ts(s['t'] + tx.get('delay', 0))},{ts(s['t'] + s['frames'] / FPS)},X,"
                     f"{{\\pos({tx['x']},{tx['y']})\\frz{tx.get('rot', 0)}\\fad(150,0)}}{tx['s']}")
style = ("Style: X,Montserrat Black,30,&H00303030,&H00303030,&H00000000,0,0,0,7,0,0,0\n")
ass = ass.replace("\n\n[Events]", "\n" + style + "\n[Events]").rstrip("\n") + "\n" + "\n".join(extra) + "\n"
(out / "cap.ass").write_text(ass)
fonts = pathlib.Path(__file__).resolve().parents[2] / "assets" / "fonts"
run("ffmpeg", "-loglevel", "error", "-y", "-i", out / "pic.mp4", "-vf", f"ass={out / 'cap.ass'}:fontsdir={fonts}",
    "-c:v", "libx264", "-crf", "21", "-preset", "veryfast", "-pix_fmt", "yuv420p", out / "pic_text.mp4")

# 4. sound: SFX + beds (sound.py), music (music.py), placeholder voice
root = pathlib.Path(__file__).resolve().parents[2]
beds = [[round(seg_t[i], 2), k] for i, k in B.get("beds", [])]
(out / "events.json").write_text(json.dumps(sfx))
(out / "board.json").write_text(json.dumps({"duration": round(total_t, 3), "storm": 0, "beds": beds,
                                            "music": {"bpm": B["music"]["bpm"],
                                                      "cues": [[round(seg_t[i], 2), m] for i, m in B["music"]["cues"]]}}))
run(sys.executable, root / "studio/director/sound.py", out / "events.json", out / "board.json", out / "sfx.wav")
run(sys.executable, root / "studio/director/music.py", out / "board.json", out / "music.wav")
inputs, filt = [], []
for k, (st, lid) in enumerate(voice):
    inputs += ["-i", str(tts / f"{lid}.wav")]; ms = int(st * 1000)
    filt.append(f"[{k}:a]aresample=48000,adelay={ms}|{ms}[v{k}]")
filt.append("".join(f"[v{k}]" for k in range(len(voice))) + f"amix=inputs={len(voice)}:duration=longest:normalize=0,apad=whole_dur={total_t:.3f}[a]")
run("ffmpeg", "-loglevel", "error", "-y", *inputs, "-filter_complex", ";".join(filt), "-map", "[a]", "-ac", "2", "-ar", "48000",
    out / "voice.wav")
run("ffmpeg", "-loglevel", "error", "-y", "-i", out / "pic_text.mp4", "-i", out / "sfx.wav", "-c:v", "copy", "-c:a", "aac",
    "-b:a", "192k", "-shortest", out / "pic_sfx.mp4")
run(sys.executable, root / "studio/director/finish.py", out / "pic_sfx.mp4", out / "voice.wav", out / "animatic.mp4",
    "--music", out / "music.wav", "--music-gain", str(B["music"].get("gain", 0.28)))
print(f"animatic.mp4: {total_t:.1f} s, {len(shots)} beats")
