"""Backgrounds: volcano, desert, ocean, space, jungle, arctic, city. Each has 4 depth layers that move at different
speeds (far 0.25, mid 0.6, ground 1, front 1.35) and day / sunset / night colours (tod 0 / 1 / 2, blends between).

A biome = dict(sky=[(top, bottom) x 3], far, mid, ground, front, ground_y, weather, tint).
env = per-story numbers a biome understands (volcano: lava_rise 0..1; ocean: raft 0/1, swell; arctic: floe 0/1).
"""
import math

from .core import (GROUND, INK, SS, H, W, WHITE, arc, bezier, circ, gradient, hashf, mix, noise, oval, poly, rrect,
                   shade, stick)


def tri(pals, tod):
    """Blend day / sunset / night colours."""
    if tod <= 1:
        return mix(pals[0], pals[1], tod)
    return mix(pals[1], pals[2], tod - 1)


STORM_SKY = ((44, 62, 108), (120, 152, 200))          # clean slate-blue storm sky (each biome can set its own)


def sky(d, cam, t, b, tod, space=False, storm=0.0):
    top, bot = (tri([p[0] for p in b["sky"]], tod), tri([p[1] for p in b["sky"]], tod))
    if storm > 0.01 and not space:                           # a storm darkens the sky (never sunny in a storm)
        st = b.get("storm", STORM_SKY)
        dark = 1 - 0.55 * max(0, tod - 1)
        top = mix(top, tuple(int(v * dark) for v in st[0]), min(1, storm))
        bot = mix(bot, tuple(int(v * dark) for v in st[1]), min(1, storm))
    gradient(d, top, bot)
    night = max(0.0, tod - 1) if not space else 1.0
    if night > 0.05:                                         # stars
        for i in range(90):
            sx, sy = hashf(i, 1) * W * SS, hashf(i, 2) * H * SS * 0.55
            tw = 0.55 + 0.45 * math.sin(t * (1.5 + hashf(i, 3) * 3) + i)
            r = (1.5 + 2.5 * hashf(i, 4)) * SS * tw
            d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=mix(top, WHITE, night * tw))
    far = cam.layer(0.08)
    if not space and tod < 1.7 and storm < 0.35:             # sun: high by day, big and low at sunset; hidden by storms
        sy = 520 + 330 * min(tod, 1) + 300 * max(0, tod - 1)
        sr = (90 + 40 * min(tod, 1)) * (1 - storm / 0.35)
        circ(d, far, 780, sy, sr * 1.5, mix(bot, (255, 240, 180), 0.35), line=None)
        circ(d, far, 780, sy, sr, mix((255, 246, 200), (255, 214, 120), min(tod, 1)), line=None)
    if night > 0.3 and not space and storm < 0.5:            # moon
        circ(d, far, 300, 420, 70, mix(top, (246, 244, 226), night), line=None)
        circ(d, far, 330, 400, 60, mix(top, top, 1), line=None)


def clouds(d, cam, t, tod, y=500, n=4, col0=(255, 255, 255), storm=0.0):
    c = cam.layer(0.15)
    colr = mix(col0, (255, 190, 170), min(tod, 1)) if tod <= 1 else mix((255, 190, 170), (70, 70, 110), tod - 1)
    colr = mix(colr, (90, 70, 66), min(1, storm))
    n += int(4 * min(1, storm))
    for i in range(n):
        x = (hashf(i, 9) * 1600 - 260 + t * (8 + 6 * hashf(i, 8) + 90 * storm)) % 1700 - 300
        yy = y + 140 * hashf(i, 7)
        for k, (dx, dy, r) in enumerate(((-60, 10, 50), (0, -20, 70), (70, 8, 55), (20, 24, 60))):
            circ(d, c, x + dx, yy + dy, r, colr, line=None)


