# Writing a story plan (free stickman engine)

One video = one folder `free/stories/<name>/` with `plan.json` (you write it) and `meta.json` (titles). The voice
(`vo.mp3`, `words.json`) is made by `python free/voice.py free/stories/<name>` and is **never committed**.
Worked examples: `free/stories/sandstorm_omar/plan.json` (**the reference**: every house rule, string / fox / storm
props, a "long" 56 s story) and `free/stories/volcano_dave/plan.json` (an older 30 s one: copy its density, not its
83-word script). Read sandstorm_omar before writing a new plan.

## Story rules (the house rules: check.py enforces them, the beat sheets prove them)

1. **Mute test.** The video must make sense with the sound off. Every sentence changes something on screen (a
   camera move, an action, a face, a prop, an effect): show it, don't just say it. `story_map` gives each sentence
   a role: setup, problem, reaction, clue, help, turn, twist, payoff.
2. **Every event matters.** Each sentence creates a problem, reveals something, shows a reaction or helps the
   hero survive. No random extras. The map needs a problem, a help or turn, and ends on a payoff or twist.
3. **Constant movement.** The camera moves at least every 2 sentences; the hero is never idle for 3 sentences in a
   row; things that travel actually travel (walks, rolls, drives, a wall of sand rolling in).
4. **Varied shots.** At least 4 kinds of shot (cover, wide, medium, close, feet, low, frame, a fixed point), never
   the same shot twice in a row. Wide to set the scene, close-ups for faces and the key object, low for big threats.
5. **One key object at the centre.** `key_object` (its prop ids) + `key_word` (the word for it): it is in the
   title, said in 2+ sentences (3+ for long videos) and on screen in 60%+ of the beats. It must keep mattering:
   used, lost, found, it causes the problem *and* the solution.
6. **Weather matches the story.** A sentence about a storm = a stormy sky (`sky` `storm` 0.6-1.2: dark, no sun) and
   storm weather (sandstorm / rain / snow / blizzard). A title promising a storm shows it in frame 0. Night words
   = a night sky (tod 2), sunset = tod 1, morning/noon/dawn = day.
7. **Text fully inside the frame.** Signs (and any words) are completely on screen whenever they are visible:
   frame them with `{"frame": [..., "sign"]}`. Sign text fits its board automatically (1-2 lines).
8. **Time badges count one way.** Points in time only (HOUR 3, NOON, SUNSET, NIGHT, MIDNIGHT, DAWN, DAY 2, WEEK 2),
   always moving forwards, matching the words ("By day twenty" -> "DAY 20", never "30 DAYS"), and the sky matches
   them (NIGHT = dark sky).
