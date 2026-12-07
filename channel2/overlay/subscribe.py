"""Like + subscribe overlay for Channel 2 (user requirement 2026-12-07, permanent, every video).

A small animated overlay near the top of the frame, inside the YouTube Shorts safe area, during the first seconds:
it pops in, a cursor clicks the like button (it turns blue), then the red SUBSCRIBE button (it turns into a dark
"SUBSCRIBED" with a tick), and the overlay slides away. The story, narration and captions keep running underneath.
No spoken call to action, nothing full screen, only two quiet mouse clicks. Pure code (Pillow + ffmpeg): no generation
cost. Look modelled on the user's reference (Storytelling_Reference.mov, 0-1.6 s); our own drawing.

Use it as the last step on a finished video:
    python3 channel2/overlay/subscribe.py IN.mp4 OUT.mp4 [--start 1.0] [--y 360] [--no-click]
Preview stills:  python3 channel2/overlay/subscribe.py --sheet sheet.png
Frame pipelines can call overlay_rgba(t) (t = seconds since the overlay starts) and paste it at (0, Y0).
"""
import math
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
FONT = str(ROOT / "assets/fonts/Montserrat-900.ttf")
W, H = 1080, 300                 # overlay canvas (full width, a strip near the top)
Y0 = 210                         # top of the strip in a 1080x1920 frame: centre ~y 360, below the Shorts top bar
SS = 2                           # supersampling
DUR = 2.9                        # total time on screen, seconds
CLICK_LIKE, CLICK_SUB = 0.62, 1.22

INK = (24, 24, 30)
RED = (232, 28, 46)
DARK = (34, 34, 40)
BLUE = (36, 132, 244)
WHITE = (255, 255, 255)

# layout (canvas pixels, 1x)
R_LIKE = 54                      # like button radius
PILL_W, PILL_H = 340, 108
GAP = 24
TOTAL = 2 * R_LIKE + GAP + PILL_W
LX = W // 2 - TOTAL // 2 + R_LIKE  # like button centre
CY = H // 2
PX0 = LX + R_LIKE + GAP          # pill left


def _ease_out(u):
    u = min(1.0, max(0.0, u))
    return 1 - (1 - u) ** 3


def _back(u, s=2.2):
    u = min(1.0, max(0.0, u))
    return 1 + (s + 1) * (u - 1) ** 3 + s * (u - 1) ** 2


def _seg(t, a, b):
    return min(1.0, max(0.0, (t - a) / (b - a)))


def _font(px):
    return ImageFont.truetype(FONT, max(2, int(px * SS)))


def _thumb(d, cx, cy, size, col):
    """A thumbs-up icon centred on (cx, cy), size = icon height (supersampled pixels)."""
    s = size
    x0, y0 = cx - 0.5 * s, cy - 0.5 * s
    P = lambda u, v: (x0 + u * s, y0 + v * s)                                    # noqa: E731
    d.rounded_rectangle([P(0.0, 0.42), P(0.22, 1.0)], radius=0.05 * s, fill=col)        # cuff
    d.rounded_rectangle([P(0.28, 0.40), P(0.98, 1.0)], radius=0.16 * s, fill=col)       # fist
    d.polygon([P(0.30, 0.46), P(0.46, 0.02), P(0.58, 0.0), P(0.66, 0.10), P(0.62, 0.44)], fill=col)  # thumb
    d.ellipse([P(0.44, -0.03), P(0.68, 0.18)], fill=col)


def _cursor(d, x, y, k, press):
    """Arrow cursor with its tip at (x, y); press 0..1 shrinks it slightly."""
    s = k * (1 - 0.15 * press)
    pts = [(0, 0), (0, 64), (16, 50), (27, 75), (38, 70), (27, 46), (47, 46)]
    pts = [(x + u * s, y + v * s) for u, v in pts]
    d.polygon(pts, fill=WHITE, outline=INK)
    d.line(pts + [pts[0]], fill=INK, width=max(1, int(2.5 * k)), joint="curve")


