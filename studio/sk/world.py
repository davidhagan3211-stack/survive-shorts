"""The blizzard set: snow terrain with drifts + footprints, a glowing tent, pines, rocks, the snowplow,
geometry-node snowfall, ground spindrift volume, fog and lights."""
import math, random
import bpy
from mathutils import Vector, Matrix, noise
from .util import principled, nodes, hexc, mesh_obj, uv_sphere, loft, add_subsurf, smooth, clamp, link_obj

WIND = Vector((-8.5, 1.6, -1.3))
TENT = Vector((1.55, 1.75, 0.0))
TENT_YAW = math.radians(-24)
PLOW_DIR = Vector((-0.55, 0.835, 0)).normalized()


def snow_mat(name="snow", base=(0.80, 0.87, 0.98)):
    m = principled(name, base, 0.6, sss=0.35, sss_r=(0.6, 0.8, 1.0), sss_s=0.08, spec=0.4)
    n, l = nodes(m)
    tc = n.new("ShaderNodeTexCoord")
    mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.8, 3.0, 1.0)
    mp.inputs["Rotation"].default_value = (0, 0, math.atan2(WIND.y, WIND.x))
    l.new(tc.outputs["Object"], mp.inputs["Vector"])
    w = n.new("ShaderNodeTexWave"); w.wave_type = "BANDS"; w.inputs["Scale"].default_value = 2.2
    w.inputs["Distortion"].default_value = 6; w.inputs["Detail"].default_value = 3
    l.new(mp.outputs["Vector"], w.inputs["Vector"])
    nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 35; nz.inputs["Detail"].default_value = 6
    l.new(tc.outputs["Object"], nz.inputs["Vector"])
    b1 = n.new("ShaderNodeBump"); b1.inputs["Strength"].default_value = 0.18; b1.inputs["Distance"].default_value = 0.05
    l.new(w.outputs["Fac"], b1.inputs["Height"])
    b2 = n.new("ShaderNodeBump"); b2.inputs["Strength"].default_value = 0.12; b2.inputs["Distance"].default_value = 0.01
    l.new(nz.outputs["Fac"], b2.inputs["Height"]); l.new(b1.outputs["Normal"], b2.inputs["Normal"])
    # glitter: tiny voronoi cells become mirror-like
    vo = n.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 320
    l.new(tc.outputs["Object"], vo.inputs["Vector"])
    mr = n.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.93; mr.inputs["From Max"].default_value = 1.0
    mr.inputs["To Min"].default_value = 0.6; mr.inputs["To Max"].default_value = 0.05
    l.new(vo.outputs["Color"], mr.inputs["Value"])
    l.new(mr.outputs[0], n["Principled BSDF"].inputs["Roughness"])
    l.new(b2.outputs["Normal"], n["Principled BSDF"].inputs["Normal"])
    return m


def snowcap_mix(m, thresh=0.45):
    """Turn a material into 'snow on top': mix with snow where the normal points up (+ noise)."""
    n, l = nodes(m)
    out = n["Material Output"]
    base = out.inputs["Surface"].links[0].from_socket
    snow = n.new("ShaderNodeBsdfPrincipled")
    snow.inputs["Base Color"].default_value = (0.82, 0.88, 0.98, 1)
    snow.inputs["Roughness"].default_value = 0.6
    snow.inputs["Subsurface Weight"].default_value = 0.3
    geo = n.new("ShaderNodeNewGeometry")
    sep = n.new("ShaderNodeSeparateXYZ"); l.new(geo.outputs["Normal"], sep.inputs[0])
    nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 6
    add = n.new("ShaderNodeMath"); add.operation = "MULTIPLY_ADD"
    add.inputs[1].default_value = 0.35
    l.new(nz.outputs["Fac"], add.inputs[0]); l.new(sep.outputs["Z"], add.inputs[2])
    mr = n.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = thresh + 0.1
    mr.inputs["From Max"].default_value = thresh + 0.25
    l.new(add.outputs[0], mr.inputs["Value"])
    mix = n.new("ShaderNodeMixShader")
    l.new(mr.outputs[0], mix.inputs[0]); l.new(base, mix.inputs[1]); l.new(snow.outputs[0], mix.inputs[2])
    l.new(mix.outputs[0], out.inputs["Surface"])
    return m


# ---------------------------------------------------------------- terrain
def tent_local(p):
    d = Vector((p.x - TENT.x, p.y - TENT.y, 0))
    return Matrix.Rotation(-TENT_YAW, 3, "Z") @ d


STEPS = []   # footprints: (pos, yaw, depth)


def height(x, y):
    p = Vector((x, y, 0))
    r = math.hypot(x, y)
    h = 0.32 * noise.noise(Vector((x / 9.0, y / 9.0, 0.3))) + 0.12 * noise.noise(Vector((x / 3.2, y / 3.2, 1.7)))
    h += 0.5 * noise.noise(Vector((x / 22.0, y / 22.0, 4.1)))
    h += 4.0 * smooth((r - 22) / 45) * (0.6 + 0.4 * noise.noise(Vector((x / 26, y / 26, 7.0))))
    # flat around Nina and the tent
    m = min(smooth((r - 1.4) / 3.0), smooth(((p - TENT).length - 1.6) / 2.4))
    h = h * m
    # drift banked against the tent's windward wall (the wind comes from +X)
    tl = tent_local(p)
    h += 0.42 * math.exp(-((tl.x - 0.95) ** 2) / 0.10 - (tl.y ** 2) / 1.2)
    h += 0.18 * math.exp(-((tl.x - 1.6) ** 2) / 0.5 - ((tl.y + 0.3) ** 2) / 2.0)
    # the road the snowplow comes along: a flat corridor out to the horizon
    along = x * PLOW_DIR.x + y * PLOW_DIR.y
    across = abs(-x * PLOW_DIR.y + y * PLOW_DIR.x)
    if along > 3:
        road = smooth((5.0 - across) / 2.5) * smooth((along - 3) / 4)
        h = h * (1 - road) + 0.05 * noise.noise(Vector((x / 4, y / 4, 9.0))) * road
    # footprints from the tent to Nina, half filled by blowing snow
    for (sp, syaw, dep) in STEPS:
        dl = Matrix.Rotation(-syaw, 3, "Z") @ (p - sp)
        e = (dl.x / 0.075) ** 2 + (dl.y / 0.14) ** 2
        if e < 2.2:
            h -= dep * math.exp(-e * 1.6) - 0.012 * math.exp(-((math.sqrt(e) - 1.15) ** 2) / 0.04)
    return h


