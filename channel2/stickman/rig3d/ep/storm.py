# SCENE 5: out into the storm, the ship goes under, one lifeboat, his mum, the duck.
import textwrap, shutil, glob
T0, SCENE_END = [math.ceil(q_ * FPS - 1e-6) / FPS for q_ in (S0[29] - 0.1, S1[36] + 1.9)]
C_SHIP, C_BOAT, C_HAND, C_MUM, C_ASK, C_DIDNT = snap(S0[30] - 0.08, S0[31] - 0.15, S0[32] - 0.1, S0[33] - 0.12, S0[34] - 0.1, S0[35] - 0.1)
for f_ in glob.glob(os.path.join(FACES, "HERO_*.png")):
    g_ = f_.replace("HERO_", "MUM_")
    if not os.path.exists(g_): shutil.copy(f_, g_)
for o in list(sc.objects):
    if o.type != "CAMERA": o.hide_render = True
    if o.type == "LIGHT": o.data.energy = 0
S2W = W2S = Vector; Char.ship = False
world((0.012, 0.022, 0.036), 1.0)

# --- the sea: a sum of travelling waves; one formula gives the surface, the foam and how everything floats
_r = np.random.default_rng(12); WV = []
for k in range(26):
    lam = 1.1 * 1.13 ** k; th = -1.25 + _r.normal(0, 0.5); WV.append((2 * math.pi / lam * math.cos(th), 2 * math.pi / lam * math.sin(th), math.sqrt(9.8 * 2 * math.pi / lam) * 0.8, 0.0135 * lam ** 0.95 * _r.uniform(0.6, 1.3), _r.uniform(0, 6.28)))
CALM = lambda t: 1 - 0.55 * clamp01((t - C_MUM + 0.5) / 3.0)                # the storm lets go of them


def wave(x, y, t):
    h = 0.0
    for kx, ky, w, a, ph in WV:
        s_ = np.sin(kx * x + ky * y - w * t + ph); h = h + a * (s_ + 0.35 * s_ * s_)
    return h * CALM(t) * (1 - 0.62 * np.exp(-((x + 0.3) ** 2 + (y - 0.6) ** 2) / 14.0))              # a trough where the story happens, big seas round it


def spaced(near, far, d0, g):
    v = [0.0]; d = d0
    while v[-1] < far: v.append(v[-1] + d); d = d if v[-1] < near else d * g
    return np.array(v)


_gx = spaced(5, 140, 0.075, 1.06); GX = np.concatenate([-_gx[:0:-1], _gx]); _gy = spaced(9, 400, 0.075, 1.06); GY = np.concatenate([-spaced(3, 6, 0.09, 1.1)[:0:-1], _gy])
X_, Y_ = np.meshgrid(GX, GY, indexing="ij"); M_SEA, tick = water_material("stormsea", deep=(0.008, 0.045, 0.06), trans=0.1, scale=5.5, rough=0.09, foam_col=(0.6, 0.72, 0.78))
_k = np.arange(X_.size).reshape(X_.shape); _q = np.stack([_k[:-1, :-1], _k[1:, :-1], _k[1:, 1:], _k[:-1, 1:]], -1).reshape(-1, 4)
_me = bpy.data.meshes.new("ocean"); _me.vertices.add(X_.size); _me.loops.add(_q.size); _me.polygons.add(len(_q)); _me.loops.foreach_set("vertex_index", _q.ravel()); _me.polygons.foreach_set("loop_start", np.arange(0, _q.size, 4)); _me.polygons.foreach_set("use_smooth", np.ones(len(_q), bool)); _me.attributes.new("foam", "FLOAT", "POINT"); _me.materials.append(M_SEA)
OCE = bpy.data.objects.new("ocean", _me); sc.collection.objects.link(OCE)
sea = Sea(-3.4, 2.2, -2.2, 3.4, 0.06, c=1.4, damp=0.9)                      # what the bodies and the boat do to it


