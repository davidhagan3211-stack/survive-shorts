"""Lay out turnaround.py stills into model sheets (Pillow).
python studio/director/model_sheets.py STILLS_DIR OUT_DIR
-> comparison.png (approved Nina vs Max), turnaround_max.png, turnaround_nina.png, expressions_max.png
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

D, OUT = Path(sys.argv[1]), Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
FONT = Path(__file__).resolve().parents[2] / "assets/fonts/Montserrat-900.ttf"
BG = (16, 20, 32)
YEL = (255, 214, 60)


def font(sz):
    try:
        return ImageFont.truetype(str(FONT), sz)
    except Exception:
        return ImageFont.load_default()


def im(f):
    return Image.open(D / f"f_{f:04d}.png").convert("RGB")


def sheet(title, cells, cols, out, scale=1.0, label_h=70):
    w0, h0 = im(cells[0][0]).size
    w, h = int(w0 * scale), int(h0 * scale)
    rows = (len(cells) + cols - 1) // cols
    top = 110
    S = Image.new("RGB", (w * cols + 20 * (cols + 1), top + rows * (h + label_h + 20)), BG)
    dr = ImageDraw.Draw(S)
    dr.text((24, 28), title, fill=YEL, font=font(46))
    for i, (f, label) in enumerate(cells):
        x = 20 + (i % cols) * (w + 20)
        y = top + (i // cols) * (h + label_h + 20)
        S.paste(im(f).resize((w, h)), (x, y))
        dr.text((x + 8, y + h + 12), label, fill=(235, 235, 240), font=font(34))
    S.save(out)
    print("wrote", out)


sheet("APPROVED NINA  vs  NEW MAX (same rig)", [(2, "NINA (approved v1)"), (6, "MAX (male version)"),
                                                (9, "NINA face"), (10, "MAX face")], 2, OUT / "comparison.png", 0.8)
sheet("MAX  -  turnaround", [(5, "FRONT"), (6, "3/4"), (7, "SIDE"), (8, "BACK")], 4, OUT / "turnaround_max.png", 0.7)
sheet("NINA  -  turnaround (reference)", [(1, "FRONT"), (2, "3/4"), (3, "SIDE"), (4, "BACK")], 4, OUT / "turnaround_nina.png", 0.7)
sheet("MAX  -  expressions", [(11, "FEAR"), (12, "SURPRISE"), (13, "RELIEF"), (14, "JOY"), (15, "DETERMINED"), (16, "ANNOYED")],
      3, OUT / "expressions_max.png", 0.6)
