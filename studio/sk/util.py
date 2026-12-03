"""Small helpers shared by the studio engine: easing, key tracks, noise, frames, materials."""
import math
import bpy
from mathutils import Vector, Matrix, Quaternion, Euler, noise

FPS = 30


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def smoother(x):
    x = clamp(x)
    return x * x * x * (x * (x * 6 - 15) + 10)


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def ease_in(x):
    x = clamp(x)
    return x ** 3


def back_out(x, s=1.70158):
    """Overshoots then settles: for snappy poses."""
    x = clamp(x) - 1
    return x * x * ((s + 1) * x + s) + 1


EASES = {"s": smoother, "o": ease_out, "i": ease_in, "b": back_out, "l": lambda x: clamp(x), "h": lambda x: 0.0}


def lerp(a, b, t):
    return a + (b - a) * t


class Track:
    """Key poses over frames. keys: [(frame, value, ease)] where value is a float, tuple or Vector.
    ease names how we arrive at that key: s smooth, o ease-out, i ease-in, b overshoot, l linear, h hold (step)."""

    def __init__(self, keys):
        self.keys = sorted([(k[0], k[1], k[2] if len(k) > 2 else "s") for k in keys], key=lambda k: k[0])

    def __call__(self, f):
        ks = self.keys
        if f <= ks[0][0]:
            return _v(ks[0][1])
        for (f0, v0, _), (f1, v1, e) in zip(ks, ks[1:]):
            if f <= f1:
                t = EASES[e]((f - f0) / max(1e-6, f1 - f0))
                a, b = _v(v0), _v(v1)
                return a + (b - a) * t
        return _v(ks[-1][1])


def _v(x):
    if isinstance(x, (tuple, list)):
        return Vector(x)
    if isinstance(x, Vector):
        return x.copy()
    return float(x)


def n1(x, seed=0.0):
    """Smooth noise in about [-1, 1]."""
    return noise.noise(Vector((x, seed * 13.37, seed * 7.1 + 0.5))) * 1.6


def fbm(x, seed=0.0, octaves=3):
    s, a, f = 0.0, 1.0, 1.0
    for _ in range(octaves):
        s += a * n1(x * f, seed + f)
        a *= 0.5
        f *= 2.03
    return s / 1.75


def frame_map(d_rest, s_rest, d_new, s_new):
    """Rotation that takes the rest frame (direction d, side s) to the new one. Twist-stable."""
    def basis(d, s):
        d = Vector(d).normalized()
        s = Vector(s)
        s = (s - d * s.dot(d))
        if s.length < 1e-6:
            s = d.orthogonal()
        s.normalize()
        return Matrix((d, s, d.cross(s))).transposed()
    return basis(d_new, s_new) @ basis(d_rest, s_rest).transposed()


def two_bone_ik(a, b, root, target, pole, rel_root=False):
    """Elbow position for a two-bone limb (lengths a, b) from root to target, bending toward pole.
    rel_root=True: the bend direction is measured from the root (correct anywhere in the world). The default
    (False) keeps the v1 behaviour, which measured from the world origin and is only right near the origin."""
    root, target, pole = Vector(root), Vector(target), Vector(pole)
    if rel_root:
        pole = pole - root
    d = target - root
    L = max(1e-4, min(d.length, (a + b) * 0.999))
    dn = d.normalized()
    target = root + dn * L
    x = (a * a - b * b + L * L) / (2 * L)
    h = math.sqrt(max(0.0, a * a - x * x))
    side = pole - dn * pole.dot(dn)
    if side.length < 1e-6:
        side = dn.orthogonal()
    side.normalize()
    return root + dn * x + side * h, target


# ---------- materials ----------
def principled(name, color, rough=0.5, **kw):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    for k, v in kw.items():
        key = {"sss": "Subsurface Weight", "sss_r": "Subsurface Radius", "sss_s": "Subsurface Scale",
               "sheen": "Sheen Weight", "sheen_tint": "Sheen Tint", "spec": "Specular IOR Level",
               "emit": "Emission Color", "emit_s": "Emission Strength", "coat": "Coat Weight",
               "metal": "Metallic", "alpha": "Alpha", "trans": "Transmission Weight"}[k]
        if isinstance(v, tuple) and len(v) == 3 and key in ("Emission Color", "Sheen Tint"):
            v = (*v, 1)
        b.inputs[key].default_value = v
    return m


def nodes(m):
    return m.node_tree.nodes, m.node_tree.links


def hexc(h):
    """'#ff8800' -> linear RGB tuple."""
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def link_obj(obj, coll=None):
    (coll or bpy.context.scene.collection).objects.link(obj)
    return obj


