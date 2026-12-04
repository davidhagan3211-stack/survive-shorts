"""Production 001 rework (2026-12-04): WHAT IF GRAVITY DISAPPEARED? Faster (28-32 s), the whole kitchen goes,
a fridge hangs over Max, he swims out from under it, everything crashes, the fridge misses him by an inch, then his
breakfast lands on his head. The original (gravity_max v5) is kept: git tag production-001-v5-original.
python3 make_spec.py [words.json]  -> spec.json (times like "S3+0.4" are resolved by compose.py)"""
import json, os, sys
M = "nina"
HERE = os.path.dirname(os.path.abspath(__file__))


def st(narr, vis, mot, act, obj, env, emo, cam, snd, cont):
    return dict(narration=narr, visible=vis, motivation=mot, action=act, object=obj, environment=env, emotion=emo,
                camera=cam, sound=snd, continuity=cont)


beats = []


def B(t0, role, shows, reveals, shot, do, story):
    beats.append({"t0": t0, "role": role, "shows": shows, "reveals": reveals, "shot": shot, "do": do, "story": story})


SEAT = [1.5, -1.2]                  # where Max lands (sitting on the floor, facing -y: towards the camera side)
FR_HANG = [1.5, -0.2, 1.95]         # the fridge, lying on its back, hangs over him
FR_LOW = [1.5, -0.45, 1.66]          # ... and sinks after him
FR_LAND = [1.5, -0.5, 0.36]         # lands ~8 cm behind his head (he flinches forward, never back into it)
FR_Q = [0, 90, 0]                    # door side down, long axis along x
CEIL_BOWL = [1.5, -1.17, 2.47]
CEIL_MILK = [1.58, -1.11, 2.42]
WIN_DOG0, WIN_DOG1 = [-2.8, 3.2, 1.72], [2.9, 3.2, 1.8]

# ---- S0 "What happens when gravity switches off mid-bite?"  (gravity goes at S0+0.6; the bowl stays down: face clear)
B(0.0, "hook", "medium from his left: Max mid-bite, spoon in his mouth; the cornflakes and milk lift out of the bowl in front of him",
  "gravity is going", {"type": "medium", "az": 62, "height": 1.2, "dist": 1.45, "lens": 32, "move": "push", "amount": 0.12},
  [[M, "sit_chair", 0.0, "S1-0.1", {"seat": 0.47}], [M, "eat", 0.0, "S0+1.4", {"times": 1, "stop": 0.6}],
   [M, "face", 0.0, None, {"face": "exhausted"}], [M, "jolt", "S0+0.62", "S0+0.98", {}],
   [M, "face", "S0+0.64", None, {"face": "shock"}], [M, "look", "S0+0.8", None, {"at": [0.3, -0.1, 1.15]}],
   [M, "look", "S0+1.3", None, {"at": [0.3, -0.15, 1.6]}]],
  st("What happens when gravity switches off mid-bite?", "mid-bite; flakes and milk rise out of the bowl past his nose",
     "breakfast", "chewing, then he freezes and stares", "flakes and milk float up", "morning kitchen",
     "sleepy -> confused", "medium, from his left, push in", "crunch, then a rising shimmer", "bowl on the table"))
B("S0+1.75", "discovery", "close: milk droplets and cornflakes drift up past his face; confusion turns into a delighted grin",
  "it's real, and it's brilliant", {"type": "close", "az": 10, "height": 1.12, "rel": True, "dist": 1.1, "lens": 35, "aim_dz": 0.04, "move": "push", "amount": 0.1},
  [[M, "look", "S0+1.8", None, {"at": [0.25, -0.2, 1.7]}], [M, "face", "S0+2.0", None, {"face": "wonder"}],
   [M, "face", "S1-0.45", None, {"face": "joy"}]],
  st("(gravity off)", "flakes tumble upward past his eyes; a wobbling milk blob", "(the event)",
     "eyes follow the flakes; the grin arrives", "flakes spin, milk wobbles", "the table stirs",
     "confusion -> excitement", "close, slow push", "a soft whoosh, tinkling flakes", "spoon still in hand"))
# ---- S1 "Max chased his cornflakes."  (he kicks off: the chair shoots away behind him)
B("S1-0.15", "reaction", "low over the table: Max kicks off his chair (it tumbles away), rises and snatches at the cornflakes; the spoon spins off",
  "he goes after breakfast", {"type": "low", "az": 35, "height": 1.05, "dist": 1.6},
  [[M, "snatch", "S1+0.05", "S2-0.3", {"rate": 1.7, "blend": 14}],
   [M, "face", "S1+0.0", None, {"face": "joy"}], [M, "look", "S1+0.0", None, {"at": [0.3, -0.15, 1.8]}]],
  st("Max chased his cornflakes.", "chair kicked away; two grabs at the flakes, both miss", "get his breakfast",
     "a kick-off and two snatches", "the chair tumbles; the spoon spins away", "breakfast scattering upward", "excitement",
     "low angle across the table", "a chair clatter, a swish", "chair drifting behind him"))
# ---- S2 "He grabbed the table to steady himself."
B("S2-0.15", "problem", "medium: drifting too high, Max reaches down and grabs the table edge with both hands; he steadies, relieved",
  "he gets a grip", {"type": "medium", "az": 75, "height": 1.25, "rel": True, "dist": 1.8, "lens": 28, "aim_dz": 0.1},
  [[M, "reach", "S2+0.2", "S3+0.35", {"hand": "R", "at": [0.1, -0.2, 0.82], "arrive": 0.3, "blend": 18}],
   [M, "reach", "S2+0.25", "S3+0.35", {"hand": "L", "at": [0.52, -0.2, 0.82], "arrive": 0.3, "blend": 18}],
   [M, "look", "S2+0.0", None, {"at": [0.3, -0.1, 0.78]}], [M, "face", "S2+0.0", None, {"face": "determined"}],
   [M, "face", "S2+0.8", None, {"face": "relief"}], [M, "look", "S2+1.0", None, {"at": [1.2, -1.6, 1.15]}]],
  st("He grabbed the table to steady himself.", "both hands clamp on the table edge; his legs float up behind",
     "stop drifting", "a lunge down, a two-handed grip", "the table wobbles", "kitchen floating round him", "relief",
     "medium from the right", "a wooden knock", "Max holding the table"))
