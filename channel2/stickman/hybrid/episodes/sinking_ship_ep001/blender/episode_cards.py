"""Writes episode_cards.json (the stickman acting for the full episode v2) from the shot timing.
    python3 episode_cards.py            -> episode_cards.json (then: node cards.mjs episode_cards.json cards)
Poses: angles in degrees from straight down (+ = toward the facing side), as stickfig.js. Expressions switch at keys.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(os.path.join(HERE, "episode_shots.json")))
FPS = S["fps"]
N = {s["n"]: round((s["b"] - s["a"]) * FPS) for s in S["shots"]}

MUM = {"name": "MUM", "h": 0.98, "hr": 1.02, "shirt": "#e0567f", "body": "bean", "hair": "pony"}
CROWD = ["#c0392b", "#2e86de", "#8e44ad", "#27ae60", "#d35400", "#7f8c8d", "#f39c12"]


def P(lean=0, aN=(10, 4), aF=(-8, -3), lN=(6, 1), lF=(-6, -1), air=None):
    p = {"lean": lean, "armN": list(aN), "armF": list(aF), "legN": list(lN), "legF": list(lF)}
    if air:
        p["air"] = air
    return p


STAND = P()
SCARED_UP = P(-4, (128, 150), (-128, -150), (10, 2), (-10, -2))
RUN = P(15, (62, 150), (-55, -15), (72, 8), (-38, -100))
RUN2 = P(15, (-50, -20), (60, 140), (-30, -90), (70, 10))
SIT = P(-3, (30, 82), (24, 76), (90, 4), (86, 0))
C = {}


def card(name, shot, ch, keys, face=1, view="side", px=1):
    C[name] = {"ch": ch, "view": view, "face": face, "px": px, "frames": N[shot],
               "keys": [{"f": f, "pose": p, "expr": e} for f, p, e in keys]}


n = N[1]   # thrown awake: asleep sitting -> flung up (arms over head) -> lands crouched, staring at the jet
card("e1_hero", 1, "HERO", [(0, P(-22, (120, 150), (-110, -140), (80, 20), (60, -10), 0.05), "scared"),
                            (6, P(-18, (140, 160), (-130, -150), (70, 30), (40, -20), 0.12), "surprised"),
                            (14, P(-10, (150, 170), (-140, -160), (40, -10), (-20, -40), 0.2), "scared"),
                            (26, P(-14, (80, 120), (60, 100), (30, -40), (-10, -50)), "scared"),
                            (n - 1, P(-16, (85, 125), (62, 104), (30, -40), (-10, -50)), "scared")], face=1)
n = N[3]   # pulls the handle, feet braced, leaning back
card("e3_hero", 3, "HERO", [(0, P(-6, (70, 85), (64, 80), (14, 2), (-14, -2)), "worried"),
                            (20, P(-22, (82, 90), (78, 88), (26, 4), (-30, -6)), "angry"),
                            (40, P(-16, (80, 86), (76, 84), (22, 2), (-26, -4)), "angry"),
                            (60, P(-24, (84, 92), (80, 90), (28, 4), (-32, -6)), "scared"),
                            (n - 1, P(-10, (40, 60), (30, 50), (14, 2), (-14, -2)), "worried")], face=1)
n = N[4]   # lets go, stands still in the rising water: decision
card("e4_hero", 4, "HERO", [(0, P(-4, (40, 60), (30, 50), (8, 2), (-8, -2)), "worried"),
                            (30, P(0, (24, 12), (-22, -10), (8, 2), (-8, -2)), "angry"),
                            (n - 1, P(0, (26, 14), (-24, -12), (8, 2), (-8, -2)), "angry")], face=-1, view="front")
n = N[5]   # water at the neck: chin up, arms floating
card("e5_hero", 5, "HERO", [(0, P(-6, (60, 100), (-60, -100), (10, 2), (-10, -2)), "scared"),
                            (50, P(-10, (70, 110), (-70, -110), (12, 2), (-12, -2)), "scared"),
                            (n - 1, P(-8, (66, 104), (-66, -104), (10, 2), (-10, -2)), "worried")], face=1, view="front")
n = N[6]   # door drifts open; reach, rip the map off
card("e6_hero", 6, "HERO", [(0, P(-4, (30, 60), (20, 40), (8, 2), (-8, -2)), "worried"),
                            (30, P(12, (92, 88), (40, 60), (14, 2), (-10, -2)), "surprised"),
                            (54, P(8, (96, 90), (40, 60), (14, 2), (-10, -2)), "angry"),
                            (66, P(-8, (20, 130), (30, 50), (10, 2), (-10, -2)), "angry"),
                            (n - 1, P(-6, (18, 128), (30, 50), (10, 2), (-10, -2)), "angry")], face=-1)
n = N[7]   # wading out into the red corridor, map in hand
card("e7_hero", 7, "HERO", [(0, P(6, (-26, -10), (40, 70), (26, 6), (-22, -40)), "worried"),
                            (12, P(6, (30, 60), (-20, -8), (-18, -30), (24, 4)), "worried"),
                            (24, P(6, (-26, -10), (40, 70), (26, 6), (-22, -40)), "worried"),
                            (n - 1, P(6, (30, 60), (-20, -8), (-18, -30), (24, 4)), "worried")], face=-1)
n = N[8]   # the tilt: staggers, grabs the handrail
card("e8_hero", 8, "HERO", [(0, P(4, (-20, -8), (30, 60), (20, 4), (-18, -30)), "worried"),
                            (14, P(-18, (110, 100), (-60, -40), (30, 0), (-34, -10)), "scared"),
                            (30, P(-24, (96, 90), (-80, -60), (34, 0), (-38, -10)), "scared"),
                            (n - 1, P(-20, (98, 92), (-70, -50), (32, 0), (-36, -10)), "scared")], face=1)
n = N[9]   # the crush at the main stairs
for i, col in enumerate(CROWD):
    ch = {"name": f"P{i}", "h": 0.92 + 0.12 * ((i * 37) % 5) / 4, "hr": 1.0 + 0.06 * (i % 3), "shirt": col, "body": "bean",
          "hair": ["none", "pony", "tuft", "curl"][i % 4]}
    up = P(-4 + 3 * (i % 3), (128 - 10 * (i % 3), 150), (-120 + 8 * (i % 2), -150), (10, 2), (-10, -2))
    push = P(14, (90, 100), (70, 90), (20, 2), (-24, -10))
    card(f"e9_p{i}", 9, ch, [(0, up if i % 2 else push, "scared"), (10 + i, push if i % 2 else up, "scared"),
                              (n - 1, up if i % 2 else push, "scared")], face=1 if i % 2 else -1)
card("e9_off", 9, "OFF_A", [(0, P(-4, (150, 170), (-20, -40), (10, 2), (-10, -2)), "angry"),
                            (n - 1, P(-6, (160, 178), (-24, -44), (10, 2), (-10, -2)), "angry")], face=-1)
card("e9_hero", 9, "HERO", [(0, P(0, (30, 70), (-10, -4), (8, 2), (-8, -2)), "worried"),
                            (n - 1, P(-6, (34, 72), (-10, -4), (8, 2), (-8, -2)), "confused")], face=1)
n = N[11]  # stops dead: hears crying, head turns back
card("e11_hero", 11, "HERO", [(0, P(12, (62, 150), (-55, -15), (60, 8), (-30, -90)), "worried"),
                              (10, P(-8, (20, 40), (-14, -10), (12, 2), (-12, -2)), "surprised"),
                              (n - 1, P(-8, (22, 42), (-14, -10), (12, 2), (-12, -2)), "surprised")], face=-1)
n = N[12]  # the trapped kid pounds the door
card("e12_kid", 12, "KID", [(f, P(6, (130 if f % 12 < 6 else 100, 160 if f % 12 < 6 else 120),
                                   (110 if f % 12 < 6 else 135, 140 if f % 12 < 6 else 165), (10, 2), (-10, -2)),
                             "sad") for f in range(0, n, 6)] + [(n - 1, P(6, (120, 150), (120, 150), (10, 2), (-10, -2)), "sad")],
     face=1)
n = N[13]  # pushes the uphill door: it lifts, slams back
card("e13_hero", 13, "HERO", [(0, P(8, (150, 170), (140, 165), (20, 0), (-24, -6)), "angry"),
                              (24, P(4, (172, 178), (165, 178), (16, 0), (-20, -4)), "angry"),
                              (40, P(14, (120, 140), (110, 130), (24, 0), (-28, -10)), "scared"),
                              (n - 1, P(10, (140, 160), (130, 150), (20, 0), (-24, -6)), "worried")], face=1)
n = N[14]  # braces, eyes up, waits for the roll
card("e14_hero", 14, "HERO", [(0, P(-6, (40, 20), (-40, -20), (14, 2), (-14, -2)), "worried"),
                              (n - 1, P(-12, (50, 24), (-50, -24), (16, 2), (-16, -2)), "worried")], face=1, view="front")
n = N[15]  # the door swings open, the kid drops into his arms
card("e15_hero", 15, "HERO", [(0, P(-6, (40, 20), (-40, -20), (14, 2), (-14, -2)), "worried"),
                              (14, P(-4, (140, 120), (130, 110), (16, 2), (-16, -2)), "surprised"),
                              (30, P(-8, (80, 140), (70, 130), (18, 2), (-18, -2)), "relief"),
                              (n - 1, P(-8, (78, 138), (68, 128), (18, 2), (-18, -2)), "relief")], face=1)
card("e15_kid", 15, "KID", [(0, P(0, (120, 150), (120, 150), (10, 2), (-10, -2)), "sad"),
                            (14, P(-10, (150, 170), (-150, -170), (40, -20), (-30, -60), 0.1), "scared"),
                            (30, P(10, (60, 120), (50, 110), (60, 20), (50, 10)), "relief"),
                            (n - 1, P(10, (60, 120), (50, 110), (60, 20), (50, 10)), "relief")], face=-1)
n = N[16]  # up the crew stairs, running at camera, holding hands
card("e16_hero", 16, "HERO", [(f, RUN if (f // 6) % 2 == 0 else RUN2, "scared") for f in range(0, n, 6)], face=-1)
card("e16_kid", 16, "KID", [(f, RUN2 if (f // 6) % 2 == 0 else RUN, "scared") for f in range(0, n, 6)], face=-1)
for sh in (17, 18):  # the wave: hero (life vest now) holds the rail with one arm, the kid with the other
    n = N[sh]
    card(f"e{sh}_hero", sh, "HERO_VEST", [(0, P(-6, (84, 92), (30, 118), (24, 2), (-24, -4)), "scared"),
                                         (n // 2, P(-14, (88, 96), (34, 122), (28, 2), (-28, -6)), "scared"),
                                         (n - 1, P(-10, (86, 94), (32, 120), (26, 2), (-26, -4)), "angry")], face=1)
    card(f"e{sh}_kid", sh, "KID_VEST", [(0, P(-12, (70, 120), (60, 110), (14, 2), (-14, -2)), "scared"),
                                       (n - 1, P(-14, (72, 122), (62, 112), (14, 2), (-14, -2)), "scared")], face=-1)
n = N[19]  # rescue lights: the hero points
card("e19_hero", 19, "HERO_VEST", [(0, P(-4, (40, 60), (30, 118), (12, 2), (-12, -2)), "surprised"),
                                   (16, P(-6, (118, 108), (30, 118), (12, 2), (-12, -2)), "relief"),
                                   (n - 1, P(-6, (120, 110), (30, 118), (12, 2), (-12, -2)), "happy")], face=1)
card("e19_kid", 19, "KID_VEST", [(0, P(-8, (60, 110), (50, 100), (10, 2), (-10, -2)), "scared"),
                                 (n - 1, P(-8, (110, 100), (50, 100), (10, 2), (-10, -2)), "surprised")], face=1)
n = N[21]  # dawn on the rescue boat: mum hugs the kid; the hero sits wrapped up
card("e21_mum", 21, MUM, [(0, P(6, (70, 130), (64, 124), (8, 2), (-8, -2)), "sad"),
                          (n // 2, P(8, (74, 134), (68, 128), (8, 2), (-8, -2)), "relief"),
                          (70, P(4, (70, 130), (64, 124), (8, 2), (-8, -2)), "confused"),
                          (n - 1, P(4, (70, 130), (64, 124), (8, 2), (-8, -2)), "confused")], face=1)
card("e21_kid", 21, "KID_VEST", [(0, P(-6, (70, 120), (60, 110), (8, 2), (-8, -2)), "relief"),
                                 (n - 1, P(-6, (70, 120), (60, 110), (8, 2), (-8, -2)), "relief")], face=-1)
card("e21_hero", 21, "HERO_VEST", [(0, SIT, "tired"), (70, SIT, "tired"), (n - 1, P(-3, (30, 82), (24, 76), (90, 4), (86, 0)), "neutral")], face=-1)
n = N[22]  # shows the map
card("e22_hero", 22, "HERO_VEST", [(0, P(-3, (30, 82), (24, 76), (90, 4), (86, 0)), "neutral"),
                                   (16, P(-2, (86, 70), (80, 66), (90, 4), (86, 0)), "happy"),
                                   (n - 1, P(-2, (88, 72), (82, 68), (90, 4), (86, 0)), "happy")], face=-1)
card("e22_mum", 22, MUM, [(0, P(4, (70, 130), (64, 124), (8, 2), (-8, -2)), "confused"),
                          (n - 1, P(4, (70, 130), (64, 124), (8, 2), (-8, -2)), "surprised")], face=1)
n = N[23]  # "on every door": mum laughs through tears, the kid takes his hand
card("e23_mum", 23, MUM, [(0, P(4, (70, 130), (64, 124), (8, 2), (-8, -2)), "surprised"),
                          (30, P(-6, (130, 150), (-60, -100), (8, 2), (-8, -2)), "happy"),
                          (n - 1, P(-6, (128, 150), (-60, -100), (8, 2), (-8, -2)), "happy")], face=1)
card("e23_kid", 23, "KID_VEST", [(0, P(0, (30, 40), (-20, -10), (8, 2), (-8, -2)), "relief"),
                                 (40, P(4, (80, 70), (-20, -10), (8, 2), (-8, -2)), "happy"),
                                 (n - 1, P(4, (82, 72), (-20, -10), (8, 2), (-8, -2)), "happy")], face=-1)
card("e23_hero", 23, "HERO_VEST", [(0, P(-3, (30, 82), (24, 76), (90, 4), (86, 0)), "happy"),
                                   (40, P(-3, (60, 40), (24, 76), (90, 4), (86, 0)), "happy"),
                                   (n - 1, P(-3, (62, 42), (24, 76), (90, 4), (86, 0)), "happy")], face=1)

json.dump(C, open(os.path.join(HERE, "episode_cards.json"), "w"), indent=0)
print(len(C), "cards,", sum(c["frames"] for c in C.values()), "frames")
