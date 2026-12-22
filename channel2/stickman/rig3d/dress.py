"""Set dressing + look for the path-traced scenes (2026-12-22): the licensed asset library (stickman/assets, CC0 Poly Haven
models + PBR textures) instead of bare boxes, a detailed suitcase, sea foam, and the "lens" (haze by depth, bloom).
  model(rel, height=None)  -> an EMPTY holding the glTF model, base at the origin, centred, scaled to `height`
  pbr_tex(name, folder, scale, tint, mix) -> image-textured material (box-projected in world space: static sets only)
  suitcase(name, mat, metal, box, cyl)    -> an EMPTY (0.45 x 0.24 x 0.62, centred)
  lens(sc, haze, start, depth, amount)    -> compositor: depth haze + bloom"""
import os, math
import bpy
from mathutils import Vector
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "lib")


def model(rel, height=None, name=None):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(LIB, "models", "polyhaven", rel, rel + ".gltf"))
    new = [o for o in bpy.data.objects if o not in before]; bpy.context.view_layer.update()
    P = [o.matrix_world @ Vector(c) for o in new if o.type == "MESH" for c in o.bound_box]
    lo = Vector([min(p[i] for p in P) for i in range(3)]); hi = Vector([max(p[i] for p in P) for i in range(3)])
    s = (height / (hi.z - lo.z)) if height else 1.0
    inner = bpy.data.objects.new((name or rel) + "_in", None); bpy.context.scene.collection.objects.link(inner)
    for o in new:
        if o.parent is None: o.parent = inner
    inner.scale = (s, s, s); inner.location = (-(lo.x + hi.x) / 2 * s, -(lo.y + hi.y) / 2 * s, -lo.z * s)
    e = bpy.data.objects.new(name or rel, None); bpy.context.scene.collection.objects.link(e); inner.parent = e
    return e