# ---- S3 "The table had other plans."  (it starts to spin; his grip slips; he's flung at the counter)
B("S3-0.1", "problem", "wide: the table turns like a roundabout, flings the mug and cereal box off, knocks the far chair away; Max's grip slips and he tumbles backwards across the kitchen",
  "the table spins", {"type": "fixed", "pos": [1.95, -2.0, 1.7], "look": [-0.5, -0.35, 0.85], "subject": "nina.head", "lens": 19},
  [[M, "face", "S3+0.25", None, {"face": "panic"}], [M, "flail", "S3+0.4", "S4-0.1", {}],
   [M, "look", "S3+0.3", None, {"at": [0.3, 0.3, 0.8]}]],
  st("The table had other plans.", "the table spins, flinging things off; Max loses his grip and cartwheels away", "hold on",
     "fingers slip, arms windmill", "mug, box and carton fly; the far chair is knocked spinning", "the whole room moving",
     "panic", "wide, fixed", "a scrape, clatters", "table turning in mid-air"))
# ---- S4 "Then the frying pan came for him."  (he slams into the counter: a drawer bursts open, the pan pops off the hob)
B("S4-0.2", "problem", "medium at the counter: Max slams into it; a drawer shoots open and cutlery floats out; the jolt pops the frying pan off the hob; it spins straight at his face and he ducks",
  "the pan", {"type": "fixed", "pos": [-1.2, 1.0, 1.45], "look": [-1.75, -0.35, 1.2], "subject": "nina.head", "lens": 24},
  [[M, "brace", "S4-0.1", "S4+0.45", {"blend": 8}], [M, "face", "S4-0.05", None, {"face": "pain"}],
   [M, "look", "S4+0.25", None, {"at": [-2.0, -0.35, 1.45]}], [M, "face", "S4+0.35", None, {"face": "scared"}],
   [M, "cower", "S4+0.55", "S4+1.15", {"blend": 12}]],
  st("Then the frying pan came for him.", "the impact opens a drawer; forks drift out; the pan spins at him; he ducks",
     "not get hit", "a thump into the counter, then a duck", "cutlery spins, the pan whirls", "the counter", "pain -> fear",
     "medium, fixed", "a thud, a drawer rattle, a whoosh", "drawer open, cutlery floating"))
# ---- S5 "It missed, and burst the cupboards open."
B("S5-0.15", "problem", "over his shoulder: the pan smashes into the wall cupboards with a clang; every door bursts open and plates and cups spin out at him; he dodges a plate and a cup bonks his head",
  "the cupboards", {"type": "fixed", "pos": [-0.35, -2.05, 1.62], "look": [-1.55, -0.75, 1.55], "subject": "nina.head", "lens": 18},
  [[M, "look", "S5+0.1", None, {"at": [-2.2, -1.3, 1.85]}], [M, "face", "S5+0.25", None, {"face": "shock"}],
   [M, "flail", "S5+0.3", "S5+0.72", {"blend": 6}], [M, "face", "S5+0.5", None, {"face": "panic"}],
   [M, "recoil", "S5+0.75", "S5+1.2", {}], [M, "jolt", "S5+1.45", "S5+1.85", {}], [M, "face", "S5+1.5", None, {"face": "annoyed"}]],
  st("It missed, and burst the cupboards open.", "clang; six doors fly open; plates frisbee out; a cup bounces off his head",
     "survive the china", "a dodge, then a bonk", "plates and cups everywhere", "cupboards hanging open", "shock -> annoyed",
     "over the shoulder, fixed", "clang, creaks, china clinking, a bonk", "plates airborne, doors open"))
# ---- S6 "Outside, a jogger refused to stop jogging."  (medium tracking pan: he runs in mid-air, utterly confused)
B("S6-0.15", "discovery", "street, medium tracking pan: a jogger keeps running in mid-air, legs pumping, completely confused; behind him the dog paddles past, a neighbour flails, the car and bins rise",
  "the street", {"type": "fixed", "pos": [3.2, 3.9, 1.75], "look": "zg:jogger", "subject": "zg:jogger", "lens": 34},
  [[M, "look_hands", "S6", "S7-0.1", {"blend": 10}]],
  st("Outside, a jogger refused to stop jogging.", "the jogger runs on air, getting nowhere, baffled; dog, neighbour, car and bins float behind",
     "(comic aside)", "-", "legs and arms pump; the dog paddles", "the whole street afloat", "comedy",
     "medium, panning with him", "a car alarm, distant shouts, a woof", "street afloat"))
# ---- S7 "Then he saw the fridge."
B("S7-0.25", "suspense", "close: his grin dies as he turns; the fridge has left its corner",
  "danger", {"type": "close", "az": -10, "height": 1.12, "rel": True, "dist": 1.1, "lens": 35, "aim_dz": 0.04, "move": "push", "amount": 0.1},
  [[M, "look", "S7", None, {"at": [-1.2, 1.0, 1.5]}], [M, "face", "S7+0.1", None, {"face": "scared"}],
   [M, "jolt", "S7+0.08", "S7+0.45", {}]],
  st("Then the fridge broke free.", "Max's smile drops, his eyes lock on something big", "fear",
     "head snaps round", "-", "the kitchen", "fear", "close", "a low drone", "fridge free of its corner"))
