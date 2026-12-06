# Phase B v2: revised 8-12 s animation proof (PREPARED, NOT ACTIVE: awaiting the user's spending approval)

Answers the user's review of 2026-12-06. Kit, the artwork pipeline and the approved environment are unchanged.

## 1. Why the model invented a brown-haired person (c4)
Wan 2.2 image-to-video knows the character only from pixels it can see in the start frame. There is no identity or
reference input in this model: sd.cpp's `-r` reference images are for FLUX Kontext and MiniMax, not Wan.
1. **The start frame showed only an arm entering from the edge.** The model has to complete a body for that arm, and
   it invents one from its training data, not from Kit.
2. **Our prompt asked for things that were not in the frame.** It said "Kit's hand", and the name means nothing to
   the model. The shared suffix "the same character throughout, consistent face, hair and clothes" names a face and
   hair. With no face in view, the model drew one.
3. **Negative words did nothing.** "No morphing, no flicker" sat in the positive prompt, and with the 4-step
   distillation LoRA the guidance is off (cfg 1.0), so a negative prompt has no effect at all.
4. **The camera was free to drift.** Nothing pinned the end of the shot, so the clip could wander to a new
   composition.

c5's face morph has the same root. A huge light flood washes out the pixels that carry Kit's identity, so the model
repaints the face.

**Fixes in v2:**
- **Every start frame shows Kit's face** wherever any part of him is in frame. The grip is a medium side shot, with
  his profile and the handle in one frame. A true hand-only insert is made only as a crop of an approved take, never
  generated from an arm.
- **Both ends are pinned for the interaction shots.** sd-cli `--end-img` (verified in the pinned build) fixes the
  last frame too, for the walk, the reach and the door opening. The door must arrive open on its hinges, and Kit must
  arrive recognisable and lit, not washed out.
- **Prompts describe only what is visible**, with no names and no "face/hair" words in shots where those are absent.
  They ask for a static camera.
- **Light is soft and stays off the face.** The end frame is drawn with readable light, so the model cannot flood it.
- **Two-gate QC.** A take with substitution, major morphing, a clothing change or broken anatomy is rejected whole
  (channel2/qc/REVIEW_GUIDE.md).

## 2-6. How v2 addresses movement, life, acting, interaction and light
| user point | v2 change |
|---|---|
| walk | **Static wide side view**, Kit crossing the frame left to right. The start frame is mid-stride (planted heel, push-off foot, opposite arm swing). The end frame is the same set with Kit further along, so he must really travel: no camera tracking to hide walking in place. The prompt asks for alternating planted steps, weight shift, shoulder turn, hair, jacket and satchel swing. The QC rejects sliding feet and a dying walk. |
| environment life | Every prompt carries the same wind block: swaying leaves and branches, a few falling leaves, moving ferns, floating dust in the rays, slowly shifting dappled light. Wan animates these natively. There are no added overlays (no visual noise). |
| facial acting | The approved close-up (c3 take 3: curiosity, then confusion) **continues seamlessly** from its last frame into a new clip: eyes narrow (suspicion), gaze to the door, a slow blink, a head tilt, lips pressing, then a small decisive breath. The surprise and awe come in the door shot and the reaction close-up. Every change answers what he sees. |
| door interaction | Two pinned shots, 1.5 s and 2.4 s. **Reach to grip:** Kit's profile in frame, the fingers close round the ring. **Grip to open:** he leans back and pulls, and the door turns on its right-edge hinges towards him. The door's look, handle side, hinge side and Kit's facing direction are fixed by the approved door frame (kf5, used as the reference for all door keyframes). |
| lighting and reveal | Soft warm light spreads from the widening gap onto the ground and his face. The end frame is drawn with his face clearly readable. The ending reaction close-up has the light from the side, with no glare. |

## 7. Production QC (built and calibrated, free)
- **`channel2/qc/qc_clips.py` (automatic):** checks for character substitution and clothing change (novel colours),
  morphing, object loss, glare, flicker, boiling, and faces in no-face inserts, and flags camera motion. It runs on
  every paid run before any assembly.
- **Visual gate:** `review.json` per take, using the rule list in `channel2/qc/REVIEW_GUIDE.md`.
- **`assemble.py` enforces both gates.** A final cut that uses a rejected take, or any second outside a take's clean
  part, stops the assembly.
