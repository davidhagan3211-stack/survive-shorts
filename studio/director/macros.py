"""Story-event macros: one board line -> a coordinated performance of library movements (body + face + eyes +
props + sound on shared timing). Each returns primitive actions [act, t0, t1, params]. Listed in the catalogue."""


def pick_up(t0, t1, p):
    d = t1 - t0
    prop = p["prop"]
    return [["look", t0, None, {"at": f"prop:{prop}"}],
            ["crouch", t0 + 0.05 * d, t0 + 0.62 * d, {"depth": p.get("depth", 0.48), "down": max(6, int(0.35 * d * 30))}],
            ["grab", t0 + 0.08 * d, t0 + 0.9 * d, {"prop": prop, "hand": p.get("hand", "R"), "arrive": 0.55}],
            ["rise", t0 + 0.62 * d, t1, {}],
            ["look", t0 + 0.75 * d, None, {"at": None}]]


def look_around(t0, t1, p):
    d = t1 - t0
    a = p.get("angle", 70)
    return [["look", t0, None, {"rel": -a}], ["look", t0 + 0.38 * d, None, {"rel": a}], ["look", t0 + 0.8 * d, None, {"rel": 0}],
            ["face", t0, None, {"face": p.get("face", "scared")}]]


def celebrate(t0, t1, p):
    return [["face", t0, None, {"face": "joy"}], ["jump", t0, t1, {"times": p.get("times", 2), "height": p.get("height", 0.22)}],
            ["fists_up", t0, t1, {}], ["sfx", t0 + 0.1, None, {"s": "joy"}]]


def push(t0, t1, p):
    d = t1 - t0
    return [["push_hands", t0, t1, {"prop": p["prop"]}],
            ["walk", t0 + 0.25 * d, t1, dict({"to": p["to"], "stride": 0.32, "lean": 0.35}, **({"face": p["face"]} if "face" in p else {}))],
            ["face", t0, None, {"face": "strain"}]]


def pull(t0, t1, p):
    d = t1 - t0
    return [["push_hands", t0, t1, {"prop": p["prop"]}], ["back", t0 + 0.25 * d, t1, {"to": p["to"]}], ["face", t0, None, {"face": "strain"}]]


def trip_fall(t0, t1, p):
    """Lose balance forward, fail to recover, land on hands and knees, react."""
    d = t1 - t0
    return [["face", t0, None, {"face": "surprised"}], ["flail", t0, t0 + 0.45 * d, {}],
            ["fall_forward", t0, t0 + 0.8 * d, {"impact": 0.6}], ["catch_fall", t0 + 0.3 * d, t1, {}],
            ["face", t0 + 0.5 * d, None, {"face": "wince"}], ["dazed", t0 + 0.65 * d, t1, {}]]


MACROS = {"pick_up": pick_up, "look_around": look_around, "celebrate": celebrate, "push": push, "pull": pull, "trip_fall": trip_fall}


def expand(who, act, t0, t1, p):
    out = MACROS[act](t0, t1 if t1 is not None else t0 + 1.0, p)
    return [[who] + x for x in out]