9. **No stand-in props.** Every object the title or a sentence names is drawn as THAT object (a flashlight is a
   `flashlight`, never a stick with a flame; a snowplow is a `snowplow`, never a car) and is on screen while that
   sentence is spoken (the title's objects in frame 0). If the library has no such prop, the script must not name
   it: pick another object or another word. check.py knows which words need which prop and fails stand-ins.
10. **Captions** are made automatically in 2-4 word phrases. Write sentences that split into phrases: check.py
   fails a one-word caption or one that ends on "the / a / of / his...".
11. **The hero is big.** They fill 1/3+ of the frame height (zoom 1+: cover, close, medium, full, feet; frame shots
   with "min": 1.0) for 70%+ of the video. Wide and low shots last 2 s at most.
12. **A moving ending.** In the last sentence: a reaction or action after it starts (act/face/prop key with offset
   0.3+) AND a camera move (e.g. a push in to a close-up). The last 2 s also push in a little automatically.
13. **Clean colours.** No half-sunset sky (tod 0.5-1.5) unless the words say sunset/dawn: change tod right on the
   time-jump sentence. Night and storms darken the background only; the hero and objects stay bright.

## The format (copy the house style)

- `"length": "short"` (the bot, default): 30 s, **56-68 spoken words**, 10-14 sentences.
  `"length": "long"`: 45-60 s, 95-130 words, 16-26 sentences, 6+ pop words, 3+ badges (voice 44-62 s).
- Short: 30 s, **56-68 spoken words** (this voice speaks ~128 words/min with its dramatic pauses; check.py rejects a
  finished voice outside 26-34 s).
- Line 1 names the hero and drops them in the danger: "Dave woke up... inside a volcano."
- Short **past-tense** sentences, **12 words or fewer**, a new one every ~2.5 s. 10-14 sentences.
- **At least 2 time jumps** ("By hour three,", "At noon,", "By sunset...", "Day two.", "That night,").
- A clever survival move, a reversal, and a **punchline last line** (dry and funny: "His shoes did not.").
- Story-safe: no gore, no real brands or people, nothing a kid could copy that would hurt them.

## voice_text: the script with ElevenLabs v3 tags

Tags go in square brackets before the words they colour. Use one per sentence at most, and mix them:
`[whispers] [gasps] [nervously] [excited] [panicking] [hopeful] [shouting] [tense, whispering] [determined]
[laughs] [triumphant] [deadpan] [sighs] [screams] [relieved] [suspenseful]`.
"..." inside a sentence = a dramatic pause (it does NOT end the sentence). CAPS on one word = punch ("MELTED!").
Numbers as words ("twenty-four"). Every sentence ends with . ! or ? and the next one starts with a capital letter:
**beat n = sentence n**, so the number of sentences sets how many beats you can use.

## Times: [beat, seconds-after]

Every key in the plan is `[beat, offset, value]`. Beat n starts when sentence n starts being spoken. Beats are short
(1.5-2.5 s), so keep offsets inside them (0-1.5). `[n, 0, ...]` = the moment that sentence starts.

## Top level

```
title_text   the cover: "WOULD YOU SURVIVE <SCENARIO>?" 5-8 words, ALL CAPS (frame 0 + the YouTube thumbnail)
length       "short" (default) | "long"
story_map    ["setup", "setup", "problem", ...]   one role per sentence (rules 1-2)
key_object   ["ball_hand", "string_a", ...]       prop ids of the key object (all its copies)   key_word  "string"
voice_text   the tagged script (above)
biome        volcano | desert | ocean | space | jungle | arctic | city
actors       {"id": {...}}   1-2 characters (the hero first)
props        [...]
camera       [...]
sky          [[b, o, {"tod": 0 | 1 | 2, "storm": 0..1.2, "wind_dir": 1 | -1}]]   tod 0 day, 1 sunset, 2 night;
             storm darkens the sky (desert: orange-brown), hides the sun and hazes the picture (1+ = can barely
             see). Both ease between keys: use them for time jumps and storms rolling in / passing.
env          [[b, o, {...}]]   any biome: wind 0..1 (clothes flap, hair blows, cacti sway; storms add wind
             by themselves) · volcano: lava_rise 0..1 · ocean: raft 0/1, swell · arctic: floe 0/1
weather      [[b, o, kind | null]]   embers, snow, rain, dust, leaves, spray, fireflies, ash, sandstorm, blizzard
badges       [[b, o, "TEXT"]]   time-jump pills at the top: "HOUR 3", "NOON", "SUNSET", "DAY 2" (2-4; rule 8)
fx           [...]
```

### Actors
```
"dave": {
  "look": {"hoodie": "#e0313a", "jacket": "#c8cad3", "pants": "#3a6fd0", "shoes": "#ffffff", "backpack": "#99602f",
           "hat": null | "cap", "hat_color": "#2f6fdc", "hair": null | "spiky", "hair_color": "#3b2a1e"},
  "track": [[b, o, {"x": 540, "y": 0, "facing": 0}]],   x = world position (rock/raft/floe centre is 540),
            y = height above the ground (negative = up: lifted, jumping, climbing), facing -1..1,
            show true/false (hide them: inside a car...). Anyone standing on a dune is lifted onto it.
  "act":   [[b, o, "action"]],   "face": [[b, o, "face"]],
  "state": [[b, o, {"feet": "shoes" | "bare" | "wrapped", "melt": 0..1, "jacket": true | false,
                    "backpack": "back" | "hand" | "none", "burnt": 0..1}]]
}
```
Give a second character different colours (and a cap or spiky hair) so they read apart.
- **Actions**: idle, walk, run (facing follows the x movement; feet kick up sand/snow), climb, hop, panic, wave,
  cheer, torch, torchwave, dip, dangle, wrap, scared, shock, worried, relieved, sad, point, shiver, crouch, look
  (swings facing), float, thumbs (thumbs-up), tie (crouched, tying a knot), pull (tugging with both hands), cover
  (arm over the face, leaning into wind), crawl (on all fours / a dive), hug (something held to the chest), tired
  (hands on knees), hugsit (sitting hugging the knees), (swim, sit look weak: avoid).
- **Faces**: scared, shocked, panic, relieved, happy, cheer, hopeful, sad, worried, determined, smug, deadpan,
  neutral, cold.
- Change act/face often (every beat or two): it is what makes the video feel alive.

### Anchor points (for props, ropes, effects, camera)
Actor: `id.head`, `id.top` (above the head), `id.neck`, `id.hip`, `id.belt_c`, `id.belt_r` (right hip),
`id.hand_l`, `id.hand_r`, `id.foot_l`, `id.foot_r`, `id.feet_c`, `id.held_top` (top of what the left hand holds).
Prop: `id.top`, `id.box`, helicopter `id.hook`, shoe_puddles `id.l/.r/.c`, rocket `id.door`, igloo `id.door`.
Fixed point: `[x, y]`.

### Props
`{"id": "heli", "type": "helicopter", "track": [[b, o, {...}]], "z": 1}` (z -1 = on the ground behind actors).
Track fields ease between keys; `"show": true/false` switches it. `"attach": "dave.held_top"` glues it to a point
(dx/dy offsets). Types and their fields (all have x, y, scale, facing):
helicopter · flame (size 0..1+) · campfire (size) · shoe_puddles (gap, sink 0..1, bubble) · raft (w) · shark_fin ·
palm_tree (h) · cactus (h) · iceberg (w) · igloo · rocket (thrust 0..1) · crate (size) · ladder (h) · sign (text) ·
boulder (r) · tree (h) · car (color) · lamp_post (on) · satellite · lifebuoy ·
pole (a stick / fishing rod held in a hand: `"attach": "mia.hand_r"`, fields angle -90..90 (0 = straight up,
positive leans right), length, line (0 = no string), item: shoe | fish | flag | bucket | none; anchor `id.tip`) ·
pan (a frying pan held in a hand: `"attach": "rosa.hand_r"`, angle, scale, clang 0/1 = impact lines) ·
car (color, facing, driver true = a head at the wheel + driver_hair, engine true = exhaust, dust 0..1 dirt; wheels
turn and it bounces when its x moves; anchors back / front / door) · sign (text, w board width, scale) ·
cactus (anchor mid: a string can snag there; sways in the wind) ·
yarn (a ball of string: y = its CENTRE, r, color; rolls as it moves; in a hand: `"attach": "omar.hand_r", "dy": 8`;
anchor c) · tangle (loops of string knotted round a point: `"attach": "cactus.mid"`) ·
fox (y ground, scale, facing, trots when it moves, sniff true, eyes true = only glowing eyes in the dark; anchor
mouth: attach things to it) · footprints (shape "line" x..x1 or "circle" round x with rx/ry; n, size, reveal 0..1
= made so far, fade 0..1 = sand covers them, kind shoe|paw) · dune (w, h: actors walk over it) ·
road (x..x1 along the ground: put cars on it) · storm_wall (a towering wall of sand/storm: x = its front edge,
facing = the way it rolls, h, color; move x to bring it in).
flashlight (handheld: `"attach": "nina.hand_r"`, angle 0 = up / 90 = right, on true = a light beam, beam length,
blink "threes" | "fast"; stuck in the snow: angle 0, y = ground; anchor lens) · tent (A-frame, door, guy ropes,
flaps in wind; snow 0..1 = buried under a drift; color) · snowplow (truck + blade + flashing beacon; lights true =
headlight beams, driver true; facing, scale; drives with snow spraying off the blade; anchors cab, blade, lights).
**On/off fields** (show, eyes, driver, engine, sniff, knot, clang, on) switch at their key; numbers ease.
**Swapping**: a prop can't change what it is attached to, so use copies and switch `show` (ball_hand in the hand,
ball_free rolling, ball_fox in the fox's mouth: see sandstorm_omar).
Anything a sentence names must be ON SCREEN in that beat: if no prop fits, show it with a pole item, a sign, a
pop word or a burst, or change the sentence.
Off-screen = x below -500 or above 1600. Things fly in by easing x between two keys.
**String** (a thin line that trails, snags, whips, snaps): `{"id": "s", "type": "string", "from": "car.back",
"via": ["cactus.mid"], "to": "ball_hand.c", "track": [[b,o,{"color": "#1f8fff", "slack": 1, "whip": 0..1,
"cut": 0..1, "drop": 0..1, "knot": true, "show": true}]]}`. It sags onto the ground and never goes below it;
whip = flailing in the wind; cut = snapped at that fraction (the hand end dangles); via = points it passes
(a snag, a dune top `[x, y]`). Same head/neck rule as ropes.
**Rope**: `{"id": "rope", "type": "rope", "from": "heli.hook", "to": "dave.belt_r", "track": [[b,o,{"drop": 0}],
[b,o,{"drop": 1}]]}`. A rope NEVER goes to the head, top or neck (it would look like a hanging): belt or hand only,
and the helicopter sits to the side (x ~ 840) so the rope passes beside the head.

### Camera
`[[b, o, shot, seconds_to_move]]` (move time default 0.6; 0.3 = whip pan). Shots:
- `{"shot": "cover", "on": "dave"}`: **must be the first key** `[0, 0, ...]`: the hero big under the title.
- `{"shot": "close"|"medium"|"full"|"wide"|"feet"|"low", "on": "dave", "dx": 0, "dy": 0, "zoom_k": 1}`
  (low = the hero small at the bottom with the sky above: for a storm or a giant threat towering over them)
- `{"frame": ["dave", "heli"], "pad": 110, "min": 0.66}`: zooms so both fit (and stay readable).
- `{"x": 540, "y": 1320, "zoom": 1.7}`: a fixed point (e.g. the punchline prop).
Move the camera on most beats. Use `feet` / close for small important things (melting shoes, a key, a bite).

### fx
```
{"type": "shake", "power": 10-24, "dur": 0.4-2}
{"type": "pop", "text": "MELTED!", "on": "dave.top", "dx": 0, "dy": -120, "color": "#ffde00", "size": 110-150,
 "rot": -8, "dur": 1.0}            impact words: 1-2 words, 4-8 per video, on the big moments
{"type": "burst", "kind": "sparks|smoke|sizzle|splash|puff|confetti|stars|drips", "on": anchor, "n": 12-40}
{"type": "emit", "kind": same kinds, "on": anchor, "until": [b, o] or "dur": s, "rate": 3-10}
{"type": "flash", "dur": 0.2}
{"type": "card", "text": "OMAR SURVIVED.", "dur": 2.0, "y": 470}   a big title in the middle (end cards); keep it
                                   above the hero's head (y 400-600)
```

## Rules that `python free/check.py` enforces (fix every problem it prints)
- title_text starts "WOULD YOU SURVIVE", 5-8 words, ends with "?".
- Words / sentences / voice length for the `length`, each sentence 12 words or fewer, the hero's name in sentence
  1, >= 2 time jumps.
- Only known tags, biomes, props, actions, faces, kinds, anchors; beats exist; camera starts with the cover shot.
- No rope or string to a head/top/neck. Enough badges and pop words.
- The story rules above (1-8).
- With the voice made: the hero's head stays on screen, out of the badge strip and away from the captions; signs
  fully inside the frame; the key object on screen in 60%+ of beats.
- `python free/render.py free/stories/<name> --sheet` also writes `<name>_mute.png`: the same frames with no
  words. Look at it first and say what happens in each frame; if you can't tell, the plan fails the mute test.

## meta.json
```
{"youtube_title": "Would You Survive 24 Hours Inside a Volcano? 🌋 (under 90 characters)",
 "youtube_description": "The first line of the script, a blank line, then 3-5 hashtags (#wouldyousurvive #shorts ...)",
 "youtube_tags": ["would you survive", "survival", "..."]}
```
