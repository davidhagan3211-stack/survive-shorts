"""Production 002 spec generator: What If Max Woke Up One Inch Tall? (set "tiny", sk/tiny.py, 60x scale).

python3 studio/stories/tiny_max/make_spec.py [WORDS.json]     (default: words_est.json next to this file)

Times are resolved HERE from the narration word timings (same rule as director/compose.py), because the vacuum's
route, the hit, the ride and the leap must agree in space at the exact same moments (director/movers.py is shared by
the prop and the "ride" act). With a new take: rerun this with the take's words.json, then compose.
"""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from director.movers import mover_at, local_to_world

WORDS = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "words_est.json")
words = json.load(open(WORDS))
S0, S1, cur = [], [], []
for w in words:
    cur.append(w)
    if w["end"]:
        S0.append(cur[0]["s"]); S1.append(cur[-1]["e"]); cur = []
LEAD = 0.12


def T(v):
    """'S3+0.4' -> seconds (sentence 3 start - LEAD + 0.4); 'S3e' = its end."""
    if not isinstance(v, str):
        return v
    import re
    m = re.match(r"^S(\d+)(e?)([+-]\d*\.?\d+)?$", v)
    i, e, off = int(m.group(1)), m.group(2), float(m.group(3) or 0)
    return round((S1[i] if e else max(0.0, S0[i] - LEAD)) + off, 3)


M = "nina"
TZ = 45.0                      # table top
VAC_TOP = 5.4
PH_CAM = [9.68, -40.0, 0.49]   # the phone's front camera (sk/tiny.py: phone at (14, -40), yaw 90)


def st(narr, vis, mot, act, obj, env, emo, cam, snd, cont):
    return dict(narration=narr, visible=vis, motivation=mot, action=act, object=obj, environment=env, emotion=emo,
                camera=cam, sound=snd, continuity=cont)


beats = []


def B(t0, role, shows, reveals, shot, do, story):
    beats.append({"t0": T(t0), "role": role, "shows": shows, "reveals": reveals, "shot": shot,
                  "do": [[d[0], d[1], T(d[2]), T(d[3]), d[4]] for d in do], "story": story})


# ------------------------------------------------------------------ the robot vacuum's route (one continuous path)
# yaw (rig convention): 90 = heading +x (east), 0 = heading -y (south), -90 = heading -x (west)
t_go = T("S4+0.9")
t_hit = T("S6+0.35")           # its bumper reaches Max (running east along y = -18, stopped at x = 8)
MAX_RUN_TO = (4.5, -18.0)
t_bump = T("S8+0.9")           # it bumps the chair leg and stops
t_back = t_bump + 0.45
t_turn = t_back + 0.7
t_pass = T("S10+0.35")         # passing the phone: he jumps
t_stop2 = T("S11+1.6")
t_loop = T("S13+0.6")
t_red = T("S14+0.1")
t_come = T("S14+0.5")
t_end = T("S14e+1.4")
VAC = [[0.0, -64.0, -14.0, 0.0, 90.0],
       [t_go, -64.0, -14.0, 0.0, 90.0],
       [t_go + 0.9, -50.0, -17.6, 0.0, 95.0, "via"],
       [t_hit, MAX_RUN_TO[0] - 10.6, -18.0, 0.0, 90.0, "via"],
       [t_bump, 24.4, -18.0, 0.0, 90.0],                       # bump: chair leg at (36, -18)
       [t_back, 21.5, -18.0, 0.0, 90.0],                       # backs off
       [t_turn, 21.5, -18.0, 0.0, 21.0],                       # turns on the spot
       [t_pass, 29.5, -40.0, 0.0, 0.0, "via"],                 # right past the phone (its edge 0.8 m from the phone)
       [t_stop2, 29.5, -60.0, 0.0, 0.0],
       [t_stop2 + 0.8, 29.5, -60.0, 0.0, 120.0],
       [t_loop, 42.0, -46.0, 0.0, 170.0, "via"],
       [t_loop + 1.0, 42.0, -40.0, 0.0, -90.0],                # waits east of the phone, facing it
       [t_come, 42.0, -40.0, 0.0, -90.0],
       [t_end, 30.0, -40.0, 0.0, -90.0]]                       # comes back for him


