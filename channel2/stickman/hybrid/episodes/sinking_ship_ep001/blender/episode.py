# Sinking Ship ep001, FULL EPISODE v2 interiors + deck + rescue boat (STORYBOARD.md shots 1, 3-19, 21-23; shots 2 and
# 20 are ship.py exteriors). Same method as opening.py (whose helpers this file reuses): flat 2D stickman cards
# (cards.mjs PNG frames, animated on twos) inside lit, dressed 3D sets.
#   blender -b -P episode.py -- --shot N --a FIRST --b LAST --cards DIR --out DIR [--res 1.0 --samples 48]
# Sets: cabin v2 (1, 3-6), red corridor (7, 8), main stairwell (9), map insert (10), galley (11), lower deck (12-15),
# crew stairs (16), open deck + wave (17-19), dawn rescue boat (21-23).
import os, sys, json
HERE = os.path.dirname(os.path.abspath(sys.argv[sys.argv.index("-P") + 1] if "-P" in sys.argv else __file__))
exec(open(os.path.join(HERE, "opening.py")).read().split("# ================================================================ SHOT 1")[0])
SPEC = json.load(open(os.path.join(HERE, "episode_shots.json")))
SH = {s["n"]: s for s in SPEC["shots"]}
NF = round((SH[SHOT]["b"] - SH[SHOT]["a"]) * SPEC["fps"])
sc.render.use_persistent_data = False          # objects move between frames; keep the BVH honest


