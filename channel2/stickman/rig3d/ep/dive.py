# SCENE 4: the flooded crew duct. Black, freezing, the duck ahead, a light, a hatch that will not move, then does.
T0, SCENE_END = [math.ceil(q_ * FPS - 1e-6) / FPS for q_ in (S0[22] + 0.32, S0[29] - 0.1)]
C_BLACK, C_LIGHT, C_KICK, C_NOTH, C_AGAIN = snap(S0[23] - 0.1, S0[25] - 0.12, S0[26] - 0.1, S0[27] - 0.12, S0[28] - 0.1)
from rig import pchip as _pc
for o in list(sc.objects):
    if o.type != "CAMERA": o.hide_render = True
    if o.type == "LIGHT": o.data.energy = 0
OLD = set(o.name for o in sc.objects)
S2W = W2S = Vector                                                     # this set is level: the lens is weightless instead
U0, U1, HWd, HHt = -1.0, 8.2, 0.72, 0.74                                 # the duct runs along +x; hatch at x = 8.2
M_WET = pbr_tex("ductsteel", "metal_painted", 1.1, (0.42, 0.6, 0.6), rough=0.7, bump=1.0); M_RUST = pbr_tex("ductrust", "metal_painted", 0.7, (0.75, 0.4, 0.22), rough=0.9, bump=1.2)
for z_ in (-HHt, HHt): box("duct_h", (U1 - U0, 2 * HWd, 0.04), ((U0 + U1) / 2, 0, z_), M_WET)
for y_ in (-HWd, HWd): box("duct_v", (U1 - U0, 0.04, 2 * HHt), ((U0 + U1) / 2, y_, 0), M_WET)
for k in range(10):
    x_ = U0 + 0.4 + k * 0.95
    for y_ in (-1, 1): box("rib", (0.08, 0.07, 2 * HHt), (x_, y_ * (HWd - 0.04), 0), M_RUST)
    for z_ in (-1, 1): box("rib", (0.08, 2 * HWd, 0.07), (x_, 0, z_ * (HHt - 0.04)), M_RUST)
    for q in range(5):
        for y_ in (-1, 1): cyl("rivet", 0.014, 0.012, (x_, y_ * (HWd - 0.08), -0.55 + q * 0.27), M_STEEL, rot=(math.pi / 2, 0, 0), verts=10)
for y_, z_, r_ in ((0.58, 0.5, 0.05), (0.6, 0.36, 0.03), (-0.6, -0.5, 0.06)): cyl("dpipe", r_, U1 - U0, ((U0 + U1) / 2, y_, z_), M_PIPE, rot=(0, math.pi / 2, 0), verts=16)
WH = []
for x_ in (2.3, 5.2):
    e = empty("wheel", (x_, 0.5, 0.3), (math.pi / 2, 0, 0)); bpy.ops.mesh.primitive_torus_add(major_radius=0.13, minor_radius=0.018); o = bpy.context.object; o.data.materials.append(pbr("redwheel", (0.6, 0.05, 0.03), 0.4)); o.parent = e
    for a in range(3): box("spoke", (0.25, 0.018, 0.018), (0, 0, 0), M_STEEL, e, rot=(0, 0, a * math.pi / 3))
rr = random.Random(4); CAB_ = []
for k in range(6):                                                      # torn cables and weed swaying in the current
    pts = empty(f"cable{k}", (rr.uniform(0.3, 7), rr.uniform(-0.5, 0.5), HHt - 0.03)); seg = pts
    for q in range(6): seg = empty("cseg", (0, 0, -0.085 if q else 0), parent=seg); cyl("cbit", 0.011, 0.09, (0, 0, -0.045), M_INK, parent=seg, verts=8); CAB_.append((seg, k * 1.3 + q * 0.35))
