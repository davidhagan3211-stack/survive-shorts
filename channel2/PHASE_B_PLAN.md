# Phase B: animation proof of concept - PLAN (nothing paid runs before the user's final confirmation)

User budget: up to **$2** of the existing RunPod balance ($25), one controlled experiment. No new credit, no
subscriptions. The paid run needs the user's explicit "go" on the final numbers below.

## The 8-12 s scene (9:16, 1080x1920, 30 fps)
| # | time | shot | action (character + environment) | method A (AI image-to-video) | method B (layered 2D, free) |
|---|---|---|---|---|---|
| 1 | 0.0-2.6 | wide, low, tracking | Kit walks along the mossy golden forest path; leaves blow across; sun rays and dust drift | Wan I2V from keyframe | painted layers in 2.5D parallax + walk via pose frames + FX |
| 2 | 2.6-4.2 | medium over-shoulder | he slows and stops; between two trees ahead: a lone wooden door | Wan I2V | 2.5D + FX |
| 3 | 4.2-6.2 | close-up | curiosity turns into confusion (brow rises, head tilts, eyes narrow) | Wan I2V (face acting) | expression keyframes cross-blended + mesh warp |
| 4 | 6.2-7.6 | insert | his hand reaches out and grips the handle | Wan I2V | cut-out arm + warp |
| 5 | 7.6-10.5 | medium, door side | door swings open, warm light floods his face; strong reaction (recoil, eyes wide) | Wan I2V (first frame) | 2.5D light reveal + reaction keyframes |

Keyframes (start frame of every shot) are made **free** on GitHub CPU runners with FLUX.2 klein 4B, conditioned on
the approved master sheet (identity) and the approved environment (E1_1 golden forest with the door; E2_2 for light
leaking). Sound: our SFX library (footsteps, leaves, wind, creak, light swell); no narration for this test.

## Proposed paid experiment (to confirm)
- **Model:** Wan 2.2 I2V-A14B (Apache-2.0) + lightx2v 4-step distillation LoRAs (Apache-2.0), diffusers.
  Generation at 720x1280, 81 frames (5 s @16 fps, we keep the best 1.5-3 s), interpolated to 30 fps and upscaled to
  1080x1920 for free on CPU afterwards.
- **GPU, in order of preference (the job takes the first available at or under its price cap):**
  1. L40S 48 GB (~$0.86/h community, quoted) - no offloading needed
  2. RTX A6000 48 GB (~$0.49/h) / A40 48 GB (~$0.40/h) - slower, no offloading
  3. RTX 5090 32 GB (~$0.69/h) - fp8 weights
  4. RTX 4090 24 GB (~$0.34/h) - fp8 + CPU offload (slowest)
  Live prices are checked by the existing preflight before anything is created; the job refuses a price above the cap.
- **Setup:** pod start ~3-5 min, model download (~45 GB) ~5-10 min.
- **Generation (estimate, to be measured):** ~2-4 min per clip on a 48 GB card with 4-step LoRAs; 5 shots x 3 takes =
  15 clips = ~30-60 min. Usable clips expected: 1 per shot after drift QC (5 of 15).
- **Total estimate:** ~45-75 min at <= $0.90/h = **~$0.70-1.15**. Storage: container disk only, deleted with the pod
  (no network volume, no persistent storage charge).
- **Hard limits:** max runtime **110 min**; price cap **$0.95/h**; worst case 110/60 x 0.95 = **$1.74 <= $2**.
- **Safeguards (existing `studio/ci/runpod_bench.py` controls):** prepaid balance only (refuses postpaid), approved-$
  cap and worst-case check before creating anything, exactly one pod, deadline, terminate in `finally`, a separate
  `--reap` job `if: always()`, an in-pod self-terminate watchdog, balance read before/after for the real cost,
  Telegram report. Clips saved to the GitHub artifact before the pod is terminated. Requires the user to set
  `RUNPOD_ENABLED=true` (now off) for the run, and back to false afterwards.

## Comparison and QC
Both methods are rendered for the same shots. Per shot: character drift vs the master sheet (face, hair, clothes,
colours), flicker, hand anatomy, object persistence, motion quality, and time/cost. Clips that drift, morph, flicker,
lose objects or break anatomy are rejected. Deliverable: the best cut as a playable MP4 on Telegram (when authorised),
plus a side-by-side of A vs B and the measured numbers.

Sources: lightx2v LoRA licence huggingface.co/lightx2v/Wan2.2-Distill-Loras; Wan 2.2 licences and VRAM
(TECH_OPTIONS.md sources).