def make_steps():
    STEPS.clear()
    a = TENT + Matrix.Rotation(TENT_YAW, 3, "Z") @ Vector((0, -1.15, 0))
    b = Vector((0.25, 0.25, 0))
    n = 9
    for i in range(n):
        t = i / (n - 1)
        q = a.lerp(b, t) + Vector((0.12 * math.sin(t * 5), 0, 0))
        d = (b - a).normalized()
        side = Vector((-d.y, d.x, 0)) * (0.11 if i % 2 else -0.11)
        yaw = math.atan2(d.y, d.x) - math.pi / 2
        STEPS.append((q + side, yaw, 0.05 * (0.55 + 0.45 * t)))


def terrain(coll):
    make_steps()
    N = 300
    span = 140.0
    k = 3.2
    def mp(u):
        return span / 2 * math.sinh(k * u) / math.sinh(k)
    verts, faces = [], []
    for j in range(N + 1):
        y = mp(-1 + 2 * j / N)
        for i in range(N + 1):
            x = mp(-1 + 2 * i / N)
            verts.append(Vector((x, y, height(x, y))))
    for j in range(N):
        for i in range(N):
            a = j * (N + 1) + i
            faces.append((a, a + 1, a + N + 2, a + N + 1))
    ob = mesh_obj("ground", verts, faces, snow_mat(), coll=coll)
    return ob


# ---------------------------------------------------------------- tent
def tent(coll):
    L, W, H = 1.9, 0.82, 1.12
    to_w = lambda v: TENT + Matrix.Rotation(TENT_YAW, 3, "Z") @ Vector(v)
    fab = principled("tent_out", hexc("#ff6a10"), 0.55, sheen=0.4, sheen_tint=(1, 0.8, 0.6))
    n, l = nodes(fab)
    out = n["Material Output"]
    tr = n.new("ShaderNodeBsdfTranslucent"); tr.inputs["Color"].default_value = (*hexc("#ff7a1a"), 1)
    mix = n.new("ShaderNodeMixShader"); mix.inputs[0].default_value = 0.42
    l.new(n["Principled BSDF"].outputs[0], mix.inputs[1]); l.new(tr.outputs[0], mix.inputs[2])
    l.new(mix.outputs[0], out.inputs["Surface"])
    # seams: darker bands across the fabric
    tc = n.new("ShaderNodeTexCoord"); wv = n.new("ShaderNodeTexWave"); wv.bands_direction = "Y"
    wv.inputs["Scale"].default_value = 2.4; wv.inputs["Distortion"].default_value = 0
    l.new(tc.outputs["Object"], wv.inputs["Vector"])
    bp = n.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.2
    cr = n.new("ShaderNodeMath"); cr.operation = "POWER"; cr.inputs[1].default_value = 8
    l.new(wv.outputs["Fac"], cr.inputs[0]); l.new(cr.outputs[0], bp.inputs["Height"])
    l.new(bp.outputs["Normal"], n["Principled BSDF"].inputs["Normal"])
    snowcap_mix(fab, 0.5)
    verts, faces, flut = [], [], []
    NS, NT = 26, 14
    for side in (-1, 1):
        base = len(verts)
        for i in range(NS + 1):
            s = i / NS
            y = L / 2 - L * s
            for j in range(NT + 1):
                t = j / NT
                x = side * W * (1 - t)
                z = H * t - 0.055 * math.sin(math.pi * s) * t
                sag = 0.05 * math.sin(math.pi * t) * math.sin(math.pi * s)
                nx = side * math.cos(math.atan2(W, H))
                verts.append(to_w((x - side * sag * 0.9, y, z - sag * 0.35)))
                flut.append(math.sin(math.pi * t) * math.sin(math.pi * s))
        for i in range(NS):
            for j in range(NT):
                a = base + i * (NT + 1) + j
                f = (a, a + 1, a + NT + 2, a + NT + 1)
                faces.append(f if side > 0 else f[::-1])
    # back wall (y = +L/2) and front wall with an arched door (y = -L/2)
    for end, y in (("back", L / 2), ("front", -L / 2)):
        base = len(verts)
        NU, NZ = 32, 18
        for j in range(NZ + 1):
            zf = j / NZ
            for i in range(NU + 1):
                u = -1 + 2 * i / NU
                verts.append(to_w((u * W * (1 - zf), y, H * zf - (0.0 if end == "back" else 0.0))))
                flut.append(0.5 * (1 - abs(u)) * math.sin(math.pi * zf))
        for j in range(NZ):
            for i in range(NU):
                a = base + j * (NU + 1) + i
                if end == "front":
                    uc = -1 + 2 * (i + 0.5) / NU
                    zc = (j + 0.5) / NZ * H
                    x = uc * W * (1 - (j + 0.5) / NZ)
                    if zc < 0.78 and abs(x) < 0.30 * math.sqrt(max(0, 1 - (zc / 0.80) ** 2)) + 0.02:
                        continue
                f = (a, a + 1, a + NU + 2, a + NU + 1)
                faces.append(f[::-1] if end == "front" else f)
    ob = mesh_obj("tent", verts, faces, fab, coll=coll)
    sol = ob.modifiers.new("thick", "SOLIDIFY"); sol.thickness = 0.008
    add_subsurf(ob, 1, 2)
    vg = ob.vertex_groups.new(name="flutter")
    for i, w in enumerate(flut):
        vg.add([i], w, "REPLACE")
    tex = bpy.data.textures.new("tentwind", "CLOUDS"); tex.noise_scale = 0.35
    emp = bpy.data.objects.new("tentwind", None); coll.objects.link(emp)
    d = ob.modifiers.new("wind", "DISPLACE"); d.texture = tex; d.texture_coords = "OBJECT"; d.texture_coords_object = emp
    d.vertex_group = "flutter"; d.strength = 0.07; d.mid_level = 0.5
    ob.modifiers.move(ob.modifiers.find("wind"), 0)
    # door flap: rolled-back panel that flaps
    fv, ff = [], []
    for j in range(9):
        zf = j / 8
        for i in range(7):
            u = i / 6
            fv.append(to_w((0.30 + 0.16 * u - 0.05 * u * u, -L / 2 - 0.02 - 0.12 * u * (1 - zf), 0.78 * zf * (1 - 0.25 * u))))
    for j in range(8):
        for i in range(6):
            a = j * 7 + i
            ff.append((a, a + 1, a + 8, a + 7))
    fl = mesh_obj("tentflap", fv, ff, fab, coll=coll)
    fl.modifiers.new("thick", "SOLIDIFY").thickness = 0.008
    add_subsurf(fl, 1, 2)
    vg = fl.vertex_groups.new(name="flutter")
    for i in range(len(fv)):
        vg.add([i], (i % 7) / 6, "REPLACE")
    d = fl.modifiers.new("wind", "DISPLACE"); d.texture = tex; d.texture_coords = "OBJECT"; d.texture_coords_object = emp
    d.vertex_group = "flutter"; d.strength = 0.16
    fl.modifiers.move(fl.modifiers.find("wind"), 0)
    # inside: groundsheet, sleeping bag, lantern (the warm light that makes the tent glow)
    v, f = uv_sphere(1, 24, 8, (0, 0, 0), (W * 0.95, L * 0.48, 0.02), zmax=1.0)
    gs = mesh_obj("groundsheet", [to_w(p) for p in v], f, principled("sheet", hexc("#1b3f7a"), 0.6), coll=coll)
    v, f = uv_sphere(1, 24, 12, (0, 0, 0), (0.30, 0.75, 0.13))
    mesh_obj("sleepingbag", [to_w(p + Vector((-0.22, 0.15, 0.08))) for p in v], f,
             principled("bag", hexc("#2a9d4a"), 0.5, sheen=0.5, coat=0.2), coll=coll)
    v, f = uv_sphere(1, 16, 10, (0, 0, 0), (0.06, 0.06, 0.09))
    mesh_obj("lantern", [to_w(p + Vector((0.25, -0.15, 0.12))) for p in v], f,
             principled("lantern", (1, 0.7, 0.3), 0.2, emit=(1.0, 0.62, 0.25), emit_s=40), coll=coll)
    ld = bpy.data.lights.new("tent_lamp", "POINT"); ld.energy = 55; ld.color = (1.0, 0.58, 0.24); ld.shadow_soft_size = 0.08
    lo = bpy.data.objects.new("tent_lamp", ld); coll.objects.link(lo); lo.location = to_w((0.25, -0.15, 0.3))
    # guy ropes + stakes
    rope = principled("rope", hexc("#e8ff3a"), 0.5, emit=hexc("#e8ff3a"), emit_s=0.15)
    for sgn in (-1, 1):
        top = to_w((0, sgn * (L / 2 + 0.02), H - 0.02))
        stake = to_w((0, sgn * (L / 2 + 0.95), 0))
        stake.z = height(stake.x, stake.y) - 0.02
        mid = top.lerp(stake, 0.5) + Vector((0, 0, -0.04))
        v, f, _ = loft([(top, 0.006), (mid, 0.006), (stake + Vector((0, 0, 0.12)), 0.006)], seg=6)
        mesh_obj(f"rope{sgn}", v, f, rope, coll=coll)
        v, f, _ = loft([(stake, 0.012), (stake + Vector((0, 0, 0.14)), 0.012)], seg=8)
        mesh_obj(f"stake{sgn}", v, f, principled("stake", hexc("#c0c4cc"), 0.3, metal=1.0), coll=coll)
    return ob, emp


