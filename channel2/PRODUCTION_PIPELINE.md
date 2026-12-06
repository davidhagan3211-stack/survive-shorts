# Channel 2 production split: GPU for generation, free runners for everything else (2026-12-06, PROPOSED)

> **Historical (2026-12-06):** the master creative guide is now `CREATIVE_GUIDE.md` (entertainment-first). This file is kept as a record; where it conflicts, the guide wins.


This needs no new infrastructure: it uses the two RunPod workflows that already exist, each with its spending controls
and its one-time approval file.

| stage | where | tool | measured speed / cost |
|---|---|---|---|
| keyframes (FLUX.2 klein 4B, Kit's master as reference) | **RunPod RTX A5000** (fallback 3090, A4500) | `c2-gpu-bench.yml` + `channel2/gpu/approval.json` (`"first_ok": true`) | 13 s per image with one reference, 16-17 s with two; ~5 min start-up per batch; ~$0.001 per image by balance (run 47532039033) |
| video clips (Wan 2.2 I2V A14B + 4-step LoRA, first and last frame) | **RunPod RTX 3090** (fallback 4090, A5000) | `c2-anim-bench.yml` + `channel2/phaseB/approval.json` | ~290 s per 3-s clip; ~$0.018 per usable second (run 47552421498) |
| automatic QC, assembly (cut, 30 fps, 1080x1920, SFX), contact sheets, Telegram | free GitHub runners | `qc_clips.py`, `assemble.py`, `c2-notify.yml` | minutes, $0 |
| visual review and the final gated cut | here (by eye) + free runner | `review.json` -> `assemble.py --qc --review` | $0 |
| free CPU generation (`c2-artgen.yml`) | free runners | only as a no-cost fallback | ~1-2.5 h per image |

## Rules
- **Both workflows stay off without an approval.** Each paid batch needs the user's approval of its exact figures.
  The approval file is consumed by the run, and every pod is reaped.
- **Keyframes on the GPU take minutes, not hours.** A batch is small (6-20 images, ~$0.01-0.03), so I generate 2
  seeds per frame and pick by eye.
- **Review between stages.** A start frame is approved before its end frame is made, and the end frame before any
  video is spent on it.
- **Kit is not redesigned.** Every keyframe uses `channel2/character/master_ref.png`, and end frames are edits of the
  approved start frame.

## Changes made for this (2026-12-06)
- `c2-gpu-bench.yml`: a `"first_ok": true` approval stops after the first GPU type that runs. Production uses the
  cheapest available card and never benchmarks the others. The hard ceilings ($1, $0.45/h, 30 min, 3 GPU types) are
  unchanged.
- `art_report.py`: for production batches (no CPU reference image), it marks images "for the visual review" and
  makes a labelled `gallery.jpg`, which goes to Telegram.

## Later: a full 30-45 s video, estimated with this split
- **Keyframes:** 14-20 shots x (start + end) x 2 seeds = 56-80 images, one A5000 batch, ~25 min, **~$0.07**.
- **Clips:** 35-50 on a 3090, **~$0.65-0.90**.
- **Total: ~$0.75-1.00 per video**, with everything else free.
