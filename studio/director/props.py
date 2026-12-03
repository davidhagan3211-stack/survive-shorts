"""Props the characters handle: built in the v1 material style, simulated frame by frame.

Board: "props": {"box1": {"kind": "box", "at": [x, y]}, ...}   kinds: box (0.24 m, carry), crate (0.6 m, push),
rock, ball, log.
States: rest -> held (follows the hand, no pop: keeps its grip offset) -> flying (gravity, bounces off the snow
with friction + tumble, then rests) | pushed (slides with the character's pelvis). Events consumed: grab, release,
throw (aimed ballistic velocity), push_start, push_end. Events produced: thud (landing; sound + snow puff).
"""
import math
from mathutils import Vector, Matrix, Quaternion
from sk.util import principled, hexc, uv_sphere, mesh_obj, n1

G = 9.8
KINDS = {   # half extents (x, y, z), mass feel (bounce, friction)
    "box":   dict(half=(0.12, 0.12, 0.12), bounce=0.25, friction=0.55),
    "crate": dict(half=(0.30, 0.30, 0.30), bounce=0.1, friction=0.8),
    "rock":  dict(half=(0.08, 0.07, 0.06), bounce=0.2, friction=0.6),
    "ball":  dict(half=(0.11, 0.11, 0.11), bounce=0.55, friction=0.3),
    "log":   dict(half=(0.07, 0.40, 0.07), bounce=0.15, friction=0.7),
}


