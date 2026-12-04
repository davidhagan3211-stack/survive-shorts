"""Animatic: draws the projected skeleton + camera framing from render_board.py --animatic data (no Blender render).
python studio/director/animatic.py OUT/animatic.json OUT/animatic.mp4 [--sheet OUT/sheet.png]
Used to check movement, timing and composition cheaply before a cloud render.
"""
import json, sys, subprocess, os
from PIL import Image, ImageDraw, ImageFont

W, H = 406, 720
d = json.load(open(sys.argv[1]))
out = sys.argv[2]
frames = d["frames"]
board = d["board"]
try:
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 13)
except Exception:
    font = ImageFont.load_default()


def px(p):
    if p is None:
        return None
    return (W / 2 + p[0] * H / 2, H / 2 - p[1] * H / 2)


def beat_at(f):
    t = (f - 1) / 30
    for b in board["beats"]:
        if b["t"][0] <= t < b["t"][1] + 1e-6:
            return b
    return board["beats"][-1]


COL = {"R": (255, 90, 70), "L": (90, 160, 255)}
ev_by_f = {}
for e in d["events"]:
    ev_by_f.setdefault(e["f"], []).append(e["type"])
imgs = []
tmp = out + ".frames"
os.makedirs(tmp, exist_ok=True)
for fr in frames:
    f = fr["f"]
    im = Image.new("RGB", (W, H), (18, 26, 52))
    dr = ImageDraw.Draw(im)
    for g in fr["grid"]:
        q = px(g)
        if q:
            r = max(1, 3 - g[2] * 0.4)
            dr.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=(120, 140, 190))
    t = px(fr["tent"]) if fr.get("tent") else None
    if t:
        dr.text(t, "TENT", fill=(255, 200, 120), font=font)
    if fr["plow"] and fr["plow_on"] > 0.05:
        q = px(fr["plow"])
        r = 6 + 10 * fr["plow_on"]
        for dx in (-r, r):
            dr.ellipse([q[0] + dx - r / 2, q[1] - r / 2, q[0] + dx + r / 2, q[1] + r / 2], fill=(255, 250, 210))
    for pid, q in fr.get("props", {}).items():
        q = px(q)
        if q:
            dr.rectangle([q[0] - 7, q[1] - 7, q[0] + 7, q[1] + 7], fill=(200, 130, 60))
            dr.text((q[0] + 9, q[1] - 7), pid, fill=(230, 170, 100), font=font)
    for name, (h, tl) in fr["bones"].items():
        a, b = px(h), px(tl)
        if a and b:
            side = name[-1] if name[-2] == "." else None
            col = COL.get(side, (240, 240, 240))
            wd = 6 if name in ("spine", "pelvis") else 4
            if name == "nose":
                col, wd = (255, 255, 0), 5
            dr.line([a, b], fill=col, width=wd)
    hd = px(fr["head"])
    if hd:
        z = fr["head"][2]
        r = max(4, 0.25 * 1.0 / max(0.2, z) * H / 2 * 0.9)
        dr.ellipse([hd[0] - r, hd[1] - r, hd[0] + r, hd[1] + r], outline=(255, 220, 190), width=3)
        lid = fr["face"]["lidU"]["R"]
        mouth = max(fr["face"]["mouth"], key=fr["face"]["mouth"].get) if fr["face"]["mouth"] else ""
        dr.text((hd[0] + r + 3, hd[1] - 8), f"{'shut' if lid > 50 else 'open'} {mouth}", fill=(255, 220, 190), font=font)
    tq = px(fr["torch"])
    if tq and fr["lvl"] > 0.05:
        rr = 4 + 6 * min(1.6, fr["lvl"])
        dr.ellipse([tq[0] - rr, tq[1] - rr, tq[0] + rr, tq[1] + rr], fill=(255, 230, 100))
    b = beat_at(f)
    dr.rectangle([0, 0, W, 44], fill=(0, 0, 0))
    dr.text((6, 4), f"f{f:03d} {(f - 1) / 30:4.2f}s  [{b.get('role', '')}] hip {fr.get('pz', 0):.2f}", fill=(255, 255, 0), font=font)
    shot = None
    for bb in board["beats"]:
        s = bb.get("shot")
        for sh in ([s] if isinstance(s, dict) else (s or [])):
            if sh["t"][0] <= (f - 1) / 30 + 1e-6:
                shot = sh
    if shot:
        dr.text((6, 22), f"{shot['type']} {shot.get('move', '')}", fill=(160, 255, 160), font=font)
    if f in ev_by_f:
        dr.text((W - 150, 22), ",".join(sorted(set(ev_by_f[f])))[:22], fill=(255, 120, 120), font=font)
    im.save(f"{tmp}/a_{f:04d}.png")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", "30", "-i", f"{tmp}/a_%04d.png", "-pix_fmt", "yuv420p", out], check=True)
if "--sheet" in sys.argv:
    sh = sys.argv[sys.argv.index("--sheet") + 1]
    picks = list(range(1, len(frames) + 1, max(1, len(frames) // 15)))[:15]
    tw, th = W // 2, H // 2
    S = Image.new("RGB", (tw * 5, th * 3), (0, 0, 0))
    for i, f in enumerate(picks):
        S.paste(Image.open(f"{tmp}/a_{f:04d}.png").resize((tw, th)), ((i % 5) * tw, (i // 5) * th))
    S.save(sh)
print("animatic", out)
