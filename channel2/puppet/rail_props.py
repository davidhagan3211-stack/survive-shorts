"""Railway props for the cut-out method (Channel 2, 2026-12-09, ep31 "What if your car stalled on the train tracks?").

Additions only. Same conventions as plane_props / sea_props: `d` = ImageDraw on the 2x layer, `T` = world -> layer px,
k = layer px per world unit. Two families:
  * 3D-lite crossing scene: `Ground(vpx, hz, fh)` projects metres (a = right, b = depth, z = height) onto the painted
    crossing plate, so the track, train, car, barriers and people all share one perspective.
  * flat side-view props (locomotive, wagons, football pitch, dog, signs...).
"""
import math

from PIL import Image, ImageDraw, ImageFilter

from props import INK, h01, shade, font
from plane_props import _poly, _ell_pts, _rt


# ------------------------------------------------------------------ the 3D-lite ground (the road plate)
class Ground:
    """Pinhole on a flat ground: world px = (vpx + F a / b, hz + F (H - z) / b); F*H = fh (so ground at b sits at hz + fh / b)."""

    def __init__(self, vpx=770.0, hz=1340.0, F=1000.0, H=2.7, b0=7.0, ang=60.0):
        self.vpx, self.hz, self.F, self.H, self.b0 = vpx, hz, F, H, b0
        a = math.radians(ang)
        self.t = (math.cos(a), math.sin(a))             # track direction (away from the camera side = +u)
        self.n = (math.sin(a), -math.cos(a))            # normal towards the camera side (+v)

    def P(self, a, b, z=0.0):
        b = max(0.05, b)
        return (self.vpx + self.F * a / b, self.hz + self.F * (self.H - z) / b)

    def Q(self, u, v, z=0.0):                           # track coordinates: u along the track, v across (+ = towards camera)
        return self.P(u * self.t[0] + v * self.n[0], self.b0 + u * self.t[1] + v * self.n[1], z)

    def mpp(self, b):                                   # world px per metre at depth b
        return self.F / max(0.05, b)


RAIL_COL = (150, 150, 158)
BED = (104, 96, 88)
SLEEP = (58, 44, 36)


def track3d(d, G, T, k, u0=-14.0, u1=140.0):
    """Ballast bed, sleepers and two rails drawn across the road plate, in the plate's perspective."""
    _poly(d, T, [G.Q(u0, -1.8), G.Q(u1, -1.8), G.Q(u1, 1.8), G.Q(u0, 1.8)], BED + (255,), k, outline=False)
    u = u0
    while u < u1:
        step = 0.65 if u < 30 else 2.0
        _poly(d, T, [G.Q(u, -1.15), G.Q(u + 0.22, -1.15), G.Q(u + 0.22, 1.15), G.Q(u, 1.15)], SLEEP + (255,), k, outline=False)
        u += step
    for v in (-0.72, 0.72):
        _poly(d, T, [G.Q(u0, v - 0.06), G.Q(u1, v - 0.06), G.Q(u1, v + 0.06), G.Q(u0, v + 0.06)], RAIL_COL + (255,), k, outline=False)
        d.line([T(G.Q(u0, v + 0.08)), T(G.Q(u1, v + 0.08))], fill=(235, 232, 226, 255), width=max(1, int(4 * k)))


def _face(d, G, T, k, pts, fill, ow=4):
    _poly(d, T, [G.Q(*p) for p in pts], fill, k, ow=ow)


