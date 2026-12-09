# Second channel: animation technology options and GPU costs (Phase A research, 2026-12-05)

Status: **research only.** RunPod is deactivated (the user turned automatic GPU deployment off after the RTX 4090
render benchmark; balance $25, nothing spent). No RunPod job runs without the user's explicit approval of the exact cost.
The existing safeguards in `studio/ci/runpod_bench.py` (prepaid balance only, approved-$ cap, worst-case check, one pod,
deadline, terminate in `finally`, `--reap` job, in-pod watchdog) are the template for any future AI job on RunPod.

Prices and speeds below are **quoted or estimated, not measured** unless marked "measured". Verify licences on the
official model card before production use.

## 1. Production approaches compared

| approach | look it can reach | character consistency | animation quality | cost / effort | verdict |
|---|---|---|---|---|---|
| Blender Grease Pencil (hand-drawn frames in Blender) | real 2D drawing, any style | perfect (we draw it) | as good as the animator; frame-by-frame needs an artist | huge manual effort per shot; Claude cannot draw frame-by-frame at this quality | not practical alone |
| Blender articulated 2D rig (cut-out on image planes) | as good as the painted parts | perfect | good for walks, reaches, heads, blinks, mouths; limited for turns and big perspective changes | reuses our Actions pipeline, free CPU render | **strong for character acting** |
| Hybrid 2.5D (painted layers in depth + camera) | as good as the paintings | n/a (environments) | parallax, push-ins, rack focus, mist, light | cheap; reuses Blender + Actions | **strong for environments** |
| Layered illustrated environments + FX (fire, smoke, mist, water, leaves, light) | high | n/a | living backgrounds instead of slideshows | cheap; FX are reusable library items | **needed in every approach** |
| Sprite animation (drawn pose sheets) | as good as the sprites | good if sprites come from one model sheet | limited cycles, stiff unless many sprites | sprites must be drawn/generated | useful for small cycles only |
| Mesh deformation (warp/puppet a single illustration) | keeps the illustration | perfect | breathing, sway, small gestures only; big moves tear | cheap | good for idle life, not for actions |
| AI original image generation (open weights) | **highest painterly detail** (Phase A test) | weak by prompt alone; needs an identity system (§3) | none (stills) | ~free per image on GPU; slow but free on CPU runners | **best source of artwork** |
| AI image-to-video (open weights, e.g. Wan 2.2) | keeps the illustration's look if the clip is short | drifts/morphs over seconds; must be QC-rejected | the most natural motion (walks, cloth, hair, water) when it works | GPU needed; several takes per shot | **promising, must be proven in Phase B** |
| Hybrid: generated art + rig/2.5D + selective image-to-video | high | controlled | rig for precise acting, I2V for organic shots, FX everywhere | moderate | **recommended direction** |

## 2. Open-weight models (commercial licences matter: the channel will be monetised)

| model | use | licence (check card) | GPU memory | speed (quoted/estimated) |
|---|---|---|---|---|
| FLUX.1-schnell (12B) | images | Apache-2.0 | 24 GB fp8 / 16 GB q8 | 1024² in ~2-4 s on a 4090; **measured on free 4-core CPU runners: see PHASE_A.md** |
| FLUX.1-dev / Kontext-dev | images / edit with reference | FLUX Non-Commercial licence: **avoid** (needs a paid BFL licence for commercial use) | 24 GB+ | - |
| FLUX.2 klein 4B | images / edit | Apache-2.0 (only the 4B; 9B and 32B are non-commercial) | ~12 GB | fast |
| Qwen-Image / Qwen-Image-Edit (2509/2511, ~20B) | images; edit with 1-3 reference images = character identity | Apache-2.0 for the edit releases (newer Qwen-Image-2.1 is research-only: avoid) | ~20 GB fp8; 24 GB card with offload, 48 GB comfortable | ~20-60 s/image on a 4090 (estimate) |
| HiDream-O1-Image | images | reported MIT (verify) | large | - |
| Wan 2.2 TI2V-5B | image-to-video 720p | Apache-2.0 | 24 GB (8 GB with heavy offload) | ~5-9 min per 5 s clip on a 4090 (quoted) |
| Wan 2.2 I2V-A14B | image-to-video, best open quality | Apache-2.0 | 24 GB fp8 + offload; 48-80 GB comfortable | ~10-15 min per 5 s 720p on a 4090 at full steps; under a minute with 4-step distilled LoRAs (quoted, GPU unstated) |
| LTX-Video / LTX-2 | fast image-to-video | disputed: LTX licence (revenue threshold) vs Apache for some versions | 12-24 GB | fast (seconds to a minute) |
| HunyuanVideo (1.0) | video | Tencent licence excluding EU, UK, South Korea: **not usable for a UK business** (1.5 reportedly Apache: verify) | 45-80 GB | slow |