- **Calibration on the 15 takes** (`channel2/qc/calibration.md`):
  - substitution caught 3/3;
  - face morph and glare caught 3/3;
  - door loss caught 2/3;
  - clean close-ups passed 3/3;
  - walking in place and object loss behind an occluding body are visual-only.

## 8. The first experiment, measured (run 47552421498)
| item | value |
|---|---|
| model | Wan 2.2 I2V A14B (Q8_0 GGUF, both experts) + lightx2v 4-step distillation LoRAs; UMT5-XXL Q8_0; Wan 2.1 VAE; stable-diffusion.cpp CUDA (pinned image) |
| settings | 2 high-noise + 2 low-noise steps, euler, cfg 1.0, flow-shift 5.0, flash attention, CPU offload + mmap, start frame only |
| GPU | RTX 3090 24 GB, $0.22/h, Community cloud (the A5000 was unavailable, $0) |
| total RunPod spend | **$0.311** (by balance), pod 82.9 min incl. ~10 min setup (38 GB download) |
| time per clip | ~290 s: sampling 2 x 106 s, VAE decode 56 s, encode 15 s |
| native output | 720x1280, 16 fps, 49 frames = 3.06 s (assembled to 1080x1920, 30 fps by motion interpolation) |
| clips attempted | 15 (5 shots x 3 takes), all completed |
| usable clips (both gates) | 3 whole takes (all c3 close-ups); 6 partly usable (c1 to 1.2 s, c2 to 1.5-1.8 s); **6 rejected** (all c4 substitution, all c5 morph/glare) |
| usable seconds | 17.7 s of 45.9 s generated (39 %) |
| cost per usable second | **$0.018** of generated footage; per second of a gate-passing film (one take per shot) $0.311 / 5.9 s = **$0.053** |
| strongest settings | start frame with Kit's whole face, small physical motion, static camera (c3: 100 % usable). Weakest: start frame without a face (0 %), big light effects (0 %), and long moves under the 4-step LoRA, where motion decays after ~1.2 s |

**Estimated cost of a complete 30-45 s video** with the v2 approach, on an RTX 3090:
- footage: 14-20 shots x about 2.5 takes = 35-50 clips x ~$0.018 = $0.65-0.90;
- setup: plus ~$0.04;
- keyframes on GPU: about $0.0009 each.
- **Total: about $0.70-1.00 per video** (about 3-4 GPU hours; split across pods under a per-pod limit).
- With 3+3 steps, if the A/B below shows that is better: about $0.90-1.30.

## 9. The proposed paid run (v2 proof)
Shots (about 12 s; reused = no GPU cost):

