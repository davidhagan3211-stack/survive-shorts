# Studio director: idea -> storyboard -> finished vertical MP4

The look is locked (CLAUDE.md). A new video is a new **board** (`studio/boards/<name>.json`), never new engine code.
If a story needs an action, prop or set that does not exist, add it to the library (`director/motion.py`,
`render_board.py`) so every later story can use it.

## Pipeline

| step | command | where |
|---|---|---|
| 1. story + narration | idea -> 10-14 short past-tense sentences (house format, `free/PLAN_GUIDE.md`) -> voice with `free/voice.py` (ElevenLabs, costs credits: ask first) -> `words.json` timings | Actions / local |
| 2. storyboard | write the board (format below); paste narration timings into `"words"` (text + times only) | Claude |
| 3. check | `python3 studio/director/check_board.py studio/boards/x.json` (must say OK) | local |
| 4. animatic | `./studio/preview.sh studio/boards/x.json /tmp/anim` -> `animatic.mp4` + `sheet.png` (stick figures through the real cameras: movement, timing, framing) | local, ~30 s |
| 5. look stills | `gh workflow run studio.yml -f script=studio/render_board.py -f frames=12,60,110 -f parts=3 -f args="--board studio/boards/x.json --res 0.5 --samples 24"` | Actions, ~10 min |
| 6. full render | same with `-f frames=1-N -f parts=20 -f args="--board ... --res 1 --samples 40"` -> artifact `studio-result`: `video.mp4` (picture + sound + captions), `clean.mp4`, `sfx.wav`, `sheet.png` | Actions |
| 7. voice | `python3 studio/director/finish.py video.mp4 vo.mp3 final.mp4` (voice over ducked effects; picture copied) | where the voice is |

Cost: full res 40 spp is ~8 min/frame/runner. 5 s (150 frames) on 20 runners ~1 h. A 30-s video needs ~6 h of
runner time per 20 runners: split it in two workflow runs (frames 1-450, 451-900, `recover` re-renders gaps).

## Board format

```json
{
 "name": "x", "duration": 5.0, "set": "blizzard", "storm": 1.0,
 "cast": {"nina": {"at": [x, y], "face": 33.4, "torch": true}},
 "plow": [[t, distance_m, lights_0_1], ...],
 "words": [{"w": "Nina", "s": 0.34, "e": 0.6, "end": false}, ...],
 "beats": [
  {"t": [0.0, 1.25], "role": "hook", "shows": "what we SEE", "reveals": "what the viewer learns",
   "shot": {"t": [0.0, 1.25], "type": "track", "az": -62, "dist": 2.5, "height": 0.95, "lens": 30},
   "sfx": [{"t": 0.9, "s": "sting"}],
   "do": [["nina", "trudge", 0.0, 1.2, {"to": [0, 0]}], ["nina", "face", 1.0, null, {"face": "surprised"}]]}
 ]
}
```
Times are absolute seconds. Beats tile the whole duration; a beat may hold a list of shots. `do` entries:
`[who, action, start, end, params]` (end `null` for instant keys: face, look, torch).

