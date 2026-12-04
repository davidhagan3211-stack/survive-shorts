import json
M = "nina"
def st(narr, vis, mot, act, obj, env, emo, cam, snd, cont):
    return dict(narration=narr, visible=vis, motivation=mot, action=act, object=obj, environment=env, emotion=emo,
                camera=cam, sound=snd, continuity=cont)
CLOCK = [-1.955, -0.2, 0.74]
CEIL = [1.5, -0.5, 2.3]
beats = []
def B(t0, role, shows, reveals, shot, do, story):
    beats.append({"t0": t0, "role": role, "shows": shows, "reveals": reveals, "shot": shot, "do": do, "story": story})

# ---- S0 "At 8:14 on a Tuesday morning, gravity switched off."
B(0.0, "hook", "medium: Max, half asleep in his hoodie, shovels cereal into his mouth at the kitchen table",
  "an ordinary breakfast", {"type": "medium", "az": -40, "height": 1.15, "move": "push", "amount": 0.12},
  [[M, "sit_chair", 0.0, "S2+0.25", {"seat": 0.47}], [M, "eat", 0.0, "S0+3.0", {"times": 2, "stop": 0.75}],
   [M, "face", 0.0, None, {"face": "exhausted"}]],
  st("At 8:14 on a Tuesday morning,", "Max eats cereal, sleepy, at a sunny kitchen table", "breakfast before work",
     "spoon from bowl to mouth", "cornflakes and milk in the bowl, mug, cereal box", "kitchen, morning sun through the window",
     "sleepy routine", "medium, slow push in", "crunching, spoon on china, a fridge hum", "Max seated, spoon in the right hand"))
B("S0+1.25", "setup", "insert: the oven clock flicks from 08:13:59 to 08:14:00",
  "the exact moment; the countdown starts", {"type": "fixed", "pos": [-1.55, -0.2, 0.82], "look": CLOCK, "subject": CLOCK, "lens": 28},
  [[M, "face", "S0+1.3", None, {"face": "neutral"}]],
  st("8:14", "the green digits change to 08:14:00", "(the world, not Max)", "the clock ticks over",
     "seven-segment digits", "oven front, steam-free kitchen", "anticipation", "insert, locked off", "a digital tick, a low hum that cuts out",
     "clock reads 08:14:00 from here on"))
B("S0+2.15", "discovery", "close: the spoon stops halfway; the cornflakes keep rising past his face",
  "gravity has gone", {"type": "close", "az": -40, "height": 1.2, "move": "push", "amount": 0.1},
  [[M, "face", "S0+2.4", None, {"face": "confused"}], [M, "look", "S0+2.5", None, {"at": [0.3, -0.1, 1.35]}],
   [M, "jolt", "S0+3.6", "S0+4.2", {}]],
  st("gravity switched off.", "flakes and milk lift out of the bowl and drift up past his eyes", "he wants his breakfast",
     "the spoon freezes, he stares", "cornflakes tumble upwards, a milk blob wobbles up", "everything on the table starts to lift",
     "puzzled", "close, slow push", "a soft whoosh, tinkling flakes", "spoon still in his hand"))
# ---- S1 "Max noticed when his breakfast left without him."
B("S1-0.2", "reaction", "low over the table: the spoon slips out of his fingers; he grabs at it and misses",
  "his breakfast is leaving", {"type": "low", "az": 35, "height": 0.95, "dist": 1.5},
  [[M, "reach", "S1+0.25", "S1+1.7", {"hand": "R", "at": [0.36, -0.25, 1.15], "arrive": 0.5, "event": "grab"}],
   [M, "face", "S1+0.3", None, {"face": "surprised"}], [M, "look", "S1+0.2", None, {"at": [0.42, -0.1, 1.6]}]],
  st("Max noticed when his breakfast", "the spoon, bowl and milk float up out of reach; his grab closes on air", "get the spoon back",
     "a lunge upwards with the right hand", "spoon spins away, the bowl rises towards the ceiling", "breakfast hangs in the air",
     "surprise", "low angle across the table top", "a swish, a clink of spoon on bowl", "spoon and bowl now airborne"))
