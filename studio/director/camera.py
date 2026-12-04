"""Shot library. A storyboard shot = {"t": [a, b], "type": ..., "on": anchor, ...}; each shot gets its own camera and a
timeline marker, so cuts are frame exact.

Types (vertical 9:16): wide, full, medium, close, xclose, insert, low, high, ots, pov, track, fixed.
Common keys: on (anchor: "nina.head" | "nina.chest" | "nina.root" | "nina.torch" | "plow" | [x,y,z]),
  az (deg around the subject, 0 = in front of her face, + = toward her left), dist, height, lens, aim_dz,
  look (anchor the camera looks at, default = on), move: push | pull | orbit | crane_up | crane_down | none,
  amount, rack: anchor to pull focus to (over the shot, at 'rack_at' 0..1), fstop, handheld (0..2),
  follow (0..1: how much the camera follows the subject's travel, default 1 for track, 0.5 others),
  shake_on: [event types] (impact, smack, step) - camera kicks on those events.
"""
import math
from mathutils import Vector, Quaternion
from sk.util import smooth, smoother, ease_out, lerp, clamp, n1, fbm

PRESETS = {
    "wide":   dict(dist=5.5, height=1.6, lens=24, on="nina.chest", aim_dz=0.0, fstop=5.6),
    "full":   dict(dist=3.0, height=1.05, lens=30, on="nina.chest", aim_dz=-0.15, fstop=3.2),
    "medium": dict(dist=1.9, height=1.30, lens=35, on="nina.chest", aim_dz=0.12, fstop=2.4),
    "close":  dict(dist=1.0, height=1.50, lens=50, on="nina.head", aim_dz=-0.03, fstop=2.0),
    "xclose": dict(dist=0.62, height=1.50, lens=60, on="nina.head", aim_dz=0.0, fstop=2.0),
    "insert": dict(dist=0.55, height=1.20, lens=55, on="nina.torch", aim_dz=0.0, fstop=2.4),
    "low":    dict(dist=2.3, height=0.32, lens=24, on="nina.chest", aim_dz=0.25, fstop=2.8),
    "high":   dict(dist=2.6, height=3.4, lens=28, on="nina.chest", aim_dz=-0.2, fstop=4.0),
    "ots":    dict(dist=0.9, height=0.12, lens=32, on="nina.head", fstop=3.2),
    "pov":    dict(dist=0.0, height=0.0, lens=24, on="nina.head", fstop=5.6),
    "track":  dict(dist=2.6, height=1.0, lens=32, on="nina.chest", aim_dz=0.0, fstop=2.8, follow=1.0),
    "fixed":  dict(lens=28, fstop=4.0),
}


def smooth_track(vals, rad):
    """Centered moving average of a list of Vectors (camera stability)."""
    out = []
    n = len(vals)
    for i in range(n):
        a, b = max(0, i - rad), min(n, i + rad + 1)
        s = Vector((0, 0, 0))
        for v in vals[a:b]:
            s += v
        out.append(s / (b - a))
    return out