## Set: blizzard (metres, Z up)
Wind blows toward -X. Flat ground within ~1.4 m of the origin. Marks for `at`/`look`: `origin` (0,0), `tent`
(1.55, 1.75), `tent_door`, `road` (the plow's road runs along direction (-0.55, 0.835) from the origin),
`plow`, `plow_lights`, `nina.torch`, `nina.head`. Facing (`face`) is in degrees: 0 = toward -Y, 90 = toward +X;
33.4 = walking away from the road (the plow comes up behind her).

## Actions (character `nina`)
Legs (one at a time; feet plant on the real snow, footprints + snow kicks + crunch sounds are automatic):
- `walk` / `trudge` (deep snow, high steps, leaning) / `run` / `sneak` — `to: [x, y]` or `by: m`; `face: deg` keeps a facing.
- `back` — stagger backwards (`to`, `stumble: true` = irregular, overshooting steps).
- `turn` — step round on the spot (`face: deg` or `toward: [x, y]`).
- `crouch` (`depth`), `rise` (from crouch or sit), `fall_back` (lands on her backside: `impact` 0..1 -> camera kick,
  snow burst, thud), `sit`, `jump` (`height`, `times`), `stand`.
Body (blend in, hold until the next action on the same limbs):
- torch: `aim` (`phi` deg right+, `tilt`, `sweep`, `rate`), `shake` (rattles), `peer` (looks into the lens),
  `smack` (`hit` 0..1, `fixes: true` -> the torch flares back on), `flash` (raise to signal), `hold_up`, `plant` (`at`).
- reactions: `recoil` (jerk back, shield eyes), `flail` (arms windmill), `dazed` (head wobble), `shrug`.
- gestures + contact: `wave` (`arms` R|L|both), `point` (`at`), `reach` (`hand`, `at`), `push_up` (palms on the snow),
  `hug` (cold), `brace` (forearm against wind/glare).
Meta: `look` (`at`: mark/anchor/[x,y,z] or null to release; `side` L|R for targets behind her; `amount`),
`face` (`face`: neutral cold strain determined surprised shock scared annoyed curious wince dazed joy relief
deadpan smug; `blend` frames), `torch` (`state`: on off die flare flash; flash: `count` `period` `gap` `times`).
Automatic: eye-lead + head-lag on looks, blinks (and a blink on big head turns), breathing, breath clouds,
weight shifts, scarf/ponytail/pom-pom springs in the wind.

## Library catalogue, macros and props

The full list of movements, with parameters, acting stages (anticipation -> action -> reaction) and validation
status, is `studio/catalogue.json` (source: `director/catalogue.py`; regenerate with `python3
studio/director/catalogue.py`). `check_board.py` fails unknown actions/parameters and warns on movements not yet
`validated`. Reference boards: `flashlight_v2` (5-s demo), `library_reel_1` (objects, balance, reactions).

**Macros** (story events -> coordinated performance; use like actions): `pick_up {prop, hand}`, `look_around
{angle, face}`, `celebrate {times, height}`, `push {prop, to}`, `pull {prop, to}`, `trip_fall {}`.

**Props**: `"props": {"box": {"kind": "box", "at": [x, y], "yaw": 20}}`, kinds box, crate, rock, ball, log. Target
them as `prop:<id>`. `grab` attaches the prop to the hand (contact validated), `drop`/`throw` release it into
physics (gravity, bounces, `thud` sound + snow puff), `push_hands` slides it with her. `sfx` pseudo-action:
`["nina", "sfx", t, null, {"s": "joy"}]`.

## Shots
`type`: wide, full, medium, close, xclose, insert (on a prop), low (hero/threat), high, ots (over the shoulder,
`look` = what she sees), pov, track (follows her travel), fixed (`pos`). Keys: `on` (subject anchor;
`head_torch_mid` frames face + torch), `az` (deg around her: 0 = her face, + = her left, 180 = behind),
`dist`, `height`, `lens`, `aim_dz`, `look`, `move` (push, pull, orbit, crane_up, crane_down, zoom; `amount`),
`rack` (pull focus to an anchor at `rack_at`), `follow` (0..1), `handheld`, `shake_on` (event types).
Camera kicks on impacts by default. Each shot = its own camera; cuts are frame exact.

## The rules (check_board.py enforces the hard ones)
1. Hook: a physical action in the first 0.3 s, never a static wide opening.
2. Nothing static for more than 1 s: a face change on a frozen body does not count.
3. Mute test: every narration sentence has an action starting while it is spoken that SHOWS it.
4. Shots max 3 s, never the same composition twice in a row, every shot has a `reveals` reason.
5. Cause -> effect -> reaction: every problem is caused on screen, every event gets a face.
6. An expression change at least every ~3 s; reactions are big and readable on a phone.
7. Escalate; put a surprise (a reveal, a reversal) in the last third; end on a payoff/twist beat with a camera move
   and an action in the last second.
8. Frame faces when emotions matter (close/medium, camera at or below eye level); wide/low only to show space,
   threat or a big physical action. Turn the camera, not the character, to show her face (reverse shots).
