"""EXPERIMENTAL art direction ('toon'): matte materials, inverted-hull outlines, layered mountains, stylised pines.
Applied on top of the stable studio engine with --style toon; nothing here changes the default look."""
import math, random
import bpy
from mathutils import Vector, noise
from .util import principled, nodes, hexc, mesh_obj, uv_sphere, loft, add_subsurf, smooth

INK = hexc("#0e1630")   # outline colour: dark navy, never pure black


def outline_mat():
    m = bpy.data.materials.get("ink")
    if m:
        return m
    m = bpy.data.materials.new("ink"); m.use_nodes = True
    n, l = nodes(m)
    n.remove(n["Principled BSDF"])
    em = n.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*INK, 1); em.inputs["Strength"].default_value = 1.0
    tr = n.new("ShaderNodeBsdfTransparent")
    geo = n.new("ShaderNodeNewGeometry")
    lp = n.new("ShaderNodeLightPath")
    mul = n.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
    l.new(geo.outputs["Backfacing"], mul.inputs[0]); l.new(lp.outputs["Is Camera Ray"], mul.inputs[1])
    mix = n.new("ShaderNodeMixShader")
    l.new(mul.outputs[0], mix.inputs[0]); l.new(tr.outputs[0], mix.inputs[1]); l.new(em.outputs[0], mix.inputs[2])
    l.new(mix.outputs[0], n["Material Output"].inputs["Surface"])
    return m


def add_outline(ob, width):
    if ob.type != "MESH" or not ob.data.materials:
        return
    ink = outline_mat()
    ob.data.materials.append(ink)
    s = ob.modifiers.new("ink", "SOLIDIFY")
    s.thickness = -width
    s.offset = 1.0
    s.use_flip_normals = True
    s.use_rim = False
    s.material_offset = len(ob.data.materials) - 1
    s.material_offset_rim = len(ob.data.materials) - 1


def matte_everything():
    keep_shiny = {"pupil", "lens", "glint", "headlamp", "beacon", "plow_glass", "lantern", "reflector"}
    for m in bpy.data.materials:
        if not m.use_nodes or m.name in keep_shiny:
            continue
        b = m.node_tree.nodes.get("Principled BSDF")
        if not b:
            continue
        b.inputs["Coat Weight"].default_value = 0.0
        b.inputs["Sheen Weight"].default_value = min(b.inputs["Sheen Weight"].default_value, 0.12)
        b.inputs["Specular IOR Level"].default_value = 0.22
        if not b.inputs["Roughness"].is_linked:
            b.inputs["Roughness"].default_value = max(b.inputs["Roughness"].default_value, 0.82)
        if b.inputs["Subsurface Weight"].default_value > 0.2 and "snow" not in m.name:
            b.inputs["Subsurface Weight"].default_value = 0.12
    g = bpy.data.materials.get("glint")
    if g:
        g.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 1.6
    p = bpy.data.materials.get("pupil")
    if p:
        b = p.node_tree.nodes["Principled BSDF"]
        b.inputs["Coat Weight"].default_value = 0.0
        b.inputs["Roughness"].default_value = 0.45


def shrink_glints():
    for ob in bpy.data.objects:
        if ob.name.startswith("glint."):
            ob.scale = (ob.scale.x * 0.6, ob.scale.y, ob.scale.z * 0.6)


def outline_scene(nina_coll):
    skip = ("mouth", "brow", "pupil", "glint", "lid", "fringe", "nose", "torch_lens")
    for ob in nina_coll.objects:
        if ob.type == "MESH" and not ob.name.startswith(skip):
            add_outline(ob, 0.006 if not ob.name.startswith(("white",)) else 0.05)
    for ob in bpy.data.objects:
        n = ob.name
        if n.startswith(("tent", "rock", "plow_", "wheel", "stake", "sleepingbag", "pine")) and "trunk" not in n:
            add_outline(ob, 0.012 if n.startswith(("tent", "stake")) else 0.035 if n.startswith("pine") else 0.02)


