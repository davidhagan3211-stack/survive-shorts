"""Zero-gravity / changing-gravity rigid-body simulator (2026-12-04; reusable, deterministic, plain Python + mathutils).

Board key "zerog":
  {"gravity": [[t, g], ...]                 g multiplier over time (1 normal, 0 weightless); linear between keys,
                                            give two keys a hundredth apart for a sudden switch
   "bodies": {id: {"float": {"v": [x,y,z], "w": [x,y,z], "at": t}  drift velocity m/s + spin rad/s given when
                                            gravity goes (or at 'at'); default: a gentle random lift + spin
                   "rest": "up" | "side" | "flip" | "free"   orientation when it settles after gravity returns
                   "bounce": 0..1, "mass": kg, "surface": true (others can land on top: table)
                   "region": "room" | "street"}}
   "impulses": [{"t": t, "id": id, "dv": [x,y,z], "dw": [x,y,z]}]  kicks, pushes, knocks
   "attach":   [{"id": id, "t0": t, "t1": t, "to": anchor, "off": [x,y,z], "flip": false}]  held / worn
   "drop_to":  [{"id": id, "t0": t, "t1": t, "to": anchor, "off": [x,y,z], "flip": true}]  falls exactly onto an
                anchor at t1 (a ballistic arc under the gravity of the moment), then stays attached (bowl on head)
   "glide_to": [{"id": id, "t0": t, "t1": t, "to": anchor, "off": [x,y,z], "q": [x,y,z] deg (optional end turn), "ease": inout|linear|in|out}]  eases from wherever it floats into a moving
                anchor (a floating cushion drifting into his hand); follow with an "attach" from t1
   "pushers":  [anchor names]  points that shove floating things out of the way (Max's hands, head, pelvis)
   "gravity_regions": {"street": [[t, g], ...]}  a region with its own timing (cut-away shots overlap in film time)
  }
Bodies are boxes (half sizes) collided as spheres between each other and as boxes against the room.
"""
import math
import random
from mathutils import Vector, Quaternion, Euler

G = 9.81


def _q(deg):
    """[x, y, z] degrees (XYZ euler) -> Quaternion; None -> identity (upright)."""
    return Euler([math.radians(x) for x in deg], "XYZ").to_quaternion() if deg else Quaternion()


def keys_at(keys, t, default):
    if not keys:
        return default
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            return v0 + (v1 - v0) * ((t - t0) / max(1e-6, t1 - t0))
    return keys[-1][1]


class Body:
    def __init__(self, bid, pos, half, rot, spec):
        self.id = bid
        self.p = Vector(pos)
        self.half = Vector(half)
        self.q = rot.copy()
        self.v = Vector((0, 0, 0))
        self.w = Vector((0, 0, 0))
        self.spec = spec
        self.r = max(0.02, (self.half.x + self.half.y + self.half.z) / 3 * 1.15)
        self.mass = spec.get("mass", 1.0)
        self.bounce = spec.get("bounce", 0.35)
        self.rest = spec.get("rest", "up")
        self.surface = spec.get("surface", False)
        self.particle = spec.get("particle", False)
        self.region = spec.get("region", "room")
        self.resting = True
        self.q_rest = None
        self.lock = None          # ("attach"|"drop", data)

    def extent_z(self):
        """half height of the rotated box (for floor/ceiling contact)."""
        m = self.q.to_matrix()
        return abs(m[2][0]) * self.half.x + abs(m[2][1]) * self.half.y + abs(m[2][2]) * self.half.z


