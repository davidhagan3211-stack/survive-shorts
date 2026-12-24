# Stick Happens ep001 (director pack): the cruise ship in the storm, Blender Cycles (free; GitHub Actions CPU).
#   blender -b -P ship.py -- --view hero|broad --out DIR [--samples 128] [--res 1.0] [--list 6] [--frame 1]
# Library model "sk_ship_cruise_a" ("Cruise Ship" by farhad.Guli, CC BY 4.0: credit in the description) scaled to a
# 250 m liner, plus procedural detail added on the camera side by ray casting the hull: lit cabin windows, balconies
# with glass railings and dividers, hull portholes. Ocean modifier (FFT waves + foam), volumetric mist and spray, 3D
# rain streaks, storm sky, warm interior light vs cold storm light. Writes <view>_e-1/_e0/_e+1.png (exposure variants,
# one render) so the grade can be chosen without rendering again.
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
A = {"clean": "0", "view": "hero", "out": "out", "samples": "128", "res": "1.0", "list": "6", "frame": "1"}
for i in range(0, len(argv) - 1, 2):
    A[argv[i].lstrip("-")] = argv[i + 1]
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, *[".."] * 6))
GLB = os.path.join(ROOT, "channel2/stickman/assets/lib/models/sketchfab/sk_ship_cruise_a.glb")
R = random.Random(7)
L_SHIP = 300.0
os.makedirs(A["out"], exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
cy = sc.cycles
cy.device = "CPU"; cy.samples = int(A["samples"]); cy.use_denoising = True; cy.denoiser = "OPENIMAGEDENOISE"
cy.max_bounces = 6; cy.diffuse_bounces = 2; cy.glossy_bounces = 3; cy.transmission_bounces = 4; cy.volume_bounces = 0
cy.transparent_max_bounces = 8; cy.caustics_reflective = False; cy.caustics_refractive = False
cy.volume_step_rate = 4.0; cy.volume_max_steps = 256
sc.render.resolution_x = int(1080 * float(A["res"])); sc.render.resolution_y = int(1920 * float(A["res"]))
sc.render.film_transparent = False
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "8"
sc.view_settings.view_transform = "AgX"
for look in ("AgX - Medium High Contrast", "AgX - Punchy", "None"):
    try:
        sc.view_settings.look = look; break
    except TypeError:
        pass
sc.frame_set(int(A["frame"]))


# ---------------------------------------------------------------- materials
def mat(name, base=(0.8, 0.8, 0.8), rough=0.4, metal=0.0, emit=None, estr=0.0, alpha=1.0, transmission=0.0, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = estr
    if transmission:
        b.inputs["Transmission Weight"].default_value = transmission; b.inputs["IOR"].default_value = 1.45
    if coat:
        b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = 0.05
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
    return m


def hull_white():
    """White painted steel, wet (clear coat), faint panel lines and rain streaks of grime."""
    m = mat("hull_white", (0.78, 0.8, 0.82), 0.32, coat=0.6)
    nt = m.node_tree; N = nt.nodes; Lk = nt.links; b = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord")
    streak = N.new("ShaderNodeTexNoise"); streak.inputs["Scale"].default_value = 0.6; streak.inputs["Detail"].default_value = 6
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (6.0, 6.0, 0.25)   # vertical streaks
    Lk.new(tc.outputs["Object"], mp.inputs["Vector"]); Lk.new(mp.outputs["Vector"], streak.inputs["Vector"])
    ramp = N.new("ShaderNodeValToRGB"); ramp.color_ramp.elements[0].position = 0.45; ramp.color_ramp.elements[0].color = (0.82, 0.84, 0.86, 1)
    ramp.color_ramp.elements[1].position = 0.75; ramp.color_ramp.elements[1].color = (0.55, 0.56, 0.55, 1)
    Lk.new(streak.outputs["Fac"], ramp.inputs["Fac"]); Lk.new(ramp.outputs["Color"], b.inputs["Base Color"])
    br = N.new("ShaderNodeTexBrick"); br.inputs["Scale"].default_value = 0.08; br.inputs["Mortar Size"].default_value = 0.002
    bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.08
    Lk.new(tc.outputs["Object"], br.inputs["Vector"]); Lk.new(br.outputs["Fac"], bump.inputs["Height"]); Lk.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def window_mat():
    """Cabin windows: warm interior light, each window its own brightness and colour (Random Per Island)."""
    m = mat("windows_lit", (0.05, 0.05, 0.05), 0.08, emit=(1.0, 0.7, 0.38), estr=9.0)
    nt = m.node_tree; N = nt.nodes; Lk = nt.links; b = N["Principled BSDF"]
    g = N.new("ShaderNodeNewGeometry")
    ramp = N.new("ShaderNodeValToRGB"); e = ramp.color_ramp.elements
    e[0].position = 0.0; e[0].color = (1.0, 0.25, 0.03, 1); e[1].position = 1.0; e[1].color = (1.0, 0.48, 0.12, 1)
    Lk.new(g.outputs["Random Per Island"], ramp.inputs["Fac"]); Lk.new(ramp.outputs["Color"], b.inputs["Emission Color"])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 7.0; mr.inputs["To Max"].default_value = 22.0
    Lk.new(g.outputs["Random Per Island"], mr.inputs["Value"]); Lk.new(mr.outputs["Result"], b.inputs["Emission Strength"])
    return m


M_HULL = hull_white()
M_WIN = window_mat()
M_DARK = mat("windows_dark", (0.02, 0.03, 0.04), 0.05, metal=0.3, coat=1.0)
M_GLASS = mat("rail_glass", (0.75, 0.85, 0.88), 0.03, transmission=1.0)
M_STEEL = mat("rail_steel", (0.85, 0.86, 0.88), 0.25, metal=1.0)
M_TEAK = mat("teak", (0.32, 0.18, 0.09), 0.35, coat=0.5)
M_NAVY = mat("navy_band", (0.02, 0.04, 0.09), 0.3, coat=0.6)
M_LIFEBOAT = mat("lifeboat_orange", (0.9, 0.22, 0.03), 0.35, coat=0.4)


# ---------------------------------------------------------------- the ship model
bpy.ops.import_scene.gltf(filepath=GLB)
imported = [o for o in bpy.context.scene.objects]
SHIP = bpy.data.objects.new("SHIP", None); sc.collection.objects.link(SHIP)
for o in imported:
    if o.parent is None:
        o.parent = SHIP
meshes = [o for o in imported if o.type == "MESH"]
bpy.context.view_layer.update()


def verts_world():
    for o in meshes:
        mw = o.matrix_world
        for v in o.data.vertices:
            yield mw @ v.co


pts = list(verts_world())
mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
dim = mx - mn
if dim.y > dim.x:                                   # length along x
    SHIP.rotation_euler.z = math.pi / 2
bpy.context.view_layer.update()
pts = list(verts_world())
mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
k = L_SHIP / (mx.x - mn.x)
# bow = the narrower end (mid-height beam in the last 6 % of the length)
def end_beam(sign):
    lim = mx.x - 0.06 * (mx.x - mn.x) if sign > 0 else mn.x + 0.06 * (mx.x - mn.x)
    zz = [mn.z + 0.25 * (mx.z - mn.z), mn.z + 0.45 * (mx.z - mn.z)]
    ys = [p.y for p in pts if (p.x > lim if sign > 0 else p.x < lim) and zz[0] < p.z < zz[1]]
    return (max(ys) - min(ys)) if ys else 1e9
if end_beam(1) > end_beam(-1):                      # the wide end is at +x: turn so the bow points to +x
    SHIP.rotation_euler.z += math.pi
SHIP.scale = (k, k, k)
bpy.context.view_layer.update()
pts = list(verts_world())
mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
H = mx.z - mn.z; B = mx.y - mn.y
DRAFT = 0.13 * H
SHIP.location = (-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z - DRAFT)
bpy.context.view_layer.update()
mn += Vector(SHIP.location); mx += Vector(SHIP.location)
print(f"ship: length {mx.x - mn.x:.1f} m, beam {B:.1f} m, height {H:.1f} m, draft {DRAFT:.1f} m")

# re-skin the model's materials: whites -> wet painted steel, dark translucent -> window glass
for o in meshes:
    for s in o.material_slots:
        m = s.material
        if not m:
            s.material = M_HULL; continue
        b = m.node_tree.nodes.get("Principled BSDF") if m.use_nodes else None
        c = b.inputs["Base Color"].default_value if b else (1, 1, 1, 1)
        a = b.inputs["Alpha"].default_value if b else 1
        lum = 0.3 * c[0] + 0.6 * c[1] + 0.1 * c[2]
        if a < 0.95 or lum < 0.15:
            s.material = M_DARK
        elif c[0] > 0.5 and c[0] > c[2] + 0.25:
            s.material = M_LIFEBOAT
        elif lum > 0.6 and abs(c[0] - c[2]) < 0.15:
            s.material = M_HULL
        else:
            b.inputs["Roughness"].default_value = 0.35
            try:
                b.inputs["Coat Weight"].default_value = 0.5
            except KeyError:
                pass

# ---------------------------------------------------------------- detail on the camera side (-y), by ray casting
dg = bpy.context.evaluated_depsgraph_get()
bm_win, bm_dark, bm_bal, bm_glass, bm_steel = (bmesh.new() for _ in range(5))


def quad(bm, c, w, h, n, out=0.0):
    """A w x h quad centred at c on a surface with outward normal n (vertical surface)."""
    t = Vector((-n.y, n.x, 0)).normalized(); u = Vector((0, 0, 1)); c = c + n * out
    vs = [bm.verts.new(c + t * sx * w / 2 + u * sy * h / 2) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    bm.faces.new(vs)


def box(bm, c, size, n):
    t = Vector((-n.y, n.x, 0)).normalized(); u = Vector((0, 0, 1)); sx, sy, sz = size   # sx along t, sy along n, sz up
    M_ = Matrix(((t.x, n.x, u.x), (t.y, n.y, u.y), (t.z, n.z, u.z)))
    r = bmesh.ops.create_cube(bm, size=1.0)
    for v in r["verts"]:
        v.co = c + M_ @ Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))


z_wl = 0.0
cell_w, deck_h = 3.3, 2.95
n_bal = n_win = n_port = 0
x = mn.x + 6
while x < mx.x - 4:
    z = z_wl + 3.0
    while z < mx.z - 2:
        hit, loc, nrm, idx, ob, _ = sc.ray_cast(dg, Vector((x, mn.y - 50, z)), Vector((0, 1, 0)))
        if hit and nrm.y < -0.85 and loc.y < mn.y + 0.35 * B:
            f = (z - z_wl) / (mx.z - z_wl)
            if f < 0.3:                                     # hull: rows of portholes
                if R.random() < 0.85:
                    quad(bm_win if R.random() < 0.55 else bm_dark, loc, 0.9, 0.9, nrm, 0.04); n_port += 1
            elif f < 0.82:                                  # superstructure: balcony cabins
                lit = R.random() < 0.68
                quad(bm_win if lit else bm_dark, loc + Vector((0, 0, -0.2)), cell_w * 0.78, deck_h * 0.72, nrm, 0.03); n_win += 1
                if f < 0.74 and R.random() < 0.93:              # balcony: slab, glass rail, top rail, divider
                    base = loc + nrm * 0.75 + Vector((0, 0, -deck_h / 2 + 0.1))
                    box(bm_bal, base, (cell_w, 1.5, 0.18), nrm)
                    box(bm_glass, base + nrm * 0.72 + Vector((0, 0, 0.6)), (cell_w * 0.98, 0.03, 1.0), nrm)
                    box(bm_steel, base + nrm * 0.74 + Vector((0, 0, 1.12)), (cell_w, 0.07, 0.06), nrm)
                    t = Vector((-nrm.y, nrm.x, 0)).normalized()
                    box(bm_bal, base + t * cell_w / 2 + nrm * 0.0 + Vector((0, 0, 1.2)), (0.08, 1.5, 2.4), nrm); n_bal += 1
        z += deck_h
    x += cell_w
print(f"detail: {n_win} cabin windows, {n_bal} balconies, {n_port} portholes")


def to_obj(bm, name, m):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m)
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o


