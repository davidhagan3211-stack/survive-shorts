"""Phase B assembly (free CPU runner): Wan clips (16 fps .avi) -> cut -> 30 fps -> 1080x1920 -> SFX -> MP4, plus a
QC contact sheet of every take. python3 channel2/phaseB/assemble.py CLIPS_DIR OUT_DIR [cut.json]
The edit (which take, in-point, duration) is channel2/phaseB/cut.json; re-cutting costs nothing (no GPU)."""
import json, pathlib, subprocess, sys

clips, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
cut = json.load(open(sys.argv[3] if len(sys.argv) > 3 else "channel2/phaseB/cut.json"))
out.mkdir(parents=True, exist_ok=True)
run = lambda *c: subprocess.run([str(x) for x in c], check=True)

# 1. every take -> mp4 (30 fps, 1080x1920) for review, and a contact sheet (every 6th frame)
for avi in sorted(clips.rglob("*.avi")):
    mp4 = out / "takes" / (avi.stem + ".mp4"); mp4.parent.mkdir(exist_ok=True)
    run("ffmpeg", "-loglevel", "error", "-y", "-i", avi, "-vf",
        "minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:vsbmc=1,scale=1080:1920:flags=lanczos",
        "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", mp4)
    run("ffmpeg", "-loglevel", "error", "-y", "-i", avi, "-vf", "select='not(mod(n\\,6))',scale=180:320,tile=9x1",
        "-frames:v", "1", out / "takes" / (avi.stem + "_sheet.jpg"))

# 2. the cut
parts, t = [], 0.0
for i, s in enumerate(cut["shots"]):
    src = next(clips.rglob(f"{s['clip']}_t{s['take']}.avi"), None) or next(clips.rglob(f"{s['clip']}_t*.avi"), None)
    if src is None:
        print(f"WARNING: no take of {s['clip']}: shot skipped"); continue
    p = out / f"part{i}.mp4"
    run("ffmpeg", "-loglevel", "error", "-y", "-i", src, "-vf",
        "minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:vsbmc=1,tpad=stop_mode=clone:stop_duration=0.5,"
        f"trim=start={s['in']}:duration={s['dur']},setpts=PTS-STARTPTS,scale=1080:1920:flags=lanczos,setsar=1",
        "-an", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-r", "30", p)
    parts.append(p); t += s["dur"]
(out / "list.txt").write_text("".join(f"file '{p.name}'\n" for p in parts))
run("ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", out / "list.txt", "-c", "copy", out / "picture.mp4")

# 3. sound: the shared event-driven synthesiser (studio/director/sound.py), a forest breeze bed + events
ev = [{"f": int(round(e["t"] * 30)) + 1, "type": e["type"]} for e in cut.get("sfx", []) if e["t"] < t]
if not parts:
    raise SystemExit("no clips to assemble")
(out / "events.json").write_text(json.dumps(ev))
(out / "board.json").write_text(json.dumps({"duration": round(t, 3), "storm": cut.get("storm", 0.35)}))
run(sys.executable, "studio/director/sound.py", out / "events.json", out / "board.json", out / "sfx.wav")
run("ffmpeg", "-loglevel", "error", "-y", "-i", out / "picture.mp4", "-i", out / "sfx.wav", "-c:v", "copy", "-c:a", "aac",
    "-b:a", "192k", "-shortest", "-movflags", "+faststart", out / "phaseB_proof.mp4")
print(f"phaseB_proof.mp4: {t:.1f} s, {len(parts)} shots")