def train3d(d, G, T, k, uf, wagons=6, t=0.0, lamp=1.0):
    """A freight train heading to the camera side: the locomotive's nose at u = uf, wagons behind it (larger u)."""
    L = 20.0
    cols = [(150, 70, 52), (52, 84, 130), (180, 150, 70), (70, 110, 80), (120, 70, 70), (90, 90, 100), (60, 100, 150)]
    parts = []
    # wagons behind the engine, far ones first
    for i in range(wagons, 0, -1):
        s0 = uf + L + 1.0 + (i - 1) * 15.8
        parts.append(("w", s0, s0 + 15.0, cols[i % 7]))
    parts.append(("l", uf, uf + L, None))
    for kind, s0, s1, col in parts:
        if s0 > 170:
            continue
        if kind == "w":
            _face(d, G, T, k, [(s0, 1.4, 0.35), (s1, 1.4, 0.35), (s1, 1.4, 4.0), (s0, 1.4, 4.0)], col + (255,))
            for j in range(1, 6):                                                  # corrugation ribs
                uu = s0 + (s1 - s0) * j / 6
                d.line([T(G.Q(uu, 1.4, 0.5)), T(G.Q(uu, 1.4, 3.9))], fill=shade(col, 0.8) + (255,), width=max(1, int(3 * k)))
            _face(d, G, T, k, [(s0, -1.4, 0.35), (s0, 1.4, 0.35), (s0, 1.4, 4.0), (s0, -1.4, 4.0)], shade(col, 0.7) + (255,))
            _face(d, G, T, k, [(s0, -1.4, 0.05), (s0, 1.4, 0.05), (s0, 1.4, 0.4), (s0, -1.4, 0.4)], (30, 30, 34, 255), ow=2)
            _face(d, G, T, k, [(s0 + 1, 1.2, 0.05), (s1 - 1, 1.2, 0.05), (s1 - 1, 1.2, 0.5), (s0 + 1, 1.2, 0.5)], (24, 24, 28, 255), ow=2)
        else:
            yel, blu = (246, 190, 40), (38, 70, 130)
            # near side, three segments: low hood, cab, rear hood
            _face(d, G, T, k, [(s0 + 10, 1.5, 0.5), (s1, 1.5, 0.5), (s1, 1.5, 3.0), (s0 + 10, 1.5, 3.0)], blu + (255,))
            _face(d, G, T, k, [(s0, 1.5, 0.5), (s0 + 6, 1.5, 0.5), (s0 + 6, 1.5, 3.0), (s0, 1.5, 3.0)], blu + (255,))
            _face(d, G, T, k, [(s0 + 6, 1.5, 0.5), (s0 + 10, 1.5, 0.5), (s0 + 10, 1.5, 4.2), (s0 + 6, 1.5, 4.2)], yel + (255,))
            _face(d, G, T, k, [(s0 + 6.6, 1.5, 2.5), (s0 + 9.4, 1.5, 2.5), (s0 + 9.4, 1.5, 3.8), (s0 + 6.6, 1.5, 3.8)], (150, 200, 230, 255), ow=3)
            _face(d, G, T, k, [(s0, 1.5, 1.6), (s1, 1.5, 1.6), (s1, 1.5, 1.9), (s0, 1.5, 1.9)], yel + (255,), ow=2)
            _face(d, G, T, k, [(s0, 1.5, 0.05), (s1, 1.5, 0.05), (s1, 1.5, 0.55), (s0, 1.5, 0.55)], (26, 26, 30, 255), ow=2)
            # the step in the roof line (front of the cab) + the nose
            _face(d, G, T, k, [(s0 + 6, -1.5, 3.0), (s0 + 6, 1.5, 3.0), (s0 + 6, 1.5, 4.2), (s0 + 6, -1.5, 4.2)], shade(yel, 0.9) + (255,))
            _face(d, G, T, k, [(s0, -1.5, 0.5), (s0, 1.5, 0.5), (s0, 1.5, 3.0), (s0, -1.5, 3.0)], yel + (255,), ow=5)
            for sx in (-1, 1):                                                        # warning stripes on the nose
                _face(d, G, T, k, [(s0, 0.2 * sx, 0.5), (s0, 1.5 * sx, 0.5), (s0, 1.5 * sx, 1.3), (s0, 0.2 * sx, 1.3)], (200, 40, 40, 255), ow=2)
            _face(d, G, T, k, [(s0, -0.9, 2.1), (s0, 0.9, 2.1), (s0, 0.9, 2.9), (s0, -0.9, 2.9)], (150, 200, 230, 255), ow=3)
            c = T(G.Q(s0, 0.0, 1.9)); r = 0.38 * G.mpp(G.b0 + s0 * G.t[1]) * k * 0.9 + 3
            for rr, al in ((4.0, 70), (2.4, 120), (1.0, 255)):
                d.ellipse((c[0] - r * rr, c[1] - r * rr, c[0] + r * rr, c[1] + r * rr), fill=(255, 250, 200, int(al * lamp)))
            for sx in (-1.2, 1.2):
                c2 = T(G.Q(s0, sx, 2.4)); r2 = r * 0.5
                d.ellipse((c2[0] - r2, c2[1] - r2, c2[0] + r2, c2[1] + r2), fill=(255, 90, 70, 255) if int(t * 4) % 2 else (255, 230, 170, 255))


