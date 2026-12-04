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
FR_LOW = [1.5, -0.45, 1.55]          # ... and sinks after him
FR_LAND = [1.5, -0.5, 0.36]         # lands ~8 cm behind his head (he flinches forward, never back into it)
FR_Q = [0, 90, 0]                    # door side down, long axis along x
CEIL_BOWL = [1.5, -1.17, 2.47]
CEIL_MILK = [1.58, -1.11, 2.42]
WIN_DOG0, WIN_DOG1 = [-2.8, 3.2, 1.72], [2.9, 3.2, 1.8]

# ---- S0 "At 8:14 on a Tuesday, gravity switched off."  (gravity goes at S0+0.6, under a second in)
B(0.0, "hook", "medium across the table: Max, half asleep, lifts a spoonful; the cornflakes and milk rise out of the bowl",
  "gravity is going", {"type": "medium", "az": 30, "height": 1.05, "dist": 1.6, "move": "push", "amount": 0.12},
  [[M, "sit_chair", 0.0, "S3+0.1", {"seat": 0.47}], [M, "eat", 0.0, "S0+1.6", {"times": 1, "stop": 0.75}],
   [M, "face", 0.0, None, {"face": "exhausted"}], [M, "look", "S0+0.9", None, {"at": [0.3, -0.05, 1.05]}],
   [M, "face", "S0+1.0", None, {"face": "confused"}]],
  st("At 8:14 on a Tuesday,", "Max eats; flakes and a milk blob lift out of his bowl", "breakfast",
     "spoon halfway, he stops and stares", "flakes and milk float up", "morning kitchen", "sleepy -> puzzled",
     "medium, push in", "crunch, then a rising shimmer", "Max seated, spoon in hand"))
B("S0+1.7", "discovery", "close: cornflakes and milk droplets drift up past his face; his eyes follow them up",
  "it's real", {"type": "close", "az": 70, "height": 1.0, "dist": 1.1, "lens": 30, "move": "push", "amount": 0.1},
  [[M, "look", "S0+1.8", None, {"at": [0.25, -0.2, 1.6]}], [M, "face", "S0+2.0", None, {"face": "wonder"}],
   [M, "jolt", "S0+2.6", "S0+3.1", {}]],
  st("gravity switched off.", "flakes tumble upward past his eyes, a wobbling milk blob", "(the event)",
     "eyes and head follow the flakes up", "flakes spin, milk wobbles", "everything on the table stirs",
     "wonder", "close, slow push", "a soft whoosh, tinkling flakes", "spoon still in hand"))
# ---- S1 "Max's breakfast left first."
B("S1-0.15", "reaction", "low over the table: the bowl lifts away; the spoon spins out of his fingers; he grabs and misses",
  "his breakfast is leaving", {"type": "low", "az": 35, "height": 0.9, "dist": 1.5},
  [[M, "reach", "S1+0.0", "S1+1.3", {"hand": "R", "at": [0.33, -0.15, 1.05], "arrive": 0.7, "blend": 12}],
   [M, "face", "S1+0.15", None, {"face": "surprised"}], [M, "look", "S1+0.1", None, {"at": [0.35, -0.05, 1.3]}]],
  st("Max's breakfast left first.", "bowl, spoon and flakes float off; his grab closes on air", "get it back",
     "a lunge with the right hand", "the spoon spins away", "breakfast hangs in the air", "surprise",
     "low angle across the table", "a swish, a clink", "bowl rising to the ceiling"))
# ---- S2 "Then the plates."
B("S2-0.2", "problem", "insert at the counter: the wall cupboards burst open; plates and cups sail out, spinning",
  "it's not just breakfast", {"type": "fixed", "pos": [-0.6, -2.1, 1.55], "look": [-2.2, -0.9, 1.75], "subject": [-2.0, -1.0, 1.8], "lens": 24},
  [[M, "face", "S2", None, {"face": "shock"}], [M, "jolt", "S2+0.1", "S2+0.5", {}],
   [M, "look", "S2+0.05", None, {"at": [-2.2, -0.9, 1.75]}],
   [M, "point", "S2+0.7", "S3-0.25", {"at": [-2.2, -0.9, 1.9]}]],      # (ref01 pacing: the longer line needs acting)
  st("Then the plates.", "six cupboard doors swing open, plates and cups float out spinning", "(escalation)",
     "doors bang open", "plates spin out like frisbees", "the counter run", "shock", "fixed, counter",
     "creaks, china clinking", "plates airborne"))
