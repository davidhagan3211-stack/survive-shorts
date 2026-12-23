# SCENE 3: the false victory. The stairs of v4, the exit chained, the water climbing the steps; the duck shows the way.
C_RISE, C_DUCK, C_DRIFT, C_PULL, C_FOLLOW = snap(S0[16] - 0.12, S0[17] - 0.1, S0[18] - 0.1, S0[19] - 0.1, S0[20] - 0.12)
T0, SCENE_END = [math.ceil(q_ * 24 - 1e-6) / 24 for q_ in (S0[15] - 0.22, S0[22] + 0.32)]
C_BREATH, C_SINK = snap(S0[21] - 0.12, S0[22] - 0.02)
from rig import pchip as _pc
TOP = NST * RISE; LY = YC + NST * RUN                                 # the landing: height, front edge
wy = lambda y, z: S2W((0, y, z)).z
_L = [(T0, wy(YC + 0.6, 2 * RISE)), (C_RISE, wy(YC + 1.2, 4 * RISE)), (C_DUCK, wy(LY - 0.15, 8 * RISE)), (C_DRIFT, wy(LY, TOP + 0.1)), (C_PULL, wy(LY, TOP + 0.3)), (C_FOLLOW, wy(LY, TOP + 0.5)), (C_BREATH, wy(LY, TOP + 0.74)), (SCENE_END + 0.5, wy(LY, TOP + 0.84))]
lvl = _pc([a for a, b in _L], [b for a, b in _L])
# a deeper landing than the v4 staircase: room to be trapped in
YB, YT = YT, 13.55; hide("st_back", "deck_sign", "DECK 6")
for sx in (-1, 1): box("ld_wall", (0.08, YT - YB, HS_TOP), (sx * 1.14, (YB + YT) / 2, HS_TOP / 2), M_PAPERW, ROOT); box("ld_wains", (0.02, YT - LY, 0.95), (sx * 1.09, (LY + YT) / 2, TOP + 0.475), M_PANEL, ROOT); cyl("ld_rail", 0.025, YT - LY - 0.9, (sx * 1.02, (LY + 0.9 + YT) / 2, TOP + 0.95), M_BRASS, rot=(math.pi / 2, 0, 0), parent=ROOT)
box("ld_floor", (Wd, YT - YB, TOP), (0, (YB + YT) / 2, TOP / 2), M_STAIR, ROOT); box("ld_ceil", (Wd, YT - YB, 0.04), (0, (YB + YT) / 2, HS_TOP), M_CEIL, ROOT); box("ld_back", (Wd, 0.08, HS_TOP), (0, YT, HS_TOP / 2), M_PAPERW, ROOT)
box("ld_sign", (0.9, 0.04, 0.28), (0, YT - 0.1, TOP + 2.25), pbr("dsign2", (0.05, 0.1, 0.35), 0.4), ROOT); text("DECK 6", (0, YT - 0.13, TOP + 2.25), 0.15, pbr("dtext2", (0.95, 0.95, 0.9), 0.4, emit=(1, 1, 0.95), estr=2), ROOT, rot=(math.pi / 2, 0, 0))
# the chained door: two leaves, a chain in loops, a padlock; behind the wired glass a far, cold light (air is right there)
hide("deckdoor"); DY = YT - 0.08; M_DD = pbr("ddoor2", (0.34, 0.38, 0.42), 0.4, metal=0.6)
RATTLE = empty("rattle", (0, DY, TOP), parent=ROOT)
for sx in (-1, 1):
    bevel(box("dleaf", (0.47, 0.05, 1.98), (sx * 0.24, 0, 1.0), M_DD, RATTLE), 0.01, 2); box("dglass", (0.2, 0.056, 0.42), (sx * 0.24, 0, 1.45), pbr("dglass", (0.1, 0.2, 0.28), 0.1, emit=(0.35, 0.6, 0.9), estr=1.4), RATTLE)
    cyl("dbar", 0.02, 0.5, (sx * 0.09, -0.07, 1.02), M_STEEL, parent=RATTLE, verts=16)
