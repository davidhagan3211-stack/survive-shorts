"""Nina: a skinned 3D cartoon character with a bone rig, a puppet solver (FK torso, analytic IK limbs),
spring chains (scarf, ponytail, pom-pom) and a face rig (lids, pupils, brows, shape-keyed mouth with teeth)."""
import math
import bpy
from mathutils import Vector, Matrix, Quaternion, Euler
from .util import (principled, nodes, hexc, mesh_obj, uv_sphere, loft, add_subsurf, frame_map, two_bone_ik,
                   clamp, smooth, link_obj)

# ---------------------------------------------------------------- rest skeleton (character space: faces -Y, Z up)
HC = Vector((0, 0, 1.50))   # head centre
HR = 0.25                   # head radius
B = {  # name: (head, tail, parent)
    "root": ((0, 0, 0), (0, 0.3, 0), None),
    "pelvis": ((0, 0, 0.80), (0, 0, 0.95), "root"),
    "spine": ((0, 0, 0.95), (0, 0, 1.17), "pelvis"),
    "neck": ((0, 0, 1.17), (0, 0, 1.26), "spine"),
    "head": ((0, 0, 1.26), (0, 0, 1.76), "neck"),
    "pom": ((0, 0.03, 1.785), (0, 0.03, 1.86), "head"),
    "pony0": ((0, 0.215, 1.40), (0, 0.29, 1.31), "head"),
    "pony1": ((0, 0.29, 1.31), (0, 0.325, 1.20), "pony0"),
    "pony2": ((0, 0.325, 1.20), (0, 0.335, 1.09), "pony1"),
}
for s, x in (("R", -1), ("L", 1)):
    B.update({
        f"clav.{s}": ((0.04 * x, 0, 1.12), (0.18 * x, 0, 1.13), "spine"),
        f"upper.{s}": ((0.18 * x, 0, 1.13), (0.245 * x, 0.0, 0.89), f"clav.{s}"),
        f"fore.{s}": ((0.245 * x, 0, 0.89), (0.285 * x, 0, 0.67), f"upper.{s}"),
        f"hand.{s}": ((0.285 * x, 0, 0.67), (0.295 * x, 0, 0.57), f"fore.{s}"),
        f"thigh.{s}": ((0.095 * x, 0, 0.80), (0.10 * x, 0, 0.44), "pelvis"),
        f"shin.{s}": ((0.10 * x, 0, 0.44), (0.10 * x, 0, 0.10), f"thigh.{s}"),
        f"foot.{s}": ((0.10 * x, 0, 0.10), (0.10 * x, -0.14, 0.035), f"shin.{s}"),
    })
SCARF = {"A": [(-0.075, 0.105, 1.185), (-0.085, 0.155, 1.10), (-0.09, 0.185, 1.01), (-0.095, 0.205, 0.92), (-0.10, 0.215, 0.83)],
         "B": [(-0.02, 0.12, 1.18), (-0.03, 0.175, 1.105), (-0.035, 0.205, 1.025), (-0.04, 0.225, 0.945)]}
for k, pts in SCARF.items():
    for i in range(len(pts) - 1):
        B[f"scarf{k}{i}"] = (pts[i], pts[i + 1], "spine" if i == 0 else f"scarf{k}{i - 1}")
CHAINS = {"pony": ["pony0", "pony1", "pony2"], "scarfA": [f"scarfA{i}" for i in range(4)],
          "scarfB": [f"scarfB{i}" for i in range(3)], "pom": ["pom"]}
ORDER = []


def _order():
    left = list(B)
    while left:
        for n in list(left):
            p = B[n][2]
            if p is None or p in ORDER:
                ORDER.append(n)
                left.remove(n)


_order()
REST = {n: Vector(v[0]) for n, v in B.items()}
TAIL = {n: Vector(v[1]) for n, v in B.items()}
EYES = {s: (Vector((0.37 * x, -1, 0.07)).normalized()) for s, x in (("R", -1), ("L", 1))}
BROWS = {s: (Vector((0.39 * x, -1, 0.34)).normalized()) for s, x in (("R", -1), ("L", 1))}
MOUTH_D = Vector((0, -1, -0.43)).normalized()
LENS_REST = Vector((-0.29, -0.175, 0.607))   # flashlight lens in the right fist, beam along -Y
GRIP_TOP_REST = Vector((-0.29, -0.06, 0.64))  # top of the barrel (where the left palm smacks)

COL = dict(skin=hexc("#f5c2a0"), jacket=hexc("#e8402e"), pants=hexc("#1d2a4d"), boot=hexc("#6b3a1e"),
           fur=hexc("#f1e6d2"), mitt=hexc("#18b3a4"), beanie=hexc("#18b3a4"), scarf=hexc("#ffbe21"),
           hair=hexc("#4a2615"), brow=hexc("#3a1d10"), torch=hexc("#ffd21a"))


# ---------------------------------------------------------------- character styles (additive: {} = v1 Nina, identical)
# Same skeleton for every style: all motions, IK targets and the torch grip stay valid. A style only changes mesh
# volumes, face shapes, hair/hat/clothes and colours.
# WARDROBE: an outfit = clothing colours + garment choices; it never touches the identity (face, body, hair, skin).
# New outfits are added only when a story needs one; each must pass the motion test boards without clipping.
OUTFITS = {
    "max_winter": {   # LOCKED with Max v1 (approved 2026-12-03): orange puffer, navy watch cap + neck gaiter
        "col": dict(jacket=hexc("#f0761c"), pants=hexc("#283041"), boot=hexc("#4a2c18"), mitt=hexc("#3b4a5e"),
                    beanie=hexc("#2c4766"), scarf=hexc("#2c4766"), fur=hexc("#e9dcc6")),
        "hat": "watchcap", "scarf": "gaiter",
    },
    # (2026-12-04) at home: teal knit hoodie (rolled hood collar = the gaiter), grey joggers, dark slippers, bare hands.
    # The navy watch cap stays: part of Max's locked silhouette (the hair under it was never designed).
    "max_home": {
        "col": dict(jacket=hexc("#2b8a7e"), pants=hexc("#5a5e66"), boot=hexc("#2e3138"), mitt=hexc("#f5c2a0"),
                    beanie=hexc("#2c4766"), scarf=hexc("#2b8a7e"), fur=hexc("#22716a")),
        "hat": "watchcap", "scarf": "gaiter", "jacket_style": "hoodie", "hands": "skin",
    },
    # (2026-12-04) street extras for gravity_rework (secondary characters, Nina's identity; Max is never restyled)
    "ped_jogger": {   # pink running hoodie, black leggings, white trainers, bare hands
        "col": dict(jacket=hexc("#e8457a"), pants=hexc("#22252b"), boot=hexc("#f2f2f2"), mitt=hexc("#f5c2a0"),
                    beanie=hexc("#22252b"), scarf=hexc("#e8457a"), fur=hexc("#c73766")),
        "hat": "watchcap", "scarf": "gaiter", "jacket_style": "hoodie", "hands": "skin",
    },
    "ped_commuter": {  # mustard puffer, navy trousers, brown shoes, green bobble hat + scarf
        "col": dict(jacket=hexc("#e3b23c"), pants=hexc("#1f2f52"), boot=hexc("#5a3520"), mitt=hexc("#1f2f52"),
                    beanie=hexc("#3c8d5a"), scarf=hexc("#3c8d5a"), fur=hexc("#f1e6d2")),
    },
}

