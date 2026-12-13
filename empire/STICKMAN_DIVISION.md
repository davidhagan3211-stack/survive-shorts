# Stickman Division: investigation + first proof of concept (2026-12-13)

Owner brief: a possible third channel of wordless, physical-comedy stickman shorts (15-35 s) built on the shared
Animation Empire studio, not a new system. Restrictions honoured: no new bot/channel, no public upload, no spending,
live channels untouched (the only shared-file change is an opt-in `OVERLAY=0` switch in `make_video.sh`; default
behaviour is identical).

## Technology choice: Canvas 2D (the Minute Mayhem history engine), not a new stack

| option | verdict |
|---|---|
| **Canvas 2D (channel2/history)** | **chosen**: already renders 1080x1920 @30 fps in headless Chromium, has the episode scaffold, cameras, transitions, physics, particles, SFX/music mix, composition audit, Telegram/YouTube/state plumbing. A stickman is line art: Canvas draws it crisply and fast. |
| SVG | same look, no gain: slower to rasterise per frame, no existing pipeline. |
| Remotion | React video framework; would duplicate our renderer + needs a licence check for company use; no quality gain for line art. |
| Three.js | 3D; stickman comedy is a 2D art form; heavier renders, new asset pipeline. Not needed. |
| Blender (ATW / studio) | far slower per frame, made for 3D characters. |
| External repos in the master package | Rapier (physics): our analytic physics.js already gives ballistic/bounce/topple with exact, art-directable timing; not needed. Manim: maths-explainer animation, not character comedy. librosa: only useful later for beat-syncing to music. Blender MCP: n/a. |

New code (additions only): `channel2/history/engine/stick.js` (~130 lines) and the episode
`channel2/history/episodes/button_never_pressed.js`.

## What `stick.js` adds (reusable by any channel)
- Stickman rig with the **same pose format** as the cartoon rig, so `rig.js` cycle()/BODY/GESTURES/perform() and
  `physics.js` drive it unchanged.
- **Two-bone inverse kinematics** (`ik2`): hands land on buttons/brooms, feet stay planted (`feet`, `hipH`).
- Auto-grounding, squash & stretch, whole-body rotation (tumbles), **smear trails**, speed lines.
- An acting face on a plain head (15 expressions: sly, deadpan, furious, dazed spiral eyes...), a signature tuft that
  flattens when wet, a scarf with follow-through, water drips.

## Proof of concept: "The Button That Should Never Be Pressed" (26.5 s, wordless, loops)
Pip (orange tuft + scarf) sneaks up to a glowing red button under a no-press pictogram (frame 0 = mid-reach, no cover).
Press 1: a ceiling hatch dumps a bucket of water (squash, deadpan look at us, dog-shake). Press 2: a launch plate
fires him into the ceiling; he sticks, peels off, lands flat (dizzy stars). Press 3: the clever plan: broom from
behind a crate; a boxing glove on an accordion arm punches him into the camera lens; he slides down the glass; the
glove waves goodbye. Press 4: a furious running leap, slow-motion two-fist slam... nothing. Silence, the clock ticks,
he gets smug and walks away. Rumble: the camera pulls back: the room is a window inside a giant red button, and a
giant stickman presses it. Pancake, spring back, and he creeps up to the button again: the last frame is frame 0.
15 shots: push-ins, crane follow, whip, crash zoom with slow-mo, impact frames, a reveal pull-back from 1.0x to 0.16x.

## Measurements
| metric | value |
|---|---|
| render (full build: events, mix, 795 frames, mux, encode, audit, sheet) | **55 s** in the Claude Code container (3 workers) |
| file | 18 MB, 26.5 s, -15.9 LUFS, composition audit: no problems |
| narration / ElevenLabs | **0 credits** (wordless) |
| Claude (this interactive session, owner's subscription) | ~20 calls, 57k output, 95k cache-write, 5.9M cache-read tokens (rig + episode + 6 still checks + build) |
| cash | $0 |

## Comparison with the existing channels
| | Stickman (PoC) | Minute Mayhem | And Then What |
|---|---|---|---|
| voice | none (SFX + music only) | ElevenLabs narration, ~800-900 credits/video | ElevenLabs |
| research / fact gate | none needed (fiction) | research + fact check every video | story check |
| render | ~1 min (Canvas) | ~4-5 min (Canvas, denser sets) | Blender EEVEE, much longer |
| language | universal (no words; pictograms) | English | English |
| Claude per video | one film step (script beats + code) | write + film + gate review | write + direct |
| main risk | animation quality depends on the film step's choreography skill | fact errors, voice costs | render time |

## Suitability for unattended production
Good fit: no voice credits, no facts to verify, fast renders, the existing studio already handles ideas -> film ->
gate -> review -> Telegram -> YouTube. Needs before going automatic: (1) a stickman section in the film prompt with
the beat grammar (setup, 3-4 escalating attempts, silence beat, reveal, loop) and the stick.js API; (2) gate checks
for wordless shorts (loop match frame 0 = last frame, a shot change or big action at least every ~2 s, no text);
(3) a reusable props/sets kit (rooms, gadgets, traps) so each film isn't hand-built; (4) a recurring cast bible
(Pip, the Big One, 2-3 more).

## Proposed integration (if the owner approves the PoC)
One more channel entry in the existing studio (`channel2/studio/channels.json`): same listener/bot, same state branch,
same gate (min 75), its own YouTube login added later via the existing iPhone connect flow, only with the owner's
explicit go. Production path: `c2-studio-produce.yml` with a `stick` engine flag that skips research + voice. Start
with 3-4 private test films, then a weekly cadence, before any daily slot, so MM and ATW keep their capacity.