details = [to_obj(bm_win, "windows", M_WIN), to_obj(bm_dark, "windows_off", M_DARK), to_obj(bm_bal, "balconies", M_HULL),
           to_obj(bm_glass, "rail_glass", M_GLASS), to_obj(bm_steel, "rail_steel", M_STEEL)]

# navy boot band at the waterline
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 1.0)); band = bpy.context.object; band.name = "boot_band"
band.scale = ((mx.x - mn.x) * 0.84, B * 1.004, 2.2); band.data.materials.append(M_NAVY); details.append(band)

# warm deck lights (lamps along the promenade + light spilling from the cabins onto the sea)
for i in range(9):
    lx = mn.x + 25 + i * (mx.x - mn.x - 50) / 8
    bpy.ops.object.light_add(type="POINT", location=(lx, mn.y - 2.5, z_wl + 0.32 * H)); l = bpy.context.object
    l.data.energy = 12000; l.data.color = (1.0, 0.72, 0.42); l.data.shadow_soft_size = 1.5; details.append(l)
bpy.ops.object.light_add(type="AREA", location=(0, mn.y - 6, z_wl + 0.45 * H)); al = bpy.context.object
al.data.shape = "RECTANGLE"; al.data.size = (mx.x - mn.x) * 0.8; al.data.size_y = 0.3 * H; al.data.energy = 0.0
al.data.color = (1.0, 0.7, 0.45); al.rotation_euler = (math.radians(-90), 0, 0); details.append(al)   # faces -y (out to sea)

