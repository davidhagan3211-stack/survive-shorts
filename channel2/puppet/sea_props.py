"""Sea props for the cut-out method (Channel 2, 2026-12-07, "What if you fell off a cruise ship at night?").

Same conventions as props.py / plane_props.py: d = ImageDraw, T = world -> image px, k = image px per world unit.
Flat cartoon fills with the puppet's ink outline. Water is drawn as layers in front of and behind the hero (no
simulation): water_front() hides what is under the surface, foam and ripples sell the contact.
"""
import math

from PIL import Image, ImageDraw, ImageFilter

from props import INK, h01, shade
from plane_props import _poly, _ell_pts, _bez

HULL = (240, 240, 236)
HULL_DK = (30, 40, 66)
GOLD = (255, 214, 120)
ORANGE = (240, 120, 40)
RED = (220, 40, 46)


# ------------------------------------------------------------------ water
def wave_y(x, t, y0, amp=18.0, seed=0):
    """Surface height at world x (two travelling waves)."""
    return (y0 + amp * math.sin(x * 0.006 + t * 1.6 + seed) + amp * 0.5 * math.sin(x * 0.013 - t * 2.3 + seed * 2))


def water_front(lay, cam, t, y0, x0=-400, x1=3000, amp=18.0, col=(22, 52, 92), alpha=215, seed=0, foam=True, bottom=None):
    """A wavy band of sea from the surface y0 down (in front of whatever is in the water)."""
    d = ImageDraw.Draw(lay, "RGBA")
    bottom = bottom if bottom is not None else y0 + 4000
    xs = [x0 + (x1 - x0) * i / 120 for i in range(121)]
    top = [(x, wave_y(x, t, y0, amp, seed)) for x in xs]
    pts = [cam.T(p) for p in top] + [cam.T((x1, bottom)), cam.T((x0, bottom))]
    d.polygon(pts, fill=col + (alpha,))
    for j in range(6):                                                          # darker depth bands
        yy = y0 + 90 + j * 140
        d.polygon([cam.T((x, wave_y(x, t * 0.8, yy, amp * 0.6, seed + j))) for x in xs] + [cam.T((x1, bottom)), cam.T((x0, bottom))],
                  fill=shade(col, 0.9) + (40,))
    if foam:
        d.line([cam.T(p) for p in top], fill=(220, 236, 246, 230), width=max(2, int(7 * cam.k)), joint="curve")
        for i in range(0, 120, 7):                                              # foam flecks on the crests
            x, y = top[i]
            if math.sin(x * 0.006 + t * 1.6 + seed) > 0.4:
                r = (6 + 8 * h01(i, seed)) * cam.k
                c = cam.T((x, y + 6))
                d.ellipse((c[0] - r * 2, c[1] - r, c[0] + r * 2, c[1] + r), fill=(235, 245, 252, 200))


def ripple_ring(d, cam, x, y, t, n=3, period=1.2, rmax=180, col=(230, 242, 250)):
    """Rings spreading from something bobbing at (x, y)."""
    for j in range(n):
        u = ((t / period) + j / n) % 1.0
        rx, ry = 40 + rmax * u, (40 + rmax * u) * 0.22
        a = cam.T((x - rx, y - ry)); b = cam.T((x + rx, y + ry))
        d.ellipse((a[0], a[1], b[0], b[1]), outline=col + (int(200 * (1 - u)),), width=max(1, int(5 * cam.k)))


