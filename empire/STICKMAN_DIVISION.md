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

## V2 (owner brief "Stickman Division V2", 2026-12-13): choreography library + PoC 2 "Every Time He Jumps, He Creates a Clone"

Owner score for PoC 1: ~64/100 (opening not exciting, escalation too small, grey "demo" room, movement too simple).
V2 answer: a permanent library, so an episode becomes choreography data instead of drawing code.

**New reusable code (addition only, nothing existing changed):**
- `engine/stickmove.js` (195 lines): `actor()` timelines, so an episode writes `pip.walk(330, 1.35).jump(450, FY, {h: 380}).react('doubleTake', 0.9)`.
  - Moves:
    - On the ground: walk, run, sprint, sneak, shuffle. They use planted-feet gaits with no foot sliding, can travel in depth (`toY`), walk backwards (`facing`) and skid to a stop.
    - Jumps and falls: jump (anticipation crouch → stretch → arc with tuck or flips → squash landing), hop, fall, tumble (ballistic, spinning), skydive.
    - Other movement: slide, slip, climb (hand over hand), swing, hang, zip line, crawl, squeeze, teleport.
    - Escape hatch: `act` for one-off motions.
  - Full-body reactions: 17 (`REACT`), including shock, doubleTake, laugh, cheer, panic, facepalm, think, idea, gulp, freeze, sneeze, proud, wave, sigh and windmill. 13 static poses (`POSES`).
  - Every take-off and landing is logged as an event, which drives sound, dust and clones automatically.
  - `drawActors`: depth-sorted crowds with perspective scale and a pop-in on birth. `popBurst`.
  - `cloneCascade`: the "every time X, Y appears" rule. Each jump spawns an actor who runs a behaviour that can jump again, earliest first, seeded and capped. It works for any premise of this shape.
- `engine/stickset.js` (92 lines): a lit, colourful set kit.
  - Palettes: dusk and candy.
  - Pieces: sky gradient, sun, clouds, parallax skyline with lit windows, one-point-perspective room (wallpaper, window view, lamp light pool, rug, picture, walls that bulge), light shaft with dust motes, brick facade, roof, washing line, trampoline, balloon, bunting, haze, rim glow.

**PoC 2** (`episodes/every_jump_clone.js`, 212 lines, 20.7 KB): 32.1 s, wordless, loops (the last frame is the first).
- Opens mid-fall with 23 Pips in a sunset sky.
- A rewind to "earlier".
- A balloon jump makes the first clone.
- Hops for fun, then the clones start jumping themselves: 57 in the room.
- The freeze, the sneeze-hop, and a mass jump that bulges the walls.
- A crawl to the window, a clone waterfall, the ledge, a drainpipe climb, and a roof run with a skid stop.
- A zip line across the gap (not a jump). The clones jump it, and every jump makes more of them.
- Cornered: a sigh, a salute, a leap.
- Twist: he lands on a fair trampoline, and the bounce is a jump. Everyone bounces into the sky, which is where the opening came from. Tag: he sits deadpan, and even his tiny bounces still pop clones.
- Clarity with crowds: clones have softer ink and a darker scarf, the lane in front of Pip is kept clear, he has a warm rim glow, and close-ups go to Pip.

**Measurements (honest):**

| | PoC 1 (Button) | PoC 2 (Clone) |
|---|---|---|
| length | 26.5 s | 32.1 s |
| full build (container) | 55 s | 89 s (964 frames, up to ~110 actors per frame) |
| file | 18 MB, -15.9 LUFS | 33 MB, -15.7 LUFS |
| composition audit | no problems | no problems |
| episode code | 291 lines / 32.4 KB, all bespoke | 212 lines / 20.7 KB: choreography data, set placement, shot list (~-36% bytes) |
| new reusable library code | stick.js 125 lines | stickmove.js 195 + stickset.js 92 lines |
| reusable capabilities used | rig + ~12 engine helpers | rig + 16 moves + 12 reactions + cascade + 14 set pieces + ~10 camera/FX helpers |
| Claude (this session, subscription) | ~20 calls, 57k out / 95k cache-write / 5.9M cache-read | ~30 calls, ~60k out / ~155k cache-write / ~4.5M cache-read (measured up to the final build) |
| ElevenLabs / cash | 0 / $0 | 0 / $0 |

**What is still bespoke in the episode (not yet library):** the sky-fall scroll, the balloon hand-off, the window waterfall and the clone-crammed window. These are the next library candidates (`skyFall`, `carry(prop, hand)`, `spill(from, n)`).
- The episode is not yet a "few lines" script. Most of it is choreography and placement data, which a creative director (Claude in the studio) can write from the library index.

