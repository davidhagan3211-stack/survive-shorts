"""Sinking ship, the COMPLETE episode (owner 2026-12-22; look = v4, provisionally approved). One file, one scene per run:
  blender -b -P ep.py -- --scene cabin|trap|dive|storm --list f,f | --a F --b F --out DIR --faces DIR [--res 1 --samples 24]
Frames are EPISODE frames (0-based, t = f / FPS, 30). The middle act (lights dying ... one step) is bench3.py, re-timed.
Every cut hangs on ep/cues.json (the start / end of each spoken phrase), so a new take moves the pictures with it.
The set, materials and lights come from bench3.py; the water is water.py (simulated from the scene's first frame)."""
import os, sys, math, random, json
HERE = os.path.dirname(os.path.abspath(sys.argv[sys.argv.index("-P") + 1] if "-P" in sys.argv else __file__))
_src = open(os.path.join(HERE, "bench3.py")).read()
_av = sys.argv[sys.argv.index("--") + 1:]; SCENE = _av[_av.index("--scene") + 1]
exec(_src[:_src.index("# ------------------------------------------------------------------ the actors")])
import numpy as np
from water import Sea, Spray, water_material, liquid
Q = json.load(open(os.path.join(HERE, "ep", "cues.json"))); S0 = [a for a, b in Q["phrases"]]; S1 = [b for a, b in Q["phrases"]]
FR = [int(x) for x in ARGS["list"].split(",")] if ARGS.get("list") else list(range(int(ARGS["a"]), int(ARGS["b"]) + 1))
sc.render.use_persistent_data = False
_cam = camera((0, -3, 1), (0, 0, 1), 18)
lerp = lambda a, b, u: a + (b - a) * u
clamp01 = lambda u: max(0.0, min(1.0, u))
UPDATERS = []            # fn(t): everything that is not a keyed character
snap = lambda *ts: [math.ceil(t * FPS - 1e-6) / FPS - 0.01 for t in ts]     # cuts live on the frame grid: camera, actors and sets all change on the SAME frame (0.01: past the C - 0.03 keys, before the first frame)
def flick(t, p=0.4, depth=0.8, seed=0):
    """a failing lamp, 0..1: at most one soft dip every 10 frames (never faster than 2.4 flashes a second: safe for photosensitive viewers)"""
    f = int(t * 24 + 0.01); q = f % 10; return 1 - depth * (0, 0, 0.5, 1, 1, 1, 0.5, 0, 0, 0)[q] * (random.Random(f // 10 * 31 + seed).random() < p)


CUTS = []                # (t0, fn(t, u) -> (pos, look, lens, roll deg, frame)); frame: "S" ship (tilted), "W" world


def shot(t0, fn, frame="S", clip=0.05): CUTS.append((t0, fn, frame, clip))       # clip: cut away the near wall


def hh(t, a=0.012): return Vector((math.sin(t * 7.3) + 0.6 * math.sin(t * 13.1), math.sin(t * 6.1 + 1), math.sin(t * 8.7 + 2) + 0.5 * math.sin(t * 15.7))) * a


def yaw_to(d): return math.degrees(math.atan2(-d[0], d[1]) + math.pi)


def actors(t0, t1, *names):
    n = int(round((t1 - t0) * FPS)); return n, [Char(k, CAST, FACES, head_scale=HS) for k in names]


def solve(chars, t0, n, parent=ROOT):
    """solve every frame of the scene, build, and key only what this job renders"""
    for c in chars:
        c.solve(FPS, n, [t0 + i / FPS for i in range(n + 1)]); c.F0 = int(round(t0 * FPS)); c.build()
        keep = {g for f in FR for g in (f - 1, f, f + 1)}; fr = c.frames
        if ARGS.get("fastkey", "1") == "1":
            c.key_only([g - c.F0 for g in sorted(keep) if 0 <= g - c.F0 <= n], c.F0)
    for o in list(sc.objects):
        if parent and o.parent is None and any(o.name.startswith(c.name + "_") for c in chars): o.parent = parent


def J(c, t, k):
    i = max(0, min(len(c.frames) - 1, int(round(t * FPS)) - c.F0)); return c.frames[i][k]


class Float:
    """something floating: rides the simulated surface, tilts with its slope, drifts, turns"""
    def __init__(self, o, x, y, dip=0.0, rot=(0, 0, 0), spin=0.2, drift=(0, 0), ph=0.0):
        self.o, self.p, self.dip, self.rot, self.spin, self.drift, self.ph = o, (x, y), dip, rot, spin, drift, ph; o.rotation_mode = "XYZ"

    def put(self, t, t0, sea, level):
        d = t - t0; x = self.p[0] + self.drift[0] * d + 0.07 * math.sin(d * 0.8 + self.ph); y = self.p[1] + self.drift[1] * d + 0.06 * math.sin(d * 0.63 + 2 * self.ph)
        sx, sy = sea.slope(x, y); self.o.location = (x, y, level + sea.at(x, y) + self.dip)
        self.o.rotation_euler = (self.rot[0] + 0.7 * sy + 0.07 * math.sin(d * 1.9 + self.ph), self.rot[1] - 0.7 * sx + 0.07 * math.sin(d * 1.5 + self.ph), self.rot[2] + self.spin * d)


class Bits:
    """hard fragments (glass, splinters): thrown, tumbling, gone when they hit the water"""
    def __init__(self, t0, n, pos, vel, spread, size, mat, seed=3, level=lambda t: 0.0):
        r = random.Random(seed); self.t0, self.q, self.level = t0, [], level
        for i in range(n):
            s = size * r.uniform(0.3, 1.3); me = bpy.data.meshes.new("bit")
            v = [(math.cos(a) * s * r.uniform(0.5, 1), math.sin(a) * s * r.uniform(0.5, 1), 0) for a in (0.2, 2.1, 3.6, 5.2)][: r.choice((3, 4))]
            me.from_pydata(v, [], [tuple(range(len(v)))]); me.materials.append(mat); o = bpy.data.objects.new("bit", me); sc.collection.objects.link(o)
            sol = o.modifiers.new("s", "SOLIDIFY"); sol.thickness = 0.006
            a, q = r.uniform(0, 6.28), r.random() ** 0.5
            self.q.append((o, Vector(pos) + Vector((0, math.cos(a) * q, math.sin(a) * q)) * 0.3, Vector(vel) * r.uniform(0.5, 1.25) + Vector([r.gauss(0, spread) for _ in range(3)]), [r.uniform(-14, 14) for _ in range(3)]))

    def put(self, t):
        for o, p, v, w in self.q:
            d = t - self.t0; k = max(0.0, d); q = p + v * k + Vector((0, 0, -4.9 * k * k)); o.location = q; o.rotation_euler = (w[0] * k, w[1] * k + math.pi / 2, w[2] * k)
            o.hide_render = d < 0 and False or q.z < self.level(t) - 0.03


def wade(sea, c, t, level, k=1.0):
    """a body in the water makes waves: every limb below the surface pushes the water it moves through"""
    i = int(round(t * FPS)) - c.F0
    if not 1 <= i < len(c.frames): return
    a, b = c.frames[i - 1], c.frames[i]
    for key, r, amt in (("hip", 0.2, 0.05), ("kneeL", 0.12, 0.03), ("kneeR", 0.12, 0.03), ("wrL", 0.09, 0.03), ("wrR", 0.09, 0.03), ("neck", 0.17, 0.04)):
        p, q = S2W(a[key]) if c.ship else a[key], S2W(b[key]) if c.ship else b[key]; v = (q - p) * FPS
        if q.z < level + 0.12:
            s = min(2.5, v.length); d = Vector((v.x, v.y, 0))
            if s > 0.12:
                d = d.normalized() * r if d.length > 1e-3 else Vector((0, 0, 0))
                sea.push(q.x + d.x, q.y + d.y, r, amt * s * 0.35 * k); sea.push(q.x - d.x, q.y - d.y, r, -amt * s * 0.35 * k)


def run(sea_step, t0):
    """simulate from the scene start, render the frames asked for"""
    global HAZE
    HAZE = lens_fx(sc); want = set(FR); last = max(FR); f = int(round(t0 * FPS))
    CUTS.sort(key=lambda q: q[0])
    while f <= last:
        t = f / FPS; sea_step(t)
        if f in want:
            i = max(k for k, q in enumerate(CUTS) if q[0] <= t + 1e-6); a = CUTS[i][0]; b = CUTS[i + 1][0] if i + 1 < len(CUTS) else SCENE_END
            p, l, ln, roll = CUTS[i][1](t, (t - a) / (b - a)); p, l = Vector(p), Vector(l); W_ = S2W if CUTS[i][2] == "S" else Vector
            aim(_cam, tuple(W_(p)), tuple(W_(l)), ln, roll=math.radians(roll)); sc.camera = _cam; _cam.data.clip_start = CUTS[i][3]; _cam.data.clip_end = 2000
            for up in UPDATERS: up(t)
            sc.render.use_motion_blur = not any(f / FPS < q[0] <= (f + 1) / FPS for q in CUTS)          # the shutter looks ahead: never across a cut
            sc.frame_set(f); sc.render.filepath = os.path.join(A["out"], f"e_{f:04d}.png"); bpy.ops.render.render(write_still=True); print("frame", f, flush=True)
        f += 1


def recolor(names, mat):
    for o in sc.objects:
        if o.name.split(".")[0] in names and o.data and getattr(o.data, "materials", None): o.data.materials.clear(); o.data.materials.append(mat)


def hide(*names):
    for o in sc.objects:
        if o.name.split(".")[0] in names: o.hide_render = True


for o in SHIP:
    if o.parent is None: o.parent = ROOT
Char.ship = True
exec(open(os.path.join(HERE, "ep", SCENE + ".py")).read())