VOID = box("void", (30, 0.02, 12), ((U0 + U1) / 2, HWd + 0.1, 0), pbr("void", (0, 0, 0), 1.0))                    # outside the duct: black steel, no haze bands
for y_ in (-1, 1): box("plate", (0.05, 4, 8), (U1 + 0.05, y_ * (HWd + 2.0), 0), M_WET)                    # the ship's side round the hatch
for z_ in (-1, 1): box("plate", (0.05, 2 * HWd, 4), (U1 + 0.05, 0, z_ * (HHt + 2.0)), M_WET)
# the hatch: a round steel door, a wheel, bright cracks of light round it
HAT = empty("HAT", (U1, 0.62, 0)); M_HAT = pbr_tex("hatch", "metal_painted", 0.8, (0.8, 0.66, 0.3), rough=0.6, bump=1.0)
cyl("hat", 0.56, 0.07, (0, -0.62, 0), M_HAT, rot=(0, math.pi / 2, 0), parent=HAT); cyl("hat_in", 0.4, 0.09, (0, -0.62, 0), M_WET, rot=(0, math.pi / 2, 0), parent=HAT)
for a in range(8): cyl("bolt", 0.026, 0.1, (0, -0.62 + 0.48 * math.cos(a * math.pi / 4), 0.48 * math.sin(a * math.pi / 4)), M_STEEL, rot=(0, math.pi / 2, 0), parent=HAT, verts=12)
bpy.ops.mesh.primitive_torus_add(major_radius=0.6, minor_radius=0.025, location=(U1 - 0.02, 0, 0), rotation=(0, math.pi / 2, 0)); GLOW = bpy.context.object; M_GLOW = pbr("crack", (0.6, 0.9, 1), 0.4, emit=(0.55, 0.9, 1.0), estr=3); GLOW.data.materials.append(M_GLOW)
for y_ in (-1, 1): box("bulk", (0.06, 0.2, 2 * HHt), (U1 + 0.06, y_ * (HWd - 0.06), 0), M_WET)
for z_ in (-1, 1): box("bulk", (0.06, 2 * HWd, 0.18), (U1 + 0.06, 0, z_ * (HHt - 0.06)), M_WET)
OUT = light("AREA", (U1 + 0.9, 0, 0.1), 0, (0.6, 0.9, 1.0), size=1.1, rot=(0, math.pi / 2, 0)); CRACK = light("POINT", (U1 - 0.25, 0, 0), 8, (0.5, 0.9, 1.0), size=0.3)
KEYL = light("AREA", (0, -0.55, 0.6), 7, (0.3, 0.8, 0.85), size=0.6); BACK = light("AREA", (-0.9, 0, 0.35), 30, (1.0, 0.28, 0.14), size=0.7, rot=(0, -math.pi / 2, 0)); EMG = light("POINT", (3.6, 0.5, 0.6), 0, (1.0, 0.12, 0.06), size=0.08)
cyl("emgl", 0.05, 0.05, (3.6, 0.55, 0.66), M_ALARM, verts=16)

_t = open(os.path.join(HERE, "ep", "trap.py")).read(); exec(_t[_t.index("def make_duck"):_t.index("DK = make_duck")]); DK = make_duck(k=1.35); DK.rotation_mode = "XYZ"

