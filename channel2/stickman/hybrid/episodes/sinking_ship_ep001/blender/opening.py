# Sinking Ship ep001, opening interiors (director pack shots 1, 3, 4), Blender Cycles. Flat 2D stickman cards
# (cards.mjs PNG frames) inside lit 3D sets. Every frame: python updates the animated state, then renders a still.
#   blender -b -P opening.py -- --shot 1|3|4 --a FIRST --b LAST --cards DIR --out DIR [--res 1.0 --samples 96]
# Shot 1  porthole OTS: frame 0 already reads "underwater"; hero bolts to the glass; push-in then a tiny pull-back.
# Shot 3  cabin wide, the room heeled 12 deg (water stays level and pools on the low side, the pendant hangs true
#         and swings); the hero springs off the bed into the water: splash drops + ring ripple.
# Shot 4  floor-level macro at the door: a sheet of water creeps under the door and spreads around the shoes.
import bpy, bmesh, math, os, random, sys
from mathutils import Vector, Euler, Matrix

A = {"shot": "1", "a": "1", "b": "1", "cards": "cards", "out": "out", "res": "1.0", "samples": "96"}
av = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
for i in range(0, len(av) - 1, 2):
    A[av[i].lstrip("-")] = av[i + 1]
SHOT, FA, FB = int(A["shot"]), int(A["a"]), int(A["b"])
os.makedirs(A["out"], exist_ok=True)
R = random.Random(11)
LIST = math.radians(12)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(A["samples"])
sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transmission_bounces = 4; sc.cycles.transparent_max_bounces = 8
sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.03; sc.render.use_persistent_data = True  # render-time fix 2026-12-20
sc.cycles.volume_bounces = 1; sc.cycles.volume_step_rate = 2.0
sc.render.resolution_x = 1080; sc.render.resolution_y = 1920; sc.render.resolution_percentage = int(float(A["res"]) * 100)
sc.render.fps = 24; sc.render.film_transparent = False
try:
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    sc.view_settings.view_transform = "Filmic"
sc.render.image_settings.file_format = "PNG"