B("S1+2.0", "problem", "wide from behind: the whole kitchen floats: box, carton, mug and the far chair drift up",
  "it's not just the cereal", {"type": "fixed", "pos": [-0.35, -2.2, 2.15], "look": "nina.head", "lens": 22, "move": "zoom", "amount": 0.1},
  [[M, "hold_up", "S1+2.1", "S2-0.1", {}], [M, "face", "S1+2.1", None, {"face": "shock"}],
   [M, "look", "S1+2.2", None, {"at": [0.65, 0.6, 1.4]}]],
  st("left without him.", "the cereal box, milk carton, mug and the chair opposite all rise", "work out what's happening",
     "hands up, leaning back", "objects turn slowly in the air, colliding gently", "the room is full of floating things",
     "shock", "wide from behind him, slow orbit, window in the background", "soft bumps, a cupboard door creaks", "Max still seated"))
# ---- S2 "Naturally, he assumed it was a superpower."
B("S2", "turn", "full: Max lets go and floats up out of his chair, staring at his hands in wonder",
  "he thinks it's him", {"type": "full", "az": 70, "height": 1.3, "dist": 2.4, "move": "crane_up", "amount": 0.4},
  [[M, "float", "S2+0.25", "S3-0.15", {"path": [["S2+2.4", 0.32, -0.5, 0.95], ["S3-0.15", 0.36, -0.52, 1.25]],
                                        "spin": [["S3-0.15", 0.12, 0.05, 0.0]], "kick": 0.15, "tuck": 0.35}],
   [M, "look_hands", "S2+0.3", "S2+2.5", {"blend": 12}], [M, "face", "S2+0.3", None, {"face": "wonder"}]],
  st("Naturally,", "Max rises out of his chair, the chair drifts away below him", "he is thrilled",
     "lifts off, examines his hands", "the chair tips and floats away", "kitchen in zero gravity",
     "wonder", "full shot, craning up with him", "a rising shimmer, chair legs scraping", "Max airborne from now on"))
B("S2+2.55", "reaction", "medium: a superhero pose in mid-air, very pleased with himself",
  "overconfidence", {"type": "medium", "az": -40, "height": 1.6, "move": "push", "amount": 0.15},
  [[M, "fists_up", "S2+2.6", "S3-0.1", {"blend": 12}], [M, "face", "S2+2.6", None, {"face": "smug"}]],
  st("he assumed it was a superpower.", "Max strikes a superhero pose, floating, grinning", "he thinks he's special",
     "fists up, chest out", "flakes drift around him like confetti", "floating breakfast around him",
     "smug", "medium, push in", "a heroic swell, cut short", "the table is just in front of him"))
# ---- S3 "He tried swimming."
B("S3", "setup", "tracking side-on: he breaststrokes through the air over the table",
  "his plan: swim", {"type": "track", "az": 90, "height": 1.35, "dist": 1.9},
  [[M, "float", "S3-0.15", "S4+0.85", {"path": [["S4+0.85", 0.45, 0.12, 1.6]], "spin": [["S3+0.6", 0.95, 0.0, 0.0]],
                                       "kick": 0.85, "tuck": 0.0}],
   [M, "swim", "S3", "S4+0.8", {"period": 0.85, "blend": 14}], [M, "face", "S3", None, {"face": "determined"}]],
  st("He tried swimming.", "Max swims a clumsy breaststroke forward over the table", "test the superpower",
     "arms sweep, legs kick", "floating flakes swirl in his wake", "the table drifts beneath him",
     "determination", "tracking, side-on", "whooshing arm strokes", "moving towards the window, over the table"))
