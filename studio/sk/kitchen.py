"""Kitchen set + street outside (2026-12-04, first used by gravity_max). Same material recipes as v1 (sk/util).

Coordinates: metres, floor z = 0. Room x [-2.6, 2.6], y [-2.4, 2.4], z [0, 2.55]; the window is in the back wall
(y = +2.4) and looks onto the street (road along x at y 7..12, houses at y 15).
build(coll, sc) -> dict:
  height(x, y)  floor height (0 inside, street level outside)
  marks         named points (table, chair_max, chair_far, oven_clock, window, street ...)
  props         {id: object} movable props (bowl, spoon, box, carton, mug, cushion, chairs, table, street objects)
  sizes         {id: (half x, half y, half z)} for the zero-g simulator
  clock         SevenSeg display (oven) -> .show("08:14:03", frame)
  bounds        room box for the simulator
"""
import math
import bpy
from mathutils import Vector, Matrix
from .util import principled, nodes, hexc, mesh_obj, uv_sphere, loft, add_subsurf

ROOM = (Vector((-2.6, -2.4, 0.0)), Vector((2.6, 2.4, 2.55)))
WIN = (-1.15, 1.15, 0.95, 2.1)          # x0, x1, z0, z1 of the window hole in the back wall


def box(name, c, s, mat, coll, bevel=0.012, parent=None):
    v = [Vector((x * s[0], y * s[1], z * s[2])) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    ob = mesh_obj(name, v, f, mat, smooth_shade=False, coll=coll)
    ob.location = Vector(c)
    if bevel:
        b = ob.modifiers.new("bev", "BEVEL"); b.width = bevel; b.segments = 2
    if parent is not None:
        ob.parent = parent
        ob.location = Vector(c)
    return ob


def lathe(name, prof, mat, coll, seg=32):
    """profile [(r, z)] around Z -> closed-ish solid of revolution (bowls, mugs)."""
    v, f = [], []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        for r, z in prof:
            v.append(Vector((r * math.cos(a), r * math.sin(a), z)))
    n = len(prof)
    for i in range(seg):
        for j in range(n - 1):
            a0, a1 = i * n + j, ((i + 1) % seg) * n + j
            f.append((a0, a1, a1 + 1, a0 + 1))
    return mesh_obj(name, v, f, mat, coll=coll)


class SevenSeg:
    """Seven-segment digits (emissive), every segment keyable -> a clock that ticks in the render."""
    SEG = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc",
           "7": "abc", "8": "abcdefg", "9": "abcfgd", ":": "", " ": ""}

    def __init__(self, coll, origin, right, up, size=0.05, n=8, mat=None):
        self.objs = []
        self.mat = mat
        w, h, t = size * 0.6, size, size * 0.14
        segpos = {"a": (0, h, w, t), "g": (0, 0, w, t), "d": (0, -h, w, t),
                  "f": (-w, h / 2, t, h / 2), "b": (w, h / 2, t, h / 2), "e": (-w, -h / 2, t, h / 2), "c": (w, -h / 2, t, h / 2)}
        for i in range(n):
            segs = {}
            cx = origin + right * (i * size * 1.75)
            for k, (x, y, sx, sy) in segpos.items():
                c = cx + right * x + up * y
                v = [c + right * (dx * sx * 0.9) + up * (dy * sy * 0.9) for dx in (-1, 1) for dy in (-1, 1)]
                ob = mesh_obj(f"seg{i}{k}", v, [(0, 1, 3, 2)], mat, smooth_shade=False, coll=coll)
                segs[k] = ob
            dots = []
            for dy in (h * 0.45, -h * 0.45):
                c = cx + up * dy
                v = [c + right * dx * t * 0.8 + up * dz * t * 0.8 for dx in (-1, 1) for dz in (-1, 1)]
                dots.append(mesh_obj(f"dot{i}", v, [(0, 1, 3, 2)], mat, smooth_shade=False, coll=coll))
            self.objs.append((segs, dots))

    def show(self, text, frame):
        for (segs, dots), ch in zip(self.objs, text.ljust(len(self.objs))):
            on = self.SEG.get(ch, "")
            for k, ob in segs.items():
                ob.hide_render = k not in on
                ob.keyframe_insert("hide_render", frame=frame)
            for ob in dots:
                ob.hide_render = ch != ":"
                ob.keyframe_insert("hide_render", frame=frame)