# the tilt: the whole ship heels toward the camera side and trims down at the bow
TILT = bpy.data.objects.new("TILT", None); sc.collection.objects.link(TILT)
for o in [SHIP] + details:
    o.parent = TILT
_FPS = float(A.get("fps", "24")); _t = (int(A["frame"]) - 1) / _FPS; ANIM = A.get("anim", "0") == "1"
_roll = 1.3 * math.sin(2 * math.pi * _t / 6.5) if ANIM else 0.0              # slow roll in the swell (shot 2)
# (bench3, additive) --sink D: the liner visibly going down over the shot: list + bow trim grow by D deg/s, hull settles
_sk = float(A.get("sink", "0")) * _t
TILT.rotation_euler = (math.radians(-float(A["list"]) - _roll - 0.6 * _sk), math.radians(float(A.get("trim", "2.2")) + _sk + 0.35 * math.sin(2 * math.pi * _t / 5.1) * ANIM), 0)
TILT.location.z = -0.9 * _sk - (4.8 * _t * _t if A["view"] == "stern" else 0)
bpy.context.view_layer.update(); dg2 = bpy.context.evaluated_depsgraph_get()
def side_at(x, z):   # the real hull side (after scale + heel), by ray casting from the sea toward the ship
    hit, loc, *_ = sc.ray_cast(dg2, Vector((x, -800, z)), Vector((0, 1, 0)))
    return loc if hit else Vector((x, mn.y, z))