def vac(t, off=(0.0, 0.0, 0.0)):
    return list(local_to_world(VAC, t, off))


# hit: he is thrown up and over, landing seated on the lid
t_land_lid = t_hit + 0.95
lid_land = vac(t_land_lid, (0, 0, VAC_TOP + 0.2))
peak = vac(t_hit + 0.45, (0, 0, VAC_TOP + 4.5))
_front = vac(t_hit + 0.15, (0, 10.2, 0))
scoop = [_front[0] + 1.0, -18.0, 3.2]            # (2026-12-04) thrown up just ahead of the bumper: never inside the body
over = vac(t_hit + 0.3, (0, 6.5, VAC_TOP + 3.2))   # then up over its front edge
# leap: from the lid to the phone's far (east) end
t_leap = t_pass - 0.25
leap_peak = [21.5, -40.2, 11.0]
PH_LAND = [13.6, -40.0]

# ------------------------------------------------------------------ beats
# S0 "Max woke up one inch tall."
B(0.0, "hook", "wide, table level: a tiny Max sits up on a vast table; the cereal box towers like a tower block, the mug like a silo",
  "he is tiny", {"type": "fixed", "pos": [-16.0, -24.0, 48.6], "look": "nina.head", "subject": "nina.head", "lens": 26,
                 "move": "push", "amount": 0.06, "fstop": 4.0},
  [[M, "sit", 0.0, "S0+1.85", {"instant": True}], [M, "push_up", "S0+1.35", "S0+1.95", {"blend": 14}], [M, "rise", "S0+1.85", "S1+0.75", {}],
   [M, "face", 0.0, None, {"face": "exhausted"}], [M, "look", "S0+1.0", None, {"at": [8.0, 3.0, 58.0]}]],
  st("Max woke up one inch tall.", "Max sits up and stands beside a cereal box 18 m tall; a spoon like a bridge girder",
     "waking up", "sits up, stands, looks up", "the giant breakfast things", "a kitchen table the size of a car park, morning sun",
     "groggy", "wide from table level, slow push", "a tiny yawn, a huge fridge hum", "Max in his hoodie on the table"))
B("S0+1.6", "discovery", "close: his face as he looks up and up at the cereal box; his jaw drops",
  "the scale hits him", {"type": "close", "az": -30, "height": 1.35, "dist": 1.1, "lens": 35, "move": "push", "amount": 0.08},
  [[M, "face", "S0+1.7", None, {"face": "shock"}], [M, "jolt", "S0+1.8", "S0+2.2", {}]],
  st("(beat)", "his eyes go wide at the size of everything", "disbelief", "a jolt", "-", "the cereal box fills the sky behind him",
     "shock", "close, low", "a single sting", "standing at (-4, -5.5)"))
# S1 "His phone was on the floor, a very long way down."
B("S1-0.1", "setup", "over his shoulder at the table edge: far below, his phone on the floorboards",
  "the goal, and the drop", {"type": "fixed", "pos": [-8.2, -3.2, 46.6], "look": [-2.46, -11.39, 42.6], "subject": "nina.head",
                             "lens": 22, "fstop": 8.0},
  [[M, "walk", "S1+0.8", "S1+1.75", {"to": [-6.0, -7.3]}], [M, "crouch", "S1+1.75", "S2-0.35", {"depth": 0.3}],
   [M, "look", "S1+0.3", None, {"at": [14.0, -40.0, 0.5]}], [M, "face", "S1+0.4", None, {"face": "concentrating"}]],
  st("His phone was on the floor,", "Max walks to the table edge and crouches; the phone lies 45 m below", "get help",
     "walks, crouches, peers down", "-", "the drop to the floorboards", "worry", "high over his shoulder", "wind at the edge",
     "phone on the floor at (14, -40)"))
