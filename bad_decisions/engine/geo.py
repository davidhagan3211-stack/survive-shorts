"""Geometry + material helpers for The Bad Decisions Club actors (Blender 4.5, numpy only). Metres, Z up, actors face -Y."""
import math
import bpy
import numpy as np
from mathutils import Vector, noise

V = lambda *a: np.array(a, float)
unit = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
lerp = lambda a, b, t: a + (b - a) * t


# ------------------------------------------------ signed distances (the sculpting clay)
def ell(p, c, r):
    q = p - V(*c); r = V(*r); k0 = np.linalg.norm(q / r, axis=-1); k1 = np.linalg.norm(q / (r * r), axis=-1)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-9)


def cap(p, a, b, ra, rb):
    a, b = V(*a), V(*b); d = b - a; t = np.clip(((p - a) @ d) / (d @ d), 0, 1)
    return np.linalg.norm(p - a - t[..., None] * d, axis=-1) - lerp(ra, rb, t)


def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def smax(a, b, k): return -smin(-a, -b, k)


# ------------------------------------------------ meshes
def hexc(h, a=1.0):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for x in c) + (a,)


def obj(name, v, f, mat=None, parent=None, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(x) for x in v], [], [tuple(int(i) for i in q) for q in f]); me.validate()
    if smooth: me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if mat: me.materials.append(mat)
    if parent: o.parent = parent
    return o


def verts(o): a = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", a); return a.reshape(-1, 3)
def setv(o, v): o.data.vertices.foreach_set("co", np.asarray(v, float).ravel()); o.data.update()
def normals(o): a = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("normal", a); return a.reshape(-1, 3)


def attr(o, name, x):
    a = o.data.attributes.get(name) or o.data.attributes.new(name, "FLOAT", "POINT"); a.data.foreach_set("value", np.asarray(x, float).ravel())


def grid(nu, nv, wrap=False, base=0):
    """faces of a (nu rows, nv columns) vertex grid"""
    f = []
    for i in range(nu - 1):
        for j in range(nv if wrap else nv - 1):
            k = (j + 1) % nv; f.append((base + i * nv + j, base + i * nv + k, base + (i + 1) * nv + k, base + (i + 1) * nv + j))
    return f


def join(parts):
    v, f, n = [], [], 0
    for a, b in parts: v.append(np.asarray(a, float)); f += [tuple(i + n for i in q) for q in b]; n += len(a)
    return np.concatenate(v), f


def spline(pts, n):
    """Catmull-Rom through pts (any dimension), n samples"""
    p = np.asarray(pts, float); p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); u = np.linspace(0, len(p) - 3, n); i = np.minimum(u.astype(int), len(p) - 4); t = (u - i)[:, None]
    a, b, c, d = p[i], p[i + 1], p[i + 2], p[i + 3]
    return .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)


def tube(pts, rad, seg=14, n=None, up=(0, 0, 1), flat=1.0, caps=True):
    """a closed tapered tube; rad = radius per point, flat = thickness / width across `up`"""
    pts = np.asarray(pts, float); rad = np.asarray(rad, float)
    if rad.ndim == 0: rad = np.full(len(pts), float(rad))
    if n: q = spline(np.column_stack([pts, rad]), n); pts, rad = q[:, :3], np.maximum(q[:, 3], 1e-4)
    t = unit(np.gradient(pts, axis=0)); u = np.tile(V(*up), (len(pts), 1)) if np.ndim(up) == 1 else np.asarray(up, float)
    x = unit(np.cross(t, u)); z = np.cross(x, t); a = np.arange(seg) / seg * 2 * math.pi
    if caps:                                   # rounded ends
        s = [math.sin(k * math.pi / 8) for k in (1, 2, 3)]; c = [1 - math.cos(k * math.pi / 8) for k in (1, 2, 3)]
        h = [pts[0] - t[0] * rad[0] * (1 - ci) * flat for ci in c]; e = [pts[-1] + t[-1] * rad[-1] * (1 - ci) * flat for ci in c[::-1]]
        pts = np.vstack([h, pts, e]); rad = np.concatenate([[rad[0] * si for si in s], rad, [rad[-1] * si for si in s[::-1]]]); x = np.vstack([x[:1]] * 3 + [x] + [x[-1:]] * 3); z = np.vstack([z[:1]] * 3 + [z] + [z[-1:]] * 3)
    v = (pts[:, None] + rad[:, None, None] * (np.cos(a)[None, :, None] * x[:, None] + flat * np.sin(a)[None, :, None] * z[:, None])).reshape(-1, 3); m = len(pts)
    f = grid(m, seg, True); f += [tuple(range(seg))[::-1], tuple((m - 1) * seg + j for j in range(seg))]
    return v, [q[::-1] for q in f]


def ball(c, r, seg=24, rings=14):
    th = np.linspace(0, math.pi, rings + 2)[1:-1]; a = np.arange(seg) / seg * 2 * math.pi; r = V(*r) if np.ndim(r) else V(r, r, r)
    v = np.stack([np.outer(np.sin(th), np.cos(a)), np.outer(np.sin(th), np.sin(a)), np.outer(np.cos(th), np.ones(seg))], -1).reshape(-1, 3) * r + V(*c); n = len(v)
    f = [q[::-1] for q in grid(rings, seg, True)] + [tuple(range(seg)), tuple(n - seg + j for j in range(seg))[::-1]]
    return v, f