if A["view"] == "hero":       # low near the water, close to the hull ahead of midships, looking up along it
    s0 = side_at(mx.x - 70, 8); s1 = side_at(mx.x - 150, 0.6 * H)
    CAMLOC = (s0.x + 25, s0.y - 30, 4.2); look = Vector((s1.x, s1.y, s1.z)); LENS = 18
    if ANIM:   # smooth low tracking shot along the hull (shot 2): ~5 m/s, gently riding the swell
        CAMLOC = (CAMLOC[0] - 5.0 * _t, CAMLOC[1], CAMLOC[2] + 0.5 * math.sin(_t * 1.6)); look = look + Vector((-3.0 * _t, 0, 0))
    print("hero camera", CAMLOC, "hull side y", round(s0.y, 1), "look", tuple(round(v, 1) for v in look))
elif A["view"] == "stern":    # (episode, additive) from the water, far off: the stern rears up and the liner slides under
    s0 = side_at(0, 10); CAMLOC = (mn.x + 95, -260 - 2.0 * _t, 5 + 0.7 * math.sin(_t * 1.4)); look = Vector((mn.x + 100, 0, 34)); LENS = 25
else:                         # broadside from the stern quarter, the whole liner heeling in the storm
    s0 = side_at(0, 10); CAMLOC = (mn.x + 20, s0.y - 130, 7); look = Vector((20, s0.y, 0.34 * H)); LENS = 18
    if ANIM:   # shot 2: smooth low tracking shot along the heeling liner (~6 m/s), riding the swell
        CAMLOC = (CAMLOC[0] + 6.0 * _t, CAMLOC[1], CAMLOC[2] + 0.8 * math.sin(_t * 1.4)); look = look + Vector((4.0 * _t, 0, 0))

# ---------------------------------------------------------------- the sea
# A camera-projected grid (dense at the lens, sparse at the horizon: ~5 cm steps at 3 m, ~1 m at 80 m), displaced by
# two FFT oceans: a long storm swell + a finer wind chop. Low choppiness = no fold-over (the 'crumpled foil' of v1).
cx, cy = CAMLOC[0], CAMLOC[1]; yaw = math.atan2(look.y - cy, look.x - cx)
NA, NR, R0, R1 = 560, 620, 1.2, 2600.0; half = math.radians(68)
bms = bmesh.new(); rows = []
for j in range(NR):
    r = R0 * (R1 / R0) ** (j / (NR - 1)); row = []
    for i in range(NA):
        t = yaw - half + 2 * half * i / (NA - 1)
        row.append(bms.verts.new((cx + r * math.cos(t), cy + r * math.sin(t), 0.0)))
    rows.append(row)
