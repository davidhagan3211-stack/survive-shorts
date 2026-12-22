# SCENE 2 (inside bench3.py --warp 1): the v4 action, with real water instead of a plane, leaks, swinging cables and the rubber duck.
import numpy as np
from water import Sea, Spray, water_material, liquid
_e = open(os.path.join(HERE, "ep.py")).read(); exec(_e[_e.index("def wade("):_e.index("def run(")].replace("i = int(round(t * FPS)) - c.F0", "i = t"))
_t = open(os.path.join(HERE, "ep", "trap.py")).read(); exec(_t[_t.index("def make_duck"):_t.index("DK = make_duck")])
clamp01 = lambda u: max(0.0, min(1.0, u))
FLOOD.hide_render = True
for o in [q[0] for q in FOAM_B + FOAMC_B + LIP_B] + [DUCK] + list(DUCK.children) + [q[0] for q in SPLASH if isinstance(q[3], tuple)]: o.animation_data_clear(); o.hide_render = True
Char.ship = True; RDK = make_duck(k=1.35, parent=ROOT); RDK.rotation_mode = "XYZ"
_wy = lambda y: S2W((0, y, 0)).y
M_SEA, _tick = water_material("midsea", deep=(0.02, 0.09, 0.095), trans=0.35)
SEA = Sea(-4.05, 1.1, _wy(Y0) - 0.2, _wy(YC + 2.4), 0.055); SEA.mesh("midsea", M_SEA); M_LIQ = liquid(milk=0.4)
MSP = Spray("msp", M_LIQ, seed=4, floor=lambda x, y, t: np.full_like(x, W(t)), walls=[(0, 1.08, -1, 0.3)], fat=0.7)
for k in range(26):                                                       # the surge front spits all the way up the corridor
    tk = 10.5 + 0.1 * k; MSP.burst(tk, 230, (0.7 * math.sin(k * 2.4), _wy(min(YE(tk), YC + 0.3)) - 0.1, W(tk) + 0.12), (0, 2.4, 1.6), (0.6, 0.6, 0.7), 0.006, (0.35, 0.1, 0.06), dur=0.1, life=0.9)
_st = S2W((0.1, YC + 2 * RUN - 0.05, 2 * RISE)); MSP.burst(13.03, 2600, (0, _st.y, _st.z + 0.05), (0, -0.4, 3.1), (0.9, 0.6, 0.9), 0.007, (0.9, 0.08, 0.05), dur=0.2, life=1.2)      # the slam, one step below
_f = S2W(hero.root(5.97) - fw(5.97) * 0.45); MSP.burst(5.97, 900, (_f.x, _f.y, W(5.97) + 0.03), (0, -1.0, 1.9), (0.7, 0.6, 0.6), 0.006, (0.2, 0.15, 0.02), dur=0.08)                    # his feet hit the water
_f = S2W(hero.root(5.2)); MSP.burst(5.18, 350, (_f.x, _f.y, _f.z + 0.03), (0, -0.3, 1.0), (1.0, 0.9, 0.35), 0.004, (0.2, 0.2, 0.01), dur=0.05, life=0.6)                                # the slam on the wet floor
_p = S2W((1.04, 2.9, 2.05)); LEAK = Spray("mleak", M_LIQ, seed=8, floor=lambda x, y, t: np.full_like(x, _p.z - 2.0), fat=0.7); LEAK.jet(3.2, 13.2, 1500, tuple(_p), (-1.7, 0.1, 0.4), (0.2, 0.15, 0.15), 0.0035, (0.01, 0.08, 0.02), life=0.9)
_p2 = S2W((-1.04, 6.7, 2.1)); LEAK.jet(10.0, 13.2, 1500, tuple(_p2), (1.7, 0.1, 0.3), (0.2, 0.15, 0.15), 0.0035, (0.01, 0.08, 0.02), life=0.9)
CAB = []
for k, (x, y) in enumerate(((0.75, 1.0), (-0.8, 3.6), (0.8, 5.4), (-0.75, 7.6))):     # torn cables under the ceiling, swinging with the ship
    seg = empty(f"mcab{k}", (x, y, Hh - 0.02), parent=ROOT)
    for q in range(5): seg = empty("mseg", (0, 0, -0.08 if q else 0), parent=seg); cyl("mbit", 0.009, 0.085, (0, 0, -0.04), M_INK, parent=seg, verts=8); CAB.append((seg, k * 1.7 + q * 0.3))
_sim = [0]


def _front(t):
    """the surge: a breaking hump that rides the water line up the slope"""
    a = 0.26 * ease((t - 10.45) / 0.4) * (1 - ease((t - 13.05) / 0.35)); yf = _wy(min(YE(t), YC + 2 * RUN)) - 0.3
    return a, yf


def mid(f):
    while _sim[0] < f:                                                    # catch up from the first frame of the act
        _sim[0] += 1; i = _sim[0] - 1; t = TT[i]; a, yf = _front(t)
        SEA.chop(0.012 if t < 10.4 else 0.03)
        if t < 13.3:
            for c in (hero, kid): wade(SEA, c, i, W(t))
        if a > 0.02:
            g = np.exp(-((SEA.Y - yf - 0.12) / 0.3) ** 2); SEA.f = np.clip(SEA.f + g * 0.22 * SEA.rng.random(SEA.f.shape), 0, 0.92)
            for x in np.linspace(-0.9, 0.9, 5): SEA.push(x + 0.1 * math.sin(i + x * 5), yf + 0.1, 0.2, 0.02 * math.sin(i * 1.3 + x * 4))
        if 13.0 < t < 13.2: SEA.push(0.0, _wy(YC + 2 * RUN) - 0.35, 0.4, 0.05)
        SEA.step(1 / FPS, drift=(0, 1.6 if a > 0.05 else 0.15))
    t = TT[f - 1]; a, yf = _front(t); _tick(t)
    lump = lambda X, Y: a * np.where(Y > yf, np.exp(-((Y - yf) / 0.2) ** 2), np.exp(-((Y - yf) / 0.75) ** 2)) * (0.85 + 0.25 * np.sin(X * 4.1 + t * 7) + 0.12 * np.sin(X * 9.3 - t * 11))
    SEA.show(W(t), lump); c = cam.matrix_world.translation; MSP.show(t, c, 0.7); LEAK.show(t, c, 0.8)
    for seg, ph in CAB: seg.rotation_euler = (-THETA * 0.25 + 0.14 * math.sin(t * 2.3 + ph), 0.12 * math.sin(t * 1.9 + ph), 0)
    if t < 9.95: RDK.location = (-2.66, 1.12, 0.665); RDK.rotation_euler = (-THETA, 0.04 * math.sin(t * 9), -0.6)          # beside him on the bed: his duck
    else:
        d = duck_pos(t) if t > 13.0 else on_water(-0.08 + 0.12 * math.sin(t * 2), min(YE(t), YC) - 1.0, t); w = S2W(d); RDK.location = W2S(Vector((w.x, w.y, W(t) + SEA.at(w.x, w.y) + (float(lump(w.x, w.y)) if a > 0 else 0) - 0.01))); RDK.rotation_euler = (-THETA + 0.16 * math.sin(t * 4), 0.14 * math.sin(t * 3.3), 1.45 + 0.3 * math.sin(t * 1.7))
