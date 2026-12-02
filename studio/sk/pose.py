"""Pose + face dictionaries with sensible defaults, and the spring simulator for chains."""
import math
from mathutils import Vector, Matrix
from .nina import CHAINS


def base_pose(pos=(0, 0, 0), yaw=0.0):
    return {
        "pos": Vector(pos), "yaw": yaw,
        "pelvis_off": Vector((0, 0, 0)), "pelvis_rot": (0, 0, 0),
        "spine": (0, 0, 0), "neck": (0, 0, 0), "head": (0, 0, 0),
        "shrug.R": 0.0, "shrug.L": 0.0,
        # wrist targets in chest rest space; fwd = where the hand's front (thumb / torch beam) points
        "hand.R": {"wrist": (-0.27, -0.03, 0.70), "fwd": (0, -1, 0), "pole": (-0.5, 0.7, -0.2)},
        "hand.L": {"wrist": (0.27, -0.03, 0.70), "fwd": (0, -1, 0), "pole": (0.5, 0.7, -0.2)},
        "foot.R": {"pos": Vector((-0.11, 0, 0))}, "foot.L": {"pos": Vector((0.11, 0, 0))},
        "chains": {},
    }


def base_face():
    return {"lidU": {"R": -55.0, "L": -55.0}, "lidD": {"R": -60.0, "L": -60.0}, "gaze": (0.0, 0.0), "pupil": 1.0,
            "brow": {"R": (0.0, 0.0), "L": (0.0, 0.0)}, "mouth": {}, "teeth": 0.0}


class Chain:
    """Verlet rope with stiffness toward its rest direction (so it holds shape but whips in wind)."""

    def __init__(self, n, lens, stiff=0.25, damp=0.9, drag=1.0, grav=1.0):
        self.lens = lens
        self.p = None
        self.prev = None
        self.stiff, self.damp, self.drag, self.grav = stiff, damp, drag, grav

    def step(self, start, dirs, wind, dt, sub=4):
        if self.p is None:
            pts = [Vector(start)]
            for d, L in zip(dirs, self.lens):
                pts.append(pts[-1] + d * L)
            self.p = pts
            self.prev = [q.copy() for q in pts]
        h = dt / sub
        for _ in range(sub):
            self.p[0] = Vector(start)
            self.prev[0] = Vector(start)
            for i in range(1, len(self.p)):
                v = (self.p[i] - self.prev[i]) * self.damp
                # rest shape: pull toward the posed direction from the previous point
                rest = self.p[i - 1] + dirs[i - 1] * self.lens[i - 1]
                acc = Vector((0, 0, -9.8 * self.grav)) + (Vector(wind) - v / h) * self.drag
                self.prev[i] = self.p[i].copy()
                self.p[i] = self.p[i] + v + acc * h * h + (rest - self.p[i]) * self.stiff
            for _ in range(3):
                for i in range(1, len(self.p)):
                    d = self.p[i] - self.p[i - 1]
                    L = d.length or 1e-6
                    self.p[i] = self.p[i - 1] + d * (self.lens[i - 1] / L)
        return [q.copy() for q in self.p]