for j in range(NR - 1):
    for i in range(NA - 1):
        bms.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
sea_me = bpy.data.meshes.new("ocean"); bms.to_mesh(sea_me); bms.free()
sea = bpy.data.objects.new("ocean", sea_me); sc.collection.objects.link(sea)
for poly in sea_me.polygons:
    poly.use_smooth = True
def ocean_mod(name, res, size, scale, chop, wind, align, seed, foam):
    o = sea.modifiers.new(name, "OCEAN"); o.geometry_mode = "DISPLACE"; o.resolution = res; o.spatial_size = size
    o.wave_scale = scale; o.choppiness = chop; o.wind_velocity = wind; o.wave_alignment = align
    o.wave_direction = math.radians(110); o.damping = 0.3; o.random_seed = seed
    o.time = 4.0 + int(A["frame"]) / float(A.get("fps", "24")); o.use_normals = False
    if foam:
        o.use_foam = True; o.foam_layer_name = "foam"; o.foam_coverage = 0.7
    try:
        o.spectrum = "JONSWAP"; o.fetch_jonswap = 120 if size > 300 else 40
    except Exception:
        pass
    return o
ocean_mod("swell", 12, 420, 3.4, 0.7, 34, 0.55, 7, False)
ocean_mod("chop", 20, 70, 1.5, 0.95, 26, 0.25, 3, True)
# hull waterline (camera side, after the heel): white water where the sea slams into the ship
HY = side_at((mn.x + mx.x) / 2, 0.8).y
print("sea grid", NA * NR, "verts; hull waterline y", round(HY, 1))

ms = bpy.data.materials.new("sea"); ms.use_nodes = True; N = ms.node_tree.nodes; Lk = ms.node_tree.links; N.clear()
out = N.new("ShaderNodeOutputMaterial")
wat = N.new("ShaderNodeBsdfPrincipled"); wat.inputs["Base Color"].default_value = (0.006, 0.03, 0.038, 1)
wat.inputs["Roughness"].default_value = 0.1; wat.inputs["IOR"].default_value = 1.33
try:   # light glowing through thin crests (cheap stand-in for subsurface scatter)
    wat.inputs["Subsurface Weight"].default_value = 0.0; wat.inputs["Subsurface Radius"].default_value = (0.2, 0.6, 0.5)
except KeyError:
    pass
