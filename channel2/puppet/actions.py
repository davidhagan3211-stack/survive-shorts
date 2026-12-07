"""Reusable motion for the cut-out hero (feasibility test, 2026-12-07).

- Keys: a list of (time, pose-dict, ease) blended per number (tuples per element), so any pose can follow any pose.
- Procedural layers on top of keys: walk cycle with planted feet, automatic blinks, chewing, trembling, flailing.
- Poses use hand/foot TARGETS relative to the hip (IK), so a hand can reach a world object (to_local).
"""
import math

from rig import HIP_H, rot

STAND = dict(lean=0.0, rot=0.0, head=0.0, ff=(26, 212), fb=(-26, 212), hf=(46, 30), hb=(-50, 28),
             look=(0.2, 0.0), sx=1.0, sy=1.0, foot_ang=(0.0, 0.0))


def ease(u, kind="io"):
    u = max(0.0, min(1.0, u))
    if kind == "lin":
        return u
    if kind == "in":
        return u * u
    if kind == "out":
        return 1 - (1 - u) ** 2
    if kind == "back":                     # overshoot then settle (pops, landings)
        s = 1.8; u -= 1
        return u * u * ((s + 1) * u + s) + 1
    if kind == "snap":                     # very fast out
        return 1 - (1 - u) ** 4
    return u * u * (3 - 2 * u)


def _mix(a, b, u):
    if isinstance(a, tuple):
        return tuple(x + (y - x) * u for x, y in zip(a, b))
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a + (b - a) * u
    return b if u >= 0.5 else a


def keyed(keys, t):
    """keys: [(t, {..}, ease)], each dict only lists what changes; values hold until changed."""
    keys = sorted(keys, key=lambda k: k[0])
    state = dict(STAND)
    prev = dict(state)
    for i, (tk, pk, ek) in enumerate(keys):
        target = dict(state); target.update(pk)
        if t <= tk:
            t0 = keys[i - 1][0] if i else tk
            u = 1.0 if tk == t0 else ease((t - t0) / (tk - t0), ek)
            return {k: _mix(state.get(k, target[k]), target[k], u) for k in target}
        state = target
        prev = state
    return dict(prev)


# ---------------------------------------------------------------- procedural layers
def walk(t, stride=92, period=0.72, lift=34):
    """Feet relative to the hip for a walk where the planted foot does not slide.
    Returns (ff, fb, bob, arm swing, speed in units/s)."""
    speed = 2 * stride / period
    out = []
    for ph0 in (0.0, 0.5):
        ph = (t / period + ph0) % 1.0
        if ph < 0.5:                                         # stance: the foot moves back at exactly body speed
            x = stride / 2 - stride * (ph / 0.5); y = 212
        else:                                                # swing: forward with a lift
            u = (ph - 0.5) / 0.5
            x = -stride / 2 + stride * ease(u); y = 212 - lift * math.sin(math.pi * u)
        out.append((x + (6 if ph0 == 0 else -6), y))
    k = math.sin(2 * math.pi * t / period)
    bob = -6 * abs(math.cos(2 * math.pi * t / period))
    return out[0], out[1], bob, k, speed


def blink(t, seed=0.0, every=2.6):
    ph = (t + seed) % every
    return 1.0 if ph < 0.06 else (0.5 if ph < 0.1 else 0.0)


def flail(t, amp=1.0):
    """Windmilling arms (hand targets) for losing balance."""
    a = 2 * math.pi * 2.6 * t
    hf = (40 + 120 * math.cos(a) * amp, -190 + 110 * math.sin(a) * amp)
    hb = (-40 + 120 * math.cos(a + 2.2) * amp, -190 + 110 * math.sin(a + 2.2) * amp)
    return hf, hb


def to_local(p, s, world):
    """World point -> puppet-local (for IK targets on world objects)."""
    f = p.get("facing", 1); sx, sy = p.get("sx", 1.0), p.get("sy", 1.0)
    q = ((world[0] - p["x"]) / (s * sx * f), (world[1] - p["y"]) / (s * sy))
    return rot(q, -p.get("rot", 0.0))


def hip_y(ground, s, bob=0.0):
    return ground - (HIP_H + bob) * s