# ---- S4 "It went well, for about a second."
B("S4+0.15", "problem", "wide from up high: his kick hits the table; the table shoots to the floor and Max rockets into the ceiling",
  "every action has a reaction", {"type": "high", "az": 150, "height": 2.15, "dist": 2.2, "move": "pull", "amount": 0.2},
  [[M, "float", "S4+0.85", "S4+1.15", {"path": [["S4+1.15", 0.6, 0.1, 1.62]], "spin": [["S4+1.15", -0.15, 0.0, 0.0]],
                                        "kick": 0.0, "tuck": 0.0}],
   [M, "float", "S4+1.15", "S5+0.4", {"path": [["S4+1.9", 1.5, -0.5, 2.3]], "spin": [["S4+1.9", 1.45, 0.12, 0.0]],
                                       "kick": 0.6, "tuck": 0.1}],
   [M, "flail", "S4+1.2", "S5+0.3", {}], [M, "face", "S4+1.2", None, {"face": "panic"}],
   [M, "sfx", "S4+1.15", None, {"s": "thud"}], [M, "sfx", "S4+1.9", None, {"s": "thud"}]],
  st("It went well, for about a second.", "his feet slam the table: it jolts down to the floor, he shoots up and hits the ceiling",
     "he kicked too hard", "a big kick, then flailing", "the table crashes down and bounces, chairs tumble",
     "Max is pinned against the ceiling", "panic", "high angle, pulling back", "a wooden bang, then a thump on the ceiling",
     "Max now at the ceiling, face down"))
# ---- S5 "Outside, the whole street had the same problem."
B("S5-0.35", "discovery", "exterior, low: the street floats: a red car, wheelie bins and a bike drift up; the neighbour tumbles past, flailing",
  "it's the whole world", {"type": "fixed", "pos": [0.3, 13.0, 0.6], "look": [-0.6, 5.5, 2.0], "subject": [-0.6, 6.5, 1.8], "lens": 22,
                           "move": "zoom", "amount": 0.15},
  [[M, "flail", "S5+0.3", "S5+2.6", {}]],
  st("Outside, the whole street had the same problem.", "car, bins, bike and the neighbour float above the road",
     "(cutaway) show the scale", "the neighbour flails and spins", "the car turns slowly, a bin lid opens",
     "a sunny suburban street in zero gravity", "awe and comedy", "exterior low angle, slow zoom", "a car alarm, distant shouting",
     "street gravity off; things keep drifting"))
# ---- S6 "Then Max remembered the one rule of physics he'd learned at school."
B("S5+2.55", "clue", "low from the floor: Max spread against the ceiling turns his head towards the clock",
  "how long can this last?", {"type": "low", "az": 200, "height": 0.45, "dist": 2.1, "aim_dz": 0.0},
  [[M, "peer", "S6+0.2", "S6+0.9", {}], [M, "scratch_head", "S6+0.9", "S6+2.3", {"blend": 10}],   # (2026-12-04) real voice: "remembered" = a head scratch (no frozen hold)
   [M, "look", "S6+0.1", None, {"at": CLOCK}],
   [M, "face", "S6+0.15", None, {"face": "concentrating"}]],
  st("Then Max remembered", "pinned to the ceiling, Max cranes round to look at the oven clock", "find out how long this lasts",
     "peers across the kitchen", "the pendant lamp swings, cereal drifts past", "kitchen seen from the floor, everything above",
     "worry", "low angle from the floor", "a ticking that gets louder", "Max on the ceiling, face down"))
B("S6+2.0", "clue", "insert: the clock reads 08:14:03 and ticks to 08:14:04",
  "time's nearly up", {"type": "fixed", "pos": [-1.5, -0.02, 0.98], "look": CLOCK, "subject": CLOCK, "lens": 26, "move": "zoom", "amount": 0.15},
  [[M, "flail", "S6+2.0", "S6+3.0", {}], [M, "face", "S6+2.5", None, {"face": "shock"}]],
  st("the one rule of physics", "the digits flick to 08:14:04", "(the countdown)", "the clock ticks",
     "seven-segment digits", "oven front", "tension", "insert, slow zoom", "a loud tick", "08:14:04"))