# ---------------------------------------------------------------- environment upgrades
def mountains(coll, height_fn):
    rock = principled("mtn_rock", hexc("#4b5876"), 0.9)
    snow = principled("mtn_snow", hexc("#dfe8f7"), 0.85)
    m = bpy.data.materials.new("mountain"); m.use_nodes = True
    n, l = nodes(m)
    n.remove(n["Principled BSDF"])
    a = n.new("ShaderNodeBsdfPrincipled"); a.inputs["Base Color"].default_value = (*hexc("#46526e"), 1); a.inputs["Roughness"].default_value = 0.9
    b = n.new("ShaderNodeBsdfPrincipled"); b.inputs["Base Color"].default_value = (*hexc("#e4ecf8"), 1); b.inputs["Roughness"].default_value = 0.85
    geo = n.new("ShaderNodeNewGeometry"); sep = n.new("ShaderNodeSeparateXYZ"); l.new(geo.outputs["Normal"], sep.inputs[0])
    nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.08; nz.inputs["Detail"].default_value = 5
    ma = n.new("ShaderNodeMath"); ma.operation = "MULTIPLY_ADD"; ma.inputs[1].default_value = 0.5
    l.new(nz.outputs["Fac"], ma.inputs[0]); l.new(sep.outputs["Z"], ma.inputs[2])
    mr = n.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.78; mr.inputs["From Max"].default_value = 0.9
    l.new(ma.outputs[0], mr.inputs["Value"])
    mix = n.new("ShaderNodeMixShader"); l.new(mr.outputs[0], mix.inputs[0]); l.new(a.outputs[0], mix.inputs[1]); l.new(b.outputs[0], mix.inputs[2])
    l.new(mix.outputs[0], n["Material Output"].inputs["Surface"])
    for k, (dist, hgt, seed) in enumerate(((48, 16, 1.0), (78, 30, 4.0), (118, 48, 9.0))):
        verts, faces = [], []
        NA, NR = 220, 14
        for i in range(NA + 1):
            ang = 2 * math.pi * i / NA
            ridge = 0.0
            for o, w in ((1.3, 0.55), (3.1, 0.3), (7.7, 0.15)):
                ridge += w * abs(noise.noise(Vector((math.cos(ang) * o * 3, math.sin(ang) * o * 3, seed))))
            peak = hgt * (0.35 + 1.1 * ridge)
            for j in range(NR + 1):
                t = j / NR
                r = dist + 30 * (1 - t)
                z = peak * (t ** 1.4) + 2.5 * noise.noise(Vector((ang * 9, t * 4, seed)))
                verts.append(Vector((math.cos(ang) * r, math.sin(ang) * r, z - 3)))
        for i in range(NA):
            for j in range(NR):
                q = i * (NR + 1) + j
                faces.append((q, q + NR + 1, q + NR + 2, q + 1))
        ob = mesh_obj(f"mountains{k}", verts, faces, m, coll=coll)
        add_subsurf(ob, 1, 1)


def stylised_pine(name, at, hgt, coll, mat, rnd):
    """Drooping scalloped tiers with lumpy snow loads (replaces stacked cones in this style)."""
    green = bpy.data.materials.get("pine_toon") or principled("pine_toon", hexc("#1f5a43"), 0.9)
    snow = bpy.data.materials.get("pine_snow") or principled("pine_snow", hexc("#eef3fb"), 0.85, sss=0.1)
    tiers = 5
    for k in range(tiers):
        t = k / tiers
        base = hgt * (0.14 + 0.72 * t)
        top = base + hgt * 0.34 * (1 - 0.25 * t)
        r = hgt * 0.30 * (1 - 0.78 * t) + 0.1
        seg, rings = 40, 7
        verts, faces, sv = [], [], []
        lobes = rnd.choice((7, 8, 9))
        ph = rnd.uniform(0, 6.28)
        for j in range(rings + 1):
            u = j / rings                     # 0 rim -> 1 tip
            for i in range(seg):
                a = 2 * math.pi * i / seg
                scal = 1 + 0.14 * math.cos(lobes * a + ph) * (1 - u)
                rr = r * max(0.0, 1 - u) ** 0.9 * scal
                droop = -0.18 * r * max(0.0, 1 - u) ** 2 * (0.6 + 0.4 * math.cos(lobes * a + ph))
                verts.append(Vector((math.cos(a) * rr, math.sin(a) * rr, base + (top - base) * u ** 1.15 + droop)))
        for j in range(rings):
            for i in range(seg):
                a0, b0 = j * seg + i, j * seg + (i + 1) % seg
                faces.append((a0, b0, b0 + seg, a0 + seg))
        ob = mesh_obj(f"{name}_t{k}", [Vector(at) + v for v in verts], faces, green, coll=coll)
        ob.modifiers.new("thick", "SOLIDIFY").thickness = 0.05
        add_subsurf(ob, 1, 1)
        # snow load: the upper part of the tier, slightly larger, with a lumpy lower edge
        cut = 0.35 + 0.15 * rnd.random()
        cv = []
        for j in range(rings + 1):
            u = cut + (1 - cut) * j / rings
            for i in range(seg):
                a = 2 * math.pi * i / seg
                scal = 1 + 0.14 * math.cos(lobes * a + ph) * (1 - u)
                lump = 0.06 * r * (0.5 + 0.5 * noise.noise(Vector((math.cos(a) * 3, math.sin(a) * 3, k + at[0]))))
                rr = r * max(0.0, 1 - u) ** 0.9 * scal * 1.04 + lump * (j == 0)
                droop = -0.18 * r * max(0.0, 1 - u) ** 2 * (0.6 + 0.4 * math.cos(lobes * a + ph))
                z = base + (top - base) * u ** 1.15 + droop + 0.035 + (0.05 * r * (1 - j / rings))
                cv.append(Vector(at) + Vector((math.cos(a) * rr, math.sin(a) * rr, z)))
        so = mesh_obj(f"{name}_s{k}", cv, faces, snow, coll=coll)
        so.modifiers.new("thick", "SOLIDIFY").thickness = 0.06
        add_subsurf(so, 1, 1)
    v, f, _ = loft([(Vector(at) + Vector((0, 0, -0.3)), hgt * 0.04), (Vector(at) + Vector((0, 0, hgt * 0.3)), hgt * 0.03)], seg=10)
    mesh_obj(name + "_trunk", v, f, principled("bark", hexc("#3b2416"), 0.9), coll=coll)