# ---- volcano ---------------------------------------------------------------------------------------------
def v_far(d, cam, t, tod, env):
    c = cam.layer(0.25)
    poly(d, c, [(-500, 1100), (-100, 820), (200, 900), (420, 1100)], tri([(96, 60, 110), (120, 60, 96), (40, 26, 60)], tod), None)
    poly(d, c, [(-300, 1080), (380, 560), (470, 530), (630, 530), (720, 560), (1400, 1080)],
         tri([(98, 58, 100), (118, 58, 88), (46, 28, 58)], tod), None)
    glow = (255, 140, 40)
    poly(d, c, [(470, 536), (630, 536), (650, 560), (450, 560)], glow, None)    # glowing crater rim
    for x0, dx, ln in ((500, -1, 330), (600, 1, 260)):    # lava rivers: thin at the top, wider lower down
        left = [(x0 + dx * 70 * u + 16 * math.sin(u * 6 + t) - 6 - 22 * u, 548 + ln * u) for u in [i / 8 for i in range(9)]]
        right = [(x0 + dx * 70 * u + 16 * math.sin(u * 6 + t) + 6 + 22 * u, 548 + ln * u) for u in [i / 8 for i in range(9)]]
        poly(d, c, left + right[::-1], glow, None)
        stick(d, c, [((l[0] + r[0]) / 2, l[1]) for l, r in zip(left, right)], 6, (255, 214, 100))
    for i in range(6):                                       # smoke plume
        u = (t * 0.18 + i / 6) % 1
        circ(d, c, 545 + 50 * math.sin(i * 2 + u * 3) + 90 * u, 500 - 360 * u, 34 + 80 * u,
             mix((110, 92, 110), (170, 140, 150), u), None)


def v_mid(d, cam, t, tod, env):
    c = cam.layer(0.6)
    rise = env.get("lava_rise", 0)
    lake = 1290 - 30 * rise
    poly(d, c, [(-500, 870), (1580, 870), (1580, lake + 40), (-500, lake + 40)],
         tri([(124, 54, 48), (130, 56, 46), (60, 26, 32)], tod), None)
    for i in range(7):                                       # glowing cracks in the back wall
        x = 40 + i * 160
        stick(d, c, [(x, 900 + 30 * hashf(i)), (x + 30, 1000), (x - 10, 1100 + 40 * hashf(i, 2))], 6, (255, 120, 40))
    for side in (-1, 1):
        xs = lambda v: 540 + side * (v - 540)  # noqa: E731
        poly(d, c, [(xs(-460), 620), (xs(240), 700), (xs(196), 870), (xs(262), 1030), (xs(150), 1200),
                    (xs(226), 1420), (xs(-460), 1420)], tri([(100, 40, 40), (104, 42, 40), (44, 20, 26)], tod),
             line=(56, 22, 24), w=8)
        fx = xs(110)
        poly(d, c, [(fx - 24, 740), (fx + 24, 740), (fx + 32, lake + 50), (fx - 32, lake + 50)], (255, 128, 30), None)
        for k in range(6):
            yy = 740 + ((t * 280 + k * 95) % 560)
            stick(d, c, [(fx - 8, yy), (fx - 3, yy + 42)], 9, (255, 216, 96))