foam = N.new("ShaderNodeBsdfPrincipled"); foam.inputs["Base Color"].default_value = (0.66, 0.73, 0.77, 1); foam.inputs["Roughness"].default_value = 0.75
gp = N.new("ShaderNodeNewGeometry"); gs = N.new("ShaderNodeSeparateXYZ"); Lk.new(gp.outputs["Position"], gs.inputs["Vector"])
# wind-streaked foam texture: noise stretched along the wind direction (long lacy streaks, not blobs)
mp = N.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, math.radians(110)); mp.inputs["Scale"].default_value = (0.08, 0.9, 0.5)
Lk.new(gp.outputs["Position"], mp.inputs["Vector"])
st = N.new("ShaderNodeTexNoise"); st.inputs["Scale"].default_value = 1.0; st.inputs["Detail"].default_value = 15; st.inputs["Roughness"].default_value = 0.72
Lk.new(mp.outputs["Vector"], st.inputs["Vector"])
lace = N.new("ShaderNodeTexVoronoi"); lace.feature = "DISTANCE_TO_EDGE"; lace.inputs["Scale"].default_value = 1.4
Lk.new(gp.outputs["Position"], lace.inputs["Vector"])
lr = N.new("ShaderNodeMapRange"); lr.inputs["From Min"].default_value = 0.0; lr.inputs["From Max"].default_value = 0.12
lr.inputs["To Min"].default_value = 1.0; lr.inputs["To Max"].default_value = 0.35; Lk.new(lace.outputs["Distance"], lr.inputs["Value"])
tex = N.new("ShaderNodeMath"); tex.operation = "MULTIPLY"; Lk.new(st.outputs["Fac"], tex.inputs[0]); tex.inputs[1].default_value = 1.0   # (lace dropped: read as a net)
ns = N.new("ShaderNodeSeparateXYZ"); Lk.new(gp.outputs["Normal"], ns.inputs["Vector"])
steep = N.new("ShaderNodeMapRange"); steep.inputs["From Min"].default_value = 0.84; steep.inputs["From Max"].default_value = 0.6; Lk.new(ns.outputs["Z"], steep.inputs["Value"])
# where: the ocean's own breaking-wave foam + crest height + near the hull
attr = N.new("ShaderNodeAttribute"); attr.attribute_name = "foam"
crest = N.new("ShaderNodeMapRange"); crest.inputs["From Min"].default_value = 1.6; crest.inputs["From Max"].default_value = 4.5; Lk.new(gs.outputs["Z"], crest.inputs["Value"])
hull = N.new("ShaderNodeMapRange"); hull.inputs["From Min"].default_value = HY - 22; hull.inputs["From Max"].default_value = HY - 2
Lk.new(gs.outputs["Y"], hull.inputs["Value"])
m1 = N.new("ShaderNodeMath"); m1.operation = "MAXIMUM"; Lk.new(attr.outputs["Fac"], m1.inputs[0]); Lk.new(crest.outputs["Result"], m1.inputs[1])
m1b = N.new("ShaderNodeMath"); m1b.operation = "MAXIMUM"; Lk.new(m1.outputs["Value"], m1b.inputs[0]); Lk.new(steep.outputs["Result"], m1b.inputs[1])
m2 = N.new("ShaderNodeMath"); m2.operation = "MAXIMUM"; Lk.new(m1b.outputs["Value"], m2.inputs[0]); Lk.new(hull.outputs["Result"], m2.inputs[1])
tx2 = N.new("ShaderNodeMath"); tx2.operation = "ADD"; tx2.inputs[1].default_value = 0.45; Lk.new(tex.outputs["Value"], tx2.inputs[0])
m3 = N.new("ShaderNodeMath"); m3.operation = "MULTIPLY"; Lk.new(m2.outputs["Value"], m3.inputs[0]); Lk.new(tx2.outputs["Value"], m3.inputs[1])
m3.use_clamp = True
ramp = N.new("ShaderNodeValToRGB"); ramp.color_ramp.elements[0].position = 0.42; ramp.color_ramp.elements[1].position = 0.8
Lk.new(m3.outputs["Value"], ramp.inputs["Fac"])
mixs = N.new("ShaderNodeMixShader"); Lk.new(ramp.outputs["Color"], mixs.inputs["Fac"])
Lk.new(wat.outputs["BSDF"], mixs.inputs[1]); Lk.new(foam.outputs["BSDF"], mixs.inputs[2]); Lk.new(mixs.outputs["Shader"], out.inputs["Surface"])
# rain-pocked micro ripples on the water (fine bump only: the shape comes from the geometry)
wn = N.new("ShaderNodeTexNoise"); wn.inputs["Scale"].default_value = 2.6; wn.inputs["Detail"].default_value = 12; wn.inputs["Roughness"].default_value = 0.65
wb = N.new("ShaderNodeBump"); wb.inputs["Strength"].default_value = 0.35; wb.inputs["Distance"].default_value = 0.12
Lk.new(wn.outputs["Fac"], wb.inputs["Height"]); Lk.new(wb.outputs["Normal"], wat.inputs["Normal"]); Lk.new(wb.outputs["Normal"], foam.inputs["Normal"])
sea.data.materials.append(ms)
# the far sea beyond the grid
bpy.ops.mesh.primitive_plane_add(size=20000, location=(0, 0, -1.2)); far = bpy.context.object; far.data.materials.append(ms)