def _box(name, half, mat, coll, bevel=0.025):
    import bpy
    hx, hy, hz = half
    v = [Vector((x * hx, y * hy, z * hz)) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    ob = mesh_obj(name, v, f, mat, smooth_shade=False, coll=coll)
    b = ob.modifiers.new("bev", "BEVEL"); b.width = bevel; b.segments = 3
    return ob


def build(pid, spec, coll):
    import bpy
    kind = spec["kind"]
    half = KINDS[kind]["half"]
    root = bpy.data.objects.new(f"prop_{pid}", None)
    coll.objects.link(root)
    if kind in ("box", "crate"):
        wood = principled(f"wood_{pid}", hexc("#b8763d"), 0.6)
        ob = _box(f"{pid}_body", half, wood, coll)
        ob.parent = root
        band = principled(f"band_{pid}", hexc("#5a3a1e"), 0.5)
        for z in (-0.6, 0.6):
            b = _box(f"{pid}_band", (half[0] * 1.02, half[1] * 1.02, half[2] * 0.12), band, coll, 0.01)
            b.location = (0, 0, z * half[2]); b.parent = root
    elif kind == "rock":
        v, f = uv_sphere(1, 16, 10)
        v = [Vector((p.x * half[0], p.y * half[1], p.z * half[2])) * (1 + 0.18 * n1(p.x * 2 + p.z, p.y * 3)) for p in v]
        ob = mesh_obj(f"{pid}_rock", v, f, principled(f"rock_{pid}", hexc("#7d838f"), 0.85), coll=coll)
        ob.parent = root
    elif kind == "ball":
        v, f = uv_sphere(half[0], 24, 14)
        ob = mesh_obj(f"{pid}_ball", v, f, principled(f"ball_{pid}", hexc("#ff4f3a"), 0.4, coat=0.3), coll=coll)
        ob.parent = root
    elif kind == "log":
        from sk.util import loft
        v, f, _ = loft([((0, -half[1], 0), half[0]), ((0, half[1], 0), half[0] * 0.9)], seg=16, ref=Vector((0, 0, 1)))
        ob = mesh_obj(f"{pid}_log", v, f, principled(f"bark_{pid}", hexc("#6b4526"), 0.9), coll=coll)
        ob.parent = root
    return root


class Prop:
    def __init__(self, pid, spec, ground, obj=None):
        self.id, self.kind = pid, spec["kind"]
        k = KINDS[self.kind]
        self.half = Vector(k["half"])
        self.bounce, self.friction = k["bounce"], k["friction"]
        self.ground = ground
        x, y = spec["at"]
        self.pos = Vector((x, y, ground(x, y) + self.half.z - 0.03))   # settled a little into the snow
        self.rot = Quaternion((0, 0, 1), math.radians(spec.get("yaw", 0)))
        self.vel = Vector((0, 0, 0))
        self.spin = Vector((0, 0, 0))
        self.state = "rest"
        self.obj = obj
        self.hand, self.grip = None, None
        self.push_off = None
        self.prev_hand_pos = None

    def grip_point(self):
        return self.pos + Vector((0, 0, self.half.z))

    def step(self, f, evs, hands, pelvis, events_out):
        for e in evs:
            if e.get("prop") != self.id:
                continue
            ty = e["type"]
            if ty == "grab":
                M = hands[e["hand"]]
                self.hand = e["hand"]
                self.grip = M.inverted() @ (Matrix.Translation(self.pos) @ self.rot.to_matrix().to_4x4())
                self.state = "held"
            elif ty in ("release", "throw") and self.state == "held":
                M = hands[self.hand]
                hp = M.translation
                self.vel = (hp - self.prev_hand_pos) * 30 if self.prev_hand_pos is not None else Vector((0, 0, 0))
                if ty == "throw":
                    tgt = Vector(e["at"]) if len(e["at"]) == 3 else Vector((e["at"][0], e["at"][1], self.ground(*e["at"][:2]) + self.half.z))
                    d = tgt - self.pos
                    flat = Vector((d.x, d.y, 0))
                    T = max(0.25, flat.length / e.get("speed", 7.0))
                    self.vel = flat / T + Vector((0, 0, (d.z + 0.5 * G * T * T) / T))
                self.spin = Vector((n1(f, 3), n1(f, 4), n1(f, 5))) * 9
                self.state = "flying"
                self.hand = None
            elif ty == "push_start":
                self.state = "pushed"
                self.push_off = self.pos - pelvis
            elif ty == "push_end" and self.state == "pushed":
                self.state = "rest"
        if self.state == "held":
            M = hands[self.hand] @ self.grip
            self.pos = M.translation.copy()
            self.rot = M.to_quaternion()
            self.prev_hand_pos = hands[self.hand].translation.copy()
        elif self.state == "pushed":
            p = pelvis + self.push_off
            p.z = self.ground(p.x, p.y) + self.half.z - 0.03
            if (p - self.pos).length > 0.004:
                events_out.append(dict(f=f, type="scrape", prop=self.id, pos=tuple(p)))
            self.pos = p
        elif self.state == "flying":
            dt = 1 / 30
            for _ in range(4):
                h = dt / 4
                self.vel.z -= G * h
                self.pos += self.vel * h
                self.rot = (Quaternion(self.spin.normalized(), self.spin.length * h) if self.spin.length > 1e-6 else Quaternion()) @ self.rot
                gz = self.ground(self.pos.x, self.pos.y) + min(self.half) - 0.02
                if self.pos.z < gz:
                    self.pos.z = gz
                    if self.vel.z < -1.0:
                        events_out.append(dict(f=f, type="thud", prop=self.id, pos=tuple(self.pos), strength=min(1.5, -self.vel.z / 4)))
                    self.vel.z = -self.vel.z * self.bounce
                    self.vel.x *= self.friction
                    self.vel.y *= self.friction
                    self.spin *= 0.5
                    if abs(self.vel.z) < 0.6 and Vector((self.vel.x, self.vel.y, 0)).length < 0.3:
                        self.state = "rest"
                        self.vel = Vector((0, 0, 0))
                        # settle flat on its nearest face (keep the heading)
                        yaw = self.rot.to_euler().z
                        self.settle = [Quaternion((0, 0, 1), yaw), self.ground(self.pos.x, self.pos.y) + self.half.z - 0.03, 5]
                        break
        elif self.state == "rest" and getattr(self, "settle", None):
            q, z, n = self.settle                    # topples flat over a few frames instead of snapping
            self.rot = self.rot.slerp(q, 1.0 / n)
            self.pos.z += (z - self.pos.z) / n
            self.settle = [q, z, n - 1] if n > 1 else None

    def key(self, f):
        if self.obj is None:
            return
        self.obj.location = self.pos
        self.obj.rotation_mode = "QUATERNION"
        self.obj.rotation_quaternion = self.rot
        self.obj.keyframe_insert("location", frame=f)
        self.obj.keyframe_insert("rotation_quaternion", frame=f)