# ---------------------------------------------------------------- helpers
def pbr(name, base, rough=0.5, metal=0.0, emit=None, estr=0.0, trans=0.0, ior=1.45, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal; b.inputs["IOR"].default_value = ior
    b.inputs["Transmission Weight"].default_value = trans; b.inputs["Coat Weight"].default_value = coat
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = estr
    return m


def nodes(m):
    return m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes["Principled BSDF"]


def box(name, size, loc, mat, parent=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.object; o.name = name
    o.scale = size; o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def cyl(name, r, d, loc, mat, rot=(0, 0, 0), parent=None, verts=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=d, location=loc, rotation=rot); o = bpy.context.object
    o.name = name; o.data.materials.append(mat); bpy.ops.object.shade_smooth()
    if parent:
        o.parent = parent
    return o


def light(kind, loc, energy, color, size=0.1, rot=(0, 0, 0), parent=None):
    bpy.ops.object.light_add(type=kind, location=loc, rotation=rot); l = bpy.context.object
    l.data.energy = energy; l.data.color = color
    if kind == "AREA":
        l.data.size = size
    else:
        l.data.shadow_soft_size = size
    if parent:
        l.parent = parent
    return l


def wall_mat():
    """cream painted panels with thin grooves (cabin wall)"""
    m = pbr("wall", (0.78, 0.72, 0.62), 0.55); N, L, b = nodes(m)
    tc = N.new("ShaderNodeTexCoord"); wv = N.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 1.6
    wv.wave_profile = "SAW"; wv.inputs["Distortion"].default_value = 0; L.new(tc.outputs["Object"], wv.inputs["Vector"])
    cr = N.new("ShaderNodeMapRange"); cr.inputs["From Min"].default_value = 0.0; cr.inputs["From Max"].default_value = 0.03
    L.new(wv.outputs["Fac"], cr.inputs["Value"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.3; L.new(cr.outputs["Result"], bp.inputs["Height"])
    L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def carpet_mat():
    """navy-teal cabin carpet: small woven pattern + fibre bump"""
    m = pbr("carpet", (0.05, 0.12, 0.16), 0.95); N, L, b = nodes(m)
    tc = N.new("ShaderNodeTexCoord"); ck = N.new("ShaderNodeTexChecker"); ck.inputs["Scale"].default_value = 150
    ck.inputs["Color1"].default_value = (0.045, 0.11, 0.15, 1); ck.inputs["Color2"].default_value = (0.06, 0.14, 0.18, 1)
    L.new(tc.outputs["Object"], ck.inputs["Vector"]); L.new(ck.outputs["Color"], b.inputs["Base Color"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 400; L.new(tc.outputs["Object"], nz.inputs["Vector"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.4; L.new(nz.outputs["Fac"], bp.inputs["Height"])
    L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def water_mat(name="water", tint=(0.55, 0.78, 0.78), ripple=60.0, strength=0.25):
    """clear sea water on a surface: refraction + tinted transmission + animated ripple bump (W = time)"""
    m = pbr(name, tint, 0.03, trans=1.0, ior=1.33); N, L, b = nodes(m)
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.noise_dimensions = "4D"
    nz.inputs["Scale"].default_value = ripple; nz.inputs["Detail"].default_value = 4; nz.name = "ripple"
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = strength; bp.inputs["Distance"].default_value = 0.01
    L.new(nz.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def set_time(m, t):
    m.node_tree.nodes["ripple"].inputs["W"].default_value = t


class Card:
    """a stickman card: billboards (yaw) toward the camera, PNG frame per scene frame, feet at its origin"""
    def __init__(self, name, h, px=1, lit=0.3):
        self.dir = os.path.join(A["cards"], name); self.h = h
        hh = h * 1152 / 860; ww = hh * 768 / 1152
        bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = "card_" + name
        o.scale = (ww, hh, 1); o.rotation_euler = (math.pi / 2, 0, 0)   # plane is in local xy: height on y
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        for v in o.data.vertices:                       # origin at the feet (52 px above the canvas bottom)
            v.co.z += hh / 2 - hh * 52 / 1152
        self.o = o
        m = bpy.data.materials.new("card_" + name); m.use_nodes = True; m.blend_method = "HASHED"
        N, L = m.node_tree.nodes, m.node_tree.links; N.clear()
        out = N.new("ShaderNodeOutputMaterial"); tex = N.new("ShaderNodeTexImage"); tex.interpolation = "Cubic"
        self.img = bpy.data.images.load(os.path.join(self.dir, "0001.png")); tex.image = self.img
        em = N.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 1.0 - lit
        df = N.new("ShaderNodeBsdfDiffuse"); add = N.new("ShaderNodeAddShader"); tr = N.new("ShaderNodeBsdfTransparent")
        mx = N.new("ShaderNodeMixShader")
        L.new(tex.outputs["Color"], em.inputs["Color"]); L.new(tex.outputs["Color"], df.inputs["Color"])
        dm = N.new("ShaderNodeMixShader"); dm.inputs["Fac"].default_value = lit
        L.new(em.outputs["Emission"], add.inputs[0]); L.new(df.outputs["BSDF"], dm.inputs[2])
        L.new(dm.outputs["Shader"], add.inputs[1])
        L.new(tex.outputs["Alpha"], mx.inputs["Fac"]); L.new(tr.outputs["BSDF"], mx.inputs[1]); L.new(add.outputs["Shader"], mx.inputs[2])
        L.new(mx.outputs["Shader"], out.inputs["Surface"]); o.data.materials.append(m)
        o.visible_glossy = True; o.visible_shadow = True

    def frame(self, f, loc, cam, roll=0.0):
        p = os.path.join(self.dir, f"{f + 1:04d}.png")
        if os.path.exists(p):
            self.img.filepath = p; self.img.reload()
        self.o.location = loc
        d = Vector(cam.location) - Vector(loc)
        self.o.rotation_euler = (roll, 0, math.atan2(d.y, d.x) + math.pi / 2)   # front (-y) toward the camera


def camera(loc, look, lens, roll=0.0):
    cd = bpy.data.cameras.new("cam"); c = bpy.data.objects.new("cam", cd); sc.collection.objects.link(c); sc.camera = c
    cd.sensor_fit = "VERTICAL"; cd.sensor_height = 24; cd.clip_start = 0.01; cd.clip_end = 200
    aim(c, loc, look, lens, roll); return c


def aim(c, loc, look, lens, roll=0.0):
    c.location = loc; c.data.lens = lens
    q = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y"); c.rotation_euler = q.to_euler()
    bpy.context.view_layer.update(); c.matrix_world = c.matrix_world @ Matrix.Rotation(roll, 4, "Z")


def world(col, strength):
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (*col, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = strength


ease = lambda u: u * u * (3 - 2 * u)
clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))
lerp = lambda a, b, u: a + (b - a) * u
M_WALL, M_CARPET = wall_mat(), carpet_mat()
M_STEEL = pbr("steel", (0.72, 0.72, 0.7), 0.22, metal=1.0)
M_BRASS = pbr("brass", (0.8, 0.58, 0.3), 0.25, metal=1.0)
M_GLASS = pbr("glass", (0.9, 0.97, 1.0), 0.02, trans=1.0, ior=1.5)
M_WOOD = pbr("wood", (0.34, 0.2, 0.11), 0.4, coat=0.4)
M_LINEN = pbr("linen", (0.86, 0.86, 0.84), 0.8)
M_PILLOW = pbr("pillow", (0.92, 0.92, 0.9), 0.85)
M_THROW = pbr("throw", (0.55, 0.12, 0.1), 0.85)
M_SHADE = pbr("lampshade", (0.95, 0.85, 0.65), 0.6, emit=(1.0, 0.62, 0.3), estr=6.0)
M_SHADE_DIM = pbr("lampshade_dim", (0.95, 0.85, 0.65), 0.6, emit=(1.0, 0.62, 0.3), estr=1.6)


def underwater_box(loc, size, density=0.55):
    """the sea outside a porthole: murky cyan volume with light from above (god rays) and drifting debris"""
    m = bpy.data.materials.new("sea_volume"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear()
    out = N.new("ShaderNodeOutputMaterial"); pv = N.new("ShaderNodeVolumePrincipled")
    pv.inputs["Color"].default_value = (0.18, 0.62, 0.66, 1); pv.inputs["Density"].default_value = density
    pv.inputs["Absorption Color"].default_value = (0.05, 0.4, 0.42, 1)
    pv.inputs["Emission Color"].default_value = (0.1, 0.55, 0.6, 1); pv.inputs["Emission Strength"].default_value = 0.08
    L.new(pv.outputs["Volume"], out.inputs["Volume"])
    o = box("sea_outside", size, loc, m); o.visible_shadow = False
    return o


def bubbles(n, region, mat):
    out = []
    for i in range(n):
        r = 0.003 + R.random() ** 2 * 0.012
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=12, ring_count=8); b = bpy.context.object
        b.data.materials.append(mat); bpy.ops.object.shade_smooth()
        x0 = lambda: lerp(region[0][0], region[0][1], R.random())
        out.append((b, x0(), lerp(region[1][0], region[1][1], R.random()), R.random() * 3, 0.25 + R.random() * 0.35, R.random() * 6.28))
    return out


M_BUBBLE = pbr("bubble", (1, 1, 1), 0.0, trans=1.0, ior=1.0 / 1.33)
M_DEBRIS = pbr("debris", (0.08, 0.1, 0.08), 0.8)


# ================================================================ SHOT 1: porthole, over the shoulder
if SHOT == 1:
    world((0.01, 0.012, 0.014), 1.0)
    # cabin wall (normal -y) with a porthole hole
    wall = box("wall", (3.0, 0.08, 2.6), (0, 0.04, 1.3), M_WALL)
    PX, PZ = 0.3, 1.6                                    # porthole centre (right of frame centre, near eye height)
    hole = cyl("hole", 0.235, 0.4, (PX, 0.04, PZ), M_WALL, rot=(math.pi / 2, 0, 0))
    bo = wall.modifiers.new("hole", "BOOLEAN"); bo.object = hole; bo.operation = "DIFFERENCE"; hole.hide_render = True; hole.hide_viewport = True
    bpy.ops.mesh.primitive_torus_add(major_radius=0.25, minor_radius=0.035, location=(PX, -0.01, PZ), rotation=(math.pi / 2, 0, 0))
    ring = bpy.context.object; ring.data.materials.append(M_BRASS); bpy.ops.object.shade_smooth()
    for k in range(8):                                    # bolts round the ring
        a = k * math.pi / 4
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.012, location=(PX + 0.25 * math.cos(a), -0.045, PZ + 0.25 * math.sin(a)))
        bpy.context.object.data.materials.append(M_BRASS); bpy.ops.object.shade_smooth()
    glass = cyl("glass", 0.235, 0.015, (PX, 0.02, PZ), M_GLASS, rot=(math.pi / 2, 0, 0))
    # condensation / water film running down the outside of the glass: streaky bump on the glass
    N, L, b = nodes(M_GLASS); tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (30, 30, 4)
    L.new(tc.outputs["Object"], mp.inputs["Vector"]); nz = N.new("ShaderNodeTexNoise"); nz.noise_dimensions = "4D"; nz.name = "ripple"
    L.new(mp.outputs["Vector"], nz.inputs["Vector"]); bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.04
    L.new(nz.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    underwater_box((PX, 2.6, PZ), (6, 5, 6), density=0.9)
    sun_dn = light("SPOT", (0.3, 2.0, 4.4), 900, (0.6, 0.95, 1.0), size=0.6, rot=(math.radians(-8), 0, 0))
    sun_dn.data.spot_size = math.radians(40)
    bub = bubbles(70, ((PX - 0.3, PX + 0.3), (0.06, 0.5)), M_BUBBLE)
    for b_ in bub:
        b_[0].scale = (2.2, 2.2, 2.2)
    debris = []
    for i in range(6):
        bpy.ops.mesh.primitive_ico_sphere_add(radius=0.02 + R.random() * 0.03, subdivisions=1); d = bpy.context.object
        d.scale = (1, 0.3, 0.6); d.data.materials.append(M_DEBRIS); debris.append((d, R.random(), 0.3 + R.random() * 0.9))
    # warm cabin light: bedside lamp off frame left + cool spill through the glass
    light("POINT", (-1.0, -0.9, 1.1), 40, (1.0, 0.62, 0.32), size=0.15)
    light("AREA", (-0.6, -1.6, 2.4), 25, (1.0, 0.75, 0.5), size=1.0, rot=(math.radians(40), 0, math.radians(-20)))
    light("AREA", (PX, -0.08, PZ), 6, (0.35, 0.85, 0.95), size=0.45, rot=(math.radians(-90), 0, 0))   # cyan spill off the glass into the cabin
    box("floor1", (3.0, 4.0, 0.04), (0, -2.0, -0.02), M_CARPET)
    box("dado", (3.0, 0.03, 0.06), (0, -0.015, 0.95), M_WOOD)                 # wood dado rail
    box("dado2", (3.0, 0.02, 0.03), (0, -0.01, 2.05), M_WOOD)
    cyl("sconce", 0.07, 0.16, (-0.85, -0.06, 1.95), M_SHADE)                   # warm wall sconce, frame left
    light("POINT", (-0.85, -0.14, 1.95), 18, (1.0, 0.6, 0.3), size=0.05)
    hero = Card("s1_hero", 1.75, lit=0.2)
    cam = camera((0.0, -3.25, 1.35), (0.0, 0.0, 1.45), 35)
    def update(f):
        u = f / 47.0
        bolt = ease(clamp(f / 11.0))                        # the bolt toward the glass (frames 0-11)
        hx, hy = lerp(-1.0, -0.36, bolt), lerp(-0.45, -0.25, bolt)      # bolts in from frame left to the glass
        hero.frame(f, (hx, hy, 0.0), cam)
        push = ease(clamp(f / 30.0)); back = ease(clamp((f - 30) / 17.0))
        aim(cam, (0.0, -3.25 + 0.15 * push - 0.05 * back, 1.36), (0.0, 0.0, 1.47), lerp(35, 41, push) - 1.2 * back)
        t = f / 24.0
        for b_, x0, z0, ph, sp, wob in bub:                 # bubbles rise and wobble past the glass, outside
            z = 1.05 + ((z0 + t * sp * 1.6) % 1.0) * 0.95
            b_.location = (x0 + 0.02 * math.sin(t * 6 + wob), 0.12 + (wob % 1) * 0.3, z)
        for d, ph, sp in debris:                            # dark flotsam drifting through the murk
            d.location = (lerp(-1.2, 1.2, (ph + t * 0.25 * sp) % 1.0), 0.6 + ph * 1.6, 1.2 + 0.5 * math.sin(ph * 9 + t))
            d.rotation_euler = (t * sp, t * 0.7, ph * 5)
        set_time(M_GLASS, t * 0.6)

# ================================================================ SHOT 3: the heeled cabin, leap into the water
elif SHOT == 3:
    world((0.01, 0.012, 0.014), 1.0)
    ROOM = bpy.data.objects.new("ROOM", None); sc.collection.objects.link(ROOM)
    W_, D_, H_ = 3.4, 3.0, 2.45                           # x: depth away from the camera, y: width, z: height
    box("floor", (W_, D_, 0.04), (W_ / 2, 0, -0.02), M_CARPET, ROOM)
    box("ceiling", (W_, D_, 0.04), (W_ / 2, 0, H_ + 0.02), pbr("ceil", (0.85, 0.82, 0.76), 0.7), ROOM)
    box("back", (0.06, D_, H_), (W_ + 0.03, 0, H_ / 2), M_WALL, ROOM)
    box("left", (W_, 0.06, H_), (W_ / 2, -D_ / 2 - 0.03, H_ / 2), M_WALL, ROOM)
    right = box("right", (W_, 0.06, H_), (W_ / 2, D_ / 2 + 0.03, H_ / 2), M_WALL, ROOM)
    box("skirt_r", (W_, 0.02, 0.1), (W_ / 2, D_ / 2 - 0.01, 0.05), M_WOOD, ROOM)
    box("skirt_b", (0.02, D_, 0.1), (W_ - 0.01, 0, 0.05), M_WOOD, ROOM)
    # porthole in the right (outer hull) wall: underwater cyan
    ph = cyl("ph_glass", 0.2, 0.03, (2.2, D_ / 2 + 0.0, 1.45), pbr("ph_lit", (0.1, 0.5, 0.55), 0.1, emit=(0.25, 0.85, 0.9), estr=3.0), rot=(math.pi / 2, 0, 0), parent=ROOM)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.22, minor_radius=0.03, location=(2.2, D_ / 2 - 0.02, 1.45), rotation=(math.pi / 2, 0, 0))
    r_ = bpy.context.object; r_.data.materials.append(M_BRASS); r_.parent = ROOM; bpy.ops.object.shade_smooth()
    light("SPOT", (2.2, D_ / 2 - 0.05, 1.45), 30, (0.4, 0.9, 1.0), size=0.2, rot=(math.radians(90), 0, 0), parent=ROOM).data.spot_size = math.radians(80)
    # bed against the back wall, left half
    bx, by = W_ - 1.05, -0.55
    box("bed_base", (2.0, 1.5, 0.32), (bx, by, 0.16), M_WOOD, ROOM)
    box("mattress", (1.96, 1.46, 0.22), (bx, by, 0.43), M_LINEN, ROOM)
    box("duvet", (1.4, 1.5, 0.08), (bx - 0.3, by, 0.58), M_LINEN, ROOM, rot=(0, math.radians(3), 0))
    box("throw", (0.5, 1.52, 0.05), (bx - 0.6, by, 0.6), M_THROW, ROOM)
    for py in (-0.35, 0.35):
        box("pillow", (0.4, 0.6, 0.14), (W_ - 0.25, by + py * 1.0, 0.62), M_PILLOW, ROOM, rot=(0, math.radians(-20), 0))
    box("headboard", (0.08, 1.6, 0.9), (W_ - 0.06, by, 0.9), M_WOOD, ROOM)
    box("nightstand", (0.45, 0.45, 0.5), (W_ - 0.3, by - 1.05, 0.25), M_WOOD, ROOM)
    lamp_l = cyl("table_lamp", 0.1, 0.22, (W_ - 0.3, by - 1.05, 0.72), M_SHADE, parent=ROOM)
    light("POINT", (W_ - 0.3, by - 1.05, 0.75), 35, (1.0, 0.6, 0.3), size=0.08, parent=ROOM)
    # suitcase + shoes on the floor (things the water will lift later)
    box("suitcase", (0.7, 0.25, 0.45), (1.3, 0.95, 0.225), pbr("case", (0.45, 0.08, 0.06), 0.4, coat=0.5), ROOM, rot=(0, 0, math.radians(15)))
    # the pendant lamp: hangs from the ceiling, swings in WORLD space (true vertical) while the room heels
    PIV = bpy.data.objects.new("PIV", None); sc.collection.objects.link(PIV); PIV.parent = ROOM; PIV.location = (2.5, 0.85, H_)
    PEND = bpy.data.objects.new("PEND", None); sc.collection.objects.link(PEND)
    cyl("cord", 0.006, 0.5, (0, 0, -0.25), pbr("cord", (0.05, 0.05, 0.05), 0.5), parent=PEND)
    cyl("shade", 0.14, 0.16, (0, 0, -0.56), M_SHADE_DIM, parent=PEND)
    light("POINT", (0, 0, -0.62), 90, (1.0, 0.6, 0.3), size=0.06, parent=PEND)
    light("AREA", (1.2, -0.6, H_ - 0.05), 60, (1.0, 0.72, 0.5), size=1.2, rot=(0, 0, 0), parent=ROOM)   # warm ceiling panel (fill)
    ROOM.rotation_euler = (LIST, 0, 0)                     # heel: the outer (right, +y) wall goes down
    bpy.context.view_layer.update()
    # level water: one world-horizontal plane; the heeled floor dips below it on the right
    wm = water_mat(tint=(0.6, 0.85, 0.85), ripple=8.0, strength=0.6)
    N, L, _ = nodes(wm); va = N.new("ShaderNodeVolumeAbsorption"); va.inputs["Color"].default_value = (0.2, 0.62, 0.62, 1)
    va.inputs["Density"].default_value = 6.0; L.new(va.outputs["Volume"], N["Material Output"].inputs["Volume"])
    floor_mid = ROOM.matrix_world @ Vector((1.7, 0.0, 0.0)); WZ = floor_mid.z + 0.03
    bpy.ops.mesh.primitive_cube_add(size=1, location=(1.7, 0, WZ - 0.4)); WATER = bpy.context.object   # a solid body of water
    WATER.scale = (12, 12, 0.8); WATER.data.materials.append(wm); WATER.location.z = WZ - 0.4
    drops = bubbles(70, ((0, 0), (0, 0)), wm)               # splash droplets (water spheres), placed on landing
    hero = Card("s3_hero", 1.75, lit=0.2)
    cam = camera((0.2, -1.15, 1.1), (2.4, 0.75, 0.78), 17)
    LAND = 26                                              # the landing frame (feet hit the water)
    seat = ROOM.matrix_world @ Vector((bx - 0.6, by + 0.62, 0.2))     # feet dangle off the high mattress edge
    spot = ROOM.matrix_world @ Vector((1.4, 0.55, 0.0))
    def update(f):
        t = f / 24.0
        sw = math.radians(16) * math.sin(t * 2.4 + 0.6) * (0.75 + 0.25 * math.cos(t * 0.9))
        PEND.matrix_world = Matrix.Translation(PIV.matrix_world.translation) @ Matrix.Rotation(sw, 4, "Y")
        u = clamp((f - 8) / (LAND - 8))                    # leap 8 -> LAND
        if f < 8:
            p = seat
        else:
            p = seat.lerp(spot, ease(u)); p = Vector((p.x, p.y, p.z + 0.22 * math.sin(math.pi * u)))
        if f >= LAND:
            p = spot.copy()                                # feet on the (submerged) floor, shin-deep
        hero.frame(f, tuple(p), cam)
        set_time(wm, t * 0.8)
        k = f - LAND
        for i, (d, x0, z0, ph0, sp, wob) in enumerate(drops):
            if k < 0 or k > 16:
                d.hide_render = True; continue
            d.hide_render = False; ang = wob; v = 1.2 + sp * 2.5; tt = k / 24.0
            d.location = (spot.x + math.cos(ang) * v * 0.35 * tt, spot.y + math.sin(ang) * v * 0.35 * tt,
                          WZ + v * 1.1 * tt - 4.9 * tt * tt)
            if d.location.z < WZ:
                d.hide_render = True
        aim(cam, (lerp(0.2, 0.36, ease(t / 2.2)), -1.15, 1.1), (2.4, 0.75, 0.78), 17)   # slow creep in

# ================================================================ SHOT 4: under the door, floor level
elif SHOT == 4:
    world((0.01, 0.012, 0.014), 1.0)
    ROOM = bpy.data.objects.new("ROOM", None); sc.collection.objects.link(ROOM)
    box("floor", (3, 3, 0.04), (0, 0, -0.02), M_CARPET, ROOM)
    box("wall_l", (0.08, 1.0, 2.2), (0.6, -0.9, 1.1), M_WALL, ROOM); box("wall_r", (0.08, 1.0, 2.2), (0.6, 0.9, 1.1), M_WALL, ROOM)
    door = box("door", (0.05, 0.82, 2.05), (0.6, 0, 1.045), pbr("door", (0.84, 0.8, 0.72), 0.45, coat=0.3), ROOM)
    box("kick", (0.055, 0.82, 0.18), (0.6, 0, 0.11), M_STEEL, ROOM)
    box("frame_l", (0.09, 0.05, 2.1), (0.6, -0.435, 1.05), M_WOOD, ROOM); box("frame_r", (0.09, 0.05, 2.1), (0.6, 0.435, 1.05), M_WOOD, ROOM)
    box("corr_floor", (3, 3, 0.04), (2.1, 0, -0.02), pbr("corr", (0.25, 0.06, 0.05), 0.9), ROOM)
    # the corridor beyond: cold light + a red emergency glow leaking under the 2.5 cm gap
    light("AREA", (1.2, 0, 0.3), 120, (0.7, 0.85, 1.0), size=1.2, rot=(0, math.radians(-90), 0), parent=ROOM)
    gap = box("gap_glow", (0.01, 0.8, 0.022), (0.64, 0, 0.011), pbr("gapglow", (0, 0, 0), 1, emit=(1.0, 0.35, 0.3), estr=40.0), ROOM)
    light("POINT", (-0.2, -0.5, 1.2), 25, (1.0, 0.65, 0.35), size=0.3, parent=ROOM)          # cabin lamp on the door
    light("POINT", (1.5, 0.3, 0.6), 30, (1.0, 0.15, 0.08), size=0.2, parent=ROOM)
    light("POINT", (-0.9, -0.7, 0.9), 18, (1.0, 0.6, 0.3), size=0.3, parent=ROOM)          # warm cabin lamp behind
    ROOM.rotation_euler = (LIST * 0.6, 0, 0)
    # the water sheet: a grid whose heights are rebuilt every frame (front creeping from the door gap)
    NX, NY = 240, 200; X0, X1, Y0, Y1 = -1.3, 0.66, -0.7, 0.7
    me = bpy.data.meshes.new("sheet"); bm = bmesh.new(); vs = []
    for j in range(NY):
        row = [bm.verts.new((lerp(X0, X1, i / (NX - 1)), lerp(Y0, Y1, j / (NY - 1)), 0)) for i in range(NX)]; vs.append(row)
    for j in range(NY - 1):
        for i in range(NX - 1):
            bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    bm.to_mesh(me); bm.free(); SHEET = bpy.data.objects.new("sheet", me); sc.collection.objects.link(SHEET); SHEET.parent = ROOM
    for p in me.polygons:
        p.use_smooth = True
    wm = water_mat("sheet_water", (0.55, 0.7, 0.72), ripple=90, strength=0.35); me.materials.append(wm)
    finger = [R.random() for _ in range(9)]
    def front(y, t):                                       # how far the water has come from the door at width y
        wob = sum(0.06 * math.sin(y * (3 + 2 * k) + finger[k] * 6.28) for k in range(4))
        return max(0.0, 0.62 * t * (1 + wob) + 0.05)
    hero = Card("s4_hero", 1.75, lit=0.2)
    RW = ROOM.matrix_world.copy()
    cam = camera(RW @ Vector((-1.3, -0.08, 0.2)), RW @ Vector((0.6, 0.04, 0.05)), 30, roll=LIST * 0.6)
    def update(f):
        t = f / 24.0
        for v in me.vertices:
            x, y = v.co.x, v.co.y
            if x > 0.58:                                   # under the door + the corridor side: already flooded
                h = 0.008
            else:
                d = 0.58 - x; r = front(y, t) - d
                h = 0.007 * clamp(r / 0.05) ** 0.6 if r > 0 else -0.003
            v.co.z = h
        me.update()
        set_time(wm, t * 1.3)
        lift = 0.012 * ease(clamp((f - 42) / 8.0))          # the shoe shifts as the cold water arrives
        hero.frame(f, tuple(ROOM.matrix_world @ Vector((-0.5, 0.07, lift))), cam, roll=0.0)
        aim(cam, RW @ Vector((-1.3 + 0.08 * ease(t / 2.3), -0.08, 0.2)), RW @ Vector((0.6, 0.04, 0.05)), 30, roll=LIST * 0.6)

for f in range(FA - 1, FB):
    update(f)
    sc.frame_set(f + 1)
    sc.render.filepath = os.path.join(A["out"], f"s{SHOT}_{f + 1:04d}.png")
    bpy.ops.render.render(write_still=True)
    print("frame", SHOT, f + 1, flush=True)
print("done", A)