def show_sea(t):
    h = wave(X_, Y_, t); gx = np.gradient(h, GX, axis=0); gy = np.gradient(h, GY, axis=1); st = np.hypot(gx, gy)
    f = np.clip((st - 0.42) * 1.5, 0, 0.75) * (h > 0) + np.clip((h - 0.42) * 0.8, 0, 0.5)
    i0, i1 = np.searchsorted(GX, (sea.x[0], sea.x[-1])); j0, j1 = np.searchsorted(GY, (sea.y[0], sea.y[-1])); I = np.clip(((GX[i0:i1] - sea.x[0]) / sea.dx).round().astype(int), 0, len(sea.x) - 1); K = np.clip(((GY[j0:j1] - sea.y[0]) / sea.dx).round().astype(int), 0, len(sea.y) - 1)
    wx = np.clip(np.minimum(GX[i0:i1] - sea.x[0], sea.x[-1] - GX[i0:i1]) / 0.6, 0, 1)[:, None] * np.clip(np.minimum(GY[j0:j1] - sea.y[0], sea.y[-1] - GY[j0:j1]) / 0.6, 0, 1)[None]
    h[i0:i1, j0:j1] += sea.h[np.ix_(I, K)] * wx; f[i0:i1, j0:j1] = np.maximum(f[i0:i1, j0:j1], sea.f[np.ix_(I, K)] * wx)
    if C_SHIP - 0.01 <= t < C_BOAT - 0.01: h = np.where(Y_ > 45, -60.0, h)          # the plate's own sea carries on to the horizon
    if t >= C_BOAT - 0.01:                                                       # no sea inside the boat
        b = BOAT.location; k = (np.abs(X_ - b.x) < 1.56) & (np.abs(Y_ - b.y) < 3.46); h = np.where(k, np.minimum(h, b.z - 0.5), h)
    _me.vertices.foreach_set("co", np.stack([X_, Y_, h], -1).astype(np.float32).ravel()); _me.attributes["foam"].data.foreach_set("value", f.astype(np.float32).ravel()); _me.update()


_me.vertices.foreach_set("co", np.stack([X_, Y_, X_ * 0], -1).astype(np.float32).ravel()); _me.update(calc_edges=True); _me.validate()

# --- the ship's side they come out of: a wall of steel with lit portholes, leaning over them
HULL = empty("HULL", (0, 4.6, 0), (math.radians(14), math.radians(9), 0)); M_HULL = pbr_tex("hullp", "metal_painted", 0.25, (0.5, 0.56, 0.62), rough=0.7, bump=0.8)
box("hull", (60, 0.3, 26), (0, 0.2, 6), M_HULL, HULL); M_PW = pbr("pwin", (0.2, 0.15, 0.08), 0.2, emit=(1.0, 0.72, 0.38), estr=6); M_PD = pbr("pdead", (0.02, 0.03, 0.04), 0.1)
for i in range(-9, 10):
    for k in range(5):
        cyl("pring", 0.36, 0.08, (i * 1.7, 0.02, 1.6 + k * 1.9), M_BRASS, rot=(math.pi / 2, 0, 0), parent=HULL, verts=24); cyl("pglass", 0.28, 0.1, (i * 1.7, 0, 1.6 + k * 1.9), M_PW if (i * 7 + k * 3) % 5 not in (0, 2) else M_PD, rot=(math.pi / 2, 0, 0), parent=HULL, verts=24)
for k in range(5): box("hseam", (60, 0.02, 0.05), (0, 0.04, 0.6 + 1.9 * k), M_STEEL, HULL)

# --- the lifeboat (the ep001 rescue boat set)
_e = open(os.path.join(EP, "episode.py")).read(); exec(textwrap.dedent(_e[_e.index('    BOAT = empty("BOAT")'):_e.index("    # depth: other lifeboats")]))
SPOT = light("SPOT", (0, 0, 0), 0, (0.95, 0.97, 1.0), size=0.15); SPOT.data.spot_size = math.radians(24); SPOT.data.spot_blend = 0.4
M_LAMPF = pbr("slamp", (1, 1, 1), 0.2, emit=(1, 0.98, 0.9), estr=60); SLAMP = cyl("slamp", 0.13, 0.08, (0, 3.4, 1.95), M_LAMPF, rot=(math.pi / 2, 0, 0), parent=BOAT)
FAR = []
for x, y in ((-7, 24), (9, 34), (-15, 52), (20, 66), (3, 85)):                  # the other lifeboats, a rescue ship: they are not alone
    e = empty("lbf", (x, y, 0)); box("lb1", (3.4, 1.4, 0.9), (0, 0, 0.1), M_ORANGE, e); box("lb2", (2.4, 1.1, 0.5), (0, 0, 0.75), M_FIBRE, e)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.14, location=(0, 0, 1.3)); o = bpy.context.object; o.data.materials.append(pbr("lbl", (1, 1, 1), 0.3, emit=(1, 0.8, 0.5), estr=40)); o.parent = e; FAR.append((e, x, y))
RS = empty("RS", (26, 130, 0)); box("rs1", (46, 8, 8), (0, 0, 2), pbr("rhull", (0.6, 0.16, 0.05), 0.5), RS); box("rs2", (18, 6, 8), (-8, 0, 9), M_WHITE, RS)
for k in range(16): box("rsw", (1.2, 0.1, 0.8), (-19 + k * 2.4, -4.1, 3.6), M_WARMWIN, RS)

