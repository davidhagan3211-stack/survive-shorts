# Calibration of qc_clips.py on run 47552421498 (15 takes, 2026-12-06)

Visual verdict = channel2/phaseB/proof_2026-12-05/review.json. Automatic = qc.json in the same folder.

| take | visual: usable until / verdict | automatic clean_until | agreement |
|---|---|---|---|
| c1 walk t1, t2 | 1.2 s (walk dies) | 3.06 s | motion that dies is visual-only |
| c1 walk t3 | 1.2 s | 2.44 s (novel colours: face change) | partial |
| c2 notice t1 / t2 | 1.5 / 1.6 s (door fades) | 1.69 / 1.69 s (door lost) | yes (±0.2 s) |
| c2 notice t3 | 1.8 s (door gone) | 3.06 s | **missed** (occlusion; visual catch) |
| c3 confused t1-t3 | whole take | whole take | yes |
| c4 grip t1-t3 | REJECT: substitution from 0.75 / 0.5 / 0.4 s | 0.56 / 0.25 / 0.0 s (novel colours) | yes, all 3 caught |
| c5 open t1-t3 | REJECT: glare + face morph from ~1.1 s | 0.81 / 1.31 / 0.31 s (drift, glare) | yes, all 3 caught |

Result: substitution 3/3 caught, morphing and glare 3/3 caught, door loss 2/3, clean close-ups 3/3 passed. Not
caught automatically: motion dying (walking in place), and object loss under occlusion. Those are visual-gate items.
Threshold rule: an automatic FAIL marks the START of the 0.5-s window where the rise begins, so it is strict.