# ---- S3 "The chairs."
B("S3-0.1", "problem", "full: his chair drifts out from under him; the far chair tumbles into the table; Max lifts off",
  "he is weightless too", {"type": "full", "az": 60, "height": 1.2, "dist": 2.6, "move": "crane_up", "amount": 0.3},
  [[M, "face", "S3", None, {"face": "panic"}], [M, "flail", "S3+0.1", "S4-0.1", {}]],
  st("The chairs.", "both chairs float; the far one bangs into the table; Max rises out of his seat", "stay down",
     "arms windmill", "chairs tumble and collide", "furniture in the air", "panic", "full, craning up",
     "chair legs knock", "Max floating from here"))
# ---- S4 "The entire kitchen."
B("S4-0.1", "problem", "high wide from the corner: toaster, kettle, table, everything afloat; a frying pan spins at Max and he ducks",
  "the whole kitchen", {"type": "fixed", "pos": [2.35, -2.2, 2.35], "look": [-0.6, 0.2, 1.1], "subject": "nina.head", "lens": 18},
  [[M, "recoil", "S4+0.75", "S4+1.3", {}], [M, "face", "S4+0.8", None, {"face": "scared"}],
   [M, "look", "S4+0.5", None, {"at": [-1.2, -0.5, 1.4]}]],
  st("The entire kitchen.", "everything floats; a frying pan spins past his head as he ducks", "survive the flying pan",
     "a sharp duck", "pan whistles past, toaster tumbles", "the kitchen is a zero-g mess", "fear",
     "high wide from the corner", "a whoosh past his ear", "pan flies on to the wall"))
# ---- S5 "Outside? Total chaos."
B("S5-0.1", "discovery", "exterior from across the road: a car rising, bins spilling, bikes, cones; the jogger swims, a neighbour flails, a commuter checks his hands",
  "the whole street", {"type": "fixed", "pos": [0.6, 11.5, 1.6], "look": [0.0, 5.6, 2.3], "subject": [-1.0, 6.5, 2.6], "lens": 26,
                       "move": "zoom", "amount": 0.08},
  [[M, "look_hands", "S5", "S6-0.1", {"blend": 10}]],
  st("Outside? Total chaos.", "the street floats: car, bins, bikes, cones, ball and three different reactions", "(scale)",
     "pedestrians tumble, swim, stare", "a bin spills, a car drifts up", "the whole street", "comedy",
     "exterior, slow zoom", "a car alarm, shouts", "street afloat"))
# ---- S6 "Max decided this was the best day of his life."
B("S6-0.15", "turn", "medium: Max laughs, throws a superhero pose and does a somersault among the floating flakes",
  "he loves it", {"type": "fixed", "pos": [2.45, 1.7, 1.9], "look": [1.2, -0.35, 1.15], "subject": "nina.head", "lens": 20},
  [[M, "fists_up", "S6-0.1", "S6+1.3", {"blend": 10}], [M, "face", "S6-0.1", None, {"face": "joy"}]],
  st("Max decided this was the best day of his life.", "Max poses and somersaults, grinning", "he thinks it's brilliant",
     "superhero pose, a full flip", "flakes swirl round him", "kitchen still floating", "joy", "medium, push in",
     "a whoop", "Max upright again after the flip"))
B("S6+1.45", "reaction", "over his shoulder to the window: a dog drifts past outside, paddling; Max does a double take",
  "the dog", {"type": "fixed", "pos": [1.0, -1.6, 1.45], "look": [-0.1, 2.6, 1.5], "subject": [0.0, 2.45, 1.5], "lens": 26},
  [[M, "look", "S6+1.5", None, {"at": [0.0, 3.0, 1.55]}], [M, "jolt", "S6+1.9", "S6+2.3", {}],
   [M, "face", "S6+1.95", None, {"face": "surprised"}]],
  st("(best day)", "a golden dog floats past the window paddling all four legs", "(comic aside)",
     "a double take", "the dog's legs paddle, tail wags", "the street through the window", "amazement",
     "over the shoulder, fixed", "a muffled woof", "dog continues off to the right"))