def splash(d, cam, x, y, u, s=1.0, seed=0):
    """A splash crown at the surface point (x, y); u 0..1 is its life (rises, then falls back as drops)."""
    if not 0 <= u <= 1:
        return
    h = 520 * s * math.sin(math.pi * min(1, u * 1.3)) if u < 0.77 else 0
    w = 150 * s + 260 * s * u
    if h > 0:
        for side in (-1, 1):
            pts = [(x + side * w * 0.3, y)] + _bez((x + side * w * 0.3, y), (x + side * w * 0.9, y - h * 0.6), (x + side * w * 1.1, y - h)) \
                + _bez((x + side * w * 1.1, y - h), (x + side * w * 0.75, y - h * 0.5), (x + side * w * 0.55, y))
            d.polygon([cam.T(p) for p in pts], fill=(240, 248, 255, 250))
            d.line([cam.T(p) for p in pts], fill=(150, 190, 220, 255), width=max(1, int(4 * cam.k)))
        c = cam.T((x, y - h * 0.15)); r = w * 0.5 * cam.k
        d.ellipse((c[0] - r, c[1] - r * 0.3, c[0] + r, c[1] + r * 0.3), fill=(240, 248, 255, 230))
    for i in range(22):                                                         # flying drops
        a = math.radians(-90 + (h01(i, seed) - 0.5) * 150)
        v = (600 + 700 * h01(i, seed + 1)) * s
        tt = u * 1.4
        px = x + math.cos(a) * v * tt
        py = y + math.sin(a) * v * tt + 900 * s * tt * tt
        if py > y + 20:
            continue
        if u > 0.9 or py < y - 900 * s:
            continue
        r = (5 + 7 * h01(i, seed + 2)) * s * cam.k
        c = cam.T((px, py))
        d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(236, 246, 255, 230))


def bubbles(d, cam, x, y, t, t0, n=26, spread=200, rise=700, seed=0, life=1.6):
    """A cloud of bubbles released at t0 from (x, y), rising and wobbling."""
    for i in range(n):
        st = t0 + 0.6 * h01(i, seed)
        u = (t - st) / (life * (0.7 + 0.6 * h01(i, seed + 1)))
        if not 0 <= u <= 1:
            continue
        px = x + (h01(i, seed + 2) - 0.5) * spread + 20 * math.sin(t * 6 + i)
        py = y - rise * u * (0.6 + 0.8 * h01(i, seed + 3))
        r = (6 + 18 * h01(i, seed + 4)) * cam.k
        c = cam.T((px, py))
        d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), outline=(220, 240, 255, int(230 * (1 - u * 0.6))), width=max(1, int(3 * cam.k)))
        d.ellipse((c[0] - r * 0.5, c[1] - r * 0.6, c[0] - r * 0.1, c[1] - r * 0.2), fill=(255, 255, 255, 200))


# ------------------------------------------------------------------ the cruise ship (side view, bow to the right)
def cruise_ship(d, T, k, x, y, L=1400, lit=1.0, t=0.0, facing=1, wake=True):
    """x, y = waterline centre. Lit windows twinkle; a glowing funnel; lifeboats; a faint wake behind."""
    H = L * 0.2
    f = facing
    X = lambda u: x + f * (u - 0.5) * L                                          # noqa: E731
    if wake:
        _poly(d, T, [(X(0.0), y), (X(-0.55), y + H * 0.05), (X(-0.55), y + H * 0.2), (X(0.0), y + H * 0.06)], (210, 228, 240), k, outline=False)
    hull = [(X(0.0), y - H * 0.35), (X(0.93), y - H * 0.35), (X(1.0), y - H * 0.55), (X(0.97), y), (X(0.04), y)]
    _poly(d, T, hull, HULL, k)
    _poly(d, T, [(X(0.04), y - H * 0.06), (X(0.975), y - H * 0.06), (X(0.97), y), (X(0.04), y)], HULL_DK, k, outline=False)
    for j, (u0, u1, top) in enumerate(((0.08, 0.88, 0.55), (0.12, 0.84, 0.72), (0.18, 0.78, 0.86))):   # superstructure
        _poly(d, T, [(X(u0), y - H * (top - 0.0)), (X(u1), y - H * top), (X(u1 + 0.02), y - H * (top - 0.17)),
                     (X(u0), y - H * (top - 0.17))], shade(HULL, 0.97 - 0.03 * j), k)
    _poly(d, T, [(X(0.3), y - H * 0.86), (X(0.38), y - H * 0.86), (X(0.36), y - H * 1.08), (X(0.29), y - H * 1.08)], RED, k)  # funnel
    _poly(d, T, [(X(0.29), y - H * 1.08), (X(0.36), y - H * 1.08), (X(0.355), y - H * 1.02), (X(0.292), y - H * 1.02)], (30, 30, 36), k, outline=False)
    for row, (yy, u0, u1) in enumerate(((0.2, 0.06, 0.92), (0.45, 0.1, 0.86), (0.62, 0.14, 0.82), (0.78, 0.2, 0.76))):
        n = int((u1 - u0) * 44)
        for i in range(n):
            u = u0 + (u1 - u0) * (i + 0.5) / n
            on = h01(i, row + 7) < 0.82 * lit and (math.sin(t * 2.4 + i * 1.7 + row) > -0.97)
            c = GOLD if on else (90, 100, 120)
            a = T((X(u) - L * 0.006, y - H * yy - H * 0.04)); b = T((X(u) + L * 0.006, y - H * yy + H * 0.02))
            d.rectangle((min(a[0], b[0]), a[1], max(a[0], b[0]), b[1]), fill=c)
    for i in range(6):                                                           # lifeboats along the side
        u = 0.22 + i * 0.1
        _poly(d, T, [(X(u - 0.03), y - H * 0.5), (X(u + 0.03), y - H * 0.5), (X(u + 0.025), y - H * 0.41), (X(u - 0.025), y - H * 0.41)],
              ORANGE, k, ow=3)


