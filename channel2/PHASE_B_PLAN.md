# Phase B: animation proof - DONE 2026-12-05 (run 47552421498, $0.31 spent of $3.75): results in proof_2026-12-05/README.md

> **Historical (2026-12-06):** the master creative guide is now `CREATIVE_GUIDE.md` (entertainment-first). This file is kept as a record; where it conflicts, the guide wins.


Goal: a playable 8-12 s cinematic shot sequence. Kit (locked) walks through the illustrated forest, notices the door,
curiosity turns to confusion, reaches for the handle, the door opens onto light, strong reaction. 9:16,
1080x1920, 30 fps, with sound.

## Pipeline (built and checked for free)
1. **Keyframes** (free, CPU, run 47532222729, in progress): one start frame per shot, 2 candidates each. FLUX.2 klein
   4B conditioned on Kit's master image + the approved forest-door environment (E1_1). I pick the best by eye and copy
   them to `channel2/phaseB/keyframes/` before the paid run.
2. **Image-to-video** (the paid part): Wan 2.2 I2V A14B, run by the same pinned stable-diffusion.cpp CUDA image that
   made the GPU artwork benchmark work. `channel2/phaseB/shots.json`: 5 shots x 2 takes; 720x1280, 49 frames (3 s at
   16 fps) each, 4 steps (lightx2v distillation), flash attention, CPU offload of the inactive expert. Take 1 of every
   shot runs first, and the finished clips are saved after every clip.
3. **Assembly** (free, GitHub runner, `assemble.py` + `cut.json`): cut, 16 -> 30 fps motion interpolation,
   1080x1920, sound (the shared synthesiser: forest breeze, footsteps, handle grab, door, light swell), MP4.
   Plus a 30 fps MP4 and a contact sheet of every take -> Telegram (🗝️ CHANNEL 2). Re-cuts cost nothing.

| shot | time | framing | action | start frame |
|---|---|---|---|---|
| 1 | 0.0-2.6 | wide, low, camera tracks back | Kit walks the mossy path; leaves blow across, sun rays, dust | kf1_walk |
| 2 | 2.6-4.2 | over the shoulder | he slows and stops; the lone door ahead in a pool of light; push-in | kf2_notice |
| 3 | 4.2-6.2 | close-up | curiosity turns into confusion (brow down, head tilt, squint) | kf3_curious |
| 4 | 6.2-7.6 | insert | his hand closes around the iron ring handle | kf4_reach |
| 5 | 7.6-10.5 | medium | door opens, golden light floods out, he recoils (wide eyes, arm up) | kf5_open |

## The paid run, for approval
- **Models (all Apache-2.0; licences checked automatically on every push and refused otherwise):**
  - Wan 2.2 I2V A14B (Wan-AI; Q8_0 GGUF by QuantStack);
  - lightx2v Wan2.2-Distill-Loras, I2V 4-step (high and low noise);
  - UMT5-XXL text encoder (Q8_0);
  - Wan 2.1 VAE.
  - The download is about 38 GB.
- **GPU:** RTX A5000 24 GB (**$0.16/h**, proven available and fastest per dollar in the artwork benchmark). If no
  A5000 is free, then RTX 3090 ($0.22/h), then RTX 4090 ($0.34/h). Each type is tried once. **Once a pod has run,
  no other card is tried.** Price cap **$0.40/h**.
- **Setup (estimate from measurements):** pod running in ~20 s; packages + 38 GB download ~7-9 min. The artwork
  run downloaded 16 GB in ~3 min.
- **Generation (estimate, not yet measured):** ~5-9 min per 3-s clip at 720x1280 on an A5000; 10 clips =
  **~50-90 min**. A 4090 would take about half the time.
- **Expected usable clips:** at least one per shot is the goal; my estimate is 5-7 of 10. The first test shows whether
  the clips hold Kit's identity (no morphing or flicker, believable hands).
- **Expected cost:** ~60-100 min x $0.16/h = **~$0.16-0.27** (A5000), or ~$0.20-0.31 on a 4090. Storage: 90 GB
  container disk, deleted with the pod; no volume, no persistent storage charge.
- **Hard limits:** 100 min per pod and $0.40/h. Worst case for the single pod that runs: **$0.67**. The theoretical
  worst case for all three card types (only if the first two could not even be created) is 3 x 0.40 x 100/60 =
  **$2.00**, which is within the $2 approved. The gate refuses anything above $2, $0.70/h or 100 min.
- **Safeguards:** all of the artwork benchmark's, which worked in practice:
  - prepaid only, and the live price is checked before creating anything;
  - one pod at a time, with a deadline;
  - termination in `finally`, verified;
  - a reaper step that always runs, plus an in-pod self-delete at 105 min;
  - no volumes, and our key never enters the pod;
  - the approval file is consumed at the end, so paid deployment switches itself off.

  New for Phase B:
  - partial results are saved if the deadline hits;
  - a startup timeout (25 min);
  - no retry on another card after a pod has run.

## To run (after the user approves)
Copy the chosen keyframes to `channel2/phaseB/keyframes/`, then push `channel2/phaseB/approval.json` (approved_usd 2.00,
max_hourly 0.40, max_minutes 100, gpus A5000, 3090, 4090). `.github/workflows/c2-anim-bench.yml` does the rest and
reports to Telegram.

## Alternative kept in reserve (free, no GPU)
Layered 2.5D: painted layers with parallax, light and particle FX, and expression keyframes cross-blended. It is used
if Wan's clips drift, and for shots that need exact control.
