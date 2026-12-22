# Stick Happens: pipeline reassessment (2026-12-22)

Measured on the real files: hybrid demo 2 (owner ~80, run 49441426320), Sinking Ship ep001 (opening 64), benchmarks v1-v3.

## What was really holding the quality down
1. **The characters were never lit.** The black outline shell in `rig3d/rig.py` blocked every light ray. Heads and torsos glowed a
   constant flat grey, and the whites of wide eyes rendered black. Every thin-3D benchmark (v1, v2, v3) had this. FIXED.
2. **The move to Blender dropped the professional assets.** Demo 2 used vehicle models, PBR textures and HDRI light. The ship
   interiors used 0 models and 0 textures (episode.py: 112 box() calls; bench3.py v3: 51), with 70 licensed assets unused in
   `assets/`. FIXED for the sequence (`rig3d/dress.py`).
3. **Nobody watched a cut before the final render.** v2 took 2,209 runner-minutes, 146 min wall. Demo 2 took 47 min in total.
   Problems visible only in motion (faces turned away at the key moment, black frames between alarm pulses) reached the final
   render. FIXED: animatic first.
4. **Effort went to locomotion, not staging.** Faces were hidden in the catch and the slide; the child floated beside the hero.
5. **Stories.** 17 audited scripts, median 64; logic failed in 15 of 17 (`storyroom/AUDIT.md`). Animation cannot fix this.
   Automatic writing stays suspended (owner, 2026-12-20).
6. **No audience data** for the current style, so "retention" is still judgement, not evidence.

## Keep
Approved character B + rig v2 motion, narrator, licensed audio, captions, free runners, ship exterior, asset library, studio bot,
story gate, hybrid three.js renderer.

## Change
- Order of work: script -> animatic with voice and sound (~10 min) -> fix in motion -> one final render.
- Every set starts from `dress.py` (models + PBR textures), never from bare boxes.
- Shot rule: the face that carries the emotion is visible at the moment of impact, in every shot.
- `bench3.py --check 2` (8 s) for overlaps before every render.

## Still open
- Scenes are hand-written code (~850 lines for 15 s). A 40 s episode needs reusable shot/action presets to be affordable.
- Final render time per frame in Cycles on free runners.
