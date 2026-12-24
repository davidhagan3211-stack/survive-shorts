# Stick Happens 3D: reusable components (from the approved sinking-ship episode)

Owner 2026-12-24: visual + creative review 8.2/10; storytelling direction, cinematic environments, flooding, opening hook,
emotional rescue and duck ending APPROVED. Reuse these; do not rebuild them. Read only the section you need.

## 1. Story structure (about 70 s, 166 words, 37 phrases)
| part | seconds | job | ship episode |
|---|---|---|---|
| Hook | 0-3 | disaster in the first frame, first line = what just happened to YOU | "Your cabin window just exploded" |
| Trap 1 + odd choice | 3-18 | a rule of the world makes the obvious move fail | water holds the door shut: "You wait." |
| Chase + rescue | 18-29 | speed, a slip, someone to save | door handle, the kid |
| False victory | 29-34 | the exit fails, the danger still rises | chained door |
| Quiet clue | 34-44 | slow down; a small object shows the way (planted earlier in the picture) | the rubber duck drifts |
| Leap of faith | 44-55 | darkest, quietest, then the biggest hit | dive, "Nothing.", kick AGAIN |
| Release | 55-66 | the big wide shot, a hand, a face, a hug | ship goes down, lifeboat, his mum |
| Punchline | 66-70 | one question, a full second of silence, 3 words, hold 1.9 s | "You didn't. ... The duck did." |

One key object links clue, danger and punchline. FICTIONAL STORY label for the first 2.6 s.

## 2. Timing: everything hangs on the voice
- `studio/direct.py` (tags in TTS only) -> `ep/voice_parts.py` (take; `use`, `holds`, `reuse_run`: never pays twice) -> `ep/cues.py words.json` -> `cues.json`.
- Scenes read `S0[k]` / `S1[k]` (phrase start / end). `snap()` puts every cut on the frame grid; use `FPS`, never a literal 24 or 30. Story-time constants (T_END) never come from frame counts.
- `ep/segs.py` = the cut list, render matrix and assembly (+ `grade`: gamma per phrase for phone screens).

## 3. Characters (`rig.py`; character B, head scale 0.87)
`path`, `hips` (lean), `foot`/`hand` pins with `blend`, `look`, `expr`, `pop` (hit), `shake`, `squash`, `face_lock`. What worked:
- Anticipation -> hit -> rebound on the spoken word (`K1 = S0[26] + 0.33`). Hands meet at one shared moving point (`MH`).
- Keep heads apart: actors on different depths, 0.6 m sideways, camera across them, never along them. Check each shot's first, middle and last frame.
- Never teleport an actor on screen: let them step in. A jump is only allowed exactly on a cut.
- Swimming (`dive.py`), piggyback carry, lift to a boat (`storm.py`), side carry + set-down (`bench3.py`).

## 4. Water (`water.py`)
- `Sea` = wave equation: `push`, `chop`, `step(dt, drift)`, `at`, `slope`; `Sea.rate = 24 / FPS`. `wade()` in `ep.py` = bodies push the water.
- `water_material` = froth torn by noise (never clean lines: they read as cracks) + two ripple scales so lights break into glitter. A lamp over the sea: about 1,150 W, not 2,600 (white blob).
- `Spray` = jets and bursts, bubbles (g < 0), leaks, rain. `Float` = props that ride and tilt on the surface.
- Open ocean, trough round the actors, hull and boat cut-outs: `storm.py` `wave()` / `show_sea()`.

## 5. Environments
Cabin (`cabin.py`), corridor + stairs (`bench3.py`), chained landing (`trap.py`), flooded duct + hatch (`dive.py`), storm sea + lifeboat (`storm.py`), liner (`ship.py --view broad|stern --sink --fps 30`).
Light: one warm, one cold, one red source; a glow behind the actors; `flick()` for failing lamps (max 2.4 dips a second). Close cut-away sets with a black wall.

## 6. Camera (`shot(t0, fn, frame, clip)`)
New angle every phrase: face, wide, water line, overhead, from the danger's side, prop's eye level (duck big, people small). Lens 13-22, slow push, `hh()` hand shake that dies after a hit. Floating props stay behind the lens. No motion blur on a shot's last frame (done in `run`).

## 7. Sound + captions
- `hybrid/audio.py`: `static` + `voice_first: [2.0, 1.3]` (voice levelled to -16.5 LUFS, effects dip under it), -14 LUFS, limiter. No hit on top of a punchline word. No footsteps.
- `edit.py`: 1-3 words; `capy` moves a phrase's caption off faces and props.

## 8. Checks before a final render
Low-resolution full pass (res 0.25, 6 samples) -> contact sheets, one-frame glitches, flashes (< 3 a second), captions, voice above effects -> only then native.