B("S7+0.9", "suspense", "low wide: the huge fridge tumbles out of its corner, door swinging open, gliding towards him",
  "the fridge", {"type": "fixed", "pos": [-0.8, -2.2, 0.5], "look": [0.8, 0.2, 1.5], "subject": "nina.head", "lens": 18},
  [[M, "hold_up", "S7+1.0", "S9+1.4", {}], [M, "face", "S7+1.0", None, {"face": "panic"}]],
  st("(the fridge)", "the fridge turns onto its back, door open, light glowing inside, drifting over Max", "get away",
     "hands up", "jars rattle in the door", "kitchen", "dread", "low wide", "a fridge hum, creaking", "fridge over Max"))
# ---- S8 "Two hundred kilos of fridge... drifting right above him."
B("S8+0.2", "suspense", "low from the floor: Max tiny underneath, the open fridge hanging over him like a lid",
  "it's right above him", {"type": "fixed", "pos": [2.3, -1.6, 0.25], "look": [1.5, -0.2, 1.45], "subject": "nina.head", "lens": 18},
  [[M, "look", "S8+0.2", None, {"at": [1.5, -0.2, 1.9]}], [M, "jolt", "S8+0.5", "S8+0.85", {}],
   [M, "look", "S8+0.9", None, {"at": [0.9, -0.2, 1.95]}], [M, "look", "S8+1.35", None, {"at": [2.1, -0.25, 1.95]}],
   [M, "look", "S8+1.8", None, {"at": [1.5, -0.2, 1.9]}]],
  st("Two hundred kilos,", "the fridge fills the top of frame over his head", "(threat)",
     "Max presses his palms up against it", "the fridge door hangs open", "kitchen", "dread",
     "low, from the floor", "a deep hum", "fridge 15 cm above his hands"))
# ---- S9 "And everything was starting... to sink."
B("S9-0.1", "suspense", "wide: everything begins to drift down: chairs, plates, the table; the fridge sinks towards him",
  "gravity is coming back", {"type": "fixed", "pos": [-1.9, -2.25, 1.1], "look": [1.2, -0.3, 1.35], "subject": "nina.head", "lens": 20},
  [[M, "look", "S9+0.2", None, {"at": [1.5, -0.5, 0.0]}], [M, "face", "S9+0.3", None, {"face": "shock"}],
   [M, "jolt", "S9+0.35", "S9+0.8", {}]],
  st("And everything started sinking.", "every object sinks a little; the fridge drops towards his head", "(deadline)",
     "he glances at the floor", "objects sag", "kitchen", "realisation", "wide", "a groan of the house", "fridge sinking"))
B("S9+1.0", "suspense", "close: he looks up at the fridge, then at us; pure panic",
  "he has to go", {"type": "close", "az": 12, "height": 1.04, "rel": True, "dist": 1.0, "lens": 30, "aim_dz": 0.06, "move": "push", "amount": 0.08},
  [[M, "look", "S9+0.95", None, {"at": [1.5, -2.3, 1.25]}], [M, "face", "S9+1.0", None, {"face": "panic"}],
   [M, "look", "S9+1.35", None, {"at": [1.5, -0.3, 1.9]}], [M, "look", "S9+1.6", None, {"at": [1.5, -2.3, 1.25]}]],
  st("(panic)", "his eyes flick up to the fridge and back", "survive", "a gulp", "-", "kitchen", "panic",
     "close", "silence", "fridge 40 cm lower"))
# ---- S10 "Max swam for his life."
B("S10-0.1", "turn", "tracking: Max swims frantically out from under the sinking fridge, dodging a plate",
  "the escape", {"type": "track", "az": -70, "height": 1.0, "dist": 2.2},
  [[M, "swim", "S10", "S11-0.1", {"blend": 14}], [M, "face", "S10", None, {"face": "panic"}],
   [M, "look", "S10+0.6", None, {"at": [1.5, -0.3, 1.5]}], [M, "look", "S10+1.15", None, {"at": [1.5, -2.3, 1.0]}],
   [M, "face", "S10+1.2", None, {"face": "determined"}]],
  st("So Max swam for his life.", "he breaststrokes away as the fridge comes down behind him", "get out from under it",
     "frantic swimming strokes", "plates and flakes swirl", "kitchen sinking", "desperation", "tracking side-on",
     "splashy air strokes", "Max clear of the fridge"))
# ---- S11 "Everything came crashing down."
B("S11-0.1", "payoff", "wide: gravity slams back: the table, chairs and appliances crash; plates shatter; Max drops onto his backside; the fridge still hangs",
  "the crash", {"type": "fixed", "pos": [-1.6, -2.0, 1.15], "look": [1.0, -0.4, 0.9], "subject": "nina.head", "lens": 18, "shake_on": ["impact"]},
  [[M, "face", "S11", None, {"face": "shock"}], [M, "cover_head", "S11+0.05", "S11+0.8", {"blend": 6}]],
  st("Gravity came back all at once.", "everything falls at once; china shatters; Max lands on the floor", "(consequence)",
     "Max thumps down sitting", "plates break, chairs bounce and tip", "wreckage everywhere", "shock",
     "wide, shaking", "a huge crash, shattering china", "shards stay on the floor"))
B("S11+0.9", "payoff", "exterior: the car slams onto its springs, bins tip, the pedestrians drop in a heap; the dog lands on its feet and wags",
  "the street crashes", {"type": "fixed", "pos": [5.4, 6.4, 1.1], "look": [0.0, 5.6, 0.8], "subject": [0.0, 6.0, 0.8], "lens": 20,
                         "shake_on": ["crash"]},
  [[M, "cower", "S11+0.9", "S12-0.4", {"blend": 8}]],
  st("(street)", "car bounces, bins and bikes clatter, people fall in a heap, the dog lands neatly and wags", "(comedy)",
     "-", "the car alarm goes off", "the street", "comedy", "exterior fixed", "car crunch, alarm", "street wrecked"))
