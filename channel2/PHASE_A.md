# Second channel, Phase A: artwork results (2026-12-05) - awaiting the user's artistic approval

> **Historical (2026-12-06):** the master creative guide is now `CREATIVE_GUIDE.md` (entertainment-first). This file is kept as a record; where it conflicts, the guide wins.


Boards: `channel2/phaseA/character_A.jpg`, `character_B.jpg`, `character_C.jpg`, `environments.jpg`,
`vector_vs_ai.jpg`, `vector_kit_sheet.jpg`; single images `raw_*.jpg`. All artwork is ours (original designs, prompts
in `artgen/phaseA.json`); no reference material is in the repo.

## How it was made
1. **Open-weight AI illustration** (`artgen/phaseA.json`, `.github/workflows/c2-artgen.yml`, run 47461457603):
   FLUX.1-schnell (Apache-2.0, commercial use allowed), q8_0, 4 steps, via stable-diffusion.cpp on **free GitHub CPU
   runners** (no RunPod, $0). One identity text block per character + one style block, fixed seeds. 15 images,
   12 in parallel. **Measured: 36-59 min per image on a 4-core CPU runner** (sampling ~7.4 s per step-tile, VAE decode
   ~6 min). Whole batch ~1 h 25 min wall clock. A 24 GB GPU would do the same image in seconds.
2. **Hand-built vector** (`vector/kit.py`, `vector/moon_forest.py`): a parametric cut-out rig (one design, any
   expression and shot size) and a procedural SVG forest, rendered in Chromium. Technically animatable, but it gives
   the symmetrical clip-art look the user rejected (ART_DIRECTION.md): kept as a baseline only.

## Assessment (my QC, against ART_DIRECTION.md)
| item | strengths | problems |
|---|---|---|
| A Pip (big-head cartoon) | very readable silhouette (flame hair), funny | head not as huge as designed; scarf comes and goes; reads younger/kids-TV |
| B Rowan (adventurer) | closest to "Emotional storytelling" target; natural clothes, lantern light on him, belongs to the scene | design drifts between images (hair, jacket); sheet panels are inconsistent |
| C Kit (hybrid) | strong expressive eyes, great night shot, distinctive hair | hair shape and age drift a lot between seeds; sheet varies in proportion |
| E1 golden forest | E1_1 (door in a mossy tree arch) is strong and on-story | E1_2 has fake text in the sky |
| E2 moonlit forest | E2_2 (door with light leaking out) = perfect story beat; E2_1 beautiful but poster-like | E2_1 too silhouetted for staging a character |
| E3 interior | E3_1 has the calendar, photos, notes, a door to dark stairs: story-ready | some clutter reads muddy at phone size |

Expression sheets did NOT deliver the six asked emotions clearly, and every character drifts between images. This
confirms: prompts + seeds alone are not a character identity system. Consistency needs reference conditioning
(an edit model fed the approved model sheet) and/or a character LoRA (TECH_OPTIONS.md section 3): GPU work.

## Recommendation
- **Style:** concept B's world and lighting with C's expressive eye/face language (bigger head, bigger eyes than B,
  asymmetric expressions), i.e. a B/C hybrid. Environments E1_1, E2_2, E3_1 are the direction for the door story.
- **Production approach (to prove in Phase B):** AI-generated painted art (Apache-2.0 models) + identity system;
  environments animated as 2.5D layers with our own FX (mist, fire, fireflies, light) in Blender on free runners;
  character performance compared two ways on the same shot: (a) image-to-video (Wan 2.2, Apache-2.0) with drift QC,
  (b) painted cut-out layers / mesh deformation from the same artwork.
- **Compute:** stills can stay on free CPU runners (slow but $0). Reference-conditioned editing (Qwen-Image-Edit,
  ~20B) and image-to-video are impractical on CPU: Phase B needs a small, capped RunPod budget (estimate in
  TECH_OPTIONS.md: a few dollars), only with the user's explicit approval.
