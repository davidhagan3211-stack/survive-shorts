"""Tiny set (2026-12-04, first used by tiny_max): Max is one inch tall, so the kitchen is built at 60x scale around
his normal-size rig (every motion/validator threshold stays valid). Reusable for any "shrunk" story.

Coordinates: metres in Max's world (1 real cm = 0.6 m). Floor z = 0.
  table top  x [-27, 27], y [-8, 28], z 45 (a 75 cm table)       cereal box, mug, bowl, folded napkin on it
  phone      on the floor at PHONE (yaw PHONE_YAW): 4.3 x 9 x 0.48 m, screen up, front camera at its +y end
  vacuum     robot vacuum: 20.4 m disc, lid at z 5.4 (modelled facing -y); dock against the cabinets (x = -80)
  chair      four 2.4 m legs round CHAIR, seat at z 27
build(coll, sc) -> dict(height, marks, objs, screen, M)
  objs: named objects the board's "movers" can drive: vacuum, vac_brush, vac_eye, vac_led, napkin, canopy,
        canopy_line0..3, padlock, phone
  screen: the phone screen material's emission node (render_board keys its state: off / wake / locked)
"""
import math
import bpy
from mathutils import Vector, Matrix
from .util import principled, hexc, mesh_obj, uv_sphere
from .kitchen import box, lathe, daylight_world

K = 60.0
TABLE = (-27.0, 27.0, -8.0, 28.0, 45.0)          # x0, x1, y0, y1, top z
PHONE = (14.0, -40.0)
PHONE_YAW = 90.0                                  # degrees: long axis along x, front camera at the -x end
PHONE_HALF = (2.15, 4.5, 0.48)                    # half width, half length, thickness
VAC_R, VAC_TOP = 10.2, 5.4
CHAIR = (48.0, -6.0)


def cyl(name, r, z0, z1, mat, coll, seg=48, arc=None, r_in=None):
    """Cylinder (or an arc wall from arc=(a0, a1) radians with inner radius r_in) around z."""
    v, f = [], []
    if arc is None:
        for i in range(seg):
            a = 2 * math.pi * i / seg
            v += [Vector((r * math.cos(a), r * math.sin(a), z0)), Vector((r * math.cos(a), r * math.sin(a), z1))]
        for i in range(seg):
            j = (i + 1) % seg
            f.append((2 * i, 2 * j, 2 * j + 1, 2 * i + 1))
        f.append(tuple(2 * i + 1 for i in range(seg)))
        f.append(tuple(2 * i for i in reversed(range(seg))))
    else:
        a0, a1 = arc
        for i in range(seg + 1):
            a = a0 + (a1 - a0) * i / seg
            for rr in (r, r_in):
                v += [Vector((rr * math.cos(a), rr * math.sin(a), z0)), Vector((rr * math.cos(a), rr * math.sin(a), z1))]
        for i in range(seg):
            o, n = 4 * i, 4 * (i + 1)
            f += [(o, n, n + 1, o + 1), (o + 2, o + 3, n + 3, n + 2), (o + 1, n + 1, n + 3, o + 3), (o, o + 2, n + 2, n)]
        f += [(0, 1, 3, 2), (4 * seg, 4 * seg + 2, 4 * seg + 3, 4 * seg + 1)]
    return mesh_obj(name, v, f, mat, coll=coll)


def plank_floor(coll):
    m = bpy.data.materials.new("t_floor"); m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.42
    b.inputs["Coat Weight"].default_value = 0.35
    tc = n.new("ShaderNodeTexCoord")
    br = n.new("ShaderNodeTexBrick")
    br.offset = 0.37; br.squash = 1.0
    br.inputs["Color1"].default_value = (*hexc("#c99a62"), 1)
    br.inputs["Color2"].default_value = (*hexc("#b5824e"), 1)
    br.inputs["Mortar"].default_value = (*hexc("#5e3e22"), 1)
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.07
    br.inputs["Brick Width"].default_value = 60.0
    br.inputs["Row Height"].default_value = 8.4
    l.new(tc.outputs["Object"], br.inputs["Vector"])
    nz = n.new("ShaderNodeTexWave"); nz.inputs["Scale"].default_value = 0.08; nz.inputs["Distortion"].default_value = 6.0
    l.new(tc.outputs["Object"], nz.inputs["Vector"])
    mix = n.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 0.18
    l.new(br.outputs["Color"], mix.inputs[6]); l.new(nz.outputs["Color"], mix.inputs[7])
    l.new(mix.outputs[2], b.inputs["Base Color"])
    v = [Vector((x, y, 0)) for x in (-260, 260) for y in (-260, 200)]
    return mesh_obj("t_floor", [v[0], v[2], v[3], v[1]], [(0, 1, 2, 3)], m, smooth_shade=False, coll=coll)