# ---------------------------------------------------------------- extra kit
def mat_noise_col(name, c1, c2, scale, rough=0.6, bump=0.0, metal=0.0, coat=0.0):
    m = pbr(name, c1, rough, metal=metal, coat=coat); N, L, b = nodes(m)
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = 6; L.new(tc.outputs["Object"], nz.inputs["Vector"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = (*c1, 1); mx.inputs[7].default_value = (*c2, 1)
    L.new(nz.outputs["Fac"], mx.inputs[0]); L.new(mx.outputs[2], b.inputs["Base Color"])
    if bump:
        bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; L.new(nz.outputs["Fac"], bp.inputs["Height"])
        L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def stripes(name, c1, c2, scale, rough=0.5, axis="X", bump=0.2, coat=0.0):
    """planks / panels / tiles-in-one-direction: a wave texture in bands"""
    m = pbr(name, c1, rough, coat=coat); N, L, b = nodes(m)
    tc = N.new("ShaderNodeTexCoord"); wv = N.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = axis
    wv.inputs["Scale"].default_value = scale; wv.inputs["Distortion"].default_value = 1.5; wv.inputs["Detail"].default_value = 3
    L.new(tc.outputs["Object"], wv.inputs["Vector"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = (*c1, 1); mx.inputs[7].default_value = (*c2, 1)
    L.new(wv.outputs["Fac"], mx.inputs[0]); L.new(mx.outputs[2], b.inputs["Base Color"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; L.new(wv.outputs["Fac"], bp.inputs["Height"])
    L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def tiles(name, c1, c2, scale, rough=0.3):
    m = pbr(name, c1, rough); N, L, b = nodes(m)
    tc = N.new("ShaderNodeTexCoord"); br = N.new("ShaderNodeTexBrick"); br.inputs["Scale"].default_value = scale
    br.inputs["Color1"].default_value = (*c1, 1); br.inputs["Color2"].default_value = (*c1, 1)
    br.inputs["Mortar"].default_value = (*c2, 1); br.inputs["Mortar Size"].default_value = 0.02; br.offset = 0.0
    L.new(tc.outputs["Object"], br.inputs["Vector"]); L.new(br.outputs["Color"], b.inputs["Base Color"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.3; L.new(br.outputs["Fac"], bp.inputs["Height"])
    L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def murky_water(name="sea_in", tint=(0.22, 0.36, 0.33), dens=0.9, ripple=10.0, strength=0.35):
    """sea water inside the ship: green-grey, part transmissive (a visible body, not a mirror), rippled, absorbing"""
    m = water_mat(name, tint, ripple, strength); N, L, b = nodes(m)
    b.inputs["Roughness"].default_value = 0.12; b.inputs["Transmission Weight"].default_value = 0.55
    va = N.new("ShaderNodeVolumeAbsorption"); va.inputs["Color"].default_value = (0.32, 0.55, 0.5, 1)
    va.inputs["Density"].default_value = dens; L.new(va.outputs["Volume"], N["Material Output"].inputs["Volume"])
    return m


def foam_mat(name="foam", amount=0.66, scale=3.0, stretch=(1, 4, 1)):
    """floating foam scum / streaks: white where noise is high, transparent elsewhere; 'flow' mapping moves it"""
    m = bpy.data.materials.new(name); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear()
    out = N.new("ShaderNodeOutputMaterial"); tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.name = "flow"
    mp.inputs["Scale"].default_value = stretch
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 8
    nz.inputs["Roughness"].default_value = 0.62
    L.new(tc.outputs["Object"], mp.inputs["Vector"]); L.new(mp.outputs["Vector"], nz.inputs["Vector"])
    cr = N.new("ShaderNodeMapRange"); cr.inputs["From Min"].default_value = amount; cr.inputs["From Max"].default_value = amount + 0.12
    L.new(nz.outputs["Fac"], cr.inputs["Value"])
    df = N.new("ShaderNodeBsdfPrincipled"); df.inputs["Base Color"].default_value = (0.85, 0.88, 0.86, 1); df.inputs["Roughness"].default_value = 0.7
    tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader")
    L.new(cr.outputs["Result"], mx.inputs["Fac"]); L.new(tr.outputs["BSDF"], mx.inputs[1]); L.new(df.outputs["BSDF"], mx.inputs[2])
    L.new(mx.outputs["Shader"], out.inputs["Surface"]); m.blend_method = "HASHED"
    return m


def flow(m, x, y):
    m.node_tree.nodes["flow"].inputs["Location"].default_value = (x, y, 0)


def water_level(z, cx=0.0, cy=0.0, size=30.0, depth=3.0, mat=None, foam=None):
    """a world-level body of water (the ship heels, water stays level) + an optional foam film on top"""
    bpy.ops.mesh.primitive_cube_add(size=1, location=(cx, cy, z - depth / 2)); w = bpy.context.object; w.name = "water_body"
    w.scale = (size, size, depth); w.data.materials.append(mat or murky_water())
    f = None
    if foam:
        bpy.ops.mesh.primitive_plane_add(size=size, location=(cx, cy, z + 0.002)); f = bpy.context.object
        f.data.materials.append(foam); f.visible_shadow = False
    return w, f


def grid(name, nx, ny, fn, mat, parent=None, smooth=True):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); vs = []
    for j in range(ny):
        vs.append([bm.verts.new(fn(i / (nx - 1), j / (ny - 1))) for i in range(nx)])
    for j in range(ny - 1):
        for i in range(nx - 1):
            bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    for p in me.polygons:
        p.use_smooth = smooth
    me.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def text(body, loc, size, mat, parent=None, rot=(math.pi / 2, 0, 0), align="CENTER", bold=True):
    cu = bpy.data.curves.new("txt", "FONT"); cu.body = body; cu.size = size; cu.align_x = align; cu.align_y = "CENTER"
    o = bpy.data.objects.new("txt_" + body[:8], cu); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = rot
    o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def empty(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); e.location = loc; e.rotation_euler = rot
    if parent:
        e.parent = parent
    return e


def curtain(name, loc, w, h, mat, parent=None, folds=7, sway=0.0):
    x0, y0, z0 = loc
    return grid(name, 40, 30, lambda u, v: (x0 + (u - 0.5) * w, y0 + 0.035 * math.sin(u * folds * 2 * math.pi) + sway * v * v,
                                             z0 + (v - 0.5) * h), mat, parent)


def sky_dawn(strength=0.35, elev=2.5):
    w = bpy.data.worlds.new("dawn"); sc.world = w; w.use_nodes = True; N, L = w.node_tree.nodes, w.node_tree.links
    sk = N.new("ShaderNodeTexSky")
    try:
        sk.sky_type = "NISHITA"; sk.sun_elevation = math.radians(elev); sk.sun_rotation = math.radians(70); sk.air_density = 1.4
        sk.dust_density = 2.5
    except Exception:
        pass
    L.new(sk.outputs["Color"], N["Background"].inputs["Color"]); N["Background"].inputs["Strength"].default_value = strength


def ocean(z, size=60, scale=1.2, chop=0.8, res=10, mat=None, t=0.0, spatial=50.0):
    bpy.ops.mesh.primitive_plane_add(size=2, location=(0, 0, z)); o = bpy.context.object; o.name = "ocean"
    m = o.modifiers.new("ocean", "OCEAN"); m.geometry_mode = "GENERATE"; m.resolution = res; m.spatial_size = int(spatial)
    m.repeat_x = m.repeat_y = max(1, int(size / spatial)); m.wave_scale = scale; m.choppiness = chop; m.time = t
    m.use_foam = True; m.foam_layer_name = "foam"; m.foam_coverage = 0.3
    o.location = (-size / 2, -size / 2 + 20, z)
    sea = mat or pbr("sea", (0.02, 0.05, 0.06), 0.12)
    N, L, b = nodes(sea)
    at = N.new("ShaderNodeAttribute"); at.attribute_name = "foam"
    cr = N.new("ShaderNodeMapRange"); cr.inputs["From Min"].default_value = 0.2; cr.inputs["From Max"].default_value = 0.8
    L.new(at.outputs["Fac"], cr.inputs["Value"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = b.inputs["Base Color"].default_value
    mx.inputs[7].default_value = (0.8, 0.85, 0.85, 1); L.new(cr.outputs["Result"], mx.inputs[0]); L.new(mx.outputs[2], b.inputs["Base Color"])
    o.data.materials.append(sea)
    return o, m


def droplets(n, mat, rmin=0.004, rmax=0.02):
    out = []
    for i in range(n):
        bpy.ops.mesh.primitive_ico_sphere_add(radius=rmin + R.random() ** 2 * (rmax - rmin), subdivisions=2); d = bpy.context.object
        d.data.materials.append(mat); bpy.ops.object.shade_smooth(); d.hide_render = True
        out.append([d, R.random(), R.random(), R.random(), R.random()])
    return out


def rain(n, center, spread, mat, length=0.5):
    out = []
    for i in range(n):
        bpy.ops.mesh.primitive_cylinder_add(vertices=4, radius=0.004, depth=length); s = bpy.context.object
        s.data.materials.append(mat); s.visible_shadow = False; s.rotation_euler = (0.25, 0.1, 0)
        out.append((s, Vector((center[0] + (R.random() - 0.5) * spread[0], center[1] + (R.random() - 0.5) * spread[1],
                               center[2] + (R.random() - 0.5) * spread[2])), R.random()))
    return out


def rain_step(drops, t, fall=9.0, span=6.0):
    for s, p, ph in drops:
        s.location = (p.x - 0.25 * ((t * fall + ph * span) % span), p.y, p.z + span / 2 - ((t * fall + ph * span) % span))


def flicker(t, seed=1.0):
    """emergency-light flicker 0..1 (mostly on, short dips)"""
    v = math.sin(t * 13.0 + seed) * math.sin(t * 7.3 + seed * 2)
    return 0.35 if v > 0.82 else 1.0


M_RED = pbr("emerg_red", (0.2, 0.01, 0.01), 0.4, emit=(1.0, 0.08, 0.04), estr=12.0)
M_WHITE_EMIT = pbr("panel_emit", (1, 1, 1), 0.4, emit=(1.0, 0.9, 0.75), estr=8.0)
M_PAPER = pbr("laminate", (0.93, 0.9, 0.8), 0.22, coat=1.0)
M_INK = pbr("ink", (0.03, 0.03, 0.03), 0.5)
M_REDINK = pbr("redink", (0.75, 0.05, 0.04), 0.5)
M_GREENINK = pbr("greenink", (0.02, 0.55, 0.2), 0.5, emit=(0.05, 0.9, 0.3), estr=0.6)
M_CURT = mat_noise_col("curtain", (0.38, 0.05, 0.07), (0.25, 0.03, 0.05), 30, 0.85, bump=0.1)
M_CASE = pbr("suitcase", (0.33, 0.13, 0.06), 0.35, coat=0.6)
M_CASE2 = pbr("suitcase2", (0.1, 0.2, 0.35), 0.3, coat=0.6)
M_CASE3 = pbr("suitcase3", (0.6, 0.55, 0.5), 0.35, coat=0.6)
M_SOFA = pbr("sofa", (0.55, 0.45, 0.38), 0.8)
M_LEATHER = mat_noise_col("leather", (0.05, 0.06, 0.07), (0.1, 0.11, 0.13), 40, 0.35, bump=0.15, coat=0.3)
M_PANEL = stripes("woodpanel", (0.25, 0.13, 0.06), (0.36, 0.2, 0.1), 3.0, 0.4, "X", 0.15, coat=0.3)
M_CORR_CARPET = mat_noise_col("corr_carpet", (0.25, 0.04, 0.05), (0.15, 0.02, 0.03), 60, 0.95, bump=0.3)
M_TILE = tiles("tile", (0.82, 0.8, 0.76), (0.3, 0.3, 0.3), 6.0, 0.2)
M_STEELP = mat_noise_col("steel_panel", (0.5, 0.52, 0.53), (0.38, 0.4, 0.42), 8, 0.35, bump=0.05, metal=0.9)
M_PAINT = mat_noise_col("ship_paint", (0.78, 0.79, 0.77), (0.62, 0.63, 0.6), 12, 0.45, bump=0.05)
M_DECKWOOD = stripes("deck", (0.32, 0.23, 0.15), (0.2, 0.14, 0.09), 9.0, 0.35, "Y", 0.3, coat=0.6)
M_YELLOW = pbr("hazard", (0.9, 0.7, 0.05), 0.4)
M_ORANGE = pbr("rescue_orange", (0.95, 0.3, 0.03), 0.4, coat=0.4)
M_FOIL = mat_noise_col("foil", (0.85, 0.65, 0.25), (0.6, 0.45, 0.15), 25, 0.3, bump=0.8, metal=1.0)
M_BLANKET = mat_noise_col("blanket", (0.35, 0.37, 0.4), (0.25, 0.27, 0.3), 50, 0.95, bump=0.3)
M_SPRAY = pbr("spray", (0.95, 0.98, 0.98), 0.15, trans=0.45, ior=1.33, emit=(0.8, 0.9, 0.95), estr=0.25)
M_RAIN = pbr("rainstreak", (0.8, 0.85, 0.9), 0.2, emit=(0.6, 0.7, 0.8), estr=0.4)
M_SHARD = pbr("shard", (0.9, 0.97, 1.0), 0.02, trans=1.0, ior=1.5)


def esc_map(parent, loc, rot, w=0.32, wet=0.0):
    """THE KEY OBJECT: the laminated escape map on the back of every cabin door. Big, simple, readable:
    red YOU ARE HERE, grey MAIN STAIRS (left), green CREW STAIRS (right) with a dashed green route."""
    M = empty("MAP", loc, rot, parent); h = w * 1.35; s = w / 0.32
    box("map_back", (w, 0.004, h), (0, 0, 0), M_PAPER, M)
    box("map_head", (w * 0.94, 0.003, h * 0.12), (0, -0.003, h * 0.41), pbr("maphead", (0.75, 0.06, 0.05), 0.3), M)
    text("ESCAPE PLAN", (0, -0.006, h * 0.41), 0.034 * s, pbr("white", (1, 1, 1), 0.4), M)
    def ln(x0, z0, x1, z1, mat=M_INK, t=0.004):
        L_ = math.hypot(x1 - x0, z1 - z0); a = math.atan2(z1 - z0, x1 - x0)
        box("ln", (L_, 0.002, t * s), ((x0 + x1) / 2, -0.004, (z0 + z1) / 2), mat, M, rot=(0, -a, 0))
    W2 = w * 0.42
    for z in (0.06, -0.02):                               # the corridor (two walls)
        ln(-W2, z * s, W2, z * s)
    for i in range(4):                                    # cabins on both sides (all inside the paper)
        x = -W2 + 0.045 * s + i * 0.07 * s
        ln(x, 0.06 * s, x, 0.10 * s); ln(x, -0.02 * s, x, -0.06 * s)
    box("main_st", (0.075 * s, 0.002, 0.07 * s), (-W2 + 0.03 * s, -0.004, -0.105 * s), pbr("grey", (0.5, 0.5, 0.5), 0.5), M)
    text("MAIN\nSTAIRS", (-W2 + 0.03 * s, -0.006, -0.172 * s), 0.021 * s, M_INK, M)
    box("crew_st", (0.075 * s, 0.002, 0.07 * s), (W2 - 0.03 * s, -0.004, -0.105 * s), M_GREENINK, M)
    text("CREW\nSTAIRS", (W2 - 0.03 * s, -0.006, -0.172 * s), 0.021 * s, M_GREENINK, M)
    for i in range(9):                                    # the dashed route to the crew stairs
        x = -0.06 * s + i * 0.021 * s
        box("dash", (0.013 * s, 0.002, 0.008 * s), (x, -0.005, 0.02 * s), M_GREENINK, M)
    box("dash_dn", (0.008 * s, 0.002, 0.045 * s), (W2 - 0.03 * s, -0.005, -0.035 * s), M_GREENINK, M)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.012 * s, depth=0.002, location=(-0.08 * s, -0.005, 0.02 * s), rotation=(math.pi / 2, 0, 0))
    dot = bpy.context.object; dot.data.materials.append(M_REDINK); dot.parent = M
    text("YOU ARE HERE", (-0.075 * s, -0.006, 0.125 * s), 0.019 * s, M_REDINK, M)
    ln(-0.08 * s, 0.112 * s, -0.08 * s, 0.04 * s, M_REDINK, 0.003)             # pointer to the red dot
    if wet:
        N_, L_, b_ = nodes(M_PAPER); b_.inputs["Coat Roughness"].default_value = 0.02
    return M


def cabin_door(parent, loc, yaw, mat=None, with_map=True, open_deg=0.0, number="214"):
    """a cabin door hinged on its left edge (local x=0), facing -y in local space; returns the hinge empty"""
    H = empty("hinge", loc, (0, 0, yaw), parent)
    D = empty("door_leaf", (0, 0, 0), (0, 0, math.radians(open_deg)), H)
    box("leaf", (0.82, 0.045, 2.02), (0.41, 0, 1.02), mat or pbr("door", (0.84, 0.8, 0.72), 0.45, coat=0.3), D)
    box("kick", (0.82, 0.05, 0.16), (0.41, 0, 0.1), M_STEEL, D)
    box("handle", (0.14, 0.03, 0.025), (0.7, -0.05, 1.02), M_BRASS, D)
    box("handle_b", (0.14, 0.03, 0.025), (0.7, 0.05, 1.02), M_BRASS, D)
    plate = box("numplate", (0.14, 0.01, 0.06), (0.41, -0.03, 1.62), M_BRASS, D)
    text(number, (0.41, -0.04, 1.62), 0.045, M_INK, D)
    if with_map:
        esc_map(D, (0.41, 0.03, 1.35), (0, 0, math.pi), 0.3)    # on the INSIDE face (+y side)
    return H, D


def dressing_cabin(ROOM, W, D, Hh, burst=False, door_gap=None):
    """the hero's cabin, dressed: bed with headboard + bedding, curtains each side of the porthole, framed print,
    nightstand + lamp, desk + mirror + chair, wardrobe, luggage rack + open suitcase, rug, ceiling light"""
    box("floor", (W, D, 0.04), (0, D / 2, -0.02), M_CARPET, ROOM)
    box("ceiling", (W, D, 0.04), (0, D / 2, Hh + 0.02), pbr("ceil", (0.85, 0.82, 0.76), 0.7), ROOM)
    box("back", (W, 0.08, Hh), (0, D + 0.04, Hh / 2), M_WALL, ROOM)
    box("left", (0.08, D, Hh), (-W / 2 - 0.04, D / 2, Hh / 2), M_WALL, ROOM)
    if door_gap:                                          # the right wall with a doorway (y0..y1) to the corridor
        y0, y1 = door_gap
        box("right_a", (0.08, y0, Hh), (W / 2 + 0.04, y0 / 2, Hh / 2), M_WALL, ROOM)
        box("right_b", (0.08, D - y1, Hh), (W / 2 + 0.04, (D + y1) / 2, Hh / 2), M_WALL, ROOM)
        box("lintel", (0.08, y1 - y0, Hh - 2.05), (W / 2 + 0.04, (y0 + y1) / 2, (Hh + 2.05) / 2), M_WALL, ROOM)
        box("corr_fl", (3.0, 5.0, 0.04), (W / 2 + 1.5, (y0 + y1) / 2, -0.02), M_CORR_CARPET, ROOM)
        box("corr_wall", (0.08, 5.0, Hh), (W / 2 + 2.2, (y0 + y1) / 2, Hh / 2), M_WALL, ROOM)
        for yy in (y0 - 1.2, y1 + 1.2):
            box("corr_door", (0.05, 0.82, 2.02), (W / 2 + 2.15, yy, 1.02), pbr("cd", (0.84, 0.8, 0.72), 0.45, coat=0.3), ROOM)
        box("corr_strip", (0.03, 4.0, 0.05), (W / 2 + 2.15, (y0 + y1) / 2, Hh - 0.15), M_RED, ROOM)
        light("POINT", (W / 2 + 1.2, (y0 + y1) / 2, Hh - 0.3), 160, (1.0, 0.07, 0.04), size=0.3, parent=ROOM)
    else:
        box("right", (0.08, D, Hh), (W / 2 + 0.04, D / 2, Hh / 2), M_WALL, ROOM)
    box("front", (W, 0.08, Hh), (0, -0.04, Hh / 2), M_WALL, ROOM).hide_render = False
    for nm, x0, x1, y0, y1 in (("wains_l", -W / 2 + 0.01, -W / 2 + 0.01, 0, D), ("wains_r", W / 2 - 0.01, W / 2 - 0.01, 0, D)):
        box(nm, (0.02, D, 0.9), (x0, D / 2, 0.45), M_PANEL, ROOM)
    box("wains_b", (W, 0.02, 0.9), (0, D - 0.01, 0.45), M_PANEL, ROOM)
    box("rail_b", (W, 0.04, 0.05), (0, D - 0.02, 0.92), M_WOOD, ROOM)
    # porthole in the back wall above the bed
    PH = (-0.7, D - 0.02, 1.55)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.26, minor_radius=0.04, location=PH, rotation=(math.pi / 2, 0, 0))
    ring = bpy.context.object; ring.data.materials.append(M_BRASS); ring.parent = ROOM; bpy.ops.object.shade_smooth()
    for k in range(8):
        a = k * math.pi / 4
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.014, location=(PH[0] + 0.26 * math.cos(a), PH[1] - 0.04, PH[2] + 0.26 * math.sin(a)))
        bpy.context.object.data.materials.append(M_BRASS); bpy.context.object.parent = ROOM
    sea_disc = cyl("ph_sea", 0.24, 0.02, (PH[0], PH[1] + 0.03, PH[2]),
                   pbr("ph_sea", (0.02, 0.08, 0.09), 0.2, emit=(0.08, 0.35, 0.4), estr=1.2), rot=(math.pi / 2, 0, 0), parent=ROOM)
    if not burst:
        cyl("ph_glass", 0.24, 0.012, (PH[0], PH[1] - 0.02, PH[2]), M_GLASS, rot=(math.pi / 2, 0, 0), parent=ROOM)
    curtain("curt_l", (PH[0] - 0.5, D - 0.12, 1.45), 0.42, 1.9, M_CURT, ROOM)
    curtain("curt_r", (PH[0] + 0.5, D - 0.12, 1.45), 0.42, 1.9, M_CURT, ROOM)
    box("curt_rod", (1.5, 0.03, 0.03), (PH[0], D - 0.1, 2.42), M_BRASS, ROOM)
    # bed: headboard against the back wall under the porthole
    bx, by = -0.7, D - 1.05
    box("bed_base", (1.6, 2.0, 0.3), (bx, by, 0.15), M_WOOD, ROOM)
    box("mattress", (1.56, 1.96, 0.22), (bx, by, 0.41), M_LINEN, ROOM)
    grid("duvet", 30, 30, lambda u, v: (bx - 0.82 + 1.64 * u, by - 1.0 + 1.5 * v,
                                         0.56 + 0.05 * math.sin(u * 9 + v * 4) * math.sin(v * 7) - (0.25 if u < 0.03 or u > 0.97 else 0)),
         mat_noise_col("duvet", (0.88, 0.86, 0.8), (0.75, 0.66, 0.5), 18, 0.8, bump=0.3), ROOM)
    box("throw", (1.64, 0.45, 0.05), (bx, by - 0.75, 0.6), M_THROW, ROOM)
    for px in (-0.38, 0.38):
        box("pillow", (0.6, 0.38, 0.16), (bx + px, D - 0.3, 0.6), M_PILLOW, ROOM, rot=(math.radians(-20), 0, 0))
    box("headboard", (1.7, 0.08, 1.0), (bx, D - 0.06, 0.8), M_LEATHER, ROOM)
    box("nightstand", (0.45, 0.42, 0.5), (bx + 1.1, D - 0.3, 0.25), M_WOOD, ROOM)
    lamp = cyl("table_lamp", 0.11, 0.22, (bx + 1.1, D - 0.3, 0.75), M_SHADE, parent=ROOM)
    cyl("lamp_base", 0.04, 0.2, (bx + 1.1, D - 0.3, 0.6), M_BRASS, parent=ROOM)
    lamp_l = light("POINT", (bx + 1.1, D - 0.3, 0.78), 45, (1.0, 0.6, 0.3), size=0.08, parent=ROOM)
    # framed print on the left wall
    box("frame", (0.03, 0.9, 0.62), (-W / 2 + 0.02, by, 1.55), M_WOOD, ROOM)
    box("print", (0.02, 0.8, 0.52), (-W / 2 + 0.035, by, 1.55), mat_noise_col("print", (0.12, 0.3, 0.42), (0.75, 0.72, 0.6), 4, 0.5), ROOM)
    # desk + mirror + chair (right wall), wardrobe near the door
    box("desk", (0.5, 1.1, 0.04), (W / 2 - 0.27, D - 0.9, 0.76), M_WOOD, ROOM)
    box("desk_leg", (0.46, 0.04, 0.74), (W / 2 - 0.27, D - 0.38, 0.37), M_WOOD, ROOM)
    box("mirror", (0.02, 0.7, 0.8), (W / 2 - 0.02, D - 0.9, 1.4), pbr("mirror", (0.9, 0.9, 0.9), 0.05, metal=1.0), ROOM)
    chair = box("chair", (0.42, 0.42, 0.06), (W / 2 - 0.7, D - 1.0, 0.45), M_LEATHER, ROOM)
    box("wardrobe", (0.6, 0.8, 2.1), (W / 2 - 0.31, 0.45, 1.05), M_PANEL, ROOM)
    box("rack", (0.8, 0.45, 0.45), (-0.9, 0.5, 0.22), M_WOOD, ROOM)
    case = box("suitcase", (0.75, 0.48, 0.26), (-0.9, 0.5, 0.58), M_CASE, ROOM, rot=(0, 0, math.radians(8)))
    box("rug", (1.4, 0.9, 0.01), (0.2, 1.3, 0.005), mat_noise_col("rug", (0.5, 0.36, 0.2), (0.3, 0.15, 0.08), 20, 0.95, bump=0.2), ROOM)
    box("ceil_panel", (0.8, 0.8, 0.02), (0, D / 2, Hh - 0.01), M_SHADE_DIM, ROOM)
    return {"PH": PH, "bed": (bx, by), "lamp": lamp, "lamp_l": lamp_l, "case": case, "chair": chair, "sea_disc": sea_disc}


def floaters(n, region, z, mats):
    out = []
    for i in range(n):
        s = (0.1 + R.random() * 0.35, 0.08 + R.random() * 0.25, 0.03 + R.random() * 0.08)
        o = box("float", s, (lerp(region[0], region[1], R.random()), lerp(region[2], region[3], R.random()), z), mats[i % len(mats)])
        out.append((o, R.random() * 6.28, R.random()))
    return out


def bob(fl, z, t, drift=(0.0, 0.0)):
    for o, ph, sp in fl:
        o.location.z = z + 0.01 + 0.015 * math.sin(t * 2.2 + ph)
        o.location.x += drift[0] / 24.0 * (0.5 + sp); o.location.y += drift[1] / 24.0 * (0.5 + sp)
        o.rotation_euler = (0.08 * math.sin(t * 1.7 + ph), 0.08 * math.cos(t * 1.3 + ph), ph + 0.2 * t * sp)


def corridor(ROOM, L, Wd=2.2, Hh=2.35, red=True, doors=True, galley=False):
    """a long ship corridor along +y: carpet, panelled walls, handrails, cabin doors (each with the SAME escape map
    inside), ceiling panels dark, red emergency strips + EXIT sign at the far end"""
    floor_m = M_TILE if galley else M_CORR_CARPET
    box("c_floor", (Wd, L, 0.04), (0, L / 2, -0.02), floor_m, ROOM)
    box("c_ceil", (Wd, L, 0.04), (0, L / 2, Hh + 0.02), pbr("c_ceil", (0.7, 0.68, 0.64), 0.7), ROOM)
    wall_m = M_STEELP if galley else M_WALL
    for sx in (-1, 1):
        box("c_wall", (0.08, L, Hh), (sx * (Wd / 2 + 0.04), L / 2, Hh / 2), wall_m, ROOM)
        if not galley:
            box("c_wains", (0.02, L, 0.95), (sx * (Wd / 2 - 0.01), L / 2, 0.475), M_PANEL, ROOM)
        cyl("c_rail", 0.025, L, (sx * (Wd / 2 - 0.06), L / 2, 0.95), M_BRASS if not galley else M_STEEL, rot=(math.pi / 2, 0, 0), parent=ROOM)
    box("c_end", (Wd, 0.08, Hh), (0, L + 0.04, Hh / 2), wall_m, ROOM)
    lights = []
    for k in range(int(L / 2.5)):
        y = 1.2 + k * 2.5
        box("c_panel", (0.5, 0.9, 0.02), (0, y, Hh - 0.005), pbr("panel_off", (0.6, 0.6, 0.58), 0.4), ROOM)
        if red:
            for sx in (-1, 1):
                box("c_strip", (0.03, 0.5, 0.05), (sx * (Wd / 2 - 0.02), y, Hh - 0.12), M_RED, ROOM)
            lights.append(light("POINT", (0, y, Hh - 0.25), 18, (1.0, 0.07, 0.04), size=0.3, parent=ROOM))
        if doors and not galley:
            for sx in (-1, 1):
                if (k + (sx > 0)) % 2 == 0:
                    cabin_door(ROOM, (sx * (Wd / 2 - 0.05), y + 0.4 * sx, 0), -sx * math.pi / 2,
                               with_map=False, number=str(200 + k * 2 + (sx > 0)))
    sign = box("exit_box", (0.6, 0.08, 0.22), (0, L - 0.05, Hh - 0.25), pbr("exitbox", (0.05, 0.05, 0.05), 0.4), ROOM)
    text("EXIT", (0, L - 0.1, Hh - 0.25), 0.16, pbr("exit", (0.1, 0.9, 0.3), 0.3, emit=(0.15, 1.0, 0.35), estr=12), ROOM)
    return lights


STEP = int(A.get("step", "1"))                   # 2 = render every other frame (held for two: the film runs on twos)


def run_frames(update):
    for f in range(FA - 1, FB, STEP):
        update(f)
        sc.frame_set(f + 1)
        sc.render.filepath = os.path.join(A["out"], f"e{SHOT:02d}_{f + 1:04d}.png")
        bpy.ops.render.render(write_still=True)
        print("frame", SHOT, f + 1, flush=True)


two = lambda f: f - f % 2                          # cards animate on twos
world((0.006, 0.008, 0.01), 1.0)
sc.view_settings.exposure = 0.55 if SHOT <= 16 else (0.35 if SHOT <= 19 else 0.0)   # dark interiors must still read


def cam_fill(cam, energy=25.0, col=(0.78, 0.84, 0.95)):
    """a soft key from just above the lens: faces and the near set read in the dark without flattening the mood"""
    l = light("AREA", (0, 0, 0), energy, col, size=1.6); l.parent = cam; l.location = (0, 0.35, 0.1); l.rotation_euler = (0, 0, 0)
    return l


# ================================================================ CABIN v2: shots 1, 3, 4, 5, 6
if SHOT in (1, 3, 4, 5, 6):
    W, D, Hh = 3.6, 4.2, 2.5
    ROOM = empty("ROOM")
    K = dressing_cabin(ROOM, W, D, Hh, burst=True, door_gap=(1.0, 1.82) if SHOT in (3, 6) else None)
    PH, (bx, by) = K["PH"], K["bed"]
    HEEL = {1: 2, 3: 5, 4: 6, 5: 7, 6: 7}[SHOT]
    ROOM.rotation_euler = (0, math.radians(HEEL), 0)
    bpy.context.view_layer.update()
    WL0, WL1 = {1: (-0.2, 0.02), 3: (0.12, 0.35), 4: (0.35, 0.95), 5: (0.95, 1.42), 6: (1.42, 1.45)}[SHOT]
    fm = foam_mat("cabin_foam"); wm = murky_water(ripple=6.0, strength=0.45)
    WATER, FOAM = water_level(WL0, 0, D / 2, 12, 3, wm, fm)
    fl = floaters(9 if SHOT >= 4 else 4, (-1.4, 1.4, 0.4, D - 0.4), WL0,
                  [M_PILLOW, M_CASE2, M_LINEN, pbr("book", (0.5, 0.1, 0.1), 0.6), M_THROW, M_LEATHER])
    # the sea pours in through the burst porthole (all shots: the jet keeps feeding the room)
    PHW = ROOM.matrix_world @ Vector(PH)
    jet = droplets(900, M_SPRAY, 0.005, 0.026)
    shards = []
    if SHOT == 1:
        for i in range(26):
            bpy.ops.mesh.primitive_plane_add(size=0.05 + R.random() * 0.07); s = bpy.context.object
            s.data.materials.append(M_SHARD); s.hide_render = True; shards.append((s, R.random(), R.random(), R.random()))
    JM = mat_noise_col("jetwater", (0.35, 0.55, 0.53), (0.92, 0.95, 0.95), 9, 0.15, bump=1.0); nodes(JM)[2].inputs["Transmission Weight"].default_value = 0.55
    jetcore = cyl("jetcore", 0.075, 1.0, (0, 0, 0), JM, verts=24)
    jetcore.visible_shadow = False
    flash = light("AREA", (PHW.x, PHW.y + 0.5, PHW.z), 0, (0.6, 0.75, 1.0), size=0.6, rot=(math.radians(90), 0, 0))
    light("AREA", (0.2, 0.6, Hh - 0.1), 20, (0.6, 0.75, 0.9), size=1.6)              # cold fill (night)
    lamp_l = K["lamp_l"]
    gap = None
    if SHOT in (3, 6):                                    # the cabin door on the right wall, near the front
        hinge, leaf = cabin_door(ROOM, (W / 2, 1.0, 0), math.pi / 2, with_map=True)
        # flipped so the inside face (map) faces into the room (-x)
        gap = box("gapsheet", (0.15, 0.82, 0.02), (W / 2 - 0.06, 1.41, 0.02), mat_noise_col("gapwater", (0.6, 0.75, 0.74), (0.95, 0.97, 0.96), 20, 0.2, bump=0.5), ROOM)
        light("POINT", (W / 2 + 0.6, 1.4, 0.2), 40, (1.0, 0.1, 0.05), size=0.2, parent=ROOM)      # red from the corridor
    hero = Card(f"e{SHOT}_hero", 1.75, px=1, lit=0.42)
    if SHOT == 1:
        cam = camera((0.9, 0.35, 1.0), (bx, by + 0.3, 1.05), 16, roll=math.radians(3))
        cam_fill(cam, 14.0 if SHOT in (7, 8, 9, 11, 12, 13, 14, 15) else 22.0)
    elif SHOT == 3:
        cam = camera((-1.2, 3.4, 1.6), (W / 2, 1.3, 1.0), 18)
        cam_fill(cam, 14.0 if SHOT in (7, 8, 9, 11, 12, 13, 14, 15) else 22.0)
    elif SHOT == 4:
        cam = camera((0.8, 0.3, 1.45), (-0.1, 3.0, 1.05), 18)
        cam_fill(cam, 14.0 if SHOT in (7, 8, 9, 11, 12, 13, 14, 15) else 22.0)
    elif SHOT == 5:
        cam = camera((0.35, 0.3, WL1 + 0.04), (-0.1, 3.0, WL1 + 0.1), 20)
        cam_fill(cam, 14.0 if SHOT in (7, 8, 9, 11, 12, 13, 14, 15) else 22.0)
    else:
        cam = camera((-1.0, 3.9, 1.95), (W / 2, 1.5, 1.25), 22)
        cam_fill(cam, 14.0 if SHOT in (7, 8, 9, 11, 12, 13, 14, 15) else 22.0)

    def update(f):
        t = f / 24.0; u = f / max(1, NF - 1)
        wl = lerp(WL0, WL1, ease(u)) if SHOT != 1 else lerp(WL0, WL1, ease(clamp((f - 30) / (NF - 30))))
        WATER.location.z = wl - 1.5; FOAM.location.z = wl + 0.002
        set_time(wm, t * 0.9); flow(fm, 0.05 * t, -0.35 * t)
        bob(fl, wl, t, (0.0, -0.02))
        for o, ph, sp in fl:
            o.hide_render = wl < 0.0
        # the jet: from the porthole down onto the bed / into the water, droplets on parabolas
        burst_u = 1.0
        start = PHW + Vector((0, -0.05, 0)); vel = Vector((0.15, -2.6, 0.6)) * (1.0 if SHOT < 5 else 0.6)
        jetcore.hide_render = True
        if not jetcore.hide_render:
            end = start + vel * 0.42 + Vector((0, 0, -4.9 * 0.42 * 0.42))
            mid = (start + end) / 2; d = end - start
            jetcore.location = mid; jetcore.scale = (1.0 + 0.15 * math.sin(t * 30), 1.0, d.length)
            jetcore.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        for d, a, b, c, e in jet:
            if burst_u <= 0 or SHOT in (3, 5, 6):
                d.hide_render = True; continue
            tt = ((t * (1.4 + e) + a) % 0.55)
            v = vel + Vector(((b - 0.5) * 1.6, (c - 0.5) * 1.2, (e - 0.5) * 1.4))
            p = start + v * tt + Vector((0, 0, -4.9 * tt * tt))
            d.location = p; d.hide_render = p.z < wl or (p - cam.location).length < 1.3
        if SHOT == 1:
            for s, a, b, c in shards:                       # glass shards blown in on frames 0-14
                k = f + 3
                s.hide_render = k > 20
                if not s.hide_render:
                    tt = k / 24.0; v = Vector(((a - 0.5) * 2.4, -2.0 - b * 2.0, (c - 0.3) * 1.6))
                    s.location = start + v * tt + Vector((0, 0, -4.9 * tt * tt)); s.rotation_euler = (a * 9 + tt * 20, b * 7 + tt * 14, c * 5)
            flash.data.energy = 4000 * clamp(1 - f / 6.0) + (2500 if f in (9, 10, 52, 53) else 0)   # the burst + a lightning flick
            hp = Vector((bx + 0.15, by - 0.2, 0.52)); hp = ROOM.matrix_world @ hp
            hero.frame(two(f), tuple(hp), cam)
            shake = 0.05 * clamp(1 - f / 14.0) * math.sin(f * 2.7)
            aim(cam, (0.9 + shake, 0.35 + 0.06 * ease(u), 1.0 + shake * 0.5), (bx, by + 0.3, 1.05), 16, roll=math.radians(3) + shake * 0.4)
        elif SHOT == 3:
            hp = ROOM.matrix_world @ Vector((W / 2 - 0.55, 1.5, 0.0))
            hero.frame(two(f), tuple(hp), cam)
            gap.scale.x = 1.0 + 0.3 * math.sin(t * 9)
            flow(fm, -0.6 * t, 0.0)
            aim(cam, (-1.2 + 0.25 * ease(u), 3.4 - 0.2 * ease(u), 1.6), (W / 2, 1.3, 1.0), 18 + 3 * ease(u))
        elif SHOT == 4:
            hero.frame(two(f), tuple(ROOM.matrix_world @ Vector((-0.1, 3.0, 0.0))), cam)
            aim(cam, (0.8 - 0.2 * ease(u), 0.3 + 0.4 * ease(u), 1.45), (-0.1, 3.0, 1.05 + 0.1 * ease(u)), 18 + 6 * ease(u))
        elif SHOT == 5:
            hero.frame(two(f), tuple(ROOM.matrix_world @ Vector((-0.1, 3.0, 0.0))), cam)
            K["lamp"].hide_render = f > 30; lamp_l.data.energy = 45 if f < 26 else (300 if f in (26, 28) else 0)
            aim(cam, (0.35, 0.3 + 0.3 * ease(u), wl + 0.04), (-0.1, 3.0, wl + 0.1), 20)
        else:
            open_u = ease(clamp(f / 30.0))
            hinge.rotation_euler = (0, 0, math.pi / 2 + math.radians(-70) * open_u)
            hp = ROOM.matrix_world @ Vector((1.0, 1.75, 0.3))          # treading water: shoulders out
            hero.frame(two(f), tuple(hp), cam)
            lamp_l.data.energy = 0; K["lamp"].hide_render = True
            cu = ease(clamp((f - 30) / 40)); aim(cam, (-1.0 + 0.5 * cu, 3.9 - 0.4 * cu, 1.95), (W / 2, 1.5, 1.25 + 0.1 * cu), 22 + 8 * cu)
    run_frames(update)

# ================================================================ RED CORRIDOR: shots 7, 8
elif SHOT in (7, 8):
    ROOM = empty("ROOM")
    lights = corridor(ROOM, 16.0)
    fm = foam_mat("corr_foam"); wm = murky_water(ripple=7.0, strength=0.5)
    WL = 0.14
    WATER, FOAM = water_level(WL, 0, 8, 30, 2, wm, fm)
    sofa = box("sofa", (1.4, 0.7, 0.45), (0.3, 6.0, WL + 0.1), M_SOFA, rot=(0, 0, math.radians(25)))
    cases = [box("case", (0.5, 0.24, 0.7), (lerp(-0.6, 0.6, R.random()), 2.5 + i * 1.7, 0.35), [M_CASE, M_CASE2, M_CASE3][i % 3],
                 rot=(0, 0, R.random())) for i in range(5)]
    fl = floaters(8, (-0.9, 0.9, 1.0, 12.0), WL, [M_LINEN, M_PILLOW, pbr("bag", (0.2, 0.2, 0.25), 0.6), M_THROW])
    light("AREA", (0, -0.5, 1.6), 8, (0.7, 0.75, 0.9), size=1.0, rot=(math.radians(90), 0, 0))
    hero = Card(f"e{SHOT}_hero", 1.75, lit=0.42)
    cam = camera((0.35, -0.6, 1.45), (0.0, 10.0, 1.1), 18)
    cam_fill(cam, 14.0 if SHOT in (7, 8, 9, 11, 12, 13, 14, 15) else 22.0)
    TILT = math.radians(15)

    def update(f):
        t = f / 24.0; u = f / max(1, NF - 1)
        for i, l in enumerate(lights):
            l.data.energy = 18 * flicker(t, i * 1.7)
        set_time(wm, t); flow(fm, 0.0, -0.4 * t)
        bob(fl, WL, t, (0.0, -0.05))
        sofa.location.z = WL + 0.1 + 0.02 * math.sin(t * 2)
        if SHOT == 7:
            ROOM.rotation_euler = (0, math.radians(4), 0)
            hero.frame(two(f), (0.25, 1.6 + 0.9 * u, 0.0), cam)
            aim(cam, (0.35, -0.6 + 0.4 * u, 1.45), (0.0, 10.0, 1.1), 18)
            for c in cases:
                c.location.z = 0.35
        else:
            roll = TILT * ease(clamp((f - 6) / 26.0))
            ROOM.rotation_euler = (0, roll, 0)
            for i, c in enumerate(cases):                  # suitcases slide downhill (toward +x) as the deck rolls
                k = ease(clamp((f - 10 - i * 4) / 24.0))
                c.location.x = lerp(-0.6 + 0.3 * i, 0.85, k); c.rotation_euler.y = roll * 0.8; c.location.z = 0.35 + (c.location.x * math.sin(-roll))
            hero.frame(two(f), (0.2 + 0.3 * ease(clamp((f - 6) / 26.0)), 2.2, 0.0), cam)
            aim(cam, (0.35, -0.3, 1.45), (0.0, 10.0, 1.1), 20, roll=roll * 0.6)
    run_frames(update)

# ================================================================ MAIN STAIRWELL CRUSH: shot 9
elif SHOT == 9:
    ROOM = empty("ROOM")
    for k in range(12):                                    # a wide grand staircase rising along +y
        box("step", (4.0, 0.32, 0.18), (0, 2.0 + k * 0.32, 0.09 + k * 0.18), M_CORR_CARPET, ROOM)
        box("nose", (4.0, 0.04, 0.03), (0, 1.86 + k * 0.32, 0.17 + k * 0.18), M_BRASS, ROOM)
    box("landing", (6, 4, 0.04), (0, 0, -0.02), M_CORR_CARPET, ROOM)
    for sx in (-1, 1):
        box("sw", (0.1, 8, 5), (sx * 2.1, 3, 2.5), M_PANEL, ROOM)
        for k in range(12):
            cyl("baluster", 0.02, 0.9, (sx * 1.95, 2.0 + k * 0.32, 0.6 + k * 0.18), M_BRASS, parent=ROOM)
        cyl("banister", 0.04, 4.4, (sx * 1.95, 3.8, 1.98), M_WOOD, rot=(math.radians(90 - 29), 0, 0), parent=ROOM)
    box("back", (6, 0.1, 6), (0, 6.5, 3), M_PANEL, ROOM)
    chand = cyl("chandelier", 0.4, 0.3, (0, 3.5, 3.8), M_SHADE_DIM, parent=ROOM)
    reds = [light("POINT", (sx * 1.6, y, 2.6), 30, (1.0, 0.07, 0.04), size=0.3, parent=ROOM) for sx in (-1, 1) for y in (1.0, 4.0)]
    for sx in (-1, 1):
        box("strip", (0.03, 3.0, 0.05), (sx * 2.04, 2.5, 2.2), M_RED, ROOM)
    light("AREA", (0, -2, 4), 30, (0.8, 0.8, 0.9), size=3, rot=(math.radians(40), 0, 0))
    people = []
    for i in range(7):
        step = 1 + (i * 5) % 6
        people.append((Card(f"e9_p{i}", 1.75, lit=0.42), Vector((-1.4 + i * 0.45 + 0.1 * (i % 2), 2.0 + step * 0.32, step * 0.18 + 0.18))))
    off = Card("e9_off", 1.75, lit=0.42); hero = Card("e9_hero", 1.75, lit=0.42)
    ROOM.rotation_euler = (0, math.radians(8), 0)
    cam = camera((0.8, -2.2, 3.6), (0.0, 3.0, 1.0), 20, roll=math.radians(-6))
    cam_fill(cam, 14.0 if SHOT in (7, 8, 9, 11, 12, 13, 14, 15) else 22.0)

    def update(f):
        t = f / 24.0; u = f / max(1, NF - 1)
        for i, l in enumerate(reds):
            l.data.energy = 30 * flicker(t, i)
        for i, (c, p) in enumerate(people):
            c.frame(two(f), tuple(ROOM.matrix_world @ (p + Vector((0.05 * math.sin(t * 5 + i), 0.04 * math.sin(t * 4 + i * 2), 0)))), cam)
        off.frame(two(f), tuple(ROOM.matrix_world @ Vector((1.4, 5.6, 2.15))), cam)
        hero.frame(two(f), tuple(ROOM.matrix_world @ Vector((0.9, 0.6, 0.0))), cam)
        aim(cam, (0.8, -2.2 + 0.3 * u, 3.6 - 0.2 * u), (0.0, 3.0, 1.0), 20, roll=math.radians(-6))
    run_frames(update)

# ================================================================ MAP INSERT: shot 10 (the finger finds the crew stairs)
elif SHOT == 10:
    world((0.01, 0.002, 0.002), 1.0)
    MAP = esc_map(None, (0, 0, 1.2), (math.radians(-6), 0, 0), 0.32, wet=1.0)
    drip = droplets(30, M_SPRAY, 0.002, 0.006)
    for d, a, b, c, e in drip:
        d.hide_render = False; d.location = (lerp(-0.14, 0.14, a), -0.01, 1.2 + lerp(-0.2, 0.2, b)); d.scale = (1, 0.5, 1.6)
    light("AREA", (0.3, -0.6, 1.6), 4, (1.0, 0.25, 0.15), size=0.8, rot=(math.radians(60), 0, math.radians(20)))
    light("AREA", (-0.4, -0.5, 1.0), 1.5, (0.6, 0.8, 1.0), size=0.5, rot=(math.radians(80), 0, math.radians(-30)))
    finger = cyl("finger", 0.009, 0.09, (0, 0, 0), M_INK, verts=16)
    route = [o for o in MAP.children if o.name.startswith("dash")]
    cam = camera((0.0, -1.85, 1.2), (0.0, 0.0, 1.2), 50)
    cam_fill(cam, 14.0 if SHOT in (7, 8, 9, 11, 12, 13, 14, 15) else 22.0)

    def update(f):
        t = f / 24.0; u = ease(clamp(f / (NF * 0.7)))
        for i, o in enumerate(route):                      # the route lights up dash by dash ahead of the finger
            o.hide_render = i > u * len(route)
        x = lerp(-0.08, 0.1, u); z = 1.2 + 0.02 * 1.0 + lerp(0.0, -0.045, clamp((u - 0.8) / 0.2))
        finger.location = (x + 0.02, -0.03, z - 0.06); finger.rotation_euler = (math.radians(-20), math.radians(25), 0)
        aim(cam, (0.01 * u, -1.85 + 0.15 * u, 1.2), (0.01 * u, 0.0, 1.2 - 0.01 * u), 50)   # whole map stays in frame
    run_frames(update)

# ================================================================ GALLEY CORRIDOR: shot 11
elif SHOT == 11:
    ROOM = empty("ROOM")
    lights = corridor(ROOM, 10.0, Wd=2.4, galley=True, doors=False)
    for k in range(6):                                     # steel counters + hanging pans/ladles on the left
        box("counter", (0.7, 1.4, 0.9), (-0.85, 1.5 + k * 1.5, 0.45), M_STEELP, ROOM)
    pans = []
    for k in range(10):
        P_ = empty("pan_piv", (-0.85, 1.2 + k * 0.8, 2.1), parent=ROOM)
        cyl("pan_handle", 0.01, 0.3, (0, 0, -0.15), M_STEEL, parent=P_)
        cyl("pan", 0.12 if k % 2 else 0.05, 0.04 if k % 2 else 0.12, (0, 0, -0.34), M_STEEL, rot=(math.pi / 2, 0, 0) if k % 2 else (0, 0, 0), parent=P_)
        pans.append((P_, R.random() * 6))
    fm = foam_mat("g_foam"); wm = murky_water(ripple=8.0)
    WATER, FOAM = water_level(0.2, 0, 5, 20, 2, wm, fm)
    ROOM.rotation_euler = (0, math.radians(10), 0)
    hero = Card("e11_hero", 1.75, lit=0.42)
    cam = camera((0.6, -0.3, 1.35), (0.0, 4.0, 1.1), 22)
    cam_fill(cam, 14.0 if SHOT in (7, 8, 9, 11, 12, 13, 14, 15) else 22.0)

    def update(f):
        t = f / 24.0
        for i, l in enumerate(lights):
            l.data.energy = 18 * flicker(t, i)
        for P_, ph in pans:
            P_.rotation_euler = (math.radians(12) * math.sin(t * 2.4 + ph), 0, 0)
        set_time(wm, t); flow(fm, 0, -0.3 * t)
        hero.frame(two(f), tuple(ROOM.matrix_world @ Vector((0.3, 2.2 + 0.3 * ease(clamp(f / 10)), 0.0))), cam)
    run_frames(update)

# ================================================================ LOWER DECK: shots 12-15 (the kid, the uphill door)
elif SHOT in (12, 13, 14, 15):
    ROOM = empty("ROOM")
    TIL = math.radians(22)
    if SHOT == 12:                                         # inside the kid's flooding cabin, seen through a grille
        box("floor", (3, 3, 0.04), (0, 1.5, -0.02), M_CARPET, ROOM)
        for sx in (-1, 1):
            box("w", (0.08, 3, 2.4), (sx * 1.5, 1.5, 1.2), M_WALL, ROOM)
        box("back", (3, 0.08, 2.4), (0, 3.0, 1.2), M_WALL, ROOM)
        box("bunk", (1.9, 0.9, 0.4), (-0.4, 2.5, 0.2), M_WOOD, ROOM); box("bunk_m", (1.86, 0.86, 0.14), (-0.4, 2.5, 0.47), M_LINEN, ROOM)
        box("toy", (0.2, 0.2, 0.2), (0.5, 1.3, 0.3), pbr("toy", (0.9, 0.7, 0.1), 0.5))
        hinge, leaf = cabin_door(ROOM, (0.6, 2.96, 0), math.pi, with_map=True, number="012")
        for k in range(9):                                 # the grille in the foreground (we look through a vent)
            box("bar", (0.012, 0.012, 2.0), (-0.75 + k * 0.19, -0.4, 1.1), pbr("darkbar", (0.08, 0.08, 0.08), 0.4, metal=1.0))
        box("bar_h", (1.6, 0.012, 0.012), (0, -0.4, 1.75), pbr("darkbar2", (0.08, 0.08, 0.08), 0.4, metal=1.0))
        wm = murky_water(ripple=8.0); fm = foam_mat("k_foam")
        WATER, FOAM = water_level(0.5, 0, 1.5, 10, 2, wm, fm)
        light("POINT", (0, 1.5, 2.2), 70, (1.0, 0.08, 0.05), size=0.3, parent=ROOM)
        light("AREA", (0, -1, 1.5), 15, (0.6, 0.8, 1.0), size=1, rot=(math.radians(90), 0, 0))
        kid = Card("e12_kid", 1.75, lit=0.42)
        ROOM.rotation_euler = (0, TIL * 0.5, 0)
        cam = camera((0.3, -0.6, 1.25), (0.8, 2.6, 0.85), 24)
        cam_fill(cam, 14.0 if SHOT in (7, 8, 9, 11, 12, 13, 14, 15) else 22.0)

        def update(f):
            t = f / 24.0; set_time(wm, t); flow(fm, 0.1 * t, 0)
            kid.frame(two(f), tuple(ROOM.matrix_world @ Vector((0.85, 2.45, 0.0))), cam)
            aim(cam, (0.3, -0.6 + 0.2 * f / NF, 1.25), (0.8, 2.6, 0.85), 24)
    else:                                                  # the lower corridor, heeled hard: the door is "uphill"
        box("floor", (2.0, 8, 0.04), (0, 4, -0.02), M_CORR_CARPET, ROOM)
        box("ceil", (2.0, 8, 0.04), (0, 4, 2.3), pbr("c2", (0.6, 0.58, 0.55), 0.7), ROOM)
        box("lowwall", (0.08, 8, 2.3), (1.04, 4, 1.15), M_WALL, ROOM)
        box("highwall_a", (0.08, 2.6, 2.3), (-1.04, 1.3, 1.15), M_WALL, ROOM); box("highwall_b", (0.08, 4.58, 2.3), (-1.04, 5.71, 1.15), M_WALL, ROOM)
        box("hw_lintel", (0.08, 0.82, 0.25), (-1.04, 3.01, 2.175), M_WALL, ROOM)
        box("kidcabin", (2.0, 0.9, 2.2), (-2.1, 3.01, 1.1), pbr("kc", (0.6, 0.5, 0.4), 0.7), ROOM)
        light("POINT", (-1.6, 3.0, 1.6), 25, (1.0, 0.55, 0.3), size=0.2, parent=ROOM)
        H_, D_ = cabin_door(ROOM, (-1.0, 2.6, 0.0), math.pi / 2, with_map=False, number="012")   # on the uphill wall
        cyl("rail_l", 0.025, 8, (0.98, 4, 0.95), M_BRASS, rot=(math.pi / 2, 0, 0), parent=ROOM)
        PIV = empty("PIV", (0.0, 3.4, 2.3), parent=ROOM); PEND = empty("PEND")
        cyl("cord", 0.006, 0.45, (0, 0, -0.22), M_INK, parent=PEND); cyl("shade", 0.13, 0.15, (0, 0, -0.5), M_SHADE_DIM, parent=PEND)
        pl = light("POINT", (0, 0, -0.56), 60, (1.0, 0.6, 0.3), size=0.06, parent=PEND)
        reds = [light("POINT", (0.0, y, 2.0), 50, (1.0, 0.08, 0.04), size=0.3, parent=ROOM) for y in (1.0, 5.0)]
        box("strip", (0.03, 6.0, 0.05), (0.98, 4.0, 2.1), M_RED, ROOM)
        wm = murky_water(ripple=8.0); fm = foam_mat("l_foam")
        WATER, FOAM = water_level(0.35, 0, 4, 20, 2, wm, fm)
        hero = Card(f"e{SHOT}_hero", 1.75, lit=0.42)
        kid = Card("e15_kid", 1.75, lit=0.42) if SHOT == 15 else None
        cams = {13: ((0.7, 0.9, 0.5), (-0.9, 2.9, 1.2), 18), 14: ((0.75, 0.6, 1.0), (-0.2, 3.2, 1.6), 20), 15: ((0.7, 0.8, 0.9), (-0.7, 2.9, 1.2), 20)}
        cam = camera(*cams[SHOT])
        cam_fill(cam, 14.0 if SHOT in (7, 8, 9, 11, 12, 13, 14, 15) else 22.0)

        def update(f):
            t = f / 24.0; u = f / max(1, NF - 1)
            if SHOT == 14:
                roll = TIL * (1 - 0.75 * ease(u))           # the ship rolls back
            elif SHOT == 15:
                roll = TIL * 0.25 - TIL * 0.12 * ease(clamp(f / 20))
            else:
                roll = TIL
            ROOM.rotation_euler = (0, roll, 0)
            bpy.context.view_layer.update()
            sw = math.radians(14) * math.sin(t * 2.0) - (roll - TIL * 0.6) * 0.9
            PEND.matrix_world = Matrix.Translation(PIV.matrix_world.translation) @ Matrix.Rotation(sw, 4, "Y")
            for i, l in enumerate(reds):
                l.data.energy = 50 * flicker(t, i)
            set_time(wm, t); flow(fm, 0.15 * t, 0)
            if SHOT == 13:                                  # pushed up, then slams back
                lift = math.radians(35) * (math.sin(math.pi * clamp((f - 10) / 40)) ** 2)
                H_.rotation_euler = (0, 0, math.pi / 2 + lift)
                hp = Vector((-0.45, 2.8, 0.0))
            elif SHOT == 14:
                H_.rotation_euler = (0, 0, math.pi / 2)
                hp = Vector((-0.2, 3.0, 0.0))
            else:
                H_.rotation_euler = (0, 0, math.pi / 2 + math.radians(95) * ease(clamp(f / 14)))
                hp = Vector((-0.15, 3.0, 0.0))
                ku = ease(clamp((f - 8) / 20)); kp = Vector((-0.9, 3.0, 0.8)).lerp(Vector((-0.62, 2.55, 0.2)), ku)
                kid.frame(two(f), tuple(ROOM.matrix_world @ kp), cam)
            hero.frame(two(f), tuple(ROOM.matrix_world @ hp), cam, roll=0.0)
            c = cams[SHOT]
            aim(cam, c[0], c[1], c[2], roll=roll * 0.5)
    run_frames(update)

# ================================================================ CREW STAIRS: shot 16 (running at camera, water chasing)
elif SHOT == 16:
    ROOM = empty("ROOM")
    for k in range(14):                                    # steep narrow steel stairs, hazard nosing
        box("st", (1.0, 0.24, 0.04), (0, -k * 0.24, k * 0.22), M_STEELP, ROOM)
        box("nose", (1.0, 0.05, 0.045), (0, -k * 0.24 - 0.1, k * 0.22 + 0.005), M_YELLOW, ROOM)
    for sx in (-1, 1):
        box("sw", (0.06, 6, 5), (sx * 0.56, -1.5, 1.5), M_STEELP, ROOM)
        cyl("hr", 0.022, 4.2, (sx * 0.48, -1.55, 2.0), M_STEEL, rot=(math.radians(90 + 42.5), 0, 0), parent=ROOM)
    box("sign", (0.02, 0.5, 0.18), (-0.53, -1.2, 2.6), M_YELLOW, ROOM)
    text("CREW ONLY", (-0.52, -1.2, 2.6), 0.07, M_INK, ROOM, rot=(math.pi / 2, 0, -math.pi / 2))
    cage = [light("POINT", (0.3, -k * 1.2, 2.4 + k * 1.1), 25, (1.0, 0.85, 0.6), size=0.05, parent=ROOM) for k in range(3)]
    light("POINT", (0, 1.0, 0.0), 80, (1.0, 0.08, 0.04), size=0.4, parent=ROOM)
    wm = murky_water(ripple=12, strength=0.8); fm = foam_mat("s_foam", 0.58)
    WATER, FOAM = water_level(-0.3, 0, 2, 10, 2, wm, fm)
    spray = droplets(80, M_SPRAY, 0.006, 0.02)
    hero = Card("e16_hero", 1.75, lit=0.42); kid = Card("e16_kid", 1.75, lit=0.42)
    cam = camera((0.25, -4.3, 4.6), (0.0, -1.6, 2.2), 20)
    cam_fill(cam, 14.0 if SHOT in (7, 8, 9, 11, 12, 13, 14, 15) else 22.0)

    def update(f):
        t = f / 24.0; u = f / max(1, NF - 1)
        k = 2 + 5 * u                                       # they climb toward camera, step by step
        hero.frame(two(f), (0.18, -k * 0.24, k * 0.22 + 0.02), cam)
        kid.frame(two(f), (-0.22, -(k - 1.4) * 0.24, (k - 1.4) * 0.22 + 0.02), cam)
        wl = -0.3 + 0.9 * u; WATER.location.z = wl - 1; FOAM.location.z = wl + 0.002
        set_time(wm, t * 2); flow(fm, 0, 0.6 * t)
        for d, a, b, c, e in spray:
            tt = (t * 1.5 + a) % 0.5; d.hide_render = False
            d.location = ((b - 0.5) * 0.9, 0.2 - c * 0.6, wl + 2.4 * tt * (0.5 + e) - 4.9 * tt * tt)
            d.hide_render = d.location.z < wl
        aim(cam, (0.25, -4.3 + 0.2 * u, 4.6), (0.0, -1.6 - 0.4 * u, 2.2 + 0.3 * u), 20)
    run_frames(update)

# ================================================================ OPEN DECK + THE WAVE: shots 17, 18, 19
elif SHOT in (17, 18, 19):
    world((0.004, 0.006, 0.009), 1.0)
    SHIP = empty("SHIP")
    box("deck", (30, 8, 0.1), (0, -2, -0.05), M_DECKWOOD, SHIP)
    for k in range(31):                                    # the rail: stanchions + three wires
        cyl("stan", 0.025, 1.1, (-15 + k, 1.9, 0.55), M_PAINT, parent=SHIP)
    for z in (0.45, 0.8, 1.1):
        cyl("rail", 0.02 if z < 1 else 0.035, 30, (0, 1.9, z), M_PAINT, rot=(0, math.pi / 2, 0), parent=SHIP)
    box("house", (30, 0.4, 4.5), (0, -5.5, 2.25), M_PAINT, SHIP)
    for k in range(14):                                    # lit windows of the superstructure behind
        box("win", (1.1, 0.05, 0.7), (-13 + k * 2, -5.28, 1.9), pbr("win", (0.1, 0.08, 0.05), 0.2, emit=(1.0, 0.7, 0.4), estr=6), SHIP)
    for k in range(3):                                     # orange lifeboats in davits overhead
        box("lifeboat", (3.6, 1.3, 1.0), (-8 + k * 6, -4.2, 3.6), M_ORANGE, SHIP)
        box("lb_top", (3.3, 1.1, 0.25), (-8 + k * 6, -4.2, 4.2), pbr("lbw", (0.9, 0.9, 0.88), 0.4), SHIP)
    deckl = [light("SPOT", (-6 + k * 6, -4.8, 4.0), 600, (1.0, 0.8, 0.55), size=0.3, rot=(math.radians(30), 0, 0), parent=SHIP) for k in range(3)]
    for l in deckl:
        l.data.spot_size = math.radians(80)
    sea, oc = ocean(-4.0, size=200, scale=2.6, chop=1.0, res=10, spatial=50)
    moon = light("SUN", (0, 0, 10), 2.5, (0.6, 0.7, 0.9), size=2, rot=(math.radians(60), 0, math.radians(200)))
    bolt = light("SUN", (0, 0, 10), 0.0, (0.8, 0.85, 1.0), size=1, rot=(math.radians(20), 0, math.radians(170)))
    rn = rain(500, (0, 3.5, 3), (16, 9, 8), M_RAIN, 0.6)
    spray = droplets(320, M_SPRAY, 0.004, 0.016)
    hero = Card(f"e{SHOT}_hero", 1.75, lit=0.42); kid = Card(f"e{SHOT}_kid", 1.75, lit=0.42)
    HP, KP = (Vector((-1.3, 1.45, 0.0)), Vector((-0.55, 1.2, 0.0))) if SHOT == 19 else (Vector((0.15, 1.45, 0.0)), Vector((0.85, 1.3, 0.0)))
    wave = None
    if SHOT == 17:
        wmat = pbr("wavewater", (0.03, 0.09, 0.1), 0.08, trans=0.4, ior=1.33); N, L, b = nodes(wmat)
        gm = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(gm.outputs["Position"], sep.inputs["Vector"])
        cr = N.new("ShaderNodeMapRange"); cr.inputs["From Min"].default_value = 6.5; cr.inputs["From Max"].default_value = 11.0
        L.new(sep.outputs["Z"], cr.inputs["Value"])
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3; nz.inputs["Detail"].default_value = 8
        L.new(gm.outputs["Position"], nz.inputs["Vector"])
        mm = N.new("ShaderNodeMath"); mm.operation = "MULTIPLY"; L.new(cr.outputs["Result"], mm.inputs[0]); L.new(nz.outputs["Fac"], mm.inputs[1])
        cr2 = N.new("ShaderNodeMapRange"); cr2.inputs["From Min"].default_value = 0.2; cr2.inputs["From Max"].default_value = 0.45
        L.new(mm.outputs["Value"], cr2.inputs["Value"])
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = (0.03, 0.09, 0.1, 1); mx.inputs[7].default_value = (0.85, 0.9, 0.9, 1)
        L.new(cr2.outputs["Result"], mx.inputs[0]); L.new(mx.outputs[2], b.inputs["Base Color"])
        L.new(cr2.outputs["Result"], b.inputs["Roughness"])
        bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6; L.new(nz.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
        WV = {"yc": 14.0, "ext": 1.0}

        def wfn(u, v):
            a = v * math.pi * WV["ext"]; Rr = 8.0 * (1 - 0.25 * v)
            return (-14 + 28 * u, WV["yc"] + Rr * math.sin(a) * 0.9 - 2.0 * (1 - v) * 0, -4.0 + Rr * (1 - math.cos(a)) + 0.4 * math.sin(u * 17 + v * 5))
        wave = grid("wave", 120, 60, wfn, wmat)
        light("AREA", (0, -1, 9), 900, (0.75, 0.85, 1.0), size=12, rot=(math.radians(-35), 0, 0))
        em = N.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 0.15; L.new(mx.outputs[2], em.inputs["Color"])
        ad = N.new("ShaderNodeAddShader"); L.new(b.outputs["BSDF"], ad.inputs[0]); L.new(em.outputs["Emission"], ad.inputs[1])
        L.new(ad.outputs["Shader"], N["Material Output"].inputs["Surface"])
        cam = camera((-2.6, -3.4, 0.9), (1.0, 6.0, 4.0), 14)
        cam_fill(cam, 14.0 if SHOT in (7, 8, 9, 11, 12, 13, 14, 15) else 22.0)
    elif SHOT == 18:
        cam = camera((-0.4, -1.6, 1.25), (0.45, 1.5, 1.0), 20)
        cam_fill(cam, 14.0 if SHOT in (7, 8, 9, 11, 12, 13, 14, 15) else 22.0)
    else:
        beam_m = pbr("beam", (1, 1, 1), 0.5, emit=(0.9, 0.95, 1.0), estr=3.0); N, L, b = nodes(beam_m)
        lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.6
        tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader")
        L.new(lw.outputs["Facing"], mx.inputs["Fac"]); L.new(b.outputs["BSDF"], mx.inputs[1]); L.new(tr.outputs["BSDF"], mx.inputs[2])
        L.new(mx.outputs["Shader"], N["Material Output"].inputs["Surface"]); beam_m.blend_method = "HASHED"
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.6, location=(13, 29.3, 4.5)); beam = bpy.context.object
        beam.data.materials.append(pbr("lamp_glow", (1, 1, 1), 0.3, emit=(0.95, 0.97, 1.0), estr=60.0))
        rescue = box("rescue_ship", (24, 5, 7), (17, 32, -1.5), pbr("rescue_hull", (0.8, 0.25, 0.05), 0.5))
        light("POINT", (21, 40, 2), 3000, (1.0, 0.8, 0.6), size=1)
        for k in range(10):
            box("rwin", (0.8, 0.05, 0.4), (8 + k * 1.6, 29.4, 1.2), pbr("rw", (0.1, 0.1, 0.1), 0.3, emit=(1, 0.8, 0.5), estr=8))
        searchl = light("SPOT", (13, 29, 4.5), 30000, (0.9, 0.95, 1.0), size=0.2)
        searchl.data.spot_size = math.radians(9)
        cam = camera((-1.6, -1.9, 1.4), (5.0, 30.0, 2.5), 20)
        cam_fill(cam, 14.0 if SHOT in (7, 8, 9, 11, 12, 13, 14, 15) else 22.0)

    def update(f):
        t = f / 24.0; u = f / max(1, NF - 1)
        tilt = math.radians(5) * math.sin(t * 1.1 + 0.4)
        SHIP.rotation_euler = (tilt, math.radians(-4), 0)
        oc.time = 3.0 + t * 1.2
        rain_step(rn, t)
        bolt.data.energy = 25.0 if (f % 37) in (3, 4, 7) else 0.0
        hero.frame(two(f), tuple(SHIP.matrix_world @ HP), cam); kid.frame(two(f), tuple(SHIP.matrix_world @ KP), cam)
        crash = 0.0
        if SHOT == 17:
            WV["yc"] = lerp(12.0, 3.0, ease(u)); WV["ext"] = lerp(1.0, 1.35, ease(u))
            me = wave.data
            for j in range(60):
                for i in range(120):
                    me.vertices[j * 120 + i].co = wfn(i / 119, j / 59)
            me.update()
            crash = clamp((u - 0.7) / 0.3)
            aim(cam, (-2.6, -3.4 + 0.3 * u, 0.9), (1.0, 6.0, 4.0 + 1.0 * u), 14, roll=tilt * 0.5)
        elif SHOT == 18:
            crash = 1.0 - u
            aim(cam, (-0.4 + 0.03 * math.sin(f * 2.1) * crash, -1.6, 1.25), (0.45, 1.5, 1.0), 20, roll=tilt * 0.6)
        else:
            ang = math.radians(-16 + 22 * ease(u))
            searchl.rotation_euler = (math.radians(92), 0, ang + math.pi)
            aim(cam, (-1.6, -1.9 + 0.2 * u, 1.4), (5.0, 30.0, 2.5), 20, roll=tilt * 0.4)
        cpos = Vector(cam.location)
        for o, _p, _h in rn:                                # a drop at the lens reads as a pole (shot 19 v2)
            o.hide_render = (Vector(o.location) - cpos).length < 2.2 or o.location.y < cpos.y + 1.0
        for d, a, b, c, e in spray:                         # green water + spray over the rail
            if crash <= 0:
                d.hide_render = True; continue
            tt = (t * (1.2 + e) + a) % 0.7
            d.location = (lerp(-3, 4, b), max(0.3, 2.2 - (2.0 + 1.5 * c) * tt), 1.2 + (3 + 3 * e) * tt * crash - 4.9 * tt * tt)
            d.scale = (0.6, 0.6, 2.4)                       # streaks, not balls
            d.hide_render = d.location.z < 0 or (d.location - cpos).length < 1.6
    run_frames(update)

# ================================================================ DAWN RESCUE BOAT: shots 21, 22, 23
elif SHOT in (21, 22, 23):
    sky_dawn(0.5, 3.0)
    BOAT = empty("BOAT")
    M_NONSLIP = mat_noise_col("nonslip", (0.2, 0.25, 0.3), (0.13, 0.16, 0.2), 90, 0.75, bump=0.4)
    M_FIBRE = pbr("fibreglass", (0.78, 0.8, 0.78), 0.3, coat=0.5)
    M_SEAT = pbr("seat", (0.12, 0.33, 0.42), 0.45, coat=0.3)
    M_RUBBER = pbr("fender", (0.06, 0.06, 0.07), 0.7)
    M_ROPE = mat_noise_col("rope", (0.75, 0.66, 0.48), (0.55, 0.47, 0.32), 120, 0.9, bump=0.5)
    M_WARMWIN = pbr("warmwin", (0.1, 0.08, 0.05), 0.1, emit=(1.0, 0.72, 0.4), estr=5.0)
    box("bdeck", (3.2, 7, 0.08), (0, 0, -0.04), M_NONSLIP, BOAT)
    for sx in (-1, 1):
        box("gunwale", (0.15, 7, 0.9), (sx * 1.6, 0, 0.45), M_ORANGE, BOAT)
        box("fender", (0.24, 7, 0.14), (sx * 1.62, 0, 0.92), M_RUBBER, BOAT)
        box("bench", (0.5, 6, 0.45), (sx * 1.2, 0, 0.22), M_SEAT, BOAT)
        for k in range(7):                                 # grab-rope loops along the side
            cyl("grab", 0.012, 0.9, (sx * 1.69, -3 + k, 0.7), M_ROPE, rot=(math.pi / 2, 0, 0), parent=BOAT, verts=8)
    box("bow", (3.2, 0.15, 1.2), (0, 3.5, 0.6), M_ORANGE, BOAT)
    # wheelhouse at the bow: lit from inside, a mast with a working light, a radar dome
    box("wh", (2.3, 1.3, 1.6), (0, 2.75, 0.8), M_FIBRE, BOAT)
    box("wh_roof", (2.5, 1.5, 0.1), (0, 2.75, 1.65), M_ORANGE, BOAT)
    for x in (-0.65, 0.0, 0.65):
        box("wh_win", (0.5, 0.03, 0.42), (x, 2.09, 1.15), M_WARMWIN, BOAT)
    box("wh_door", (0.55, 0.03, 1.2), (0.0, 2.09, 0.6), pbr("whdoor", (0.6, 0.62, 0.6), 0.4), BOAT)
    light("POINT", (0, 2.75, 1.2), 40, (1.0, 0.7, 0.4), size=0.3, parent=BOAT)
    cyl("mast", 0.04, 1.6, (0.7, 2.75, 2.45), M_STEELP, parent=BOAT)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.2, location=(-0.6, 2.75, 1.85)); rd = bpy.context.object
    rd.data.materials.append(M_FIBRE); rd.parent = BOAT
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.06, location=(0.7, 2.75, 3.3)); bcn = bpy.context.object
    bcn.data.materials.append(pbr("beacon", (1, 0.6, 0.2), 0.3, emit=(1.0, 0.55, 0.15), estr=40)); bcn.parent = BOAT
    for x in (-0.85, 0.85):                                # life rings on the wheelhouse back
        bpy.ops.mesh.primitive_torus_add(major_radius=0.22, minor_radius=0.055, location=(x, 2.07, 1.0), rotation=(math.pi / 2, 0, 0))
        rg = bpy.context.object; rg.data.materials.append(M_ORANGE); rg.parent = BOAT
    bpy.ops.mesh.primitive_torus_add(major_radius=0.2, minor_radius=0.05, location=(-0.3, 1.6, 0.05)); coil = bpy.context.object
    coil.data.materials.append(M_ROPE); coil.parent = BOAT
    box("firstaid", (0.35, 0.25, 0.25), (0.35, 1.7, 0.12), pbr("aidbox", (0.92, 0.92, 0.9), 0.4), BOAT)
    box("aidcross_h", (0.2, 0.005, 0.06), (0.35, 1.574, 0.14), M_REDINK, BOAT); box("aidcross_v", (0.06, 0.005, 0.2), (0.35, 1.574, 0.14), M_REDINK, BOAT)
    LAMP = empty("LAMP", (0.0, 1.2, 1.9), parent=BOAT)     # a storm lantern swinging over the survivors
    cyl("lamp_cord", 0.006, 0.4, (0, 0, -0.2), M_INK, parent=LAMP)
    cyl("lamp", 0.07, 0.16, (0, 0, -0.48), M_SHADE, parent=LAMP, verts=12)
    light("POINT", (0, 0, -0.5), 35, (1.0, 0.65, 0.35), size=0.08, parent=LAMP)
    for k in range(5):                                     # other survivors' blankets + foil heaped on the benches
        box("heap", (0.5, 0.7, 0.35), (1.2 * (-1 if k % 2 else 1), -2.5 + k * 1.2, 0.55), [M_BLANKET, M_FOIL][k % 2], BOAT)
    box("ring", (0.6, 0.6, 0.1), (-1.5, 1.8, 0.95), M_ORANGE, BOAT, rot=(math.pi / 2, 0, math.pi / 2))
    # depth: other lifeboats on the water, a rescue ship, the listing liner with its lights still on
    for x, y in ((-9, 26), (11, 38), (-20, 60), (24, 75)):
        box("lb_far", (3.2, 1.3, 0.9), (x, y, -0.3), M_ORANGE, rot=(0, 0, math.radians(20 * (1 if x > 0 else -1))))
        box("lb_far_top", (2.6, 1.1, 0.3), (x, y, 0.3), M_FIBRE)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.12, location=(x, y, 0.8)); lt = bpy.context.object
        lt.data.materials.append(pbr("lbl", (1, 1, 1), 0.3, emit=(1, 0.85, 0.6), estr=30))
    box("rescue_far", (30, 6, 6), (40, 110, 0.5), pbr("rhull", (0.75, 0.22, 0.06), 0.5))
    box("rescue_far_top", (14, 5, 5), (36, 110, 5.5), M_PAINT)
    for k in range(8):
        box("rfw", (1.0, 0.05, 0.6), (31 + k * 1.6, 107.4, 5.5), M_WARMWIN)
    sea, oc = ocean(-0.6, size=200, scale=0.6, chop=0.5, res=9, spatial=40, mat=pbr("dawnsea", (0.05, 0.1, 0.14), 0.08))
    sun = light("SUN", (0, 0, 10), 2.5, (1.0, 0.6, 0.4), size=3, rot=(math.radians(85), 0, math.radians(70)))
    light("AREA", (0, -3, 3), 150, (0.6, 0.75, 1.0), size=4, rot=(math.radians(40), 0, 0))
    LINER = empty("LINER", (-34, 120, 0.0), (0, math.radians(-12), math.radians(8)))   # the liner, listing, far away
    box("ship_far", (52, 7, 7), (0, 0, 0.5), pbr("far", (0.14, 0.14, 0.16), 0.6), LINER)
    box("ship_far_top", (34, 6, 5), (2, 0, 6.5), pbr("far2", (0.2, 0.2, 0.22), 0.6), LINER)
    for k in range(22):
        if k % 5 != 2:                                    # most of the lights still burning
            box("far_win", (1.1, 0.05, 0.5), (-22 + k * 2, -3.55, 2.2 + 3.0 * (k % 2)), M_WARMWIN, LINER)
    light("AREA", (0, 4.5, 2.6), 160, (1.0, 0.7, 0.45), size=3, rot=(math.radians(-70), 0, 0))   # warm rim from the bow
    mum = Card(f"e{SHOT}_mum", 1.75, lit=0.42)
    kid = Card(f"e{SHOT}_kid" if SHOT != 22 else "e21_kid", 1.75, lit=0.42)
    hero = Card(f"e{SHOT}_hero", 1.75, lit=0.42)
    foil_h = box("hero_foil", (0.6, 0.35, 0.55), (0, 0, 0), M_FOIL)
    if SHOT == 22:
        MAP = esc_map(None, (0, 0, 0), (0, 0, 0), 0.26, wet=1.0)
    cams = {21: ((-0.1, -3.9, 1.45), (-0.1, 0.6, 0.95), 18), 22: ((-0.5, -3.5, 1.4), (-0.3, 0.5, 1.0), 18), 23: ((0.2, -3.0, 1.3), (0.2, 0.6, 1.0), 22)}
    cam = camera(*cams[SHOT])
    cam_fill(cam, 14.0 if SHOT in (7, 8, 9, 11, 12, 13, 14, 15) else 22.0)

    def update(f):
        t = f / 24.0; u = f / max(1, NF - 1)
        BOAT.location.z = 0.06 * math.sin(t * 1.3); BOAT.rotation_euler = (0.02 * math.sin(t * 1.1), 0.03 * math.sin(t * 0.9 + 1), 0)
        bpy.context.view_layer.update()
        oc.time = 10 + t
        W_ = BOAT.matrix_world
        mum.frame(two(f), tuple(W_ @ Vector((1.05, 0.85, 0.0))), cam)
        kid.frame(two(f) if SHOT != 22 else min(two(f), 99), tuple(W_ @ Vector((0.4, 0.35, 0.0))), cam)
        LAMP.rotation_euler = (0.18 * math.sin(t * 1.6), 0.12 * math.sin(t * 1.1 + 0.5), 0)
        bcn.hide_render = (f // 12) % 2 == 1
        hero.frame(two(f), tuple(W_ @ Vector((-1.1, 0.5, 0.45))), cam)
        foil_h.location = W_ @ Vector((-1.15, 0.62, 0.95)); foil_h.rotation_euler = BOAT.rotation_euler
        if SHOT == 22:
            MAP.location = W_ @ Vector((-0.6, 0.3, 1.0 + 0.08 * ease(clamp(f / 16)))); MAP.rotation_euler = (math.radians(-8), 0, math.radians(-30))
        c = cams[SHOT]
        aim(cam, Vector(c[0]) + Vector((0, 0.15 * u, 0)), c[1], c[2] + (4 * u if SHOT == 23 else 0))
    run_frames(update)