# ---- S7 "Then he saw the fridge."
B("S7-0.25", "suspense", "close: his grin dies as he turns; the fridge has left its corner",
  "danger", {"type": "close", "az": 30, "height": 1.0, "move": "push", "amount": 0.1},
  [[M, "look", "S7", None, {"at": [-1.2, 1.0, 1.5]}], [M, "face", "S7+0.1", None, {"face": "scared"}]],
  st("Then he saw the fridge.", "Max's smile drops, his eyes lock on something big", "fear",
     "head snaps round", "-", "the kitchen", "fear", "close", "a low drone", "fridge free of its corner"))
B("S7+0.9", "suspense", "low wide: the huge fridge tumbles out of its corner, door swinging open, gliding towards him",
  "the fridge", {"type": "fixed", "pos": [-0.8, -2.2, 0.5], "look": [0.8, 0.2, 1.5], "subject": "nina.head", "lens": 18},
  [[M, "hold_up", "S7+1.0", "S9+1.4", {}], [M, "face", "S7+1.0", None, {"face": "scared"}]],
  st("(the fridge)", "the fridge turns onto its back, door open, light glowing inside, drifting over Max", "get away",
     "hands up", "jars rattle in the door", "kitchen", "dread", "low wide", "a fridge hum, creaking", "fridge over Max"))
# ---- S8 "Two hundred kilos of fridge... drifting right above him."
B("S8+0.2", "suspense", "low from the floor: Max tiny underneath, the open fridge hanging over him like a lid",
  "it's right above him", {"type": "fixed", "pos": [2.3, -1.6, 0.25], "look": [1.5, -0.2, 1.45], "subject": "nina.head", "lens": 18},
  [[M, "look", "S8+0.2", None, {"at": [1.5, -0.2, 1.9]}]],
  st("Two hundred kilos of fridge...", "the fridge fills the top of frame over his head", "(threat)",
     "Max presses his palms up against it", "the fridge door hangs open", "kitchen", "dread",
     "low, from the floor", "a deep hum", "fridge 15 cm above his hands"))
B("S8+2.0", "suspense", "medium: palms pressed against the fridge, Max pushes; it doesn't budge",
  "he can't move it", {"type": "medium", "az": 70, "height": 1.2, "move": "push", "amount": 0.1},
  [[M, "face", "S8+2.0", None, {"face": "pain"}]],
  st("drifting right above him.", "he strains against it", "push it away",
     "arms locked, straining", "the fridge sways", "kitchen", "strain", "medium", "a creak", "fridge over Max"))
# ---- S9 "And everything was starting... to sink."
B("S9-0.1", "suspense", "wide: everything begins to drift down: chairs, plates, the table; the fridge sinks towards him",
  "gravity is coming back", {"type": "fixed", "pos": [-1.9, -2.25, 1.1], "look": [1.2, -0.3, 1.35], "subject": "nina.head", "lens": 20},
  [[M, "look", "S9+0.2", None, {"at": [1.5, -0.5, 0.0]}], [M, "face", "S9+0.3", None, {"face": "shock"}],
   [M, "jolt", "S9+0.35", "S9+0.8", {}]],
  st("And everything was starting...", "every object sinks a little; the fridge drops towards his head", "(deadline)",
     "he glances at the floor", "objects sag", "kitchen", "realisation", "wide", "a groan of the house", "fridge sinking"))
B("S9+1.6", "suspense", "close: he looks up at the fridge, then at us; pure panic",
  "he has to go", {"type": "close", "az": -20, "height": 1.0, "move": "push", "amount": 0.08},
  [[M, "look", "S9+1.6", None, {"at": [1.5, -0.3, 1.9]}], [M, "face", "S9+1.7", None, {"face": "panic"}],
   [M, "look", "S9+2.4", None, {"at": [1.5, -2.3, 1.2]}]],
  st("to sink.", "his eyes flick up to the fridge and back", "survive", "a gulp", "-", "kitchen", "panic",
     "close", "silence", "fridge 40 cm lower"))