def v_ground(d, cam, t, tod, env):
    rise = env.get("lava_rise", 0)
    lake = 1290 - 30 * rise
    poly(d, cam, [(-1200, lake), (2300, lake), (2300, 3400), (-1200, 3400)], (255, 116, 20), None)
    for i, (dy, cl) in enumerate(((0, (255, 170, 46)), (40, (255, 140, 30)), (110, (240, 96, 16)))):
        poly(d, cam, [(-1200, lake + dy), (2300, lake + dy), (2300, lake + dy + 12), (-1200, lake + dy + 12)], cl, None)
    oval(d, cam, 540, 1470, 420, 90, (255, 176, 60), None)    # glow around the rock
    for i in range(28):                                      # swirls
        x = hashf(i, 11) * 2400 - 700 + 30 * math.sin(t * 0.8 + i)
        y = lake + 40 + hashf(i, 12) * 1100
        r = 60 + 100 * hashf(i, 13)
        arc(d, cam, x, y, r, r * 0.18, 200, 340, (255, 208, 74), 7)
    for i in range(36):                                      # bubbles that grow and pop
        x, y = hashf(i, 21) * 2400 - 700, lake + 30 + hashf(i, 22) * 1100
        u = (t * 0.6 + hashf(i, 23) * 3) % 1.6
        if u < 1:
            circ(d, cam, x, y - 12 * u, (14 + 20 * hashf(i, 24)) * u, (255, 192, 64), line=(226, 88, 20), w=5)
    poly(d, cam, [(310, GROUND), (770, GROUND), (800, 1515), (290, 1515)], (50, 42, 48))
    oval(d, cam, 540, GROUND, 232, 44, (74, 62, 70))
    arc(d, cam, 500, GROUND - 6, 150, 22, 190, 260, (110, 96, 104), 7)
    for x0, x1 in ((410, 465), (610, 668)):
        stick(d, cam, [(x0, GROUND + 32), (x1, GROUND + 64)], 6, (34, 28, 32))


def v_front(d, cam, t, tod, env):
    rise = env.get("lava_rise", 0)
    y0 = 1492 - 50 * rise
    pts = [(x, y0 + 9 * math.sin(x / 60 + t * 3)) for x in range(-1200, 2400, 40)]
    poly(d, cam, pts + [(2400, 3400), (-1200, 3400)], (255, 116, 20), None)
    stick(d, cam, pts, 11, (255, 196, 66))
    c = cam.layer(1.35)
    for side in (-1, 1):
        x = 540 + side * 700
        poly(d, c, [(x - 220, 2000), (x - 120, 1640), (x + 40, 1580), (x + 220, 1700), (x + 260, 2000)], (40, 30, 36))


# ---- desert ----------------------------------------------------------------------------------------------
def birds(d, cam, t, tod, n=3, y=640):
    """Small birds flapping across the far sky (calm weather only)."""
    c = cam.layer(0.2)
    for i in range(n):
        x = (hashf(i, 15) * 1700 + t * (60 + 30 * hashf(i, 16))) % 2200 - 500
        yy = y + 160 * hashf(i, 17) + 14 * math.sin(t * 1.3 + i)
        k = 14 * math.sin(t * 9 + i * 2)
        stick(d, c, [(x - 26, yy - k), (x, yy + 6), (x + 26, yy - k)], 6, (60, 50, 60) if tod < 1.5 else (30, 30, 50))


def d_far(d, cam, t, tod, env):
    storm = env.get("storm", 0)
    clouds(d, cam, t, tod, 420, 3, storm=storm)
    if storm < 0.3 and tod < 1.5:
        birds(d, cam, t, tod)
    c = cam.layer(0.25)
    for x, w, h in ((-1400, 420, 240), (-800, 360, 280), (-200, 380, 260), (380, 300, 200), (900, 420, 300),
                    (1500, 380, 230), (2100, 440, 290), (2700, 340, 210)):
        poly(d, c, [(x - w / 2 - 60, 1150), (x - w / 2, 1150 - h), (x + w / 2, 1150 - h), (x + w / 2 + 60, 1150)],
             tri([(206, 120, 86), (196, 92, 76), (70, 50, 80)], tod), None)
        stick(d, c, [(x - w / 2, 1150 - h + 30), (x + w / 2, 1150 - h + 30)], 8, tri([(180, 100, 72), (170, 76, 64), (56, 40, 70)], tod))


def d_mid(d, cam, t, tod, env):
    c = cam.layer(0.6)
    for k, (base, amp, cl) in enumerate(((1180, 70, [(236, 186, 112), (226, 150, 96), (90, 70, 96)]),
                                         (1260, 50, [(244, 200, 124), (236, 166, 104), (104, 82, 108)]))):
        pts = [(x, base - amp * math.sin(x / 260 + k * 2)) for x in range(-2400, 4400, 40)]
        poly(d, c, pts + [(4400, 2600), (-2400, 2600)], tri(cl, tod), None)