# ---------------------------------------------------------------- pines + rocks
def pine(name, at, hgt, coll, mat, rnd):
    verts, faces = [], []
    def cone(base_z, top_z, r, jag):
        b = len(verts)
        seg = 18
        for i in range(seg):
            a = 2 * math.pi * i / seg + rnd.uniform(-0.1, 0.1)
            rr = r * (1 + jag * (0.5 + 0.5 * math.sin(a * 7 + rnd.uniform(0, 6))))
            droop = -0.12 * r * (0.5 + 0.5 * math.cos(a * 3 + rnd.uniform(0, 6)))
            verts.append(Vector((math.cos(a) * rr, math.sin(a) * rr, base_z + droop)))
        for i in range(seg):
            a = 2 * math.pi * (i + 0.5) / seg
            verts.append(Vector((math.cos(a) * r * 0.55, math.sin(a) * r * 0.55, base_z + (top_z - base_z) * 0.35)))
        verts.append(Vector((rnd.uniform(-0.03, 0.03) * r, rnd.uniform(-0.03, 0.03) * r, top_z)))
        apex = len(verts) - 1
        for i in range(seg):
            j = (i + 1) % seg
            faces.append((b + i, b + j, b + seg + i))
            faces.append((b + seg + i, b + j, b + seg + j))
            faces.append((b + seg + i, b + seg + j, apex))
        verts.append(Vector((0, 0, base_z - 0.02)))
        c = len(verts) - 1
        for i in range(seg):
            faces.append((b + (i + 1) % seg, b + i, c))
    tiers = 6
    for k in range(tiers):
        t = k / tiers
        base = hgt * (0.12 + 0.78 * t)
        cone(base, base + hgt * 0.30, hgt * 0.33 * (1 - 0.8 * t) + 0.08, 0.15)
    ob = mesh_obj(name, [Vector(at) + v for v in verts], faces, mat, smooth_shade=False, coll=coll)
    v, f, _ = loft([(Vector(at) + Vector((0, 0, -0.3)), hgt * 0.035), (Vector(at) + Vector((0, 0, hgt * 0.3)), hgt * 0.03)], seg=8)
    mesh_obj(name + "_trunk", v, f, principled("bark", hexc("#3b2416"), 0.8), coll=coll)
    return ob


