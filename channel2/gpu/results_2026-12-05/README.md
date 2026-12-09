# GPU artwork benchmark, 2026-12-05 (run 47532039033): results

Approved: $1.00 (user, 2026-12-05). **Spent: $0.014** (RunPod balance $25.00 -> $24.986, all billable resources
included). Paid deployment then switched itself off (the approval file was consumed; the reaper found 0 pods).

| GPU | outcome | cost |
|---|---|---|
| RTX 4090 | RunPod: "no instances available": no pod created, tried once, skipped | $0 |
| RTX 3090 | same: no pod created, tried once, skipped | $0 |
| **RTX A5000** ($0.16/h Community) | 16/16 images, pod lived 8.6 min | $0.014 |

## RTX A5000, measured
- Start-up: pod RUNNING after **17 s**; packages + model download (~16 GB) **~3 min**. Fixed overhead per batch
  (billed pod lifetime minus image work, incl. polling and termination): **~5 min**.
- Per image (832x1248 / 1024x1024, Kit's master as reference, 4 steps): **13 s** (sampling 8 s, VAE decode 0.8 s,
  model reload 5.8 s); pose images with two references **16-17 s**. GPU memory peak **14.5 GB** of 24 GB.
- vs free CPU runners: 3,521-9,130 s per image, i.e. **~300-600x faster**; the whole 16-image sheet took 3.5 min of
  generation instead of ~4 h.
- **Visual consistency: 16/16 usable.** Every GPU image shows the same Kit (hair and cowlick, face, outfit, colours,
  proportions, pose) as the approved CPU sheet (`cpu_vs_gpu_all16.jpg`: top CPU, bottom GPU, same seeds and
  references). Small detail differences only (e.g. a softer smile on happiness, a slightly different hand). PSNR vs
  the CPU image: 34.7 dB (front) down to 16.5 dB (expressions): numeric differences, not drift.
- **Real cost per usable image: $0.0009** (balance) / $0.0014 (list price x lifetime).

## Cost of a batch on the RTX A5000 (list price, conservative: ~5 min overhead + 13.5 s per image)
| 20 images | 50 images | 100 images |
|---|---|---|
| **$0.025** (9 min) | **$0.043** (16 min) | **$0.074** (28 min) |
The balance charged ~40 % less than the list-price estimate ($0.014 vs $0.023).

## Choice
**RTX A5000** is the production GPU for artwork: the best (and only measured) real cost per usable image, 16/16
usable, 24 GB with 9.5 GB to spare, and available when the 4090 and 3090 were not. The job should keep a fallback list
(A5000 -> 3090 -> 4090 -> A4500/RTX 4000 Ada) because availability changes by the minute. Possible next saving: a
resident sd-server would remove the 5.8 s model reload per image (~40 % of per-image time).

Note: the Telegram report sent by the run itself understated batch costs (it left out the ~3 min model download);
corrected here and in `art_report.py`.
