"""Rig sheet for the cut-out hero: the original design, key poses, every face preset, every mouth shape.

python3 channel2/puppet/sheet.py OUT.png
"""
import pathlib, sys
from PIL import Image, ImageDraw, ImageFont

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import rig                                       # noqa: E402
from actions import STAND, walk                  # noqa: E402

BG = (250, 222, 184)
F = ImageFont.truetype(str(ROOT / "assets/fonts/Montserrat-900.ttf"), 22)
FS = ImageFont.truetype(str(ROOT / "assets/fonts/Montserrat-900.ttf"), 34)


def body(p, w=230, h=440, s=0.44, ground=None):
    im = Image.new("RGB", (w, h), BG)
    q = dict(STAND); q.update(p)
    q.setdefault("x", w / 2 - 10)
    q.setdefault("y", (ground or h - 20) - rig.HIP_H * s)
    rig.draw(im, q, lambda v: v, s, 1.0)
    return im


def head(p, w=200, h=200, s=0.62):
    im = Image.new("RGB", (w, h), BG)
    q = dict(STAND); q.update(p); q.update(x=0, y=0)
    J = rig.solve(q)
    hx, hy = rig.world_point(q, s, J["C"])
    q.update(x=w / 2 - hx, y=h / 2 + 8 - hy)
    rig.draw(im, q, lambda v: v, s, 1.0)
    return im


def label(im, text):
    d = ImageDraw.Draw(im)
    d.rectangle((0, im.height - 30, im.width, im.height), fill=(245, 236, 220))
    d.text((8, im.height - 28), text, font=F, fill=(40, 30, 20))
    return im


def main(out):
    W = 2200
    poses = [
        ("stand", dict(face="neutral")),
        ("walk", (lambda ff, fb, bob, k, sp: dict(ff=ff, fb=fb, hf=(34 - 46 * k, 34), hb=(-34 + 46 * k, 32), lean=5, face="whistle"))(*walk(0.2))),
        ("run (pose)", dict(ff=(110, 150), fb=(-110, 170), hf=(-20, -60), hb=(60, -40), lean=24, face="determined", y=None)),
        ("jump (pose)", dict(ff=(40, 140), fb=(-50, 150), hf=(120, -260), hb=(-120, -250), face="joy")),
        ("slip / flail", dict(ff=(160, 70), lean=-18, rot=-10, hf=(140, -220), hb=(-110, -200), face="shock")),
        ("sit + reach", dict(rot=-4, ff=(212, 40), fb=(196, 58), lean=26, hf=(200, 120), hb=(-130, 100), face="neutral", look=(0.9, 0.8))),
        ("point", dict(hf=(190, -150), hb=(-60, 40), face="determined", look=(1, -0.2))),
        ("shrug", dict(hf=(110, -150), hb=(-110, -150), face="smug", open_f=True, open_b=True)),
    ]
    tiles = []
    for name, p in poses:
        p = dict(p); p.pop("y", None)
        g = 405
        if "sit" in name:
            p["y"] = 405 - 44 * 0.44
        if "jump" in name:
            p["y"] = 405 - rig.HIP_H * 0.44 - 50
        tiles.append(label(body(p, ground=g), name))
    faces = [label(head(dict(face=f)), f) for f in rig.FACES]
    mouths = [label(head(dict(face="neutral", mouth=m), w=150, h=150, s=0.45), m) for m in rig.MOUTHS]
    ref = Image.open(ROOT / "channel2/character/hero/master_ref.png").convert("RGB").resize((293, 440))
    rows_h = 520 + 2 * 240 + 190 + 120
    sheet = Image.new("RGB", (W, rows_h), BG)
    d = ImageDraw.Draw(sheet)
    d.text((20, 14), "HERO CUT-OUT PUPPET (test, 2026-12-07): code-drawn parts on a skeleton; identity from the master sheet", font=FS, fill=(30, 20, 15))
    sheet.paste(ref, (20, 70)); d.text((24, 516), "master design (locked)", font=F, fill=(30, 20, 15))
    for i, t in enumerate(tiles):
        sheet.paste(t, (330 + i * 232, 70))
    y = 560
    for i, t in enumerate(faces):
        sheet.paste(t, (20 + (i % 10) * 216, y + (i // 10) * 214))
    y += 2 * 214 + 10
    d.text((20, y), "mouth shapes (for lip-sync / acting)", font=F, fill=(30, 20, 15))
    for i, t in enumerate(mouths):
        sheet.paste(t, (20 + i * 144, y + 30))
    sheet.save(out)


if __name__ == "__main__":
    main(sys.argv[1])