B("S1+1.85", "problem", "from the floor, looking straight up the table leg: Max is a speck at the top edge",
  "a very long way down", {"type": "fixed", "pos": [6.0, -36.0, 0.6], "look": [-6.0, -7.6, 45.6], "subject": "nina.head", "lens": 30,
                           "fstop": 5.6, "move": "zoom", "amount": 0.35},
  [[M, "look", "S1+1.9", None, {"at": [14.0, -40.0, 0.5]}]],
  st("a very long way down.", "low on the floor beside the phone, the table edge 45 m up, Max tiny at the top", "-",
     "he peers over", "-", "the cliff of the table", "dread", "floor-level, zooming up", "a distant creak", "-"))
# S2 "So he made a parachute out of a napkin."
B("S2-0.05", "help", "full on the table: he gets up, turns to the folded paper napkin beside him and grabs its corner",
  "his plan", {"type": "full", "az": 60, "height": 1.2, "dist": 4.5, "rel": True, "lens": 28},
  [[M, "rise", "S2-0.35", "S2+0.25", {}], [M, "turn", "S2+0.25", "S2+0.85", {"toward": [-8.0, -7.0]}],
   [M, "reach", "S2+0.85", "S2+1.75", {"hand": "R", "at": [-6.27, -7.45, 45.85], "arrive": 0.8, "event": "grab", "blend": 10}],
   [M, "face", "S2+0.3", None, {"face": "determined"}], [M, "look", "S2+0.3", None, {"at": [-12.0, -4.0, 45.0]}]],
  st("So he made a parachute", "Max runs to the napkin and seizes its corner", "a way down",
     "runs, grabs", "the napkin corner lifts", "table top", "determined", "full, side-on", "paper rustle", "napkin at (-12, -4)"))
B("S2+1.7", "help", "low: he heaves the napkin up over his head like a sail and turns to face the drop",
  "the parachute", {"type": "low", "az": -40, "height": 0.6, "dist": 5.0, "rel": True, "lens": 24, "aim_dz": 1.4},
  [[M, "hold_up", "S2+1.75", "S4+0.9", {}], [M, "turn", "S2+1.9", "S3-0.1", {"toward": [-6.0, -14.0]}],
   [M, "face", "S2+1.8", None, {"face": "joy"}], [M, "look", "S2+2.0", None, {"at": [-7.0, -30.0, 30.0]}]],
  st("out of a napkin.", "the napkin opens into a dome over him as he lifts it; he strides to the edge", "proud of the plan",
     "arms up holding the canopy", "the napkin billows", "the table edge, the drop beyond", "pride", "low angle", "a whump of paper",
     "canopy over him from here"))
# S3 "It worked beautifully."
B("S3-0.1", "problem", "wide, mid-air: he steps off the edge; the napkin canopy catches the air and he drifts down past the table leg",
  "it works", {"type": "fixed", "pos": [24.0, -40.0, 26.0], "look": "nina.chest", "subject": "nina.head", "lens": 30, "fstop": 5.6},
  [[M, "float", "S3+0.0", "S4+0.6", {"path": [["S3+0.5", -6.0, -9.8, 45.6], ["S3+1.6", -5.5, -13.5, 32.0],
                                            ["S4-0.2", -4.5, -16.5, 12.0], ["S4+0.6", -4.0, -18.0, 2.0]],
                                   "spin": [["S3+1.0", 0.05, 0.08, 0.2], ["S4+0.6", 0.0, -0.05, 0.0]], "kick": 0.25, "tuck": 0.1}],
   [M, "face", "S3+0.6", None, {"face": "joy"}]],
  st("It worked beautifully.", "Max floats down under the napkin canopy, legs kicking happily", "get to the floor",
     "steps off, glides", "the canopy holds", "the table leg like a tower beside him", "joy", "wide, a long way off",
     "soft wind, flapping paper", "descending at (-5, -14)"))
