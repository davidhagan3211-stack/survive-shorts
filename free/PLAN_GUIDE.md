# Writing a story plan (free stickman engine)

One video = one folder `free/stories/<name>/` with `plan.json` (you write it) and `meta.json` (titles). The voice
(`vo.mp3`, `words.json`) is made by `python free/voice.py free/stories/<name>` and is **never committed**.
Full worked example: `free/stories/volcano_dave/plan.json`. Read it before writing a new plan (its script, 83 words,
was written for a faster voice: today's limit is 56-68 words).

## The format (copy the house style)

- 30 s, **56-68 spoken words** (this voice speaks ~128 words/min with its dramatic pauses; check.py rejects a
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
voice_text   the tagged script (above)
biome        volcano | desert | ocean | space | jungle | arctic | city
actors       {"id": {...}}   1-2 characters (the hero first)
props        [...]
camera       [...]
sky          [[b, o, {"tod": 0 | 1 | 2}]]   0 day, 1 sunset, 2 night (eases between keys: use them for time jumps)
env          [[b, o, {...}]]   volcano: lava_rise 0..1 · ocean: raft 0/1, swell · arctic: floe 0/1
weather      [[b, o, kind | null]]   embers, snow, rain, dust, leaves, spray, fireflies, ash (default per biome)
badges       [[b, o, "TEXT"]]   time-jump pills at the top: "HOUR 3", "NOON", "SUNSET", "DAY 2" (2-4 of them)
fx           [...]
```

### Actors
```
"dave": {
  "look": {"hoodie": "#e0313a", "jacket": "#c8cad3", "pants": "#3a6fd0", "shoes": "#ffffff", "backpack": "#99602f",
           "hat": null | "cap", "hat_color": "#2f6fdc", "hair": null | "spiky", "hair_color": "#3b2a1e"},
  "track": [[b, o, {"x": 540, "y": 0, "facing": 0}]],   x = world position (rock/raft/floe centre is 540),
            y = height above the ground (negative = up: lifted, jumping, climbing), facing -1..1
  "act":   [[b, o, "action"]],   "face": [[b, o, "face"]],
  "state": [[b, o, {"feet": "shoes" | "bare" | "wrapped", "melt": 0..1, "jacket": true | false,
                    "backpack": "back" | "hand" | "none", "burnt": 0..1}]]
}
```
Give a second character different colours (and a cap or spiky hair) so they read apart.
- **Actions**: idle, walk, run (facing follows the x movement), climb, hop, panic, wave, cheer, torch, torchwave,
  dip, dangle, wrap, scared, shock, worried, relieved, sad, point, shiver, crouch, look (swings facing), float,
  (swim, sit look weak: avoid).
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
pan (a frying pan held in a hand: `"attach": "rosa.hand_r"`, angle, scale, clang 0/1 = impact lines).
Anything a sentence names must be ON SCREEN in that beat: if no prop fits, show it with a pole item, a sign, a
pop word or a burst, or change the sentence.
Off-screen = x below -500 or above 1600. Things fly in by easing x between two keys.
**Rope**: `{"id": "rope", "type": "rope", "from": "heli.hook", "to": "dave.belt_r", "track": [[b,o,{"drop": 0}],
[b,o,{"drop": 1}]]}`. A rope NEVER goes to the head, top or neck (it would look like a hanging): belt or hand only,
and the helicopter sits to the side (x ~ 840) so the rope passes beside the head.

### Camera
`[[b, o, shot, seconds_to_move]]` (move time default 0.6; 0.3 = whip pan). Shots:
- `{"shot": "cover", "on": "dave"}`: **must be the first key** `[0, 0, ...]`: the hero big under the title.
- `{"shot": "close"|"medium"|"full"|"wide"|"feet", "on": "dave", "dx": 0, "dy": 0, "zoom_k": 1}`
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
```

## Rules that `python free/check.py` enforces (fix every problem it prints)
- title_text starts "WOULD YOU SURVIVE", 5-8 words, ends with "?".
- 56-68 words, 10-14 sentences, each 12 words or fewer, the hero's name in sentence 1, >= 2 time jumps.
- Only known tags, biomes, props, actions, faces, kinds, anchors; beats exist; camera starts with the cover shot.
- No rope to a head/top/neck. 2+ badges. 4+ pop words.
- With the voice made: the hero's head stays on screen, out of the badge strip and away from the captions.

## meta.json
```
{"youtube_title": "Would You Survive 24 Hours Inside a Volcano? 🌋 (under 90 characters)",
 "youtube_description": "The first line of the script, a blank line, then 3-5 hashtags (#wouldyousurvive #shorts ...)",
 "youtube_tags": ["would you survive", "survival", "..."]}
```