def glow(size, c, r, col=(255, 230, 180), a=140):
    """soft light: returns an RGBA image of `size` (screen px)."""
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=col + (a,))
    return im.filter(ImageFilter.GaussianBlur(max(2, r * 0.6)))


def car_front3d(d, G, T, k, a, b, col=(226, 70, 56), t=0.0, lights=False, steam=0.0, door_l=0.0, door_r=0.0):
    """A small hatchback seen head-on from above-ish (front at depth b - 2.0); returns the windscreen polygon (world px)."""
    f, r = b - 2.0, b + 2.0
    w = 0.92
    P = G.P
    dk = shade(col, 0.72)
    wheel = lambda aa, bb: (T(P(aa, bb, 0.0)), 0.36 * G.mpp(bb) * k)           # noqa: E731
    for sx in (-1, 1):                                                         # rear wheels (behind)
        c, rr = wheel(a + sx * w, r - 0.6)
        d.ellipse((c[0] - rr * 0.7, c[1] - rr * 1.7, c[0] + rr * 0.7, c[1]), fill=(24, 24, 28, 255))
    # body sides / top
    _poly(d, T, [P(a - w, f + 0.2, 0.35), P(a + w, f + 0.2, 0.35), P(a + w, r, 0.35), P(a - w, r, 0.35)], dk + (255,), k, outline=False)
    _poly(d, T, [P(a - w, f, 1.0), P(a + w, f, 1.0), P(a + w, f + 1.6, 1.06), P(a - w, f + 1.6, 1.06)], shade(col, 1.12) + (255,), k)  # bonnet
    ws = [P(a - 0.8, f + 1.6, 1.06), P(a + 0.8, f + 1.6, 1.06), P(a + 0.7, f + 2.3, 1.55), P(a - 0.7, f + 2.3, 1.55)]
    _poly(d, T, ws, (120, 170, 205, 255), k)                                                      # windscreen
    _poly(d, T, [P(a - 0.7, f + 2.3, 1.55), P(a + 0.7, f + 2.3, 1.55), P(a + 0.7, r - 0.3, 1.5), P(a - 0.7, r - 0.3, 1.5)], shade(col, 1.0) + (255,), k)  # roof
    _poly(d, T, [P(a - w, f, 0.3), P(a + w, f, 0.3), P(a + w, f, 1.0), P(a - w, f, 1.0)], col + (255,), k, ow=5)   # front face
    _poly(d, T, [P(a - 0.5, f, 0.5), P(a + 0.5, f, 0.5), P(a + 0.5, f, 0.85), P(a - 0.5, f, 0.85)], (40, 40, 46, 255), k, ow=3)   # grille
    for sx in (-1, 1):
        hc = T(P(a + sx * 0.68, f, 0.72)); hr = 0.14 * G.mpp(f) * k
        d.ellipse((hc[0] - hr * 1.3, hc[1] - hr, hc[0] + hr * 1.3, hc[1] + hr), fill=(255, 245, 190, 255) if lights else (210, 205, 190, 255), outline=INK, width=max(1, int(3 * k)))
        c, rr = wheel(a + sx * w, f + 0.5)
        d.ellipse((c[0] - rr * 0.7, c[1] - rr * 1.7, c[0] + rr * 0.7, c[1]), fill=(24, 24, 28, 255), outline=INK, width=max(1, int(3 * k)))
    # open doors (swung out): flat flaps on each side
    for sx, op in ((-1, door_l), (1, door_r)):
        if op > 0.01:
            x0 = a + sx * w
            _poly(d, T, [P(x0, f + 1.8, 0.4), P(x0 + sx * 1.0 * op, f + 1.8 - 0.9 * op, 0.4), P(x0 + sx * 1.0 * op, f + 1.8 - 0.9 * op, 1.4), P(x0, f + 1.8, 1.4)],
                  shade(col, 0.85) + (255,), k)
    if steam > 0:                                                              # steam from the bonnet
        for j in range(5):
            u = (t * 0.55 + j / 5) % 1
            c = T(P(a + 0.15 * math.sin(t * 2 + j * 2), f + 0.8 - 0.2 * u, 1.1 + 1.6 * u)); r_ = (0.25 + 0.55 * u) * G.mpp(f) * k
            d.ellipse((c[0] - r_, c[1] - r_, c[0] + r_, c[1] + r_), fill=(240, 244, 248, int(190 * (1 - u) * steam)))
    return ws