# --- light and sky
MOON = light("SUN", (0, 0, 10), 0.55, (0.55, 0.72, 1.0), size=0.05, rot=(math.radians(52), 0, math.radians(-35))); FILL = light("AREA", (-2.5, -3.0, 2.6), 60, (0.5, 0.7, 0.95), size=2.0, rot=(math.radians(55), 0, math.radians(-40)))
WARM = light("AREA", (0, 2.2, 2.7), 0, (1.0, 0.68, 0.4), size=1.6, rot=(math.radians(-55), 0, 0))
SKY = cyl("skyc", 900, 700, (0, 0, 250), pbr("skym", (0, 0, 0), 1.0, emit=(0.03, 0.05, 0.08), estr=1.0), verts=64); _m = SKY.data.materials[0]; N_, L_, b_ = nodes(_m)
_tc = N_.new("ShaderNodeTexCoord"); _mp = N_.new("ShaderNodeMapping"); _mp.inputs["Scale"].default_value = (0.006, 0.006, 0.016); _nz = N_.new("ShaderNodeTexNoise"); _nz.inputs["Scale"].default_value = 1.0; _nz.inputs["Detail"].default_value = 7; _cr = N_.new("ShaderNodeValToRGB")
_cr.color_ramp.elements[0].position = 0.38; _cr.color_ramp.elements[0].color = (0.006, 0.012, 0.02, 1); _cr.color_ramp.elements[1].position = 0.72; _cr.color_ramp.elements[1].color = (0.06, 0.095, 0.13, 1)
L_.new(_tc.outputs["Object"], _mp.inputs[0]); L_.new(_mp.outputs[0], _nz.inputs[0]); L_.new(_nz.outputs[0], _cr.inputs[0]); L_.new(_cr.outputs[0], b_.inputs["Emission Color"])
DAWN = box("dawn", (700, 1, 26), (0, 640, 8), pbr("dawnm", (0, 0, 0), 1, emit=(1.0, 0.42, 0.16), estr=0.0))

# --- actors, part 1: in the water
nW, (hero, kid) = actors(T0, C_MUM + 0.1, "HERO", "KID")
UPT = T0 + 0.16                                                             # they break the surface
P1 = Vector((0.1, 1.1, 0)); P4 = Vector((-2.28, 0.35, 0))                      # out of the hatch; beside the boat
wxy = lambda t: P1.lerp(Vector((0.35, 1.6, 0)), clamp01((t - T0) / 2)) if t < C_HAND - 0.02 else P4
def wz(t):
    p = wxy(t); up = 0.5 * math.exp(-((t - UPT - 0.2) / 0.22) ** 2) - 1.6 * (1 - ease((t - T0 + 0.05) / 0.26))
    return float(wave(p.x, p.y, t)) - hero.hip0 - hero.T * (0.5 if t < C_HAND else 0.4) + up
kk = [T0 + i / FPS for i in range(nW + 1)]
hero.path([(t, wxy(t).x, wxy(t).y, wz(t)) for t in kk])
KOF = lambda t: Vector((0.6, 0.06, 0.06)) if t < C_HAND - 0.02 else Vector((0.33, -0.06, 0.18 + 0.1 * ease((t - C_HAND - 0.35) / 0.6)))
kid.path([(t, *(Vector((wxy(t).x, wxy(t).y, wz(t) + hero.hip0 - kid.hip0 + 0.12)) + KOF(t))) for t in kk])
for c in (hero, kid): c.face_lock = [(T0 - 1, SCENE_END)]; c.calm = [(T0 - 1, SCENE_END)]
hero.face_dir([(T0, 350), (C_SHIP - 0.02, 345), (C_SHIP, 130), (C_SHIP + 0.75, 130), (C_SHIP + 1.15, 25), (C_BOAT, 20), (C_HAND - 0.02, 48), (C_MUM, 48)]); kid.face_dir([(T0, 5), (C_SHIP - 0.02, 5), (C_SHIP, 215), (C_SHIP + 0.95, 215), (C_SHIP + 1.4, 345), (C_BOAT, 345), (C_HAND - 0.02, 55), (C_MUM, 55)])
hero.hips([(T0, 0, -20), (UPT + 0.3, 0, -14), (C_SHIP, 0, 0), (C_HAND, 0, 4), (C_MUM, 0, -4)]); kid.hips([(T0, 0, -10), (C_SHIP, 0, 0), (C_HAND, 0, 0), (C_MUM, 0, 8)])
hero.expr([(T0 - 1, "effort"), (UPT + 0.1, "surprised"), (UPT + 0.75, "scared"), (C_SHIP + 0.5, "terrified"), (C_SHIP + 1.7, "sad"), (C_HAND - 0.02, "effort"), (C_HAND + 1.2, "surprised")]); kid.expr([(T0 - 1, "effort"), (UPT + 0.15, "surprised"), (UPT + 0.9, "scared"), (C_SHIP + 0.4, "surprised"), (C_HAND - 0.02, "scared"), (C_HAND + 0.75, "surprised"), (C_HAND + 1.35, "joy")])
nk = lambda c, t: c.root(t) + Vector((0, 0, c.hip0 + c.T))
for s, nm in ((1, "L"), (-1, "R")):
    hero.hand(nm, T0 - 1, UPT + 0.5, (lambda s: lambda t: tuple(nk(hero, t) + Vector((s * 0.3, -0.1, 0.36))))(s), blend=0.15)
    hero.hand(nm, UPT + 0.75, C_HAND - 0.1, (lambda s: lambda t: tuple(nk(hero, t) + Vector((s * 0.42, 0.12 * math.sin(t * 5 + s) - 0.08, -0.06 + 0.05 * math.sin(t * 7 + s)))))(s), blend=0.2)