def d_ground(d, cam, t, tod, env):
    pts = [(x, 1400 + 20 * math.sin(x / 300)) for x in range(-3000, 6000, 40)]
    poly(d, cam, pts + [(6000, 3400), (-3000, 3400)], tri([(250, 212, 136), (246, 180, 112), (118, 96, 120)], tod), None)
    for i in range(90):                                      # ripples (sand moving in the wind)
        x, y = hashf(i, 31) * 8000 - 2600 + 40 * env.get("storm", 0) * t, 1460 + hashf(i, 32) * 600
        arc(d, cam, x, y, 70, 12, 200, 340, tri([(226, 182, 110), (220, 150, 94), (96, 78, 104)], tod), 6)
    for i in range(24):                                      # pebbles and small rocks
        boulder_x = hashf(i, 33) * 8000 - 2600
        r = 14 + 18 * hashf(i, 35)
        oval(d, cam, boulder_x, 1470 + 200 * hashf(i, 34), r, r * 0.55, tri([(180, 130, 90), (170, 110, 80), (70, 60, 80)], tod), w=6)


def d_front(d, cam, t, tod, env):
    c = cam.layer(1.35)
    g = tri([(60, 150, 80), (60, 130, 70), (30, 60, 56)], tod)
    for i, x0 in enumerate(range(-3640, 6000, 1900)):        # low foreground cacti now and then (they pass by,
        side = 1 if i % 2 else -1                             # short so they never hide the hero)
        x = x0 + 300 * hashf(i, 37)
        rrect(d, c, x - 30, 1660, x + 30, 2000, 30, g)
        rrect(d, c, x + side * 30, 1760, x + side * 90, 1800, 18, g)
        rrect(d, c, x + side * 58, 1690, x + side * 92, 1800, 18, g)


# ---- ocean -----------------------------------------------------------------------------------------------
def o_ground_y(x, t, env):
    return GROUND + 10 * math.sin(t * 1.6) * env.get("swell", 1)


def o_far(d, cam, t, tod, env):
    clouds(d, cam, t, tod, 450, 4, storm=env.get("storm", 0))
    c = cam.layer(0.25)
    poly(d, c, [(-800, 1150), (1900, 1150), (1900, 2200), (-800, 2200)], tri([(60, 140, 200), (90, 110, 170), (20, 34, 70)], tod), None)
    d.chord(c.box(760, 1080, 1060, 1220), 180, 360, fill=tri([(80, 150, 90), (90, 110, 80), (30, 40, 50)], tod),
            outline=INK, width=c.w(6))
    stick(d, c, [(910, 1100), (930, 1010)], 10, (110, 80, 50))
    for q in (-150, -100, -40, 10):
        r = math.radians(q)
        stick(d, c, [(930, 1010), (930 + 70 * math.cos(r), 1010 + 40 * math.sin(r) + 30)], 10, (60, 150, 80))


def o_mid(d, cam, t, tod, env):
    c = cam.layer(0.6)
    for k in range(4):
        base = 1200 + k * 60
        cl = tri([(52 + k * 8, 132 + k * 10, 196), (80 + k * 8, 104 + k * 6, 164), (16, 30 + k * 6, 64 + k * 6)], tod)
        pts = [(x, base + 12 * math.sin(x / 90 + t * (1.2 + k * 0.3) + k)) for x in range(-900, 2100, 30)]
        poly(d, c, pts + [(2100, 2600), (-900, 2600)], cl, None)
        stick(d, c, pts, 5, mix(cl, WHITE, 0.35))