M_CHAIN = pbr("chain", (0.62, 0.63, 0.66), 0.28, metal=1.0); CH = []
for k in range(26):
    a = k / 25 * 4 * math.pi; bpy.ops.mesh.primitive_torus_add(major_radius=0.032, minor_radius=0.0095, major_segments=16, minor_segments=8); o = bpy.context.object; o.data.materials.append(M_CHAIN)
    o.parent = RATTLE; o.scale = (1.35, 0.85, 1); o.location = (0.13 * math.cos(a), -0.1 - 0.022 * math.sin(a * 2), 0.98 + 0.13 * math.sin(a) - 0.02 * (k % 3)); o.rotation_euler = (math.pi / 2 * (k % 2), a, 0.3); CH.append((o, o.location.copy(), k))
LOCK = empty("lock", (0.0, -0.14, 0.86), parent=RATTLE); bevel(box("lockb", (0.11, 0.045, 0.1), (0, 0, -0.05), M_BRASS, LOCK), 0.012, 3)
bpy.ops.mesh.primitive_torus_add(major_radius=0.035, minor_radius=0.009, rotation=(math.pi / 2, 0, 0)); _o = bpy.context.object; _o.data.materials.append(M_CHAIN); _o.parent = LOCK; _o.location = (0, 0, 0.01)
box("keyh", (0.014, 0.004, 0.03), (0, -0.024, -0.05), M_INK, LOCK)
for k, (m, L, i) in enumerate(PANELS): L.data.energy = 0; m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0
for m, L, y in SCONCES: L.data.energy = 0; m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0
WELL = [o for o in sc.objects if o.type == "LIGHT" and o.data.type == "AREA" and abs(o.location.y - (YC + 1.6)) < 0.05][0]
REDL = light("POINT", (0.7, LY - 0.6, 3.5), 60, (1.0, 0.1, 0.05), size=0.1, parent=ROOT); cyl("beac", 0.07, 0.1, (0.85, LY - 0.5, HS_TOP - 0.12), M_ALARM, parent=ROOT, verts=20)
COLD = light("AREA", (0, DY - 0.12, TOP + 1.45), 10, (0.5, 0.75, 1.0), size=0.5, rot=(math.radians(90), 0, 0), parent=ROOT)
# the service hatch low in the side wall: a black mouth, half under water, a stencilled arrow. The current goes in there.
HX, HY, HZ = -1.075, LY + 0.62, TOP + 0.36
HATL = light("POINT", (HX + 0.3, HY - 0.5, TOP + 1.1), 7, (0.3, 0.85, 0.8), size=0.1, parent=ROOT)
box("hatch_hole", (0.03, 0.66, 0.6), (HX - 0.005, HY, HZ), pbr("hole", (0.004, 0.006, 0.007), 0.9), ROOT)
for dy in (-0.36, 0.36): box("hatch_f", (0.05, 0.06, 0.72), (HX, HY + dy, HZ), M_STEEL, ROOT)
for dz in (-0.33, 0.33): box("hatch_f", (0.05, 0.72, 0.06), (HX, HY, HZ + dz), M_STEEL, ROOT)
_p = empty("panel_off", (HX + 0.05, HY - 0.44, HZ), (0, 0, math.radians(200)), ROOT); box("hatch_panel", (0.03, 0.62, 0.6), (0, 0.31, 0), pbr("hpanel", (0.62, 0.5, 0.12), 0.45, metal=0.3), _p)
text("CREW", (HX + 0.05, HY, HZ + 0.47), 0.12, pbr("stencil", (0.9, 0.75, 0.15), 0.5, emit=(1, 0.8, 0.2), estr=0.6), ROOT, rot=(math.pi / 2, 0, math.pi / 2))
PULL = Vector((HX + 0.1, HY, 0))