MH = lambda t: Vector((-1.86, 0.28, 1.02 + 0.03 * math.sin(t * 3)))              # where the hands meet, over the side
for nm, dy in (("L", 0.05), ("R", -0.05)): hero.hand(nm, C_HAND - 0.02, C_MUM + 0.1, (lambda dy: lambda t: tuple(kid.root(t) + Vector((0.0, dy * 3, kid.hip0 + 0.05))))(dy), blend=0.01)          # he lifts the kid up first
kid.hand("R", C_HAND + 0.1, C_MUM + 0.1, lambda t: tuple((nk(kid, t) + Vector((0.12, 0.05, 0.33))).lerp(MH(t), ease((t - C_HAND - 0.55) / 0.5))), blend=0.2)
kid.hand("L", C_HAND - 0.02, C_MUM + 0.1, lambda t: tuple(kid.root(t) + Vector((0.06, -0.16, kid.hip0 + 0.08))), blend=0.05)
kid.hand("R", T0 - 1, C_BOAT, lambda t: tuple(nk(kid, t) + Vector((0.14, -0.18, 0.02))), blend=0.05); kid.hand("L", T0 - 1, C_BOAT, lambda t: tuple(nk(hero, t) + Vector((0.12, 0.0, 0.0))), blend=0.05)
hero.look(T0 - 1, UPT + 0.6, lambda t: (0.0, -1.6, 1.6)); hero.look(UPT + 0.8, C_SHIP - 0.1, lambda t: (0.3, -2.0, 0.5)); kid.look(T0 - 1, C_SHIP - 0.1, lambda t: (0.2, -2.0, 1.0))
hero.look(C_SHIP, C_SHIP + 0.8, lambda t: (-9, 30, 5)); kid.look(C_SHIP, C_SHIP + 1.0, lambda t: (-9, 30, 5)); hero.look(C_SHIP + 1.2, C_BOAT, lambda t: (0.7, -2.0, 1.1)); kid.look(C_SHIP + 1.45, C_BOAT, lambda t: (0.8, -2.0, 1.0)); hero.look(C_HAND, C_MUM, lambda t: (-1.45, -0.75, 1.05)); kid.look(C_HAND, C_MUM, lambda t: (-1.35, -0.6, 1.4))
for c in (hero, kid):                                                             # treading water: no floor, the legs only kick
    for s, nm in ((1, "L"), (-1, "R")): c.foot(nm, T0 - 1, C_MUM + 1, (lambda c, s: lambda t: tuple(c.root(t) + Vector((s * 0.09, 0.05 + 0.11 * math.sin(t * 8 + s * 1.5 + c.H), c.hip0 * 0.16 + 0.05 * math.cos(t * 8 + s * 1.5)))))(c, s), blend=0.01)
SWIM = empty("SWIM", (0, 0, 0)); solve([hero, kid], T0, nW, parent=SWIM)

