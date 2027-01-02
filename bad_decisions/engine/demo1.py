"""Demo 1 "Act Natural": Finn and Gaz, the landlord, a lie that gets out of hand. Private."""
import json, math, os
import bpy
import numpy as np
from mathutils import Vector
import sets, gaz3, finn
from gaz3 import Gaz3, A
from perform import Track, Lips, Performer, hold
from script_demo1 import *


class Scene:
    def __init__(s, lines):
        gaz3.room(px=.98); gaz3.light(); g = s.g = Gaz3("gaz", A["a"]); f = s.f = finn.Finn("finn", finn.FINN); P, Q = g.sz, f.sz
        body = lambda a, **k: Track(**{**dict(pos=(0, 0, 0), yaw=0, fall=0, hips=(0, 0, 0), sway=0, lean=0, twist=0, bend=0, roll=0, head=(0, 0, 0), curl=.25, curlL=.25, curlR=.25, thumb=.2, shrug=0, ftL=0, ftR=0, Lp=(1, .5, -.6), Rp=(-1, .5, -.6), fL=(.12, 0, 0), fR=(-.12, 0, 0)), **k})
        face = lambda **k: Track(**{**dict(open=0, width=1, smile=0, smile_l=0, smile_r=0, pucker=0, up=0, down=0, press=0, side=0, tongue=0, brow_in=0, brow_out=0, brow_l=0, brow_r=0, furrow=0, lid=0, lid_l=0, lid_r=0, low=0, gx=0, gy=0, puff=0), **k})
        # ---- Gaz: everything arrives late and nothing matters
        toast = dict(R=(-.215, -.205, P - .135), Rh=((.45, -.55, .70), (.5, .7, .3))); bite = dict(R=(-.082, -.290, P - .034), Rh=((.62, -.10, .78), (.35, .9, .1)))
        b = body(g, **{**dict(pos=(.345, .02, 0), yaw=-20, bend=10, lean=-6, sway=-2, hips=(0, -.02, -.012), head=(4, 12, -6), shrug=-.4, ftL=18, ftR=-18, curlR=.50, thumb=.5, L=(.265, -.045, P - .300), Lh=((.15, -.1, -1), (-1, 0, 0)), curlL=.28), **toast})
        b.to(2.45, .9, head=(2, -2, -4)).to(3.30, .55, head=(0, -16, 4)).to(4.55, .5, head=(4, -12, -5), shrug=.25).to(5.75, .5, shrug=-.4)
        b.to(7.75, .5, head=(-2, -14, 5)).to(8.35, .5, head=(5, -12, -6), L=(.285, -.14, P - .215), Lh=((.45, -.75, -.1), (0, .1, 1)), curlL=.12).to(9.45, .7, L=(.265, -.045, P - .300), Lh=((.15, -.1, -1), (-1, 0, 0)), curlL=.28).to(10.50, .9, head=(-3, 30, 3))
        b.to(12.20, .6, head=(3, -12, 4)).to(14.9, .25, "out", shrug=.15).to(15.15, .8, head=(11, -18, 7), shrug=-.4).to(15.75, .45, **bite, head=(3, 4, -3)).to(16.38, .5, **toast, head=(2, 16, -6))
        F = face(smile=.35, smile_r=.25, lid_l=.06, brow_in=.55, brow_out=-.15, gx=.05, gy=.0); F.to(2.9, .25, gx=-.1).to(3.25, .20, "out", gx=-.75).to(3.55, .5, brow_l=.7).to(5.2, .5, brow_l=.1, smile=.55).to(7.8, .2, "out", gx=-.7).to(8.2, .6, smile=.7, smile_l=.25, lid=-.06)
        F.to(10.45, .25, "out", gx=.8, smile=.3, smile_l=0, lid=0).to(12.15, .2, "out", gx=-.65).to(12.5, .4, brow_l=.6, smile=.35).to(13.95, .5, gx=-.6, brow_l=.2).to(15.15, .5, gx=-.7, gy=-.7).to(15.72, .2, "out", open=.62, gy=-.1, gx=-.1).to(CRUNCH - .06, .08, "fall", open=0., press=.6)
        for i in range(5): F.to(CRUNCH + .14 + i * .20, .10, open=.16 * (i % 2 == 0), side=.30 * (-1) ** i, puff=.55, press=.3)
        F.to(CRUNCH + .1, .25, gx=.15, smile=.55)
        g.pose(**{k: (tuple(map(tuple, v)) if np.ndim(v) == 2 else tuple(v) if np.ndim(v) else float(v)) for k, v in b.at(0).items() if k not in ("pos", "yaw", "fall")}); mk = lambda e: (lambda n: (gaz3.toast3(p, .088, -10, 12, e), [o for o in bpy.data.objects if o not in n])[1])(set(bpy.data.objects)); p = np.array(g.root.matrix_basis @ Vector(sets.at_(g, "haR", .115))) + gaz3.V(.015, -.030, .060); s.whole, s.eaten = mk(False), mk(True); bpy.context.view_layer.update(); s.hold = hold(g, "haR", s.whole + s.eaten)
        s.pg = Performer(g, b, F, Lips(lines, "gaz", .78), [1.35, 3.0, 5.55, 7.5, 9.2, 12.05, 14.35, 15.45], .52, darts=.03, nod=3.2, breath=.20, seed=2, damp=.5)
        # ---- Finn: everything at once
        up_ = dict(L=(.27, -.20, Q - .06), R=(-.25, -.21, Q - .09), Lh=((.45, -.35, .85), (-.3, -1, .3)), Rh=((-.45, -.45, .75), (.3, -1, .4)), curlL=.10, curlR=.10); low = dict(L=(.215, -.13, Q - .30), R=(-.215, -.13, Q - .30), Lh=((.1, -.6, -.7), (-1, 0, 0)), Rh=((-.1, -.6, -.7), (1, 0, 0)), curlL=.35, curlR=.35)
        plead = dict(L=(.115, -.28, Q - .20), R=(-.17, -.29, Q - .20), Lh=((-.1, -.85, .5), (-.3, .3, 1)), Rh=((.1, -.85, .5), (.3, .3, 1)), curlL=.18, curlR=.18); hair = dict(L=(.300, -.075, Q + .115), R=(-.300, -.075, Q + .115), Lh=((-.22, .02, .97), (-1, 0, -.2)), Rh=((.22, .02, .97), (1, 0, -.2)), curlL=.25, curlR=.25); dead = dict(L=(.175, -.02, Q - .36), R=(-.175, -.02, Q - .36), Lh=((0, 0, -1), (-1, 0, 0)), Rh=((0, 0, -1), (1, 0, 0)), curlL=.0, curlR=.0)
        b = body(f, **{**dict(pos=(-1.25, -.02, 0), yaw=26, lean=16, hips=(0, -.006, -.014), head=(-6, 4, 0), ftL=12, ftR=-12), **low}); b.to(.02, .52, "out", pos=(-.345, .0, 0)).to(.40, .30, "snap", lean=-3, head=(3, 6, 4)).to(.62, .22, "snap", **up_, shrug=.9).to(1.00, .35, **plead, shrug=.3, lean=8, head=(-4, 10, -6)).to(1.55, .25, "snap", head=(5, 6, 5)).to(2.25, .25, "snap", head=(-5, 8, -5), lean=12)
        b.to(5.9, .18, "snap", lean=-6, head=(-3, 4, 0), **up_, shrug=.6).to(6.15, .25, "snap", head=(4, 6, -5)).to(6.55, .25, lean=6, head=(-6, 8, 6)).to(6.95, .22, "snap", **hair, lean=-4, shrug=1.1, head=(-8, 2, 0), yaw=22).to(7.75, .6, **plead, lean=4, head=(0, 12, -4), yaw=26, shrug=0).to(8.8, .5, **low, head=(8, 6, 6), shrug=-.5)
        b.to(10.02, .14, "snap", shrug=1.1, head=(-4, 22, 0), lean=-4, hips=(0, -.006, .004)).to(10.72, .1, hips=(0, -.006, -.014)).to(10.85, .22, "snap", **plead, lean=12, head=(-2, 4, 8), yaw=26).to(11.35, .25, "snap", head=(4, 14, -4)).to(12.2, .4, **low, shrug=.7, head=(0, 12, 0), lean=2)
        b.to(13.95, .30, yaw=0, head=(0, 0, 0)).to(14.32, .16, "snap", **dead, shrug=.2, lean=0, ftL=6, ftR=-6, head=(-3, 0, 0), fL=(.075, 0, 0), fR=(-.075, 0, 0), hips=(0, 0, .0)).to(14.56, .46, "fall", fall=55).to(THUD, .10, "out", fall=51).to(THUD + .10, .12, "fall", fall=55)
        F = face(smile=-.25, brow_in=.9, lid=-.30, open=.12, gx=.35, gy=-.1); F.to(.5, .1, lid=-.40, brow_out=.5).to(2.85, .4, smile=-.2, open=.10).to(5.85, .14, "out", lid=-.45, brow_in=1.2, brow_out=.9, open=.28, gx=.15).to(6.6, .2, furrow=.2, down=.4, width=1.15).to(7.75, .4, open=.34, width=.95, down=.2).to(8.9, .5, open=.12, lid=-.1, brow_in=1.3, brow_out=0, smile=-.6)
        F.to(10.0, .08, "out", lid=-.5, brow_in=1.2, brow_out=1.1, open=.2, gx=.75, smile=0).to(10.75, .2, "out", gx=.2, width=1.2, down=.4).to(11.5, .1, "out", gx=.7).to(11.9, .1, "out", gx=.1).to(12.2, .2, open=.05, down=0, width=1, gx=.4).to(13.95, .12, "out", gx=0, lid=-.2, brow_out=.4).to(14.30, .10, "out", lid=.94, low=.1, open=.22, tongue=1.3, side=.35, brow_in=.3, brow_out=.2, smile=0, width=.95)
        F.to(16.30, .14, "out", lid_l=-.52, brow_l=.9, gx=.85).to(16.78, .10, "out", lid_l=0, brow_l=0)
        s.pf = Performer(f, b, F, Lips(lines, "finn", 1.05), [1.9, 3.3, 4.9, 8.25, 9.5, 12.5, 13.55], .17, darts=.07, nod=5.5, breath=.55, seed=5)
        c = bpy.data.cameras.new("c"); c.sensor_fit = "VERTICAL"; s.cam = bpy.data.objects.new("c", c); bpy.context.scene.collection.objects.link(s.cam); bpy.context.scene.camera = s.cam; c.dof.use_dof = True

    def camera(s, t):
        a, k = [q for q in SHOTS if q[0] <= t][-1]; u = t - a; hf, hg = s.f.headpiv.matrix_world.translation, s.g.headpiv.matrix_world.translation
        if k == "two": loc, to, fov, st = (.02, -3.05 + .03 * u, .98), (.012, 0, .785 + .01 * u), 37.5, 2.8
        if k == "gaz": loc, to, fov, st = (-.20, -2.05 + .05 * u, 1.02), (.32, 0, .965), 28.5 - .55 * u, 2.4
        if k == "finn": z = .9 * max(0., min(1., (u - .9) / .25)) if a < 8 else .5 * u; loc, to, fov, st = (.22, -2.05, 1.06), (-.35, 0, 1.035), 30 - 2.6 * z, 2.4
        if k == "wide": loc, to, fov, st = (.04, -3.25, .92), (.012, 0, .68), 37.5 - .25 * u, 2.4
        shake = .010 * math.exp(-max(0, t - THUD) * 9) * math.sin((t - THUD) * 75) if t > THUD else 0; L, T = Vector(loc), Vector(to) + Vector((.004 * math.sin(t * 1.3), 0, .004 * math.sin(t * 1.7) + shake))
        s.cam.location = L; s.cam.rotation_euler = (T - L).to_track_quat("-Z", "Y").to_euler(); s.cam.data.angle = math.radians(fov); s.cam.data.dof.focus_distance = (T - L).length - .12; s.cam.data.dof.aperture_fstop = st

    def frame(s, t):
        for o in s.whole: o.hide_render = t >= CRUNCH
        for o in s.eaten: o.hide_render = t < CRUNCH
        s.pg.frame(t); s.pf.frame(t); s.hold(); bpy.context.view_layer.update(); s.camera(t)