B("S6+3.0", "reaction", "medium at ceiling height: the penny drops; he looks down",
  "he knows what's coming", {"type": "medium", "az": 55, "height": 1.95, "dist": 1.7},
  [[M, "jolt", "S6+3.1", "S6+3.6", {}], [M, "cover_head", "S6+3.7", "S7+0.1", {}],
   [M, "face", "S6+3.1", None, {"face": "scared"}]],
  st("he'd learned at school.", "Max flinches and stares down at the floor below", "he realises he'll fall",
     "a startled jolt, head turns down", "a floating mug knocks against him", "the hard tiled floor far below",
     "dawning fear", "medium at his height", "a gulp", "still at the ceiling"))
# ---- S7 "What goes up..."
B("S7", "suspense", "beside his head at the ceiling, looking straight down to the hard floor, chairs hanging in between",
  "it's a long way down", {"type": "fixed", "pos": [0.6, -0.4, 2.3], "look": "zg:table", "aim_dz": -0.6, "subject": "zg:table", "lens": 22, "move": "zoom", "amount": 0.25},
  [[M, "flail", "S7", "S8", {}], [M, "face", "S7", None, {"face": "scared"}]],
  st("What goes up...", "his view: the floor 2 metres below, floating chairs and flakes", "(his fear)",
     "his hands shake into view", "a chair turns slowly beneath him", "the floor waiting", "dread",
     "POV, a slow push (zoom)", "silence, heartbeat", "the cushion is visible floating near the far chair"))
# ---- S8 "He needed something soft." + S9 "Fast."
B("S8", "turn", "full at his level: he spots the floating cushion, stretches out and grabs it",
  "a plan", {"type": "full", "az": 60, "height": 1.85, "dist": 2.2},
  [[M, "look", "S8", None, {"at": [1.0, 0.1, 1.9]}], [M, "face", "S8+0.1", None, {"face": "determined"}],
   [M, "reach", "S8+0.2", "S8+1.9", {"hand": "R", "at": [1.3, 0.05, 2.1], "arrive": 0.7, "event": "grab"}]],
  st("He needed something soft.", "the cushion drifts by; he stretches and grabs it", "something to land on",
     "a long reach, fingers close on the cushion", "the cushion squashes in his grip", "the kitchen still floating",
     "focus", "full shot at ceiling height", "a soft fabric thump", "cushion in his right hand"))
B("S9", "turn", "medium: he flips upright and stuffs the cushion under his backside",
  "the plan in action", {"type": "medium", "az": 120, "height": 1.6, "dist": 1.8, "move": "push", "amount": 0.15},
  [[M, "float", "S5+0.4", "S12-0.1", {"path": [["S8+2.0", 1.5, -0.5, 2.3], ["S9+0.5", 1.5, -0.5, 1.65],
                                                ["S12-0.1", 1.5, -0.5, 1.66]],
                                       "spin": [["S8+2.0", 1.4, 0.0, 0.0], ["S9+0.5", -0.15, 0.0, 0.0]], "kick": 0.25, "tuck": 0.8}],
   [M, "hold_under", "S9", "S12+0.6", {"blend": 10}], [M, "face", "S9", None, {"face": "determined"}]],
  st("Fast.", "Max swings upright and jams the cushion beneath himself, gripping it", "be ready before gravity comes back",
     "a quick flip, hands wedge the cushion", "the cushion squashes under him", "everything still floating",
     "urgency", "medium, push in", "a fabric whump", "Max sitting in the air on the cushion"))
# ---- S10 "At 8:14 and five seconds, gravity came back."
B("S9+1.2", "suspense", "insert: 08:14:05",
  "zero", {"type": "fixed", "pos": [-1.58, -0.38, 0.7], "look": CLOCK, "subject": CLOCK, "lens": 30},
  [[M, "brace", "S9+1.2", "S10+1.7", {"blend": 12}], [M, "face", "S9+1.3", None, {"face": "scared"}],
   [M, "look", "S10-0.1", None, {"at": CLOCK}], [M, "look", "S10+0.7", None, {"at": [1.5, -0.4, 0.0]}]],
  st("At 8:14 and five seconds,", "the clock flicks to 08:14:05", "(the deadline)", "the clock ticks",
     "digits", "oven front", "tension", "insert, locked off", "the final tick, then silence", "08:14:05"))