def o_ground(d, cam, t, tod, env):
    base = 1400
    pts = [(x, base + 16 * math.sin(x / 120 + t * 1.8)) for x in range(-1200, 2400, 30)]
    poly(d, cam, pts + [(2400, 3400), (-1200, 3400)], tri([(40, 120, 190), (70, 96, 160), (12, 26, 58)], tod), None)
    if env.get("raft", 1):
        gy = o_ground_y(540, t, env)
        for i in range(7):
            px = 540 - 210 + (i + 0.5) * 60
            rrect(d, cam, px - 28, gy - 6, px + 28, gy + 50, 12, mix((168, 112, 60), (140, 92, 48), i % 2), w=7)
        for k in (-1, 1):
            stick(d, cam, [(340, gy + 22 + k * 12), (740, gy + 22 + k * 12)], 8, (222, 196, 120))


def o_front(d, cam, t, tod, env):
    pts = [(x, 1470 + 14 * math.sin(x / 80 + t * 2.4)) for x in range(-1200, 2400, 30)]
    cl = tri([(46, 130, 200), (76, 104, 170), (16, 32, 66)], tod)
    poly(d, cam, pts + [(2400, 3400), (-1200, 3400)], cl, None)
    stick(d, cam, pts, 9, mix(cl, WHITE, 0.6))
    for i in range(10):                                      # foam
        x = (hashf(i, 41) * 2400 - 600 + t * 40) % 2400 - 600
        oval(d, cam, x, 1480 + 30 * hashf(i, 42), 30, 8, mix(cl, WHITE, 0.8), None)


# ---- space -----------------------------------------------------------------------------------------------
def s_far(d, cam, t, tod, env):
    c = cam.layer(0.12)
    for i, (x, y, r, cl) in enumerate(((240, 380, 220, (110, 60, 160)), (880, 700, 160, (60, 40, 120)))):
        circ(d, c, x, y, r * 1.6, mix((14, 10, 34), cl, 0.35), None)
    circ(d, c, 760, 520, 170, (240, 150, 90))
    arc(d, c, 760, 520, 290, 60, 160, 380, (250, 220, 170), 14)
    circ(d, c, 230, 800, 80, (70, 140, 230))
    oval(d, c, 210, 790, 40, 24, (80, 190, 100), None)


def s_mid(d, cam, t, tod, env):
    c = cam.layer(0.55)
    pts = [(x, 1270 - 60 * abs(math.sin(x / 210)) - 30 * hashf(int(x / 70), 5)) for x in range(-900, 2100, 70)]
    poly(d, c, pts + [(2100, 2600), (-900, 2600)], (120, 120, 140), None)


def s_ground(d, cam, t, tod, env):
    poly(d, cam, [(-1200, 1380), (2400, 1380), (2400, 3400), (-1200, 3400)], (176, 176, 190), None)
    stick(d, cam, [(-1200, 1380), (2400, 1380)], 8, (210, 210, 222))
    for i in range(18):
        x, y = hashf(i, 51) * 2600 - 700, 1440 + hashf(i, 52) * 700
        r = 30 + 70 * hashf(i, 53)
        oval(d, cam, x, y, r, r * 0.3, (146, 146, 162), w=6)
        arc(d, cam, x, y + 4, r * 0.8, r * 0.2, 200, 340, (206, 206, 220), 5)


def s_front(d, cam, t, tod, env):
    c = cam.layer(1.35)
    for side in (-1, 1):
        x = 540 + side * 660
        poly(d, c, [(x - 200, 2000), (x - 120, 1660), (x + 60, 1620), (x + 210, 1760), (x + 230, 2000)], (110, 110, 126))


# ---- jungle ----------------------------------------------------------------------------------------------
def j_far(d, cam, t, tod, env):
    c = cam.layer(0.25)
    for k, (base, cl) in enumerate(((980, [(120, 180, 150), (170, 150, 130), (30, 50, 60)]),
                                    (1080, [(90, 160, 120), (140, 126, 106), (24, 44, 50)]))):
        pts = [(x, base - 160 * abs(math.sin(x / 300 + k))) for x in range(-800, 2000, 50)]
        poly(d, c, pts + [(2000, 2400), (-800, 2400)], tri(cl, tod), None)


