"""Phase B assembly (free CPU runner): Wan clips (16 fps .avi) -> cut -> 30 fps -> 1080x1920 -> SFX -> MP4, plus a
contact sheet of every take.
python3 channel2/phaseB/assemble.py CLIPS_DIR OUT_DIR [cut.json] [--qc qc.json] [--review review.json] [--auto]

Two gates (channel2/qc/REVIEW_GUIDE.md), both enforced here:
- automatic QC (channel2/qc/qc_clips.py -> qc.json): a shot may use a take only up to that take's "clean_until".
- visual review (review.json): a take may be used only if its verdict is "approved", and only inside its approved
  segment; every rejected take stays out.
Final films: --qc and --review, and every shot must pass both, or the assembly stops (no silent fallback).
--auto (right after a paid run, before the visual review): automatic QC only; each shot takes the cleanest take and
is shortened to its clean part (or skipped); the film is labelled PRE-REVIEW.
The edit (which take, in-point, duration) is cut.json; re-cutting costs nothing (no GPU)."""
import json, pathlib, subprocess, sys

args = [a for a in sys.argv[1:] if not a.startswith("--")]
opt = lambda k: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else None
clips, out = pathlib.Path(args[0]), pathlib.Path(args[1])
cutf = next((a for a in args[2:] if a.endswith(".json") and a not in (opt("--qc"), opt("--review"))), "channel2/phaseB/cut.json")
cut = json.load(open(cutf))
qc = json.load(open(opt("--qc"))) if opt("--qc") else None
review = json.load(open(opt("--review"))) if opt("--review") else None
auto = "--auto" in sys.argv
if not auto and (qc is None or review is None):
    raise SystemExit("a final cut needs both gates: --qc qc.json and --review review.json (or --auto for a pre-review cut)")
out.mkdir(parents=True, exist_ok=True)
run = lambda *c: subprocess.run([str(x) for x in c], check=True)
avi = lambda tid: next(clips.rglob(f"{tid}.avi"), None)

# 1. every take -> a contact sheet (every 6th frame) for review
for a in sorted(clips.rglob("*.avi")):
    (out / "takes").mkdir(exist_ok=True)
    run("ffmpeg", "-loglevel", "error", "-y", "-i", a, "-vf", "select='not(mod(n\\,6))',scale=180:320,tile=9x1",
        "-frames:v", "1", out / "takes" / (a.stem + "_sheet.jpg"))


def clean_end(tid):
    """end (s) of the part of a take that both gates allow; start of the reviewed segment"""
    end, start = 99.0, 0.0
    if qc is not None:
        end = qc.get(tid, {}).get("clean_until", 0.0)
    if review is not None:
        r = review.get("takes", {}).get(tid, {})
        if r.get("verdict") != "approved":
            return 0.0, 0.0
        start, rend = r.get("segment", [0.0, 0.0])
        end = min(end, rend)
    return start, end


# 2. the cut
parts, t, log = [], 0.0, []
for i, s in enumerate(cut["shots"]):
    tid, a, b = f"{s['clip']}_t{s['take']}", s["in"], s["in"] + s["dur"]
    st, en = clean_end(tid)
    if avi(tid) is None or not (st <= a and b <= en + 1e-6):
        why = "missing" if avi(tid) is None else f"uses {a:.2f}-{b:.2f} s, allowed {st:.2f}-{en:.2f} s"
        if not auto:
            raise SystemExit(f"shot {i} ({tid}) fails the gates: {why}. Fix cut.json (or the review); nothing assembled.")
        # pre-review: the cleanest take of this clip, shortened to its clean part
        cands = sorted(((clean_end(p.stem)[1], p.stem) for p in clips.rglob(f"{s['clip']}_t*.avi")), reverse=True)
        if not cands or cands[0][0] < 0.6:
            log.append(f"shot {i} {s['clip']}: no take passes the automatic QC for 0.6 s: skipped"); continue
        en, tid = cands[0]
        a, b = 0.0, min(s["dur"], en)
        log.append(f"shot {i} {s['clip']}: {why} -> {tid} 0.00-{b:.2f} s")
    p = out / f"part{i}.mp4"
    run("ffmpeg", "-loglevel", "error", "-y", "-i", avi(tid), "-vf",
        "minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:vsbmc=1,tpad=stop_mode=clone:stop_duration=0.5,"
        f"trim=start={a}:duration={b - a},setpts=PTS-STARTPTS,scale=1080:1920:flags=lanczos,setsar=1",
        "-an", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-r", "30", p)
    parts.append(p); t += b - a
if not parts:
    raise SystemExit("no clips to assemble")
(out / "list.txt").write_text("".join(f"file '{p.name}'\n" for p in parts))
run("ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", out / "list.txt", "-c", "copy", out / "picture.mp4")

# 3. sound: the shared event-driven synthesiser (studio/director/sound.py), a forest breeze bed + events
#    (in --auto mode shot lengths can change, so the SFX times are only approximate there)
ev = [{"f": int(round(e["t"] * 30)) + 1, "type": e["type"]} for e in cut.get("sfx", []) if e["t"] < t]
(out / "events.json").write_text(json.dumps(ev))
(out / "board.json").write_text(json.dumps({"duration": round(t, 3), "storm": cut.get("storm", 0.35)}))
run(sys.executable, "studio/director/sound.py", out / "events.json", out / "board.json", out / "sfx.wav")
name = "phaseB_proof_PRE-REVIEW.mp4" if auto else "phaseB_proof.mp4"
run("ffmpeg", "-loglevel", "error", "-y", "-i", out / "picture.mp4", "-i", out / "sfx.wav", "-c:v", "copy", "-c:a", "aac",
    "-b:a", "192k", "-shortest", "-movflags", "+faststart", out / name)
(out / "cut_log.txt").write_text("\n".join(log) + "\n")
print("\n".join(log))
print(f"{name}: {t:.1f} s, {len(parts)} shots")