def barrier3d(d, G, T, k, a_pole, b, a_tip, ang, z0=1.0, lamp_on=0):
    """A level-crossing barrier at depth b: the post at a_pole and the striped arm, ang 90 = up, 0 = down across the road."""
    P = G.P
    ln = abs(a_tip - a_pole); sg = 1 if a_tip > a_pole else -1
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    _poly(d, T, [P(a_pole - 0.25, b, 0.0), P(a_pole + 0.25, b, 0.0), P(a_pole + 0.25, b, 1.7), P(a_pole - 0.25, b, 1.7)], (236, 236, 232, 255), k)
    for j in range(3):
        _poly(d, T, [P(a_pole - 0.25, b, 0.2 + 0.5 * j), P(a_pole + 0.25, b, 0.2 + 0.5 * j), P(a_pole + 0.25, b, 0.45 + 0.5 * j), P(a_pole - 0.25, b, 0.45 + 0.5 * j)],
              (214, 44, 44, 255), k, outline=False)
    n = 8
    for j in range(n):
        s0, s1 = ln * j / n, ln * (j + 1) / n
        p0 = (a_pole + sg * s0 * sa, z0 + s0 * ca); p1 = (a_pole + sg * s1 * sa, z0 + s1 * ca)
        _poly(d, T, [P(p0[0], b, p0[1] - 0.09), P(p1[0], b, p1[1] - 0.09), P(p1[0], b, p1[1] + 0.09), P(p0[0], b, p0[1] + 0.09)],
              (214, 44, 44, 255) if j % 2 == 0 else (246, 246, 242, 255), k, ow=2)
    for sx, on in ((0.0, lamp_on), (0.5, 1 - lamp_on)):
        c = T(P(a_pole + sg * (0.4 + sx), b, 1.95)); r = 0.19 * G.mpp(b) * k
        d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(255, 60, 50, 255) if on else (110, 20, 20, 255), outline=INK, width=max(1, int(3 * k)))