# --- actors, part 2: in the boat (boat coordinates: they ride it)
B0 = (math.ceil(C_BOAT * FPS - 1e-6) - 1) / FPS; nB, (mum, hero2, kid2) = actors(B0, SCENE_END, "MUM", "HERO", "KID")
mum.path([(B0, 1.42, 3.02, 0.1), (C_HAND - 0.03, 1.42, 3.02, 0.1), (C_HAND - 0.01, -1.2, 0.36, 0.42), (C_MUM - 0.02, -1.2, 0.36, 0.42), (C_MUM, 0.5, 0.95, 0), (C_ASK + 0.2, 0.52, 0.95, 0), (C_ASK + 0.8, 0.5, 0.86, 0), (SCENE_END, 0.5, 0.86, 0)]); mum.face_lock = hero2.face_lock = kid2.face_lock = [(B0, SCENE_END)]
mum.face_dir([(B0, 180), (C_HAND - 0.03, 180), (C_HAND - 0.01, 305), (C_MUM - 0.02, 305), (C_MUM, 300), (C_ASK, 300), (C_ASK + 0.35, 300), (C_DIDNT + 1.0, 300), (C_DIDNT + 1.5, 340), (SCENE_END, 345)])
mum.hips([(B0, 0.0, 6), (C_HAND - 0.03, 0, 10), (C_HAND - 0.01, 0.1, 22), (C_HAND + 0.9, 0.16, 42), (C_MUM - 0.02, 0.14, 36), (C_MUM, 0.08, 22), (C_ASK + 0.1, 0.08, 12), (C_ASK + 0.6, 0.02, 4), (C_DIDNT + 1.1, 0, 0), (C_DIDNT + 1.6, 0.12, 12), (SCENE_END, 0.1, 9)])
mum.expr([(B0 - 1, "worried"), (C_HAND + 0.3, "effort"), (C_HAND + 1.2, "surprised"), (C_MUM, "relief"), (C_ASK + 0.3, "confused"), (C_DIDNT + 0.75, "surprised"), (C_DIDNT + 1.45, "joy")])
KB_ = Vector((0.06, 0.62, 0)); kid2.path([(B0, *KB_[:2]), (C_MUM, *KB_[:2]), (C_MUM + 0.02, 0.06, 0.62), (C_ASK - 0.05, 0.02, 0.5), (C_ASK + 0.7, -0.02, 0.32), (SCENE_END, -0.02, 0.28)])
kid2.face_dir([(B0, 72), (C_ASK + 0.25, 72), (C_ASK + 0.8, 20), (SCENE_END, 0)]); kid2.hips([(B0, 0, 10), (C_ASK, 0, 8), (C_ASK + 0.6, 0, 0), (C_DIDNT + 0.55, 0.05, 6), (C_DIDNT + 0.85, -0.02, -8), (SCENE_END, 0, -4)])
kid2.expr([(B0 - 1, "relief"), (C_ASK + 0.6, "happy"), (C_DIDNT + 0.5, "happy"), (C_DIDNT + 0.85, "joy")]); kid2.pop(C_DIDNT + 0.85, 0.14)
hero2.path([(B0, -0.92, 0.5), (C_ASK - 0.1, -0.92, 0.5), (C_ASK + 0.65, -0.52, 0.62), (SCENE_END, -0.5, 0.62)]); hero2.face_dir([(B0, 40), (C_ASK, 60), (C_DIDNT, 60), (C_DIDNT + 0.6, 40), (SCENE_END, 20)])
hero2.hips([(B0, 0.04, 10), (C_ASK + 0.8, 0.02, 4), (C_DIDNT - 0.1, 0.0, -2), (C_DIDNT + 0.25, 0.05, 8), (C_DIDNT + 0.6, 0, 0), (SCENE_END, 0.0, 2)]); hero2.expr([(B0 - 1, "tired"), (C_ASK + 0.5, "tired"), (C_ASK + 1.1, "surprised"), (C_DIDNT + 0.05, "neutral"), (C_DIDNT + 0.5, "relief"), (C_DIDNT + 1.3, "happy")])
nb = lambda c, t: c.root(t) + Vector((0, 0, c.hip0 + c.T))
mum.hand("R", B0, C_HAND - 0.02, lambda t: (1.6, 3.4, 1.0), blend=0.02); mum.hand("R", C_HAND, C_MUM - 0.03, lambda t: (-1.6, 0.62, 0.98), blend=0.2)
mum.hand("L", B0, C_HAND - 0.02, lambda t: tuple(nb(mum, t) + Vector((-0.2 + 0.16 * math.sin(t * 10), 0.12, 0.52))), blend=0.02); mum.hand("L", C_HAND, C_MUM - 0.03, lambda t: tuple((nb(mum, t) + Vector((-0.35, -0.1, 0.3 + 0.06 * math.sin(t * 11)))).lerp(MH(t), ease((t - C_HAND - 0.35) / 0.55))), blend=0.05)
for s, nm in ((1, "L"), (-1, "R")):
    mum.hand(nm, C_MUM, C_ASK + 0.35, (lambda s: lambda t: tuple(kid2.root(t) + Vector((-0.1 + 0.02 * s, -0.02 + 0.1 * s, kid2.hip0 + 0.14 + 0.1 * s))))(s), blend=0.01)
    kid2.hand(nm, C_MUM, C_ASK - 0.02, (lambda s: lambda t: tuple(nb(mum, t) + Vector((0.05, 0.08 * s, 0.0))))(s), blend=0.01)
