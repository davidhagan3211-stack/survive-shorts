# Automatic clip QC

| take | length | clean until | automatic FAILs (from s) | flags |
|---|---|---|---|---|
| c1_walk_t1 | 3.06 s | **3.06 s** | none |  |
| c1_walk_t2 | 3.06 s | **3.06 s** | none |  |
| c1_walk_t3 | 3.06 s | **2.44 s** | novel colours (character substitution / clothing change) @2.44 |  |
| c2_notice_t1 | 3.06 s | **1.69 s** | track lost: door (object disappears) @1.69 |  |
| c2_notice_t2 | 3.06 s | **1.69 s** | track lost: door (object disappears) @1.69 |  |
| c2_notice_t3 | 3.06 s | **3.06 s** | none |  |
| c3_confused_t1 | 3.06 s | **3.06 s** | none |  |
| c3_confused_t2 | 3.06 s | **3.06 s** | none |  |
| c3_confused_t3 | 3.06 s | **3.06 s** | none |  |
| c4_grip_t1 | 3.06 s | **0.56 s** | novel colours (character substitution / clothing change) @0.56 |  |
| c4_grip_t2 | 3.06 s | **0.25 s** | novel colours (character substitution / clothing change) @0.25; drift (morphing / set change) @0.38 |  |
| c4_grip_t3 | 3.06 s | **0.0 s** | novel colours (character substitution / clothing change) @0.0; drift (morphing / set change) @0.44; face_intrusion (a face appears in a no-face insert) @1.5 |  |
| c5_open_t1 | 3.06 s | **0.81 s** | drift (morphing / set change) @0.81; glare (light floods the frame / hides the subject) @1.31 |  |
| c5_open_t2 | 3.06 s | **1.31 s** | glare (light floods the frame / hides the subject) @1.31; drift (morphing / set change) @1.44 |  |
| c5_open_t3 | 3.06 s | **0.31 s** | drift (morphing / set change) @0.31; glare (light floods the frame / hides the subject) @1.12 |  |

Thresholds: {"novel_slope": 1.5, "novel_abs": 4.0, "drift_abs": 0.45, "drift_slope": 0.15, "track_rel": 0.8, "glare_rise": 4.0, "clip_abs": 0.08, "flicker": 4.0, "boil_rel": 2.6, "camera": 6.0, "face_run": 3, "track_run": 4, "win": 8}
