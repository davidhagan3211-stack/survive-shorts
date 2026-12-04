"""Keyed movers (2026-12-04, tiny_max): props that drive along waypoints, shared by the renderer (the prop) and the
motion system (a character riding it), so both use exactly the same position at every frame. Pure Python.

keys: [[t, x, y, z, yaw_deg], ...] (seconds, metres, degrees). Between two keys the mover eases out of one waypoint
and into the next (a robot vacuum: drive, stop, turn, drive). Yaw takes the short way round.
"""
import math


def _smoother(u):
    u = max(0.0, min(1.0, u))
    return u * u * u * (u * (u * 6 - 15) + 10)


def _wrap(a):
    return (a + 180.0) % 360.0 - 180.0


def mover_at(keys, t):
    """-> (x, y, z, yaw_deg) at time t. A key with a 6th element "via" is passed through without stopping: the
    mover eases out of the previous stop key and into the next one, at constant pace through the vias between."""
    if t <= keys[0][0]:
        return tuple(keys[0][1:5])
    if t >= keys[-1][0]:
        return tuple(keys[-1][1:5])
    stops = [i for i, k in enumerate(keys) if not (len(k) > 5 and k[5] == "via")]
    if stops[0] != 0:
        stops.insert(0, 0)
    if stops[-1] != len(keys) - 1:
        stops.append(len(keys) - 1)
    for i0, i1 in zip(stops, stops[1:]):
        t0, t1 = keys[i0][0], keys[i1][0]
        if t0 <= t <= t1:
            tt = t0 + (t1 - t0) * _smoother((t - t0) / max(1e-6, t1 - t0)) if i1 > i0 + 1 else t
            for a, b in zip(keys[i0:i1], keys[i0 + 1:i1 + 1]):
                if a[0] <= tt <= b[0]:
                    k = (tt - a[0]) / max(1e-6, b[0] - a[0])
                    if i1 == i0 + 1:
                        k = _smoother(k)
                    return (a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k, a[3] + (b[3] - a[3]) * k,
                            a[4] + _wrap(b[4] - a[4]) * k)
    return tuple(keys[-1][1:5])


def local_to_world(keys, t, off):
    """A point fixed on the mover (local x right, y forward, z up, metres) -> world (x, y, z) at time t."""
    x, y, z, yaw = mover_at(keys, t)
    th = math.radians(yaw)
    # the rig's convention (motion.fwd_of / right_of): yaw 0 faces -y; objects are modelled facing -y
    fx, fy = math.sin(th), -math.cos(th)
    rx, ry = -math.cos(th), -math.sin(th)
    return (x + rx * off[0] + fx * off[1], y + ry * off[0] + fy * off[1], z + off[2])
