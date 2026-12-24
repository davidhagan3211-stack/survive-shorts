# SCENE 1: his cabin floods (hook -> the door swings open). The set is the v4 cabin, dressed as another room.
T0, SCENE_END = [math.ceil(q_ * 24 - 1e-6) / 24 for q_ in (0.0, S0[8] - 0.12)]   # the corridor act starts just before "The lights keep dying"
C_EXT, C_DOOR, C_CRAZY, C_WAIT, C_CHIN, C_EVEN, C_OPEN = snap(S0[1] - 0.12, min(S0[2] - 0.2, (math.ceil((S0[1] - 0.12) * 24 - 1e-6) + 49) / 24 - 0.001), S0[3] - 0.1, S0[4] - 0.12, S0[5] - 0.15, S0[6] - 0.1, S0[7] - 0.1)
from rig import pchip as _pc
_L = [(0, -0.12), (C_EXT, 0.1), (C_DOOR, 0.42), (C_CRAZY, 0.72), (C_WAIT, 0.86), (C_CHIN, 1.04), (C_EVEN, 1.21), (C_OPEN, 1.23), (C_OPEN + 0.9, 1.12), (SCENE_END + 1, 1.05)]
lvl = _pc([a for a, b in _L], [b for a, b in _L])
WIN = Vector((-4.0, 0.02, 1.5))

# --- redress
hide("port2", "port2_ring"); recolor(("throw",), pbr("throwb", (0.05, 0.2, 0.42), 0.85)); recolor(("curt",), stripes("curtb", (0.75, 0.6, 0.36), (0.6, 0.45, 0.24), 26.0, 0.85, "X", 0.6))
recolor(("c_back", "c_side"), pbr_tex("cabwallw", "plaster_wall", 0.9, (0.66, 0.58, 0.46)))
for o in sc.objects:
    if o.name.split(".")[0] in ("porthole", "port_ring"): o.scale = (1.45, 1.45, 1.0); o.location = (WIN.x - 0.03, WIN.y, WIN.z)
    if o.type == "LIGHT" and o.location.x < -2.9 and o.location.y > 1.8: o.data.energy = 0
for k, (m, L, i) in enumerate(PANELS): L.data.energy = 0; m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0
for m, L, y in SCONCES: L.data.energy = 0; m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0
picture = S(empty("pic", (-2.35, 2.03, 1.62), (0, 0.12, math.pi / 2))); bevel(box("fr2", (0.03, 0.62, 0.46), (0, 0, 0), M_FRAME, parent=picture), 0.01, 2); box("art2", (0.036, 0.52, 0.36), (0, 0, 0), M_ART[0], parent=picture)
DLAMP = S(empty("dlamp", (-2.7, 1.25, 2.27))); cyl("dcord", 0.006, 0.2, (0, 0, -0.1), M_INK, parent=DLAMP); cyl("dshade", 0.095, 0.11, (0, 0, -0.24), M_SHADE, parent=DLAMP)
DL = light("POINT", (0, 0, -0.32), 42, (1.0, 0.72, 0.42), size=0.08, parent=DLAMP)
picture.parent = ROOT; DLAMP.parent = ROOT
CORR = light("AREA", (0.1, 1.2, 2.2), 0, (1.0, 0.3, 0.16), size=0.8, parent=ROOT)
STORM = light("AREA", tuple(WIN + Vector((0.15, 0, 0))), 70, (0.5, 0.72, 1.0), size=0.6, rot=(0, -math.pi / 2, 0), parent=ROOT)
RIM = light("AREA", (-1.5, -1.1, 2.1), 16, (0.35, 0.75, 0.85), size=0.9, rot=(math.radians(35), math.radians(25), 0), parent=ROOT)
for o in (DOOR,): o.rotation_euler = (0, 0, 0)