# ---- S10 "Max swam for his life."
B("S10-0.1", "turn", "tracking: Max swims frantically out from under the sinking fridge, dodging a plate",
  "the escape", {"type": "track", "az": -70, "height": 1.0, "dist": 2.2},
  [[M, "swim", "S10", "S11-0.1", {}], [M, "face", "S10", None, {"face": "determined"}]],
  st("Max swam for his life.", "he breaststrokes away as the fridge comes down behind him", "get out from under it",
     "frantic swimming strokes", "plates and flakes swirl", "kitchen sinking", "desperation", "tracking side-on",
     "splashy air strokes", "Max clear of the fridge"))
# ---- S11 "Everything came crashing down."
B("S11-0.1", "payoff", "wide: gravity slams back: the table, chairs and appliances crash; plates shatter; Max drops onto his backside; the fridge still hangs",
  "the crash", {"type": "fixed", "pos": [-1.6, -2.15, 1.15], "look": [1.0, -0.4, 0.9], "subject": "nina.head", "lens": 18, "shake_on": ["crash", "impact"]},
  [[M, "face", "S11", None, {"face": "shock"}]],
  st("Everything came crashing down.", "everything falls at once; china shatters; Max lands on the floor", "(consequence)",
     "Max thumps down sitting", "plates break, chairs bounce and tip", "wreckage everywhere", "shock",
     "wide, shaking", "a huge crash, shattering china", "shards stay on the floor"))
B("S11+0.9", "payoff", "exterior: the car slams onto its springs, bins tip, the pedestrians drop in a heap; the dog lands on its feet and wags",
  "the street crashes", {"type": "fixed", "pos": [5.4, 6.4, 1.1], "look": [0.0, 5.6, 0.8], "subject": [0.0, 6.0, 0.8], "lens": 20,
                         "shake_on": ["crash"]},
  [[M, "cower", "S11+0.9", "S12-0.4", {}]],
  st("(street)", "car bounces, bins and bikes clatter, people fall in a heap, the dog lands neatly and wags", "(comedy)",
     "-", "the car alarm goes off", "the street", "comedy", "exterior fixed", "car crunch, alarm", "street wrecked"))
# ---- S12 "The fridge missed him by an inch."
B("S12-0.45", "payoff", "ground level: Max sits on the floor; the hanging fridge finally drops and slams down an inch behind him; the floor cracks",
  "the near miss", {"type": "fixed", "pos": [-0.4, -2.25, 1.0], "look": [1.4, -0.9, 0.45], "subject": "nina.head", "lens": 22,
                    "shake_on": ["heavy_crash"]},
  [[M, "cower", "S12+0.05", "S12+0.7", {}], [M, "face", "S12+0.05", None, {"face": "shock"}],
   [M, "look", "S12+0.6", None, {"at": [1.5, -0.5, 0.4]}]],
  st("The fridge missed him by an inch.", "the fridge smashes down right behind his back, the floor cracks", "(fate)",
     "a full-body jolt, then a look back", "floor cracks around the fridge", "the wrecked kitchen", "shock",
     "ground level, fixed", "an enormous boom", "fridge on the floor behind Max, crack stays"))
# ---- S13 "Not a scratch."
B("S13-0.2", "payoff", "medium: Max pats himself down, finds no damage, grins and brushes off his shoulder",
  "he survived", {"type": "medium", "az": -15, "height": 0.8, "dist": 1.1, "lens": 24, "move": "push", "amount": 0.08},
  [[M, "look_hands", "S13-0.1", "S13+0.7", {"blend": 8}], [M, "face", "S13+0.6", None, {"face": "smug"}],
   [M, "brush_shoulder", "S13+0.6", "S14+0.3", {"times": 2, "blend": 12}]],
  st("Not a scratch.", "he checks his hands and body, then grins and brushes his shoulder", "pride",
     "pats, grin, brush", "-", "wreckage all round", "triumph", "medium, push in", "smug silence", "Max sitting on the floor"))