# IDENTITY: who the character is. LOCKED once approved (git tag character-max-v1): never redesign these values.
STYLES = {
    "nina": {},       # approved v1 (secondary character): the defaults everywhere, identical to look-v1-approved
    "max": {          # PRIMARY recurring character (approved 2026-12-03)
        "col": dict(hair=hexc("#2e1b10"), brow=hexc("#24140b")),
        "blush": 0.35,                     # cold cheeks, but less "cute"
        "torso": 1.07, "torso_y": 1.06,    # thicker torso
        "shoulder": 0.030,                 # extra width at the shoulder line
        "arm": 1.16, "leg": 1.13, "hand": 1.17, "boot": 1.13,
        "jaw": 0.8,                        # squarer lower face (0 = round)
        "chin": 0.012,                     # chin pushed slightly forward/down
        "eye": (0.94, 0.97, 0.80),         # eye size scale (x, depth, height): less tall = less cute
        "brow": dict(len=1.15, thick=1.6, arch=0.4, drop=-0.006),
        "mouth_w": 1.12,
        "nose": (0.044, (1.0, 0.95, 0.9)),
        "lid": 5.0,                        # upper lids sit a little lower: calmer, confident look
        "hair": "short",
        "outfit": "max_winter",
    },
}


def resolve_style(style, outfit=None):
    """identity + outfit -> one flat style dict (outfit colours/garments layered over the identity)."""
    S = STYLES.get(style, {}) if isinstance(style, str) or style is None else style
    o = outfit or S.get("outfit")
    if not o:
        return S
    O = OUTFITS[o]
    R = dict(S)
    R.update({k: v for k, v in O.items() if k != "col"})
    R["col"] = dict(S.get("col", {}), **O.get("col", {}))
    return R


# ---------------------------------------------------------------- materials
def _mats(style=None):
    style = style or {}
    COL_ = dict(COL, **style.get("col", {}))
    M = {}
    m = principled("skin", COL["skin"], 0.45, sss=0.25, sss_r=(1.0, 0.35, 0.2), sss_s=0.04)
    n, l = nodes(m)
    # cold cheeks + nose: blush where the object coordinates are near the cheek points
    tc = n.new("ShaderNodeTexCoord")
    mix = n.new("ShaderNodeMix"); mix.data_type = "RGBA"
    mix.inputs[6].default_value = (*COL["skin"], 1)
    mix.inputs[7].default_value = (*hexc("#f2786a"), 1)
    acc = None
    for c in ((-0.155, -0.175, 1.425), (0.155, -0.175, 1.425), (0, -0.25, 1.465)):
        vm = n.new("ShaderNodeVectorMath"); vm.operation = "DISTANCE"
        vm.inputs[1].default_value = c
        l.new(tc.outputs["Object"], vm.inputs[0])
        mr = n.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = 0.075
        mr.inputs["From Max"].default_value = 0.01
        l.new(vm.outputs["Value"], mr.inputs["Value"])
        if acc is None:
            acc = mr
        else:
            mx = n.new("ShaderNodeMath"); mx.operation = "MAXIMUM"
            l.new(acc.outputs[0], mx.inputs[0]); l.new(mr.outputs[0], mx.inputs[1])
            acc = mx
    sm = n.new("ShaderNodeMath"); sm.operation = "MULTIPLY"; sm.inputs[1].default_value = style.get("blush", 0.75)
    l.new(acc.outputs[0], sm.inputs[0])
    l.new(sm.outputs[0], mix.inputs[0])
    l.new(mix.outputs[2], n["Principled BSDF"].inputs["Base Color"])
    M["skin"] = m

    def quilted(name, col, spacing, rough=0.38):
        m = principled(name, col, rough, sheen=0.4, sheen_tint=(1, 1, 1), coat=0.15)
        n, l = nodes(m)
        tc = n.new("ShaderNodeTexCoord")
        w = n.new("ShaderNodeTexWave"); w.wave_type = "BANDS"; w.bands_direction = "Z"
        w.inputs["Scale"].default_value = spacing
        w.inputs["Distortion"].default_value = 0.4
        l.new(tc.outputs["Object"], w.inputs["Vector"])
        bump = n.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25
        bump.inputs["Distance"].default_value = 0.01
        l.new(w.outputs["Fac"], bump.inputs["Height"])
        nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 180
        b2 = n.new("ShaderNodeBump"); b2.inputs["Strength"].default_value = 0.06
        l.new(tc.outputs["Object"], nz.inputs["Vector"]); l.new(nz.outputs["Fac"], b2.inputs["Height"])
        l.new(bump.outputs["Normal"], b2.inputs["Normal"])
        l.new(b2.outputs["Normal"], n["Principled BSDF"].inputs["Normal"])
        return m

    M["jacket"] = quilted("jacket", COL_["jacket"], 1.0)
    _hoodie = style.get("jacket_style") == "hoodie"
    M["pants"] = principled("pants", COL_["pants"], 0.7, sheen=0.3)

    def knit(name, col, scale=60):
        m = principled(name, col, 0.85, sheen=0.3, sheen_tint=(1, 1, 1))
        n, l = nodes(m)
        tc = n.new("ShaderNodeTexCoord")
        w = n.new("ShaderNodeTexWave"); w.wave_type = "BANDS"; w.bands_direction = "X"
        w.inputs["Scale"].default_value = scale
        l.new(tc.outputs["Object"], w.inputs["Vector"])
        nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 400
        l.new(tc.outputs["Object"], nz.inputs["Vector"])
        add = n.new("ShaderNodeMath"); add.operation = "ADD"
        l.new(w.outputs["Fac"], add.inputs[0]); l.new(nz.outputs["Fac"], add.inputs[1])
        bump = n.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.45
        bump.inputs["Distance"].default_value = 0.004
        l.new(add.outputs[0], bump.inputs["Height"])
        l.new(bump.outputs["Normal"], n["Principled BSDF"].inputs["Normal"])
        return m

    M["beanie"] = knit("beanie", COL_["beanie"], 70 if not style else 110)
    M["mitt"] = knit("mitt", COL_["mitt"], 90)
    if _hoodie:                                   # (2026-12-04 outfit option) soft knit instead of the quilted puffer
        M["jacket"] = knit("jacket", COL_["jacket"], 38)
    if style.get("hands") == "skin":              # bare hands (same mitten-shaped hands, skin material)
        M["mitt"] = principled("hand_skin", COL["skin"], 0.45, sss=0.25, sss_r=(1.0, 0.35, 0.2), sss_s=0.04)
    M["scarf"] = knit("scarf", COL_["scarf"], 55)
    M["fur"] = knit("fur", COL_["fur"], 200)
    M["boot"] = principled("boot", COL_["boot"], 0.55, coat=0.3)
    M["sole"] = principled("sole", hexc("#2a1a12"), 0.8)
    M["hair"] = principled("hair", COL_["hair"], 0.35, coat=0.4, sheen=0.3)
    M["brow"] = principled("brow", COL_["brow"], 0.6)
    M["eye"] = principled("eyewhite", (0.92, 0.93, 0.95), 0.18, coat=0.6, emit=(1, 1, 1), emit_s=0.04)
    M["pupil"] = principled("pupil", hexc("#1c120d"), 0.08, coat=1.0)
    M["glint"] = principled("glint", (1, 1, 1), 0.2, emit=(1, 1, 1), emit_s=6.0)
    M["nose"] = M["skin"]
    # eyelids: skin with a dark lash line along the cut edge (generated z near 0)
    m = principled("lid", COL["skin"], 0.45, sss=0.2, sss_r=(1.0, 0.35, 0.2), sss_s=0.04)
    n, l = nodes(m)
    tc = n.new("ShaderNodeTexCoord"); sep = n.new("ShaderNodeSeparateXYZ")
    l.new(tc.outputs["Object"], sep.inputs[0])
    ab = n.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"; l.new(sep.outputs["Z"], ab.inputs[0])
    mr = n.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.10; mr.inputs["From Max"].default_value = 0.2
    l.new(ab.outputs[0], mr.inputs["Value"])
    mix = n.new("ShaderNodeMix"); mix.data_type = "RGBA"
    mix.inputs[6].default_value = (*hexc("#2b140a"), 1); mix.inputs[7].default_value = (*COL["skin"], 1)
    l.new(mr.outputs[0], mix.inputs[0]); l.new(mix.outputs[2], n["Principled BSDF"].inputs["Base Color"])
    M["lid"] = m
    # mouth: dark inside, teeth band (v < object prop "teeth"), tongue at the bottom
    m = principled("mouth", hexc("#5a0f1c"), 0.4)
    n, l = nodes(m)
    uv = n.new("ShaderNodeUVMap"); uv.uv_map = "uv"
    sep = n.new("ShaderNodeSeparateXYZ"); l.new(uv.outputs["UV"], sep.inputs[0])
    at = n.new("ShaderNodeAttribute"); at.attribute_type = "OBJECT"; at.attribute_name = "teeth"
    lt = n.new("ShaderNodeMath"); lt.operation = "LESS_THAN"
    l.new(sep.outputs["Y"], lt.inputs[0]); l.new(at.outputs["Fac"], lt.inputs[1])
    tg = n.new("ShaderNodeMapRange"); tg.inputs["From Min"].default_value = 0.62; tg.inputs["From Max"].default_value = 0.9
    l.new(sep.outputs["Y"], tg.inputs["Value"])
    m1 = n.new("ShaderNodeMix"); m1.data_type = "RGBA"
    m1.inputs[6].default_value = (*hexc("#4a0a16"), 1); m1.inputs[7].default_value = (*hexc("#e0566a"), 1)
    l.new(tg.outputs[0], m1.inputs[0])
    m2 = n.new("ShaderNodeMix"); m2.data_type = "RGBA"
    m2.inputs[7].default_value = (0.95, 0.93, 0.88, 1)
    l.new(lt.outputs[0], m2.inputs[0]); l.new(m1.outputs[2], m2.inputs[6])
    l.new(m2.outputs[2], n["Principled BSDF"].inputs["Base Color"])
    M["mouth"] = m
    M["torch"] = principled("torch", COL["torch"], 0.3, coat=0.8)
    M["torch_dark"] = principled("torch_dark", hexc("#1b1b1f"), 0.35, metal=0.6)
    lens = principled("lens", (1, 0.95, 0.8), 0.05, emit=(1.0, 0.93, 0.78), emit_s=0.0)
    M["lens"] = lens
    return M