# ---- S12 "The fridge missed him by an inch."
B("S12-0.45", "payoff", "ground level: Max sits on the floor; the hanging fridge finally drops and slams down an inch behind him; the floor cracks",
  "the near miss", {"type": "fixed", "pos": [-0.4, -2.25, 1.0], "look": [1.4, -0.9, 0.45], "subject": "nina.head", "lens": 22,
                    "shake_on": ["heavy_crash"]},
  [[M, "cower", "S12+0.05", "S12+0.7", {}], [M, "face", "S12+0.05", None, {"face": "shock"}],
   [M, "look", "S12+0.6", None, {"at": [1.5, -0.5, 0.4]}], [M, "face", "S12+1.05", None, {"face": "relief"}]],
  st("The fridge missed by an inch.", "the fridge smashes down right behind his back, the floor cracks", "(fate)",
     "a full-body jolt, then a look back", "floor cracks around the fridge", "the wrecked kitchen", "shock",
     "ground level, fixed", "an enormous boom", "fridge on the floor behind Max, crack stays"))
# ---- S13 "Not a scratch."
B("S13-0.2", "payoff", "medium: Max pats himself down, finds no damage, grins and brushes off his shoulder",
  "he survived", {"type": "medium", "az": 35, "height": 0.75, "dist": 1.1, "lens": 26, "aim_dz": 0.25, "move": "push", "amount": 0.06},
  [[M, "look_hands", "S13-0.1", "S13+0.7", {"blend": 8}], [M, "face", "S13+0.6", None, {"face": "smug"}],
   [M, "brush_shoulder", "S13+0.6", "S14+0.3", {"times": 2, "blend": 12}]],
  st("Not a scratch.", "he checks his hands and body, then grins and brushes his shoulder", "pride",
     "pats, grin, brush", "-", "wreckage all round", "triumph", "medium, push in", "smug silence", "Max sitting on the floor"))
# ---- S14 "Then his breakfast came back."
B("S14-0.3", "twist", "close: milk splats onto his head, the bowl lands upside down on top, cornflakes rain down",
  "the breakfast", {"type": "full", "az": 0, "height": 1.0, "dist": 1.0, "lens": 24, "aim_dz": 0.3, "on": "nina.head"},
  [[M, "look", "S14-0.25", None, {"at": CEIL_BOWL}], [M, "face", "S14-0.2", None, {"face": "shock"}],
   [M, "face", "S14+0.5", None, {"face": "wince"}], [M, "look", "S14+0.6", None, {"at": [1.5, -2.3, 0.85]}],
   [M, "face", "S14+0.95", None, {"face": "disbelief"}],
   [M, "shrug", "S14+1.1", "S14+1.7", {"blend": 10}]],
  st("Then breakfast came back too.", "the milk, then the bowl, then the flakes land on his head", "(fate)",
     "two flinches", "milk drips, bowl clonks, flakes bounce", "the wrecked kitchen", "disbelief",
     "close", "a splat, a clonk, pattering flakes", "bowl on his head"))
B("S14e+0.35", "twist", "close: he turns slowly to the camera, utterly unimpressed, milk dripping",
  "the end", {"type": "close", "az": 0, "height": 0.85, "dist": 1.0, "aim_dz": 0.15, "lens": 40, "move": "push", "amount": 0.08},
  [[M, "look", "S14e+0.4", None, {"at": [1.5, -2.3, 0.95]}], [M, "face", "S14e+0.45", None, {"face": "unimpressed"}],
   [M, "blink", "S14e+0.95", "S14e+1.2", {}], [M, "shrug", "S14e+1.5", "S14e+2.1", {"blend": 10}]],
  st("(end)", "Max stares into the lens, bowl on his head", "(punchline)", "a slow head turn, a tiny shrug",
     "a last drip", "-", "unimpressed", "close, slow push", "one drip", "end"))

# ---- Max's body path: floats from the chair, drifts, somersaults, hangs under the fridge, swims clear, lands
FLOAT = {"path": [["S1+0.7", 0.3, -0.62, 0.45], ["S2+0.45", 0.3, -0.41, 0.25], ["S3+0.05", 0.3, -0.43, 0.33], ["S3+0.35", 0.32, -0.43, 0.3],
                  ["S3+0.95", -0.25, -0.78, 0.55], ["S4-0.08", -1.5, -0.5, 0.5], ["S4+0.15", -1.42, -0.52, 0.52],
                  ["S5+1.9", -1.35, -0.55, 0.55], ["S7+0.3", -0.2, -0.4, 0.72],
                  ["S8+0.4", 1.5, -0.2, 0.82], ["S10-0.05", 1.52, -0.22, 0.78], ["S11-0.1", 1.5, -1.17, 0.74]],
         "spin": [["S2+0.1", 0.0, 0.0, 0.0], ["S2+0.6", 0.6, 0.0, 0.0], ["S3+0.35", 0.6, 0.0, 0.0], ["S3+0.9", 0.35, -0.7, 0.8], ["S4-0.08", 0.0, -0.15, 1.571],
                  ["S4+0.3", 0.0, 0.0, 1.571], ["S6+0.4", 0.0, 0.0, 1.571], ["S7+0.4", 0.0, 0.0, 0.0], ["S9+1.6", 0.0, 0.0, 0.0],
                  ["S10+0.2", 1.25, 0.0, 3.1416], ["S11-0.6", 1.2, 0.0, 3.1416], ["S11-0.15", 0.3, 0.0, 3.1416]],
         "kick": 0.25, "tuck": 0.3}