def ship_glow(size, centre, r, strength=0.45):
    """A warm halo around a lit ship (image px) as an RGBA layer."""
    lay = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for i in range(10, 0, -1):
        rr = r * i / 10
        d.ellipse((centre[0] - rr, centre[1] - rr * 0.45, centre[0] + rr, centre[1] + rr * 0.45), fill=(255, 200, 110, int(255 * strength / 10)))
    return lay.filter(ImageFilter.GaussianBlur(20))


def ship_top(d, T, k, x, y, L, ang, lit=1.0):
    """The ship seen from above (aerial loop): a long rounded hull, a pool, a funnel, rows of lights. ang in degrees."""
    a = math.radians(ang); c, s = math.cos(a), math.sin(a)
    R = lambda px, py: (x + px * c - py * s, y + px * s + py * c)                 # noqa: E731
    W = L * 0.14
    hull = [R(-L / 2, -W / 2), R(L * 0.36, -W / 2)] + [R(*p) for p in _bez((L * 0.36, -W / 2), (L * 0.55, 0), (L * 0.36, W / 2))] + [R(-L / 2, W / 2)]
    _poly(d, T, hull, HULL, k)
    _poly(d, T, [R(-L * 0.42, -W * 0.3), R(L * 0.25, -W * 0.3), R(L * 0.25, W * 0.3), R(-L * 0.42, W * 0.3)], (210, 214, 220), k, ow=3)
    _poly(d, T, [R(-L * 0.05, -W * 0.15), R(L * 0.08, -W * 0.15), R(L * 0.08, W * 0.15), R(-L * 0.05, W * 0.15)], (60, 170, 220), k, ow=3)
    _poly(d, T, [R(-L * 0.25, -W * 0.12), R(-L * 0.17, -W * 0.12), R(-L * 0.17, W * 0.12), R(-L * 0.25, W * 0.12)], RED, k, ow=3)
    for i in range(14):
        for side in (-1, 1):
            p = T(R(-L * 0.45 + i * L * 0.06, side * W * 0.42)); r = 4 * k
            d.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=GOLD if lit else (120, 120, 120))