def forest(coll):
    rnd = random.Random(7)
    mat = snowcap_mix(principled("pine", hexc("#123d2c"), 0.75), 0.25)
    n = 0
    tries = 0
    while n < 70 and tries < 4000:
        tries += 1
        a = rnd.uniform(0, 2 * math.pi)
        r = rnd.uniform(7.5, 60)
        p = Vector((math.cos(a) * r, math.sin(a) * r, 0))
        # keep the line of sight to the snowplow clear, and nothing on top of the tent or cameras
        dirn = p.normalized()
        if dirn.dot(PLOW_DIR) > math.cos(math.radians(14)):
            continue
        if (p - TENT).length < 4 or (p - Vector((2.2, -4.6, 0))).length < 3:
            continue
        p.z = height(p.x, p.y)
        pine(f"pine{n}", p, rnd.uniform(3.2, 6.5) * (1 + r / 80), coll, mat, rnd)
        n += 1
    pole_m = principled("pole", hexc("#ff4d1a"), 0.4, emit=hexc("#ff4d1a"), emit_s=0.6)
    refl = principled("reflector", (1, 1, 1), 0.2, emit=(1, 0.9, 0.7), emit_s=2.0)
    side = Vector((-PLOW_DIR.y, PLOW_DIR.x, 0))
    for i in range(12):
        for sgn in (-1, 1):
            p = PLOW_DIR * (6 + 5.5 * i) + side * sgn * 4.2
            p.z = height(p.x, p.y) - 0.1
            v, f, _ = loft([(p, 0.03), (p + Vector((0, 0, 1.5)), 0.03)], seg=8)
            mesh_obj(f"pole{i}{sgn}", v, f, pole_m, coll=coll)
            v, f = uv_sphere(0.035, 8, 6, p + Vector((0, 0, 1.35)))
            mesh_obj(f"refl{i}{sgn}", v, f, refl, coll=coll)
    rock = snowcap_mix(principled("rock", hexc("#4a4f5c"), 0.7), 0.2)
    for i, (x, y, s) in enumerate(((-1.6, 2.3, 0.45), (2.9, 0.4, 0.3), (1.45, -1.25, 0.22), (3.6, -2.2, 0.55), (-4.5, 4.2, 0.7), (0.9, 4.6, 0.5))):
        v, f = uv_sphere(1, 16, 10)
        v = [Vector((p.x * s * 1.3, p.y * s, p.z * s * 0.7)) * (1 + 0.25 * noise.noise(p * 1.7 + Vector((i, i, i)))) for p in v]
        z = height(x, y)
        ob = mesh_obj(f"rock{i}", [p + Vector((x, y, z - s * 0.25)) for p in v], f, rock, coll=coll)
        add_subsurf(ob, 1, 1)


