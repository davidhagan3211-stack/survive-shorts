# Channel 2: GPU artwork generation - diagnosis, costs, benchmark (2026-12-05)

Status: **DONE (2026-12-05, run 47532039033): $0.014 spent of the $1 approved.** The RTX 4090 and 3090 were
unavailable (no pod, $0); the RTX A5000 made 16/16 usable images at 13 s each. Measured results and choice:
`channel2/gpu/results_2026-12-05/README.md`. The estimates below were the plan; the README has the measurements.

## 1. Why the character sheet took ~4 hours (run 47505266628, all 16 images finished, exit 0)

| cause | evidence (job logs) | effect |
|---|---|---|
| **Queueing**: the workflow ran at most 12 jobs at once (`max-parallel: 12`) for 16 jobs | 12 jobs started 09:38; the 4 poses started only when slots freed, 10:57-11:04 | the poses waited **79-86 min** before starting |
| **Two reference images per pose** (master + mannequin guide, each 832x1248 = ~4,000 extra image tokens) | sampling **2,050 s per step** for p_run vs 750-1,500 s per step for one-reference jobs | the pose jobs took **88-152 min** each, against 59-101 min for the others |
| **CPU-only generation** on 4-core free runners, which also vary in speed | v_side 3,066 s sampling vs portrait ~5,700 s for similar work | every image takes about an hour |

It was **not** stalled, out of memory or waiting on a crash: each job's 4 steps took near-identical times (steady
compute), every job exited 0, nothing was killed, and memory was 13 GB free + 18 GB swap at the start. The CPU route
is simply about 200x slower than a GPU for this model. Free improvements (not enough for regular production): raise
`max-parallel` to 16-20, and send pose guides at a quarter of the area.

## 2. FLUX.2 klein 4B on GPUs (same engine and weights as the approved sheet)

The GPU pod runs the official stable-diffusion.cpp CUDA image (pinned digest), so the model, prompts, seeds and
references stay exactly those of Kit's approved sheet. VRAM: diffusion model ~7.8 GB + Qwen3-4B text encoder ~8 GB +
VAE: **~16 GB, fits every 24 GB card without offloading**. The 20 GB cards (A4500) are borderline, and 16 GB cards
would need CPU offload (slower).

Published speed: BFL quotes ~1.2 s per 1024² image on an RTX 5090; the community reports ~1 s on a 4090 (PyTorch, no
reference image). Our jobs are slower per image: sd.cpp is less optimised than PyTorch, a reference image roughly
doubles the work, and sd-cli reloads the 16 GB of models for every image. **Estimated** per image (832x1248, one
reference, 4 steps, including the model reload), to be replaced by the benchmark's measurements:

| GPU (Community Cloud) | VRAM | ~$/h (quoted) | ~s/image | notes |
|---|---|---|---|---|
| RTX A5000 | 24 GB | 0.16 | ~28 | cheapest 24 GB card; ~80 % of a 3090 |
| RTX 3090 | 24 GB | 0.22 | ~24 | |
| RTX 4090 | 24 GB | 0.34 | ~16 | availability failed in December's render benchmark |
| RTX 5090 | 32 GB | 0.69 | ~11 | fastest, but twice the price of a 4090 |
| L4 | 24 GB | ~0.39 (Secure; Community unclear) | ~40 | low memory bandwidth: poor value |
| A40 / RTX A6000 | 48 GB | ~0.40-0.49 | ~22 | not needed for a 16 GB model |
| RTX A4500 | 20 GB | ~0.19 | ~30 | borderline memory with references |

Start-up overhead for each batch, about **7 min**: pod start + 2 GB image pull (~2-4 min), apt (~0.5 min) and the
16 GB model download (~2-5 min). There is no network volume (that would be paid storage).

## 3. Estimated cost of a batch, including start-up and model loading

Cost = $/h x (7 min overhead + N x s/image). Container disk (40 GB, deleted with the pod) adds well under $0.01.