# ---------------------------------------------------------------- geometry helpers
def _skin(ob, arm, weights):
    """weights: list per vertex of {bone: w}."""
    groups = {}
    for i, ws in enumerate(weights):
        tot = sum(ws.values()) or 1
        for bn, w in ws.items():
            if bn not in groups:
                groups[bn] = ob.vertex_groups.new(name=bn)
            groups[bn].add([i], w / tot, "REPLACE")
    mod = ob.modifiers.new("arm", "ARMATURE")
    mod.object = arm
    ob.modifiers.move(len(ob.modifiers) - 1, 0)
    return ob


def _rigid(ob, arm, bone):
    return _skin(ob, arm, [{bone: 1.0}] * len(ob.data.vertices))


def _chain_rings(pts, radii, bones, per=6, blend=0.35, bump=None):
    """Ring path along joint points with per-ring bone weights blended near the joints."""
    path, ws = [], []
    nseg = len(pts) - 1
    for s in range(nseg):
        a, b = Vector(pts[s]), Vector(pts[s + 1])
        for k in range(per + (1 if s == nseg - 1 else 0)):
            t = k / per
            p = a.lerp(b, t)
            r = radii[s] + (radii[s + 1] - radii[s]) * t
            if bump:
                r *= 1 + bump * math.sin(math.pi * (s + t) * 2.0) ** 2
            w = {}
            bi = min(s, len(bones) - 1)
            w[bones[bi]] = 1.0
            if t < blend and s > 0:
                f = 0.5 + 0.5 * t / blend
                w = {bones[bi]: f, bones[min(s - 1, len(bones) - 1)]: 1 - f}
            elif t > 1 - blend and s < nseg - 1:
                f = 0.5 + 0.5 * (1 - t) / blend
                w = {bones[bi]: f, bones[min(s + 1, len(bones) - 1)]: 1 - f}
            path.append((p, r))
            ws.append(w)
    return path, ws


def _tube(name, arm, pts, radii, bones, mat, seg=20, per=6, bump=None, ref=Vector((0, 1, 0)), caps=(True, True), rx_scale=1.0):
    path, ws = _chain_rings(pts, radii, bones, per=per, bump=bump)
    path = [(p, r * rx_scale, r) for p, r in path]
    v, f, ring = loft(path, seg=seg, cap0=caps[0], cap1=caps[1], ref=ref)
    weights = [ws[clamp(r, 0, len(ws) - 1).__int__()] if r >= 0 else ws[0] for r in ring]
    ob = mesh_obj(name, v, f, mat)
    _skin(ob, arm, weights)
    add_subsurf(ob, 1, 2)
    return ob