# --- the duck: a real little character prop (rounder than the v4 blocks, same yellow, same size on screen)
def make_duck(name="RD", k=1.0, parent=None):
    e = empty(name, (0, 0, 0), parent=parent)
    def ball(r, loc, sc_, m):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=16, radius=r * k, location=[c * k for c in loc]); o = bpy.context.object; o.scale = sc_; o.data.materials.append(m); bpy.ops.object.shade_smooth(); o.parent = e; return o
    beak = pbr("beak2", (0.95, 0.36, 0.03), 0.35, coat=0.5); dy = pbr("duckY", (1.0, 0.66, 0.01), 0.3, coat=0.7, emit=(1.0, 0.5, 0.0), estr=0.14)
    ball(0.085, (0, 0, 0.035), (1.25, 0.95, 0.8), dy); ball(0.055, (0.07, 0, 0.125), (1, 1, 1), dy); ball(0.03, (0.125, 0, 0.118), (1.1, 0.95, 0.4), beak); ball(0.04, (-0.1, 0, 0.075), (1.1, 0.7, 0.6), dy)
    for s in (-1, 1): ball(0.011, (0.108, s * 0.03, 0.142), (1, 1, 1), M_INK); ball(0.05, (-0.02, s * 0.072, 0.05), (1.1, 0.35, 0.6), dy)
    return e


DK = make_duck(k=1.35); DK.rotation_mode = "XYZ"
_D = [(T0, 0.35, LY - 1.9), (C_DUCK - 0.6, 0.42, LY - 0.75), (C_DUCK, 0.32, LY - 0.42), (C_DUCK + 0.9, 0.28, LY - 0.3), (C_DRIFT + 0.4, 0.22, LY + 0.1), (C_DRIFT + 1.3, -0.15, HY - 0.25), (C_PULL, -0.45, HY - 0.12), (C_PULL + 1.5, -0.74, HY - 0.03), (C_FOLLOW, -0.93, HY), (C_FOLLOW + 1.0, -1.3, HY), (SCENE_END + 1, -1.9, HY)]
dx_, dy_ = _pc([a for a, b, c in _D], [b for a, b, c in _D]), _pc([a for a, b, c in _D], [c for a, b, c in _D])
dw = lambda t: Vector((dx_(t), S2W((0, dy_(t), 0)).y - 0.0, 0))
def duck_ship(t):
    y = dy_(t); return Vector((dx_(t), y, (lvl(t) - y * ST) / CT))