def pbr_tex(name, folder, scale=1.0, tint=(1, 1, 1), mix=1.0, rough=1.0, bump=0.6, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links; b = N["Principled BSDF"]
    g = N.new("ShaderNodeNewGeometry"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale,) * 3
    L.new(g.outputs["Position"], mp.inputs["Vector"])
    def im(f, cs):
        t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(LIB, "materials", folder, f), check_existing=True)
        t.image.colorspace_settings.name = cs; t.projection = "BOX"; t.projection_blend = 0.2; L.new(mp.outputs["Vector"], t.inputs["Vector"]); return t
    c = im("color.jpg", "sRGB"); mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = mix
    L.new(c.outputs["Color"], mx.inputs[6]); mx.inputs[7].default_value = (*tint, 1); L.new(mx.outputs[2], b.inputs["Base Color"])
    r = im("rough.jpg", "Non-Color"); mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; mu.inputs[1].default_value = rough
    L.new(r.outputs["Color"], mu.inputs[0]); L.new(mu.outputs[0], b.inputs["Roughness"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.01
    L.new(c.outputs["Color"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Coat Weight"].default_value = coat
    return m


def bevel(o, w, seg=3):
    """rounded edges on a scaled box() (the scale is applied first, or the bevel is skewed)"""
    me = o.data; s = o.scale.copy()
    for v in me.vertices: v.co = Vector((v.co.x * s.x, v.co.y * s.y, v.co.z * s.z))
    o.scale = (1, 1, 1); md = o.modifiers.new("bev", "BEVEL"); md.width = w; md.segments = seg
    for p in me.polygons: p.use_smooth = True
    return o


def suitcase(name, mat, metal, dark, box, cyl):
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e)
    bevel(box(name + "_shell", (0.45, 0.24, 0.6), (0, 0, 0), mat, parent=e), 0.045)
    for k in range(5):                                             # the ribs of a hard-shell case
        bevel(box(name + "_rib", (0.028, 0.262, 0.5), (-0.15 + 0.075 * k, 0, 0), mat, parent=e), 0.01, 2)
    box(name + "_zip", (0.456, 0.014, 0.606), (0, 0, 0), dark, parent=e)
    for sx in (-1, 1):
        cyl(name + "_bar", 0.009, 0.22, (sx * 0.1, 0.07, 0.4), metal, parent=e, verts=10)
        for sy in (-1, 1):
            cyl(name + "_wheel", 0.032, 0.025, (sx * 0.17, sy * 0.08, -0.32), dark, rot=(0, math.pi / 2, 0), parent=e, verts=16)
    bevel(box(name + "_grip", (0.23, 0.03, 0.03), (0, 0.07, 0.51), dark, parent=e), 0.012, 2)
    return e


def foam(m, line=None, scale=4.0):
    """broken foam streaks on a water material (moves with the ripple clock, node "ripple" W)"""
    N = m.node_tree.nodes; L = m.node_tree.links; b = N["Principled BSDF"]
    g = N.new("ShaderNodeNewGeometry"); n = N.new("ShaderNodeTexNoise"); n.noise_dimensions = "4D"; n.name = "foam"
    n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = 7; n.inputs["Distortion"].default_value = 1.6
    L.new(g.outputs["Position"], n.inputs["Vector"])
    r = N.new("ShaderNodeValToRGB"); e = r.color_ramp.elements; e[0].position = 0.485; e[0].color = (0, 0, 0, 1); e[1].position = 0.515; e[1].color = (0, 0, 0, 1)
    k = r.color_ramp.elements.new(0.5); k.color = (1, 1, 1, 1); L.new(n.outputs["Fac"], r.inputs["Fac"])      # thin lace, not blobs
    pn = N.new("ShaderNodeTexNoise"); pn.inputs["Scale"].default_value = 1.1; L.new(g.outputs["Position"], pn.inputs["Vector"])
    pr = N.new("ShaderNodeMapRange"); pr.inputs["From Min"].default_value = 0.5; pr.inputs["From Max"].default_value = 0.68; pr.inputs["To Max"].default_value = 0.4
    L.new(pn.outputs["Fac"], pr.inputs["Value"]); ml = N.new("ShaderNodeMath"); ml.operation = "MULTIPLY"     # patches, not marble
    L.new(r.outputs["Color"], ml.inputs[0]); L.new(pr.outputs["Result"], ml.inputs[1])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; L.new(ml.outputs[0], mx.inputs[0])
    mx.inputs[6].default_value = b.inputs["Base Color"].default_value; mx.inputs[7].default_value = (0.75, 0.86, 0.86, 1)
    L.new(mx.outputs[2], b.inputs["Base Color"])
    inv = N.new("ShaderNodeMapRange"); inv.inputs["To Min"].default_value = b.inputs["Transmission Weight"].default_value; inv.inputs["To Max"].default_value = 0.0
    L.new(ml.outputs[0], inv.inputs["Value"]); L.new(inv.outputs["Result"], b.inputs["Transmission Weight"])
    ro = N.new("ShaderNodeMapRange"); ro.inputs["To Min"].default_value = b.inputs["Roughness"].default_value; ro.inputs["To Max"].default_value = 0.7
    L.new(ml.outputs[0], ro.inputs["Value"]); L.new(ro.outputs["Result"], b.inputs["Roughness"])


def lens(sc, haze=(0.09, 0.03, 0.03), start=2.5, depth=14.0, amount=0.55, bloom=0.35):
    sc.view_layers[0].use_pass_mist = True
    w = sc.world; w.mist_settings.start = start; w.mist_settings.depth = depth; w.mist_settings.falloff = "LINEAR"
    sc.use_nodes = True; T = sc.node_tree; N, L = T.nodes, T.links
    for x in list(N): N.remove(x)
    rl = N.new("CompositorNodeRLayers"); out = N.new("CompositorNodeComposite")
    mu = N.new("CompositorNodeMath"); mu.operation = "MULTIPLY"; mu.inputs[1].default_value = amount; L.new(rl.outputs["Mist"], mu.inputs[0])
    mx = N.new("CompositorNodeMixRGB"); L.new(mu.outputs[0], mx.inputs[0]); L.new(rl.outputs["Image"], mx.inputs[1]); mx.inputs[2].default_value = (*haze, 1); mx.name = "HAZE"
    gl = N.new("CompositorNodeGlare"); gl.glare_type = "BLOOM"; gl.quality = "MEDIUM"
    for k, v in (("Threshold", 1.2), ("Strength", bloom), ("Size", 0.55)):
        if k in gl.inputs: gl.inputs[k].default_value = v
    L.new(mx.outputs[0], gl.inputs["Image"]); L.new(gl.outputs[0], out.inputs["Image"])
    return mx