# --- the actor
n, (hero,) = actors(T0, SCENE_END, "HERO")
BY = 0.98
hero.path([(0, -2.95, BY), (0.24, -2.95, BY), (0.55, -3.08, BY + 0.2, 0.14), (C_EXT, -3.05, BY + 0.18, 0.12), (C_EXT + 0.6, -2.2, 0.5), (C_DOOR - 0.3, -1.66, 0.42), (C_CRAZY, -1.66, 0.42), (C_CRAZY + 0.7, -1.4, 0.42), (C_EVEN, -1.4, 0.42, 0.02),
           (C_EVEN + 0.9, -1.55, 0.4, 0.06), (C_OPEN + 0.1, -1.5, 0.42, 0.14), (C_OPEN + 0.8, -1.0, 0.44, 0.1), (SCENE_END, -0.35, 0.5)])
hero.face_dir([(0, 30), (0.3, 20), (0.9, 40), (1.5, 90), (C_CRAZY + 0.05, 90), (C_CRAZY + 0.6, 285), (C_WAIT, 285), (C_CHIN, 310), (C_OPEN - 0.05, 320), (C_OPEN + 0.5, 440), (SCENE_END, 450)]); hero.face_lock = [(0, SCENE_END)]
hero.hips([(0, 0.05, 0), (0.12, 0.05, 6), (0.24, 0.05, 4), (0.5, 0.02, -52), (0.85, 0.02, -40), (1.25, 0.05, -14), (C_EXT, 0.05, -20), (C_DOOR - 0.2, 0.06, -8), (C_DOOR + 0.5, 0.16, -30), (C_DOOR + 0.8, 0.08, -14), (C_DOOR + 1.25, 0.2, -34),
           (C_CRAZY - 0.1, 0.1, -20), (C_CRAZY + 0.45, 0.0, 4), (C_WAIT, 0, 0), (C_CHIN, 0, 0), (C_EVEN, -0.02, -3), (C_OPEN, 0, 2), (C_OPEN + 0.4, 0.05, 18), (SCENE_END, 0.02, 14)])
hero.shake(C_DOOR + 0.1, C_CRAZY - 0.05, 0.012); hero.pop(0.1, 0.2); hero.pop(C_DOOR + 0.5, 0.08); hero.pop(C_OPEN + 0.1, 0.12)
hero.squash([(0, 0), (0.45, 0), (0.55, 0.2), (0.75, 0), (C_DOOR + 0.5, 0.05), (C_DOOR + 1.25, 0.07), (C_CRAZY, 0)])
hero.expr([(0, "surprised"), (0.12, "terrified"), (0.75, "effort"), (1.15, "terrified"), (C_DOOR - 0.2, "worried"), (C_DOOR + 0.15, "effort"), (C_CRAZY + 0.05, "worried"), (C_CRAZY + 0.75, "determined"),
           (C_WAIT + 0.5, "worried"), (C_WAIT + 1.0, "determined"), (C_CHIN + 0.2, "scared"), (C_CHIN + 0.95, "terrified"), (C_EVEN + 0.3, "surprised"), (C_OPEN + 0.12, "surprised"), (C_OPEN + 0.7, "determined")])
FT = lambda dx: (lambda t: (-2.95 + dx, 0.62 + 0.1 * ease((t - 0.25) / 0.2), hero.ank + (0.75 * math.exp(-1.6 * max(0, t - 0.5)) + 0.06 * math.sin(t * 19 + dx * 30)) * ease((t - 0.25) / 0.22)))
hero.foot("L", 0, C_EXT, FT(0.1), blend=0.12); hero.foot("R", 0, C_EXT, FT(-0.1), blend=0.12)
fwd = lambda t: Vector((math.sin(hero._face(t)), -math.cos(hero._face(t)), 0)); sid = lambda t: Vector((math.cos(hero._face(t)), math.sin(hero._face(t)), 0))
nk = lambda t: hero.root(t) + Vector((0, 0, hero.hip0 + hero.T))
hero.hand("L", 0.0, 0.1, lambda t: (-2.68, 1.02, 0.72), blend=0.05); hero.hand("R", 0.0, 0.1, lambda t: (-3.22, 1.05, 0.72), blend=0.05)
for s, nm in ((1, "L"), (-1, "R")):                                    # arms fly up to shield the face; then thrown, then up out of the water
    hero.hand(nm, 0.2, 0.75, (lambda s: lambda t: tuple(nk(t) + fwd(t) * 0.34 + sid(t) * (s * 0.12) + Vector((0, 0, 0.16 + 0.03 * math.sin(t * 40 + s)))))(s), blend=0.09)
    hero.hand(nm, 1.05, 1.25, (lambda s: lambda t: tuple(nk(t) + fwd(t) * 0.2 + sid(t) * (s * 0.4) + Vector((0, 0, 0.1 + 0.1 * math.sin(t * 17 + s)))))(s), blend=0.12)
