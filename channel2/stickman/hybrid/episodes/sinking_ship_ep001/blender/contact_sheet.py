"""Contact sheet of the episode's key frames, captioned with the shot number, start time and narration line.
    python3 contact_sheet.py STILLS_DIR OUT.jpg      (stills named eNN_FFFF.png, one per shot; STORYBOARD.md for lines)
"""
import glob
import os
import re
import sys
import textwrap

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
rows = {}
for ln in open(os.path.join(HERE, "../story/STORYBOARD.md")):
    m = re.match(r"\| (\d+) \| ([0-9.]+) \| (.*?) \|", ln)
    if m:
        rows[int(m.group(1))] = (float(m.group(2)), m.group(3))
fs = sorted(glob.glob(os.path.join(sys.argv[1], "e*.png")))
COLS, TW, TH, CAP = 6, 300, 533, 74
n = len(fs); R = (n + COLS - 1) // COLS
sheet = Image.new("RGB", (COLS * TW + (COLS + 1) * 8, 70 + R * (TH + CAP + 8)), (12, 12, 14))
d = ImageDraw.Draw(sheet)


def font(sz, bold=True):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",):
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


d.text((12, 14), "STICK HAPPENS · Sinking Ship ep001 v2 · contact sheet (one key frame per shot, draft lighting/samples)",
       fill=(240, 240, 240), font=font(22))
d.text((12, 44), "61 s · 23 shots · narrator pgrhW9 · private review only", fill=(160, 160, 160), font=font(16, False))
for i, f in enumerate(fs):
    sh = int(os.path.basename(f)[1:3]); x = 8 + (i % COLS) * (TW + 8); y = 70 + (i // COLS) * (TH + CAP + 8)
    sheet.paste(Image.open(f).convert("RGB").resize((TW, TH), Image.LANCZOS), (x, y))
    t, line = rows.get(sh, (0, ""))
    d.text((x + 2, y + TH + 4), f"{sh:>2} · {t:4.1f}s", fill=(255, 210, 60), font=font(16))
    for k, w in enumerate(textwrap.wrap(line, 38)[:3]):
        d.text((x + 2, y + TH + 24 + k * 16), w, fill=(225, 225, 225), font=font(13, False))
sheet.save(sys.argv[2], quality=88)
print(sys.argv[2], sheet.size)
