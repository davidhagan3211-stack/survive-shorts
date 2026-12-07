# Production method study: controllable 2D cut-out animation (2026-12-07)

The user rejected the slideshow method: separate AI pictures plus camera zooms. This note asks whether a 2D cut-out
puppet acting inside layered environments can work for us. **Nothing here is a production. $0 was spent.**

## What was built and tested

The code is in `channel2/puppet/`: `rig.py`, `actions.py`, `test_market.py` and `sheet.py`. Pure Python and Pillow.
It runs on any CPU.

| tested | result |
|---|---|
| **The hero as a puppet.** Separate code-drawn parts (head, hair, eyes, brows, mouth, torso, backpack, compass, arms, legs, boots) on a skeleton. Arms and legs use 2-bone IK. | **Works.** `puppet_rig_sheet.png`: 8 poses, 17 face presets, 15 mouth shapes. He is recognisable but simpler and less charming than the sheet. |
| **Faces.** Brows, eyelids, pupil size and look direction, blinks, spiral eyes, sweat drops. | **Works.** Presets blend per frame. |
| **Reusable actions.** Walk cycle (the planted foot does not slide), slip, windmill flail, fall with squash, lie, sit up, rub head, reach, grab, bite, chew, tremble. | **Works for these.** Run, jump, climb and turning round exist only as still key poses. Lip-sync to narration is not built (the mouth shapes exist). |
| **Hands and objects.** A hand reaches a world object by IK. The object attaches to the hand. | **Works** (the apple pick-up and bite). |
| **Physical cause and effect.** Scripted arcs and bounces: the apple drops, rolls, is stepped on, flies up, bonks him and lands; an avalanche of 120 apples packs into a mound. | **Works.** Motion is scripted, not simulated, which suits comedy. |
| **Camera.** Tracking, push-ins, cuts, a whip pan, shake. Depth-of-field blur on the set when close. | **Works**, inside the limits of the plate (below). |
| **Effects.** Sound words (THUD!, BONK!, CHOMP!), dust, contact shadows, the set's light tinted onto the puppet. Event-timed sound effects plus music, reusing `studio/director/sound.py` and `music.py`. | **Works.** |
| **Cost and speed.** 11.4 s at 1080×1920, 30 fps. | About 2 min on 4 CPU cores. Free GitHub Actions runners can do this. |

The test is `channel2/puppet/puppet_test.mp4`. Its story: he walks, an apple rolls under his foot, he slips, flails
and falls (THUD), and the same apple comes down on his head (BONK). He sits up, picks it up and bites it smugly. A
rumble from the stall follows, an avalanche of apples buries him, and he keeps chewing, deadpan.

## Limits (critical)

1. **The look.**
   - Hand-coded shapes are plainer than the illustrated sheet.
   - There is one 3/4 view, mirrored. There are no front, back or turnaround views yet.
   - A better puppet needs better drawn parts. One option is SVG parts drawn by a person, which the same skeleton could load.
2. **Painted plates are flat.**
   - Nothing inside a plate can move or be touched.
   - Baked-in details stay: the frozen pigeons and tea, and the full apple pile even after the avalanche.
   - Resolution is low (768×1344), so close-ups need blur.
   - There is little room around the ground line: the first try put the fallen hero off the bottom of the picture.
   - Long pans need wider or layered sets.
   - Fix (not tested): generate backgrounds, foreground layers and touchable props separately, with props on a flat colour that is keyed out.
3. **Style seam.** A flat cartoon puppet on a painted plate is visible. Tint and shadows help but don't remove it.
   It is close to R1, where simple characters sit on rich sets.
4. **Authoring is the bottleneck, not rendering.**
   - Every action is numbers written per scene. This 11-s test took most of a session, including building the engine.
   - A library makes each new scene faster. Turning a story into choreography automatically is **not demonstrated**.
5. **Not demonstrated:**
   - a second character (it would reuse the same rig with a new style);
   - crowds;
   - lip-sync;
   - signs, counters and freeze frames (all easy, but not shown);
   - cross-section sets;
   - a second location.

## Technologies compared

| option | verdict |
|---|---|
| **Python cut-out (built here)**; the stickman bot's `free/engine/` already works this way | **Recommended base.** Free, CPU only, fully controllable, already in our pipeline and tools. |
| SVG parts (drawn in Inkscape) + the same code, rendered with resvg | **Best next step for quality.** Same control with better drawings. Not tested yet; needs drawn parts. |
| Blender Grease Pencil / image planes with bones | Possible: we already render Blender on Actions. Real parallax and lighting, but heavier and slower to author. Later, if needed. |
| Godot (headless movie writer) | Not recommended now: a new pipeline, and rendering on CI runners is uncertain. |
| Sprite frames (pre-drawn per action) | Not for the hero: every action needs new drawings, and AI frames don't match. Fine for small effects. |
| Spine / DragonBones skeletal tools | Spine is paid (no purchase). DragonBones is unmaintained. Our own skeleton covers this. |
| AI images | **Yes for backgrounds and props** (plates work). **No for the hero's frames or body parts** (inconsistent, with seams). |

## Can it reproduce the references?

**R2 (Oddball): yes, at its core.** Its core is pose-to-pose cut-out animation with physical gags, sound words,
bounces, squash and exaggerated faces, and this test does that.
- Signs, counters and freeze frames are easy to add.
- Cross-sections and long panning sets need sets built for them.

**R1: partly.**
- The rich painted environment and big expressions carry over.
- The hero touching things that are painted into the plate does not; layered sets and props are needed.

## Decision needed from the user

1. **The puppet's look:** this simplified version, or better drawn parts (SVG) on the same skeleton. Drawn parts
   cost time or a human artist; nothing would be bought without approval.
2. **Whether to continue.** The next free step would be:
   - layered environment tests (background, foreground and props generated separately);
   - run, jump and climb;
   - lip-sync;
   - a second character;
   - a second, different 10–15 s test.