# --- actors
n, (hero, kid) = actors(T0, SCENE_END, "HERO", "KID")
LZ = TOP; HP = (-0.2, YT - 0.55); KP = (-0.72, YT - 1.0)
hero.path([(T0, *HP, LZ), (C_RISE + 0.1, *HP, LZ), (C_RISE + 0.7, 0.36, YT - 0.4, LZ), (C_PULL + 1.2, 0.36, YT - 0.4, LZ), (C_FOLLOW, 0.24, YT - 0.4, LZ), (C_FOLLOW + 0.9, -0.3, HY + 0.08, LZ), (C_BREATH, -0.5, HY + 0.06, LZ), (C_SINK, -0.52, HY + 0.06, LZ + 0.05), (SCENE_END, -0.72, HY + 0.04, LZ - 0.95)])
kid.path([(T0, *KP, LZ), (C_RISE + 0.2, *KP, LZ), (C_RISE + 0.7, -0.34, YT - 0.42, LZ), (C_DRIFT + 0.2, -0.34, YT - 0.42, LZ + 0.04), (C_DRIFT + 0.9, -0.2, YT - 0.6, LZ + 0.1), (C_PULL, -0.34, YT - 0.42, LZ + 0.2), (C_FOLLOW - 0.03, -0.4, YT - 0.45, LZ + 0.32), (C_FOLLOW + 0.01, 0.64, YT - 0.4, LZ + 0.42), (C_FOLLOW + 0.3, 0.6, YT - 0.42, LZ + 0.5), (C_FOLLOW + 0.9, 0.24, HY + 0.12, LZ + 0.5), (C_BREATH, 0.05, HY + 0.1, LZ + 0.48), (C_SINK, 0.03, HY + 0.1, LZ + 0.53), (SCENE_END, -0.17, HY + 0.08, LZ - 0.45)])
hero.face_dir([(T0, 180), (C_RISE, 180), (C_RISE + 0.45, -5), (C_PULL + 0.9, -5), (C_PULL + 1.4, -40), (C_FOLLOW + 0.2, -70), (C_BREATH - 0.1, -85), (C_BREATH + 0.2, -30), (C_SINK, -30), (SCENE_END, -80)]); hero.face_lock = [(T0, SCENE_END)]
kid.face_dir([(T0, 60), (C_RISE, 40), (C_RISE + 0.5, 10), (C_DRIFT, 10), (C_DRIFT + 0.5, 340), (C_FOLLOW, 320), (C_BREATH - 0.1, 285), (C_BREATH + 0.2, 335), (C_SINK, 335), (SCENE_END, 280)]); kid.face_lock = [(T0, SCENE_END)]
hero.hips([(T0, 0.04, 10), (T0 + 0.25, 0.1, -9), (T0 + 0.5, 0.03, 14), (T0 + 0.75, 0.12, -11), (T0 + 1.0, 0.03, 14), (T0 + 1.3, 0.12, -10), (C_RISE - 0.1, 0.02, 4), (C_RISE + 0.4, 0.0, -6), (C_DUCK, 0.0, -4), (C_DRIFT + 0.6, 0.0, 6), (C_PULL + 0.5, 0.04, 10), (C_PULL + 1.1, 0.0, 0), (C_FOLLOW + 0.4, 0.04, 16), (C_BREATH, 0.0, 8), (C_SINK - 0.1, -0.03, -10), (C_SINK + 0.12, 0, 30), (SCENE_END, 0, 60)])
kid.hips([(T0, 0, 0), (C_DRIFT + 0.5, 0.0, 16), (C_PULL, 0, 6), (C_FOLLOW, 0, 0), (C_FOLLOW + 0.4, 0, 12), (SCENE_END, 0, 12)]); kid.calm = [(C_DRIFT, SCENE_END)]
hero.pop(C_BREATH + 0.35, 0.16); kid.pop(C_BREATH + 0.45, 0.16); hero.shake(T0 + 0.1, C_RISE - 0.3, 0.014); hero.pop(C_RISE + 0.45, 0.12); hero.pop(C_PULL + 1.0, 0.16)
hero.expr([(T0 - 1, "effort"), (C_RISE - 0.35, "surprised"), (C_RISE + 0.05, "terrified"), (C_RISE + 1.2, "scared"), (C_DUCK, "sad"), (C_DUCK + 0.8, "confused"), (C_DRIFT + 0.8, "confused"), (C_PULL + 0.3, "surprised"), (C_PULL + 1.35, "determined"), (C_FOLLOW + 0.9, "determined"), (C_BREATH + 0.05, "surprised"), (C_SINK - 0.08, "effort")])
kid.expr([(T0 - 1, "worried"), (T0 + 0.8, "scared"), (C_RISE + 0.3, "terrified"), (C_DUCK, "scared"), (C_DUCK + 0.9, "sad"), (C_DRIFT + 0.35, "surprised"), (C_DRIFT + 1.2, "worried"), (C_PULL + 1.3, "surprised"), (C_FOLLOW + 0.4, "scared"), (C_FOLLOW + 1.1, "worried"), (C_BREATH + 0.15, "surprised"), (C_SINK - 0.05, "effort")])
rat = lambda t: 0.03 * math.sin((t - T0) * 12.5) * (1 if t < C_RISE - 0.3 else 0)
for s, nm in ((1, "L"), (-1, "R")):
    hero.hand(nm, T0 - 1, C_RISE - 0.25, (lambda s: lambda t: (-s * 0.09, DY - 0.1 + rat(t), TOP + 1.06))(s), blend=0.15, pole=(-s, -0.4, -0.8))
    hero.hand(nm, C_RISE + 0.5, C_DUCK + 0.3, (lambda s: lambda t: (hero.root(t).x + s * 0.4, YT - 0.1, TOP + 0.95))(s), blend=0.2, normal=(0, -1, 0))      # back pressed to the door