def overlay_rgba(t):
    """The overlay at t seconds after it starts, as a W x H RGBA image (transparent outside the buttons)."""
    img = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    if t < 0 or t > DUR:
        return img.resize((W, H), Image.LANCZOS)
    d = ImageDraw.Draw(img)
    pop = _back(_seg(t, 0.0, 0.32))
    out = _ease_out(_seg(t, DUR - 0.38, DUR))
    sc = pop
    dx = 700 * out                                                               # slides away to the right
    alpha = min(_seg(t, 0.0, 0.12), 1 - out)

    def X(v):
        return ((W / 2) + (v - W / 2) * sc + dx) * SS

    def Y(v):
        return (CY + (v - CY) * sc) * SS

    # like button
    liked = t >= CLICK_LIKE
    bounce = 1 + 0.28 * math.sin(math.pi * _seg(t, CLICK_LIKE, CLICK_LIKE + 0.25)) if liked else 1.0
    r = R_LIKE * sc * SS
    lx, ly = X(LX), Y(CY)
    d.ellipse([lx - r - 5 * SS, ly - r - 5 * SS, lx + r + 5 * SS, ly + r + 5 * SS], fill=INK)
    d.ellipse([lx - r, ly - r, lx + r, ly + r], fill=WHITE)
    _thumb(d, lx, ly + 2 * SS, 58 * sc * bounce * SS, BLUE if liked else INK)

    # subscribe pill
    subbed = t >= CLICK_SUB
    squash = 1 - 0.08 * math.sin(math.pi * _seg(t, CLICK_SUB - 0.06, CLICK_SUB + 0.14))
    px0, px1 = X(PX0), X(PX0 + PILL_W)
    pcx = (px0 + px1) / 2
    hw = (px1 - px0) / 2 * squash
    hh = PILL_H / 2 * sc * squash * SS
    py = Y(CY)
    d.rounded_rectangle([pcx - hw - 5 * SS, py - hh - 5 * SS, pcx + hw + 5 * SS, py + hh + 5 * SS], radius=hh + 5 * SS, fill=INK)
    d.rounded_rectangle([pcx - hw, py - hh, pcx + hw, py + hh], radius=hh, fill=DARK if subbed else RED)
    if subbed:
        f = _font(33 * sc * squash)
        label = "SUBSCRIBED"
        tw = d.textlength(label, font=f)
        tick = 34 * sc * SS
        x = pcx - (tw + tick + 14 * SS) / 2
        d.line([(x, py), (x + tick * 0.38, py + tick * 0.36), (x + tick, py - tick * 0.42)], fill=WHITE,
               width=int(8 * sc * SS), joint="curve")
        d.text((x + tick + 14 * SS, py), label, font=f, fill=WHITE, anchor="lm")
    else:
        f = _font(38 * sc * squash)
        d.text((pcx, py), "SUBSCRIBE", font=f, fill=WHITE, anchor="mm")

    # click ripples
    for tc, (cx, cy, rr, col) in ((CLICK_LIKE, (lx, ly, r, BLUE)), (CLICK_SUB, (pcx, py, hh, WHITE))):
        u = _seg(t, tc, tc + 0.35)
        if 0 < u < 1:
            a = int(220 * (1 - u))
            g = (rr + 30 * SS * _ease_out(u))
            ring = Image.new("RGBA", img.size, (0, 0, 0, 0))
            rd = ImageDraw.Draw(ring)
            if tc == CLICK_LIKE:
                rd.ellipse([cx - g, cy - g, cx + g, cy + g], outline=col + (a,), width=int(5 * SS))
            else:
                rd.rounded_rectangle([cx - hw - g + rr, cy - g, cx + hw + g - rr, cy + g], radius=g, outline=col + (a,), width=int(5 * SS))
            img = Image.alpha_composite(img, ring)
            d = ImageDraw.Draw(img)

    # cursor: enters from below right, clicks like, then subscribe, then drifts off with the overlay
    path = [(0.10, PX0 + PILL_W * 0.75, CY + 140), (0.55, LX + 6, CY + 8), (0.85, LX + 6, CY + 8),
            (1.12, PX0 + PILL_W * 0.45, CY + 14), (1.75, PX0 + PILL_W * 0.45, CY + 14), (2.3, PX0 + PILL_W * 0.6, CY + 120)]
    if path[0][0] <= t <= path[-1][0]:
        for (ta, xa, ya), (tb, xb, yb) in zip(path, path[1:]):
            if ta <= t <= tb:
                u = _ease_out(_seg(t, ta, tb)) if tb - ta > 0.4 else (1 - math.cos(math.pi * _seg(t, ta, tb))) / 2
                cx_, cy_ = xa + (xb - xa) * u, ya + (yb - ya) * u
                break
        press = max(math.sin(math.pi * _seg(t, c - 0.06, c + 0.1)) for c in (CLICK_LIKE, CLICK_SUB))
        _cursor(d, X(cx_), Y(cy_), SS * sc, press)

    # soft shadow for legibility on any background, then overall fade
    a = img.split()[3]
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sh.putalpha(a.filter(ImageFilter.GaussianBlur(8 * SS)).point(lambda v: int(v * 0.35)))
    sh = sh.transform(img.size, Image.AFFINE, (1, 0, -4 * SS, 0, 1, -8 * SS))
    img = Image.alpha_composite(sh, img)
    img = img.resize((W, H), Image.LANCZOS)
    if alpha < 1:
        img.putalpha(img.split()[3].point(lambda v: int(v * alpha)))
    return img