class ZeroG:
    def __init__(self, spec, bodies, N, fps, bounds, anchor, seed=7):
        """bodies: {id: (centre, half, rotation Quaternion)}; bounds: {"room": (min, max), "street": (min, max)};
        anchor(name, f) -> Vector."""
        self.spec, self.N, self.fps, self.anchor = spec, N, fps, anchor
        self.bounds = bounds
        rnd = random.Random(seed)
        self.B = {}
        for bid, (c, half, q) in bodies.items():
            bs = dict(spec.get("bodies", {}).get(bid, {}))
            b = Body(bid, c, half, q, bs)
            fl = bs.get("float", {})
            b.f_v = Vector(fl.get("v", (rnd.uniform(-0.06, 0.06), rnd.uniform(-0.06, 0.06), rnd.uniform(0.08, 0.22))))
            b.f_w = Vector(fl.get("w", (rnd.uniform(-1.2, 1.2), rnd.uniform(-1.2, 1.2), rnd.uniform(-0.8, 0.8))))
            b.f_at = fl.get("at")
            self.B[bid] = b
        self.out = {bid: {} for bid in self.B}
        self.events = []

    def g(self, f, region="room"):
        ks = self.spec.get("gravity_regions", {}).get(region) or self.spec.get("gravity")
        return keys_at(ks, (f - 1) / self.fps, 1.0)

    def run(self):
        dt = 1.0 / self.fps
        imp = {}
        for e in self.spec.get("impulses", []):
            imp.setdefault(int(round(e["t"] * self.fps)) + 1, []).append(e)
        att = [(int(round(a["t0"] * self.fps)) + 1, int(round(a["t1"] * self.fps)) + 1, a) for a in self.spec.get("attach", [])]
        drp = [(int(round(a["t0"] * self.fps)) + 1, int(round(a["t1"] * self.fps)) + 1, a) for a in self.spec.get("drop_to", [])]
        gld = [(int(round(a["t0"] * self.fps)) + 1, int(round(a["t1"] * self.fps)) + 1, a) for a in self.spec.get("glide_to", [])]
        pushers = self.spec.get("pushers", [])
        regions = sorted({b.region for b in self.B.values()})
        prev = {r: self.g(1, r) for r in regions}
        for f in range(1, self.N + 1):
            gr = {r: self.g(f, r) for r in regions}
            gone_r = {r for r in regions if prev[r] > 0.5 >= gr[r]}
            back_r = {r for r in regions if prev[r] <= 0.5 < gr[r]}
            for r in sorted(back_r):
                self.events.append(dict(f=f, type="gravity_on", region=r))
            for r in sorted(gone_r):
                self.events.append(dict(f=f, type="gravity_off", region=r))
            g = gr.get("room", 1.0)
            for b in self.B.values():
                gone, back = b.region in gone_r, b.region in back_r
                if (gone and b.f_at is None) or (b.f_at is not None and f == int(round(b.f_at * self.fps)) + 1):
                    b.v = b.v + b.f_v
                    b.w = b.f_v * 0 + b.f_w
                    b.resting = False
                if back:
                    b.resting = False
            for e in imp.get(f, []):
                b = self.B[e["id"]]
                b.v += Vector(e.get("dv", (0, 0, 0)))
                b.w += Vector(e.get("dw", (0, 0, 0)))
                b.resting = False
                self.events.append(dict(f=f, type="knock", who=e["id"], pos=tuple(b.p)))
            # locks: held/worn things follow their anchor; drops fly a computed arc
            locked = set()
            for f0, f1, a in att:
                if f0 <= f <= f1:
                    b = self.B[a["id"]]
                    tgt = self.anchor(a["to"], f) + Vector(a.get("off", (0, 0, 0)))
                    b.v = (tgt - b.p) * self.fps if f > f0 else b.v
                    b.p = tgt
                    if a.get("flip"):
                        b.q = Quaternion((1, 0, 0), math.pi)
                    locked.add(b.id)
            for f0, f1, a in gld:
                b = self.B[a["id"]]
                if f == f0:
                    b.glide0 = b.p.copy()
                    b.glideq = b.q.copy()
                if f0 <= f <= f1:
                    k = (f - f0) / max(1, f1 - f0)
                    e_ = a.get("ease", "inout")        # (2026-12-04) "linear" keeps speed through waypoints (a thrown pan)
                    k = k if e_ == "linear" else (k * k if e_ == "in" else (1 - (1 - k) ** 2 if e_ == "out" else k * k * (3 - 2 * k)))
                    tgt = self.anchor(a["to"], f) + Vector(a.get("off", (0, 0, 0)))
                    newp = b.glide0.lerp(tgt, k)
                    b.v = (newp - b.p) * self.fps
                    b.p = newp
                    b.q = b.glideq.slerp(_q(a.get("q")), k)       # (2026-12-04) "q": [x, y, z] deg target turn; default upright
                    locked.add(b.id)
            for f0, f1, a in drp:
                b = self.B[a["id"]]
                if f == f0:
                    T = (f1 - f0) * dt
                    tgt = self.anchor(a["to"], f1) + Vector(a.get("off", (0, 0, 0)))
                    gv = Vector((0, 0, -G * gr.get(b.region, g)))
                    b.v = (tgt - b.p - 0.5 * gv * T * T) / T
                    b.drop = (f0, f1, b.q.copy(), Quaternion((1, 0, 0), math.pi) if a.get("flip") else
                              (_q(a["q"]) if a.get("q") else b.q.copy()))
                    b.resting = False
                if f0 <= f < f1:
                    k = (f - f0) / max(1, f1 - f0)
                    b.v.z -= G * gr.get(b.region, g) * dt
                    b.p = b.p + b.v * dt
                    b.q = b.drop[2].slerp(b.drop[3], k * k * (3 - 2 * k))
                    locked.add(b.id)
                elif f >= f1:
                    tgt = self.anchor(a["to"], f) + Vector(a.get("off", (0, 0, 0)))
                    if f == f1:
                        self.events.append(dict(f=f, type="land_on", who=b.id, pos=tuple(tgt)))
                    b.p = tgt
                    b.q = b.drop[3]
                    b.v = Vector((0, 0, 0))
                    locked.add(b.id)
            # integrate the free bodies
            for b in self.B.values():
                if b.id in locked:
                    continue
                gb = gr.get(b.region, g)
                if b.resting and gb > 0.5:
                    st = getattr(b, "settling", None)
                    if st:                                   # tip over onto its resting face, bottom kept on the floor
                        q0, q1, n, i = st
                        i += 1
                        k = i / n
                        b.q = q0.slerp(q1, k * k * (3 - 2 * k))
                        b.p.z = self._support(b) + b.extent_z()
                        b.settling = (q0, q1, n, i) if i < n else None
                    continue
                b.v.z -= G * gb * dt
                drag = 0.995 if gb < 0.5 else 0.999
                b.v *= drag
                b.w *= 0.998                                 # air slowly calms the spin too
                b.p = b.p + b.v * dt
                if b.w.length > 1e-6:
                    b.q = Quaternion(b.w.normalized(), b.w.length * dt) @ b.q
                self._walls(b, gb, f)
            # pushers (Max's body) shove floating things aside
            for name in pushers:
                c = self.anchor(name, f)
                for b in self.B.values():
                    if b.id in locked or b.region != "room" or b.mass > 8:
                        continue
                    d = b.p - c
                    if 0 < d.length < b.r + 0.16:
                        n_ = d.normalized()
                        b.p = c + n_ * (b.r + 0.16)
                        vn = b.v.dot(n_)
                        if vn < 0.3:
                            b.v += n_ * (0.3 - vn)
                            b.w += Vector((n_.y, -n_.x, 0.4)) * 1.5
            # body-body contacts (not particles)
            free = [b for b in self.B.values() if not b.particle and b.id not in locked]
            for i in range(len(free)):
                a = free[i]
                for c in free[i + 1:]:
                    if a.region != c.region:
                        continue
                    d = c.p - a.p
                    dist = d.length
                    if dist <= 1e-6 or dist >= a.r + c.r:
                        continue
                    if gr.get(a.region, g) > 0.5 and (a.surface or c.surface):
                        continue          # with gravity, the support logic in _walls handles tables
                    n_ = d / dist
                    over = a.r + c.r - dist
                    ma, mc = a.mass, c.mass
                    a.p -= n_ * over * mc / (ma + mc)
                    c.p += n_ * over * ma / (ma + mc)
                    rv = (c.v - a.v).dot(n_)
                    if rv < 0:
                        j = -(1 + 0.4) * rv / (1 / ma + 1 / mc)
                        a.v -= n_ * j / ma
                        c.v += n_ * j / mc
                        a.w += Vector((n_.y, -n_.x, 0.3)) * j / ma * 2
                        c.w -= Vector((n_.y, -n_.x, 0.3)) * j / mc * 2
                        if abs(rv) > 0.25:
                            self.events.append(dict(f=f, type="bump", who=a.id, other=c.id, pos=tuple((a.p + c.p) / 2),
                                                    strength=min(1.0, abs(rv))))
            for b in self.B.values():
                self.out[b.id][f] = (b.p.copy(), b.q.copy())
            prev = gr
        return self.out

    def _support(self, b):
        """height under b: floor, or the top of a surface body (table) under its footprint."""
        z = self.bounds[b.region][0].z
        for s in self.B.values():
            if not s.surface or s is b or s.region != b.region:
                continue
            if abs(b.p.x - s.p.x) < s.half.x and abs(b.p.y - s.p.y) < s.half.y and b.p.z > s.p.z + s.half.z * 0.5:
                z = max(z, s.p.z + s.extent_z())
        return z

    def _walls(self, b, g, f):
        lo, hi = self.bounds[b.region]
        hz = b.extent_z()
        floor = self._support(b) if g > 0.5 else lo.z
        for ax in (0, 1):
            r = (b.half.x + b.half.y) / 2
            if b.p[ax] - r < lo[ax]:
                b.p[ax] = lo[ax] + r; b.v[ax] = abs(b.v[ax]) * 0.6
            elif b.p[ax] + r > hi[ax]:
                b.p[ax] = hi[ax] - r; b.v[ax] = -abs(b.v[ax]) * 0.6
        if b.p.z + hz > hi.z:                                   # ceiling
            b.p.z = hi.z - hz
            if b.v.z > 0.15:
                self.events.append(dict(f=f, type="bump", who=b.id, other="ceiling", pos=tuple(b.p), strength=min(1, b.v.z)))
            b.v.z = -abs(b.v.z) * 0.6
        if b.p.z - hz < floor:
            b.p.z = floor + hz
            if g > 0.5:
                if b.v.z < -0.8:
                    self.events.append(dict(f=f, type="crash", who=b.id, pos=tuple(b.p), strength=min(1.0, -b.v.z / 4)))
                b.v.z = -b.v.z * b.bounce if -b.v.z > 0.7 else 0.0
                b.v.x *= 0.6; b.v.y *= 0.6
                b.w *= 0.6
                if abs(b.v.z) < 0.05:
                    b.v = Vector((0, 0, 0)); b.w = Vector((0, 0, 0))
                    self._settle(b)
            else:
                b.v.z = abs(b.v.z) * 0.5

    def _settle(self, b):
        """come to rest: keep the heading, drop pitch/roll ('up'), on its side ('side'), upside down ('flip')."""
        e = b.q.to_euler()
        if b.rest == "free":
            b.resting = True
            return
        roll = {"up": 0.0, "side": math.pi / 2, "flip": math.pi}[b.rest]
        q1 = Euler((roll, 0.0, e.z)).to_quaternion()
        ang = b.q.rotation_difference(q1).angle
        b.settling = (b.q.copy(), q1, max(6, int(ang / math.pi * 28)), 0)     # ~28 frames for a half turn
        b.resting = True