nk = lambda c, t: c.root(t) + Vector((0, 0, c.hip0 + c.T))
hero.hand("R", C_PULL + 1.0, C_FOLLOW - 0.1, lambda t: tuple(nk(hero, t) + (Vector((HX, HY, HZ)) - nk(hero, t)).normalized() * 0.48), blend=0.18)                  # there!
hero.hand("L", C_FOLLOW + 0.15, SCENE_END, lambda t: tuple(nk(kid, t) + Vector((0, 0.05, -0.18))), blend=0.2)
hero.hand("R", C_FOLLOW + 0.4, SCENE_END, lambda t: (HX + 0.08, HY + 0.3, HZ + 0.32), blend=0.3)
kid.hand("R", C_DRIFT + 0.2, C_PULL - 0.1, lambda t: tuple(nk(kid, t) + (duck_ship(t) - nk(kid, t)).normalized() * 0.34), blend=0.2)                               # reaching for it: too far
kid.hand("L", C_RISE + 0.6, C_FOLLOW, lambda t: tuple(hero.root(t) + Vector((-0.12, -0.08, hero.hip0 + 0.1))), blend=0.2)                                             # holding on to his shirt
for s, nm in ((1, "L"), (-1, "R")): kid.hand(nm, C_FOLLOW + 0.25, SCENE_END, (lambda s: lambda t: tuple(nk(hero, t) + Vector((0.02, 0.08 * s, 0.02))))(s), blend=0.15)
hero.look(T0 - 0.5, C_RISE + 0.08, lambda t: (0.75, YT - 1.1, TOP + 1.2)); kid.look(T0, C_RISE + 0.02, lambda t: (0, DY, TOP + 0.95)); kid.look(C_RISE + 0.08, C_DUCK + 0.2, lambda t: (0.1, LY - 0.9, TOP - 0.4)); hero.look(C_RISE + 0.35, C_DUCK + 0.2, lambda t: (0.1, LY - 0.9, TOP - 0.5))
for c in (hero, kid): c.look(C_DUCK + 0.45, C_FOLLOW + 0.3, lambda t: tuple(duck_ship(t))); c.look(C_FOLLOW + 0.4, C_BREATH - 0.1, lambda t: (HX + 0.1, HY - 0.75, HZ + 0.35)); c.look(C_BREATH + 0.1, C_SINK, lambda t: (-0.2, LY - 0.4, TOP + 1.35))
for c in (hero, kid):                                                   # chest deep: the water carries them, the legs tread
    for s, nm in ((1, "L"), (-1, "R")): c.foot(nm, C_FOLLOW + 0.25, SCENE_END + 1, (lambda c, s: lambda t: tuple(c.root(t) + Vector((s * 0.05 + 0.1 * math.sin(t * 8 + s * 1.5), s * 0.07, c.hip0 * 0.12 + 0.05 * math.cos(t * 8 + s * 1.5)))))(c, s), blend=0.2)
solve([hero, kid], T0, n)