# ---------------------------------------------------------------- build
class Nina:
    def __init__(self, coll, style=None, outfit=None):
        self.coll = coll
        self.S = resolve_style(style, outfit)
        self.M = _mats(self.S)
        self._armature()
        self._body()
        self._head()
        self._face()
        self._torch()
        self.objs = [o for o in coll.objects]

    # --- rig
    def _armature(self):
        ad = bpy.data.armatures.new("nina_rig")
        arm = bpy.data.objects.new("nina_rig", ad)
        self.coll.objects.link(arm)
        bpy.context.view_layer.objects.active = arm
        bpy.ops.object.mode_set(mode="EDIT")
        for n in ORDER:
            h, t, p = B[n]
            eb = ad.edit_bones.new(n)
            eb.head, eb.tail = h, t
            eb.roll = 0
            if p:
                eb.parent = ad.edit_bones[p]
                eb.use_connect = False
            eb.use_deform = n != "root"
        bpy.ops.object.mode_set(mode="OBJECT")
        for pb in arm.pose.bones:
            pb.rotation_mode = "QUATERNION"
        arm.hide_render = True
        self.arm = arm

    def _body(self):
        arm, M = self.arm, self.M
        # torso: puffer jacket with real quilted bulges
        path, ws = [], []
        prof = [(0.655, 0.150, 0.128), (0.69, 0.178, 0.150), (0.76, 0.192, 0.162), (0.86, 0.198, 0.168),
                (0.96, 0.203, 0.172), (1.05, 0.200, 0.170), (1.11, 0.188, 0.160), (1.16, 0.160, 0.140),
                (1.20, 0.115, 0.100), (1.235, 0.075, 0.068)]
        z = prof[0][0]
        while z <= prof[-1][0] + 1e-6:
            for (z0, a0, b0), (z1, a1, b1) in zip(prof, prof[1:]):
                if z0 <= z <= z1:
                    t = (z - z0) / (z1 - z0)
                    rx, ry = a0 + (a1 - a0) * t, b0 + (b1 - b0) * t
                    break
            q = 1 + 0.045 * math.sin(math.pi * (z - 0.70) / 0.09) ** 2 * (1 if 0.68 < z < 1.13 else 0)
            if self.S.get("jacket_style") == "hoodie":       # no quilted bulges, slightly slimmer
                q = 0.96
            S_ = self.S
            if S_:
                rx *= S_.get("torso", 1.0)
                ry *= S_.get("torso_y", 1.0)
                rx += S_.get("shoulder", 0.0) * math.exp(-((z - 1.12) / 0.06) ** 2)   # broad shoulder line
            path.append((Vector((0, 0, z)), rx * q, ry * q))
            if z < 0.88:
                w = {"pelvis": 1}
            elif z < 1.02:
                f = smooth((z - 0.88) / 0.14)
                w = {"pelvis": 1 - f, "spine": f}
            elif z < 1.17:
                w = {"spine": 1}
            else:
                f = smooth((z - 1.17) / 0.07) * 0.6
                w = {"spine": 1 - f, "neck": f}
            ws.append(w)
            z += 0.0125
        v, f, ring = loft(path, seg=32, ref=Vector((0, 1, 0)))
        weights = [ws[max(0, min(len(ws) - 1, r))] for r in ring]
        ob = mesh_obj("jacket", v, f, M["jacket"])
        _skin(ob, arm, weights)
        add_subsurf(ob, 1, 2)
        # zip + hem trim
        v, f = uv_sphere(1, 24, 10, (0, 0, 0.66), (0.155, 0.133, 0.022))
        _rigid(mesh_obj("hem", v, f, M["fur"]), arm, "pelvis")
        for s, x in (("R", -1), ("L", 1)):
            # sleeves (quilted)
            pts = [(0.10 * x, 0, 1.12), (0.18 * x, 0, 1.13), (0.245 * x, 0, 0.89), (0.285 * x, 0, 0.67)]
            ka = self.S.get("arm", 1.0)
            _tube(f"sleeve.{s}", arm, pts, [r * ka for r in (0.075, 0.085, 0.072, 0.064)],
                  [f"clav.{s}", f"upper.{s}", f"fore.{s}"], M["jacket"], per=7,
                  bump=None if self.S.get("jacket_style") == "hoodie" else 0.05)
            v, f = uv_sphere(1, 20, 8, (0.287 * x, 0, 0.665), (0.066 * ka, 0.066 * ka, 0.03))
            _rigid(mesh_obj(f"cuff.{s}", v, f, M["fur"]), arm, f"fore.{s}")
            # legs
            pts = [(0.09 * x, 0, 0.90), (0.095 * x, 0, 0.80), (0.10 * x, 0, 0.44), (0.10 * x, 0, 0.12)]
            kl = self.S.get("leg", 1.0)
            _tube(f"leg.{s}", arm, pts, [r * kl for r in (0.10, 0.095, 0.075, 0.064)], [f"thigh.{s}", f"thigh.{s}", f"shin.{s}"],
                  M["pants"], per=6)
            # boots: shaft on the shin, foot on the foot, fur cuff
            kb = self.S.get("boot", 1.0)
            v, f, _ = loft([((0.10 * x, 0.01, 0.06), 0.074 * kb), ((0.10 * x, 0.005, 0.25), 0.072 * kb)], seg=20)
            ob = mesh_obj(f"bootshaft.{s}", v, f, M["boot"])
            _rigid(ob, arm, f"shin.{s}")
            add_subsurf(ob, 1, 2)
            bs = lambda vs: [Vector((0.10 * x + (p.x - 0.10 * x) * kb, -0.03 + (p.y + 0.03) * kb, p.z * (1 + (kb - 1) * 0.6))) for p in vs]
            v, f, _ = loft([((0.10 * x, 0.06, 0.06), 0.06, 0.07), ((0.10 * x, -0.02, 0.065), 0.075, 0.074),
                            ((0.10 * x, -0.12, 0.055), 0.07, 0.06), ((0.10 * x, -0.165, 0.05), 0.05, 0.045)],
                           seg=20, ref=Vector((0, 0, 1)))
            v = [Vector((p.x, p.y, max(p.z, 0.004))) for p in v]
            if kb != 1.0:
                v = bs(v)
            ob = mesh_obj(f"boot.{s}", v, f, M["boot"])
            add_subsurf(ob, 1, 2)
            _rigid(ob, arm, f"foot.{s}")
            v, f = uv_sphere(1, 20, 8, (0.10 * x, 0.005, 0.255), (0.085 * kb, 0.085 * kb, 0.035))
            _rigid(mesh_obj(f"bootfur.{s}", v, f, M["fur"]), arm, f"shin.{s}")
            v, f = uv_sphere(1, 20, 8, (0.10 * x, -0.04, 0.012), (0.08, 0.135, 0.014))
            if kb != 1.0:
                v = bs(v)
            _rigid(mesh_obj(f"sole.{s}", v, f, M["sole"]), arm, f"foot.{s}")
            # mittens (right: fist round the torch; left: open mitten)
            if s == "R":
                v, f = uv_sphere(1, 24, 12, (-0.29, -0.01, 0.61), (0.052, 0.062, 0.058))
                parts = [(v, f), uv_sphere(1, 16, 8, (-0.255, -0.06, 0.63), (0.024, 0.03, 0.024))]
            else:
                v, f = uv_sphere(1, 24, 12, (0.292, -0.005, 0.60), (0.034, 0.058, 0.072))
                parts = [(v, f), uv_sphere(1, 16, 8, (0.278, -0.055, 0.635), (0.022, 0.026, 0.03))]
            kh = self.S.get("hand", 1.0)
            if kh != 1.0:
                hc = Vector((-0.29, -0.01, 0.61)) if s == "R" else Vector((0.292, -0.005, 0.60))
                parts = [([hc + (p - hc) * kh for p in v], f) for v, f in parts]
            for i, (v, f) in enumerate(parts):
                ob = mesh_obj(f"mitt.{s}{i}", v, f, M["mitt"])
                _rigid(ob, arm, f"hand.{s}")
        # scarf wrap + tails (spring chains)
        v, f = [], []
        for i in range(48):
            a = 2 * math.pi * i / 48
            for j in range(12):
                b = 2 * math.pi * j / 12
                r = 0.128 + 0.062 * math.cos(b)
                v.append(Vector((math.cos(a) * r, math.sin(a) * r * 0.95, 1.20 + 0.06 * math.sin(b) + 0.012 * math.cos(a))))
        for i in range(48):
            for j in range(12):
                a, b = i * 12 + j, i * 12 + (j + 1) % 12
                c, d = ((i + 1) % 48) * 12 + (j + 1) % 12, ((i + 1) % 48) * 12 + j
                f.append((a, b, c, d))
        if self.S.get("scarf") == "gaiter":     # neck gaiter: taller, snug, rolled top
            v = [Vector((p.x * 0.98, p.y * 0.98, 1.20 + (p.z - 1.20) * 1.25)) for p in v]
        ob = mesh_obj("scarf", v, f, M["scarf"])
        add_subsurf(ob, 1, 2)
        _skin(ob, arm, [{"spine": 0.5, "neck": 0.5}] * len(v))
        for k, pts in (SCARF.items() if self.S.get("scarf") != "gaiter" else []):
            bones = [f"scarf{k}{i}" for i in range(len(pts) - 1)]
            vv, ff, ww = [], [], []
            per = 5
            rows = []
            for s in range(len(pts) - 1):
                for t in range(per + (1 if s == len(pts) - 2 else 0)):
                    rows.append((Vector(pts[s]).lerp(Vector(pts[s + 1]), t / per), bones[s]))
            width, thick = 0.11, 0.02
            for p, bn in rows:
                for dx, dy in ((-width / 2, -thick), (width / 2, -thick), (width / 2, thick), (-width / 2, thick)):
                    vv.append(p + Vector((dx, dy, 0)))
                    ww.append({bn: 1.0})
            n = len(rows)
            for i in range(n - 1):
                for j in range(4):
                    a, b = i * 4 + j, i * 4 + (j + 1) % 4
                    ff.append((a, b, b + 4, a + 4))
            ff.append((0, 1, 2, 3)); ff.append(((n - 1) * 4 + 3, (n - 1) * 4 + 2, (n - 1) * 4 + 1, (n - 1) * 4))
            ob = mesh_obj(f"scarftail{k}", vv, ff, M["scarf"])
            _skin(ob, arm, ww)
            add_subsurf(ob, 1, 2)
            # fringe at the end
            end = Vector(pts[-1])
            for i in range(5):
                x = -width / 2 + width * (i + 0.5) / 5
                v, f, _ = loft([(end + Vector((x, 0, 0)), 0.006), (end + Vector((x, 0.004, -0.05)), 0.004)], seg=6)
                _rigid(mesh_obj(f"fringe{k}{i}", v, f, M["scarf"]), arm, bones[-1])

    def _head(self):
        arm, M = self.arm, self.M
        v, f = uv_sphere(HR, 48, 32, HC)
        # slightly fuller cheeks and chin
        v = [p + Vector((0, 0, 0)) if p.z > HC.z else Vector((p.x * 1.03, p.y * 1.02, p.z)) for p in v]
        jaw = self.S.get("jaw", 0.0)
        if jaw:
            v = [self._square_jaw(p, jaw) for p in v]
        ob = mesh_obj("head", v, f, M["skin"])
        add_subsurf(ob, 1, 2)
        _rigid(ob, arm, "head")
        nr, nsc = self.S.get("nose", (0.036, (1.0, 0.9, 0.85)))
        npos = HC + Vector((0, -1, -0.12)).normalized() * (HR + 0.012)
        if self.S.get("jaw"):
            npos = self._square_jaw(npos, self.S["jaw"])
        v, f = uv_sphere(nr, 16, 10, npos, nsc)
        _rigid(mesh_obj("nose", v, f, M["skin"]), arm, "head")
        # beanie: tilted shell + folded band + pom-pom (spring)
        tilt = Matrix.Rotation(math.radians(-14), 4, "X")
        bv, bf = uv_sphere(HR + 0.018, 40, 14, (0, 0, 0), zmin=0.28)
        bv = [HC + (tilt @ p) for p in bv]
        ob = mesh_obj("beanie", bv, bf, M["beanie"])
        sol = ob.modifiers.new("thick", "SOLIDIFY"); sol.thickness = 0.012
        add_subsurf(ob, 1, 2)
        _rigid(ob, arm, "head")
        zc = (HR + 0.02) * 0.30
        rr = math.sqrt((HR + 0.02) ** 2 - zc ** 2)
        v, f = [], []
        for i in range(48):
            a = 2 * math.pi * i / 48
            for j in range(12):
                b = 2 * math.pi * j / 12
                r = rr + 0.012 + 0.028 * max(0.0, math.cos(b))
                v.append(HC + tilt @ Vector((math.cos(a) * r, math.sin(a) * r, zc + 0.03 * math.sin(b))))
        for i in range(48):
            for j in range(12):
                a, b = i * 12 + j, i * 12 + (j + 1) % 12
                c, d = ((i + 1) % 48) * 12 + (j + 1) % 12, ((i + 1) % 48) * 12 + j
                f.append((a, b, c, d))
        ob = mesh_obj("beanieband", v, f, M["beanie"])
        add_subsurf(ob, 1, 2)
        _rigid(ob, arm, "head")
        if self.S.get("hat") != "watchcap":
            v, f = uv_sphere(0.072, 24, 14, (0, 0.03, 1.835))
            ob = mesh_obj("pompom", v, f, M["fur"])
            tex = bpy.data.textures.new("fluff", "CLOUDS"); tex.noise_scale = 0.02
            d = ob.modifiers.new("fluff", "DISPLACE"); d.texture = tex; d.strength = 0.022; d.mid_level = 0.5
            add_subsurf(ob, 1, 2)
            ob.modifiers.move(ob.modifiers.find("subd"), 0)
            _rigid(ob, arm, "pom")
        else:                                    # watch cap: short folded top seam instead of a pom-pom
            v, f = uv_sphere(1, 20, 8, HC + tilt @ Vector((0, 0, HR + 0.02)), (0.05, 0.035, 0.018))
            _rigid(mesh_obj("capknot", v, f, M["beanie"]), arm, "head")
        if self.S.get("hair") == "short":
            self._short_hair()
            return
        # hair: bangs + side locks + ponytail chain
        for i, (dx, dz, s) in enumerate(((-0.30, 0.36, 1.0), (-0.08, 0.40, 1.1), (0.16, 0.38, 1.0), (0.33, 0.33, 0.9))):
            d = Vector((dx, -1, dz)).normalized()
            v, f = uv_sphere(1, 16, 10, HC + d * (HR - 0.005), (0.075 * s, 0.03, 0.05))
            _rigid(mesh_obj(f"bang{i}", v, f, M["hair"]), arm, "head")
        for x in (-1, 1):
            v, f = uv_sphere(1, 16, 10, HC + Vector((0.90 * x, 0.18, -0.05)) * HR, (0.035, 0.07, 0.10))
            _rigid(mesh_obj(f"side{x}", v, f, M["hair"]), arm, "head")
        pts = [REST["pony0"], REST["pony1"], REST["pony2"], TAIL["pony2"]]
        _tube("ponytail", arm, pts, [0.045, 0.06, 0.05, 0.016], CHAINS["pony"], M["hair"], seg=16, per=6)
        v, f = uv_sphere(0.032, 16, 8, REST["pony0"] + Vector((0, 0.01, 0.005)))
        _rigid(mesh_obj("hairtie", v, f, M["scarf"]), arm, "pony0")

    def _square_jaw(self, p, k):
        """Squarer lower face: below the eye line the cross-section goes toward a rounded square, the jaw corners
        widen a little and the chin flattens and comes forward."""
        d = p - HC
        if d.z > -0.02:
            return p
        t = min(1.0, (-0.02 - d.z) / (HR * 0.75)) * k
        r = math.hypot(d.x, d.y)
        if r > 1e-6:
            ca, sa = d.x / r, d.y / r
            n = 2 + 3.0 * t
            sq = (abs(ca) ** n + abs(sa) ** n) ** (-1.0 / n)
            r2 = r * (1 + (sq - 1) * 0.8)
            r2 *= 1 + 0.10 * t * abs(ca) ** 1.5          # jaw corners: wider lower face, straighter sides
            d = Vector((ca * r2, sa * r2, d.z))
        c = self.S.get("chin", 0.0)
        if d.z < -HR * 0.6:
            w = min(1.0, (-HR * 0.6 - d.z) / (HR * 0.4))
            d.z = d.z * (1 - 0.10 * w * k)            # flatter chin bottom
            d.y -= c * w * max(0.0, -d.y / HR)        # chin forward (front only)
        return HC + d

    def _short_hair(self):
        """Short men's cut under the watch cap: fringe tufts at the brow, sideburns, a short back."""
        arm, M = self.arm, self.M
        for i, (dx, dz, sc) in enumerate(((-0.24, 0.40, 0.9), (0.02, 0.43, 1.0), (0.26, 0.40, 0.85))):
            d = Vector((dx, -1, dz)).normalized()
            v, f = uv_sphere(1, 16, 10, HC + d * (HR - 0.006), (0.07 * sc, 0.024, 0.035))
            _rigid(mesh_obj(f"tuft{i}", v, f, M["hair"]), arm, "head")
        for x in (-1, 1):                       # sideburns
            v, f = uv_sphere(1, 16, 10, HC + Vector((0.95 * x, 0.02, -0.02)) * HR, (0.022, 0.05, 0.085))
            _rigid(mesh_obj(f"sideburn{x}", v, f, M["hair"]), arm, "head")
        v, f = uv_sphere(1, 24, 12, HC + Vector((0, 0.55, 0.05)) * HR, (0.21, 0.16, 0.12))   # short back
        _rigid(mesh_obj("hairback", v, f, M["hair"]), arm, "head")

    def _face(self):
        arm, M = self.arm, self.M
        self.eye = {}
        self.lid = {}
        self.pupil = {}
        self.brow = {}
        self.brow_base = {}
        unit_v, unit_f = uv_sphere(1, 32, 16)
        hemi_v, hemi_f = uv_sphere(1.07, 32, 10, zmin=0.0)
        low_v, low_f = uv_sphere(1.06, 32, 10, zmax=0.0)
        for s in ("R", "L"):
            d = EYES[s]
            c = HC + d * (HR - 0.034)
            emp = bpy.data.objects.new(f"eye.{s}", None)
            self.coll.objects.link(emp)
            q = Vector((0, -1, 0)).rotation_difference(d)
            ex, ey, ez = self.S.get("eye", (1.0, 1.0, 1.0))
            emp.matrix_world = Matrix.Translation(c) @ q.to_matrix().to_4x4() @ Matrix.Diagonal((0.064 * ex, 0.058 * ey, 0.082 * ez, 1))
            self.eye[s] = emp
            parts = {}
            for name, (v, f, mat) in {"white": (unit_v, unit_f, M["eye"]), "lidU": (hemi_v, hemi_f, M["lid"]),
                                      "lidD": (low_v, low_f, M["lid"])}.items():
                ob = mesh_obj(f"{name}.{s}", v, f, mat)
                ob.parent = emp
                _rigid(ob, arm, "head")
                add_subsurf(ob, 1, 1)
                parts[name] = ob
            if True:
                sol = parts["lidU"].modifiers.new("thick", "SOLIDIFY"); sol.thickness = 0.06
                sol = parts["lidD"].modifiers.new("thick", "SOLIDIFY"); sol.thickness = 0.06
            self.lid[s] = (parts["lidU"], parts["lidD"])
            pv, pf = uv_sphere(1, 24, 12)
            pup = mesh_obj(f"pupil.{s}", pv, pf, M["pupil"])
            pup.parent = emp
            _rigid(pup, arm, "head")
            add_subsurf(pup, 1, 1)
            for gi, (gx, gz, gs) in enumerate(((-0.32, 0.38, 0.30), (0.30, -0.30, 0.14))):
                gv, gf = uv_sphere(1, 12, 8)
                g = mesh_obj(f"glint.{s}{gi}", gv, gf, M["glint"])
                g.parent = pup
                g.location = (gx, -0.92, gz)
                g.scale = (gs, 0.2, gs)
                _rigid(g, arm, "head")
            self.pupil[s] = pup
            # brow: curved capsule lying on the head surface
            bd = BROWS[s]
            pts = []
            bs_ = self.S.get("brow", {})
            bl, bt, ba = bs_.get("len", 1.0), bs_.get("thick", 1.0), bs_.get("arch", 1.0)
            for i in range(9):
                u = (i / 8 - 0.5)
                if bs_:   # straighter, heavier, thicker toward the inner end
                    th = (0.008 + 0.010 * math.sin((i / 8) * math.pi) ** 0.4) * bt * (1.0 + 0.25 * (0.5 - u * (1 if s == "L" else -1)) - 0.125)
                else:
                    th = 0.006 + 0.011 * math.sin((i / 8) * math.pi) ** 0.6
                pts.append((Vector((u * 0.11 * bl, 0, (0.018 * math.cos(u * math.pi) - 0.01) * ba + bs_.get("drop", 0.0))), th))
            v, f, _ = loft(pts, seg=10, ref=Vector((0, 1, 0)))
            ob = mesh_obj(f"brow.{s}", [Vector((p.x, p.y * 0.5, p.z)) for p in v], f, M["brow"])
            _rigid(ob, arm, "head")
            self.brow[s] = ob
            self._brow_base(s)
        self._mouth()

    def _brow_base(self, s):
        bd = BROWS[s]
        q = Vector((0, -1, 0)).rotation_difference(bd)
        self.brow_base[s] = Matrix.Translation(HC + bd * (HR + 0.004)) @ q.to_matrix().to_4x4()

    def _mouth(self):
        NU, NV = 22, 7
        tx = Vector((1, 0, 0))
        ty = (Vector((0, 0, 1)) - MOUTH_D * MOUTH_D.z).normalized()

        def shape(w, up, lo, dy=0.0):
            out = []
            for j in range(NV):
                vv = j / (NV - 1)
                for i in range(NU):
                    u = -1 + 2 * i / (NU - 1)
                    x = u * w * self.S.get("mouth_w", 1.0) / 2
                    y = up(u) + (lo(u) - up(u)) * vv + dy
                    q = MOUTH_D + tx * (x / HR) + ty * (y / HR)
                    pt = HC + q.normalized() * (HR + 0.0035)
                    if self.S.get("jaw"):
                        pt = self._square_jaw(pt, self.S["jaw"])     # follow the reshaped face surface
                        pt = HC + (pt - HC) * 1.014                     # clear the subdivided skin
                    out.append(pt)
            return out
        sq = lambda u: math.sqrt(max(0.0, 1 - u * u))
        S = {
            "rest": shape(0.085, lambda u: 0.007 * u * u - 0.001, lambda u: 0.007 * u * u - 0.001 - 0.007 * (1 - u * u)),
            "o": shape(0.052, lambda u: 0.028 * sq(u), lambda u: -0.034 * sq(u)),
            "grin": shape(0.155, lambda u: 0.014 + 0.012 * u * u, lambda u: 0.026 - 0.09 * (1 - u * u) ** 0.8 * (1 if abs(u) < 1 else 0)),
            "grit": shape(0.125, lambda u: 0.017 * (1 - u ** 6) ** 0.5 - 0.006 * u ** 4, lambda u: -0.017 * (1 - u ** 6) ** 0.5 - 0.006 * u ** 4),
            "frown": shape(0.075, lambda u: 0.003 - 0.016 * u * u, lambda u: 0.003 - 0.016 * u * u - 0.006 * (1 - u * u)),
            "wince": shape(0.095, lambda u: 0.006 - 0.012 * u * u + 0.004 * math.sin(7 * u),
                           lambda u: 0.006 - 0.012 * u * u + 0.004 * math.sin(7 * u) - 0.014 * (1 - u * u)),
        }
        faces = []
        for j in range(NV - 1):
            for i in range(NU - 1):
                a = j * NU + i
                faces.append((a, a + 1, a + 1 + NU, a + NU))
        ob = mesh_obj("mouth", S["rest"], faces, self.M["mouth"])
        uvl = ob.data.uv_layers.new(name="uv")
        for poly in ob.data.polygons:
            for li in poly.loop_indices:
                vi = ob.data.loops[li].vertex_index
                uvl.data[li].uv = ((vi % NU) / (NU - 1), (vi // NU) / (NV - 1))
        ob.shape_key_add(name="Basis")
        for k, pts in S.items():
            if k == "rest":
                continue
            sk = ob.shape_key_add(name=k)
            for i, p in enumerate(pts):
                sk.data[i].co = p
        ob["teeth"] = 0.0
        _rigid(ob, self.arm, "head")
        self.mouth = ob

    def _torch(self):
        arm, M = self.arm, self.M
        x, z = -0.29, 0.607
        ref = Vector((1, 0, 0))
        body = loft([((x, 0.075, z), 0.021), ((x, 0.07, z), 0.024), ((x, -0.10, z), 0.024), ((x, -0.125, z), 0.026)],
                    seg=24, ref=ref)
        ob = mesh_obj("torch_body", body[0], body[1], M["torch"])
        add_subsurf(ob, 1, 2)
        _rigid(ob, arm, "hand.R")
        head = loft([((x, -0.12, z), 0.027), ((x, -0.15, z), 0.037), ((x, -0.172, z), 0.039)], seg=24, ref=ref, cap1=False)
        ob = mesh_obj("torch_head", head[0], head[1], M["torch_dark"])
        add_subsurf(ob, 1, 2)
        _rigid(ob, arm, "hand.R")
        v, f = uv_sphere(1, 24, 6, (x, -0.168, z), (0.034, 0.008, 0.034), zmin=-1, zmax=1)
        ob = mesh_obj("torch_lens", [Vector((p.x, p.y, p.z)) for p in v], f, M["lens"])
        q = Matrix.Rotation(math.radians(90), 4, "X")
        ob.data.transform(Matrix.Translation((x, -0.168, z)) @ q @ Matrix.Translation((-x, 0.168, -z)))
        _rigid(ob, arm, "hand.R")
        self.lens = ob
        # the real light: a spot that follows the hand bone
        ld = bpy.data.lights.new("torch_spot", "SPOT")
        ld.energy = 0
        ld.color = (1.0, 0.9, 0.72)
        ld.spot_size = math.radians(26)
        ld.spot_blend = 0.45
        ld.shadow_soft_size = 0.012
        sp = bpy.data.objects.new("torch_spot", ld)
        self.coll.objects.link(sp)
        sp.matrix_world = Matrix.Translation(LENS_REST + Vector((0, -0.01, 0))) @ Matrix.Rotation(math.radians(-90), 4, "X")
        c = sp.constraints.new("CHILD_OF")
        c.target = arm
        c.subtarget = "hand.R"
        c.inverse_matrix = arm.data.bones["hand.R"].matrix_local.inverted()
        self.spot = sp
        # a soft fill bulb for the bounce off the snow in front of the lens
        ld2 = bpy.data.lights.new("torch_glow", "POINT")
        ld2.energy = 0
        ld2.color = (1.0, 0.85, 0.65)
        ld2.shadow_soft_size = 0.05
        gl = bpy.data.objects.new("torch_glow", ld2)
        self.coll.objects.link(gl)
        gl.matrix_world = Matrix.Translation(LENS_REST + Vector((0, -0.05, 0)))
        c = gl.constraints.new("CHILD_OF")
        c.target = arm
        c.subtarget = "hand.R"
        c.inverse_matrix = arm.data.bones["hand.R"].matrix_local.inverted()
        self.glow = gl

    # ------------------------------------------------------------ pose solver
    def solve(self, P):
        """P: dict with root (pos, yaw), pelvis/spine/neck/head eulers, clav shrugs, hand targets, feet, chains.
        Returns world matrices {bone: (R3, head_pos)}."""
        out = {}
        yaw = Matrix.Rotation(P["yaw"], 3, "Z")
        root = Vector(P["pos"])
        out["root"] = (yaw, root)
        W = lambda v: root + yaw @ Vector(v)   # character space -> world

        def child(parent, name, Rlocal):
            Rp, pp = out[parent]
            p = pp + Rp @ (REST[name] - REST[parent])
            R = Rp @ Rlocal
            out[name] = (R, p)
            return R, p
        Rpel = yaw @ Euler(P["pelvis_rot"], "XYZ").to_matrix()
        out["pelvis"] = (Rpel, W(REST["pelvis"] + Vector(P["pelvis_off"])))
        child("pelvis", "spine", Euler(P["spine"], "XYZ").to_matrix())
        child("spine", "neck", Euler(P["neck"], "XYZ").to_matrix())
        child("neck", "head", Euler(P["head"], "XYZ").to_matrix())
        Rs, ps = out["spine"]
        to_chest = lambda v: ps + Rs @ (Vector(v) - REST["spine"])   # rest-space point carried by the chest
        for s, x in (("R", -1), ("L", 1)):
            child("spine", f"clav.{s}", Euler((0, -P.get(f"shrug.{s}", 0.0) * x, 0), "XYZ").to_matrix())
            Rc, pc = out[f"clav.{s}"]
            sh = pc + Rc @ (REST[f"upper.{s}"] - REST[f"clav.{s}"])
            a = (TAIL[f"upper.{s}"] - REST[f"upper.{s}"]).length
            b = (TAIL[f"fore.{s}"] - REST[f"fore.{s}"]).length
            hd = P[f"hand.{s}"]
            wrist = Vector(hd["wrist"]) if hd.get("world") else to_chest(hd["wrist"])
            pole = (Rs @ Vector(hd.get("pole", (0.4 * x, 0.6, -0.3)))) if not hd.get("world_pole") else Vector(hd["pole"])
            elbow, wrist = two_bone_ik(a, b, sh, wrist, sh + pole, P.get("ik_relative", False))
            rest_side = Vector((0, 1, 0))
            for bn, p0, p1 in ((f"upper.{s}", sh, elbow), (f"fore.{s}", elbow, wrist)):
                d_rest = TAIL[bn] - REST[bn]
                R = frame_map(d_rest, rest_side, p1 - p0, pole)
                out[bn] = (R, p0)
            # hand frame: rest (fingers -Z, forward -Y) -> target (fingers h, forward fw)
            fore_d = (wrist - elbow).normalized()
            fw = Vector(hd["fwd"]) if hd.get("world") or hd.get("world_dir") else Rs @ Vector(hd["fwd"])
            fw.normalize()
            h = fore_d - fw * fore_d.dot(fw)
            h = (h.normalized() if h.length > 1e-4 else fw.orthogonal()).lerp(fore_d, hd.get("follow", 0.0))
            if "fingers" in hd:
                h = (Vector(hd["fingers"]) if hd.get("world") else Rs @ Vector(hd["fingers"])).normalized()
            R = frame_map(Vector((0, 0, -1)), Vector((0, -1, 0)), h, fw)
            out[f"hand.{s}"] = (R, wrist)
        # legs: hips from the pelvis, ankles planted where the feet are
        for s, x in (("R", -1), ("L", 1)):
            Rp, pp = out["pelvis"]
            hip = pp + Rp @ (REST[f"thigh.{s}"] - REST["pelvis"])
            ft = P[f"foot.{s}"]
            ankle = Vector(ft["pos"]) + Vector((0, 0, 0.10))
            fyaw = Matrix.Rotation(ft.get("yaw", P["yaw"]), 3, "Z")
            pole = fyaw @ Vector((0.15 * x, -1, 0))
            if "knee" in ft:                      # optional world knee direction (sitting, kneeling)
                pole = Vector(ft["knee"])
            a = (TAIL[f"thigh.{s}"] - REST[f"thigh.{s}"]).length
            b = (TAIL[f"shin.{s}"] - REST[f"shin.{s}"]).length
            knee, ankle = two_bone_ik(a, b, hip, ankle, hip + pole, P.get("ik_relative", False))
            for bn, p0, p1 in ((f"thigh.{s}", hip, knee), (f"shin.{s}", knee, ankle)):
                out[bn] = (frame_map(TAIL[bn] - REST[bn], Vector((0, -1, 0)), p1 - p0, pole), p0)
            out[f"foot.{s}"] = (fyaw @ Euler((ft.get("pitch", 0.0), 0, 0), "XYZ").to_matrix(), ankle)
        # spring chains: P["chains"][name] = list of world points (len = bones + 1)
        for cname, bones in CHAINS.items():
            pts = P["chains"].get(cname)
            parent = B[bones[0]][2]
            Rp, pp = out[parent]
            for i, bn in enumerate(bones):
                p0 = pp + Rp @ (REST[bn] - REST[parent]) if i == 0 else out[bones[i - 1]][1] + out[bones[i - 1]][0] @ (REST[bn] - REST[bones[i - 1]])
                if pts:
                    d_new = Vector(pts[i + 1]) - Vector(pts[i])
                    R = frame_map(TAIL[bn] - REST[bn], Vector((1, 0, 0)), d_new, Rp @ Vector((1, 0, 0)))
                else:
                    R = Rp
                out[bn] = (R, p0)
                Rp = R
        return out

    def chain_anchor(self, out, cname):
        """World positions of a chain in its current (unsimulated) pose plus the rest segment lengths."""
        bones = CHAINS[cname]
        parent = B[bones[0]][2]
        Rp, pp = out[parent]
        start = pp + Rp @ (REST[bones[0]] - REST[parent])
        lens = [(TAIL[b] - REST[b]).length for b in bones]
        dirs = [Rp @ (TAIL[b] - REST[b]).normalized() for b in bones]
        return start, lens, dirs, Rp

    def key(self, out, f):
        arm = self.arm
        mats = {}
        for n in ORDER:
            R, p = out[n]
            bone = arm.data.bones[n]
            Br = bone.matrix_local
            M = Matrix.Translation(p) @ (R.to_4x4() @ Br.to_3x3().to_4x4())
            mats[n] = M
            par = B[n][2]
            if par:
                basis = (arm.data.bones[par].matrix_local.inverted() @ Br).inverted() @ mats[par].inverted() @ M
            else:
                basis = Br.inverted() @ M
            pb = arm.pose.bones[n]
            pb.matrix_basis = basis
            pb.keyframe_insert("location", frame=f)
            pb.keyframe_insert("rotation_quaternion", frame=f)
        return mats

    # ------------------------------------------------------------ face
    def key_face(self, F, f):
        """F: lidU/lidD (deg, per side or both), gaze (x,z), pupil size, brow raise/tilt per side, mouth weights, teeth."""
        for s in ("R", "L"):
            u, d = self.lid[s]
            u.rotation_euler = (math.radians(F["lidU"][s] + self.S.get("lid", 0.0)), 0, 0)
            d.rotation_euler = (math.radians(-F["lidD"][s]), 0, 0)
            u.keyframe_insert("rotation_euler", frame=f)
            d.keyframe_insert("rotation_euler", frame=f)
            gx, gz = F["gaze"]
            g = Vector((gx, -1, gz)).normalized()
            pup = self.pupil[s]
            pup.location = g * 0.80
            pup.rotation_mode = "QUATERNION"
            pup.rotation_quaternion = Vector((0, -1, 0)).rotation_difference(g)
            ps = F["pupil"]
            pup.scale = (0.55 * ps, 0.32, 0.55 * ps)
            for k in ("location", "rotation_quaternion", "scale"):
                pup.keyframe_insert(k, frame=f)
            br = self.brow[s]
            base = self.brow_base[s]
            raise_, tilt = F["brow"][s]
            x = -1 if s == "R" else 1
            br.matrix_world = base @ Matrix.Translation((0, 0, raise_)) @ Matrix.Rotation(math.radians(tilt * x), 4, "Y")
            br.keyframe_insert("location", frame=f)
            br.keyframe_insert("rotation_euler", frame=f)
            br.keyframe_insert("scale", frame=f)
        ks = self.mouth.data.shape_keys.key_blocks
        for k in ("o", "grin", "grit", "frown", "wince"):
            ks[k].value = F["mouth"].get(k, 0.0)
            ks[k].keyframe_insert("value", frame=f)
        self.mouth["teeth"] = F.get("teeth", 0.0)
        self.mouth.keyframe_insert('["teeth"]', frame=f)

    def add_switch(self):
        """(addition 2026-12-04, opt-in) A red rubber push-switch on top of the barrel, where the left mitten lands in
        'smack': makes the click readable in an extreme close-up. key_switch() presses it."""
        x, z = -0.29, 0.607
        v, f = uv_sphere(1, 16, 8, (0, 0, 0), (0.011, 0.016, 0.009), zmin=-0.2)
        ob = mesh_obj("torch_switch", v, f, principled("torch_switch", hexc("#d8262b"), 0.55), coll=self.coll)
        self.switch_rest = GRIP_TOP_REST + Vector((0, 0, -0.008))   # on top of the barrel
        ob.data.transform(Matrix.Translation(self.switch_rest))
        _rigid(ob, self.arm, "hand.R")
        self.switch = ob
        ob.shape_key_add(name="Basis")
        sk = ob.shape_key_add(name="press")
        for i, vv in enumerate(ob.data.vertices):
            sk.data[i].co = vv.co + Vector((0, 0, -0.007))

    def key_switch(self, pressed, f):
        if getattr(self, "switch", None) is None:
            return
        k = self.switch.data.shape_keys.key_blocks["press"]
        k.value = pressed
        k.keyframe_insert("value", frame=f)

    def key_torch(self, on, f, flare=1.0):
        self.spot.data.energy = 1100 * on * flare
        self.spot.data.keyframe_insert("energy", frame=f)
        self.glow.data.energy = 6 * on * flare
        self.glow.data.keyframe_insert("energy", frame=f)
        b = self.lens.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
        b.default_value = getattr(self, "lens_glow", 30) * on * flare   # render_board lowers it (less glare)
        b.keyframe_insert("default_value", frame=f)