# ---- S14 "Then his breakfast came back."
B("S14-0.3", "twist", "close: milk splats onto his head, the bowl lands upside down on top, cornflakes rain down",
  "the breakfast", {"type": "fixed", "pos": [0.6, -2.25, 0.3], "look": [1.5, -1.2, 1.0], "subject": "nina.head", "lens": 22},
  [[M, "jolt", "S14+0.5", "S14+0.9", {}], [M, "face", "S14+0.5", None, {"face": "disbelief"}],
   [M, "jolt", "S14+0.85", "S14+1.2", {}]],
  st("Then his breakfast came back.", "the milk, then the bowl, then the flakes land on his head", "(fate)",
     "two flinches", "milk drips, bowl clonks, flakes bounce", "the wrecked kitchen", "disbelief",
     "close", "a splat, a clonk, pattering flakes", "bowl on his head"))
B("S14e+0.35", "twist", "close: he turns slowly to the camera, utterly unimpressed, milk dripping",
  "the end", {"type": "close", "az": 0, "height": 0.85, "dist": 1.0, "aim_dz": 0.15, "lens": 40, "move": "push", "amount": 0.08},
  [[M, "look", "S14e+0.4", None, {"at": [1.5, -2.3, 0.95]}], [M, "face", "S14e+0.45", None, {"face": "unimpressed"}],
   [M, "shrug", "S14e+1.0", "S14e+1.6", {"blend": 10}]],
  st("(end)", "Max stares into the lens, bowl on his head", "(punchline)", "a slow head turn, a tiny shrug",
     "a last drip", "-", "unimpressed", "close, slow push", "one drip", "end"))

# ---- Max's body path: floats from the chair, drifts, somersaults, hangs under the fridge, swims clear, lands
FLOAT = {"path": [["S3+1.0", 0.45, -0.62, 0.85], ["S4+1.2", 0.85, -0.6, 1.0], ["S6+1.6", 1.3, -0.3, 0.98],
                  ["S8+0.4", 1.5, -0.2, 0.82], ["S10-0.05", 1.52, -0.22, 0.78], ["S11-0.1", 1.5, -1.17, 0.74]],
         "spin": [["S4+0.75", 0.0, 0.0, 0.0], ["S4+1.05", -0.35, 0.0, 0.0], ["S4+1.4", 0.0, 0.0, 0.0],
                  ["S6+0.15", 0.0, 0.0, 0.0], ["S6+1.25", 6.283, 0.0, 0.0], ["S6+1.27", 0.0, 0.0, 0.0],
                  ["S10+0.2", 1.25, 0.0, 3.1416], ["S11-0.6", 1.2, 0.0, 3.1416], ["S11-0.15", 0.3, 0.0, 3.1416]],
         "kick": 0.25, "tuck": 0.3}
beats[0]["do"] += [[M, "float", "S3+0.1", "S11-0.1", FLOAT], [M, "land", "S11-0.1", "S14e+2.0", {"seat": 0.12, "at": SEAT}]]