HI = Vector((-1.17, 0.69, 1.0))                                        # the inside handle of the door
hero.hand("R", C_DOOR - 0.2, C_CRAZY + 0.05, lambda t: tuple(HI + Vector((0, -0.04, 0))), blend=0.12, normal=(-1, 0, 0), pole=(-0.2, -1, -0.6))
hero.hand("L", C_DOOR - 0.1, C_CRAZY + 0.05, lambda t: tuple(HI + Vector((0, 0.05, 0))), blend=0.12, normal=(-1, 0, 0), pole=(-0.2, 1, -0.6))
hero.foot("L", C_DOOR + 0.35, C_CRAZY - 0.05, lambda t: (-1.16, 0.2, 0.36), blend=0.15, pitch=lambda t: 1.3)       # one foot braced on the wall beside the door
for s, nm in ((1, "L"), (-1, "R")):                                    # waiting: arms float out on the rising surface
    hero.hand(nm, C_WAIT + 0.1, C_OPEN - 0.1, (lambda s: lambda t: tuple(W2S(Vector((*(S2W(hero.root(t)) + S2W(sid(t) * (s * 0.42)) + S2W(fwd(t) * 0.1))[:2], min(lvl(t) + 0.0, S2W(nk(t)).z + 0.12) + 0.02 * math.sin(t * 3 + s))))))(s), blend=0.4)
hero.hand("R", C_OPEN + 0.05, C_OPEN + 0.7, lambda t: tuple(nk(t) + Vector((0.35, -0.15, 0.1))), blend=0.15)
hero.hand("L", C_OPEN + 0.2, SCENE_END, lambda t: (-1.12, 0.84, 1.3), blend=0.2)                                 # he hauls himself out by the frame
hero.look(0, 0.4, lambda t: (-1.9, -0.6, 1.05)); hero.look(0.95, 1.35, lambda t: tuple(WIN)); hero.look(1.5, C_EXT, lambda t: (-1.7, -0.5, 1.0)); hero.look(C_DOOR - 0.2, C_DOOR + 1.1, lambda t: (-1.5, 1.1, 1.05)); hero.look(C_DOOR + 1.2, C_CRAZY, lambda t: tuple(HI + Vector((0, 0.2, 0.2))))
hero.look(C_CRAZY + 0.35, C_CRAZY + 0.9, lambda t: tuple(WIN)); hero.look(C_CRAZY + 1.0, C_WAIT + 0.3, lambda t: (-2.9, 0.2, 1.25)); hero.look(C_WAIT + 0.4, C_CHIN, lambda t: (-3.6, -0.9, 1.6))
hero.look(C_CHIN, C_CHIN + 0.9, lambda t: (-2.2, -0.5, 0.95)); hero.look(C_CHIN + 1.0, C_EVEN, lambda t: (-2.3, -0.7, 2.0)); hero.look(C_EVEN + 0.05, C_OPEN - 0.1, lambda t: (-1.95, 0.0, 2.6)); hero.look(C_OPEN + 0.1, SCENE_END, lambda t: (0.7, 1.2, 1.6))
solve([hero], T0, n)

