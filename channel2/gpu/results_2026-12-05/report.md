# Channel-2 GPU artwork benchmark (FLUX.2 klein 4B, stable-diffusion.cpp CUDA)

Approved $1.0; spent by balance: $0.014 (before $25.0, after $24.986272237).

| GPU | $/h | result | start-up to running | first image (sd-cli only) | per image (median) | sampling | VAE decode | model load | usable / made (consistency vs CPU sheet) | real cost of this GPU run | real $ per usable image | 20 images | 50 images | 100 images |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| NVIDIA GeForce RTX 3090 | 0 | not created: RunPod API POST /pods: HTTP 400 {"detail":"There are no longer any instances available with the requested specifications. Please refresh and try again.","status":400,"title":"Bad Request"}
 | None | - | - | - | - | - | 0 / 0 | $0 | - | - | - | - |
| NVIDIA GeForce RTX 4090 | 0 | not created: RunPod API POST /pods: HTTP 400 {"detail":"There are no longer any instances available with the requested specifications. Please refresh and try again.","status":400,"title":"Bad Request"}
 | None | - | - | - | - | - | 0 / 0 | $0 | - | - | - | - |
| NVIDIA RTX A5000 | 0.16 | ok | 17 s | 13 s | 13.0 s | 8.1 s | 0.8 s | 5.8 s | 16 / 16 (PSNR median 21.1 dB) | $0.014 | $0.0009 | $0.025 (9 min) | $0.043 (16 min) | $0.074 (28 min) |

**Best GPU by real cost per usable image: NVIDIA RTX A5000 ($0.0009 per usable image, start-up included).** Ranking: NVIDIA RTX A5000 $0.0009

Batch cost = $/h x (fixed overhead + N x mean per-image time); fixed overhead = billed pod lifetime minus image work (start-up, packages, model download, polling, termination). Per-image time includes reloading the models for every image (sd-cli); a resident server (sd-server) would remove most of 'model load'.
Reference: the free CPU runners took 3,521-9,130 s per image (run 47505266628).
