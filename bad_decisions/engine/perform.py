"""The performance system: keyed acting with real easing, lip shapes from phoneme times, and the small life every actor needs
(breath, blinks, eye darts, nods on stressed words). Times in seconds; everything works for any voice and any actor."""
import math
import numpy as np

EASE = dict(soft=lambda u: u * u * (3 - 2 * u), out=lambda u: 1 - (1 - u) ** 3, fall=lambda u: u ** 2.4, snap=lambda u: (lambda q: 1 + 2.4 * (q - 1) ** 3 + 1.4 * (q - 1) ** 2)(u ** 1.8), lin=lambda u: u)


class Track:
    """to(start, seconds, ease, channel=value ...): every move starts from wherever the actor is, so moves may overlap"""
    def __init__(s, **base): s.base = {k: np.asarray(v, float) for k, v in base.items()}; s.ev = []

    def to(s, t, d, ease="soft", **kw):
        for k in kw: assert k in s.base, k
        d = d * 1.45 if ease == "snap" else d                          # fast, but the eye must see 2-3 frames of travel
        s.ev.append((t, d, EASE[ease], {k: np.asarray(v, float) for k, v in kw.items()})); return s

    def at(s, t):
        o = dict(s.base)
        for t0, d, e, kw in s.ev:
            if t > t0:
                u = e(min(1., (t - t0) / max(d, 1e-6)))
                for k, v in kw.items(): o[k] = o[k] + (v - o[k]) * u
        return o


# lips: open, width, pucker, press, bite (lower lip under the teeth), tongue
VIS = {}
for ph, v in {"ɑaæʌɐ": (.80, 1.04, 0, 0, 0, 0), "ɒɔO": (.66, .80, .45, 0, 0, 0), "eɛəɜAᵊ": (.46, 1.10, 0, 0, 0, 0), "iɪIj": (.28, 1.28, 0, 0, 0, 0), "oʊQ": (.44, .72, .75, 0, 0, 0), "uʉwW": (.20, .62, 1., 0, 0, 0), "Y": (.5, .8, .5, 0, 0, 0),
              "mbp": (0, .98, .05, 1., 0, 0), "fv": (.10, 1.06, 0, .15, 1., 0), "θð": (.22, 1.04, 0, 0, 0, .9), "ln": (.28, 1.05, 0, 0, 0, .6), "tdszT": (.16, 1.14, 0, 0, 0, .2), "ʃʒʧʤ": (.20, .76, .65, 0, 0, 0), "ɹr": (.24, .80, .50, 0, 0, 0), "kɡŋhxɾ": (.26, 1.02, 0, 0, 0, 0)}.items():
    for c in ph: VIS[c] = np.array(v)
KEYS = ("open", "width", "pucker", "press", "bite", "tongue"); REST = np.array([0, 1., 0, 0, 0, 0])


class Lips:
    def __init__(s, lines, who, size=1.):
        s.size, s.seg, s.stress, s.span = size, [], [], []
        for L in lines.values():
            if L["who"] != who: continue
            T = L["at"]; s.span.append((T, T + L["dur"])); last = None; nxt = False
            for ph, a, b in L["ph"]:
                if ph in "ˈˌ":  # the stress mark owns part of the sound that follows
                    nxt = nxt or ph == "ˈ"; last = a if last is None else last; continue
                if ph == "ː" and s.seg: s.seg[-1][1] = T + b; continue
                if ph in VIS:
                    a0 = last if last is not None else a; s.seg.append([T + a0, T + b, VIS[ph]])
                    if nxt and VIS[ph][0] > .25: s.stress.append(T + (a0 + b) / 2); nxt = False
                last = None

    def at(s, t):
        """blend with the neighbours (real mouths prepare the next sound); closed lips and f/v always win their moment"""
        w0, acc, w = .55 if any(a - .08 < t < b + .12 for a, b in s.span) else 1.2, REST * 0, 0.; acc = REST * w0 * .35; w = w0 * .35; lock = 0
        for a, b, v in s.seg:
            d = max(a - t - .012, t - b, 0) if not a <= t <= b else 0
            if d > .14: continue
            k = math.exp(-(d / .038) ** 2) * (1.0 + 2.2 * (v[3] > .5 or v[4] > .5)); acc = acc + v * k; w += k
            if v[3] > .5: lock = max(lock, math.exp(-(max(a - t, t - b, 0) / .018) ** 2))
        o = acc / w; o[0] = o[0] * s.size * (1 - lock); o[3] = max(o[3], lock) ; return dict(zip(KEYS, o))

    def talking(s, t): return any(a < t < b for a, b in s.span)

    def nod(s, t): return sum(math.exp(-((t - q - .03) / (.07 if t < q + .03 else .16)) ** 2) for q in s.stress)