def j_mid(d, cam, t, tod, env):
    c = cam.layer(0.6)
    trunk = tri([(96, 66, 44), (100, 64, 42), (30, 24, 26)], tod)
    leaf = tri([(48, 140, 70), (70, 120, 60), (16, 44, 34)], tod)
    for i in range(7):
        x = -200 + i * 240 + 40 * hashf(i, 61)
        rrect(d, c, x - 28, 600, x + 28, 1460, 14, trunk, w=8)
        for k in range(3):
            circ(d, c, x + (k - 1) * 90, 620 - 30 * (k % 2), 120, leaf, w=8)
        sway = 20 * math.sin(t * 1.3 + i)
        stick(d, c, bezier((x + 40, 640), (x + 70 + sway, 900), (x + 30 + sway, 1150)), 8, shade(leaf, 0.8))


def j_ground(d, cam, t, tod, env):
    poly(d, cam, [(-1200, 1390), (2400, 1390), (2400, 3400), (-1200, 3400)], tri([(110, 80, 50), (120, 80, 50), (40, 30, 30)], tod), None)
    pts = [(x, 1395 + 10 * math.sin(x / 40)) for x in range(-1200, 2400, 30)]
    stick(d, cam, pts, 18, tri([(70, 170, 70), (90, 150, 64), (24, 60, 40)], tod))
    for i in range(10):
        x = hashf(i, 71) * 2600 - 700
        for k in range(3):
            circ(d, cam, x + k * 50, 1420 - 20 * (k % 2), 46, tri([(60, 160, 74), (80, 140, 60), (20, 54, 36)], tod), w=7)


def j_front(d, cam, t, tod, env):
    c = cam.layer(1.4)
    for side in (-1, 1):
        for k in range(3):
            sway = 0.12 * math.sin(t * 1.1 + k + side)
            a0 = (540 + side * 620, 1900 - k * 260)
            ang = (-0.6 if side > 0 else math.pi + 0.6) + sway + k * 0.25 * side
            tip = (a0[0] + math.cos(ang) * 420, a0[1] + math.sin(ang) * 260 - 80)
            midp = ((a0[0] + tip[0]) / 2, (a0[1] + tip[1]) / 2 - 90)
            poly(d, c, bezier(a0, midp, tip, 10) + bezier(tip, (midp[0], midp[1] + 140), a0, 10), (40, 130, 60))


# ---- arctic ----------------------------------------------------------------------------------------------
def a_far(d, cam, t, tod, env):
    c = cam.layer(0.25)
    if tod > 1.2:                                            # aurora at night
        for k in range(3):
            pts = [(x, 420 + k * 50 + 60 * math.sin(x / 200 + t * 0.6 + k)) for x in range(-1600, 3600, 40)]
            stick(d, c, pts, 30, mix((40, 60, 90), (90, 240, 170), (tod - 1.2) * 0.9))
    for x, h in ((0, 420), (420, 520), (880, 380)):
        poly(d, c, [(x - 340, 1150), (x, 1150 - h), (x + 340, 1150)], tri([(236, 244, 255), (250, 214, 210), (80, 90, 130)], tod), None)
        poly(d, c, [(x, 1150 - h), (x + 340, 1150), (x + 90, 1150)], tri([(196, 214, 240), (220, 180, 190), (60, 70, 110)], tod), None)


def a_mid(d, cam, t, tod, env):
    c = cam.layer(0.6)
    poly(d, c, [(-2400, 1240), (4400, 1240), (4400, 2600), (-2400, 2600)], tri([(40, 90, 150), (70, 80, 130), (14, 24, 50)], tod), None)
    for x, w in ((-100, 300), (1100, 360)):
        poly(d, c, [(x - w / 2, 1250), (x - w / 4, 1050), (x + w / 6, 1000), (x + w / 2, 1250)], tri([(230, 244, 255), (250, 220, 220), (90, 100, 140)], tod))


