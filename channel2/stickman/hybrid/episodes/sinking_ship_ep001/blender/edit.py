"""Cut the opening: rendered shot frames in order + 1-3 word captions timed to the real narration + the fiction
label once + the mixed audio -> H.264 MP4 (private review copy).
    python3 edit.py FRAMES_DIR words_paced.json audio.wav OUT.mp4 [--end SECONDS]
FRAMES_DIR holds s1_0001.png ... s4_00NN.png (shot order 1, 2, 3, 4). Captions follow the bible: 1-3 words, bold
white with a black outline, the key word in yellow, centred at ~70 % height, never past the speech.
"""
import json
import math
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FR, W, H = int(sys.argv[sys.argv.index("--fps") + 1]) if "--fps" in sys.argv else 24, 1080, 1920
ROOT = Path(__file__).resolve().parents[6]
FONT = ImageFont.truetype(str(ROOT / "assets/fonts/Montserrat-900.ttf"), 84)
SMALL = ImageFont.truetype(str(ROOT / "assets/fonts/Montserrat-900.ttf"), 34)
KEY = {"underwater", "freezing", "pouring", "running", "tilts", "red", "crying", "trapped", "wave", "alive"}
YELLOW, WHITE = (255, 214, 31), (255, 255, 255)

frames_dir, wj, audio, out = map(Path, sys.argv[1:5])
end = float(sys.argv[sys.argv.index("--end") + 1]) if "--end" in sys.argv else None
if "--keys" in sys.argv:                                   # (bench3, additive) the yellow key words for another script
    KEY = set(sys.argv[sys.argv.index("--keys") + 1].split(","))
frames = []
if "--episode" in sys.argv:                                # full episode v2: eNN_FFFF.png per shot, rendered on twos
    spec = json.loads(Path(sys.argv[sys.argv.index("--episode") + 1]).read_text())
    last = None
    for sh in spec["shots"]:
        n = round((sh["b"] - sh["a"]) * spec["fps"])
        for f in range(n):
            p = frames_dir / f"e{sh['n']:02d}_{f - f % 2 + 1:04d}.png"
            last = p if p.exists() else (last if last and last.name.startswith(f"e{sh['n']:02d}_") else
                                         next(iter(sorted(frames_dir.glob(f"e{sh['n']:02d}_*.png"))), last))
            frames.append(last)
    KEY |= {"ocean", "sinking", "shut", "crazy", "wait", "neck", "map", "crew", "uphill", "roll", "huge", "rescue", "every", "only"}
else:
    for s in (1, 2, 3, 4):
        frames += sorted(frames_dir.glob(f"s{s}_*.png"))
words = json.loads(wj.read_text())

# caption chunks: each sentence split evenly into groups of <= 3 words
chunks, sent = [], []
for x in words:
    sent.append(x)
    if x.get("end") or x is words[-1]:
        k = math.ceil(len(sent) / 3); i = 0                # even split: 7 words = 3 + 2 + 2, never a lone word
        for j in range(k):
            size = len(sent) // k + (1 if j < len(sent) % k else 0); chunks.append(sent[i:i + size]); i += size
        sent = []
CAPY = [tuple(map(float, q.split(":"))) for q in sys.argv[sys.argv.index("--capy") + 1].split(",")] if "--capy" in sys.argv else []   # (additive) t0:t1:y = another caption height
spans = []
for i, c in enumerate(chunks):
    t0 = c[0]["s"] - 0.04
    t1 = min(c[-1]["e"] + 0.22, chunks[i + 1][0]["s"] - 0.04) if i + 1 < len(chunks) else c[-1]["e"] + 0.4
    if CAPY and i + 1 < len(chunks) and any(abs(chunks[i + 1][0]["s"] - q) < 0.06 for x in CAPY for q in x[:2]): t1 = min(t1, chunks[i + 1][0]["s"] - 0.13)     # gone before the cut to a moved caption
    spans.append((t0, t1, [w["w"].strip(".,!?") for w in c]))


def caption(img, ws, yy=0.70):
    d = ImageDraw.Draw(img)
    parts = [(w, YELLOW if w.lower().strip("'") in KEY else WHITE) for w in ws]
    F = FONT
    for _ in range(2):                                     # fit inside a 900 px safe width
        space = d.textlength(" ", font=F)
        tw = sum(d.textlength(w, font=F) for w, _ in parts) + space * (len(parts) - 1)
        if tw <= 900:
            break
        F = FONT.font_variant(size=int(FONT.size * 900 / tw))
    x, y = (W - tw) / 2, int(H * yy)
    for w, col in parts:
        d.text((x, y), w, font=F, fill=col, stroke_width=9, stroke_fill=(10, 10, 10), anchor="lm")
        x += d.textlength(w, font=F) + space


def label(img):
    d = ImageDraw.Draw(img); t = "FICTIONAL STORY"; tw = d.textlength(t, font=SMALL)
    x, y = (W - tw) / 2, 150
    d.rounded_rectangle((x - 22, y - 30, x + tw + 22, y + 30), 30, fill=(0, 0, 0, 150))
    d.text((x, y), t, font=SMALL, fill=(235, 235, 235), anchor="lm")


n = len(frames)
dur = end or n / FR
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FR),
                        "-i", "-", "-i", str(audio), "-map", "0:v", "-map", "1:a", "-t", f"{dur:.3f}",
                        "-c:v", "libx264", "-preset", "slow"] + (["-crf", "20", "-maxrate", "5M", "-bufsize", "10M"] if "--episode" in sys.argv else ["-crf", "17"] + (["-maxrate", sys.argv[sys.argv.index("--maxrate") + 1], "-bufsize", "10M"] if "--maxrate" in sys.argv else [])) + [ "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                        "-c:a", "aac", "-b:a", "192k", str(out)], stdin=subprocess.PIPE)
for i, f in enumerate(frames):
    t = i / FR
    im = Image.open(f).convert("RGB")
    if im.size != (W, H):
        im = im.resize((W, H), Image.LANCZOS)
    im = im.convert("RGBA")
    if t < 2.6:
        ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); label(ov); im = Image.alpha_composite(im, ov)
    for t0, t1, ws in spans:
        if t0 <= t < t1:
            caption(im, ws, next((y for a, b, y in CAPY if a <= t0 + 0.05 < b), 0.70))
    enc.stdin.write(im.convert("RGB").tobytes())
    if i == 0:
        im.convert("RGB").save(out.with_name("cover.jpg"), quality=92)
enc.stdin.close(); enc.wait()
print("edit:", n, "frames,", f"{dur:.2f} s ->", out, "| captions:", [" ".join(w) for a, b, w in spans if a < dur])