B("S10+1.7", "payoff", "wide: everything in the kitchen drops at once; Max stays up there for one awful moment",
  "gravity is back, and Max hasn't noticed yet", {"type": "wide", "az": 205, "height": 1.35, "dist": 1.9, "move": "push", "amount": 0.12},
  [[M, "look", "S10+2.1", None, {"at": [1.5, -0.4, 0.0]}], [M, "jolt", "S10+2.1", "S10+2.6", {}],
   [M, "face", "S10+2.15", None, {"face": "shock"}], [M, "wave", "S10+2.9", "S11", {"arms": 1, "period": 0.5}],
   [M, "face", "S10+2.9", None, {"face": "nervous_laugh"}]],
  st("gravity came back.", "the table, chairs, box, mug and flakes crash to the floor; Max hangs in the air, then waves goodbye",
     "he is still holding his breath", "a jolt, a little wave", "everything smashes down and bounces",
     "the kitchen floor is covered in breakfast", "shock, then a nervous grin", "wide, slow push", "a huge crash, rattling cutlery",
     "Max hangs above the cushion"))
# ---- S11 "So did everything else."
B("S11", "payoff", "exterior: the car slams down on its springs, bins bounce, the bike clatters, the neighbour drops onto the road",
  "the street crashes too", {"type": "fixed", "pos": [5.2, 7.0, 1.2], "look": [-0.6, 7.0, 1.0], "subject": [-1.2, 8.0, 1.0], "lens": 22,
                             "move": "zoom", "amount": 0.12},
  [[M, "flail", "S11", "S12-0.1", {}]],
  st("So did everything else.", "car, bins, bike and the neighbour crash to the ground", "(cutaway) the consequences",
     "everything falls at once", "the car bounces, a bin lid flies off", "the street is a mess",
     "comedy", "exterior, slow zoom", "a car crunch, the alarm, a bin clatter", "street gravity back"))
# ---- S12 "The cushion worked perfectly."
B("S12", "payoff", "low: Max drops onto the cushion with a soft whump and grins; he brushes off his shoulder",
  "the plan worked", {"type": "low", "az": 25, "height": 0.4, "dist": 2.0, "move": "push", "amount": 0.15},
  [[M, "land", "S12-0.1", "S13e+2.45", {"seat": 0.26}], [M, "face", "S12+0.4", None, {"face": "surprised"}],
   [M, "face", "S12+0.9", None, {"face": "smug"}], [M, "brush_shoulder", "S12+0.9", "S12+2.6", {"times": 2, "blend": 10}]],
  st("The cushion worked perfectly.", "Max lands on the cushion, unhurt, and brushes his shoulder smugly", "he is proud of his plan",
     "drop, bounce, settle, brush", "the cushion squashes flat", "the wrecked kitchen around him", "triumph",
     "low angle, push in", "a soft whump, then smug silence", "Max sitting on the cushion on the floor"))
# ---- S13 "The cereal did not."
B("S12+2.2", "twist", "medium: the bowl, still stuck to the ceiling, lets go and lands upside down on his head",
  "the bowl", {"type": "fixed", "pos": [-0.6, 0.9, 0.9], "look": [1.4, -0.3, 1.65], "subject": "zg:bowl", "lens": 22},
  [[M, "jolt", "S13+0.6", "S13+1.0", {}], [M, "face", "S13+0.62", None, {"face": "disbelief"}]],
  st("The cereal did not.", "the cereal bowl drops from the ceiling and lands upside down on his head", "(fate)",
     "a flinch as it hits", "the bowl clonks on, milk splashes", "flakes all over the floor", "disbelief",
     "medium", "a hollow clonk, a splash", "bowl on his head"))