# ------------------------------------------------------------------ rescue gear
def lifebuoy(d, T, k, x, y, r=60, ang=0.0, strobe=0.0, rope=True):
    """An orange-and-white ring buoy; strobe 0..1 = its self-igniting light (flashing)."""
    pts_o = _ell_pts(x, y, r, r * 0.9); pts_i = _ell_pts(x, y, r * 0.52, r * 0.46)
    _poly(d, T, pts_o, ORANGE, k)
    for q in range(4):                                                           # white bands
        a0 = math.radians(ang + q * 90 - 12); a1 = math.radians(ang + q * 90 + 12)
        band = [(x + r * math.cos(a0), y + r * 0.9 * math.sin(a0)), (x + r * math.cos(a1), y + r * 0.9 * math.sin(a1)),
                (x + r * 0.52 * math.cos(a1), y + r * 0.46 * math.sin(a1)), (x + r * 0.52 * math.cos(a0), y + r * 0.46 * math.sin(a0))]
        _poly(d, T, band, (250, 250, 246), k, outline=False)
    _poly(d, T, pts_i, (20, 40, 70), k)
    lx, ly = x + r * 0.8, y - r * 0.9
    _poly(d, T, [(lx - 10, ly), (lx + 10, ly), (lx + 8, ly - 34), (lx - 8, ly - 34)], (250, 210, 40), k, ow=3)
    if strobe > 0:
        c = T((lx, ly - 40)); rr = (30 + 120 * strobe) * k
        d.ellipse((c[0] - rr, c[1] - rr, c[0] + rr, c[1] + rr), fill=(255, 255, 230, int(170 * strobe)))
        d.ellipse((c[0] - 12 * k, c[1] - 12 * k, c[0] + 12 * k, c[1] + 12 * k), fill=(255, 255, 255, 255))


def strobe(t, period=1.0):
    """1 for a short flash once a period, else 0."""
    return 1.0 if (t % period) < 0.12 else 0.0


def beam(size, apex, target, width, strength=0.55, col=(255, 248, 215)):
    """A searchlight beam from apex to target (image px) with a bright pool where it lands."""
    lay = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    ax, ay = apex; tx, ty = target
    a = math.atan2(ty - ay, tx - ax); L = math.hypot(tx - ax, ty - ay)
    for i in range(8, 0, -1):
        w = width * i / 8
        p1 = (tx + math.cos(a + math.pi / 2) * w, ty + math.sin(a + math.pi / 2) * w)
        p2 = (tx - math.cos(a + math.pi / 2) * w, ty - math.sin(a + math.pi / 2) * w)
        d.polygon([(ax, ay), p1, p2], fill=col + (int(255 * strength / 8),))
    for i in range(8, 0, -1):
        r = width * 1.4 * i / 8
        d.ellipse((tx - r, ty - r * 0.35, tx + r, ty + r * 0.35), fill=col + (int(255 * strength * 0.9 / 8),))
    return lay.filter(ImageFilter.GaussianBlur(12))


def rescue_boat(d, T, k, x, y, s=1.0, facing=1, t=0.0, crew=2):
    """An orange rigid-hull rescue boat (side view), its bow lifting a little, crew in helmets."""
    f = facing
    X = lambda u: x + f * u * s                                                  # noqa: E731
    lift = 10 * math.sin(t * 3)
    _poly(d, T, [(X(-300), y - 60), (X(260), y - 70 - lift), (X(330), y - 120 - lift), (X(240), y), (X(-280), y)], ORANGE, k)
    _poly(d, T, [(X(-300), y - 60), (X(260), y - 70 - lift), (X(250), y - 92 - lift), (X(-300), y - 84)], (40, 40, 46), k)
    _poly(d, T, [(X(-80), y - 84), (X(40), y - 84), (X(30), y - 170), (X(-60), y - 170)], (220, 220, 224), k)    # console
    _poly(d, T, [(X(-330), y - 40), (X(-300), y - 40), (X(-300), y + 30), (X(-330), y + 30)], (50, 50, 56), k)   # outboard
    for i in range(crew):
        cx = X(-200 + i * 300)
        _poly(d, T, [(cx - 34 * s, y - 84), (cx + 34 * s, y - 84), (cx + 30 * s, y - 200 * s), (cx - 30 * s, y - 200 * s)], ORANGE, k)
        c = T((cx, y - 236 * s)); r = 34 * s * k
        d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(240, 196, 160), outline=INK, width=max(1, int(4 * k)))
        d.chord((c[0] - r * 1.1, c[1] - r * 1.2, c[0] + r * 1.1, c[1] + r * 0.6), 180, 360, fill=(245, 245, 240), outline=INK, width=max(1, int(4 * k)))