# --- water
M_SEA, tick = water_material("cabsea", deep=(0.02, 0.1, 0.11), trans=0.35)
sea = Sea(-4.05, 1.1, -1.35, 2.1, 0.045); sea.solid |= (np.abs(sea.X + 1.12) < 0.05) & ((sea.Y < -0.02) | (sea.Y > 0.88)); shutm = (np.abs(sea.X + 1.12) < 0.05)
sea.mesh("sea", M_SEA)
M_LIQ = liquid(milk=0.4)
wfloor = lambda x, y, t: np.maximum(lvl(t), y * ST / CT)
pw = tuple(S2W(WIN))
JET = Spray("jet", M_LIQ, seed=4, floor=wfloor, walls=[(0, -1.17, -1, 0.25), (1, 1.95, -1, 0.3)], fat=0.7)
power = lambda t: 1.0 if t < C_DOOR else max(0.0, 1 - (lvl(t) - 0.42) / 1.0)
JET.jet(0.04, C_EVEN, 12000, pw, (6.4, 0.9, 0.7), (0.65, 0.5, 0.5), 0.0042, (0.05, 0.26, 0.26), life=1.2, ramp=lambda t: 0.35 + 0.65 * power(t))
JET.jet(0.04, C_WAIT, 420, pw, (5.6, 0.7, 1.1), (1.1, 1.2, 1.2), 0.008, (0.05, 0.26, 0.26), life=1.2, ramp=lambda t: 0.35 + 0.65 * power(t))
JET.burst(0.04, 900, pw, (7.5, 1.0, 1.6), (1.6, 1.7, 1.5), 0.007, (0.05, 0.3, 0.3))
JET.burst(0.3, 500, tuple(S2W((-2.7, 0.75, 1.1))), (1.5, 0.4, 1.8), (1.4, 1.3, 1.1), 0.006, (0.1, 0.2, 0.3), dur=0.4)     # the jet breaks on him
JET.burst(0.5, 400, tuple(S2W((-2.95, 1.0, 0.9))), (0.6, 0, 2.0), (1.3, 1.3, 0.9), 0.007, (0.3, 0.3, 0.03))                    # he goes down
for k in range(5): JET.burst(C_DOOR + 0.45 + 0.42 * k, 60, tuple(S2W((-1.6, 0.3, 0.5))), (0, 0, 1.0), (0.6, 0.6, 0.4), 0.006, (0.2, 0.2, 0.02))
glass = Bits(0.0, 60, pw, (6.5, 0.7, 1.0), 1.3, 0.06, pbr("glass", (0.8, 0.95, 1.0), 0.03, trans=0.7, emit=(0.5, 0.8, 1.0), estr=0.25), level=lvl)

FLO = [Float(bevel(box("f_pil", (0.52, 0.34, 0.14), (0, 0, 0), M_PILLOW), 0.06, 5), -3.5, 0.45, spin=0.35, drift=(0.03, -0.02), ph=1), Float(suitcase("f_case", pbr("caseb", (0.5, 0.12, 0.05), 0.4, coat=0.3), M_STEEL, M_INK, box, cyl), -3.3, -0.75, -0.02, (math.pi / 2, 0, 0.5), 0.12, (0.05, 0.01), 2.0),
       Float(box("f_book", (0.24, 0.17, 0.035), (0, 0, 0), pbr("bookr", (0.5, 0.1, 0.08), 0.5)), -1.9, -0.45, spin=-0.5, ph=3), Float(cyl("f_cup", 0.045, 0.1, (0, 0, 0), M_WHITE, verts=20), -2.5, -0.2, rot=(1.4, 0, 0), spin=0.8, ph=4),
       Float(box("f_photo", (0.18, 0.13, 0.008), (0, 0, 0), M_WHITE), -1.6, -0.7, spin=0.3, ph=5)]
_ch = afl = empty("d_chair", (0, 0, 0)); _m = model("WoodenChair_01" if os.path.exists(os.path.join(HERE, "..", "assets", "lib", "models", "WoodenChair_01")) else "GreenChair_01", 0.95); _m.parent = _ch; _m.rotation_euler = (math.radians(100), 0.2, 0); _m.location = (0, 0, 0.05)
FLO.append(Float(_ch, -2.9, -0.95, spin=0.08, drift=(0.03, 0.01), ph=2.4))


def step(t):
    p = power(t); L_ = lvl(t)
    if t > 0.25:                                                        # where the jet lands the surface is hammered
        hit = S2W((lerp(-2.75, -1.6, p), 0.35, 0)); r = sea.rng
        for _ in range(3): sea.push(hit.x + r.uniform(-0.3, 0.3), hit.y + r.uniform(-0.25, 0.25), 0.2, -0.05 * p - 0.008)
    sea.chop(0.012 + 0.014 * p); sea.solid[shutm & (sea.Y > 0) & (sea.Y < 0.86)] = t < C_OPEN
    wade(sea, hero, t, L_)
    if C_OPEN < t < C_OPEN + 0.9: sea.push(-1.3, 0.45, 0.35, -0.05); sea.push(-0.7, 0.45, 0.35, 0.05)      # the room breathes out through the door
    if t > C_OPEN + 0.2: sea.f *= 0.9                         # thin foam in the corridor, not a net
    sea.step(1 / FPS, drift=(0.12, 0.0) if t < C_OPEN else (0.9, 0.0))


