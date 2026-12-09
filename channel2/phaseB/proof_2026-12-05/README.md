# Phase B proof: results (run 47552421498, 2026-12-05)

**Spent $0.31 of the $3.75 approved** (by balance: $24.977 -> $24.666). The RTX A5000 had no instance (not created,
$0). The **RTX 3090** ran at $0.22/h for 82.9 min (16 s to RUNNING; 37 s to the first log; 251 GB host RAM). All
15 clips (5 shots x 3 takes) finished. The pod was terminated and verified, the reaper found nothing, and the approval
was consumed.

- Per clip (720x1280, 49 frames = 3 s at 16 fps, 4 steps): **~290 s total**: sampling 2 x ~106 s (high-noise then low-noise expert, 2 steps each), VAE decode ~56 s, VAE
  encode ~15 s, model load a few seconds (mmap; corrected 2026-12-06: model reloading is NOT the main cost). First clip 601 s incl. the ~38 GB download. **~$0.018 per clip.**
  GPU utilisation: mean 87 %.
- Quality by shot (sheets `*_takes.jpg`, one row per take, a frame every 0.375 s):

| shot | result |
|---|---|
| c1 walk | good: Kit holds, natural walk, leaves blow |
| c2 notice | good for ~1.5 s, then the door fades out of the background |
| c3 confused | very good: clear acting (glance -> frown -> questioning), identity stable |
| c4 grip | the start frame shows only an arm, and Wan **invents a different person** (red/brown hair) after ~0.7 s: only the grip is usable |
| c5 open | strong reaction, but Kit's face/body morph in the light flood after ~1.8 s |

- Cut (`cut.json`): the clean parts only, 8.6 s -> `phaseB_proof.mp4` (1080x1920, 30 fps, SFX), `film_sheet.jpg`.
- Lessons: every start frame must show Kit's face/body (no hand-only inserts: make inserts by cropping a wider
  clip); keep big light effects away from the face, or end the shot before the flood; 2-s clips are enough for most
  shots.
- The workflow's assembly failed (apt-get without update, exit 100); fixed. This film was assembled from the run's
  clips for free.

**Superseded by the 2026-12-06 review** (`review.json`, `qc/`, `channel2/qc/REVIEW_GUIDE.md`): under the new rejection
rules all c4 and c5 takes are rejected outright, and c1 is usable only to 1.2 s (the walk dies).