| GPU | 20 images | 50 images | 100 images |
|---|---|---|---|
| RTX A5000 ($0.16/h, ~28 s) | **$0.04** (16 min) | **$0.08** (30 min) | **$0.14** (54 min) |
| RTX 3090 ($0.22/h, ~24 s) | **$0.06** (15 min) | **$0.10** (27 min) | **$0.17** (47 min) |
| RTX 4090 ($0.34/h, ~16 s) | **$0.07** (12 min) | **$0.12** (20 min) | **$0.19** (34 min) |
| RTX 5090 ($0.69/h, ~11 s) | $0.12 (11 min) | $0.19 (16 min) | $0.29 (25 min) |
| L4 (~$0.39/h, ~40 s) | $0.13 (20 min) | $0.26 (40 min) | $0.48 (74 min) |

A 16-image character sheet would take **~10-15 min for ~$0.05-0.08**, against ~4 hours on free CPU runners. Keeping
the models resident (sd-server instead of one sd-cli call per image) would save another ~8 s per image. The
benchmark measures that model-load share, to decide whether it is worth it.

## 4. Proposed controlled benchmark (max $1, awaiting approval)

- **What:** the same 16 jobs as Kit's sheet (`channel2/artgen/master_stage2.json`: same prompts, seeds and
  references), run on **RTX 4090, then RTX 3090, then RTX A5000**: one pod at a time, each terminated before the next.
  A GPU type that is unavailable or above the price cap is skipped (no charge).
- **Measured:** start-up, model download, per image (sampling, VAE decode, model load), $/image, and real cost from
  the balance before and after. `art_report.py` writes report.md with the 20/50/100-image costs, plus compare.jpg
  (approved CPU image next to each GPU's image of the same job, to confirm Kit looks the same).
- **Expected cost:** ~14-16 min per GPU: 4090 ~$0.08 + 3090 ~$0.06 + A5000 ~$0.04 = **~$0.18**.
- **Hard limits:** price cap **$0.45/h** per pod, **30 min** per pod, 3 pods. Worst case 3 x 0.45 x 0.5 =
  **$0.68 <= $1.00**. It also stops before the next pod if the real spend so far plus that pod's worst case would
  exceed $1.
- **Safeguards** (existing `studio/ci/runpod_bench.py` controls, reused):
  - prepaid balance only, with a balance ceiling;
  - the live catalogue price is checked before creation, and the created pod's own price is re-checked;
  - one pod at a time, with a deadline per pod;
  - termination in `finally`, verified by listing pods;
  - a reaper step that always runs (`if: always()`), plus an in-pod self-delete watchdog at 35 min;
  - container disk only, no volumes;
  - our API key never enters the pod.

  Telegram report with the 🗝️ CHANNEL 2 prefix.
- **Free check passed** (run 47527235821, $0): the pinned CUDA image (1.9 GB download, CUDA 12.6) pulls, its sd-cli
  starts, and it has every option our jobs use (`--diffusion-model`, `--llm`, `-r`, `--cfg-scale`, `--steps`, ...).
- **To run (after approval):**
  1. Set `RUNPOD_ENABLED=true`.
  2. Run `gh workflow run c2-gpu-bench.yml -f mode=bench -f approved_usd=1.00`.
  3. Set `RUNPOD_ENABLED=false` afterwards.

Files: `channel2/gpu/runpod_art.py` (controller), `channel2/gpu/art_pod.sh` (runs in the pod),
`channel2/gpu/art_report.py`, `.github/workflows/c2-gpu-bench.yml`. `gen_job.py` gained `C2_DEVICE=gpu` (no CPU
offload, no VAE tiling); the CPU behaviour is unchanged.

Sources: bfl.ai/models/flux-2-klein (official speed/VRAM), huggingface.co/CrisLenta/flux-klein-4b-30fps-optimizer
(4090 ~1 img/s), runpod.io/gpu-models/rtx-a5000 and runpod.io pricing pages, dev.to RunPod price comparison (May
2026). Prices are quoted; the preflight reads the live price before anything is created.