# --- water
M_SEA, tick = water_material("trapsea", deep=(0.025, 0.115, 0.12), trans=0.35)
ys0, ys1 = S2W((0, YC - 4.6, 0)).y, S2W((0, YT, 0)).y + 0.35
sea = Sea(-1.1, 1.1, ys0, ys1, 0.04); sea.mesh("sea", M_SEA); M_LIQ = liquid(milk=0.4)
SP = Spray("sp", M_LIQ, seed=9, floor=lambda x, y, t: np.full_like(x, lvl(t)), walls=[(0, 1.08, -1, 0.3), (0, -1.08, 1, 0.3)], fat=0.7)
for k in range(int((C_FOLLOW - C_RISE) / 0.55)):                        # each surge slaps the next riser
    tk = C_RISE + 0.55 * k; SP.burst(tk, 260, (0.3 * math.sin(k * 2.3), S2W((0, min(LY + 0.1, YC + 1.2 + 0.28 * k), 0)).y, lvl(tk) + 0.02), (0, 0.5, 1.5), (0.7, 0.35, 0.5), 0.005, (0.8, 0.05, 0.02), dur=0.12)
SP.burst(C_SINK + 0.1, 900, (-0.5, S2W((0, HY, 0)).y, lvl(C_SINK) + 0.02), (0, 0, 1.9), (0.8, 0.8, 0.6), 0.006, (0.25, 0.25, 0.02), dur=0.22)
LEAK = [Spray(f"leak{k}", M_LIQ, seed=20 + k, floor=lambda x, y, t: np.full_like(x, lvl(t)), fat=0.8) for k in range(1)]
LEAK[0].jet(T0 - 0.5, SCENE_END, 2600, tuple(S2W((0.98, LY - 1.9, 2.9))), (-1.6, 0.2, 0.2), (0.22, 0.15, 0.15), 0.0035, (0.01, 0.12, 0.02), life=1.0)      # a seam in the wall has opened
FLO = [Float(bevel(box("t_jacket", (0.42, 0.34, 0.13), (0, 0, 0), M_ORANGE), 0.05), 0.6, ys1 - 2.6, spin=0.2, drift=(0, 0.16), ph=1), Float(box("t_book", (0.22, 0.16, 0.03), (0, 0, 0), pbr("bk", (0.15, 0.25, 0.55), 0.5)), -0.5, ys1 - 2.2, spin=0.5, drift=(0.02, 0.12), ph=2),
       Float(suitcase("t_case", M_CASE, M_STEEL, M_INK, box, cyl), -0.85, ys1 - 4.6, -0.02, (math.pi / 2, 0, 0.6), 0.1, (0, 0.05), 3.0), Float(cyl("t_bottle", 0.035, 0.24, (0, 0, 0), pbr("botl", (0.1, 0.4, 0.2), 0.1, trans=0.6), verts=16), -0.8, ys1 - 1.9, rot=(math.pi / 2, 0, 0), spin=0.7, drift=(0.03, 0.08), ph=4)]


def step(t):
    L_ = lvl(t); sea.chop(0.02 if t < C_DUCK else 0.02)
    if int(t * FPS) % 13 == 0 and t < C_DRIFT:
        for x in np.linspace(-0.9, 0.9, 7): sea.push(x, S2W((0, LY - 1.2, 0)).y, 0.25, 0.05)          # the surge up the stairwell
    for c in (hero, kid): wade(sea, c, t, L_)
    sea.push(1.0 - 0.45, S2W((0, LY - 1.85, 0)).y, 0.12, -0.02)
    if t > C_DRIFT: sea.push(HX + 0.12, S2W((0, HY, 0)).y, 0.16, -0.03 * clamp01((t - C_DRIFT) / 1.5))      # the water dips where it is swallowed
    sea.step(1 / FPS, drift=(0, 0.3) if t < C_DRIFT else (-0.55, 0.1))