# spray: white volumes along the waterline on the camera side and at the bow
def spray(x, length, h, dens):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, mn.y - 4, h / 2 - 1)); v = bpy.context.object
    v.scale = (length, 16, h)
    m = bpy.data.materials.new("spray"); m.use_nodes = True; N2 = m.node_tree.nodes; L2 = m.node_tree.links; N2.clear()
    o2 = N2.new("ShaderNodeOutputMaterial"); pv = N2.new("ShaderNodeVolumePrincipled"); pv.inputs["Color"].default_value = (0.85, 0.9, 0.93, 1)
    tc = N2.new("ShaderNodeTexCoord"); nz = N2.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.0; nz.inputs["Detail"].default_value = 6
    L2.new(tc.outputs["Generated"], nz.inputs["Vector"])
    sz = N2.new("ShaderNodeSeparateXYZ"); L2.new(tc.outputs["Generated"], sz.inputs["Vector"])
    fall = N2.new("ShaderNodeMapRange"); fall.inputs["From Min"].default_value = 0.0; fall.inputs["From Max"].default_value = 0.9
    fall.inputs["To Min"].default_value = 1.0; fall.inputs["To Max"].default_value = 0.0; L2.new(sz.outputs["Z"], fall.inputs["Value"])
    th = N2.new("ShaderNodeMapRange"); th.inputs["From Min"].default_value = 0.5; th.inputs["From Max"].default_value = 0.75
    L2.new(nz.outputs["Fac"], th.inputs["Value"])
    m1 = N2.new("ShaderNodeMath"); m1.operation = "MULTIPLY"; L2.new(th.outputs["Result"], m1.inputs[0]); L2.new(fall.outputs["Result"], m1.inputs[1])
    m2 = N2.new("ShaderNodeMath"); m2.operation = "MULTIPLY"; m2.inputs[1].default_value = dens; L2.new(m1.outputs["Value"], m2.inputs[0])
    L2.new(m2.outputs["Value"], pv.inputs["Density"]); L2.new(pv.outputs["Volume"], o2.inputs["Volume"])
    v.data.materials.append(m); v.visible_shadow = False
spray(mx.x - 30, 50, 18, 0.6)
spray(0, 200, 8, 0.35)

# atmospheric mist: denser near the sea, thinning with height
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 70)); mist = bpy.context.object; mist.scale = (3000, 3000, 142); mist.name = "mist"
mm = bpy.data.materials.new("mist"); mm.use_nodes = True; N = mm.node_tree.nodes; Lk = mm.node_tree.links; N.clear()
mo = N.new("ShaderNodeOutputMaterial"); pv = N.new("ShaderNodeVolumePrincipled"); pv.inputs["Color"].default_value = (0.2, 0.27, 0.33, 1)
geo = N.new("ShaderNodeNewGeometry"); sp = N.new("ShaderNodeSeparateXYZ"); Lk.new(geo.outputs["Position"], sp.inputs["Vector"])
mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0; mr.inputs["From Max"].default_value = 110
mr.inputs["To Min"].default_value = 0.0011; mr.inputs["To Max"].default_value = 0.00015; Lk.new(sp.outputs["Z"], mr.inputs["Value"])
Lk.new(mr.outputs["Result"], pv.inputs["Density"]); Lk.new(pv.outputs["Volume"], mo.inputs["Volume"]); mist.data.materials.append(mm)
mist.visible_shadow = False

# ---------------------------------------------------------------- sky + storm light
w = bpy.data.worlds.new("storm"); sc.world = w; w.use_nodes = True; N = w.node_tree.nodes; Lk = w.node_tree.links
bg = N["Background"]; tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.noise_dimensions = "3D"
nz.inputs["Scale"].default_value = 2.2; nz.inputs["Detail"].default_value = 12; nz.inputs["Roughness"].default_value = 0.62
mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 1, 3.5); Lk.new(tc.outputs["Generated"], mp.inputs["Vector"]); Lk.new(mp.outputs["Vector"], nz.inputs["Vector"])
cr = N.new("ShaderNodeValToRGB"); e = cr.color_ramp.elements
e[0].position = 0.35; e[0].color = (0.006, 0.01, 0.016, 1); e[1].position = 0.72; e[1].color = (0.09, 0.13, 0.17, 1)
Lk.new(nz.outputs["Fac"], cr.inputs["Fac"]); Lk.new(cr.outputs["Color"], bg.inputs["Color"]); bg.inputs["Strength"].default_value = 1.0
# moon behind the clouds (cold rim on the waves and the hull edges) + a soft cold fill
bpy.ops.object.light_add(type="SUN", location=(0, 0, 100)); moon = bpy.context.object
moon.data.energy = 0.9; moon.data.color = (0.62, 0.75, 0.95); moon.data.angle = math.radians(6)
moon.rotation_euler = (math.radians(68), 0, math.radians(-25 if A["view"] == "hero" else 200))
bpy.ops.object.light_add(type="AREA", location=(-150, -300, 260)); fill = bpy.context.object
fill.data.size = 300; fill.data.energy = 3.0e5; fill.data.color = (0.55, 0.68, 0.85)
fill.rotation_euler = (math.radians(55), 0, math.radians(-25))