# ------------------------------------------------------------------ flat side-view props
def loco_side(d, T, k, x, y, s=1.0, facing=-1, tag=None, t=0.0, lamp=True, stretch=1.0):
    """Diesel locomotive from the side; (x, y) = rail level under the centre, nose in direction `facing`."""
    f = facing
    X = lambda u: x + f * u * s * stretch                                        # noqa: E731
    Y = lambda v: y - v * s                                                      # noqa: E731
    yel, blu = (246, 190, 40), (38, 70, 130)
    for bx in (-260, 240):                                                       # bogies + wheels
        _poly(d, T, [(X(bx - 130), Y(70)), (X(bx + 130), Y(70)), (X(bx + 130), Y(15)), (X(bx - 130), Y(15))], (30, 30, 34), k, ow=4)
        for wx in (-90, 0, 90):
            c = T((X(bx + wx), Y(42))); r = 42 * s * k
            d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(52, 52, 58), outline=INK, width=max(1, int(4 * k)))
            r2 = r * 0.35
            d.ellipse((c[0] - r2, c[1] - r2, c[0] + r2, c[1] + r2), fill=(170, 170, 176))
    _poly(d, T, [(X(-520), Y(70)), (X(520), Y(70)), (X(520), Y(200)), (X(-520), Y(200))], blu, k, ow=5)               # frame / fuel tank
    _poly(d, T, [(X(-520), Y(200)), (X(520), Y(200)), (X(520), Y(330)), (X(160), Y(330)), (X(160), Y(470)), (X(-80), Y(470)), (X(-80), Y(330)), (X(-520), Y(330))], blu, k, ow=5)
    _poly(d, T, [(X(-80), Y(330)), (X(160), Y(330)), (X(160), Y(470)), (X(-80), Y(470))], yel, k, ow=5)               # the cab
    _poly(d, T, [(X(-30), Y(380)), (X(110), Y(380)), (X(110), Y(440)), (X(-30), Y(440))], (150, 200, 230), k, ow=4)   # cab window
    d.line([T((X(-520), Y(255))), T((X(520), Y(255)))], fill=yel + (255,), width=max(2, int(14 * s * k)))
    for j in range(5):                                                           # radiator grilles on the rear hood
        gx = -430 + j * 60
        _poly(d, T, [(X(gx), Y(290)), (X(gx + 40), Y(290)), (X(gx + 40), Y(325)), (X(gx), Y(325))], (24, 30, 52), k, ow=2, outline=False)
    _poly(d, T, [(X(520), Y(70)), (X(560), Y(70)), (X(545), Y(150)), (X(520), Y(150))], (200, 40, 40), k, ow=3)         # nose stripes
    if lamp:
        c = T((X(500), Y(300))); r = 20 * s * k
        d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(255, 250, 200), outline=INK, width=max(1, int(3 * k)))
    if tag:
        fnt = font(int(110 * s * k)); c = T((X(-300), Y(265)))
        d.text(c, tag, font=fnt, fill=(255, 255, 255, 255), stroke_width=max(2, int(7 * s * k)), stroke_fill=INK, anchor="mm")


def wagon_side(d, T, k, x, y, s=1.0, col=(150, 70, 52), facing=-1, stretch=1.0):
    f = facing
    X = lambda u: x + f * u * s * stretch                                                  # noqa: E731
    Y = lambda v: y - v * s                                                      # noqa: E731
    for bx in (-300, 300):
        for wx in (-50, 50):
            c = T((X(bx + wx), Y(40))); r = 38 * s * k
            d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(52, 52, 58), outline=INK, width=max(1, int(4 * k)))
    _poly(d, T, [(X(-480), Y(60)), (X(480), Y(60)), (X(480), Y(420)), (X(-480), Y(420))], col, k, ow=5)
    for j in range(1, 9):
        xx = -480 + 960 * j / 9
        d.line([T((X(xx), Y(80))), T((X(xx), Y(400)))], fill=shade(col, 0.78) + (255,), width=max(1, int(5 * s * k)))
    _poly(d, T, [(X(-40), Y(80)), (X(40), Y(80)), (X(40), Y(380)), (X(-40), Y(380))], shade(col, 0.7), k, ow=3)