B("S3+1.6", "problem", "low on the floor: he drifts down into frame and lands gently on his backside; the napkin settles beside him",
  "a perfect landing", {"type": "fixed", "pos": [6.0, -27.0, 1.2], "look": "nina.chest", "subject": "nina.head", "lens": 26, "fstop": 4.0},
  [[M, "land", "S4+0.6", "S4+1.5", {"at": [-4.0, -18.0], "seat": 0.26}], [M, "face", "S4+0.7", None, {"face": "relief"}]],
  st("(landing)", "Max touches down softly; the canopy collapses into the folded napkin on the floor", "-",
     "lands, sits", "the napkin flops down", "floorboards like a road", "relief", "low, floor level", "a soft pat", "Max on the floor at (-4, -18)"))
# S4 "Then the robot vacuum started its morning shift."
B("S4+0.6", "suspense", "low and wide at the dock: a robot vacuum the size of a lorry; its eye lights up and it rolls off the dock",
  "a new danger", {"type": "fixed", "pos": [-44.0, -34.0, 1.5], "look": "mv:vacuum", "aim_dz": 3.0, "subject": "mv:vacuum", "lens": 26,
                   "fstop": 5.6},
  [[M, "face", "S4+0.7", None, {"face": "relief"}]],
  st("Then the robot vacuum started", "the vacuum's white eye switches on, its brush spins, it drives off the dock", "(the machine)",
     "-", "the vacuum wakes and moves", "the dock against the cabinets", "menace", "low, ground level", "a beep, a rising whirr",
     "vacuum leaves the dock at (-64, -14)"))
B("S4+2.3", "suspense", "close: Max, still sitting, turns at the sound; his face falls",
  "he sees it", {"type": "close", "az": 30, "height": 1.0, "dist": 1.35, "rel": True, "lens": 35},
  [[M, "rise", "S4+1.6", "S4+2.45", {}], [M, "look", "S4+2.3", None, {"at": [-40.0, -16.0, 3.0]}],
   [M, "face", "S4+2.4", None, {"face": "shock"}], [M, "jolt", "S4+2.5", "S4+2.9", {}]],
  st("its morning shift.", "Max scrambles up, staring at the approaching machine", "danger", "stands, jolts", "-",
     "the vacuum's whirr growing", "alarm", "close", "the whirr gets louder", "-"))
# S5 "Max could not outrun it."
B("S5-0.05", "suspense", "tracking: he sprints along the floorboards; the vacuum fills the background, gaining",
  "the chase", {"type": "track", "az": 35, "height": 1.2, "dist": 7.0, "lens": 20, "fstop": 5.6},
  [[M, "turn", "S4+2.5", "S5-0.7", {"toward": [20.0, -18.0]}], [M, "run", "S5-0.65", "S6+0.15", {"to": list(MAX_RUN_TO)}],
   [M, "flail", "S5+0.15", "S5+1.3", {}], [M, "face", "S5+0.05", None, {"face": "panic"}],
   [M, "look", "S5+0.6", None, {"at": [-40.0, -17.0, 3.0]}], [M, "look", "S5+1.3", None, {"at": [30.0, -18.0, 1.5]}]],
  st("Max could not outrun it.", "Max runs flat out; the huge disc closes in behind him", "escape", "sprints, glances back",
     "the vacuum eats the gap", "the floor, chair legs ahead", "panic", "tracking side-on", "pounding feet, roaring whirr",
     "Max running east along y = -18"))
