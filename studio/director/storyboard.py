"""Storyboard sheet: one panel per beat (thumbnail from the animatic or a render, time, role, narration, what it
shows, what it reveals, the shot). For approval before any render.

python studio/director/storyboard.py BOARD.json FRAMES_DIR OUT.png
FRAMES_DIR: animatic frames (a_0001.png...) or rendered frames (f_0001.png...); the beat's middle frame is used.
"""
import json, sys, textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

b = json.load(open(sys.argv[1]))
fd = Path(sys.argv[2])
FONT = Path(__file__).resolve().parents[2] / "assets/fonts/Montserrat-900.ttf"
try:
    big = ImageFont.truetype(str(FONT), 22)
    small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)
except Exception:
    big = small = ImageFont.load_default()
words = b.get("words", [])
TW, TH, PW = 216, 384, 560
beats = b["beats"]
cols = 2
rows = (len(beats) + cols - 1) // cols
S = Image.new("RGB", (cols * (TW + PW + 20), rows * (TH + 20) + 60), (16, 20, 34))
d = ImageDraw.Draw(S)
d.text((16, 14), f"{b.get('title', b['name'])}  -  {b['duration']:.1f}s, {len(beats)} beats", fill=(255, 220, 60), font=big)
for i, bt in enumerate(beats):
    x, y = (i % cols) * (TW + PW + 20) + 10, (i // cols) * (TH + 20) + 60
    mid = 1 + int(round((bt["t"][0] + bt["t"][1]) / 2 * 30))
    for pat in (f"a_{mid:04d}.png", f"f_{mid:04d}.png"):
        if (fd / pat).exists():
            S.paste(Image.open(fd / pat).convert("RGB").resize((TW, TH)), (x, y))
            break
    tx = x + TW + 12
    said = " ".join(w["w"] for w in words if bt["t"][0] - 0.05 <= w["s"] < bt["t"][1])
    shots = bt["shot"] if isinstance(bt["shot"], list) else [bt["shot"]]
    shot_txt = "; ".join(f"{s['type']}" + (f" {s['move']}" if s.get("move") else "") + (f" az{s['az']}" if "az" in s else "") for s in shots)
    acts = ", ".join(sorted({dd[1] for dd in bt.get("do", []) if dd[1] not in ("face", "look", "torch")}))
    faces = ", ".join(dd[4]["face"] for dd in bt.get("do", []) if dd[1] == "face")
    lines = [(f"{i + 1}. {bt['t'][0]:.2f}-{bt['t'][1]:.2f}s  {bt.get('role', '').upper()}", big, (255, 220, 60))]
    if said:
        lines.append((f'VO: "{said}"', small, (160, 220, 255)))
    lines += [("SHOWS: " + bt.get("shows", ""), small, (235, 235, 235)), ("REVEALS: " + bt.get("reveals", ""), small, (190, 255, 190)),
              ("SHOT: " + shot_txt, small, (255, 180, 120)), ("ACTS: " + acts, small, (200, 200, 200)), ("FACE: " + faces, small, (255, 200, 220))]
    yy = y
    for txt, fnt, col in lines:
        for ln in textwrap.wrap(txt, 58 if fnt is small else 40):
            d.text((tx, yy), ln, fill=col, font=fnt)
            yy += 19 if fnt is small else 28
        yy += 4
S.save(sys.argv[3])
print("storyboard", sys.argv[3])