def _click_track(path, total, rate, times, gain=0.18):
    """A mono WAV of `total` seconds with soft mouse clicks at `times`."""
    import random
    rnd = random.Random(3)
    n = int(total * rate)
    buf = [0.0] * n
    for tc in times:
        i0 = int(tc * rate)
        for j in range(int(0.03 * rate)):
            if i0 + j >= n:
                break
            env = math.exp(-j / (0.004 * rate))
            buf[i0 + j] += gain * env * (0.6 * (rnd.random() * 2 - 1) + 0.4 * math.sin(2 * math.pi * 2400 * j / rate))
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        w.writeframes(b"".join(int(max(-1, min(1, v)) * 32767).to_bytes(2, "little", signed=True) for v in buf))


def apply(src, dst, start=1.0, y0=Y0, click=True, fps=30, crf=19):
    def probe(entry):
        return subprocess.run(["ffprobe", "-v", "error", "-show_entries", entry, "-of", "csv=p=0", str(src)],
                              capture_output=True, text=True, check=True).stdout.split("\n")[0].strip()
    total = float(probe("format=duration"))
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for i in range(int(DUR * fps) + 1):
            overlay_rgba(i / fps).save(tmp / f"o{i:04d}.png")
        cmd = ["ffmpeg", "-loglevel", "error", "-y", "-i", str(src), "-framerate", str(fps), "-itsoffset", f"{start:.3f}",
               "-i", str(tmp / "o%04d.png")]
        fc = f"[0:v][1:v]overlay=x=0:y={y0}:eof_action=pass:format=auto[v]"
        maps = ["-map", "[v]"]
        has_audio = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", str(src)],
                                   capture_output=True, text=True).stdout.strip() != ""
        if click and has_audio:
            _click_track(tmp / "click.wav", total, 48000, [start + CLICK_LIKE, start + CLICK_SUB])
            cmd += ["-i", str(tmp / "click.wav")]
            fc += ";[0:a][2:a]amix=inputs=2:duration=first:normalize=0[a]"
            maps += ["-map", "[a]"]
        else:
            maps += ["-map", "0:a?"]
        cmd += ["-filter_complex", fc] + maps + ["-c:v", "libx264", "-crf", str(crf), "-preset", "medium", "-pix_fmt", "yuv420p",
                                                 "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(dst)]
        subprocess.run(cmd, check=True)


def sheet(path):
    ts = [0.05, 0.2, 0.45, 0.62, 0.75, 1.0, 1.22, 1.35, 1.8, 2.6, 2.75]
    out = Image.new("RGB", (W, H * len(ts)), (120, 170, 220))
    for i, t in enumerate(ts):
        o = overlay_rgba(t)
        out.paste(o, (0, i * H), o)
        ImageDraw.Draw(out).text((10, i * H + 10), f"{t:.2f}s", fill=(0, 0, 0))
    out.save(path)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "--sheet":
        sheet(a[1])
    else:
        opt = lambda k, d: type(d)(a[a.index(k) + 1]) if k in a else d     # noqa: E731
        apply(a[0], a[1], start=opt("--start", 1.0), y0=opt("--y", Y0), click="--no-click" not in a)