def a_ground(d, cam, t, tod, env):
    water = tri([(30, 80, 140), (60, 70, 120), (10, 20, 44)], tod)
    poly(d, cam, [(-3000, 1360), (6000, 1360), (6000, 3400), (-3000, 3400)], water, None)
    if env.get("floe", 1):
        gy = a_ground_y(540, t, env)
        poly(d, cam, [(280, gy), (800, gy), (840, gy + 70), (240, gy + 70)], tri([(170, 210, 240), (200, 180, 200), (70, 90, 130)], tod))
        oval(d, cam, 540, gy, 262, 40, tri([(246, 250, 255), (255, 236, 236), (130, 150, 190)], tod))
    else:
        poly(d, cam, [(-3000, 1390), (6000, 1390), (6000, 3400), (-3000, 3400)], tri([(240, 248, 255), (255, 232, 232), (120, 140, 180)], tod), None)


def a_ground_y(x, t, env):
    return GROUND + (5 * math.sin(t * 1.2) if env.get("floe", 1) else 0)


def a_front(d, cam, t, tod, env):
    if env.get("floe", 1):
        pts = [(x, 1480 + 10 * math.sin(x / 90 + t * 1.6)) for x in range(-1200, 2400, 30)]
        cl = tri([(30, 86, 146), (60, 74, 124), (10, 22, 48)], tod)
        poly(d, cam, pts + [(2400, 3400), (-1200, 3400)], cl, None)
        stick(d, cam, pts, 7, mix(cl, WHITE, 0.4))
    else:                                                    # soft rolling snowdrifts lying on the ground
        c = cam.layer(1.2)
        snow = tri([(246, 250, 255), (255, 238, 240), (150, 170, 210)], tod)
        edge = tri([(196, 218, 242), (226, 196, 210), (110, 130, 175)], tod)
        pts = [(x, 1610 - 46 * (0.5 + 0.5 * math.sin(x / 230)) - 24 * (0.5 + 0.5 * math.sin(x / 97 + 1.3)))
               for x in range(-3000, 6000, 30)]
        poly(d, c, pts + [(6000, 3400), (-3000, 3400)], snow, None)
        stick(d, c, pts, 7, edge)


# ---- city ------------------------------------------------------------------------------------------------
def _windows(d, c, x0, y0, x1, y1, tod, seed, lit_col=(255, 220, 120)):
    night = max(0.0, tod - 1)
    for i, yy in enumerate(range(int(y0) + 30, int(y1) - 20, 56)):
        for j, xx in enumerate(range(int(x0) + 22, int(x1) - 22, 46)):
            on = hashf(i * 13 + j, seed) < 0.55
            cl = mix((150, 190, 220), lit_col if on else (40, 50, 80), night)
            d.rectangle(c.box(xx, yy, xx + 24, yy + 30), fill=cl)


def c_far(d, cam, t, tod, env):
    clouds(d, cam, t, tod, 380, 3, storm=env.get("storm", 0))
    c = cam.layer(0.25)
    cl = tri([(130, 150, 190), (150, 110, 140), (36, 40, 70)], tod)
    for i in range(10):
        x = -400 + i * 220
        h = 300 + 300 * hashf(i, 81)
        d.rectangle(c.box(x, 1150 - h, x + 180, 1300), fill=cl)
        _windows(d, c, x, 1150 - h, x + 180, 1150, tod, 81 + i)


def c_mid(d, cam, t, tod, env):
    c = cam.layer(0.6)
    for i in range(6):
        x = -500 + i * 360
        h = 360 + 260 * hashf(i, 91)
        cl = tri([(200, 120, 100), (190, 100, 100), (60, 40, 60)], tod) if i % 2 else tri([(110, 130, 170), (120, 100, 140), (36, 36, 60)], tod)
        rrect(d, c, x, 1250 - h, x + 300, 1500, 6, cl, w=8)
        _windows(d, c, x, 1250 - h, x + 300, 1240, tod, 91 + i)