def helicopter(d, T, k, x, y, s=1.0, t=0.0, facing=-1, col=(232, 60, 50)):
    """A rescue helicopter (side view) with a blurred spinning rotor."""
    f = facing
    X = lambda u: x + f * u * s                                                  # noqa: E731
    Y = lambda v: y + v * s                                                      # noqa: E731
    _poly(d, T, [(X(-80), Y(-40)), (X(-420), Y(-60)), (X(-440), Y(-130)), (X(-400), Y(-120)), (X(-80), Y(-90))], col, k)   # tail
    body = [(X(-120), Y(-130))] + _bez((X(-120), Y(-130)), (X(80), Y(-190)), (X(200), Y(-80))) + _bez((X(200), Y(-80)), (X(190), Y(40)), (X(40), Y(40))) + [(X(-120), Y(20))]
    _poly(d, T, body, col, k)
    _poly(d, T, [(X(60), Y(-120)), (X(170), Y(-80)), (X(150), Y(-20)), (X(60), Y(-30))], (150, 200, 230), k)
    _poly(d, T, [(X(-100), Y(-60)), (X(-30), Y(-60)), (X(-30), Y(0)), (X(-100), Y(0))], (40, 40, 46), k, ow=3)      # open door
    d.line([T((X(-120), Y(70))), T((X(160), Y(70)))], fill=INK, width=max(1, int(8 * k)))
    d.line([T((X(-60), Y(40))), T((X(-60), Y(70)))], fill=INK, width=max(1, int(6 * k)))
    d.line([T((X(100), Y(40))), T((X(100), Y(70)))], fill=INK, width=max(1, int(6 * k)))
    c = T((X(20), Y(-200))); w = 380 * s * k * (0.8 + 0.2 * abs(math.sin(t * 30)))
    d.ellipse((c[0] - w, c[1] - 8 * k, c[0] + w, c[1] + 8 * k), fill=(60, 60, 66, 150))
    d.line([T((X(20), Y(-190))), T((X(20), Y(-150)))], fill=INK, width=max(1, int(8 * k)))
    tc = T((X(-430), Y(-110))); r = 60 * s * k
    d.ellipse((tc[0] - r, tc[1] - r, tc[0] + r, tc[1] + r), outline=(60, 60, 66, 140), width=max(1, int(6 * k)))


# ------------------------------------------------------------------ ship interiors
def mob_button(d, T, k, x, y, pressed=0.0, s=1.0):
    """A wall-mounted red emergency button in a yellow-black box."""
    _poly(d, T, [(x - 70 * s, y - 70 * s), (x + 70 * s, y - 70 * s), (x + 70 * s, y + 70 * s), (x - 70 * s, y + 70 * s)], (250, 205, 40), k)
    for i in range(5):
        u = -70 + i * 30
        _poly(d, T, [(x + u * s, y - 70 * s), (x + (u + 14) * s, y - 70 * s), (x + (u - 6) * s, y - 54 * s), (x + (u - 20) * s, y - 54 * s)], INK, k, outline=False)
    r = 44 * s * (1 - 0.15 * pressed)
    _poly(d, T, _ell_pts(x, y + 8 * s * pressed, r, r), shade(RED, 1.0 - 0.25 * pressed), k)