# --- actors: swimming = the body laid forward from the hips, legs kicking behind, long arm pulls; the kid on his back
n, (hero, kid) = actors(T0, SCENE_END, "HERO", "KID")
KX = U1 - 0.62                                                          # hips here when he kicks
hx = _pc([T0, T0 + 0.3, C_BLACK, C_LIGHT, C_KICK - 0.35, C_KICK, SCENE_END + 1], [-0.7, 0.1, 1.5, 5.0, 6.7, KX, KX])
LIE = lambda t: ease((t - (C_KICK - 0.45)) / 0.4)                          # 0 swimming, 1 on his back with the feet to the hatch
K1, K2 = S0[26] + 0.33, S0[28] + 0.42                                      # the two kicks (on the word)
hz = lambda t: -0.08 + 0.05 * math.sin((t - T0) * 5.2) * (1 - LIE(t)) - 0.12 * LIE(t)
hero.path([(T0 + i / 12, hx(T0 + i / 12), 0.0, hz(T0 + i / 12) - hero.hip0) for i in range(int((SCENE_END - T0) * 12) + 2)])
hero.face_dir([(T0, 90), (SCENE_END, 90)]); hero.face_lock = [(T0 - 1, SCENE_END + 1)]; hero.calm = [(T0 - 1, SCENE_END + 1)]
hero.hips([(T0, 0, 82), (C_KICK - 0.45, 0, 82), (C_KICK - 0.05, 0, -62), (K1 - 0.16, 0, -50), (K1, 0, -72), (K1 + 0.3, 0, -60), (K2 - 0.3, 0, -44), (K2 - 0.02, 0, -78), (K2 + 0.4, 0, -50), (SCENE_END, 0, 20)])
KO = lambda t: Vector((lerp(-0.22, -0.5, LIE(t)), lerp(0.36, 0.34, LIE(t)), lerp(0.17, 0.08, LIE(t))))
hipw = lambda t: hero.root(t) + Vector((0, 0, hero.hip0))
kid.path([(T0 + i / 12, *(hipw(T0 + i / 12) + KO(T0 + i / 12) + Vector((lerp(0.24, 0, LIE(T0 + i / 12)), 0, -kid.hip0)))) for i in range(int((SCENE_END - T0) * 12) + 2)])
kid.face_dir([(T0, 90), (SCENE_END, 90)]); kid.face_lock = [(T0 - 1, SCENE_END + 1)]; kid.calm = [(T0 - 1, SCENE_END + 1)]
kid.hips([(T0, 0, 62), (C_KICK - 0.4, 0, 62), (C_KICK, 0, 12), (SCENE_END, 0, 12)])
hero.shake(C_BLACK, C_LIGHT, 0.006); hero.pop(K1, 0.1); hero.pop(K2, 0.14)
hero.expr([(T0 - 1, "effort"), (C_BLACK, "scared"), (C_BLACK + 1.2, "worried"), (C_LIGHT + 0.3, "surprised"), (C_LIGHT + 0.95, "determined"), (C_KICK + 0.05, "effort"), (C_NOTH + 0.08, "terrified"), (C_AGAIN + 0.1, "determined"), (K2 - 0.12, "effort"), (K2 + 0.25, "surprised")])
kid.expr([(T0 - 1, "effort"), (C_BLACK, "terrified"), (C_LIGHT + 0.35, "surprised"), (C_KICK, "scared"), (C_NOTH + 0.15, "terrified"), (K2 + 0.15, "surprised")])
for s, nm in ((1, "L"), (-1, "R")):
    ph = 0 if s > 0 else math.pi
    def fk(t, s=s, ph=ph):                                               # flutter kick -> feet on the hatch: load, slam, rebound
        sw = hipw(t) + Vector((-0.62, s * 0.09, 0.02 + 0.13 * math.sin((t - T0) * 13 + ph)))
        x = U1 - 0.1
        for K in (K1, K2):
            if K - 0.38 < t < K: x = U1 - 0.1 - 0.34 * ease((t - K + 0.38) / 0.24) * (1 - ease((t - K + 0.09) / 0.09))
        if t >= K2: x = U1 + 0.12 * ease((t - K2) / 0.1)
        return tuple(sw.lerp(Vector((x, s * 0.13, -0.02)), LIE(t)))
    hero.foot(nm, T0 - 1, SCENE_END + 1, fk, blend=0.01, pitch=lambda t: 1.35)
    def pull(t, s=s, ph=ph):                                             # front crawl under water: reach, sweep, recover
        a = (t - T0) * 5.2 + ph; nk = J_neck(t); sw = nk + Vector((0.3 * math.cos(a) + 0.12, s * (0.2 + 0.08 * math.sin(a)), -0.2 + 0.16 * math.sin(a)))
        return tuple(sw.lerp(hipw(t) + Vector((-0.52, s * 0.52, -0.4)), LIE(t)))                 # braced against the walls behind him
    hero.hand(nm, T0 - 1, SCENE_END + 1, pull, blend=0.01)
    kid.hand(nm, T0 - 1, SCENE_END + 1, (lambda s: lambda t: tuple(J_neck(t) + Vector((-0.02, s * 0.1, 0.03))))(s), blend=0.01)
    kid.foot(nm, T0 - 1, SCENE_END + 1, (lambda s, ph: lambda t: tuple(kid.root(t) + Vector((-0.4 * (1 - LIE(t)) - 0.05, s * 0.07, kid.hip0 - 0.05 - 0.33 * LIE(t) + 0.06 * math.sin(t * 9 + ph)))))(s, ph), blend=0.01)
def J_neck(t):
    l = hero._hips[1](t); return hipw(t) + Vector((math.sin(l), 0, math.cos(l))) * hero.T
DX = lambda t: min(hx(t) + 1.25 + 0.25 * math.sin((t - T0) * 1.1), U1 - 0.28)
hero.look(T0 - 1, C_KICK - 0.5, lambda t: (DX(t) + 1.0, -0.25, 0.15)); hero.look(C_KICK - 0.2, C_NOTH, lambda t: (U1, 0, 0.0)); hero.look(C_NOTH + 0.05, C_AGAIN, lambda t: (KX + 0.2, -1.2, 0.35)); hero.look(C_AGAIN + 0.1, SCENE_END, lambda t: (U1, 0, 0))
kid.look(T0 - 1, C_KICK - 0.4, lambda t: (DX(t), -0.5, 0.4)); kid.look(C_KICK, SCENE_END, lambda t: (U1, 0, 0.1) if t < C_NOTH else (KX + 0.3, -1.0, 0.2))
Char.ship = False
solve([hero, kid], T0, n, parent=None)

