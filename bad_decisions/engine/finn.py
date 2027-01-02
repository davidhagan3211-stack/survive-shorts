"""Finn in the locked toy style (owner, 2027-01-02): same construction as Gaz, the opposite energy. Identity from the bible:
26, lean, side-swept chestnut hair, blue bomber with a cream collar, rust T-shirt, charcoal trousers, off-white trainers."""
import math
import numpy as np
from geo import *
import sets
from toy import Toy
import gaz3

FINN = dict(age=26, style="swept", seed=12, h=1.275, leg=.250, neck=.060, hs=1.27, sh=.124, hip=.066, arm_r=.049, arm=1.06, neck_r=.070, hand=1.14, hand_k=1.40, rest=48, ear=1.18, ear_z=-.005,
    skin="#F2A878", coat=.12, blush="#F0694C", blush_k=.40, lip="#C9604F", lip_k=.30, lip_up=.003, lip_lo=.006, hair="#8A4420", brow_col="#5E2A12", lash="#3A1C10", iris="#2F8FC4", iris2="#8ED6F0", iris_r=.46,
    blobs=[((0, .012, .050), (.142, .142, .150), 2.7, .05), ((0, -.016, -.080), (.126, .128, .112), 3.0, .07), ((0, -.050, -.150), (.082, .078, .052), 2, .06)], front=-.140, nose3=(0, -.030, .023, .026, .013),
    eye=(.0630, -.098, .038), re=.0610, mouth_z=-.108, mouth_w=.58, lid_up=.80, lid_lo=-.66, lid0=.06, slant=-.06, lid_t=.10, bag_t=.05, lid_col="#E08E62", bag_col="#DD8A64", ck=(.095, -.065), beard3=([0, .05, .1, .2], [-.13, -.13, -.11, -.02], .05),
    brow=dict(w=.0150, x0=.018, x1=.106, arch=.012, drop=.012, dz=.004, z=.071), torso=[[.112, .118, .120, .126, .130, .112, .080], [.092, .100, .100, .102, .100, .084, .066], [.098, .100, .094, .096, .098, .084, .068]],
    top=dict(col="#3273B8", rib="#FFE6BE", kind="denim", hem=-.030, bag=.030, fold=.0120, rise=.014, sleeve=[1.15, 1.26, 1.24, 1.22, 1.22, 1.34, 1.24, 1.10], seam="#1E4C84", stitch="#FFE6BE", hem_h=.044, cuff_h=.046, open=(.046, .030, .050), tee="#D8552B", zipc="#F2C14E"),
    legs=dict(col="#3A3F58", r=[.074, .069, .065, .063, .058], rib="#2A2E44", fold=.0065, kind="denim"), shoe=dict(kind="trainer", len=.280, w=.068, col="#FFF6E6", trim="#3273B8", sole="#FFF8EA", lace="#D8552B", flash="#FFC22E"),
    stance=dict(bend=2, lean=3, hips=(0, -.006, -.010), head=(0, 0, 0), curl=.25, ftL=12, ftR=-12), mood=dict(smile=.25, brow_l=.3))


class Finn(Toy):
    def _torso(s):
        super()._torso(); J = s.c["top"]; o = s.top; z0, zT = s.leg + J["hem"], s.sz                            # two zip edges where the jacket falls open over the T-shirt
        for sd in (1, -1):
            zs = np.linspace(z0 + .020, zT - .010, 36); p = np.array([s.front(o, sd * (s.gap(z) + .004), [z], .0035)[0] for z in zs]); s.stick(obj("edge", *tube(p, .0052, 8), s.m("edgem", "#1E4C84", rough=.6)), o)
            s.stick(obj("zipteeth", *join([box(q + V(-sd * .006, -.001, 0), (.008, .006, .0042), .3) for q in spline(p, 44)]), s.m("metal", J["zipc"], rough=.25, metal=1.)), o)

    def gap(s, z): J = s.c["top"]; return np.interp((z - s.leg - J["hem"]) / (s.sz - s.leg - J["hem"]), [0, .45, 1], J["open"])

    def _hair_swept(s, F, h, c):
        m = Mat("finnhair", c["hair"], .58, .35, sheen=.25, bump=.5, bscale=150).m; F.clay("cap", gaz3.hairline(.158, .120, .022, -.085), .015, m, .0045); P = []
        up = lambda a, e, out=0.: (lambda d: d * (F.r(d) + out))(V(math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
        def lock(pts, r, flat=.62): q = spline([V(*p) for p in pts], 26); u = np.linspace(0, 1, 26); return tube(q, r * np.interp(u, [0, .2, .6, .86, 1], [.70, 1, .95, .55, .10]), 14, up=unit(q - V(0, .02, .0)), flat=flat)
        for i in range(8):                                                                                    # the big wave: from his left parting, up and over to his right
            t = i / 7; y = -.115 + .20 * t; P.append(lock([(.070, y * .8 + .004, .165), (.040, y - .018, .228 - .010 * t), (-.045, y - .022, .250 - .012 * t), (-.118, y - .008, .212 - .008 * t), (-.166, y + .010, .150 + .010 * math.sin(i * 2.3))], .037))
        P += [lock([(.050, -.112, .176), (.010, -.150, .226), (-.060, -.164, .222), (-.112, -.150, .188), (-.146, -.120, .140)], .027), lock([(.060, -.100, .180), (.064, -.140, .208), (.034, -.164, .200), (.002, -.166, .172)], .019), lock([(.040, .02, .20), (.050, .03, .262), (.016, .05, .300), (-.022, .05, .304)], .020)]   # fringe, one escaped lock, a cowlick
        for i in range(7): a = .95 + i * .30; [P.append(lock([up(sd * a, .80, .006), up(sd * (a + .06), .42, .020), up(sd * (a + .16), .05, .016)], .030)) for sd in (1, -1)]
        blob("swept", P, .0044, m, 2, h)


def still(close=False):
    gaz3.room(); gaz3.light(); g = Finn("finn", FINN); P = g.sz; g.root.rotation_euler = (0, 0, -.12)
    g.stance(L=(.30, -.17, P - .06), Lp=(1, .4, -.6), Lh=((.45, -.35, .85), (-.3, -1, .3)), R=(-.27, -.19, P - .10), Rp=(-1, .4, -.6), Rh=((-.45, -.45, .75), (.3, -1, .4)), curl=.14, lean=8); g.face.set(open=.55, width=1.15, brow_in=1., brow_out=.3, lid=-.35, down=.3)
    hz = g.headpiv.matrix_basis.translation[2]
    sets.cam((.1, -2.1, hz + .05), (0, 0, hz + .03), 33, (1.9, 2.4)) if close else sets.cam((.0, -3.25, .84), (0, 0, .715), 35, (3.05, 1.4))


sets.SCENES.update(finn=still, finn_close=lambda: still(True))