# S6 "It ran him over."
B("S6+0.0", "problem", "low side-on: the bumper hits him and flips him up into the air",
  "it ran him over", {"type": "fixed", "pos": [18.0, -30.0, 17.0], "look": [2.0, -18.0, 5.0], "subject": "nina.head", "lens": 24, "fstop": 5.6},
  [[M, "float", t_hit, t_land_lid, {"path": [[t_hit + 0.15] + scoop, [t_hit + 0.3] + over, [t_hit + 0.45] + peak, [t_land_lid] + lid_land],
                                     "spin": [[t_hit + 0.45, -2.6, 0.2, 0.0], [t_land_lid, 0.0, 0.0, 0.0]], "kick": 0.3, "tuck": 0.5}],
   [M, "flail", t_hit, t_land_lid, {}], [M, "face", t_hit, None, {"face": "panic"}]],
  st("It ran him over.", "the bumper scoops him; he somersaults over the lid", "-", "flung up, tumbling", "the vacuum doesn't slow",
     "-", "terror", "low, side-on", "a thunk, a yelp", "Max airborne over the vacuum"))
# S7 "Luckily, he ended up on top."
B(t_land_lid - 0.05, "turn", "high: he lands on the moving lid, sits up dazed as the floor slides past below",
  "he's riding it", {"type": "high", "az": 150, "height": 6.0, "dist": 7.5, "rel": True, "lens": 26, "follow": 1.0, "fstop": 4.0},
  [[M, "ride", t_land_lid, t_leap, {"path": VAC, "top": VAC_TOP, "face": 0}], [M, "dazed", t_land_lid + 0.1, "S7+2.0", {}],
   [M, "face", t_land_lid + 0.1, None, {"face": "dazed"}]],
  st("Luckily, he ended up on top.", "Max sits on the lid, head wobbling, as the vacuum drives on", "-", "sits up, wobbles",
     "the vacuum carries him", "floorboards rushing by 5 m below", "dazed", "high, travelling with him", "the hum under him",
     "Max riding from here"))
B("S7+1.9", "turn", "medium, riding: the daze clears; he grins and points the way ahead like a captain",
  "smug", {"type": "medium", "az": -35, "height": 1.0, "dist": 3.2, "rel": True, "lens": 30, "follow": 1.0},
  [[M, "face", "S7+2.0", None, {"face": "smug"}], [M, "point", "S7+2.1", "S8+0.6", {"at": [40.0, -18.0, 3.0]}]],
  st("(beat)", "Max grins, points forward as if he is driving", "he's in charge now", "points ahead", "-", "the chair legs ahead",
     "smug", "medium, travelling", "a cheerful beep", "-"))
# S8 "Steering, it turned out, was not an option."
B("S8-0.05", "problem", "wide: he leans and pushes on the lid, but the vacuum bonks straight into a chair leg, backs off and turns on its own",
  "no steering", {"type": "fixed", "pos": [8.0, -44.0, 7.0], "look": "mv:vacuum", "aim_dz": 4.0, "subject": "nina.head", "lens": 24, "fstop": 5.6},
  [[M, "brace", "S8+0.1", t_bump, {"blend": 8}], [M, "face", "S8+0.15", None, {"face": "annoyed"}],
   [M, "recoil", t_bump, t_bump + 0.6, {}], [M, "face", t_bump + 0.05, None, {"face": "wince"}]],
  st("Steering, it turned out,", "he shoves and leans; the vacuum bumps the chair leg, stops, backs up, swivels", "steer to the phone",
     "pushes on the lid, jolts at the bump", "bump, reverse, rotate", "the chair leg like a pillar", "frustration",
     "wide, side-on", "a plastic bonk, beeps", "vacuum turning at (21.5, -18)"))
B(t_back + 0.1, "problem", "close from behind his shoulder: the vacuum swivels and sets off the wrong way; he shrugs",
  "not an option", {"type": "close", "az": 140, "height": 1.2, "dist": 1.6, "rel": True, "lens": 30, "follow": 1.0},
  [[M, "shrug", t_back + 0.4, t_back + 1.2, {"blend": 12}], [M, "face", t_back + 0.3, None, {"face": "sarcastic"}]],
  st("was not an option.", "the view over his shoulder swings as the machine turns", "-", "shrugs", "the vacuum turns itself",
     "the floor ahead", "resigned", "OTS", "motor whine", "-"))