grav_room = [[0, 1.0], ["S0+0.59", 1.0], ["S0+0.6", 0.0], ["S11-0.11", 0.0], ["S11-0.1", 1.0]]
grav_street = [[0, 1.0], ["S0+0.59", 1.0], ["S0+0.6", 0.0], ["S11+0.89", 0.0], ["S11+0.9", 1.0]]
flk = [f"flake{i}" for i in range(1, 9)]
spec = {
    "name": "gravity_rework", "title": "WHAT IF GRAVITY DISAPPEARED? (Max)",
    "acting": {"wants": "breakfast, then to enjoy it, then to get out from under the fridge",
               "problem": "gravity goes; a 200 kg fridge drifts over him and gravity is coming back",
               "physical": "eats, grabs, floats, ducks a pan, poses, flips, pushes the fridge, swims clear, lands, pats himself, brushes his shoulder",
               "changes": "the whole kitchen and street float, then crash; china smashes; the floor cracks",
               "emotion": "sleepy -> wonder -> panic -> joy -> dread -> panic -> desperation -> shock -> smug -> unimpressed",
               "surprise": "the fridge hangs a beat, then misses him by an inch; then his breakfast lands on his head",
               "ending": "bowl on his head, milk dripping, a deadpan look into the lens"},
    "sentences_check": 15, "tail": 1.6, "set": "kitchen", "kitchen": {"chaos": True}, "storm": 0,
    "env": {"exposure": [[0, -0.4]]}, "story_standard": True,
    "caption_style": "pop",                        # studio/references/STYLE_GUIDE.md: word-by-word captions
    "music": {"bpm": 118, "cues": [[0.0, "playful"], ["S7-0.25", "tense"], ["S11-0.1", "hit"], ["S13-0.25", "playful"],
                                   ["S14-0.5", "stop"], ["S14e+0.35", "playful"]]},
    "cast": {"nina": {"at": [0.3, -0.48], "face": 180, "torch": False, "style": "max", "outfit": "max_home"}},
    "hinges": {**{f"wcd{i}": [["S2-0.2", 0], [f"S2+{0.1 + 0.07 * i:.2f}", 0], [f"S2+{0.45 + 0.07 * i:.2f}", 115]] for i in range(6)},
               "fridge_door": [["S7+0.4", 0], ["S8+0.2", 100], ["S12-0.8", 100], ["S12-0.5", 0]]},
    "crack": "fridge",
    "zerog": {
        "gravity": grav_room, "gravity_regions": {"street": grav_street},
        "flakes": 60, "flake_scale": 2.2, "flakes_v": 1.8, "milk": True, "milk_drops": 14,
        "pushers": ["nina.head", "nina.chest", "nina.pelvis", "nina.handR", "nina.handL"],
        "bodies": {
            "table": {"float": {"v": [-0.16, -0.04, 0.07], "w": [0.03, 0.05, 0.02], "at": "S2+0.5"}, "rest": "up", "mass": 12},
            "chair_max": {"float": {"v": [-0.18, 0.05, 0.12], "w": [0.5, 0.2, 0.3], "at": "S3-0.1"}, "rest": "side"},
            "chair_far": {"float": {"v": [-0.03, 0.05, 0.14], "w": [-0.3, 0.4, 0.2]}, "rest": "side"},
            "cushion": {"float": {"v": [0.06, -0.04, 0.16], "w": [0.5, 0.8, 0.3]}},
            "box": {"float": {"v": [0.06, -0.08, 0.18], "w": [0.6, 0.9, 0.5]}, "rest": "side"},
            "carton": {"float": {"v": [-0.05, -0.06, 0.16], "w": [0.8, 0.3, 0.6]}, "rest": "side"},
            "mug": {"float": {"v": [-0.03, -0.05, 0.14], "w": [1.0, 0.5, 0.8]}, "rest": "side"},
            "spoon": {"float": {"v": [0.0, 0.0, 0.0], "w": [0, 0, 0]}},
            "bowl": {"float": {"v": [0.0, 0.0, 0.05], "w": [0.1, 0.2, 0.1]}},
            **{f"plate{i}": {"float": {"v": [0.7 + 0.08 * (i % 3), 0.1 * (i - 2.5), 0.08 + 0.05 * (i // 3)],
                                       "w": [0.4, 0.3, 4.0 + i], "at": f"S2+{0.15 + 0.06 * i:.2f}"}, "rest": "free"} for i in range(6)},
            **{f"cup{i}": {"float": {"v": [0.3, 0.05 * (i - 1), 0.08], "w": [1.5, 0.8, 1.2], "at": f"S2+{0.5 + 0.1 * i:.2f}"},
                           "rest": "side"} for i in range(3)},
            "toaster": {"float": {"v": [0.12, 0.03, 0.2], "w": [0.5, 0.7, 0.3], "at": "S4-0.4"}, "rest": "side", "mass": 2},
            "kettle": {"float": {"v": [0.15, 0.06, 0.24], "w": [0.6, -0.4, 0.5], "at": "S4-0.3"}, "rest": "side", "mass": 1.5},
            "pan": {"float": {"v": [0.0, 0.0, 0.1], "w": [0, 0, 0.5], "at": "S4-0.2"}, "rest": "up", "mass": 1.2},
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
            "jogger": {"float": {"v": [-0.1, 0.0, 0.24], "w": [0.05, 0.1, 0.2]}, "rest": "free", "mass": 60},
            "commuter": {"float": {"v": [0.02, -0.03, 0.18], "w": [0.2, 0.05, -0.15]}, "rest": "free", "mass": 80}},
        "attach": [{"id": "spoon", "t0": 0.0, "t1": "S1+0.25", "to": "nina.handR", "off": [0, 0, 0.0]},
                   {"id": "bowl", "t0": "S6+0.0", "t1": "S14+0.7", "to": CEIL_BOWL},
                   {"id": "milkblob", "t0": "S6+0.5", "t1": "S14+0.15", "to": CEIL_MILK},
                   *[{"id": fid, "t0": "S6+1.0", "t1": f"S14+{0.85 + 0.07 * k:.2f}",
                      "to": [CEIL_BOWL[0] + 0.12 * ((k % 3) - 1), CEIL_BOWL[1] + 0.1 * ((k // 3) - 1), 2.52]} for k, fid in enumerate(flk)]],
        "glide_to": [{"id": "bowl", "t0": "S1+0.2", "t1": "S2+0.6", "to": [0.35, -0.05, 1.95]},
                     {"id": "bowl", "t0": "S2+0.6", "t1": "S6+0.0", "to": CEIL_BOWL, "q": [180, 0, 0]},
                     {"id": "milkblob", "t0": "S1+0.6", "t1": "S6+0.5", "to": CEIL_MILK},
                     *[{"id": fid, "t0": "S1+0.6", "t1": "S6+1.0",
                        "to": [CEIL_BOWL[0] + 0.12 * ((k % 3) - 1), CEIL_BOWL[1] + 0.1 * ((k // 3) - 1), 2.52]} for k, fid in enumerate(flk)],
                     {"id": "fridge", "t0": "S7-0.2", "t1": "S8+0.6", "to": FR_HANG, "q": FR_Q},
                     {"id": "fridge", "t0": "S9+0.0", "t1": "S12-0.45", "to": FR_LOW, "q": FR_Q},
                     {"id": "dog", "t0": "S1+0.0", "t1": "S6+0.8", "to": WIN_DOG0, "q": [0, 0, 90]},
                     {"id": "dog", "t0": "S6+0.8", "t1": "S7+1.0", "to": WIN_DOG1, "q": [0, 0, 90]}],
        "attach_extra_note": "fridge holds at FR_HANG between its glides",
        "impulses": [{"t": "S1+0.25", "id": "spoon", "dv": [0.05, 0.1, 0.35], "dw": [3.0, 1.0, 2.0]},
                     {"t": "S3+0.3", "id": "chair_far", "dv": [0.0, -0.55, 0.12], "dw": [1.0, 0.0, 0.5]},
                     {"t": "S4+0.2", "id": "pan", "dv": [2.7, -0.6, 0.95], "dw": [0, 0, 9.0]}],
        "drop_to": [{"id": "fridge", "t0": "S12-0.45", "t1": "S12+0.05", "to": FR_LAND, "q": FR_Q},
                    {"id": "milkblob", "t0": "S14+0.15", "t1": "S14+0.5", "to": "nina.head", "off": [0, -0.02, 0.26]},
                    {"id": "bowl", "t0": "S14+0.7", "t1": "S14+0.95", "to": "nina.head", "off": [0, 0, 0.30], "flip": True},
                    *[{"id": fid, "t0": f"S14+{0.85 + 0.07 * k:.2f}", "t1": f"S14+{1.15 + 0.07 * k:.2f}", "to": "nina.head",
                       "off": [0.07 * ((k % 3) - 1), 0.06 * ((k // 3) - 1), 0.39]} for k, fid in enumerate(flk)]]},
    "extras": [{"id": "neighbour", "body": "neighbour", "at": [-1.4, 6.2, 1.0], "style": "nina", "act": "flail", "face": "panic"},
               {"id": "jogger", "body": "jogger", "at": [2.0, 5.4, 1.0], "style": "nina", "outfit": "ped_jogger", "act": "swim", "face": "determined"},
               {"id": "commuter", "body": "commuter", "at": [-0.3, 7.6, 1.0], "style": "nina", "outfit": "ped_commuter",
                "act": "look_hands", "face": "wonder"}],
    "beats": beats}
# the fridge must hold between its two glides (S8+0.4 .. S9): attach it there
spec["zerog"]["attach"].append({"id": "fridge", "t0": "S8+0.6", "t1": "S9+0.0", "to": FR_HANG})
spec["zerog"].pop("attach_extra_note")
json.dump(spec, open(os.path.join(HERE, "spec.json"), "w"), indent=1)
print(len(beats), "beats")