def build(coll, sc):
    M = {
        "wall": principled("t_wall", hexc("#efe2c9"), 0.85),
        "cab": principled("t_cab", hexc("#3f7fb4"), 0.45, coat=0.3),
        "kick": principled("t_kick", hexc("#2c3440"), 0.6),
        "top": principled("t_top", hexc("#ece6da"), 0.35, coat=0.4),
        "wood": principled("t_wood", hexc("#c08a55"), 0.45, coat=0.3),
        "chair": principled("t_chair", hexc("#e0663a"), 0.4, coat=0.3),
        "boxr": principled("t_boxr", hexc("#d8452e"), 0.5),
        "boxy": principled("t_boxy", hexc("#f2c230"), 0.5),
        "mug": principled("t_mug", hexc("#2f9e8f"), 0.25, coat=0.6),
        "bowl": principled("t_bowl", hexc("#f2efe6"), 0.2, coat=0.6),
        "steel": principled("t_steel", hexc("#c6ccd3"), 0.22, metal=0.9),
        "paper": principled("t_paper", hexc("#f6f3ec"), 0.8, sheen=0.4),
        "line": principled("t_line", hexc("#d9d4c8"), 0.7),
        "ph_body": principled("t_ph_body", hexc("#1a1c20"), 0.25, coat=0.8),
        "vac": principled("t_vac", hexc("#2a2d33"), 0.3, coat=0.7),
        "vac_lid": principled("t_vac_lid", hexc("#5d636b"), 0.28, coat=0.8),
        "vac_bump": principled("t_vac_bump", hexc("#121316"), 0.5),
        "brush": principled("t_brush", hexc("#d8d2c4"), 0.7),
        "eye": principled("t_eye", hexc("#e8f6ff"), 0.3, emit=hexc("#bfe6ff"), emit_s=0.0),
        "led": principled("t_led", hexc("#38ff8c"), 0.3, emit=hexc("#38ff8c"), emit_s=0.0),
        "lock": principled("t_lock", hexc("#e0201a"), 0.4, emit=hexc("#ff2a1f"), emit_s=1.6),
        "lockhole": principled("t_lockhole", hexc("#3a0806"), 0.6),
        "dock": principled("t_dock", hexc("#e9ecef"), 0.3, coat=0.5),
    }
    objs = {}
    plank_floor(coll)
    # walls far off: cabinet run on the left (x = -80) with its dark kickboard, plain wall behind the table
    box("t_kick", (-82, -40, 3.2), (2, 160, 3.2), M["kick"], coll, 0)
    box("t_cab", (-88, -40, 30), (8, 160, 24), M["cab"], coll, 0.5)
    box("t_ctop", (-86, -40, 55), (12, 160, 1.2), M["top"], coll, 0.4)
    box("t_wallB", (0, 62, 60), (200, 1, 60), M["wall"], coll, 0)
    box("t_skirt", (0, 60.5, 2.5), (200, 0.6, 2.5), M["top"], coll, 0)
    box("t_wallL", (-96, -40, 60), (1, 200, 60), M["wall"], coll, 0)
    # (2026-12-04) the room closes for low/up shots: ceiling + far walls, seen by the camera only (no shadows, no bounce)
    for nm, loc, half in (("t_ceil", (0, -40, 121), (220, 220, 1)), ("t_wallR", (120, -40, 60), (1, 220, 62)),
                          ("t_wallF", (0, -170, 60), (220, 1, 62))):
        o = box(nm, loc, half, M["wall"], coll, 0)
        o.visible_shadow = False; o.visible_diffuse = False
    # the table and its contents
    x0, x1, y0, y1, tz = TABLE
    box("t_table", ((x0 + x1) / 2, (y0 + y1) / 2, tz - 0.9), ((x1 - x0) / 2, (y1 - y0) / 2, 0.9), M["wood"], coll, 0.3)
    for lx in (x0 + 3, x1 - 3):
        for ly in (y0 + 3, y1 - 3):
            box("t_tleg", (lx, ly, (tz - 1.8) / 2), (1.5, 1.5, (tz - 1.8) / 2), M["wood"], coll, 0.15)
    cb = box("t_cereal", (8.0, 3.0, tz + 9.0), (6.0, 2.2, 9.0), M["boxr"], coll, 0.2)
    cb.rotation_euler = (0, 0, math.radians(-12))
    box("t_cereal_band", (8.0, 3.0, tz + 12.0), (6.05, 2.25, 2.2), M["boxy"], coll, 0.1).rotation_euler = (0, 0, math.radians(-12))
    mug = lathe("t_mug", [(0.01, 0.0), (3.0, 0.0), (3.1, 0.3), (3.1, 6.0), (2.8, 6.0), (2.8, 0.6), (0.01, 0.6)], M["mug"], coll)
    mug.location = (-6.0, 12.0, tz)
    bowl = lathe("t_bowl", [(0.01, 0.0), (2.6, 0.0), (4.4, 2.4), (4.6, 3.0), (4.3, 3.0), (2.4, 0.5), (0.01, 0.5)], M["bowl"], coll)
    bowl.location = (18.0, 8.0, tz)
    sp = box("t_spoon", (15.0, -2.0, tz + 0.25), (0.45, 5.5, 0.2), M["steel"], coll, 0.15)
    sp.rotation_euler = (0, 0, math.radians(35))
    # folded napkin on the table (a soft square), and the parachute canopy (shown only while he holds it up)
    v, f = [], []
    n_ = 10
    for i in range(n_ + 1):
        for j in range(n_ + 1):
            x, y = -4.5 + 9.0 * i / n_, -4.5 + 9.0 * j / n_
            v.append(Vector((x, y, 0.06 + 0.04 * math.sin(i * 1.7 + j * 0.9))))
    for i in range(n_):
        for j in range(n_):
            a = i * (n_ + 1) + j
            f.append((a, a + n_ + 1, a + n_ + 2, a + 1))
    nap = mesh_obj("napkin", v, f, M["paper"], coll=coll)
    nap.location = (-15.0, -2.0, tz)
    objs["napkin"] = nap
    cv, cf = uv_sphere(1.0, 24, 12, (0, 0, 0), (5.2, 5.2, 2.2), zmin=0.25, zmax=1.0)
    can = mesh_obj("canopy", cv, cf, M["paper"], coll=coll)
    can.hide_render = True; can.location = (0, 0, -500)
    objs["canopy"] = can
    for i in range(4):
        lv, lf = [], []
        for k_ in range(6):
            a = 2 * math.pi * k_ / 6
            lv += [Vector((0.03 * math.cos(a), 0.03 * math.sin(a), 0)), Vector((0.03 * math.cos(a), 0.03 * math.sin(a), 1))]
        lf = [(2 * k_, 2 * ((k_ + 1) % 6), 2 * ((k_ + 1) % 6) + 1, 2 * k_ + 1) for k_ in range(6)]
        ln = mesh_obj(f"canopy_line{i}", lv, lf, M["line"], coll=coll)
        ln.hide_render = True; ln.location = (0, 0, -500)
        objs[f"canopy_line{i}"] = ln
    # the chair
    for dx in (-12.0, 12.0):
        for dy in (-12.0, 12.0):
            box("t_chairleg", (CHAIR[0] + dx, CHAIR[1] + dy, 13.0), (1.2, 1.2, 13.0), M["chair"], coll, 0.12)
    box("t_chairseat", (CHAIR[0], CHAIR[1], 27.0), (14.0, 14.0, 1.0), M["chair"], coll, 0.4)
    # the phone (lying screen up)
    ph = bpy.data.objects.new("phone", None); coll.objects.link(ph)
    ph.location = (PHONE[0], PHONE[1], 0.0); ph.rotation_euler = (0, 0, math.radians(PHONE_YAW))
    hw, hl, ht = PHONE_HALF
    box("phone_body", (0, 0, ht / 2), (hw, hl, ht / 2), M["ph_body"], coll, 0.35, parent=ph)
    sm = bpy.data.materials.new("t_screen"); sm.use_nodes = True
    nn, ll = sm.node_tree.nodes, sm.node_tree.links
    sb = nn["Principled BSDF"]
    sb.inputs["Base Color"].default_value = (0.01, 0.01, 0.015, 1); sb.inputs["Roughness"].default_value = 0.08
    sb.inputs["Coat Weight"].default_value = 1.0
    tc = nn.new("ShaderNodeTexCoord"); sep = nn.new("ShaderNodeSeparateXYZ"); ll.new(tc.outputs["Generated"], sep.inputs[0])
    rp = nn.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].color = (*hexc("#2b1e6e"), 1); rp.color_ramp.elements[1].color = (*hexc("#2fa4d8"), 1)
    ll.new(sep.outputs["Y"], rp.inputs[0]); ll.new(rp.outputs[0], sb.inputs["Emission Color"])
    sb.inputs["Emission Strength"].default_value = 0.0
    sv = [Vector((x * (hw - 0.22), y * (hl - 0.3), ht + 0.012)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    scr = mesh_obj("phone_screen", sv, [(0, 1, 2, 3)], sm, smooth_shade=False, coll=coll); scr.parent = ph
    cam_dot = cyl("phone_cam", 0.22, ht, ht + 0.03, M["vac_bump"], coll, seg=16); cam_dot.parent = ph
    cam_dot.location = (0, hl - 0.18, 0)
    lock = bpy.data.objects.new("padlock", None); coll.objects.link(lock); lock.parent = ph
    lock.location = (0, 1.4, ht + 0.03)
    lb = box("padlock_body", (0, 0, 0.01), (0.8, 0.62, 0.01), M["lock"], coll, 0, parent=lock)
    sh = cyl("padlock_shackle", 0.5, 0.0, 0.02, M["lock"], coll, seg=16, arc=(0, math.pi), r_in=0.3)
    sh.parent = lock; sh.location = (0, 0.6, 0)
    sl = [box("padlock_leg", (sx * 0.4, 0.62, 0.01), (0.1, 0.06, 0.01), M["lock"], coll, 0, parent=lock) for sx in (-1, 1)]
    kh = cyl("padlock_keyhole", 0.14, 0.02, 0.035, M["lockhole"], coll, seg=12); kh.parent = lock; kh.location = (0, 0.08, 0)
    ks = box("padlock_keyslot", (0, -0.16, 0.028), (0.05, 0.17, 0.008), M["lockhole"], coll, 0, parent=lock)
    for o in (lb, sh, kh, ks, *sl):
        o.hide_render = True
    objs["padlock"] = lock; objs["padlock_parts"] = [lb, sh, kh, ks, *sl]; objs["phone"] = ph
    # the robot vacuum (origin on the floor at its centre, facing -y) + its dock
    vac = bpy.data.objects.new("vacuum", None); coll.objects.link(vac)
    vac.location = (-70.0, -14.0, 0.0)
    cyl("vac_body", VAC_R, 0.6, 5.0, M["vac"], coll).parent = vac
    cyl("vac_lid", VAC_R - 0.6, 5.0, VAC_TOP, M["vac_lid"], coll).parent = vac
    cyl("vac_bumper", VAC_R + 0.25, 0.9, 3.9, M["vac_bump"], coll, arc=(math.radians(200), math.radians(340)), r_in=VAC_R - 0.05).parent = vac
    eye = box("vac_eye", (0, -VAC_R - 0.28, 2.6), (2.4, 0.12, 0.35), M["eye"], coll, 0.05, parent=vac)
    led = cyl("vac_led", 0.7, VAC_TOP, VAC_TOP + 0.08, M["led"], coll, seg=16); led.parent = vac; led.location = (0, -6.5, 0)
    br = bpy.data.objects.new("vac_brush", None); coll.objects.link(br); br.parent = vac; br.location = (6.6, -7.2, 0.35)
    for i in range(3):
        a = 2 * math.pi * i / 3
        arm = box(f"vac_bristle{i}", (2.0 * math.cos(a), 2.0 * math.sin(a), 0), (2.0, 0.12, 0.08), M["brush"], coll, 0.02, parent=br)
        arm.rotation_euler = (0, 0, a)
    objs.update(vacuum=vac, vac_brush=br, vac_eye=eye, vac_led=led)
    box("t_dock", (-77.0, -14.0, 5.0), (3.0, 7.0, 5.0), M["dock"], coll, 0.3)
    # light: low morning sun through a window off to the right, warm ambient, a big soft fill
    sun = bpy.data.lights.new("t_sun", "SUN"); sun.energy = 3.4; sun.color = hexc("#ffd9a8"); sun.angle = math.radians(2.5)
    so = bpy.data.objects.new("t_sun", sun); coll.objects.link(so); so.rotation_euler = (math.radians(58), 0, math.radians(120))
    fl = bpy.data.lights.new("t_fill", "AREA"); fl.energy = 2.4e5; fl.size = 120.0; fl.color = hexc("#fff1de")
    fo = bpy.data.objects.new("t_fill", fl); coll.objects.link(fo); fo.location = (20.0, -120.0, 110.0)
    fo.rotation_euler = (Vector((0, -20, 10)) - fo.location).to_track_quat("-Z", "Y").to_euler()
    daylight_world(sc, 1.1)
    M["screen"] = sm

    ph_m = Matrix.Translation((PHONE[0], PHONE[1], 0)) @ Matrix.Rotation(math.radians(PHONE_YAW), 4, "Z")
    ph_inv = ph_m.inverted()

    def height(x, y):
        if x0 <= x <= x1 and y0 <= y <= y1:
            return tz
        p = ph_inv @ Vector((x, y, 0))
        if abs(p.x) <= hw and abs(p.y) <= hl:
            return ht + 0.012
        return 0.0
    marks = {"table_edge": (-6.0, y0, tz), "napkin": (-15.0, -2.0, tz), "phone": (PHONE[0], PHONE[1], ht),
             "phone_cam": tuple(ph_m @ Vector((0, hl - 0.18, ht))), "dock": (-70.0, -14.0, 0.0), "chair": (*CHAIR, 0.0),
             "cereal": (8.0, 3.0, tz + 9.0), "mug": (-6.0, 12.0, tz + 3.0)}
    return dict(height=height, marks=marks, objs=objs, screen=sm, M=M)