mum.hand("R", C_ASK + 0.7, SCENE_END, lambda t: tuple(nb(kid2, t) + Vector((0.13, 0.04, -0.02))), blend=0.3)
mum.hand("L", C_ASK + 0.65, C_DIDNT, lambda t: tuple(nb(mum, t) + Vector((-0.28, -0.26, -0.05 + 0.03 * math.sin(t * 7)))), blend=0.25)       # "how?"
hero2.hand("L", C_DIDNT + 0.15, C_DIDNT + 0.95, lambda t: tuple(nb(hero2, t) + Vector((0.3, -0.24, 0.0))), blend=0.2); hero2.hand("R", C_DIDNT + 0.15, C_DIDNT + 0.55, lambda t: tuple(nb(hero2, t) + Vector((-0.34, -0.18, 0.02))), blend=0.2)      # a shrug, then he points
UPD = lambda t: ease((t - C_DIDNT - 0.55) / 0.32)
kf = lambda t: Vector((math.sin(kid2._face(t)), -math.cos(kid2._face(t)), 0))
DH = lambda t: kid2.root(t) + kf(t) * 0.19 + Vector((0, 0, 0.5)).lerp(Vector((0.03, -0.02, 0.7 + 0.02 * math.sin(t * 9))), UPD(t))                                                # the duck in his hands: at his belly, then up at us
for s, nm in ((1, "L"), (-1, "R")): kid2.hand(nm, C_ASK, SCENE_END, (lambda s: lambda t: tuple(DH(t) + Vector((s * 0.1, 0.02, 0.02))))(s), blend=0.02)
mum.look(C_HAND, C_MUM - 0.03, lambda t: (-2.3, -0.75, 0.75)); mum.look(C_MUM, C_ASK + 0.2, lambda t: (0.5, -0.5, 0.95)); mum.look(C_ASK + 0.4, C_DIDNT + 0.5, lambda t: tuple(nb(hero2, t) + Vector((0.1, -0.35, 0.2)))); mum.look(C_DIDNT + 0.75, C_DIDNT + 1.7, lambda t: tuple(DH(t) + Vector((0, -0.3, 0)))); mum.look(C_DIDNT + 2.2, SCENE_END, lambda t: (0, -2.4, 1.2))
hero2.look(C_ASK + 0.2, C_DIDNT + 0.25, lambda t: tuple(nb(mum, t) + Vector((-0.1, -0.45, 0.2)))); hero2.look(C_DIDNT + 0.45, C_DIDNT + 1.9, lambda t: tuple(DH(t) + Vector((0, -0.3, 0)))); hero2.look(C_DIDNT + 2.3, SCENE_END, lambda t: (0, -2.4, 1.2)); kid2.look(C_ASK + 0.8, SCENE_END, lambda t: (0.0, -2.4, 1.15))
solve([mum, hero2, kid2], B0, nB, parent=BOAT)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.085, segments=24, ring_count=14); BUN = bpy.context.object; BUN.data.materials.append(pbr("hair", (0.16, 0.06, 0.03), 0.6)); bpy.ops.object.shade_smooth(); BUN.parent = BOAT

_t = open(os.path.join(HERE, "ep", "trap.py")).read(); exec(_t[_t.index("def make_duck"):_t.index("DK = make_duck")]); DK = make_duck(k=1.35); DK.rotation_mode = "XYZ"
# --- spray and rain
M_LIQ = liquid(milk=0.45); SP = Spray("sp", M_LIQ, seed=11, floor=lambda x, y, t: wave(x, y, t), fat=0.6)
SP.burst(T0 + 0.02, 4200, (0.2, 1.1, 0.45), (0, -0.2, 4.4), (0.75, 0.75, 1.5), 0.007, (0.4, 0.35, 0.05), dur=0.3, life=1.8)                        # the hatch blows: a column of water, and them in it
for k in range(9): SP.burst(C_BOAT + 0.1 + 0.17 * k, 420, (0.5 * math.sin(k * 2.1), 4.7 - 0.36 * k, 0.5), (0, -1.6, 2.6), (1.3, 0.7, 0.8), 0.009, (1.4, 0.15, 0.1), dur=0.15, life=1.3)      # the bow punches through the crests
for k in range(4): SP.burst(C_HAND + 0.25 + 0.5 * k, 240, (-1.8, 0.2, 0.35), (-0.6, 0, 1.7), (0.4, 0.8, 0.5), 0.006, (0.05, 0.8, 0.05), dur=0.15, life=1.1)                                        # slap against the side
RN = Spray("rain", M_LIQ, seed=2, g=0, fat=0.0); _nr = 5200; _rp = np.random.default_rng(8).uniform((-4.5, -4, -1), (4.5, 13, 6), (_nr, 3))
def _rain(t):
    v = np.array((-1.6, -0.5, -9.0)); p = _rp + v * (t - T0); p[:, 2] = (p[:, 2] + 1) % 7 - 1; p[:, 0] = (p[:, 0] + 4.5) % 9 - 4.5; k = np.arange(_nr) < _nr * (1 - 0.8 * clamp01((t - C_MUM) / 3)); return p[k], np.tile(v / 9.0, (k.sum(), 1)), np.full(k.sum(), 0.0022)