def upd(t):
    L_ = lvl(t); tick(t); sea.show(L_); cp = _cam.location; SP.show(t, cp, 0.7); LEAK[0].show(t, cp, 0.7)
    for f in FLO: f.put(t, T0, sea, L_)
    d = duck_ship(t); w = S2W(d); DK.location = (w.x, w.y, L_ + sea.at(w.x, w.y) - 0.015); v = Vector((dx_(t + 0.1) - dx_(t - 0.1), dy_(t + 0.1) - dy_(t - 0.1)))
    turn = clamp01((t - C_DRIFT) / 0.8); DK.rotation_euler = (0.12 * math.sin(t * 3.1), 0.1 * math.sin(t * 2.4 + 1), lerp(-math.pi / 2 + 0.35 * math.sin(t * 0.9), math.atan2(v.y, v.x) - (2 * math.pi if math.atan2(v.y, v.x) > 0.5 else 0), turn))
    if t < C_RISE - 0.3: RATTLE.location = (0.006 * math.sin(t * 37), DY + 0.35 * rat(t), TOP)
    LOCK.rotation_euler = (0.25 * math.sin(t * 9), 0.5 * math.sin(t * 7.5) * (1 if t < C_RISE else 0.2), 0)
    for o, l, k in CH: o.location = l + Vector((0, 0.5 * rat(t), 0.006 * math.sin(t * 30 + k) * (1 if t < C_RISE else 0.1)))
    r = random.Random(int(t * 24)).random(); k = 1.0 if t < C_RISE + 0.6 else (0.75 if r > 0.25 else 0.15); fade = 1 - 0.45 * clamp01((t - C_DRIFT) / 2)
    WELL.data.energy = 62 * k * fade; REDL.data.energy = 25 + 70 * max(0, math.sin(t * 7.0)) ** 2; M_ALARM.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 2 + 14 * max(0, math.sin(t * 7.0)) ** 2
    HAZE.inputs[2].default_value = (0.05, 0.03, 0.03, 1)


UPDATERS.append(upd)
WZ = lambda t, y: (lvl(t) - y * ST) / CT                             # ship z of the water at ship y
shot(T0, lambda t, u: (Vector((0.98, YT - 0.62 - 0.1 * u, TOP + 1.22)) + hh(t, 0.014), (-0.2, YT - 0.52, TOP + 1.05), 14 + 1.5 * u, 7 - 3 * u))                                       # his whole weight on the chain, the kid watching
shot(C_RISE, lambda t, u: ((0.5, LY - 1.75 + 0.25 * u, 3.75), (0.0, YT - 1.25, TOP + 0.1), 14.5 + 1.5 * u, 6 - 3 * u))                                               # from above the stairs: the steps vanish under them
shot(C_DUCK, lambda t, u: ((0.5 - 0.1 * u, LY - 1.3 + 0.12 * u, WZ(t, LY - 1.3) + 0.15), (-0.02, YT - 0.5, TOP + 0.72), 18 + 1.5 * u, 3 + 2 * u))                      # the duck's eye level: the toy big, them small behind it
shot(C_DRIFT, lambda t, u: ((0.88, LY - 0.95, TOP + 1.3), (-0.32, HY + 0.3, TOP + 0.62), 12.5 + 1.0 * u, -4))                                                          # side on: it slides away from the small hand toward the black hole
shot(C_PULL, lambda t, u: ((-0.5, LY - 0.62, TOP + 0.9), (-0.1, YT - 0.42, TOP + 0.74), 13 + 2.5 * u, 6 - 4 * u))                                                 # from the mouth of the hatch: the duck comes at us, he understands
shot(C_FOLLOW, lambda t, u: ((0.0 - 0.15 * u, LY - 0.75, WZ(t, LY - 0.75) + 0.3), (0.12 - 0.35 * u, HY + 0.1, TOP + 1.08), 14.5, 4))                                       # low in profile: chest deep, the kid on his back
shot(C_BREATH, lambda t, u: ((-0.12, LY - 0.35, WZ(t, LY - 0.35) + 0.2), (-0.14, HY + 0.08, TOP + 1.2 - 0.25 * ease((t - C_SINK) / 0.3)), 13.2 + 2 * u, -4))                  # two faces, one breath, gone
run(step, T0)