def pitch(d, T, k, x, y, w=300, h=120, lit=1.0):
    """A tiny football pitch seen from the side-above: striped grass, white lines, two goals."""
    pts = [(x - w / 2, y), (x + w / 2, y), (x + w / 2 + 14, y + h), (x - w / 2 - 14, y + h)]
    _poly(d, T, pts, (70, 168, 70), k, ow=3)
    for j in range(5):
        xa = x - w / 2 + w * j / 5
        if j % 2:
            _poly(d, T, [(xa, y), (xa + w / 5, y), (xa + w / 5 + 3, y + h), (xa - 3, y + h)], (92, 190, 86), k, ow=1, outline=False)
    d.line([T(p) for p in pts] + [T(pts[0])], fill=(255, 255, 255, 255), width=max(1, int(4 * k)))
    d.line([T((x, y)), T((x, y + h))], fill=(255, 255, 255, 255), width=max(1, int(3 * k)))
    c = T((x, y + h / 2)); r = h * 0.24 * k
    d.ellipse((c[0] - r, c[1] - r * 0.7, c[0] + r, c[1] + r * 0.7), outline=(255, 255, 255, 255), width=max(1, int(3 * k)))


def dog(d, T, k, x, y, s=1.0, facing=1, look_up=0.0, t=0.0, col=(196, 140, 84)):
    """Cartoon dog, side view; (x, y) = ground under the middle. look_up 0..1 raises the head; tail wags."""
    f = facing
    X = lambda u: x + f * u * s                                                  # noqa: E731
    Y = lambda v: y - v * s                                                      # noqa: E731
    dk = shade(col, 0.78)
    for lx in (-60, -35, 38, 62):
        _poly(d, T, [(X(lx - 9), Y(60)), (X(lx + 9), Y(60)), (X(lx + 9), Y(0)), (X(lx - 9), Y(0))], dk, k, ow=3)
    w = math.sin(t * 14) * 18
    _poly(d, T, [(X(-86), Y(100)), (X(-125 - w * 0.3), Y(140 + w)), (X(-120 - w * 0.3), Y(152 + w)), (X(-78), Y(112))], col, k, ow=3)
    _poly(d, T, [(X(u), Y(v)) for u, v in _ell_pts(0, 88, 94, 40)], col, k, ow=4)
    hx, hy = 92, 118 + 40 * look_up
    _poly(d, T, [(X(u), Y(v)) for u, v in _ell_pts(hx, hy, 36, 32)], col, k, ow=4)
    _poly(d, T, [(X(u), Y(v)) for u, v in _ell_pts(hx + 34, hy - 8, 24, 16)], shade(col, 1.15), k, ow=3)
    _poly(d, T, [(X(hx - 14), Y(hy + 22)), (X(hx - 4), Y(hy + 62)), (X(hx - 34), Y(hy + 30))], dk, k, ow=3)              # ear
    c = T((X(hx + 12), Y(hy + 8))); r = 8 * s * k
    d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(255, 255, 255), outline=INK, width=max(1, int(2 * k)))
    d.ellipse((c[0] - r * 0.4 + f * r * 0.3, c[1] - r * 0.4, c[0] + r * 0.4 + f * r * 0.3, c[1] + r * 0.4), fill=INK)
    c = T((X(hx + 56), Y(hy - 4))); r = 6 * s * k
    d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=INK)


def blue_sign(d, T, k, box, glow_ph=0.0, show_phone=0.0, show_id=0.0):
    """The blue Emergency Notification System sign; text is composited (never generated): phone number + crossing ID."""
    x0, y0, x1, y1 = box
    _poly(d, T, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], (32, 96, 190), k, ow=7)
    w = x1 - x0
    f1, f2 = font(int(w * 0.095 * k)), font(int(w * 0.075 * k))
    cx = (x0 + x1) / 2

    def txt(y, s, fnt, col=(255, 255, 255)):
        d.text(T((cx, y)), s, font=fnt, fill=col + (255,), stroke_width=max(1, int(2 * k)), stroke_fill=(10, 40, 90, 255), anchor="mm")
    hgt = y1 - y0
    txt(y0 + hgt * 0.09, "EMERGENCY", f1)
    txt(y0 + hgt * 0.17, "NOTIFICATION", f1)
    d.line([T((x0 + w * 0.08, y0 + hgt * 0.23)), T((x1 - w * 0.08, y0 + hgt * 0.23))], fill=(255, 255, 255, 255), width=max(1, int(4 * k)))
    txt(y0 + hgt * 0.30, "CALL", f2)
    ph = (255, 240, 120) if show_phone > 0.5 else (255, 255, 255)
    txt(y0 + hgt * 0.38, "1-800-555-0142", f2, ph)
    d.line([T((x0 + w * 0.08, y0 + hgt * 0.47)), T((x1 - w * 0.08, y0 + hgt * 0.47))], fill=(255, 255, 255, 255), width=max(1, int(4 * k)))
    txt(y0 + hgt * 0.55, "CROSSING", f2)
    idc = (255, 240, 120) if show_id > 0.5 else (255, 255, 255)
    txt(y0 + hgt * 0.67, "123 456 A", f1, idc)
    txt(y0 + hgt * 0.86, "REPORT BLOCKED", f2)
    txt(y0 + hgt * 0.93, "CROSSING", f2)


