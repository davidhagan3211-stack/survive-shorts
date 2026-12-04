"""Frames + event sound + phrase captions -> the vertical MP4.

python studio/director/assemble.py FRAMES_DIR OUT_DIR
FRAMES_DIR holds f_0001.png..., board.json and events.json (written by render_board.py, part 0).
Captions come from the board's "words" ([{w, s, e, end}], narration timings, text only) in the house style
(Montserrat Black, 2-4 word phrases: free/engine/director.py). The narration audio is NOT added here (voice files
never enter the repo); director/finish.py mixes it in where the voice lives.
Outputs: OUT/video.mp4 (picture + sfx + captions), OUT/clean.mp4 (no captions), OUT/sfx.wav, OUT/sheet.png, OUT/storyboard.png.
"""
import sys, json, subprocess, os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "free"))
src, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
board = json.load(open(src / "board.json"))
subprocess.run([sys.executable, str(ROOT / "studio/director/sound.py"), str(src / "events.json"), str(src / "board.json"),
                str(out / "sfx.wav")], check=True)
pics = ["-framerate", "30", "-pattern_type", "glob", "-i", str(src / "f_*.png")]
enc = ["-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2",   # low-res previews can be odd-sized; full res is unchanged
       "-c:v", "libx264", "-crf", "16", "-preset", "slow", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest"]
subprocess.run(["ffmpeg", "-y", "-v", "error", *pics, "-i", str(out / "sfx.wav"), *enc, str(out / "clean.mp4")], check=True)
words = board.get("words")
if words:
    from engine.director import captions
    from engine.core import FONT
    ass = out / "captions.ass"
    if board.get("caption_style") == "pop":           # reference-style word-by-word captions (studio/references)
        sys.path.insert(0, str(ROOT / "studio/director"))
        from pop_captions import write_ass
        write_ass(words, ass, hide_until=board.get("captions_from", 0.0))
    else:
        captions(words, ass, hide_until=board.get("captions_from", 0.0))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(out / "clean.mp4"), "-vf", f"ass={ass}:fontsdir={FONT.parent}",
                    "-c:v", "libx264", "-crf", "16", "-preset", "slow", "-pix_fmt", "yuv420p", "-c:a", "copy", str(out / "video.mp4")], check=True)
else:
    os.replace(out / "clean.mp4", out / "video.mp4")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(out / "video.mp4"), "-vf", "fps=2,scale=270:-1,tile=5x2", "-frames:v", "1",
                str(out / "sheet.png")], check=True)
subprocess.run([sys.executable, str(ROOT / "studio/director/storyboard.py"), str(src / "board.json"), str(src), str(out / "storyboard.png")])
print("assembled", out / "video.mp4")