def daylight_world(sc, strength=0.9):
    w = bpy.data.worlds.new("morning"); sc.world = w; w.use_nodes = True
    n, l = w.node_tree.nodes, w.node_tree.links
    bg = n["Background"]
    tc = n.new("ShaderNodeTexCoord"); sep = n.new("ShaderNodeSeparateXYZ"); l.new(tc.outputs["Generated"], sep.inputs[0])
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.45; ramp.color_ramp.elements[0].color = (*hexc("#f4e3c8"), 1)
    ramp.color_ramp.elements[1].position = 0.75; ramp.color_ramp.elements[1].color = (*hexc("#6fa6e8"), 1)
    l.new(sep.outputs["Z"], ramp.inputs[0]); l.new(ramp.outputs[0], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = strength
    return w


def car(coll, name, col):
    root = bpy.data.objects.new(name, None); coll.objects.link(root)
    paint = principled(name + "_paint", hexc(col), 0.3, coat=0.7)
    glass = principled(name + "_glass", hexc("#6f8fa8"), 0.05, metal=0.2)
    dark = principled(name + "_tyre", hexc("#151517"), 0.85)
    chrome = principled(name + "_chrome", hexc("#c9ced6"), 0.2, metal=0.9)
    box(name + "_body", (0, 0, 0.55), (0.85, 2.05, 0.3), paint, coll, 0.08, parent=root)
    box(name + "_cabin", (0, 0.15, 1.05), (0.75, 1.1, 0.25), paint, coll, 0.08, parent=root)
    box(name + "_wind", (0, -0.97, 1.05), (0.7, 0.02, 0.21), glass, coll, 0.02, parent=root)
    box(name + "_rear", (0, 1.27, 1.05), (0.7, 0.02, 0.21), glass, coll, 0.02, parent=root)
    for x in (-1, 1):
        box(name + "_side", (0.76 * x, 0.15, 1.07), (0.01, 1.0, 0.18), glass, coll, 0.01, parent=root)
        for y in (-1.3, 1.3):
            v, f, _ = loft([((x * 0.86 - 0.11, y, 0.33), 0.33), ((x * 0.86 + 0.11, y, 0.33), 0.33)], seg=20, ref=Vector((0, 0, 1)))
            w = mesh_obj(name + "_wheel", v, f, dark, coll=coll); w.parent = root
    for x in (-0.55, 0.55):
        v, f = uv_sphere(0.1, 12, 6, (x, -2.06, 0.62), (1, 0.4, 1))
        h = mesh_obj(name + "_lamp", v, f, chrome, coll=coll); h.parent = root
    return root


def bin_(coll, name, col):
    root = bpy.data.objects.new(name, None); coll.objects.link(root)
    m = principled(name + "_m", hexc(col), 0.6)
    box(name + "_body", (0, 0, 0.5), (0.3, 0.36, 0.5), m, coll, 0.03, parent=root)
    box(name + "_lid", (0, -0.02, 1.02), (0.32, 0.39, 0.03), m, coll, 0.02, parent=root)
    return root


def bike(coll, name, col):
    root = bpy.data.objects.new(name, None); coll.objects.link(root)
    fr = principled(name + "_frame", hexc(col), 0.3, coat=0.5)
    tyre = principled(name + "_tyre", hexc("#141416"), 0.8)
    for y in (-0.52, 0.52):
        pts = [(Vector((0, y + 0.33 * math.sin(a), 0.36 + 0.33 * math.cos(a))), 0.025) for a in [i / 24 * 2 * math.pi for i in range(25)]]
        v, f, _ = loft(pts, seg=8)
        w = mesh_obj(name + "_wheel", v, f, tyre, coll=coll); w.parent = root
    for a, b in (((0, -0.52, 0.36), (0, 0.0, 0.42)), ((0, 0.0, 0.42), (0, 0.52, 0.36)), ((0, 0.0, 0.42), (0, 0.08, 0.85)),
                 ((0, -0.52, 0.36), (0, -0.38, 0.9)), ((0, -0.38, 0.9), (0, 0.08, 0.85)), ((-0.25, -0.4, 0.95), (0.25, -0.4, 0.95))):
        v, f, _ = loft([(Vector(a), 0.022), (Vector(b), 0.022)], seg=8)
        t = mesh_obj(name + "_tube", v, f, fr, coll=coll); t.parent = root
    box(name + "_seat", (0, 0.1, 0.9), (0.06, 0.12, 0.025), tyre, coll, 0.02, parent=root)
    return root


def build(coll, sc, chaos=False, mayhem=False):
    M = {
        "wall": principled("k_wall", hexc("#efe2c9"), 0.85),
        "ceil": principled("k_ceil", hexc("#f6f1e8"), 0.9),
        "floor": principled("k_floor", hexc("#b98458"), 0.45, coat=0.25),
        "tile": principled("k_tile", hexc("#dfe9ee"), 0.3, coat=0.4),
        "cab": principled("k_cab", hexc("#3f7fb4"), 0.45, coat=0.3),
        "top": principled("k_top", hexc("#ece6da"), 0.35, coat=0.4),
        "steel": principled("k_steel", hexc("#c6ccd3"), 0.25, metal=0.85),
        "dark": principled("k_dark", hexc("#1e2126"), 0.4, coat=0.5),
        "fridge": principled("k_fridge", hexc("#f2f4f6"), 0.3, coat=0.5),
        "wood": principled("k_wood", hexc("#c08a55"), 0.45, coat=0.3),
        "chair": principled("k_chair", hexc("#e0663a"), 0.4, coat=0.3),
        "frame": principled("k_frame", hexc("#fbfaf6"), 0.4),
        "road": principled("s_road", hexc("#4a4e56"), 0.8),
        "pave": principled("s_pave", hexc("#b9b3a8"), 0.85),
        "grass": principled("s_grass", hexc("#6aa84f"), 0.9),
        "brick": principled("s_brick", hexc("#b4573c"), 0.85),
        "brick2": principled("s_brick2", hexc("#d9b27c"), 0.85),
        "roof": principled("s_roof", hexc("#4b3f45"), 0.7),
        "win": principled("s_win", hexc("#9fc4e6"), 0.08, coat=0.6),
        "led": principled("k_led", hexc("#38ff8c"), 0.3, emit=hexc("#38ff8c"), emit_s=6.0),
    }
    X0, Y0, Z0 = ROOM[0]
    X1, Y1, Z1 = ROOM[1]
    box("k_floor", (0, 0, -0.05), (X1, Y1, 0.05), M["floor"], coll, 0)
    box("k_ceiling", (0, 0, Z1 + 0.05), (X1, Y1, 0.05), M["ceil"], coll, 0)
    box("k_wall_L", (X0 - 0.05, 0, Z1 / 2), (0.05, Y1, Z1 / 2), M["wall"], coll, 0)
    box("k_wall_R", (X1 + 0.05, 0, Z1 / 2), (0.05, Y1, Z1 / 2), M["wall"], coll, 0)
    box("k_wall_F", (0, Y0 - 0.05, Z1 / 2), (X1, 0.05, Z1 / 2), M["wall"], coll, 0)
    # back wall with the window hole: four panels + frame + sill
    wx0, wx1, wz0, wz1 = WIN
    box("k_wall_B1", ((X0 + wx0) / 2, Y1 + 0.05, Z1 / 2), ((wx0 - X0) / 2, 0.05, Z1 / 2), M["wall"], coll, 0)
    box("k_wall_B2", ((X1 + wx1) / 2, Y1 + 0.05, Z1 / 2), ((X1 - wx1) / 2, 0.05, Z1 / 2), M["wall"], coll, 0)
    box("k_wall_B3", (0, Y1 + 0.05, wz0 / 2), ((wx1 - wx0) / 2, 0.05, wz0 / 2), M["wall"], coll, 0)
    box("k_wall_B4", (0, Y1 + 0.05, (Z1 + wz1) / 2), ((wx1 - wx0) / 2, 0.05, (Z1 - wz1) / 2), M["wall"], coll, 0)
    for nm, c, s in (("k_win_t", (0, Y1, wz1), ((wx1 - wx0) / 2 + 0.04, 0.07, 0.035)),
                     ("k_win_b", (0, Y1 - 0.06, wz0 - 0.02), ((wx1 - wx0) / 2 + 0.1, 0.13, 0.03)),
                     ("k_win_l", (wx0, Y1, (wz0 + wz1) / 2), (0.035, 0.07, (wz1 - wz0) / 2)),
                     ("k_win_r", (wx1, Y1, (wz0 + wz1) / 2), (0.035, 0.07, (wz1 - wz0) / 2)),
                     ("k_win_m", (0, Y1, (wz0 + wz1) / 2), (0.02, 0.05, (wz1 - wz0) / 2))):
        box(nm, c, s, M["frame"], coll, 0.005)
    # skirting + tiles behind the counter
    box("k_skirt", (0, Y0 + 0.01, 0.05), (X1, 0.012, 0.05), M["frame"], coll, 0)
    box("k_tiles", (X0 + 0.01, -0.2, 1.2), (0.012, 1.85, 0.3), M["tile"], coll, 0)
    # counter run along the left wall: base cabinets, worktop, wall cupboards, oven + clock
    box("k_base", (X0 + 0.32, -0.2, 0.43), (0.3, 1.85, 0.43), M["cab"], coll, 0.01)
    box("k_worktop", (X0 + 0.34, -0.2, 0.89), (0.33, 1.87, 0.025), M["top"], coll, 0.005)
    for i, y in enumerate((-1.6, -0.95, 0.5, 1.15)):
        box(f"k_door{i}", (X0 + 0.625, y, 0.45), (0.005, 0.3, 0.38), M["cab"], coll, 0.004)
        box(f"k_handle{i}", (X0 + 0.64, y + 0.22, 0.7), (0.012, 0.012, 0.09), M["steel"], coll, 0)
    if not chaos:
        box("k_wallcab", (X0 + 0.18, -0.2, 1.85), (0.17, 1.85, 0.36), M["cab"], coll, 0.01)
    box("k_oven", (X0 + 0.63, -0.15, 0.45), (0.01, 0.32, 0.36), M["dark"], coll, 0.005)
    box("k_ovenglass", (X0 + 0.642, -0.15, 0.42), (0.004, 0.24, 0.2), principled("k_oglass", hexc("#2a2f38"), 0.05, coat=1.0), coll, 0)
    box("k_hob", (X0 + 0.34, -0.15, 0.92), (0.26, 0.3, 0.008), M["dark"], coll, 0.003)
    box("k_clockpanel", (X0 + 0.638, -0.15, 0.74), (0.006, 0.2, 0.045), M["dark"], coll, 0.002)
    clock = SevenSeg(coll, Vector((X0 + 0.645, -0.31, 0.74)), Vector((0, 1, 0)), Vector((0, 0, 1)), size=0.018, n=8, mat=M["led"])
    box("k_sink", (X0 + 0.36, 0.9, 0.9), (0.22, 0.3, 0.02), M["steel"], coll, 0.01)
    v, f, _ = loft([(Vector((X0 + 0.12, 0.9, 0.9)), 0.015), (Vector((X0 + 0.12, 0.9, 1.15)), 0.015), (Vector((X0 + 0.3, 0.9, 1.2)), 0.015)], seg=8)
    mesh_obj("k_tap", v, f, M["steel"], coll=coll)
    # fridge in the back-left corner
    if not chaos:
        box("k_fridge", (X0 + 0.38, Y1 - 0.4, 0.95), (0.36, 0.36, 0.95), M["fridge"], coll, 0.03)
        box("k_fridge_gap", (X0 + 0.745, Y1 - 0.4, 1.25), (0.004, 0.35, 0.006), M["dark"], coll, 0)
        box("k_fridge_h", (X0 + 0.76, Y1 - 0.12, 1.45), (0.012, 0.012, 0.18), M["steel"], coll, 0)
    # right wall: door + picture
    box("k_doorway", (X1 - 0.01, -1.3, 1.02), (0.012, 0.45, 1.02), M["wood"], coll, 0.005)
    box("k_picture", (X1 - 0.02, 0.8, 1.55), (0.012, 0.4, 0.3), principled("k_pic", hexc("#e8b23a"), 0.5), coll, 0.005)
    # pendant light
    v, f, _ = loft([(Vector((0.3, 0.3, Z1)), 0.006), (Vector((0.3, 0.3, Z1 - 0.45)), 0.006)], seg=6)
    mesh_obj("k_cord", v, f, M["dark"], coll=coll)
    shade = lathe("k_shade", [(0.04, Z1 - 0.43), (0.12, Z1 - 0.5), (0.2, Z1 - 0.62)], principled("k_shade_m", hexc("#f0c040"), 0.4), coll)
    # table + chairs (movable: they float)
    props, sizes = {}, {}
    tbl = bpy.data.objects.new("table", None); coll.objects.link(tbl); tbl.location = (0.3, 0.3, 0.0)
    box("table_top", (0, 0, 0.74), (0.68, 0.45, 0.025), M["wood"], coll, 0.008, parent=tbl)
    for x in (-0.6, 0.6):
        for y in (-0.37, 0.37):
            box("table_leg", (x, y, 0.36), (0.025, 0.025, 0.36), M["wood"], coll, 0.004, parent=tbl)
    props["table"], sizes["table"] = tbl, (0.68, 0.45, 0.38)

    def chair(name, pos, yaw):
        c = bpy.data.objects.new(name, None); coll.objects.link(c); c.location = pos; c.rotation_euler = (0, 0, yaw)
        box(name + "_seat", (0, 0, 0.45), (0.21, 0.21, 0.02), M["chair"], coll, 0.006, parent=c)
        box(name + "_back", (0, 0.2, 0.75), (0.2, 0.015, 0.22), M["chair"], coll, 0.006, parent=c)
        for x in (-0.18, 0.18):
            for y in (-0.18, 0.18):
                box(name + "_leg", (x, y, 0.22), (0.015, 0.015, 0.22), M["chair"], coll, 0.003, parent=c)
        return c
    props["chair_max"] = chair("chair_max", (0.3, -0.42, 0.0), 0.0)            # back toward -Y: Max sits facing +Y
    props["chair_far"] = chair("chair_far", (0.3, 1.02, 0.0), math.pi)
    sizes["chair_max"] = sizes["chair_far"] = (0.21, 0.21, 0.48)
    # cushion on the far chair
    v, f = uv_sphere(1, 20, 10, (0, 0, 0), (0.2, 0.2, 0.06))
    cu = mesh_obj("cushion", v, f, principled("cushion_m", hexc("#d63b62"), 0.75, sheen=0.6), coll=coll)
    cu.location = (0.3, 1.02, 0.53); props["cushion"], sizes["cushion"] = cu, (0.2, 0.2, 0.06)
    # breakfast
    BS = 1.8          # (2026-12-04) Max's head is 0.5 m wide: a real-size bowl read as a thimble on it
    bowl = lathe("bowl", [(r * BS, z * BS) for r, z in [(0.0, 0.0), (0.045, 0.0), (0.075, 0.03), (0.085, 0.07), (0.078, 0.072), (0.068, 0.035), (0.0, 0.025)]],
                 principled("bowl_m", hexc("#e0532f"), 0.25, coat=0.8), coll)
    bowl.location = (0.3, -0.05, 0.765); props["bowl"], sizes["bowl"] = bowl, (0.085 * BS, 0.085 * BS, 0.04 * BS)
    v, f, _ = loft([(Vector((0, -0.07, 0)), 0.006), (Vector((0, 0.06, 0.005)), 0.006)], seg=8)
    v2, f2 = uv_sphere(1, 12, 6, (0, -0.09, 0.003), (0.018, 0.026, 0.006))
    off = len(v)
    sp = mesh_obj("spoon", v + v2, f + [tuple(i + off for i in q) for q in f2], M["steel"], coll=coll)
    sp.location = (0.45, -0.08, 0.77); props["spoon"], sizes["spoon"] = sp, (0.02, 0.08, 0.01)
    cb = box("cereal_box", (0.65, 0.35, 0.92), (0.1, 0.035, 0.15), principled("cbox_m", hexc("#f2b632"), 0.5), coll, 0.004)
    box("cereal_box_label", (0, -0.036, 0.0), (0.07, 0.002, 0.08), principled("cbox_l", hexc("#d7392b"), 0.5), coll, 0, parent=cb)
    props["box"], sizes["box"] = cb, (0.1, 0.035, 0.15)
    mk = box("milk", (0.0, 0.45, 0.86), (0.045, 0.045, 0.1), principled("milk_m", hexc("#ffffff"), 0.5), coll, 0.004)
    box("milk_band", (0, 0, 0.02), (0.046, 0.046, 0.03), principled("milk_b", hexc("#2f7fd6"), 0.5), coll, 0, parent=mk)
    props["carton"], sizes["carton"] = mk, (0.045, 0.045, 0.1)
    mug = lathe("mug", [(0.0, 0.0), (0.045, 0.0), (0.045, 0.1), (0.04, 0.1), (0.04, 0.01), (0.0, 0.01)],
                principled("mug_m", hexc("#3aa3c9"), 0.35, coat=0.6), coll)
    mug.location = (-0.1, 0.1, 0.765); props["mug"], sizes["mug"] = mug, (0.05, 0.05, 0.05)
    # outside: pavement, road, houses opposite, street furniture
    box("s_pave_near", (0, 5.0, -0.05), (40, 2.5, 0.05), M["pave"], coll, 0)
    box("s_road", (0, 9.5, -0.07), (40, 2.0, 0.05), M["road"], coll, 0)
    box("s_pave_far", (0, 13.0, -0.05), (40, 1.5, 0.05), M["pave"], coll, 0)
    box("s_grass", (0, 3.0, -0.04), (40, 0.55, 0.05), M["grass"], coll, 0)
    for i, x in enumerate((-9, -3, 3, 9)):
        mat = M["brick"] if i % 2 else M["brick2"]
        box(f"s_house{i}", (x, 16.5, 2.8), (2.8, 2.0, 2.8), mat, coll, 0)
        box(f"s_roof{i}", (x, 16.5, 5.9), (2.9, 2.1, 0.3), M["roof"], coll, 0.05)
        for wx in (-1.4, 1.4):
            for wz in (1.4, 3.9):
                box(f"s_hwin{i}", (x + wx, 14.48, wz), (0.5, 0.02, 0.55), M["win"], coll, 0.01)
        box(f"s_hdoor{i}", (x, 14.48, 1.0), (0.45, 0.02, 1.0), M["roof"], coll, 0.01)
    # outside of our own house (seen from the street)
    # outer skin of our wall (brick), with the same window hole so the street stays visible from inside
    for nm, c, sz in (("s_our1", ((-6.0 + wx0) / 2, 2.56, 2.8), ((wx0 + 6.0) / 2, 0.06, 2.8)),
                      ("s_our2", ((6.0 + wx1) / 2, 2.56, 2.8), ((6.0 - wx1) / 2, 0.06, 2.8)),
                      ("s_our3", (0, 2.56, wz0 / 2), ((wx1 - wx0) / 2, 0.06, wz0 / 2)),
                      ("s_our4", (0, 2.56, (5.6 + wz1) / 2), ((wx1 - wx0) / 2, 0.06, (5.6 - wz1) / 2))):
        box(nm, c, sz, M["brick2"], coll, 0)
    street = {}
    street["car"] = car(coll, "car", "#d0342c"); street["car"].location = (-3.5, 8.5, 0.0); street["car"].rotation_euler = (0, 0, math.pi / 2)
    street["bin1"] = bin_(coll, "bin1", "#2f7a3e"); street["bin1"].location = (1.6, 4.0, 0.0)
    street["bin2"] = bin_(coll, "bin2", "#2f4f9a"); street["bin2"].location = (2.4, 4.1, 0.0)
    street["bike"] = bike(coll, "bike", "#f2c230"); street["bike"].location = (-1.6, 4.3, 0.0); street["bike"].rotation_euler = (0, 0, 0.3)
    props.update(street)
    sizes.update({"car": (0.9, 2.1, 0.7), "bin1": (0.32, 0.39, 0.53), "bin2": (0.32, 0.39, 0.53), "bike": (0.3, 0.85, 0.5)})
    extra = dict(hinges={}, breakable=[], crack=None, dog_legs=[], dz={})
    if chaos:
        extra = _chaos(coll, M, props, sizes, street, X0, Y1)
        if mayhem:
            _mayhem(coll, props, sizes, extra, X0)
    # lights: low morning sun through the window, window sky fill, pendant
    sun = bpy.data.lights.new("k_sun", "SUN"); sun.energy = 3.2; sun.color = hexc("#ffd9a8"); sun.angle = math.radians(1.5)
    so = bpy.data.objects.new("k_sun", sun); coll.objects.link(so); so.rotation_euler = (math.radians(62), 0, math.radians(165))
    wa = bpy.data.lights.new("k_window", "AREA"); wa.energy = 160; wa.size = 2.2; wa.size_y = 1.1; wa.shape = "RECTANGLE"
    wa.color = hexc("#cfe2ff")
    wo = bpy.data.objects.new("k_window", wa); coll.objects.link(wo); wo.location = (0, Y1 - 0.15, 1.55)
    wo.rotation_euler = (math.radians(-90), 0, 0)
    pd = bpy.data.lights.new("k_pendant", "POINT"); pd.energy = 60; pd.color = hexc("#ffcf8a"); pd.shadow_soft_size = 0.1
    po = bpy.data.objects.new("k_pendant", pd); coll.objects.link(po); po.location = (0.3, 0.3, Z1 - 0.55)
    fl = bpy.data.lights.new("k_fill", "AREA"); fl.energy = 120; fl.size = 3.0; fl.color = hexc("#fff1de")
    fo = bpy.data.objects.new("k_fill", fl); coll.objects.link(fo); fo.location = (0.5, -2.2, 2.3)
    fo.rotation_euler = (math.radians(55), 0, 0)
    daylight_world(sc)

    def height(x, y):
        return 0.0
    marks = {"table": (0.3, 0.3, 0.76), "chair_max": (0.3, -0.42, 0.0), "chair_far": (0.3, 1.02, 0.0),
             "oven_clock": (X0 + 0.65, -0.15, 0.74), "window": (0.0, Y1, 1.5), "ceiling": (0.3, -0.2, Z1),
             "street": (0.0, 8.0, 1.5), "door": (X1, -1.3, 1.0), "fridge": (X0 + 0.38, Y1 - 0.4, 1.0)}
    # origin -> centre height for the simulator (floor-standing things have their origin on the floor)
    dz = {k: sizes[k][2] for k in ("table", "chair_max", "chair_far", "car", "bin1", "bin2", "bike")}
    dz.update({"bowl": 0.04 * BS, "mug": 0.05})
    dz.update(extra["dz"])
    regions = {k: "street" for k in street}
    return dict(height=height, marks=marks, props=props, sizes=sizes, dz=dz, regions=regions, clock=clock, M=M, chaos=extra,
                bounds={"room": ROOM, "street": (Vector((-20.0, 3.2, 0.0)), Vector((20.0, 30.0, 25.0)))})


# ---------------------------------------------------------------- (2026-12-04) "chaos" kitchen: gravity_rework
# Opt-in (board "kitchen": {"chaos": true}); the plain kitchen (gravity_max) is unchanged. Adds: a movable 200 kg
# fridge with a swinging door, open-able wall cupboards (hollow, shelves) holding plates and cups that shatter,
# toaster, kettle, frying pan, a floor crack shown where the fridge lands, and on the street: a dog, a second bike,
# cones, a ball and a third bin.
def _chaos(coll, M, props, sizes, street, X0, Y1):
    out = dict(hinges={}, breakable=[], crack=None, dog_legs=[], dog_tail=None, dz={})
    inner = principled("k_cab_in", hexc("#dfe7ee"), 0.6)
    china = principled("k_china", hexc("#f7f4ee"), 0.2, coat=0.7)
    rim = principled("k_china_rim", hexc("#3f7fb4"), 0.3, coat=0.6)
    # wall cupboards: a hollow shell (back, top, bottom, ends, a shelf) so what's inside can be seen and float out
    cx, cy, cz, hx, hy, hz = X0 + 0.18, -0.2, 1.85, 0.17, 1.85, 0.36
    box("k_wc_back", (cx - hx + 0.01, cy, cz), (0.01, hy, hz), inner, coll, 0)
    box("k_wc_top", (cx, cy, cz + hz - 0.01), (hx, hy, 0.01), M["cab"], coll, 0)
    box("k_wc_bot", (cx, cy, cz - hz + 0.01), (hx, hy, 0.01), M["cab"], coll, 0)
    box("k_wc_shelf", (cx, cy, cz), (hx - 0.01, hy, 0.008), inner, coll, 0)
    for i, y in enumerate((cy - hy, -0.95 + 0.62, 0.5 + 0.62, cy + hy)):
        box(f"k_wc_end{i}", (cx, y, cz), (hx, 0.01, hz), M["cab"], coll, 0)
    for i, (y0, w) in enumerate(((-2.05, 0.62), (-1.43, 0.62), (-0.81, 0.62), (-0.19, 0.62), (0.43, 0.61), (1.04, 0.61))):
        h = bpy.data.objects.new(f"wcd{i}", None); coll.objects.link(h); h.location = (X0 + 0.355, y0, cz)
        box(f"wcd{i}_panel", (0.006, w / 2, 0), (0.008, w / 2 - 0.006, hz - 0.012), M["cab"], coll, 0.004, parent=h)
        box(f"wcd{i}_handle", (0.022, w - 0.08, -0.2), (0.01, 0.01, 0.08), M["steel"], coll, 0, parent=h)
        out["hinges"][f"wcd{i}"] = h
    # china: plates stacked on the lower shelf, cups on the upper one (each one a rigid body that can break)
    for i in range(6):
        nm = f"plate{i}"
        pl = lathe(nm, [(0.0, 0.0), (0.09, 0.0), (0.125, 0.018), (0.13, 0.022), (0.12, 0.02), (0.085, 0.006), (0.0, 0.006)], china, coll)
        box(nm + "_rim", (0, 0, 0.021), (0.001, 0.001, 0.001), rim, coll, 0, parent=pl)
        pl.location = (cx + 0.02, -1.55 + (i % 3) * 0.32, cz - hz + 0.02 + (i // 3) * 0.024 + 0.002)
        props[nm], sizes[nm] = pl, (0.13, 0.13, 0.012)
        out["breakable"].append(nm)
    for i, col in enumerate(("#e0532f", "#f2c230", "#2f9e8f")):
        nm = f"cup{i}"
        cu = lathe(nm, [(0.0, 0.0), (0.04, 0.0), (0.045, 0.09), (0.04, 0.09), (0.036, 0.008), (0.0, 0.008)],
                   principled(nm + "_m", hexc(col), 0.3, coat=0.6), coll)
        v, f, _ = loft([(Vector((0.04, 0, 0.065)), 0.006), (Vector((0.065, 0, 0.05)), 0.006), (Vector((0.043, 0, 0.022)), 0.006)], seg=6)
        mesh_obj(nm + "_handle", v, f, principled(nm + "_m2", hexc(col), 0.3, coat=0.6), coll=coll).parent = cu
        cu.location = (cx + 0.02, -0.5 + i * 0.25, cz + 0.01)
        props[nm], sizes[nm] = cu, (0.05, 0.05, 0.045)
        out["dz"][nm] = 0.045
        out["breakable"].append(nm)
    # worktop appliances
    ts = bpy.data.objects.new("toaster", None); coll.objects.link(ts); ts.location = (X0 + 0.36, -1.3, 0.915 + 0.1)
    box("toaster_body", (0, 0, 0), (0.08, 0.14, 0.1), M["steel"], coll, 0.03, parent=ts)
    for dy in (-0.05, 0.05):
        box("toaster_slot", (0, dy, 0.1), (0.05, 0.012, 0.004), M["dark"], coll, 0, parent=ts)
    box("toaster_lever", (0.085, 0.1, 0.03), (0.012, 0.02, 0.01), M["dark"], coll, 0, parent=ts)
    props["toaster"], sizes["toaster"] = ts, (0.08, 0.14, 0.1)
    ke = lathe("kettle", [(0.0, 0.0), (0.09, 0.0), (0.1, 0.08), (0.085, 0.2), (0.04, 0.24), (0.0, 0.24)],
               principled("kettle_m", hexc("#d8452e"), 0.3, coat=0.7), coll)
    v, f, _ = loft([(Vector((0.08, 0, 0.12)), 0.012), (Vector((0.15, 0, 0.2)), 0.008)], seg=6)
    mesh_obj("kettle_spout", v, f, M["steel"], coll=coll).parent = ke
    ke.location = (X0 + 0.3, -1.75, 0.915); props["kettle"], sizes["kettle"] = ke, (0.1, 0.1, 0.12)
    out["dz"]["kettle"] = 0.12
    pan = lathe("pan", [(0.0, 0.0), (0.13, 0.0), (0.14, 0.05), (0.13, 0.05), (0.12, 0.006), (0.0, 0.006)], M["dark"], coll)
    v, f, _ = loft([(Vector((0.13, 0, 0.04)), 0.014), (Vector((0.33, 0, 0.06)), 0.014)], seg=6)
    mesh_obj("pan_handle", v, f, M["wood"], coll=coll).parent = pan
    pan.location = (X0 + 0.34, -0.15, 0.93); pan.rotation_euler = (0, 0, math.pi * 0.85)
    props["pan"], sizes["pan"] = pan, (0.14, 0.14, 0.03)
    # the fridge: one rigid body (origin on the floor), door hinged on its -y edge, opens towards +x (the room)
    fr = bpy.data.objects.new("fridge", None); coll.objects.link(fr); fr.location = (X0 + 0.38, Y1 - 0.4, 0.0)
    box("fridge_body", (0, 0, 0.95), (0.36, 0.36, 0.95), M["fridge"], coll, 0.03, parent=fr)
    box("fridge_in", (0.33, 0, 1.25), (0.03, 0.32, 0.6), principled("k_fridge_in", hexc("#e9f3fb"), 0.5,
                                                                     emit=hexc("#eaf6ff"), emit_s=0.4), coll, 0, parent=fr)
    box("fridge_low", (0.37, 0, 0.32), (0.012, 0.355, 0.3), M["fridge"], coll, 0.01, parent=fr)
    dh = bpy.data.objects.new("fridge_door", None); coll.objects.link(dh); dh.parent = fr; dh.location = (0.375, -0.355, 0)
    box("fridge_door_panel", (0.0, 0.355, 1.27), (0.014, 0.354, 0.6), M["fridge"], coll, 0.012, parent=dh)
    box("fridge_door_handle", (0.03, 0.62, 1.1), (0.012, 0.012, 0.18), M["steel"], coll, 0, parent=dh)
    for k, (col, z) in enumerate((("#f2c230", 1.0), ("#d63b62", 1.35), ("#6aa84f", 1.6))):   # jars on the door shelves
        box(f"fridge_jar{k}", (-0.05, 0.2 + 0.2 * k, z), (0.035, 0.035, 0.06), principled(f"k_jar{k}", hexc(col), 0.4, coat=0.5), coll, 0.01, parent=dh)
    out["hinges"]["fridge_door"] = dh
    props["fridge"], sizes["fridge"] = fr, (0.36, 0.36, 0.95)
    out["dz"]["fridge"] = 0.95
    # floor crack (shown where and when the fridge lands): dark jagged strips radiating from the impact
    import random as _r
    rr = _r.Random(5)
    cr = bpy.data.objects.new("k_crack", None); coll.objects.link(cr)
    crm = principled("k_crack_m", hexc("#2b1a10"), 0.9)
    for k in range(9):
        a = k * 2 * math.pi / 9 + rr.uniform(-0.2, 0.2)
        p = Vector((0, 0, 0.004)); pts = [p.copy()]
        for j in range(4):
            a += rr.uniform(-0.5, 0.5)
            p = p + Vector((math.cos(a), math.sin(a), 0)) * rr.uniform(0.12, 0.22)
            pts.append(p.copy())
        v, f, _ = loft([(q, 0.026 * (1 - j / 5)) for j, q in enumerate(pts)], seg=4)
        mesh_obj("k_crack_line", v, f, crm, coll=coll).parent = cr
    cr.scale = (1, 1, 0.2)
    for o in [cr] + list(cr.children):          # hidden until the renderer shows it (children do not inherit hide_render)
        o.hide_render = True
    out["crack"] = cr
    # street: second bike, cones, ball, third bin, and a dog (floats past the window, paddling)
    street2 = {}
    street2["bike2"] = bike(coll, "bike2", "#3b7dd8"); street2["bike2"].location = (4.2, 4.6, 0.0); street2["bike2"].rotation_euler = (0, 0, -0.4)
    street2["bin3"] = bin_(coll, "bin3", "#8a8f96"); street2["bin3"].location = (-3.2, 4.0, 0.0)
    for k, x in enumerate((-0.6, 5.5)):
        cn = lathe(f"cone{k}", [(0.0, 0.0), (0.18, 0.0), (0.18, 0.03), (0.13, 0.03), (0.03, 0.55), (0.0, 0.55)],
                   principled(f"cone{k}_m", hexc("#ff7a1a"), 0.5), coll)
        box(f"cone{k}_band", (0, 0, 0.3), (0.001, 0.001, 0.001), M["frame"], coll, 0, parent=cn)
        cn.location = (x, 6.6 + k * 0.8, 0.0); street2[f"cone{k}"] = cn; sizes[f"cone{k}"] = (0.18, 0.18, 0.28)
        out["dz"][f"cone{k}"] = 0.28
    v, f = uv_sphere(1, 20, 12, (0, 0, 0), (0.14, 0.14, 0.14))
    ball = mesh_obj("ball", v, f, principled("ball_m", hexc("#e8402e"), 0.4, coat=0.4), coll=coll)
    ball.location = (1.0, 5.4, 0.14); street2["ball"] = ball; sizes["ball"] = (0.14, 0.14, 0.14)
    dog = bpy.data.objects.new("dog", None); coll.objects.link(dog); dog.location = (-4.0, 3.9, 0.35)
    fur = principled("dog_fur", hexc("#d9a15a"), 0.8, sheen=0.5)
    dark = principled("dog_dark", hexc("#6b3a1e"), 0.7, sheen=0.4)
    nose = principled("dog_nose", hexc("#1a1410"), 0.3, coat=0.6)
    for nm, c, r, m in (("dog_body", (0, 0, 0), (0.13, 0.3, 0.14), fur), ("dog_head", (0, -0.36, 0.14), (0.12, 0.12, 0.11), fur),
                        ("dog_snout", (0, -0.47, 0.11), (0.06, 0.07, 0.05), fur), ("dog_nose", (0, -0.535, 0.13), (0.025, 0.02, 0.02), nose),
                        ("dog_earL", (0.1, -0.34, 0.17), (0.03, 0.05, 0.09), dark), ("dog_earR", (-0.1, -0.34, 0.17), (0.03, 0.05, 0.09), dark),
                        ("dog_eyeL", (0.05, -0.46, 0.19), (0.018, 0.012, 0.018), nose), ("dog_eyeR", (-0.05, -0.46, 0.19), (0.018, 0.012, 0.018), nose)):
        v, f = uv_sphere(1, 16, 10, c, r)
        mesh_obj(nm, v, f, m, coll=coll).parent = dog
    for k, (x, y) in enumerate(((0.08, -0.2), (-0.08, -0.2), (0.08, 0.2), (-0.08, 0.2))):
        lg = bpy.data.objects.new(f"dog_leg{k}", None); coll.objects.link(lg); lg.parent = dog; lg.location = (x, y, -0.06)
        v, f, _ = loft([(Vector((0, 0, 0)), 0.04), (Vector((0, 0, -0.2)), 0.035)], seg=8)
        mesh_obj(f"dog_leg{k}_m", v, f, fur, coll=coll).parent = lg
        out["dog_legs"].append(lg)
    tl = bpy.data.objects.new("dog_tail", None); coll.objects.link(tl); tl.parent = dog; tl.location = (0, 0.28, 0.08)
    v, f, _ = loft([(Vector((0, 0, 0)), 0.03), (Vector((0, 0.12, 0.1)), 0.015)], seg=6)
    mesh_obj("dog_tail_m", v, f, fur, coll=coll).parent = tl
    out["dog_tail"] = tl
    dog.scale = (1.6, 1.6, 1.6)                  # a big golden dog: readable through the window on a phone
    street2["dog"] = dog; sizes["dog"] = (0.24, 0.64, 0.4); out["dz"]["dog"] = 0.4
    sizes.update({"bike2": (0.3, 0.85, 0.5), "bin3": (0.32, 0.39, 0.53)})
    out["dz"].update({"bike2": 0.5, "bin3": 0.53})
    props.update(street2); street.update(street2)
    # (2026-12-04, additions) "dozens of plates": twelve more, stacked in every cupboard section (plate6..plate17)
    for j in range(12):
        nm = f"plate{6 + j}"
        pl = lathe(nm, [(0.0, 0.0), (0.09, 0.0), (0.125, 0.018), (0.13, 0.022), (0.12, 0.02), (0.085, 0.006), (0.0, 0.006)], china, coll)
        sec = (-1.75, -1.15, -0.5, 0.15, 0.75, 1.35)[j % 6]
        pl.location = (cx + 0.02, sec, cz + 0.012 + (j // 6) * 0.024)
        props[nm], sizes[nm] = pl, (0.13, 0.13, 0.012)
        out["breakable"].append(nm)
    # (2026-12-04, additions) drawers under the worktop that slide out (board "slides"), cutlery inside that floats
    # out when one opens: utensils are rigid bodies like the rest (fork0, knife0, spatula0, ladle0)
    out["slides"] = {}
    for i, y in enumerate((-0.85, 0.55)):
        d = bpy.data.objects.new(f"kd{i}", None); coll.objects.link(d); d.location = (X0 + 0.63, y, 0.765)
        box(f"kd{i}_front", (0.0, 0.0, 0.0), (0.012, 0.17, 0.065), M["cab"], coll, 0.004, parent=d)
        box(f"kd{i}_handle", (0.022, 0.0, 0.02), (0.01, 0.07, 0.008), M["steel"], coll, 0, parent=d)
        box(f"kd{i}_tray", (-0.15, 0.0, -0.01), (0.14, 0.15, 0.045), inner, coll, 0.003, parent=d)
        out["slides"][f"kd{i}"] = d
    wood = principled("k_spatula", hexc("#c98b4f"), 0.5)
    for k, (nm, ln, hw, mat) in enumerate((("fork0", 0.1, 0.012, M["steel"]), ("knife0", 0.11, 0.01, M["steel"]),
                                            ("spatula0", 0.14, 0.03, wood), ("ladle0", 0.13, 0.025, M["steel"]))):
        u = bpy.data.objects.new(nm, None); coll.objects.link(u)
        u.location = (X0 + 0.5, -0.85 - 0.09 + 0.06 * k, 0.775); u.rotation_euler = (0, 0, math.pi / 2)
        box(nm + "_shaft", (0, 0, 0), (ln, 0.006, 0.004), mat, coll, 0.002, parent=u)
        box(nm + "_head", (ln + 0.02, 0, 0), (0.025, hw, 0.004), mat, coll, 0.002, parent=u)
        props[nm], sizes[nm] = u, (ln + 0.045, max(hw, 0.012), 0.01)

    return out


# ---------------------------------------------------------------- (2026-12-04, additions) "mayhem" kitchen
# Opt-in (board "kitchen": {"chaos": true, "mayhem": true}); chaos-only boards are unchanged. More loose, brightly
# coloured things to float, spin and bounce: fruit on the table, four more cups in the wall cupboards, two sauce
# bottles on the worktop. Every one is an ordinary prop, so the zero-g simulator makes it a rigid body.
MAYHEM_FRUIT = (("apple0", "#e8382f", 0.042, (0.12, 0.62)), ("orange0", "#ff8a1f", 0.045, (0.24, 0.66)),
                ("lemon0", "#ffd726", 0.038, (0.36, 0.62)), ("apple1", "#7ccf3a", 0.042, (0.48, 0.66)),
                ("orange1", "#ff8a1f", 0.045, (0.58, 0.58)), ("apple2", "#e8382f", 0.042, (0.05, 0.3)))
MAYHEM_CUPS = (("cup3", "#7b4fd6", -1.45), ("cup4", "#e84a8a", -0.85), ("cup5", "#3fb8e8", 0.45), ("cup6", "#8fd14f", 1.05))


def _mayhem(coll, props, sizes, out, X0):
    for nm, col, r, (x, y) in MAYHEM_FRUIT:
        v, f = uv_sphere(1, 16, 10, (0, 0, 0), (r, r, r * 0.92))
        fr_ = mesh_obj(nm, v, f, principled(nm + "_m", hexc(col), 0.35, coat=0.5), coll=coll)
        add_subsurf(fr_, 1)
        fr_.location = (x, y, 0.765 + r * 0.92)
        props[nm], sizes[nm] = fr_, (r, r, r * 0.92)
    cx, cz = X0 + 0.18, 1.85
    for nm, col, y in MAYHEM_CUPS:
        cu = lathe(nm, [(0.0, 0.0), (0.04, 0.0), (0.045, 0.09), (0.04, 0.09), (0.036, 0.008), (0.0, 0.008)],
                   principled(nm + "_m", hexc(col), 0.3, coat=0.6), coll)
        v, f, _ = loft([(Vector((0.04, 0, 0.065)), 0.006), (Vector((0.065, 0, 0.05)), 0.006), (Vector((0.043, 0, 0.022)), 0.006)], seg=6)
        mesh_obj(nm + "_handle", v, f, principled(nm + "_m2", hexc(col), 0.3, coat=0.6), coll=coll).parent = cu
        cu.location = (cx + 0.02, y, cz + 0.01)
        props[nm], sizes[nm] = cu, (0.05, 0.05, 0.045)
        out["dz"][nm] = 0.045
        out["breakable"].append(nm)
    for k, (nm, col, cap) in enumerate((("bottle0", "#e5322b", "#f6f1e8"), ("bottle1", "#ffcf1f", "#e5322b"))):
        bt = lathe(nm, [(0.0, 0.0), (0.035, 0.0), (0.038, 0.12), (0.022, 0.16), (0.012, 0.17), (0.0, 0.17)],
                   principled(nm + "_m", hexc(col), 0.3, coat=0.6), coll)
        v, f = uv_sphere(1, 10, 6, (0, 0, 0.18), (0.014, 0.014, 0.014))
        mesh_obj(nm + "_cap", v, f, principled(nm + "_c", hexc(cap), 0.4), coll=coll).parent = bt
        bt.location = (X0 + 0.32, 0.85 + 0.12 * k, 0.915)
        props[nm], sizes[nm] = bt, (0.038, 0.038, 0.09)
        out["dz"][nm] = 0.09