def mesh_obj(name, verts, faces, mat=None, smooth_shade=True, coll=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    if smooth_shade:
        me.shade_smooth()
    ob = bpy.data.objects.new(name, me)
    if mat:
        me.materials.append(mat)
    return link_obj(ob, coll)


def uv_sphere(r=1.0, seg=32, rings=16, center=(0, 0, 0), scale=(1, 1, 1), zmin=-1.0, zmax=1.0):
    """Vertices/faces of a (part) sphere: keeps rings whose z/r is in [zmin, zmax]."""
    verts, faces = [], []
    th = [math.acos(clamp(z, -1, 1)) for z in (zmax, zmin)]
    t0, t1 = th[0], th[1]
    for i in range(rings + 1):
        t = t0 + (t1 - t0) * i / rings
        for j in range(seg):
            p = 2 * math.pi * j / seg
            v = Vector((math.sin(t) * math.cos(p), math.sin(t) * math.sin(p), math.cos(t)))
            verts.append(Vector(center) + Vector((v.x * scale[0], v.y * scale[1], v.z * scale[2])) * r)
    for i in range(rings):
        for j in range(seg):
            a, b = i * seg + j, i * seg + (j + 1) % seg
            faces.append((a, b, b + seg, a + seg))
    capped = False
    if zmax >= 0.999:
        verts.append(Vector(center) + Vector((0, 0, r * scale[2])))
        top = len(verts) - 1
        faces += [(top, (j + 1) % seg, j) for j in range(seg)]
        capped = True
    if zmin <= -0.999:
        verts.append(Vector(center) - Vector((0, 0, r * scale[2])))
        bot = len(verts) - 1
        base = rings * seg
        faces += [(bot, base + j, base + (j + 1) % seg) for j in range(seg)]
    return verts, faces


def loft(path, seg=24, cap0=True, cap1=True, ref=Vector((0, 1, 0))):
    """Tube through path points. path: [(pos, rx, ry)] (ry defaults to rx). Returns verts, faces, ring index per vert."""
    pts = [Vector(p[0]) for p in path]
    verts, faces, ring_of = [], [], []
    n = len(pts)
    for i, p in enumerate(path):
        t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        side = ref - t * ref.dot(t)
        if side.length < 1e-5:
            side = t.orthogonal()
        side.normalize()
        up = t.cross(side)
        rx = p[1]
        ry = p[2] if len(p) > 2 else p[1]
        for j in range(seg):
            a = 2 * math.pi * j / seg
            verts.append(pts[i] + side * math.cos(a) * ry + up * math.sin(a) * rx)
            ring_of.append(i)
    for i in range(n - 1):
        for j in range(seg):
            a, b = i * seg + j, i * seg + (j + 1) % seg
            faces.append((a, b, b + seg, a + seg))
    if cap0:
        t = (pts[1] - pts[0]).normalized()
        verts.append(pts[0] - t * path[0][1] * 0.55)
        ring_of.append(-1)
        c = len(verts) - 1
        faces += [(c, (j + 1) % seg, j) for j in range(seg)]
    if cap1:
        t = (pts[-1] - pts[-2]).normalized()
        verts.append(pts[-1] + t * path[-1][1] * 0.55)
        ring_of.append(n)
        c = len(verts) - 1
        base = (n - 1) * seg
        faces += [(c, base + j, base + (j + 1) % seg) for j in range(seg)]
    return verts, faces, ring_of


def add_subsurf(ob, levels=1, render=2):
    m = ob.modifiers.new("subd", "SUBSURF")
    m.levels = levels
    m.render_levels = render
    return m


def key_obj(ob, f, loc=None, rot=None, scale=None):
    if loc is not None:
        ob.location = loc
        ob.keyframe_insert("location", frame=f)
    if rot is not None:
        if isinstance(rot, Quaternion):
            ob.rotation_mode = "QUATERNION"
            ob.rotation_quaternion = rot
            ob.keyframe_insert("rotation_quaternion", frame=f)
        else:
            ob.rotation_euler = rot
            ob.keyframe_insert("rotation_euler", frame=f)
    if scale is not None:
        ob.scale = scale
        ob.keyframe_insert("scale", frame=f)


def linear_keys(idblock):
    """Make every key on an ID linear (we key every frame, so no overshoot between them)."""
    ad = getattr(idblock, "animation_data", None)
    if not ad or not ad.action:
        return
    try:
        curves = ad.action.fcurves
    except AttributeError:  # layered actions (4.4+)
        curves = [fc for layer in ad.action.layers for strip in layer.strips
                  for bag in strip.channelbags for fc in bag.fcurves]
    for fc in curves:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