# --- bubbles: the spray system upside down (they rise, wobble, gather under the ceiling)
M_BUB = pbr("bub", (0.85, 0.97, 1.0), 0.03, trans=0.75, emit=(0.4, 0.8, 0.9), estr=0.12)
BUB = Spray("bub", M_BUB, seed=6, g=-1.5, walls=[(2, HHt - 0.05, -1, 0.05), (1, HWd - 0.05, -1, 0.2), (1, -HWd + 0.05, 1, 0.2)], fat=0.0)
BUB.burst(T0 - 0.05, 1500, (-0.3, 0, 0.1), (1.6, 0, -0.2), (0.9, 0.5, 0.5), 0.016, (0.35, 0.3, 0.3), dur=0.4, life=1.5)
k = T0
while k < SCENE_END:
    p = J_neck(k) + Vector((0.25, 0, 0)); BUB.burst(k, 9 if k < C_KICK else 16, tuple(p), (0.4, -0.1, 0.3), (0.25, 0.25, 0.2), 0.014, (0.04, 0.04, 0.04), dur=0.1, life=1.6); k += 0.16
for K, m in ((K1, 500), (K2, 1400)): BUB.burst(K, m, (U1 - 0.08, 0, 0), (-1.0 if K == K1 else 0.8, 0, 0.1), (0.8, 0.8, 0.8), 0.014, (0.03, 0.45, 0.45), dur=0.15, life=1.5)
BUB.jet(T0 - 1, SCENE_END, 60, (2.9, 0.55, -0.6), (0, -0.1, 0.4), (0.06, 0.06, 0.1), 0.012, life=2.0); BUB.jet(T0 - 1, SCENE_END, 60, (6.2, -0.5, -0.65), (0, 0.1, 0.4), (0.06, 0.06, 0.1), 0.012, life=2.0)
snow = np.random.default_rng(3).uniform((-1, -0.68, -0.7), (8.1, 0.68, 0.7), (900, 3)); M_SN = pbr("snow", (0.6, 0.8, 0.8), 0.8, emit=(0.4, 0.75, 0.75), estr=0.25)
SN = Spray("snowp", M_SN, seed=1, g=0, fat=0.0); SN.P.append((np.full(900, -99.0), snow, np.zeros((900, 3)), np.full(900, 0.0032), np.full(900, 1e4))); SN._sim = lambda t: (snow + np.stack([0.05 * np.sin(t * 0.7 + snow[:, 1] * 9) + (t - T0) * 0.12, 0.03 * np.sin(t + snow[:, 0] * 7), 0.03 * np.cos(t * 0.8 + snow[:, 0] * 5)], 1), np.tile((0.0, 0, 1), (900, 1)), np.full(900, 0.0032))
DEBR = [(suitcase("u_case", M_CASE, M_STEEL, M_INK, box, cyl), (1.2, 0.35, -0.5), 0.2), (box("u_book", (0.2, 0.15, 0.03), (0, 0, 0), pbr("ub", (0.5, 0.12, 0.08), 0.6)), (2.6, -0.45, -0.5), 0.7), (cyl("u_cup", 0.045, 0.1, (0, 0, 0), M_WHITE, verts=20), (4.1, -0.35, -0.3), 0.9), (box("u_shoe", (0.24, 0.1, 0.08), (0, 0, 0), M_ORANGE), (5.6, 0.45, -0.75), 0.5)]
open_a = lambda t: 0 if t < K2 else 118 * (1 - math.exp(-5 * (t - K2)))


def step(t): pass