def upd(t):
    L_ = lvl(t); tick(t); sea.show(L_); JET.show(t, _cam.location, 0.9); glass.put(t)
    for f in FLO: f.put(t, T0, sea, L_)
    DOOR.rotation_euler = (0, 0, -math.radians(78 * ease((t - C_OPEN) / 0.8) + (1.2 * math.sin(t * 40) if C_DOOR + 0.3 < t < C_CRAZY else 0)))
    r = random.Random(int(t * 24)).random(); dying = t > C_WAIT
    DL.data.energy = 27 * (0.15 if (0.08 < t < 0.2 or (dying and r > 0.86)) else 1.0) * (1 - 0.55 * clamp01((t - C_CHIN) / 2.0)); DLAMP.rotation_euler = (0.25 * math.sin(t * 2.6) - THETA, 0.3 * math.sin(t * 2.1 + 0.6), 0)
    STORM.data.energy = 70 * (3.5 if any(0 <= t - q < 0.09 for q in (0.0, C_DOOR + 0.9, C_WAIT + 0.3)) else 1.0) * (0.35 if L_ > 1.2 else 1)
    LAMP.data.energy = 30 if L_ < 0.7 else 0
    for k, a in enumerate(ALARMS): a.data.energy = 70 * max(0.0, math.sin(t * 7.5 + k)) ** 2
    CORR.data.energy = 55 * clamp01((t - C_OPEN + 0.1) / 0.3)
    hz = clamp01((t - C_OPEN) / 0.6); HAZE.inputs[2].default_value = (lerp(0.025, 0.08, hz), lerp(0.05, 0.025, hz), lerp(0.065, 0.022, hz), 1)


UPDATERS.append(upd)
# --- direction: seven set-ups, none repeated
shot(0.0, lambda t, u: (Vector((-1.62 + 0.05 * u, -0.62, 1.04)) + hh(t, 0.03 * math.exp(-1.5 * t) + 0.008), (-3.2, 0.66, 1.12 - 0.12 * u), 14.5 + 1.0 * u, -7 + 5 * u))
shot(C_DOOR, lambda t, u: (Vector((-2.05 + 0.12 * u, 1.72, 1.22 - 0.08 * u)) + hh(t, 0.012), (-1.76, 0.35, 0.95), 13.0 + 1.0 * u, 6))                      # the whole body against the door, the jet behind him
shot(C_CRAZY, lambda t, u: (Vector((-2.75 + 0.35 * u, 0.12, 1.2)) + hh(t, 0.005), J(hero, t, "head") + Vector((0, 0, -0.1)), 19 + 6 * u, -2))           # he turns his back on the door: into his face
shot(C_WAIT, lambda t, u: ((-3.75, -1.1, 2.1), (-1.7 , 0.45, 0.8 + 0.1 * u), 15 + 2.5 * u, 5))                                                             # alone in the room, from the ceiling corner
shot(C_CHIN, lambda t, u: (Vector((-2.28 + 0.1 * u, -0.52 + 0.12 * u, lvl(t) + 0.13)), (-1.18, 0.42, lerp(1.27, 1.36, u)), 16 + 3.5 * u, -3), "W")           # the lens floats at the water line
shot(C_EVEN, lambda t, u: ((-1.98 + 0.05 * u, 0.02, 2.24), (-1.62, 0.36, 1.1), 13 + 1.5 * u, 14 + 10 * u))                                                  # straight down: the jet is dead, the room goes still
shot(C_OPEN, lambda t, u: (Vector((0.82, 1.75 - 0.15 * u, 1.72)) + hh(t, 0.01), (-1.1, 0.35 - 0.3 * u, 1.22), 15.5 + 1.5 * u, -5))                                       # from the corridor: the door swings at us, the room empties out
run(step, T0)