RN.P = [(np.zeros(_nr),)]; RN.fat = 18.0; RN._sim = _rain


NOW = [T0]


def step(t):
    NOW[0] = t
    if t < C_MUM: wade(sea, hero, t, 0.4); wade(sea, kid, t, 0.4)
    if T0 + 0.02 < t < T0 + 0.35: sea.push(0.2, 1.1, 0.5, 0.03)
    if T0 + 0.4 < t < T0 + 0.6: sea.push(0.2, 1.1, 0.5, -0.03)
    if t > C_HAND: sea.push(-1.85, random.Random(int(t * 24)).uniform(-1, 1.4), 0.25, 0.025)
    sea.step(1 / FPS)


def boat_pose(t):
    if t < C_HAND - 0.01:                                                        # bearing down on us, bow first
        u = (t - C_BOAT) / (C_HAND - C_BOAT); y = lerp(8.4, 4.9, u); z = 0.6 * float(wave(0.4, y - 2, t)) + 0.25; return Vector((0.35, y, z)), (math.radians(-6 + 11 * math.sin(t * 2.7)), math.radians(5 * math.sin(t * 1.9)), math.pi)
    k = 0.55 * CALM(t); return Vector((0, 0, k * float(wave(0, 0, t)) + 0.04)), (math.radians(3.2 * k * 2 * math.sin(t * 1.5)), math.radians(4 * k * 2 * math.sin(t * 1.15 + 1)), 0)


def upd(t):
    tick(t); cp = _cam.location; SP.show(t, cp, 0.8); RN.show(t, cp, 0.9)
    SWIM.location = (0, 0, 0 if t < C_BOAT or C_HAND - 0.01 <= t < C_MUM - 0.01 else -400); inboat = t >= C_HAND - 0.01
    HULL.location = (0, 4.6, 0 if t < C_SHIP - 0.01 else -900); HULL.rotation_euler = (math.radians(14 + 3 * (t - T0)), math.radians(9 + 2 * (t - T0)), 0)
    if t < C_BOAT - 0.01: BOAT.location = (0, 0, -400)
    else: BOAT.location, BOAT.rotation_euler = boat_pose(t)
    show_sea(t); LAMP.rotation_euler = (0.2 * math.sin(t * 2.1), 0.16 * math.sin(t * 1.6 + 0.5), 0); bcn.hide_render = int(t * 2.4) % 2 == 1
    for o in sc.objects:                                                          # hero2 and kid2 only exist once they are aboard
        pass
    if t >= B0:
        i = int(round(t * FPS)) - mum.F0; j = mum.frames[max(0, min(len(mum.frames) - 1, i))]; BUN.location = j["head"] + j["up"] * (mum.r * 1.12)
    ABO.location = (0, 0, 0 if t >= C_MUM - 0.01 else -400)
    if t < C_BOAT: p = kid.root(t) + Vector((0.24, -0.2, kid.hip0 + kid.T + 0.02)); w = Vector((p.x, p.y, 0)); DK.parent = None; DK.location = (w.x, w.y, float(wave(w.x, w.y, t)) + 0.02 + 0.5 * math.exp(-((t - UPT - 0.2) / 0.22) ** 2)); DK.rotation_euler = (0.2 * math.sin(t * 3), 0.2 * math.sin(t * 2.3), -1.3)
    elif t < C_MUM - 0.01: DK.parent = SWIM; DK.location = tuple(kid.root(t) + Vector((0.12, -0.2, kid.hip0 - 0.02))); DK.rotation_euler = (0, -0.3, -1.6)
    else: DK.parent = BOAT; DK.location = DH(t) if t >= C_ASK - 0.01 else Vector((-0.02, 0.2, 0.06)); DK.rotation_euler = (0.05 * math.sin(t * 9), 0.1 * math.sin(t * 5), -math.pi / 2 + 0.25 * math.sin(t * 2.2))
    d = clamp01((t - C_MUM) / (SCENE_END - C_MUM)); DAWN.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 1.6 * d if inboat else 0
    fl = 6 if any(0 <= t - q < 0.08 or 0.13 < t - q < 0.17 for q in (UPT + 0.05, C_SHIP + 1.4, C_BOAT + 0.7)) else 1; MOON.data.energy = 0.55 * fl
    WARM.data.energy = (70 + 60 * d) if t >= C_MUM - 0.01 else 0; FILL.location = (-2.5, -3.0, 2.6); FILL.data.energy = 60 if t < C_MUM else 45
    if C_BOAT - 0.01 <= t < C_HAND - 0.01:
        s_ = BOAT.location + Vector((-0.35, -3.6, 1.9)); SPOT.location = s_; SPOT.data.energy = 1150; q = Vector((0.9 * math.sin((t - C_BOAT) * 2.4) - 0.2, -1.0, 0.6)); SPOT.rotation_euler = (q - s_).to_track_quat("-Z", "Y").to_euler()
    elif t < C_MUM - 0.01 and t >= C_HAND - 0.01:
        SPOT.location = (0.6, 1.9, 3.2); SPOT.data.energy = 700; SPOT.rotation_euler = (Vector((-1.95, 0.25, 0.75)) - Vector((0.6, 1.9, 3.2))).to_track_quat("-Z", "Y").to_euler()
    else: SPOT.data.energy = 0
    for e, x, y in FAR: e.location = (x, y, (0 if inboat else -50) + 0.7 * float(wave(x, y, t))); e.rotation_euler = (0.1 * math.sin(t + x), 0.12 * math.sin(t * 0.8 + y), x)
    RS.location.z = 0 if inboat else -100
    M_LAMPF.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 60 if t < C_HAND else 8
    HAZE.inputs[2].default_value = (0.03 + 0.05 * d, 0.055 + 0.02 * d, 0.08, 1); sc.world.mist_settings.start = 6; sc.world.mist_settings.depth = 160
    PLATE = C_SHIP - 0.01 <= t < C_BOAT - 0.01; sc.render.film_transparent = PLATE; SKY.hide_render = DAWN.hide_render = PLATE; HAZE.mute = PLATE                 # this shot goes over the ship plate