**Creative weaknesses I can see (self-review, not the owner's score):**
- Exterior shots are wide, so faces are small. The roof chase reads as a crowd, not as acting.
- Crowd scenes in the room get busy, and Pip is identifiable only by his darker ink and glow.
- Locomotion is good for walk and run. Climb, crawl and zip are simpler (sine-driven limbs), and there are no hand contacts on ledges yet.
- No dedicated SFX for sneeze or crowd murmur (the shared library has none). Music is the existing mood beds.
- The rewind is understood only by its visual effect (icon + scan lines), with no text.

**Unattended suitability:** better than PoC 1. Moves and reactions are named, so a written plan maps almost 1:1 onto library calls, and the timings drive the shots (shot boundaries are read from the actor timeline). Sets come from the kit. It still needs a still-frame review pass: three fixes were needed here (roof fill hid the facade, crowd covered Pip, the clone cap starved the tag). The audit catches darkness and text, but not "hero hidden". A suggested gate addition is a hero-visibility check: a dry-run of the hero's joints against the drawn crowd.

## V3 (owner brief 2026-12-13: PoC 2 scored ~72/100; "exceptional professional animation, not a basic 2D platform game")

No new demonstration (owner: not until production efficiency is established). Reusable capabilities only, checked with
cheap stills (`episodes/stick_lab.js`, a permanent motion-study sheet: ghost poses along each move's arc).

**What was built** (all additions; PoC 1 and 2 render exactly as before, checked):
- **Rig** (`stick.js`):
  - `solid` volume silhouette: tapered thick limbs, a capsule torso, round hands, shoe feet.
  - `knockout` sticker outline: the figure is drawn first, wider, in one colour. Overlapping crowds and busy backgrounds stay readable. Faces, the tuft and the scarf are unchanged.
- **Looks** (`LOOK.hero` / `LOOK.clone`): the hero is near-black with a bright orange scarf and a cream outline. Clones are blue-grey with a muted scarf. The main character can be told apart at a glance.
- **Physics-timed `leap`:**
  - Air time comes from gravity and the apex height. The anticipation crouch and the arm swing-back scale with the jump size, and the arms drive up at take-off.
  - Landing compression depends on impact speed and settles with a spring overshoot.
  - Air shapes: stride, tuck, dive, star. Flips. Landings: stick, roll-out, faceplant.
- **Parkour:** `vault` (hand plant on the obstacle), `wallKick` (foot plant, push-off the other way), `ledge` (grab, hang wobble, mantle).
- **Physical comedy:** `bonk` (head squash, snap-back recoil, dizzy), `trip` (windmill arms, faceplant, legs wobble), `getUp`.
- **Camera** `follow`: a deterministic operator. It trails the actor (averaged over a lag), leads the direction of travel, and shakes on landings in proportion to impact speed.
- **Crowds** `spots`: well-spaced jittered-grid positions, front rows drawn last. This avoids stacked limbs; the knockout outline separates the rest.
- Code: stickmove.js +105 lines (300 total), stick.js +7 (132), stick_lab.js 51.

**Still weak (honest):** the vault's leg swing-through, the roll's contact with the ground, and the ledge mantle are readable but simple. There are no secondary-character interactions yet (grab, throw, carry another stickman). Faces are still the plain-head style, not the reference art's look. Lighting is still flat on the figures (no rim light).

## Measured cost of both demonstrations (and this round)

| | PoC 1 Button | PoC 2 Clone | V3 capabilities (no demo) |
|---|---|---|---|
| Claude (this interactive Opus session; transcript, Opus-weighted eq) | 26 calls, 83k out, 8.0M cache-read = **3.8 eq** | 36 calls, 67k out, 6.2M cache-read = **3.4 eq** | ~2.0 eq so far (stills only) |
| render (container, full video) | 55 s for 26.5 s | 89 s for 32.1 s | 0 (stills: ~3 s each) |
| cash / ElevenLabs | $0 / 0 | $0 / 0 | $0 / 0 |
| for comparison, an automated production video | MM ~0.8 eq; ATW ~1.5 eq (measured) | | |

The demos cost **2-5x an automated production video**. The cause is mostly context, not animation: each call re-reads ~250k cached tokens of a very long session.

**Production efficiency (estimate, NOT measured):** a stickman episode written by one automated pass would compose library moves into choreography data from a compact library index, rather than reading the source. Then come deterministic stills, the audit and a single score pass.
- By analogy with ATW's measured draft (0.83-1.05) and score (0.10) passes, it should land around **1-1.5 eq per video**.
- Rendering is ~90 s per 30 s video in the container.
- Measuring it needs one real automated dry-run pass, which spends ~1 eq. Waiting for the owner's go-ahead.