def hubcap(d, T, k, x, y, r=40, ang=0.0):
    c = T((x, y)); rr = r * k
    d.ellipse((c[0] - rr, c[1] - rr, c[0] + rr, c[1] + rr), fill=(190, 192, 200, 255), outline=INK, width=max(1, int(4 * k)))
    d.ellipse((c[0] - rr * 0.4, c[1] - rr * 0.4, c[0] + rr * 0.4, c[1] + rr * 0.4), fill=(120, 124, 132, 255))
    d.line([c, (c[0] + rr * math.cos(ang), c[1] + rr * math.sin(ang))], fill=INK, width=max(1, int(3 * k)))


def car_side2(d, T, k, x, y, s=1.0, col=(226, 70, 56), facing=1, tilt=0.0, door=0.0, ghost=0.0):
    """Hatchback seen from the side (matches car_front3d's colour); `door` 0..1 swings the driver door open, ghost = outline-only alpha."""
    f = facing
    X = lambda a: x + a * s * f                                                  # noqa: E731
    Y = lambda b: y - b * s                                                      # noqa: E731
    body = _rt([(X(-230), Y(36)), (X(-230), Y(112)), (X(-150), Y(122)), (X(-100), Y(190)), (X(70), Y(190)), (X(135), Y(122)), (X(222), Y(108)), (X(228), Y(36))], x, y, tilt * f)
    win = _rt([(X(-92), Y(124)), (X(-62), Y(180)), (X(60), Y(180)), (X(106), Y(124))], x, y, tilt * f)
    if ghost > 0:
        q = [T(p) for p in body]
        d.line(q + [q[0]], fill=(255, 255, 255, int(255 * ghost)), width=max(2, int(6 * k)), joint="curve")
        q = [T(p) for p in win]
        d.line(q + [q[0]], fill=(255, 255, 255, int(200 * ghost)), width=max(2, int(4 * k)), joint="curve")
        return
    _poly(d, T, body, col, k, ow=5)
    _poly(d, T, win, (170, 214, 240), k, ow=4)
    if door > 0.02:                                                              # the driver door, hinged at the front of the opening
        hx, hy = X(-70), Y(120)
        pts = [(hx, hy), (hx, Y(60)), (hx + f * 90 * door, Y(60) + 20 * door), (hx + f * 100 * door, hy + 20 * door)]
        _poly(d, T, [(hx, hy), (hx, Y(52)), (hx + f * 100 * door, Y(52) - 10 * door), (hx + f * 100 * door, hy - 20 * door)], shade(col, 0.82), k, ow=4)
    for wx in (-130, 140):
        c = T(_rt([(X(wx), Y(36))], x, y, tilt * f)[0]); r = 40 * s * k
        d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(28, 28, 32), outline=INK, width=max(1, int(4 * k)))
        r2 = r * 0.45
        d.ellipse((c[0] - r2, c[1] - r2, c[0] + r2, c[1] + r2), fill=(190, 190, 198))
    lamp = T(_rt([(X(222), Y(80))], x, y, tilt * f)[0]); r = 9 * s * k
    d.ellipse((lamp[0] - r, lamp[1] - r, lamp[0] + r, lamp[1] + r), fill=(255, 240, 160))