ABO = empty("ABOARD", (0, 0, 0)); ABO.parent = BOAT
for o in list(sc.objects):
    if o.parent == BOAT and (o.name.startswith("HERO_") or o.name.startswith("KID_")): o.parent = ABO
UPDATERS.append(upd)
hw = lambda t: float(wave(*wxy(t)[:2], t))
zc = lambda x, y, t, up, lo: max(lo, float(wave(x, y, t)) + up)                          # the lens rides the swell, never under it
from mathutils import Euler
def B2(*p): l, r = boat_pose(NOW[0]); return l + Euler(r, "XYZ").to_matrix() @ Vector(p)          # the boat as it is in THIS frame
shot(T0, lambda t, u: (Vector((-0.6 + 0.12 * u, -1.35 + 0.25 * u, zc(-0.6, -1.3, t, 0.3, 0.3))) + hh(t, 0.02), (0.22, 1.1, hw(t) + 0.55 - 0.15 * u), 16 + 4 * u, -6 + 4 * u))                              # at the surface: it erupts, they gasp
shot(C_SHIP, lambda t, u: (Vector((0.95, -1.3, 1.15)) + hh(t, 0.01), (0.25, 4.0, 1.3), 22 - 1.5 * u, 2))                                                                                                     # behind them, small: the whole ship going (over the ship plate)
shot(C_BOAT, lambda t, u: (Vector((-0.55, -1.0, zc(-0.55, -1.0, t, 0.35, 0.4))) + hh(t, 0.03), (0.2, 5.0, 1.45), 19 - 2 * u, -7 + 3 * u))                                                                    # their eyes: a wall of orange over the crest, the light finds us
shot(C_HAND, lambda t, u: (Vector((-2.5 + 0.1 * u, -1.75 + 0.2 * u, zc(-2.5, -1.7, t, 0.4, 0.85))) + hh(t, 0.014), (-1.86, 0.32, 0.92), 15.5 + 2.5 * u, 6 - 3 * u))                                                # along the hull: up out of the black water, hand to hand
shot(C_MUM, lambda t, u: (B2(1.12 - 0.08 * u, -0.72, 1.2), B2(0.26, 0.78, 0.98), 18 + 4 * u, 3))                                                                                                              # the hug
shot(C_ASK, lambda t, u: (B2(0.0, -2.1 + 0.12 * u, 1.3), B2(-0.03, 0.6, 1.05), 19.5 + 1.5 * u, 2))                                                                                                            # all three, the lantern, the others out there
shot(C_DIDNT, lambda t, u: (B2(0.05 - 0.04 * u, -1.95 + 0.42 * ease(u * 1.6), 1.12), B2(-0.04, 0.5, 1.02), 18.5 + 1.0 * u, -2))                                                                                    # the duck, held out into the lens
run(step, T0)