def plan_shot(shot, f0, f1, anchor, yaw_of, ground, events):
    """Returns {frame: (pos, target, focus_dist, lens, fstop, roll)} for one shot."""
    sp = dict(PRESETS[shot["type"]])
    sp.update({k: v for k, v in shot.items() if k not in ("t",)})
    typ = shot["type"]
    on = sp.get("on", "nina.chest")
    look_at = sp.get("look", on)
    frames = list(range(f0, f1 + 1))
    follow = sp.get("follow", 1.0 if typ == "track" else 0.5)
    subj = [anchor(on, f) for f in frames]
    sm = smooth_track(subj, 8)
    # 'follow' < 1: the camera base drifts less than the subject (it pans to keep her rather than dollying)
    base0 = sm[0]
    bases = [base0.lerp(s, follow) for s in sm]
    yaws = [yaw_of(f) for f in frames]
    yaw0 = sum(yaws) / len(yaws) if sp.get("az_lock", True) else None
    out = {}
    move, amount = sp.get("move", "none"), sp.get("amount", None)
    hh = sp.get("handheld", 1.0)
    shake_ev = [e for e in events if e["type"] in sp.get("shake_on", ["impact", "smack"]) and f0 <= e["f"] <= f1]
    for i, f in enumerate(frames):
        u = (f - f0) / max(1, f1 - f0)
        k = smoother(u)
        th = yaw0 if yaw0 is not None else yaws[i]
        az = math.radians(sp.get("az", 0))
        dist, hgt, lens = sp.get("dist", 2), sp.get("height", 1.2), sp.get("lens", 30)
        if move == "push":
            dist *= lerp(1.0, 1 - (amount or 0.3), k)
        elif move == "pull":
            dist *= lerp(1.0, 1 + (amount or 0.4), k)
        elif move == "orbit":
            az += math.radians((amount or 30) * k)
        elif move == "crane_up":
            hgt += (amount or 1.2) * k
        elif move == "crane_down":
            hgt -= (amount or 1.0) * k
        elif move == "zoom":
            lens *= lerp(1.0, 1 + (amount or 0.5), ease_out(u))
        fwd = Vector((math.sin(th + az), -math.cos(th + az), 0))
        side = Vector((-fwd.y, fwd.x, 0))
        tgt = anchor(look_at, f) if look_at != on else bases[i].copy()
        if look_at == on:
            tgt = tgt.lerp(subj[i], 0.35)
        tgt = tgt + Vector((0, 0, sp.get("aim_dz", 0.0)))
        if typ == "ots":
            head = sm[i]
            ff = Vector((math.sin(th), -math.cos(th), 0))
            rt = Vector((-math.cos(th), -math.sin(th), 0))
            sd = sp.get("side", 1)                    # 1 = over her right shoulder
            pos = head - ff * dist + rt * 0.42 * sd + Vector((0, 0, hgt))
            tgt = anchor(look_at, f) if look_at != on else head + ff * 20
        elif typ == "pov":
            head = subj[i]
            ff = Vector((math.sin(yaws[i]), -math.cos(yaws[i]), 0))
            pos = head + ff * sp.get("ahead", 0.14) + Vector((0, 0, sp.get("eye_dz", 0.02)))     # (2026-12-04) "ahead": clear a big head
            tgt = anchor(look_at, f) if look_at != on else head + ff * 10
        elif typ == "fixed":
            pos = Vector(sp["pos"])
            tgt = anchor(look_at, f) + Vector((0, 0, sp.get("aim_dz", 0.0)))
        else:
            gp = Vector((bases[i].x, bases[i].y, 0))
            pos = gp + fwd * dist + side * sp.get("dx", 0.0)
            pos.z = ground(pos.x, pos.y) + hgt
            if sp.get("rel"):                         # (2026-12-04) height above HIS feet (on a table, on a moving vacuum)
                pos.z = bases[i].z - sp.get("ref_h", 1.05) + hgt
        # never under the snow
        pos.z = max(pos.z, ground(pos.x, pos.y) + 0.12)
        # handheld breathing + event kicks
        noise = Vector((fbm(f / 22, 1), fbm(f / 25, 2), fbm(f / 19, 3))) * 0.008 * hh
        shake = Vector((0, 0, 0))
        for e in shake_ev:
            d = f - e["f"]
            if 0 <= d < 18:
                amp = {"impact": 0.05, "smack": 0.02, "step": 0.008}.get(e["type"], 0.02) * e.get("strength", 1.0)
                shake += Vector((n1(f * 0.9, 11), n1(f * 0.9, 12), n1(f * 0.9, 13))) * amp * math.exp(-d / 3.5)
        pos = pos + noise + shake
        tgt = tgt + shake * 0.6
        fd = (anchor(sp.get("focus", on), f) - pos).length
        if "rack" in sp:
            r0 = sp.get("rack_at", 0.5)
            kr = smooth((u - r0) / 0.15)
            fd = lerp(fd, (anchor(sp["rack"], f) - pos).length, kr)
        out[f] = (pos, tgt, fd, lens, sp.get("fstop", 2.8), 0.012 * n1(f / 30, 4) * hh + math.radians(sp.get("roll", 0)))
    return out