# ---------------------------------------------------------------- snowplow (seen through the storm)
def snowplow(coll):
    root = bpy.data.objects.new("plow", None); coll.objects.link(root)
    yellow = principled("plow_paint", hexc("#ffb000"), 0.35, coat=0.6)
    dark = principled("plow_dark", hexc("#1d1f24"), 0.6)
    glass = principled("plow_glass", hexc("#9fd7ff"), 0.1, emit=hexc("#ffcf7a"), emit_s=1.5)
    def box(name, c, s, mat, bevel=0.08):
        v = [Vector((x * s[0], y * s[1], z * s[2])) + Vector(c) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
        f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        ob = mesh_obj(name, v, f, mat, smooth_shade=False, coll=coll)
        b = ob.modifiers.new("bev", "BEVEL"); b.width = bevel; b.segments = 3
        ob.parent = root
        return ob
    # local frame: truck drives along -Y (toward Nina), up Z
    box("plow_body", (0, 0.6, 1.15), (1.15, 2.3, 0.55), yellow)
    box("plow_cab", (0, -0.5, 2.25), (1.05, 0.95, 0.6), yellow)
    box("plow_win", (0, -1.46, 2.35), (0.9, 0.02, 0.38), glass, 0.03)
    for x in (-1.05, 1.05):
        for y in (-0.9, 1.9):
            v, f, _ = loft([((x - 0.18, y, 0.55), 0.55), ((x + 0.18, y, 0.55), 0.55)], seg=16, ref=Vector((0, 0, 1)))
            w = mesh_obj("wheel", v, f, dark, coll=coll); w.parent = root
    # curved blade
    bv, bf = [], []
    for i in range(13):
        u = -1 + 2 * i / 12
        for j in range(7):
            t = j / 6
            a = math.radians(-30 + 110 * t)
            bv.append(Vector((u * 1.7, -2.55 - 0.45 * math.cos(a) + 0.25 * abs(u) ** 2, 0.15 + 0.5 * (1 + math.sin(a)) * 0.9)))
    for i in range(12):
        for j in range(6):
            a = i * 7 + j
            bf.append((a, a + 1, a + 8, a + 7))
    bl = mesh_obj("plow_blade", bv, bf, principled("blade", hexc("#ff5a1a"), 0.4, coat=0.4), coll=coll)
    bl.modifiers.new("thick", "SOLIDIFY").thickness = 0.06
    bl.parent = root
    lamp = principled("headlamp", (1, 1, 1), 0.1, emit=(1.0, 0.95, 0.85), emit_s=0.0)
    beacon_m = principled("beacon", hexc("#ff8a00"), 0.2, emit=hexc("#ff7a00"), emit_s=0.0)
    heads = []
    for x in (-0.75, 0.75):
        v, f = uv_sphere(0.16, 16, 8, (x, -1.75, 1.25), (1, 0.4, 1))
        h = mesh_obj("headlamp", v, f, lamp, coll=coll); h.parent = root
        ld = bpy.data.lights.new("headlight", "SPOT"); ld.energy = 0; ld.color = (1.0, 0.94, 0.82)
        ld.spot_size = math.radians(48); ld.spot_blend = 0.6; ld.shadow_soft_size = 0.15
        lo = bpy.data.objects.new("headlight", ld); coll.objects.link(lo)
        lo.parent = root; lo.location = (x, -1.95, 1.25); lo.rotation_euler = (math.radians(-86), 0, 0)
        heads.append(lo)
    v, f = uv_sphere(0.17, 16, 8, (0, -0.5, 2.95), (1, 1, 0.7))
    bc = mesh_obj("beacon", v, f, beacon_m, coll=coll); bc.parent = root
    ld = bpy.data.lights.new("beacon_spot", "SPOT"); ld.energy = 0; ld.color = (1.0, 0.45, 0.05)
    ld.spot_size = math.radians(40); ld.spot_blend = 0.5
    bs = bpy.data.objects.new("beacon_spot", ld); coll.objects.link(bs); bs.parent = root; bs.location = (0, -0.5, 2.95)
    return root, heads, bs, lamp, beacon_m


# ---------------------------------------------------------------- snowfall (geometry nodes)
def snowfall(coll, name, count, half, size, focus, seed=0, emit=0.25):
    me = bpy.data.meshes.new(name)
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob)
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes, ng.links
    o = N.new("NodeGroupOutput")
    pts = N.new("GeometryNodePoints"); pts.inputs["Count"].default_value = count
    idx = N.new("GeometryNodeInputIndex")
    rnd = N.new("FunctionNodeRandomValue"); rnd.data_type = "FLOAT_VECTOR"
    rnd.inputs["Min"].default_value = (-half[0], -half[1], -half[2]); rnd.inputs["Max"].default_value = half
    rnd.inputs["Seed"].default_value = seed
    L.new(idx.outputs[0], rnd.inputs["ID"])
    tm = N.new("GeometryNodeInputSceneTime")
    # per-flake speed variation
    rs = N.new("FunctionNodeRandomValue"); rs.data_type = "FLOAT"
    rs.inputs[2].default_value = 0.75; rs.inputs[3].default_value = 1.25; rs.inputs["Seed"].default_value = seed + 5
    L.new(idx.outputs[0], rs.inputs["ID"])
    wsc = N.new("ShaderNodeVectorMath"); wsc.operation = "SCALE"; wsc.inputs[0].default_value = WIND
    L.new(rs.outputs[1], wsc.inputs["Scale"])
    drift = N.new("ShaderNodeVectorMath"); drift.operation = "SCALE"
    L.new(wsc.outputs[0], drift.inputs[0]); L.new(tm.outputs["Seconds"], drift.inputs["Scale"])
    # turbulence
    nz = N.new("ShaderNodeTexNoise"); nz.noise_dimensions = "4D"; nz.inputs["Scale"].default_value = 0.35
    L.new(rnd.outputs[0], nz.inputs["Vector"])
    tw = N.new("ShaderNodeMath"); tw.operation = "MULTIPLY"; tw.inputs[1].default_value = 0.7
    L.new(tm.outputs["Seconds"], tw.inputs[0]); L.new(tw.outputs[0], nz.inputs["W"])
    nc = N.new("ShaderNodeVectorMath"); nc.operation = "SUBTRACT"; nc.inputs[1].default_value = (0.5, 0.5, 0.5)
    L.new(nz.outputs["Color"], nc.inputs[0])
    ns = N.new("ShaderNodeVectorMath"); ns.operation = "SCALE"; ns.inputs["Scale"].default_value = 1.6
    L.new(nc.outputs[0], ns.inputs[0])
    s1 = N.new("ShaderNodeVectorMath"); s1.operation = "ADD"
    L.new(rnd.outputs[0], s1.inputs[0]); L.new(drift.outputs[0], s1.inputs[1])
    s2 = N.new("ShaderNodeVectorMath"); s2.operation = "ADD"
    L.new(s1.outputs[0], s2.inputs[0]); L.new(ns.outputs[0], s2.inputs[1])
    # wrap around the focus point (the active camera), so the storm is always dense where we look
    fo = N.new("GeometryNodeObjectInfo"); fo.inputs["Object"].default_value = focus; fo.transform_space = "RELATIVE"
    sub = N.new("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"
    L.new(s2.outputs[0], sub.inputs[0]); L.new(fo.outputs["Location"], sub.inputs[1])
    wr = N.new("ShaderNodeVectorMath"); wr.operation = "WRAP"
    wr.inputs[1].default_value = half; wr.inputs[2].default_value = (-half[0], -half[1], -half[2])
    L.new(sub.outputs[0], wr.inputs[0])
    add = N.new("ShaderNodeVectorMath"); add.operation = "ADD"
    L.new(wr.outputs[0], add.inputs[0]); L.new(fo.outputs["Location"], add.inputs[1])
    L.new(add.outputs[0], pts.inputs["Position"])
    # flakes: tiny spheres stretched along the wind (motion streaks)
    ico = N.new("GeometryNodeMeshIcoSphere"); ico.inputs["Radius"].default_value = 1; ico.inputs["Subdivisions"].default_value = 1
    mat = principled(name + "_m", (0.95, 0.97, 1.0), 0.5, emit=(0.85, 0.9, 1.0), emit_s=emit)
    sm = N.new("GeometryNodeSetMaterial"); sm.inputs["Material"].default_value = mat
    L.new(ico.outputs["Mesh"], sm.inputs["Geometry"])
    # keep a clear bubble round the camera (no giant blurry flakes on the lens)
    pos = N.new("GeometryNodeInputPosition")
    dist = N.new("ShaderNodeVectorMath"); dist.operation = "DISTANCE"
    L.new(pos.outputs[0], dist.inputs[0]); L.new(fo.outputs["Location"], dist.inputs[1])
    cmp = N.new("FunctionNodeCompare"); cmp.data_type = "FLOAT"; cmp.operation = "LESS_THAN"
    cmp.inputs[1].default_value = 1.1
    L.new(dist.outputs["Value"], cmp.inputs[0])
    dl = N.new("GeometryNodeDeleteGeometry"); dl.domain = "POINT"
    L.new(pts.outputs["Points"], dl.inputs["Geometry"]); L.new(cmp.outputs[0], dl.inputs["Selection"])
    inst = N.new("GeometryNodeInstanceOnPoints")
    L.new(dl.outputs[0], inst.inputs["Points"]); L.new(sm.outputs[0], inst.inputs["Instance"])
    al = N.new("FunctionNodeAlignRotationToVector"); al.axis = "Z"
    al.inputs["Vector"].default_value = WIND
    L.new(al.outputs[0], inst.inputs["Rotation"])
    rr = N.new("FunctionNodeRandomValue"); rr.data_type = "FLOAT"
    rr.inputs[2].default_value = size * 0.5; rr.inputs[3].default_value = size * 1.4; rr.inputs["Seed"].default_value = seed + 9
    L.new(idx.outputs[0], rr.inputs["ID"])
    sx = N.new("ShaderNodeCombineXYZ")
    L.new(rr.outputs[1], sx.inputs[0]); L.new(rr.outputs[1], sx.inputs[1])
    ln = N.new("ShaderNodeMath"); ln.operation = "MULTIPLY_ADD"; ln.inputs[1].default_value = 1.0
    ln.inputs[2].default_value = 0.03
    L.new(rr.outputs[1], ln.inputs[0]); L.new(ln.outputs[0], sx.inputs[2])
    L.new(sx.outputs[0], inst.inputs["Scale"])
    L.new(inst.outputs[0], o.inputs[0])
    mod = ob.modifiers.new("gn", "NODES"); mod.node_group = ng
    ob.cycles.use_motion_blur = False if hasattr(ob, "cycles") else None
    return ob


def spindrift(coll):
    """Blowing snow hugging the ground: a heterogeneous volume slab whose noise scrolls with the wind."""
    v = [Vector((x, y, z)) for x in (-16, 16) for y in (-16, 16) for z in (-0.2, 1.1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    ob = mesh_obj("spindrift", v, f, None, smooth_shade=False, coll=coll)
    m = bpy.data.materials.new("spindrift"); m.use_nodes = True
    n, l = nodes(m)
    n.remove(n["Principled BSDF"])
    vol = n.new("ShaderNodeVolumePrincipled"); vol.inputs["Color"].default_value = (0.9, 0.94, 1.0, 1)
    vol.inputs["Anisotropy"].default_value = 0.3
    tc = n.new("ShaderNodeTexCoord")
    mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.18, 0.5, 1.6)
    mp.inputs["Rotation"].default_value = (0, 0, math.atan2(WIND.y, WIND.x))
    l.new(tc.outputs["Object"], mp.inputs["Vector"])
    n.new("ShaderNodeValue").name = "drift_t"
    add = n.new("ShaderNodeVectorMath"); add.operation = "ADD"
    l.new(mp.outputs[0], add.inputs[0])
    off = n.new("ShaderNodeCombineXYZ"); off.name = "drift_off"
    l.new(off.outputs[0], add.inputs[1])
    nz = n.new("ShaderNodeTexNoise"); nz.noise_dimensions = "3D"; nz.inputs["Scale"].default_value = 1.6
    nz.inputs["Detail"].default_value = 4; nz.inputs["Roughness"].default_value = 0.6
    l.new(add.outputs[0], nz.inputs["Vector"])
    mr = n.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.5; mr.inputs["From Max"].default_value = 0.78
    l.new(nz.outputs["Fac"], mr.inputs["Value"])
    sep = n.new("ShaderNodeSeparateXYZ"); l.new(tc.outputs["Object"], sep.inputs[0])
    hz = n.new("ShaderNodeMapRange"); hz.inputs["From Min"].default_value = 0.0; hz.inputs["From Max"].default_value = 0.9
    hz.inputs["To Min"].default_value = 1.0; hz.inputs["To Max"].default_value = 0.0
    l.new(sep.outputs["Z"], hz.inputs["Value"])
    mul = n.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; l.new(mr.outputs[0], mul.inputs[0]); l.new(hz.outputs[0], mul.inputs[1])
    dens = n.new("ShaderNodeMath"); dens.operation = "MULTIPLY"; dens.inputs[1].default_value = 1.4; dens.name = "drift_density"
    l.new(mul.outputs[0], dens.inputs[0]); l.new(dens.outputs[0], vol.inputs["Density"])
    l.new(vol.outputs[0], n["Material Output"].inputs["Volume"])
    ob.data.materials.append(m)
    return ob, off


def sky(sc, density=0.05):
    w = bpy.data.worlds.new("blizzard"); sc.world = w; w.use_nodes = True
    n, l = w.node_tree.nodes, w.node_tree.links
    bg = n["Background"]
    tc = n.new("ShaderNodeTexCoord"); sep = n.new("ShaderNodeSeparateXYZ"); l.new(tc.outputs["Generated"], sep.inputs[0])
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.45; ramp.color_ramp.elements[0].color = (*hexc("#3d5a8c"), 1)
    ramp.color_ramp.elements[1].position = 0.75; ramp.color_ramp.elements[1].color = (*hexc("#0c1428"), 1)
    l.new(sep.outputs["Z"], ramp.inputs[0])
    sz = n.new("ShaderNodeMapRange"); sz.inputs["From Min"].default_value = -1; sz.inputs["From Max"].default_value = 1
    l.new(sep.outputs["Z"], sz.inputs["Value"])
    l.new(ramp.outputs[0], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.0
    vol = n.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (*hexc("#b9ccf0"), 1)
    vol.inputs["Density"].default_value = density
    vol.inputs["Anisotropy"].default_value = 0.6
    vol.name = "fog"
    l.new(vol.outputs[0], n["World Output"].inputs["Volume"])
    return w


# ================================================================ additions (2026-12-04, visual storytelling phase)
# Everything below is new and opt-in (boards ask for it); the v1 set above is unchanged.

def snowplow_detailed(coll, open_cab=False):
    """A recognisable municipal snowplow: cab with windscreen + side windows + an opening driver window, separate
    wheel pivots (they turn), a sprung body (suspension), grille, bumper, mirrors, exhaust, roof light bar, steps,
    blade on hydraulic arms. Local frame like snowplow(): drives along -Y, up Z, origin on the ground.
    Returns (root, heads, beacon_spot, lamp_mat, beacon_mat, parts) with
    parts = {"susp", "wheels": [(pivot, radius)], "window", "window_drop", "seat", "blade", "spray"}."""
    root = bpy.data.objects.new("plow", None); coll.objects.link(root)
    susp = bpy.data.objects.new("plow_susp", None); coll.objects.link(susp); susp.parent = root
    yellow = principled("plow_paint", hexc("#ff9a00"), 0.35, coat=0.6)
    dark = principled("plow_dark", hexc("#1d1f24"), 0.6)
    steel = principled("plow_steel", hexc("#8d939c"), 0.3, metal=0.9)
    rubber = principled("plow_tyre", hexc("#141416"), 0.85)
    glass = principled("plow_glass", hexc("#6fa8c8"), 0.05, emit=hexc("#ffcf7a"), emit_s=0.0)
    glass.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.55

    def box(name, c, s, mat, bevel=0.06, parent=susp):
        v = [Vector((x * s[0], y * s[1], z * s[2])) + Vector(c) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
        f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        ob = mesh_obj(name, v, f, mat, smooth_shade=False, coll=coll)
        if bevel:
            b = ob.modifiers.new("bev", "BEVEL"); b.width = bevel; b.segments = 3
        ob.parent = parent
        return ob

    def tube(name, a, b, r, mat, parent=susp, seg=12):
        v, f, _ = loft([(Vector(a), r), (Vector(b), r)], seg=seg)
        ob = mesh_obj(name, v, f, mat, coll=coll); ob.parent = parent
        return ob

    # chassis rails + rear body (sander box) + engine hood
    box("plow_frame", (0, 0.4, 0.78), (0.75, 2.6, 0.12), dark, 0.03)
    box("plow_body", (0, 1.45, 1.45), (1.15, 1.45, 0.62), yellow)
    box("plow_bodyrim", (0, 1.45, 2.1), (1.2, 1.5, 0.05), dark, 0.02)
    box("plow_hood", (0, -1.6, 1.25), (0.95, 0.62, 0.42), yellow)
    box("plow_grille", (0, -2.23, 1.2), (0.7, 0.02, 0.3), dark, 0.01)
    for i in range(6):
        box(f"plow_slat{i}", (0, -2.26, 0.98 + i * 0.085), (0.66, 0.012, 0.012), steel, 0)
    box("plow_bumper", (0, -2.3, 0.8), (1.0, 0.1, 0.1), steel, 0.03)
    # cab: shell, roof, windscreen + side windows (driver window is its own pane and slides down)
    if not open_cab:
        box("plow_cab", (0, -0.45, 2.0), (1.05, 0.62, 0.62), yellow)
    else:   # (2026-12-04) hollow cab: panels frame real window openings, so the driver is visible inside
        for nm, c, sz in (("plow_cab_floor", (0, -0.45, 1.41), (1.05, 0.62, 0.03)),
                          ("plow_cab_roof", (0, -0.45, 2.59), (1.05, 0.62, 0.03)),
                          ("plow_cab_back", (0, 0.14, 2.0), (1.05, 0.03, 0.62)),
                          ("plow_cab_front", (0, -1.04, 1.60), (1.05, 0.03, 0.22)),
                          ("plow_cab_fronttop", (0, -1.04, 2.58), (1.05, 0.03, 0.04))):
            box(nm, c, sz, yellow, 0.02)
        for x in (-1, 1):
            box("plow_cab_pillar", (0.985 * x, -1.04, 2.18), (0.065, 0.03, 0.36), yellow, 0.01)
            box("plow_cab_side", (1.02 * x, -0.45, 1.64), (0.03, 0.62, 0.26), yellow, 0.02)
            box("plow_cab_sidetop", (1.02 * x, -0.45, 2.56), (0.03, 0.62, 0.06), yellow, 0.01)
            box("plow_cab_postA", (1.02 * x, -1.0, 2.2), (0.03, 0.07, 0.3), yellow, 0.01)
            box("plow_cab_postB", (1.02 * x, 0.1, 2.2), (0.03, 0.07, 0.3), yellow, 0.01)
        box("plow_dash", (0, -0.9, 1.95), (0.95, 0.12, 0.08), dark, 0.02)
        box("plow_seat", (0.42, -0.12, 1.62), (0.25, 0.22, 0.06), dark, 0.03)
        box("plow_seatback", (0.42, 0.08, 1.95), (0.25, 0.04, 0.3), dark, 0.03)
        box("plow_seat_L", (-0.42, -0.12, 1.62), (0.25, 0.22, 0.06), dark, 0.03)
    box("plow_roof", (0, -0.45, 2.66), (1.1, 0.68, 0.05), yellow, 0.03)
    box("plow_win", (0, -1.08, 2.18), (0.92, 0.015, 0.36), glass, 0.02)
    box("plow_winframe", (0, -1.075, 2.18), (0.96, 0.01, 0.4), dark, 0.01)
    box("plow_sidewin_L", (-1.06, -0.45, 2.2), (0.012, 0.48, 0.3), glass, 0.01)
    drop = 0.55                                    # right-hand drive (UK): the driver's window is on +X
    win = box("plow_drvwin", (1.065, -0.45, 2.2), (0.012, 0.48, 0.3), glass, 0.01)
    box("plow_door_R", (1.058, -0.45, 1.72), (0.006, 0.5, 0.25), dark, 0.0)
    box("plow_handle_R", (1.07, -0.1, 1.82), (0.02, 0.07, 0.015), steel, 0.0)
    for x in (-1, 1):
        box(f"plow_step{x}", (x * 1.0, -0.45, 1.0), (0.12, 0.3, 0.025), steel, 0.01)
        tube(f"plow_mirrorarm{x}", (x * 1.05, -0.95, 2.3), (x * 1.38, -1.05, 2.3), 0.025, dark)
        box(f"plow_mirror{x}", (x * 1.42, -1.05, 2.25), (0.05, 0.03, 0.18), dark, 0.02)
    tube("plow_exhaust", (0.85, 0.25, 1.4), (0.85, 0.25, 3.05), 0.07, steel)
    box("plow_lightbar", (0, -0.45, 2.76), (0.75, 0.12, 0.06), dark, 0.02)
    # blade on two hydraulic arms
    bv, bf = [], []
    for i in range(13):
        u = -1 + 2 * i / 12
        for j in range(7):
            t = j / 6
            a = math.radians(-30 + 110 * t)
            bv.append(Vector((u * 1.75, -2.95 - 0.45 * math.cos(a) + 0.25 * abs(u) ** 2, 0.12 + 0.5 * (1 + math.sin(a)) * 0.9)))
    for i in range(12):
        for j in range(6):
            a = i * 7 + j
            bf.append((a, a + 1, a + 8, a + 7))
    bl = mesh_obj("plow_blade", bv, bf, principled("blade", hexc("#ff5a1a"), 0.4, coat=0.4), coll=coll)
    bl.modifiers.new("thick", "SOLIDIFY").thickness = 0.06
    bl.parent = root                                   # the blade rides on the ground, not the springs
    box("plow_bladeedge", (0, -3.28, 0.12), (1.75, 0.05, 0.05), steel, 0.01, parent=root)
    for x in (-0.55, 0.55):
        tube(f"plow_ram{x}", (x, -2.25, 0.85), (x, -2.95, 0.6), 0.06, steel, parent=root)
    # wheels: pivot empty at each axle centre; tyre + hub + tread lugs turn with it
    wheels = []
    R = 0.55
    for x in (-1.08, 1.08):
        for y in (-1.15, 1.85):
            pv = bpy.data.objects.new("plow_wheelpivot", None); coll.objects.link(pv)
            pv.parent = root; pv.location = (x, y, R)
            v, f, _ = loft([((-0.2, 0, 0), R), ((0.2, 0, 0), R)], seg=24, ref=Vector((0, 0, 1)))
            w = mesh_obj("wheel", v, f, rubber, coll=coll); w.parent = pv
            v, f, _ = loft([((-0.21 * (1 if x < 0 else -1), 0, 0), 0.3), ((0.0, 0, 0), 0.3)], seg=16, ref=Vector((0, 0, 1)))
            hub = mesh_obj("wheelhub", [p + Vector((0 if x > 0 else 0, 0, 0)) for p in v], f, yellow, coll=coll); hub.parent = pv
            for k in range(14):
                a = 2 * math.pi * k / 14
                lug = box("wheellug", (0, 0, R + 0.015), (0.19, 0.045, 0.03), rubber, 0, parent=pv)
                lug.rotation_euler = (a, 0, 0)                 # built at the top, turned about the axle
            wheels.append((pv, R))
    lamp = principled("headlamp", (1, 1, 1), 0.1, emit=(1.0, 0.95, 0.85), emit_s=0.0)
    beacon_m = principled("beacon", hexc("#ff8a00"), 0.2, emit=hexc("#ff7a00"), emit_s=0.0)
    heads = []
    for x in (-0.62, 0.62):
        v, f = uv_sphere(0.13, 16, 8, (x, -2.24, 1.38), (1, 0.35, 1))
        h = mesh_obj("headlamp", v, f, lamp, coll=coll); h.parent = susp
        ld = bpy.data.lights.new("headlight", "SPOT"); ld.energy = 0; ld.color = (1.0, 0.94, 0.82)
        ld.spot_size = math.radians(48); ld.spot_blend = 0.6; ld.shadow_soft_size = 0.15
        lo = bpy.data.objects.new("headlight", ld); coll.objects.link(lo)
        lo.parent = susp; lo.location = (x, -2.4, 1.38); lo.rotation_euler = (math.radians(-86), 0, 0)
        heads.append(lo)
    v, f = uv_sphere(0.15, 16, 8, (0, -0.45, 2.92), (1, 1, 0.7))
    bc = mesh_obj("beacon", v, f, beacon_m, coll=coll); bc.parent = susp
    ld = bpy.data.lights.new("beacon_spot", "SPOT"); ld.energy = 0; ld.color = (1.0, 0.45, 0.05)
    ld.spot_size = math.radians(40); ld.spot_blend = 0.5
    bs = bpy.data.objects.new("beacon_spot", ld); coll.objects.link(bs); bs.parent = susp; bs.location = (0, -0.45, 2.92)
    parts = {"susp": susp, "wheels": wheels, "window": win, "window_drop": drop, "seat": Vector((0.42, -0.30, 1.50)),
             "blade": bl, "spray": Vector((0, -3.45, 0.35)), "glass": glass}
    return root, heads, bs, lamp, beacon_m, parts


def tent_collapse_keys(coll, tent_ob, flap_ob):
    """Shape key 'collapse' on the tent + door flap (ridge sags, walls fold out under snow) and two A-frame poles
    per end that bow and break. Returns [objects with a 'collapse' shape key] (value 0 = standing, 1 = flattened)."""
    L, W, H = 1.9, 0.82, 1.12
    Rinv = Matrix.Rotation(-TENT_YAW, 3, "Z")
    Rw = Matrix.Rotation(TENT_YAW, 3, "Z")

    def flat(pw):
        p = Rinv @ (Vector(pw) - TENT)
        s = clamp(abs(p.y) / (L / 2))                      # 0 at the middle, 1 at the ends
        k = 0.22 + 0.33 * s * s                            # the middle goes flattest
        z = p.z * k
        x = p.x * (1.0 + 0.35 * (1 - p.z / H) * (1 - k))   # fabric spreads outward as it comes down
        return TENT + Rw @ Vector((x, p.y, z))

    out = []
    for ob in (tent_ob, flap_ob):
        if ob is None:
            continue
        ob.shape_key_add(name="Basis")
        sk = ob.shape_key_add(name="collapse")
        for i, v in enumerate(ob.data.vertices):
            sk.data[i].co = flat(v.co)
        out.append(ob)
    pole = principled("tent_pole", hexc("#3a3f48"), 0.35, metal=0.7)
    for yend in (L / 2 + 0.012, -L / 2 - 0.012):
        for side in (-1, 1):
            pts = [Vector((side * W * (1 - t), yend, H * t)) for t in (0, 0.25, 0.5, 0.75, 1.0)]
            v, f, ring = loft([(TENT + Rw @ p, 0.011) for p in pts], seg=8)
            ob = mesh_obj("tent_pole", v, f, pole, coll=coll)
            ob.shape_key_add(name="Basis")
            sk = ob.shape_key_add(name="collapse")
            for i, vv in enumerate(ob.data.vertices):
                p = Rinv @ (vv.co - TENT)
                t = clamp(p.z / H)
                bow = math.sin(math.pi * t) * 0.18           # bends outward, then lies down with the fabric
                q = Vector((p.x + side * bow, p.y + (0.08 if yend > 0 else -0.08) * t, p.z * 0.25))
                sk.data[i].co = TENT + Rw @ q
            out.append(ob)
    return out


def sun_disc(coll, dist=160.0):
    """Emissive sun for dawn: a disc far away on the horizon (move/scale it from the board timeline)."""
    v, f = uv_sphere(1, 24, 12, (0, 0, 0))
    m = principled("sun_disc", hexc("#ffd08a"), 0.5, emit=hexc("#ffb862"), emit_s=0.0)
    ob = mesh_obj("sun_disc", [p * 4.5 for p in v], f, m, coll=coll)
    return ob, m