# S9 "But it drove right past the phone."
B("S9-0.05", "turn", "riding OTS: the phone comes into view ahead, right beside their path; he leans forward and points",
  "luck", {"type": "high", "az": 160, "height": 4.0, "dist": 6.0, "rel": True, "lens": 26, "follow": 1.0},
  [[M, "face", "S9+0.0", None, {"face": "surprised"}], [M, "point", "S9+0.3", "S10-0.1", {"at": [14.0, -40.0, 0.5]}],
   [M, "look", "S9+0.1", None, {"at": [14.0, -40.0, 0.5]}]],
  st("But it drove right past the phone.", "the phone slides into view beside the vacuum's path", "his chance",
     "points, leans", "-", "the phone on the floorboards", "hope", "over his shoulder", "a rising note", "-"))
# S10 "He jumped."
B(t_leap - 0.1, "turn", "wide low: he springs off the lid and arcs through the air towards the phone",
  "he jumped", {"type": "fixed", "pos": [14.0, -62.0, 9.0], "look": "nina.chest", "subject": "nina.head", "lens": 24, "fstop": 5.6},
  [[M, "float", t_leap, t_leap + 0.95, {"path": [[t_leap + 0.45] + leap_peak, [t_leap + 0.95, PH_LAND[0], PH_LAND[1], 2.5]],
                                         "spin": [[t_leap + 0.5, -0.4, 0.0, 0.0], [t_leap + 0.95, -0.1, 0.0, 0.0]], "kick": 0.5, "tuck": 0.3}],
   [M, "flail", t_leap + 0.1, t_leap + 1.0, {}], [M, "face", t_leap, None, {"face": "determined"}]],
  st("He jumped.", "Max launches off the moving vacuum into the air", "seize the chance", "leaps",
     "the vacuum drives on without him", "the phone below", "daring", "wide, low", "a whoosh", "-"))
# S11 "He landed on the screen."
B(t_leap + 0.85, "turn", "low on the phone: he slams onto the glass; the screen wakes up in a glow of colour under him",
  "he made it", {"type": "fixed", "pos": [9.0, -50.0, 2.2], "look": "nina.chest", "subject": "nina.head", "lens": 30, "fstop": 4.0},
  [[M, "land", t_leap + 0.95, "S11+1.6", {"at": PH_LAND, "seat": 0.26}], [M, "face", t_leap + 1.0, None, {"face": "wince"}],
   [M, "rise", "S11+1.5", "S12+0.25", {}]],
  st("He landed on the screen.", "he lands on the phone; the screen lights up", "-", "lands, sits, gets up",
     "the screen wakes (wallpaper glow)", "the phone like a glowing stage", "relief", "low", "a thud, a wake-up chime",
     "screen on from here"))
# S12 "He had done it."
B("S12-0.05", "payoff", "medium: on the glowing screen he throws both fists up in triumph",
  "victory", {"type": "medium", "az": 20, "height": 0.9, "dist": 2.6, "rel": True, "lens": 30, "move": "push", "amount": 0.1},
  [[M, "fists_up", "S12+0.15", "S12+1.1", {"blend": 12}], [M, "face", "S12+0.2", None, {"face": "joy"}]],
  st("He had done it.", "fists up, beaming, the screen glowing under his feet", "-", "fists up", "-", "-", "triumph",
     "medium, push in", "a tiny victory cheer", "-"))