beats[0]["do"] += [[M, "float", "S1-0.1", "S11-0.1", FLOAT], [M, "land", "S11-0.1", "S14e+2.0", {"seat": 0.12, "at": SEAT}]]

grav_room = [[0, 1.0], ["S0+0.59", 1.0], ["S0+0.6", 0.0], ["S11-0.11", 0.0], ["S11-0.1", 1.0]]
grav_street = [[0, 1.0], ["S0+0.59", 1.0], ["S0+0.6", 0.0], ["S11+0.89", 0.0], ["S11+0.9", 1.0]]
flk = [f"flake{i}" for i in range(1, 9)]
# ---- (mayhem, 2026-12-04) colour + light direction: brighter, more saturated morning; the fridge beats go dark, cool
# and red-rimmed with a glowing fridge; gravity's return flashes; the payoff and punchline are warm and lit on Max.
PALETTE = {"k_wall": "#f2e6cf", "k_cab": "#2f72cc", "k_chair": "#ec5a34", "k_tile": "#d4ede8",
           "cushion_m": "#ea2f6d", "k_china_rim": "#ff6b3d", "bowl_m": "#ff4a28", "cbox_m": "#ffc21f", "milk_b": "#2f7fe6",
           "mug_m": "#22b8dc", "kettle_m": "#ff3d2e"}
DANGER0, DANGER1, CRASH = "S7-0.3", "S7+0.35", "S11-0.1"
EXPOSURE = [[0, -0.35], [DANGER0, -0.35], [DANGER1, -0.48], [CRASH + "", -0.48], [CRASH, -0.48],
            ["S11-0.08", 0.4], ["S11+0.1", -0.2], ["S12-0.06", -0.25], ["S12+0.02", -0.25], ["S12+0.05", 0.3],
            ["S12+0.25", -0.25], ["S13-0.3", -0.22]]
EXPOSURE = [k for i, k in enumerate(EXPOSURE) if i == 0 or k[0] != EXPOSURE[i - 1][0]]
LIGHT_KEYS = {"k_sun": [[0, 1.15], [DANGER0, 1.15], [DANGER1, 0.7], ["S11-0.12", 0.7], ["S11-0.06", 1.2]],
              "k_window": [[0, 1.1], [DANGER0, 1.1], [DANGER1, 0.7], ["S11-0.12", 0.7], ["S11-0.06", 1.1]],
              "k_fill": [[0, 1.1], [DANGER0, 1.1], [DANGER1, 0.95], ["S11-0.12", 0.95], ["S11-0.06", 1.1]],
              "k_pendant": [[0, 1.3, "#ffcf8a"], [DANGER0, 1.3, "#ffcf8a"], [DANGER1, 1.4, "#ffa070"], ["S11-0.12", 1.4, "#ffa070"],
                            ["S11-0.06", 1.3, "#ffcf8a"]]}
ADD_LIGHTS = [  # the fridge's own light, glowing out of the open door while it hangs over him
    {"name": "fridge_glow", "type": "POINT", "at": [-1.97, 2.0, 1.2], "energy": 70, "color": "#a8dcff", "parent": "fridge",
     "keys": [[0, 0], ["S7+0.35", 0], ["S7+0.7", 1], ["S12-0.6", 1], ["S12-0.45", 0]]},
    # a red danger rim from beyond the fridge onto Max while he's under it
    {"name": "danger_rim", "type": "SPOT", "at": [2.4, 0.9, 2.3], "aim": [1.5, -0.3, 1.2], "energy": 45, "cone": 28,
     "color": "#ff5a3a", "keys": [[0, 0], [DANGER0, 0], [DANGER1, 1], ["S11-0.12", 1], ["S11-0.06", 0]]},
    # (QC: Max went black under the fridge) a cool front fill keeps his face readable while the room is dark
    {"name": "danger_fill", "type": "AREA", "at": [1.9, -2.1, 1.0], "aim": [1.5, -0.3, 1.45], "energy": 90, "size": 1.0,
     "color": "#cfe0ff", "keys": [[0, 0], [DANGER0, 0], [DANGER1, 1], ["S11-0.12", 1], ["S11-0.06", 0]]},
    # the payoff + punchline: a warm key on Max where he lands, so his face pops
    {"name": "hero_key", "type": "SPOT", "at": [1.5, -2.2, 1.9], "aim": [1.5, -1.2, 0.75], "energy": 140, "cone": 45,
     "color": "#fff0d8", "keys": [[0, 0], ["S12-0.5", 0], ["S12+0.3", 1]]}]
#   grade: [t, saturation, contrast, vignette, "#tint", tint amount]
GRADE = [[0, 1.1, 5, 0.08], [DANGER0, 1.1, 5, 0.08], [DANGER1, 1.0, 10, 0.3, "#3d5fa8", 0.12],
         ["S11-0.12", 1.0, 11, 0.34, "#3d5fa8", 0.13], ["S11-0.06", 1.08, 9, 0.14], ["S12+0.6", 1.06, 7, 0.12],
         ["S13-0.3", 1.1, 6, 0.1, "#ffb060", 0.05], ["S14e+0.35", 1.1, 7, 0.14, "#ffb060", 0.04]]