def clock_face(d, T, k, x, y, r, hours, mins, col=(250, 248, 240)):
    """An analogue clock; hours/mins as floats."""
    _poly(d, T, _ell_pts(x, y, r, r), col, k, ow=8)
    for i in range(12):
        a = math.radians(i * 30)
        d.line([T((x + math.sin(a) * r * 0.8, y - math.cos(a) * r * 0.8)), T((x + math.sin(a) * r * 0.92, y - math.cos(a) * r * 0.92))],
               fill=INK, width=max(1, int(6 * k)))
    for ang, L, w in ((hours / 12 * 360 + mins / 2, 0.5, 12), (mins * 6, 0.78, 8)):
        a = math.radians(ang)
        d.line([T((x, y)), T((x + math.sin(a) * r * L, y - math.cos(a) * r * L))], fill=INK, width=max(1, int(w * k)))
    c = T((x, y)); rr = 10 * k
    d.ellipse((c[0] - rr, c[1] - rr, c[0] + rr, c[1] + rr), fill=INK)


def watch(d, T, k, x, y, r, sweep, col=(240, 244, 248)):
    """A big wrist-watch face with a second hand at `sweep` (0..1 of a lap) and the swept arc lit."""
    _poly(d, T, [(x - r * 0.5, y - r * 1.7), (x + r * 0.5, y - r * 1.7), (x + r * 0.5, y + r * 1.7), (x - r * 0.5, y + r * 1.7)], (40, 44, 56), k)
    _poly(d, T, _ell_pts(x, y, r * 1.08, r * 1.08), (70, 74, 86), k)
    _poly(d, T, _ell_pts(x, y, r, r), col, k)
    if sweep > 0:
        a = T((x - r * 0.9, y - r * 0.9)); b = T((x + r * 0.9, y + r * 0.9))
        d.pieslice((a[0], a[1], b[0], b[1]), -90, -90 + 360 * min(1, sweep), fill=(120, 200, 140))
    for i in range(12):
        an = math.radians(i * 30)
        d.line([T((x + math.sin(an) * r * 0.82, y - math.cos(an) * r * 0.82)), T((x + math.sin(an) * r * 0.95, y - math.cos(an) * r * 0.95))],
               fill=INK, width=max(1, int(6 * k)))
    an = math.radians(360 * sweep)
    d.line([T((x, y)), T((x + math.sin(an) * r * 0.85, y - math.cos(an) * r * 0.85))], fill=RED, width=max(1, int(7 * k)))


def deckchair(d, T, k, x, floor, s=1.0, bolts=True):
    """A sun lounger seen from the side, its feet bolted to the deck (end gag)."""
    W = (246, 246, 242)
    _poly(d, T, [(x - 220 * s, floor - 150 * s), (x + 120 * s, floor - 150 * s), (x + 120 * s, floor - 120 * s), (x - 220 * s, floor - 120 * s)], W, k)
    _poly(d, T, [(x + 100 * s, floor - 150 * s), (x + 230 * s, floor - 380 * s), (x + 260 * s, floor - 365 * s), (x + 130 * s, floor - 130 * s)], W, k)
    for fx in (-190, 90):
        _poly(d, T, [(x + (fx - 10) * s, floor - 120 * s), (x + (fx + 10) * s, floor - 120 * s), (x + (fx + 10) * s, floor), (x + (fx - 10) * s, floor)], (180, 180, 186), k, ow=3)
        if bolts:
            _poly(d, T, [(x + (fx - 34) * s, floor - 14 * s), (x + (fx + 34) * s, floor - 14 * s), (x + (fx + 34) * s, floor), (x + (fx - 34) * s, floor)], (120, 124, 134), k, ow=3)
            for bx in (-22, 22):
                c = T((x + (fx + bx) * s, floor - 7 * s)); r = 6 * s * k
                d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(220, 220, 226), outline=INK)