# S13 "Unfortunately, his phone no longer recognised his face."
B("S12+1.1", "twist", "full: he marches along the screen to the camera lens at the top and leans over it, face to the lens",
  "unlocking", {"type": "full", "az": -60, "height": 1.0, "dist": 4.5, "rel": True, "lens": 28, "follow": 1.0},
  [[M, "turn", "S12+0.9", "S12+1.6", {"toward": [0.0, -40.0]}], [M, "walk", "S12+1.6", "S13+1.7", {"to": [PH_CAM[0] + 1.3, -40.0]}],
   [M, "face", "S13+0.2", None, {"face": "smug"}], [M, "brush_shoulder", "S13+0.3", "S13+1.6", {"times": 2, "blend": 10}],
   [M, "look", "S13+1.5", None, {"at": PH_CAM}], [M, "face", "S13+1.55", None, {"face": "concentrating"}]],
  st("Unfortunately,", "he walks the length of the phone and bends to the camera dot", "unlock it",
     "walks, leans in", "-", "the screen's glow", "focused", "full, side-on", "steps on glass", "Max at the camera end"))
B("S13+1.7", "twist", "insert, looking down at the screen: a red padlock shakes no; his huge tiny face hangs over the lens",
  "it doesn't know him", {"type": "fixed", "pos": [13.2, -40.6, 3.4], "look": [11.0, -40.0, 0.5], "subject": [12.6, -40.0, 0.5],
                          "lens": 28, "fstop": 4.0},
  [[M, "face", "S13+2.15", None, {"face": "disbelief"}], [M, "jolt", "S13+2.15", "S13+2.55", {}]],
  st("his phone no longer recognised his face.", "the red padlock appears on the screen and shakes", "-",
     "a flinch", "lock icon shakes", "-", "disbelief", "insert from above", "an error buzz", "screen locked from here"))
B("S13+3.5", "twist", "close: Max stares down at the lock, utterly unimpressed",
  "(comic pause)", {"type": "close", "az": 0, "height": 1.1, "dist": 1.1, "rel": True, "lens": 38},
  [[M, "face", "S13+3.55", None, {"face": "unimpressed"}], [M, "look", "S13+3.6", None, {"at": [-20.0, -40.0, 2.0]}],
   [M, "scratch_head", "S13+2.7", "S13+4.2", {"blend": 10}], [M, "shrug", "S13+4.3", "S13+5.0", {"blend": 10}]],
  st("(pause)", "Max's flat stare", "-", "a slow look up", "-", "-", "deadpan", "close", "silence", "-"))
# S14 "The vacuum, however, recognised him immediately."
B("S14-0.1", "suspense", "low wide: across the floor the vacuum turns towards him; its eye flicks from white to red; it comes",
  "it's back", {"type": "fixed", "pos": [-6.0, -52.0, 2.2], "look": [22.0, -40.0, 2.0], "subject": "mv:vacuum", "lens": 30, "fstop": 5.6},
  [[M, "face", "S14+0.0", None, {"face": "unimpressed"}], [M, "jolt", "S14+0.4", "S14+0.8", {}],
   [M, "turn", "S14+0.55", "S14+1.8", {"toward": [30.0, -40.0]}], [M, "look", "S14+0.9", None, {"at": [30.0, -40.0, 3.0]}]],
  st("The vacuum, however,", "the vacuum's eye turns red; it rolls towards the phone", "(the machine)", "-",
     "it turns and advances", "the floor between them", "menace", "low wide", "a low beep, the whirr returns",
     "vacuum approaching from the east"))
B("S14+1.7", "twist", "over his shoulder: the red-eyed vacuum swings round and bears down on the phone, filling the frame",
  "it knows him", {"type": "ots", "dist": 1.7, "height": 0.3, "lens": 30, "side": -1},
  [[M, "face", "S14+1.9", None, {"face": "scared"}], [M, "recoil", "S14+2.1", "S14+2.8", {}]],
  st("recognised him", "Max turns to face the vacuum; it advances, red eye blazing", "-", "turns, recoils",
     "the vacuum comes on", "-", "dread", "over his shoulder", "the whirr, louder", "Max facing east"))