| # | shot | source | length |
|---|---|---|---|
| 1 | walk, static side view, start and end pinned | **new** `w` | 2.2 s |
| 2 | over-the-shoulder, door ahead | **reused** c2 take 2, 0.2-1.5 s | 1.3 s |
| 3 | close-up: curiosity to confusion | **reused** c3 take 3 | 2.0 s |
| 4 | same close-up, continuing: suspicion and decision | **new** `s` (starts from c3 t3's last frame) | 1.6 s |
| 5 | reach to grip, profile in frame, pinned | **new** `r` | 1.5 s |
| 6 | pull, door swings open on its hinges, soft light, surprise, pinned | **new** `o` | 2.4 s |
| 7 | reaction close-up: awe, readable warm light | **new** `x` | 1.3 s |

- **Clips:** 15 (`channel2/phaseB2/shots.json`, 720x1280, 49 frames each).
  - Takes: walk, reach and open 3 each; the two close-ups 2 each.
  - **A/B settings test:** walk and open once more at 3+3 steps instead of 2+2, to find the better setting for
    production.
  - Order: take 1 of everything, then the A/B, then takes 2 and 3. Clips are checkpointed, so a deadline keeps all
    finished work.
- **Estimated time:** ~76 min of generation + ~10 min setup = **~86 min on an RTX 3090**, ~50 min on a 4090. The
  A5000 would need ~105 min and lose its last takes to the deadline, so it is tried last.
- **Expected cost: ~$0.30** (3090 or 4090; ~$0.27 on an A5000).
- **Requested approval:**
  - max total **$2.00**;
  - max **$0.40/h**;
  - max **100 min per GPU**, including setup;
  - GPUs: 3090, then 4090, then A5000, with only the first one that runs used.
- **Worst cases:** the real worst case for the pod that runs is 0.40 x 100/60 = **$0.67**. $2.00 is the formal ceiling
  only if two card types fail to start, which costs $0.
- **All safeguards unchanged:**
  - prepaid balance only, live price checked;
  - one pod at a time, deadline, verified termination, reaper;
  - in-pod self-delete;
  - no volumes, no persistent storage;
  - the approval file is consumed (paid deployment switches itself off).
- **After the run (free):**
  1. automatic QC;
  2. a PRE-REVIEW cut to Telegram;
  3. my frame-by-frame visual review (`review.json`);
  4. the final gated cut to Telegram.

## Does Wan 2.2 I2V A14B really use an end frame? (investigated 2026-12-06)
Yes, through the same input the model already uses for the start frame.
- **Mechanism.** Wan 2.2 I2V A14B takes its image condition as extra input channels: a mask plus the VAE latents of a
  conditioning video.
  - sd.cpp's Wan program (`src/api/templates/video_wan.dgl`) puts the start frame at frame 0 and the `--end-img` frame
    at the last frame.
  - It sets the mask on both, so the model is told to match both.
  - This is the same mechanism Wan 2.1 FLF2V uses. It is not a prompt hint or a blend.
- **Officially documented.** sd.cpp ships an official example, "Wan2.2 FLF2V 14B" (`docs/dgl/wan/wan2-2-first-last-frame-a14b.dgl`).
  - It uses exactly our files: `Wan2.2-I2V-A14B-HighNoise/LowNoise-Q8_0.gguf`, umt5-xxl Q8_0 and the Wan 2.1 VAE.
  - No extra model is needed; the CLIP-vision encoder is only for Wan 2.1.
  - ComfyUI's "Wan 2.2 first-last frame" workflow uses the same I2V A14B models the same way.
- **Pinned build.** `sd-cli --help` of our pinned CUDA image lists `--end-img <path>` (artifact sdcpp-docs, run
  47641115790).
- **Caveats:**
  - Wan 2.2 was not released with a dedicated FLF model. End-frame matching works well when the two frames show the
    same set and a plausible move between them, and less well for large changes. Hence end frames are edits of the
    start frame, and moves are a few seconds.
  - With the 4-step LoRA, the last few frames can snap to the end image. The QC's drift and boil checks catch a snap,
    and the cut can end before the last frames.
  - The pinned build is older than the source read here. The first clip of the run (`w_t1`) shows whether the end
    frame is honoured: its last frame must match `w_end.png`. If not, the remaining pinned shots are still usable as
    start-frame-only takes.

## Before the paid video run
- **Stage 1 (free CPU, running, run 47641609748):** start keyframes for walk, reach, open and reaction, 2 seeds each
  (`keyframes_start.json`). I pick each by eye against Kit's locked sheet.
- **Stage 2 (end keyframes): proposed on the RTX A5000**, not the CPU (`keyframes_end.json`).
  - Walk end, grip end and door-open end, 2 seeds each = 6 images, each an edit of the chosen start.
  - Time: 6 x ~17 s + ~5 min start-up = **~7 min**.
  - **Expected cost ~$0.02** (list price $0.16/h; the benchmark was billed ~40 % below list, so likely ~$0.01).
  - Approval asked: max **$0.20**, **$0.25/h**, **15 min**; GPUs A5000, then 3090, then A4500; first card that runs
    only. The real worst case for the one pod is 0.25 x 15/60 = **$0.06**.
  - The same on free CPU: $0 but ~1.5-2.5 h.

## Total to complete the revised animation
| step | expected | real worst case (one pod) |
|---|---|---|
| end keyframes, A5000 | ~$0.02 | $0.06 |
| 15 video clips, 3090 | ~$0.30 | $0.67 |
| QC, assembly, review, Telegram | $0 | $0 |
| **total** | **~$0.32** | **$0.73** |

The balance is ~$24.67, and nothing new is purchased.
