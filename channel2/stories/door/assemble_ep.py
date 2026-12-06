"""Episode 001 assembly (free; runs anywhere with ffmpeg): chosen takes -> timed cut (30 fps, 1080x1920) -> title and
calendar year composited (ASS, never AI lettering) -> pop captions -> SFX (studio/director/sound.py) + music bed
(studio/director/music.py, "mystery" mood) + narration and Older Kit's line -> hard cut to black.

python3 channel2/stories/door/assemble_ep.py CLIPS_DIR VOICE_DIR LINE.mp3 OUT_DIR [final_cut.json]
VOICE_DIR = the tightened narration (vo.mp3 + words.json, never committed). LINE.mp3 = Older Kit's line.
final_cut.json: {"shots": [{"clip", "take", "in", "t": [start, end]}...], "line_at", "black", "sfx", "music", "beds"}
A take shorter than its slot is slowed (<= 1.3x) rather than frozen. Optional per shot: "speed" (setpts factor, < 1 =
faster), "grade" (an ffmpeg filter, e.g. "eq=saturation=1.1"; a top-level "grade" applies to every shot). The same take
may appear twice (e.g. a reaction cut back after an insert)."""
import json, pathlib, subprocess, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))
from studio.director.pop_captions import write_ass   # noqa: E402

clips, vdir, line, out = map(pathlib.Path, sys.argv[1:5])
here = pathlib.Path(__file__).parent
cut = json.load(open(sys.argv[5] if len(sys.argv) > 5 else here / "final_cut.json"))
out.mkdir(parents=True, exist_ok=True)
run = lambda *c: subprocess.run([str(x) for x in c], check=True)
FPS, CLIP_FPS = 30, 16


def dur_of(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True).stdout.strip()
    return float(r)