B("S14+3.1", "twist", "close: Max turns back to us, the red glow on his face, and cowers as the machine's shadow falls over him",
  "immediately", {"type": "close", "az": 180, "height": 1.15, "dist": 1.3, "rel": True, "lens": 40, "move": "push",
                  "amount": 0.15, "fstop": 2.8},
  [[M, "look", "S14+3.15", None, {"at": [0.0, -40.0, 1.6]}], [M, "face", "S14+3.2", None, {"face": "panic"}],
   [M, "cower", "S14+3.4", "S14e+1.5", {}], [M, "jolt", "S14e+0.6", "S14e+1.0", {}]],
  st("immediately.", "Max's terrified face, the red eye looming behind him; he cowers", "-", "cowers, a last flinch",
     "the vacuum's red eye fills the background", "-", "terror", "close, push in", "the whirr peaks, cut", "end"))

spec = {
    "name": "tiny_max", "title": "WHAT IF MAX WOKE UP ONE INCH TALL?",
    "acting": {"wants": "to reach his phone and call for help",
               "problem": "he is one inch tall: the table is a cliff and the robot vacuum is a lorry",
               "physical": "sits up, peers down, runs, grabs and lifts a napkin, parachutes, lands, runs, is flipped, rides, pushes, points, leaps, lands, celebrates, walks, leans to the lens",
               "changes": "the napkin becomes a parachute; the vacuum wakes, hits him, carries him, bumps a chair, returns; the screen wakes then locks",
               "emotion": "groggy -> shock -> determined -> proud -> alarm -> panic -> dazed -> smug -> frustrated -> hopeful -> triumph -> disbelief -> dread",
               "surprise": "the phone won't recognise his tiny face",
               "ending": "the red-eyed vacuum comes back for him"},
    "sentences_check": 15, "tail": 1.5, "set": "tiny", "storm": 0, "story_standard": True, "env": {"exposure": [[0, -0.35]]},
    "cast": {"nina": {"at": [-6.0, -5.2], "face": -28, "torch": False, "style": "max", "outfit": "max_home"}},
    "movers": {
        "vacuum": {"path": VAC, "anchor_off": [0.0, -11.0, 2.6]},     # anchor = its front light
        "vac_brush": {"spin": 540},
        "napkin": {"path": [[0.0, -10.8, -3.3, TZ, 0.0], [T("S4+0.55"), -10.8, -3.3, TZ, 0.0],
                            [T("S4+0.6"), -1.0, -21.0, 0.0, 30.0]],
                   "show": [[0.0, 1], [T("S2+1.7"), 0], [T("S4+0.6"), 1]]},
        "canopy": {"follow": {"anchor": "mid:nina.handL:nina.handR", "off": [0.0, 0.0, 1.9]},
                   "show": [[0.0, 0], [T("S2+1.7"), 1], [T("S4+0.6"), 0]]}},
    "glow": {"vac_eye": [[0.0, 0.0], [t_go - 0.3, 0.0], [t_go - 0.2, 5.0, "#bfe6ff"], [t_red - 0.05, 5.0, "#bfe6ff"], [t_red, 9.0, "#ff2a1e"]],
             "vac_led": [[0.0, 0.0], [t_go - 0.25, 4.0, "#38ff8c"], [t_red - 0.05, 4.0, "#38ff8c"], [t_red, 6.0, "#ff2a1e"]]},
    "sfx": [[t_go - 0.2, "vac_on"], [T("S3+0.15"), "whoosh"], [t_hit, "vac_bump"], [t_hit + 0.05, "whoosh"],
            [t_bump, "vac_bump"], [t_leap, "whoosh"], [t_red, "vac_red"]],
    "screen": [[0.0, "off"], [T("S11+0.05"), "wake"], [T("S13+2.1"), "locked"]],
    "beats": beats}
json.dump(spec, open(os.path.join(HERE, "spec.json"), "w"), indent=1)
print(len(beats), "beats; hit", t_hit, "land on lid", t_land_lid, "leap", t_leap)