def railing(d, T, k, x0, x1, floor, h=230, col=(246, 246, 242)):
    """A ship's rail: posts + two bars + a top rail."""
    for x in range(int(x0), int(x1) + 1, 160):
        _poly(d, T, [(x - 8, floor - h), (x + 8, floor - h), (x + 8, floor), (x - 8, floor)], col, k, ow=3)
    for yy, w in ((h, 22), (h * 0.62, 12), (h * 0.3, 12)):
        _poly(d, T, [(x0 - 20, floor - yy - w / 2), (x1 + 20, floor - yy - w / 2), (x1 + 20, floor - yy + w / 2), (x0 - 20, floor - yy + w / 2)], col, k, ow=3)


def cocktail(d, T, k, x, y, ang=0.0, s=1.0):
    """A tall glass with a straw and a tiny paper umbrella (the hero's drink)."""
    a = math.radians(ang)
    R = lambda px, py: (x + px * math.cos(a) - py * math.sin(a), y + px * math.sin(a) + py * math.cos(a))   # noqa: E731
    _poly(d, T, [R(-22 * s, -60 * s), R(22 * s, -60 * s), R(16 * s, 40 * s), R(-16 * s, 40 * s)], (200, 236, 250), k, ow=4)
    _poly(d, T, [R(-19 * s, -30 * s), R(19 * s, -30 * s), R(15 * s, 38 * s), R(-15 * s, 38 * s)], (250, 150, 70), k, outline=False)
    d.line([T(R(6 * s, -20 * s)), T(R(26 * s, -100 * s))], fill=(230, 60, 80), width=max(1, int(6 * k)))
    _poly(d, T, [R(-40 * s, -96 * s), R(0, -126 * s), R(36 * s, -96 * s)], (80, 190, 230), k, ow=3)


def chart_screen(d, T, k, x0, y0, x1, y1, u, t=0.0):
    """A navigation display: dark screen, grid, the ship's track and the Williamson-style loop growing (u 0..1)."""
    _poly(d, T, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], (14, 30, 44), k, ow=6)
    for i in range(1, 6):
        xx = x0 + (x1 - x0) * i / 6; yy = y0 + (y1 - y0) * i / 6
        d.line([T((xx, y0)), T((xx, y1))], fill=(30, 70, 90), width=max(1, int(2 * k)))
        d.line([T((x0, yy)), T((x1, yy))], fill=(30, 70, 90), width=max(1, int(2 * k)))
    W, H = x1 - x0, y1 - y0
    path = [(0.5, 0.95), (0.5, 0.55)]                                            # straight up = the course, then the loop
    for i in range(41):
        a = math.radians(-90 + 300 * i / 40)
        path.append((0.5 + 0.22 + 0.22 * math.cos(a + math.pi), 0.55 - 0.22 * math.sin(a + math.pi) * 1.1))
    path.append((0.5, 0.75))
    n = max(2, int(len(path) * min(1, u)))
    pts = [T((x0 + W * px, y0 + H * py)) for px, py in path[:n]]
    d.line(pts, fill=(90, 255, 160), width=max(1, int(8 * k)), joint="curve")
    c = pts[-1]; r = 12 * k
    d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(255, 255, 255))
    m = T((x0 + W * 0.5, y0 + H * 0.6)); rr = (14 + 6 * math.sin(t * 8)) * k                     # the MOB mark
    d.ellipse((m[0] - rr, m[1] - rr, m[0] + rr, m[1] + rr), outline=(255, 80, 80), width=max(1, int(5 * k)))


def foil_blanket(d, T, k, neck, s=1.0, t=0.0, part="back", facing=1):
    """A silver emergency blanket (the plane story's blanket shape, crinkled foil colours)."""
    from plane_props import blanket
    blanket(d, T, k, neck, s=s, col=(200, 206, 214), t=t, part=part, facing=facing)
    if part == "front":
        x, y = neck
        for i in range(4):
            d.line([T((x - 50 * facing * s + i * 30 * facing * s, y + 10 * s)), T((x - 40 * facing * s + i * 30 * facing * s, y + 50 * s))],
                   fill=(250, 250, 255), width=max(1, int(4 * k)))