def box(c, s, bevel=.3):
    """a soft box (superellipsoid)"""
    v, f = ball((0, 0, 0), 1.0, 40, 22); v = np.sign(v) * np.abs(v) ** bevel; return v * V(*s) / 2 + V(*c), f


def rot(v, axis, deg, pivot=(0, 0, 0)):
    a = unit(V(*axis)); t = math.radians(deg); p = np.asarray(v, float) - V(*pivot)
    return p * math.cos(t) + np.cross(a, p) * math.sin(t) + np.outer(p @ a, a) * (1 - math.cos(t)) + V(*pivot)


def blob(name, parts, voxel, mat=None, smooth=3, parent=None):
    """union of closed parts as ONE soft skin (voxel remesh + relax): the soft-sculpt look"""
    v, f = join(parts); o = obj(name, v, f); m = o.modifiers.new("r", "REMESH"); m.mode = "VOXEL"; m.voxel_size = voxel; m.use_smooth_shade = True
    if smooth: s = o.modifiers.new("s", "SMOOTH"); s.factor = .5; s.iterations = smooth
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); old = o.data; o.modifiers.clear(); o.data = me; bpy.data.meshes.remove(old)
    me.materials.clear()
    if mat: me.materials.append(mat)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    if parent: o.parent = parent
    return o


def nz(p, s, seed=0.0, oct=1):
    """smooth noise -1..1 at points p (scale s per axis)"""
    q = np.asarray(p, float) * np.asarray(s, float) + seed
    return np.array([sum(noise.noise(Vector(x * 2 ** k)) / 2 ** k for k in range(oct)) for x in q])


# ------------------------------------------------ materials
class Mat:
    """principled material with optional colour layers driven by mesh attributes"""
    def __init__(s, name, col, rough=.6, spec=.35, sss=0., sheen=0., bump=0., bscale=300., metal=0., coat=0.):
        m = s.m = bpy.data.materials.new(name); m.use_nodes = True; s.N, s.L = m.node_tree.nodes, m.node_tree.links; b = s.b = s.N["Principled BSDF"]
        rgb = s.N.new("ShaderNodeRGB"); rgb.outputs[0].default_value = hexc(col) if isinstance(col, str) else col; s.c = rgb.outputs[0]
        b.inputs["Roughness"].default_value = rough; b.inputs["Specular IOR Level"].default_value = spec; b.inputs["Metallic"].default_value = metal
        b.inputs["Coat Weight"].default_value = coat; b.inputs["Sheen Weight"].default_value = sheen; b.inputs["Sheen Roughness"].default_value = .45
        if sss: b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Subsurface Radius"].default_value = (1, .35, .2); b.inputs["Subsurface Scale"].default_value = .012
        s.tc = s.N.new("ShaderNodeTexCoord")
        if bump:
            n = s.N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = bscale; n.inputs["Detail"].default_value = 3; s.L.new(s.tc.outputs["Object"], n.inputs["Vector"])
            k = s.N.new("ShaderNodeBump"); k.inputs["Strength"].default_value = bump; k.inputs["Distance"].default_value = .002; s.L.new(n.outputs["Fac"], k.inputs["Height"]); s.L.new(k.outputs[0], b.inputs["Normal"])
        s.done()

    def done(s): s.L.new(s.c, s.b.inputs["Base Color"]); return s

    def fac(s, attr=None, lo=0., hi=1., dots=None, noise_=None):
        """a 0..1 factor: an attribute, optionally broken into dots (scale, size)"""
        out = None
        if attr: a = s.N.new("ShaderNodeAttribute"); a.attribute_name = attr; r = s.N.new("ShaderNodeMapRange"); r.inputs["From Min"].default_value = lo; r.inputs["From Max"].default_value = hi; s.L.new(a.outputs["Fac"], r.inputs["Value"]); out = r.outputs[0]
        if dots:
            v = s.N.new("ShaderNodeTexVoronoi"); v.inputs["Scale"].default_value = dots[0]; s.L.new(s.tc.outputs["Object"], v.inputs["Vector"]); r = s.N.new("ShaderNodeMapRange"); r.inputs["From Min"].default_value = dots[1]; r.inputs["From Max"].default_value = dots[1] * .6; s.L.new(v.outputs["Distance"], r.inputs["Value"])
            if out: m = s.N.new("ShaderNodeMath"); m.operation = "MULTIPLY"; s.L.new(out, m.inputs[0]); s.L.new(r.outputs[0], m.inputs[1]); out = m.outputs[0]
            else: out = r.outputs[0]
        return out

    def layer(s, col, f, amount=1.0, mode="MIX"):
        x = s.N.new("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = mode; s.L.new(s.c, x.inputs["A"]); x.inputs["B"].default_value = hexc(col) if isinstance(col, str) else col
        m = s.N.new("ShaderNodeMath"); m.operation = "MULTIPLY"; m.inputs[1].default_value = amount; s.L.new(f, m.inputs[0]); s.L.new(m.outputs[0], x.inputs["Factor"]); s.c = x.outputs["Result"]; return s.done()