# ---------------------------------------------------------------- camera
cam_d = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cam_d); sc.collection.objects.link(cam); sc.camera = cam
cam_d.sensor_fit = "VERTICAL"; cam_d.sensor_height = 24; cam_d.clip_end = 9000; cam_d.clip_start = 0.1
cam.location = CAMLOC; cam_d.lens = LENS
d = look - Vector(cam.location); cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
cam.rotation_euler.y += math.radians(-2.5 if A["view"] == "hero" else 2.0)    # a slight dutch angle

# ---------------------------------------------------------------- rain: thin streaks facing the camera, near it
bmr = bmesh.new(); cpos = Vector(cam.location); fwd = d.normalized(); fall = Vector((-0.25, 0.08, -1)).normalized()
for i in range(26000):
    r = 7 + R.random() ** 1.5 * 110
    p = cpos + fwd * r + Vector(((R.random() - 0.5) * r * 1.3, (R.random() - 0.5) * r * 0.6, (R.random() - 0.5) * r * 1.9))
    p = p + fall * (((11.0 * _t + R.random() * 4.0) % 4.0) - 2.0)          # falling (per frame), not frozen
    ln = 0.35 + 0.4 * R.random(); side = fall.cross(fwd).normalized() * (0.0025 + 0.00025 * r)
    a = p; b2 = p + fall * ln
    vs = [bmr.verts.new(a - side), bmr.verts.new(a + side), bmr.verts.new(b2 + side), bmr.verts.new(b2 - side)]; bmr.faces.new(vs)
mr_ = bpy.data.materials.new("rain"); mr_.use_nodes = True; N = mr_.node_tree.nodes; Lk = mr_.node_tree.links; N.clear()
ro = N.new("ShaderNodeOutputMaterial"); tr = N.new("ShaderNodeBsdfTransparent"); em = N.new("ShaderNodeEmission")
em.inputs["Color"].default_value = (0.75, 0.84, 0.92, 1); em.inputs["Strength"].default_value = 0.25
ad = N.new("ShaderNodeMixShader"); ad.inputs["Fac"].default_value = 0.22
Lk.new(tr.outputs["BSDF"], ad.inputs[1]); Lk.new(em.outputs["Emission"], ad.inputs[2]); Lk.new(ad.outputs["Shader"], ro.inputs["Surface"])
rain = to_obj(bmr, "rain", mr_); rain.visible_shadow = False
if A["clean"] == "1":
    for o in [rain, mist] + [x for x in sc.objects if x.name.startswith("Cube")]:
        o.hide_render = True

# ---------------------------------------------------------------- render + exposure variants
if A.get("flicker", "0") == "1":                 # (bench3, additive) the power failing: windows flicker, then die in blocks
    _ff = random.Random((int(A["frame"]) if _FPS == 24 else int(_t * 4)) * 7919).random()      # 30 fps episodes: slow flicker, under 3 flashes a second
    _dead = min(0.92, 0.25 + 0.38 * _t)            # share of dark windows grows over the shot
    _g = 0.15 if _ff < 0.18 else (0.55 if _ff < 0.35 else 1.0)
    nt = M_WIN.node_tree; N = nt.nodes; Lk = nt.links; b = N["Principled BSDF"]
    g = [n for n in N if n.type == "NEW_GEOMETRY"][0]; mr = [n for n in N if n.type == "MAP_RANGE"][0]
    gt = N.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = _dead
    Lk.new(g.outputs["Random Per Island"], gt.inputs[0])
    mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; Lk.new(mr.outputs["Result"], mu.inputs[0]); Lk.new(gt.outputs["Value"], mu.inputs[1])
    mu2 = N.new("ShaderNodeMath"); mu2.operation = "MULTIPLY"; mu2.inputs[1].default_value = _g; Lk.new(mu.outputs["Value"], mu2.inputs[0])
    Lk.new(mu2.outputs["Value"], b.inputs["Emission Strength"])
    al.data.energy = al.data.energy * _g
if ANIM:                                         # shot 2 frame for the opening edit
    sc.render.filepath = os.path.join(A["out"], f"s2_{int(A['frame']):04d}.png")
    bpy.ops.render.render(write_still=True); print("done", A); raise SystemExit(0)
TAG = A["view"] + ("_clean" if A["clean"] == "1" else "")
sc.render.filepath = os.path.join(A["out"], f"{TAG}_render.png")
bpy.ops.render.render(write_still=True)
img = bpy.data.images["Render Result"]
for ev in (-1.0, 0.0, 1.0):
    sc.view_settings.exposure = ev
    img.save_render(os.path.join(A["out"], f"{TAG}_e{ev:+.0f}.png"), scene=sc)
print("done", A)