## 3. Character identity system (mandatory if AI art is used)

1. Approved **model sheet** (front / 3/4 / side / back + 6 expressions) = the canonical reference, committed.
2. Fixed **identity prompt** (the exact text block per character, in `artgen/*.json` `chars`) + fixed style block + seed log.
3. **Reference conditioning:** generate every new pose/shot with an edit model that takes the model sheet as an input
   image (Qwen-Image-Edit, Apache-2.0), instead of from text alone.
4. Optional **character LoRA** trained on 20-40 approved images of the character (one-off GPU job, ~30-60 min on a 24 GB
   card) for the strongest lock.
5. **Pose guidance** (OpenPose/depth ControlNet or a posed rig render as a guide) so the action is exact.
6. **Automatic drift QC:** compare every frame of a generated clip with the model sheet (face embedding / colour
   histogram of hair, jacket, skin) and reject clips that drift, morph, flicker, lose objects or break anatomy;
   human review of the survivors.

## 4. GPU choices on RunPod (do not rely on one card type)

Quoted Community Cloud prices (2026 snapshots, verify in the console; Secure Cloud is roughly 1.5-2.5x):

| GPU | memory | ~$/h | fits | notes |
|---|---|---|---|---|
| RTX 3090 | 24 GB | 0.22 | FLUX fp8, Qwen-Edit with offload, Wan 5B, Wan 14B fp8 + offload (slow) | cheapest 24 GB; ~45-50 % of a 4090 |
| RTX 4090 | 24 GB | 0.34 | same as 3090, ~2x faster | availability failed in our benchmark |
| RTX A6000 / A40 | 48 GB | ~0.5-0.6 | Wan 14B without offload, Qwen-Edit comfortably | slower per GPU than a 4090, but no offload |
| L40S | 48 GB | ~0.9-1.1 | everything above, fp8 hardware | good all-rounder |
| RTX 5090 | 32 GB | 0.69 | FLUX, Qwen-Edit fp8, Wan 14B fp8 | fastest consumer card |
| A100 80 GB | 80 GB | 1.2-1.8 | everything, batch | high availability |
| H100 80 GB | 80 GB | 2.0-2.7 | everything, fastest | worth it only for big batches |

A job should accept a **list** of acceptable GPU types (cheapest first) and the approved $ cap, not one card.

## 5. Estimated cost per unit (to be replaced by measurements in Phase B)

Assumptions: 40-s video = ~12 shots; AI image-to-video for ~8 of them (the rest rig/2.5D), 3 takes per shot to
survive drift QC = ~24 clips of 5 s; images: ~40 generations (shots + spares).

| unit | RTX 3090 ($0.22/h) | RTX 4090 ($0.34/h) | A6000/A40 48 GB (~$0.55/h) | L40S (~$1/h) |
|---|---|---|---|---|
| image (FLUX-schnell, ~5-10 s) | <$0.001 | <$0.001 | <$0.002 | <$0.003 |
| image with reference (Qwen-Edit, ~40-90 s) | ~$0.005 | ~$0.004 | ~$0.01 | ~$0.02 |
| 5-s clip, Wan 2.2 14B 720p full steps (~25 / 12 / 15 / 8 min) | ~$0.09 | ~$0.07 | ~$0.14 | ~$0.13 |
| 5-s clip, Wan 2.2 14B 4-step distilled (~3 / 1.5 / 2 / 1 min) | ~$0.01 | ~$0.01 | ~$0.02 | ~$0.02 |
| finished 40-s video (24 clips full steps + 40 images + pod start-up/model download ~20 min) | ~$2.3 | ~$1.9 | ~$3.7 | ~$3.5 |

Per video, GPU cost is likely **$1-4**: small next to ElevenLabs. The real risk is time and rejected takes, which
Phase B will measure. Model downloads (30-60 GB) at every pod start are a hidden cost: a RunPod network volume
(paid storage, needs approval) would avoid them.

## Sources (2026 web snapshots, secondary unless noted)
- Video model licences/VRAM: fuser.studio/articles/best-open-source-video-models, vdf.ai/blog/best-local-video-generation-models,
  thecascadehub.com/open-source-ai-video-models-wan-hunyuan-ltx-compared
- Image/edit licences: bfl.ai/blog/flux-1-kontext-dev (official), invideo.io/blog/open-source-image-models-licenses,
  venturebeat.com (FLUX klein licences), yage.ai (Qwen-Image-2.1 licence)
- Wan 2.2 timing: huggingface.co/lightx2v/LightWan2.2-A14B, dev.to (best GPU for Wan 2.2), adg.csdn.net (3090 vs 4090)
- RunPod prices: runpod.io/gpu-models/rtx-4090, runpod.io/pricing, thundercompute.com/blog/Runpod-pricing-vs-thunder-compute,
  dev.to cloud GPU pricing comparison 2026; our `studio/costs/rates.json`