class Performer:
    """actor + its tracks; frame(t) poses body and face"""
    def __init__(s, actor, body, face, lips, blinks, blink_len, darts=0., nod=4., breath=.25, seed=1, damp=1.):
        s.a, s.body, s.face, s.lips, s.blinks, s.bl, s.nod, s.breath, s.damp, s.seed = actor, body, face, lips, blinks, blink_len, nod, breath, damp, seed
        r = np.random.default_rng(seed); s.darts = [(t, r.normal(0, 1, 2) * darts) for t in np.arange(0, 60, .1) if r.random() < .16] or [(0, np.zeros(2))]

    def frame(s, t):
        b, f = s.body.at(t), s.face.at(t); a = s.a; br = math.sin(t * 2 * math.pi * s.breath + s.seed); n = s.lips.nod(t); w = lambda k, q: math.sin(t * k + q * s.seed)
        b["shrug"] = b["shrug"] + .10 * br; b["bend"] = b["bend"] + .7 * br; h = b["head"] + np.array([s.nod * n + .5 * br, 1.0 * w(.9, 2), .9 * w(.7, 3)]); b["head"] = h
        for K in "LR": b[K] = b[K] + np.array([0, 0, .004 * br - .010 * n * s.nod / 4])
        k = {q: (float(v) if v.ndim == 0 else tuple(map(tuple, v)) if v.ndim == 2 else tuple(v)) for q, v in b.items()}; yaw, fall, pos = k.pop("yaw"), k.pop("fall"), k.pop("pos")
        from mathutils import Matrix, Vector
        a.root.matrix_basis = Matrix.Translation(Vector(pos)) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Translation(Vector((0, .07, 0))) @ Matrix.Rotation(-math.radians(fall), 4, "X") @ Matrix.Translation(Vector((0, -.07, 0))); a.pose(**k)
        p = {q: float(v) for q, v in f.items()}; m = s.lips.at(t); talk = min(1., m["open"] * 3 + m["press"] + m["pucker"])
        p["open"] = max(p["open"] * (1 - .85 * talk) + m["open"], 0) if s.lips.talking(t) else max(p["open"], m["open"]); p["width"] *= m["width"]; p["pucker"] += m["pucker"]; p["press"] = max(p["press"] * (1 - talk), m["press"]); p["tongue"] = max(p["tongue"], m["tongue"]); p["up"] += .3 * m["bite"]; p["open"] *= 1 - .6 * m["press"]
        p["brow_in"] += .22 * n * s.damp; p["brow_out"] += .22 * n * s.damp
        d = [q for u, q in s.darts if u <= t]; d = d[-1] if d else np.zeros(2); p["gx"] += d[0]; p["gy"] += d[1] * .6
        l0 = a.c.get("lid0", 0)                                                     # blinks: down fast, up slower; Gaz takes his time
        for q in s.blinks:
            u = (t - q) / s.bl
            if 0 < u < 1:
                c = EASE["soft"](min(1, u / .35)) if u < .45 else 1 - EASE["soft"]((u - .45) / .55)
                for e in ("lid_l", "lid_r"): p[e] = p[e] + (1.0 - l0 - p["lid"] - p[e]) * c
                p["low"] += .15 * c
        a.face.set(**p); return p


def hold(actor, bone, objs):
    """glue objects to a bone of the current pose; call the returned function every frame"""
    from mathutils import Matrix
    M = lambda: actor.root.matrix_basis @ Matrix(actor.M[bone].tolist()); inv = M().inverted(); rest = [o.matrix_world.copy() for o in objs]
    def go():
        for o, r in zip(objs, rest): o.matrix_world = M() @ inv @ r
    return go