# 1. picture: every shot cut to its slot
parts = []
for i, s in enumerate(cut["shots"]):
    tid = f"{s['clip']}_t{s['take']}"
    src = next(clips.rglob(tid + ".avi"), None) or next(clips.rglob(tid + ".mp4"), None)
    if src is None:
        raise SystemExit(f"missing take {tid}")
    a = float(s.get("in", 0.19)); slot = round(s["t"][1] - s["t"][0], 3)
    avail = dur_of(src) - a
    speed = float(s["speed"]) if "speed" in s else (min(max(slot / avail, 1.0), 1.3) if avail > 0 else 1.0)
    p = out / f"part{i:02d}.mp4"
    run("ffmpeg", "-loglevel", "error", "-y", "-i", src, "-vf",
        f"trim=start={a},setpts=(PTS-STARTPTS)*{speed:.4f},"
        "minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:vsbmc=1,fps=30,tpad=stop_mode=clone:stop_duration=2,"
        f"trim=duration={slot},setpts=PTS-STARTPTS,scale=1080:1920:flags=lanczos,setsar=1"
        + (f",{s.get('grade', cut.get('grade'))}" if s.get("grade", cut.get("grade")) else ""),
        "-an", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-r", FPS, "-frames:v", round(slot * FPS), p)
    parts.append(p)
    print(f"{tid}: slot {slot:.2f} s, take {avail:.2f} s usable, speed {speed:.2f}")
end = cut["shots"][-1]["t"][1]
black = float(cut.get("black", 1.0))
run("ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"color=c=black:s=1080x1920:r={FPS}:d={black}",
    "-c:v", "libx264", "-pix_fmt", "yuv420p", out / "black.mp4")
(out / "list.txt").write_text("".join(f"file '{p.name}'\n" for p in parts + [out / "black.mp4"]))
run("ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", out / "list.txt", "-c", "copy", out / "picture.mp4")
total = end + black

# 2. captions + composited text (one ASS file)
words = json.load(open(vdir / "words.json"))
line_at = float(cut["line_at"]); line_words = cut.get("line_words", [])
words += [dict(w, s=w["s"] + line_at, e=w["e"] + line_at) for w in line_words]
write_ass(words, str(out / "captions.ass"))
ass = open(out / "captions.ass").read()
ts = lambda x: f"{int(x // 3600)}:{int(x % 3600 // 60):02d}:{x % 60:05.2f}"
style = ("Style: T,Montserrat Black,88,&H00FFFFFF,&H00000000,&H64000000,1,10,5,8,40,40,150\n"
         "Style: Y,Montserrat Black,150,&H00262A33,&H00D8E0E6,&H00000000,1,0,0,5,0,0,0\n"
         "Style: M,Montserrat Black,80,&H00262A33,&H00D8E0E6,&H00000000,1,0,0,5,0,0,0\n")
ass = ass.replace("\n\n[Events]", "\n" + style + "\n[Events]")
ev = []
t0, t1 = cut["title"]
ev.append(f"Dialogue: 1,{ts(t0)},{ts(t1)},T,{{\\fad(0,250)\\fscx115\\fscy115\\t(0,140,\\fscx100\\fscy100)}}YOU FOUND A DOOR\\NTHAT SHOULDN'T EXIST")
c = cut["calendar"]                                  # the year appears where the sleeve wipes the dust
ev.append(f"Dialogue: 1,{ts(c['at'])},{ts(c['until'])},M,{{\\pos({c['x']},{c['y_month']})\\frz{c['rot']}\\fad(220,0)}}JUNE")
ev.append(f"Dialogue: 1,{ts(c['at'] + 0.12)},{ts(c['until'])},Y,{{\\pos({c['x']},{c['y_year']})\\frz{c['rot']}\\fad(260,0)}}2046")
ass = ass.rstrip("\n") + "\n" + "\n".join(ev) + "\n"
lines = []
for ln in ass.split("\n"):                          # clip every caption to the last picture frame (hard cut to black)
    if ln.startswith("Dialogue:"):
        f = ln.split(",", 3); hms = lambda x: sum(float(v) * m for v, m in zip(x.split(":"), (3600, 60, 1)))
        if hms(f[1]) >= end:
            continue
        if hms(f[2]) > end:
            f[2] = ts(end); ln = ",".join(f)
    lines.append(ln)
ass = "\n".join(lines)
(out / "captions.ass").write_text(ass)
fonts = pathlib.Path(__file__).resolve().parents[3] / "assets" / "fonts"
run("ffmpeg", "-loglevel", "error", "-y", "-i", out / "picture.mp4", "-vf",
    f"ass={out / 'captions.ass'}:fontsdir={fonts}", "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", "-an",
    out / "picture_text.mp4")

# 3. sound: SFX + beds, music bed, voice (narration + Older Kit's line)
evs = [{"f": int(round(e["t"] * FPS)), **{k: v for k, v in e.items() if k != "t"}} for e in cut["sfx"]]
(out / "events.json").write_text(json.dumps(evs))
(out / "board.json").write_text(json.dumps({"duration": round(total, 3), "storm": 0, "beds": cut["beds"],
                                            "music": cut["music"]}))
root = pathlib.Path(__file__).resolve().parents[3]
run(sys.executable, root / "studio/director/sound.py", out / "events.json", out / "board.json", out / "sfx.wav")
run(sys.executable, root / "studio/director/music.py", out / "board.json", out / "music.wav")
ms = int(line_at * 1000)
run("ffmpeg", "-loglevel", "error", "-y", "-i", vdir / "vo.mp3", "-i", line, "-filter_complex",
    f"[1:a]adelay={ms}|{ms},volume=1.15[l];[0:a][l]amix=inputs=2:duration=longest:normalize=0[a]", "-map", "[a]",
    "-ar", "48000", out / "voice.wav")
run("ffmpeg", "-loglevel", "error", "-y", "-i", out / "picture_text.mp4", "-i", out / "sfx.wav", "-c:v", "copy",
    "-c:a", "aac", "-b:a", "192k", "-shortest", out / "picture_sfx.mp4")
run(sys.executable, root / "studio/director/finish.py", out / "picture_sfx.mp4", out / "voice.wav", out / "episode.mp4",
    "--music", out / "music.wav", "--music-gain", str(cut.get("music_gain", 0.32)))
print(f"episode.mp4: {total:.1f} s, {len(parts)} shots")