def upd(t):
    VOID.hide_render = t >= C_AGAIN - 0.01
    BUB.show(t, _cam.location, 0.45); SN.show(t, _cam.location, 0.5)
    for seg, ph in CAB_: seg.rotation_euler = (0.13 * math.sin(t * 1.7 + ph), 0.16 + 0.13 * math.sin(t * 1.3 + ph), 0)
    for n_, (seg, ph) in enumerate(CAB_):                                 # past the swimmers: only the cable stumps, nothing across their heads
        for o in seg.children:
            if o.type == "MESH": o.hide_render = n_ % 6 > 1 and C_LIGHT <= t < C_KICK
    for o, p, w in DEBR: o.location = (p[0] + 0.12 * (t - T0), p[1] + 0.05 * math.sin(t + p[0]), p[2] + 0.05 * math.sin(t * 0.8 + p[0])); o.rotation_euler = (w * t, 0.6 * w * t, p[0])
    x = DX(t); DK.location = (x, -0.12 + 0.1 * math.sin(t * 1.9), HHt - 0.27 + 0.03 * math.sin(t * 6) - (0.35 * LIE(t) if t < K2 else 0.3)); DK.rotation_euler = (0.25 * math.sin(t * 2.3), -0.2 + 0.2 * math.sin(t * 3.1), 0.35 * math.sin(t * 1.4))
    if t > K2 + 0.1: DK.location.x = U1 - 0.28 + 1.0 * (t - K2 - 0.1)
    j = sum(0.02 * math.exp(-9 * (t - K)) * math.sin((t - K) * 70) for K in (K1, K2) if t >= K); HAT.location = (U1 + j, 0.62, 0); HAT.rotation_euler = (0, 0, -math.radians(open_a(t)))
    o = clamp01((t - K2) / 0.25); OUT.data.energy = 10 + 75 * o; CRACK.data.energy = 8 * (0.8 + 0.2 * math.sin(t * 5)) * (1 + 1.5 * o); M_GLOW.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 3.0
    dark = clamp01((t - C_BLACK + 0.3) / 0.6) * (1 - 0.6 * clamp01((t - C_LIGHT) / 1.0))
    KEYL.location = (hx(t) + 0.4, -0.6, 0.62); KEYL.data.energy = 14 - 5 * dark + 16 * LIE(t); BACK.data.energy = 34 * (1 - dark) + 2; EMG.data.energy = 16 * max(0, math.sin(t * 4.2)) ** 3
    HAZE.inputs[2].default_value = (0.006 + 0.03 * o, 0.045 - 0.02 * dark + 0.1 * o, 0.055 - 0.022 * dark + 0.13 * o, 1)


UPDATERS.append(upd)
dr = lambda t, a=0.02: Vector((0.7 * math.sin(t * 0.9), math.sin(t * 1.3 + 1), 0.8 * math.sin(t * 1.1 + 2))) * a          # weightless lens
shot(T0, lambda t, u: (Vector((2.75 + 0.5 * u, -0.2, -0.3)) + dr(t), (hx(t) + 0.3, 0.05, 0.02), 19, 10 - 6 * u))                                    # they crash in out of the red, in a cloud of bubbles
shot(C_BLACK, lambda t, u: (Vector((hx(t) + 2.0 - 0.3 * u, -0.5, -0.08)) + dr(t), (hx(t) + 0.45, 0.17, 0.12), 14, -4 + 5 * u))           # alongside, the wall cut away: two swimmers and a duck in the black
shot(C_LIGHT, lambda t, u: (Vector((hx(t) - 1.75 + 0.35 * u - 1.0 * clamp01((t - C_KICK + 0.42) / 0.42), -0.45 + 0.1 * u, 0.5)) + dr(t), (U1, 0.5, 0.1), 15.5 + 3 * u, 4))                      # past them: the ring of light, the duck a shape against it
shot(C_KICK, lambda t, u: (Vector((U1 - 0.78, -2.15, 0.0)) + dr(t, 0.01) + hh(t, 0.05 * math.exp(-6 * max(0, t - K1)) if t > K1 else 0), (U1 - 0.68, 0.1, -0.02), 16.5, 5), clip=1.66)   # side on: load, slam, nothing
shot(C_NOTH, lambda t, u: (Vector((U1 - 0.42, -0.36, 0.34)) + dr(t, 0.008), tuple(J(hero, t, "head") + Vector((-0.03, 0.12, 0.05))), 14 + 3.5 * u, -8))       # his face: the air is going
shot(C_AGAIN, lambda t, u: (Vector((U1 + 1.35 + 0.35 * u, -0.3, 0.12)) + (hh(t, 0.05 * math.exp(-5 * (t - K2))) if t > K2 else Vector((0, 0, 0))), (U1, 0.02, 0), 17, 3))         # from outside: the hatch blows open at us
run(step, T0)