spec = {
    "name": "gravity_rework", "title": "WHAT IF GRAVITY DISAPPEARED? (Max)",
    "acting": {"wants": "breakfast, then to enjoy it, then to get out from under the fridge",
               "problem": "gravity goes; a 200 kg fridge drifts over him and gravity is coming back",
               "physical": "eats, grabs, floats, ducks a pan, poses, flips, pushes the fridge, swims clear, lands, pats himself, brushes his shoulder",
               "changes": "the whole kitchen and street float, then crash; china smashes; the floor cracks",
               "emotion": "sleepy -> wonder -> panic -> joy -> dread -> panic -> desperation -> shock -> smug -> unimpressed",
               "surprise": "the fridge hangs a beat, then misses him by an inch; then his breakfast lands on his head",
               "ending": "bowl on his head, milk dripping, a deadpan look into the lens"},
    "sentences_check": 15, "tail": 2.4, "set": "kitchen", "kitchen": {"chaos": True, "mayhem": True}, "storm": 0,
    "env": {"exposure": EXPOSURE}, "story_standard": True,
    "palette": PALETTE, "light_keys": LIGHT_KEYS, "add_lights": ADD_LIGHTS, "grade": GRADE,
    "caption_style": "pop",                        # studio/references/STYLE_GUIDE.md: word-by-word captions
    "music": {"bpm": 128, "cues": [[0.0, "playful"], ["S7-0.25", "tense"], ["S9+1.0", "stop"], ["S10-0.1", "tense"],
                                   ["S11-0.1", "hit"], ["S13-0.25", "playful"], ["S14-0.5", "stop"], ["S14e+0.9", "playful"]]},
    "cast": {"nina": {"at": [0.3, -0.48], "face": 180, "torch": False, "style": "max", "outfit": "max_home"}},
    "hinges": {**{f"wcd{i}": [[0, 0], [f"S3+{0.2 + 0.04 * i:.2f}", 0], [f"S3+{0.32 + 0.04 * i:.2f}", 16], [f"S3+{0.46 + 0.04 * i:.2f}", 2],
                               [f"S3+{0.6 + 0.04 * i:.2f}", 11], [f"S3+{0.76 + 0.04 * i:.2f}", 0],
                               ["S5", 0], [f"S5+{0.18 + 0.05 * abs(i - 1):.2f}", 0], [f"S5+{0.38 + 0.05 * abs(i - 1):.2f}", 118]] for i in range(6)},
               # the fridge door twitches twice before it breaks free (foreshadowing), then swings open
               "fridge_door": [[0, 0], ["S4+0.45", 0], ["S4+0.6", 20], ["S4+0.8", 0], ["S5+1.6", 0], ["S5+1.75", 14], ["S5+1.95", 0],
                               ["S7+0.4", 0], ["S8+0.2", 100], ["S12-0.8", 100], ["S12-0.5", 0]]},
    "crack": "fridge",
    "slides": {"kd0": [["S4-0.08", 0.0], ["S4+0.12", 0.3]], "kd1": [["S4+0.05", 0.0], ["S4+0.3", 0.22]]},
    "sfx": [["S4-0.08", "thud"], ["S5+0.2", "clang"], ["S4+0.0", "whoosh"], ["S4+0.6", "whoosh"], ["S5+1.5", "knock"], ["S1+0.05", "kick"],
            # (mayhem) every new piece of chaos gets its sound: rattles, creaks, near-miss whooshes, a much bigger crash
            ["S0+0.62", "whoosh"], ["S3+0.3", "rattle"], ["S3+0.35", "creak"], ["S3+0.55", "scrape"], ["S3+0.7", "rattle"],
            ["S4+0.05", "rattle"], ["S4+0.55", "creak"], ["S5+0.45", "rattle"], ["S5+0.8", "whoosh"], ["S5+1.0", "whoosh"],
            ["S5+1.75", "creak"], ["S7+0.05", "sting"], ["S7+0.45", "creak"], ["S8+0.5", "creak"], ["S9+0.35", "creak"],
            ["S10+0.15", "whoosh"], ["S10+0.75", "whoosh"], ["S10+1.35", "whoosh"],
            ["S11-0.1", "impact"], ["S11+0.12", "impact"], ["S11-0.06", "smash"], ["S11+0.04", "smash"], ["S11+0.16", "smash"], ["S11+0.3", "rattle"],
            ["S14+0.5", "smack"]],
    "zerog": {
        "gravity": grav_room, "gravity_regions": {"street": grav_street},
        "flakes": 110, "flake_scale": 2.2, "flakes_v": 2.3, "milk": True, "milk_drops": 30,
        "pushers": ["nina.head", "nina.chest", "nina.pelvis", "nina.handR", "nina.handL"],
        "bodies": {
            "table": {"float": {"v": [-0.1, 0.26, 0.14], "w": [0.3, 0.12, -2.3], "at": "S3+0.1"}, "rest": "up", "mass": 12},
            "chair_max": {"float": {"v": [0.45, -0.2, 0.18], "w": [1.1, 0.3, 0.6], "at": "S1+0.05"}, "rest": "side", "bounce": 0.45},
            "chair_far": {"float": {"v": [0.3, 0.45, 0.16], "w": [1.2, -0.8, 1.7], "at": "S3+0.35"}, "rest": "side", "bounce": 0.45},
            "cushion": {"float": {"v": [-0.25, 0.15, 0.12], "w": [1.5, 1.8, 0.9]}, "bounce": 0.6},
            # (mayhem) fruit lifts off the table with the cereal and keeps tumbling in the background; bounces on the crash
            **{fid: {"float": {"v": [0.05 * ((k % 3) - 1), -0.04 + 0.03 * k, 0.12 + 0.025 * k], "w": [2.0 + k, 1.2, -1.5 + 0.6 * k]},
                     "rest": "free", "mass": 0.2, "bounce": 0.65} for k, fid in enumerate(("apple0", "orange0", "lemon0", "apple1", "orange1", "apple2"))},
            **{f"cup{i}": {"float": {"v": [0.5, 0.07 * (i - 4.5), 0.06], "w": [2.0, 1.0, 1.6], "at": f"S5+{0.5 + 0.08 * (i - 3):.2f}"},
                           "rest": "side", "bounce": 0.4} for i in range(3, 7)},
            **{b: {"float": {"v": [0.32, 0.12 * (2 * k - 1), 0.28], "w": [2.4, 1.0 - 2.0 * k, 1.8], "at": "S4+0.02"},
                   "rest": "side", "mass": 0.5, "bounce": 0.5} for k, b in enumerate(("bottle0", "bottle1"))},
            "box": {"float": {"v": [0.35, 0.3, 0.28], "w": [2.6, 0.9, 1.5], "at": "S2-0.3"}, "rest": "side"},
            "carton": {"float": {"v": [-0.35, 0.3, 0.3], "w": [2.0, 0.3, 1.6], "at": "S3+0.25"}, "rest": "side"},
            "mug": {"float": {"v": [-0.5, 0.25, 0.25], "w": [3.0, 1.5, 2.0], "at": "S3+0.15"}, "rest": "side"},
            "spoon": {"float": {"v": [0.0, 0.0, 0.0], "w": [0, 0, 0]}},
            "bowl": {"float": {"v": [0.0, 0.0, 0.0], "w": [0.0, 0.0, 0.0]}},
            **{f"plate{i}": {"float": {"v": [0.75 + 0.08 * (i % 3), 0.12 * (i - 2.5), 0.06 + 0.05 * (i // 3)],
                                       "w": [0.6, 0.4, 6.0 + i], "at": f"S5+{0.3 + 0.07 * i:.2f}"}, "rest": "free", "bounce": 0.45} for i in range(6)},
            **{f"plate{i}": {"float": {"v": [0.6 + 0.1 * (i % 4), 0.1 * ((i % 5) - 2), 0.04 + 0.04 * (i % 3)],
                                       "w": [0.7, 0.3, 5.5 + 0.3 * i], "at": f"S5+{0.4 + 0.045 * (i - 6):.2f}"}, "rest": "free", "bounce": 0.45} for i in range(6, 18)},
            **{f"cup{i}": {"float": {"v": [0.45, 0.06 * (i - 1), 0.05], "w": [1.5, 0.8, 1.2], "at": f"S5+{0.45 + 0.1 * i:.2f}"},
                           "rest": "side"} for i in range(3)},
            **{u: {"float": {"v": [0.35 + 0.05 * k, -0.05 + 0.06 * k, 0.12 + 0.03 * k], "w": [0.5, 0.3, 3.0 + k], "at": f"S4+{0.15 + 0.06 * k:.2f}"},
                   "rest": "side", "mass": 0.2} for k, u in enumerate(("fork0", "knife0", "spatula0", "ladle0"))},
            "toaster": {"float": {"v": [0.2, 0.25, 0.2], "w": [0.8, 0.7, 0.5], "at": "S4-0.05"}, "rest": "side", "mass": 2},
            "kettle": {"float": {"v": [0.25, 0.15, 0.3], "w": [0.6, -0.9, 0.5], "at": "S4+0.0"}, "rest": "side", "mass": 1.5},
            "pan": {"float": {"v": [0.0, 0.0, 0.0], "w": [0, 0, 0]}, "rest": "up", "mass": 1.2},
            "fridge": {"float": {"v": [0.03, -0.02, 0.06], "w": [0.0, 0.04, 0.02]}, "rest": "free", "mass": 200},
            "car": {"float": {"v": [0.03, 0.0, 0.3], "w": [0.005, 0.012, 0.004]}, "mass": 900, "bounce": 0.18},
            "bin1": {"float": {"v": [0.02, 0.02, 0.36], "w": [0.6, 0.3, 0.4]}, "rest": "side", "mass": 8},
            "bin2": {"float": {"v": [-0.03, 0.01, 0.3], "w": [-0.4, 0.5, 0.2]}, "mass": 8},
            "bin3": {"float": {"v": [0.04, 0.03, 0.33], "w": [0.3, -0.6, 0.4]}, "rest": "side", "mass": 8},
            "bike": {"float": {"v": [0.04, 0.0, 0.38], "w": [0.4, 0.8, 0.3]}, "rest": "side", "mass": 12},
            "bike2": {"float": {"v": [-0.05, 0.02, 0.34], "w": [-0.5, 0.6, 0.2]}, "rest": "side", "mass": 12},
            "cone0": {"float": {"v": [0.05, 0.0, 0.4], "w": [1.2, 0.4, 0.8]}, "rest": "side", "mass": 2},
            "cone1": {"float": {"v": [-0.04, 0.03, 0.36], "w": [-0.8, 1.0, 0.5]}, "rest": "side", "mass": 2},
            "ball": {"float": {"v": [0.06, 0.02, 0.45], "w": [2, 1, 0]}, "mass": 0.5, "bounce": 0.5},
            "dog": {"float": {"v": [0.0, 0.0, 0.2], "w": [0, 0, 0]}, "rest": "up", "mass": 20},
            "neighbour": {"float": {"v": [0.14, 0.02, 0.2], "w": [0.12, 0.35, 0.08]}, "rest": "free", "mass": 70},
            "jogger": {"float": {"v": [0.0, 0.0, 0.1], "w": [0.0, 0.0, 0.0]}, "rest": "free", "mass": 60},
            "commuter": {"float": {"v": [0.02, -0.03, 0.18], "w": [0.2, 0.05, -0.15]}, "rest": "free", "mass": 80}},
        "attach": [{"id": "spoon", "t0": 0.0, "t1": "S1+0.25", "to": "nina.handR", "off": [0, 0, 0.0]},
                   {"id": "bowl", "t0": 0.0, "t1": "S1+0.2", "to": [0.3, -0.05, 0.765]},   # stays down: his face is clear
                   {"id": "pan", "t0": 0.0, "t1": "S4-0.08", "to": [-2.26, -0.15, 0.93]},
                   {"id": "bowl", "t0": "S6+0.0", "t1": "S14+0.7", "to": CEIL_BOWL},
                   {"id": "milkblob", "t0": "S6+0.5", "t1": "S14+0.15", "to": CEIL_MILK},
                   *[{"id": fid, "t0": "S6+1.0", "t1": f"S14+{0.85 + 0.07 * k:.2f}",
                      "to": [CEIL_BOWL[0] + 0.12 * ((k % 3) - 1), CEIL_BOWL[1] + 0.1 * ((k // 3) - 1), 2.52]} for k, fid in enumerate(flk)]],
        "glide_to": [{"id": "bowl", "t0": "S1+0.2", "t1": "S2+0.6", "to": [0.35, -0.05, 1.95]},
                     {"id": "bowl", "t0": "S2+0.6", "t1": "S6+0.0", "to": CEIL_BOWL, "q": [180, 0, 0]},
                     {"id": "milkblob", "t0": "S1+0.6", "t1": "S6+0.5", "to": CEIL_MILK},
                     *[{"id": fid, "t0": "S1+0.6", "t1": "S6+1.0",
                        "to": [CEIL_BOWL[0] + 0.12 * ((k % 3) - 1), CEIL_BOWL[1] + 0.1 * ((k // 3) - 1), 2.52]} for k, fid in enumerate(flk)],
                     {"id": "chair_max", "t0": "S3-0.15", "t1": "S3+1.3", "to": [-0.9, 1.75, 1.7], "q": [70, 25, 140], "ease": "out"},
                     {"id": "fridge", "t0": "S7-0.2", "t1": "S8+0.6", "to": FR_HANG, "q": FR_Q},
                     {"id": "fridge", "t0": "S9+0.0", "t1": "S12-0.45", "to": FR_LOW, "q": FR_Q},
                     {"id": "dog", "t0": "S1+0.0", "t1": "S6-0.2", "to": [4.6, 6.4, 1.5], "q": [0, 0, -90]},
                     {"id": "dog", "t0": "S6-0.2", "t1": "S7+0.3", "to": [0.2, 6.4, 1.7], "q": [0, 0, -90], "ease": "linear"},
                     {"id": "jogger", "t0": "S1+0.0", "t1": "S6-0.2", "to": [1.0, 5.4, 1.75], "q": [0, 0, 90]},
                     {"id": "jogger", "t0": "S6-0.2", "t1": "S7+0.3", "to": [1.9, 5.4, 1.82], "q": [0, 0, 90], "ease": "linear"},
                     # the pan: popped off the hob by his impact, spins at his head (he ducks), slams into the cupboards
                     {"id": "pan", "t0": "S4-0.08", "t1": "S4+0.3", "to": [-1.95, -0.4, 1.5], "q": [170, 30, 0], "ease": "out"},
                     {"id": "pan", "t0": "S4+0.3", "t1": "S4+0.85", "to": "nina.head", "off": [0.0, 0.0, 0.3], "q": [10, 80, 0], "ease": "in"},
                     {"id": "pan", "t0": "S4+0.85", "t1": "S5+0.2", "to": [-2.15, -1.3, 1.85], "q": [175, 20, 0], "ease": "linear"},
                     {"id": "cup1", "t0": "S5+1.05", "t1": "S5+1.45", "to": "nina.head", "off": [0.0, 0.0, 0.22], "ease": "in"}],
        "attach_extra_note": "fridge holds at FR_HANG between its glides",
        "impulses": [{"t": "S1+0.25", "id": "spoon", "dv": [0.05, 0.1, 0.35], "dw": [3.0, 1.0, 2.0]},
                     {"t": "S5+0.22", "id": "pan", "dv": [-0.2, 1.3, -0.1], "dw": [4.0, 2.0, 6.0]},
                     {"t": "S5+1.47", "id": "cup1", "dv": [0.6, 0.4, 0.5], "dw": [5.0, 3.0, 2.0]}],
        "drop_to": [{"id": "fridge", "t0": "S12-0.45", "t1": "S12+0.05", "to": FR_LAND, "q": FR_Q},
                    {"id": "milkblob", "t0": "S14+0.15", "t1": "S14+0.5", "to": "nina.head", "off": [0, -0.02, 0.26]},
                    {"id": "bowl", "t0": "S14+0.7", "t1": "S14+0.95", "to": "nina.head", "off": [0, 0, 0.30], "flip": True},
                    *[{"id": fid, "t0": f"S14+{0.85 + 0.07 * k:.2f}", "t1": f"S14+{1.15 + 0.07 * k:.2f}", "to": "nina.head",
                       "off": [0.07 * ((k % 3) - 1), 0.06 * ((k // 3) - 1), 0.39]} for k, fid in enumerate(flk)]]},
    "extras": [{"id": "neighbour", "body": "neighbour", "at": [-1.4, 6.2, 1.0], "style": "nina", "act": "flail", "face": "panic"},
               {"id": "jogger", "body": "jogger", "at": [2.0, 5.4, 1.0], "style": "nina", "outfit": "ped_jogger", "act": "pump",
                "p": {"rate": 2.4}, "legs": {"rate": 2.4, "amp": 0.3, "lift": 0.18}, "face": "confused"},
               {"id": "commuter", "body": "commuter", "at": [-0.3, 7.6, 1.0], "style": "nina", "outfit": "ped_commuter",
                "act": "look_hands", "face": "wonder"}],
    "beats": beats}
# the fridge must hold between its two glides (S8+0.4 .. S9): attach it there
spec["zerog"]["attach"].append({"id": "fridge", "t0": "S8+0.6", "t1": "S9+0.0", "to": FR_HANG})
spec["zerog"].pop("attach_extra_note")
json.dump(spec, open(os.path.join(HERE, "spec.json"), "w"), indent=1)
print(len(beats), "beats")