B("S13+0.9", "twist", "close: a long silent pause; one last cornflake drops onto the bowl",
  "the end", {"type": "close", "az": 10, "height": 1.0, "dist": 1.35, "aim_dz": 0.18, "lens": 40, "move": "push", "amount": 0.12},
  [[M, "look", "S13+0.95", None, {"at": [1.3, 0.62, 1.0]}],    # (2026-12-04) v3: the floor look from S10 still held, head swung
   [M, "look", "S13e+0.55", None, {"at": [1.5, -0.45, 2.2]}], [M, "look", "S13e+1.35", None, {"at": [1.3, 0.62, 1.0]}],
   [M, "face", "S13+1.0", None, {"face": "unimpressed"}], [M, "jolt", "S13e+1.65", "S13e+2.1", {}],
   [M, "face", "S13e+1.7", None, {"face": "disbelief"}]],
  st("(pause)", "a silent beat, then a single cornflake falls onto the upturned bowl", "(comic pause)",
     "a tiny twitch when the flake lands", "the flake bounces off the bowl", "the silent kitchen",
     "disbelief", "close, slow push in", "silence, one tiny tick", "end"))

grav_room = [[0, 1.0], ["S0+1.54", 1.0], ["S0+1.55", 0.0], ["S10+1.99", 0.0], ["S10+2.0", 1.0]]
grav_street = [[0, 1.0], ["S0+1.54", 1.0], ["S0+1.55", 0.0], ["S11+0.24", 0.0], ["S11+0.25", 1.0]]
spec = {
    "name": "gravity_max", "title": "WHAT IF GRAVITY DISAPPEARED FOR 5 SECONDS? (Max)",
    "acting": {"wants": "breakfast, then to enjoy his superpower, then to survive the landing",
               "problem": "gravity switches off; he launches himself into the ceiling, and it's coming back in seconds",
               "physical": "eats, grabs at his spoon, floats up, poses, swims, kicks the table, hits the ceiling, grabs the cushion, wedges it, drops, brushes his shoulder",
               "changes": "everything floats, then everything crashes",
               "emotion": "sleepy -> puzzled -> wonder -> smug -> panic -> focus -> triumph -> disbelief",
               "surprise": "the cushion works perfectly, but the cereal bowl lands on his head",
               "ending": "bowl upside down on his head, one last cornflake falls"},
    "sentences_check": 14, "tail": 2.1, "set": "kitchen", "storm": 0, "env": {"exposure": [[0, -0.4]]}, "story_standard": True,
    "cast": {"nina": {"at": [0.3, -0.48], "face": 180, "torch": False, "style": "max", "outfit": "max_home"}},
    "clock": [[0, "08:13:59"], ["S0+1.55", "08:14:00"], ["S1+2.7", "08:14:01"], ["S3-0.2", "08:14:02"], ["S5-0.4", "08:14:03"],
              ["S6+2.4", "08:14:04"], ["S10+1.0", "08:14:05"]],
    "zerog": {
        "gravity": grav_room, "gravity_regions": {"street": grav_street},
        "flakes": 36, "milk": True,
        "pushers": ["nina.head", "nina.chest", "nina.pelvis", "nina.handR", "nina.handL"],
        "bodies": {
            "table": {"float": {"v": [0.0, 0.0, 0.03], "w": [0.02, 0.03, 0.01]}, "rest": "up", "mass": 12},
            "chair_max": {"float": {"v": [0.06, -0.12, 0.12], "w": [0.5, 0.2, 0.3], "at": "S2+0.5"}, "rest": "side"},
            "chair_far": {"float": {"v": [-0.03, 0.05, 0.14], "w": [-0.3, 0.4, 0.2]}, "rest": "side"},
            "cushion": {"float": {"v": [0.06, -0.04, 0.16], "w": [0.5, 0.8, 0.3]}},
            "box": {"float": {"v": [0.02, 0.01, 0.12], "w": [0.6, 0.9, 0.5]}, "rest": "side"},
            "carton": {"float": {"v": [-0.03, 0.02, 0.1], "w": [0.8, 0.3, 0.6]}, "rest": "side"},
            "mug": {"float": {"v": [-0.02, 0.03, 0.09], "w": [1.0, 0.5, 0.8]}, "rest": "side"},
            "spoon": {"float": {"v": [0.0, 0.0, 0.0], "w": [0, 0, 0]}},
            "bowl": {"float": {"v": [0.0, 0.0, 0.05], "w": [0.1, 0.2, 0.1]}},
            "car": {"float": {"v": [0.03, 0.0, 0.26], "w": [0.005, 0.012, 0.004]}, "mass": 900, "bounce": 0.18},
            "bin1": {"float": {"v": [0.02, 0.02, 0.32], "w": [0.6, 0.3, 0.4]}, "rest": "side", "mass": 8},
            "bin2": {"float": {"v": [-0.03, 0.01, 0.28], "w": [-0.4, 0.5, 0.2]}, "mass": 8},
            "bike": {"float": {"v": [0.04, 0.0, 0.34], "w": [0.4, 0.8, 0.3]}, "rest": "side", "mass": 12},
            "neighbour": {"float": {"v": [0.14, 0.02, 0.17], "w": [0.12, 0.35, 0.08]}, "rest": "free", "mass": 70}},
        "attach": [{"id": "spoon", "t0": 0.0, "t1": "S1+0.3", "to": "nina.handR", "off": [0, 0, 0.0]},
                   {"id": "bowl", "t0": "S2+0.6", "t1": "S13+0.05", "to": [1.4, -0.15, 2.51]},
                   {"id": "flake0", "t0": "S2+0.6", "t1": "S13e+1.0", "to": [1.43, -0.2, 2.535]},
                   {"id": "cushion", "t0": "S8+1.2", "t1": "S9+0.0", "to": "nina.handR"},
                   {"id": "cushion", "t0": "S9+0.55", "t1": "S13e+2.45", "to": "nina.pelvis", "off": [0, 0, -0.2]}],
        "glide_to": [{"id": "bowl", "t0": "S1+0.1", "t1": "S2+0.6", "to": [1.4, -0.15, 2.51]},
                     # (2026-12-04) the street must visibly drift while it is on screen (S5): scripted rise
                     {"id": "bin1", "t0": "S5-1.0", "t1": "S5+3.2", "to": [1.2, 4.9, 2.4]},
                     {"id": "bin2", "t0": "S5-1.0", "t1": "S5+3.2", "to": [2.7, 5.1, 1.7]},
                     {"id": "bike", "t0": "S5-1.0", "t1": "S5+3.2", "to": [-1.7, 5.3, 2.7]},
                     {"id": "car", "t0": "S5-1.0", "t1": "S5+3.2", "to": [-3.0, 8.2, 3.3]},
                     {"id": "flake0", "t0": "S0+2.0", "t1": "S2+0.6", "to": [1.43, -0.2, 2.535]},
                     {"id": "cushion", "t0": "S8-0.2", "t1": "S8+1.2", "to": "nina.handR"},
                     {"id": "cushion", "t0": "S9+0.0", "t1": "S9+0.55", "to": "nina.pelvis", "off": [0, 0, -0.2]}],
        "impulses": [{"t": "S1+0.3", "id": "spoon", "dv": [0.05, 0.08, 0.32], "dw": [3.0, 1.0, 2.0]},
                     {"t": "S4+1.15", "id": "table", "dv": [0.1, 0.15, -1.1], "dw": [0.4, 0.1, 0.3]},
                     {"t": "S4+1.15", "id": "chair_far", "dv": [0.2, 0.3, 0.2], "dw": [1.0, 0.0, 0.5]}],
        "drop_to": [{"id": "bowl", "t0": "S13+0.05", "t1": "S13+0.6", "to": "nina.head", "off": [0, 0, 0.30], "flip": True},
                    {"id": "flake0", "t0": "S13e+1.0", "t1": "S13e+1.65", "to": "nina.head", "off": [0.02, -0.03, 0.235]}]},
    "extras": [{"id": "neighbour", "body": "neighbour", "at": [-1.4, 6.2, 1.0], "style": "nina", "act": "flail", "face": "panic"}],
    "beats": beats}
json.dump(spec, open(__import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "spec.json"), "w"), indent=1)
print(len(beats), "beats")