def c_ground(d, cam, t, tod, env):
    poly(d, cam, [(-1200, GROUND), (2400, GROUND), (2400, 3400), (-1200, 3400)], tri([(150, 150, 160), (160, 130, 130), (50, 50, 66)], tod))
    stick(d, cam, [(-1200, GROUND + 4), (2400, GROUND + 4)], 14, (110, 110, 122))
    rrect(d, cam, 820, GROUND - 130, 1000, GROUND, 8, (190, 192, 200))      # AC unit
    circ(d, cam, 910, GROUND - 65, 46, (120, 122, 134), w=7)
    stick(d, cam, [(910 + 40 * math.cos(t * 9), GROUND - 65 + 40 * math.sin(t * 9)),
                   (910 - 40 * math.cos(t * 9), GROUND - 65 - 40 * math.sin(t * 9))], 8, (70, 70, 80))
    rrect(d, cam, 80, GROUND - 90, 200, GROUND, 8, (170, 172, 182))


def c_front(d, cam, t, tod, env):
    c = cam.layer(1.35)
    for x in range(-600, 1800, 130):
        stick(d, c, [(x, 1720), (x, 1900)], 14, (70, 74, 90))
    stick(d, c, [(-700, 1720), (1900, 1720)], 16, (70, 74, 90))


def flat(y=GROUND):
    return lambda x, t, env: y


BIOMES = {
    "volcano": dict(sky=[((78, 50, 128), (240, 126, 80)), ((120, 46, 110), (255, 170, 90)), ((18, 14, 40), (96, 30, 50))],
                    far=v_far, mid=v_mid, ground=v_ground, front=v_front, ground_y=flat(), weather="embers"),
    "desert": dict(sky=[((90, 170, 240), (250, 230, 170)), ((140, 70, 140), (255, 160, 90)), ((14, 20, 50), (60, 50, 90))],
                   storm=((120, 58, 24), (222, 128, 50)), haze=(232, 150, 70),
                   far=d_far, mid=d_mid, ground=d_ground, front=d_front, ground_y=flat(), weather="dust"),
    "ocean": dict(sky=[((80, 170, 240), (200, 236, 255)), ((110, 80, 160), (255, 170, 120)), ((10, 16, 44), (40, 50, 96))],
                  far=o_far, mid=o_mid, ground=o_ground, front=o_front, ground_y=o_ground_y, weather="spray"),
    "space": dict(sky=[((8, 6, 24), (40, 20, 70)), ((8, 6, 24), (40, 20, 70)), ((4, 4, 14), (24, 12, 44))],
                  far=s_far, mid=s_mid, ground=s_ground, front=s_front, ground_y=flat(), weather=None, space=True),
    "jungle": dict(sky=[((120, 200, 230), (210, 240, 210)), ((150, 90, 140), (255, 180, 120)), ((10, 24, 34), (30, 50, 60))],
                   far=j_far, mid=j_mid, ground=j_ground, front=j_front, ground_y=flat(), weather="leaves"),
    "arctic": dict(sky=[((140, 200, 245), (230, 244, 255)), ((150, 110, 170), (255, 190, 170)), ((8, 14, 40), (30, 44, 90))],
                   storm=((70, 112, 176), (196, 220, 246)), haze=(226, 238, 255),
                   far=a_far, mid=a_mid, ground=a_ground, front=a_front, ground_y=a_ground_y, weather="snow"),
    "city": dict(sky=[((110, 180, 240), (220, 236, 255)), ((130, 80, 150), (255, 160, 110)), ((10, 12, 34), (40, 34, 70))],
                 far=c_far, mid=c_mid, ground=c_ground, front=c_front, ground_y=flat(), weather=None),
}


def draw_back(d, cam, t, name, tod, env):
    b = BIOMES[name]
    sky(d, cam, t, b, tod, space=b.get("space", False), storm=env.get("storm", 0))
    b["far"](d, cam, t, tod, env)
    b["mid"](d, cam, t, tod, env)
    b["ground"](d, cam, t, tod, env)


def draw_front(d, cam, t, name, tod, env):
    BIOMES[name]["front"](d, cam, t, tod, env)
