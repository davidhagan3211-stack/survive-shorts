# Episode 001: automatic QC flags vs. the visual review (run 47695823348, take 1 of d1-d13)

Rule (user, 2026-12-06): a red QC frame is a question, not a verdict. Each flag below was checked by eye on every
6th frame (plus the first 10 frames where a flag sits at the start). Categories: IDENTITY drift, ANATOMY defect,
PHYSICS (wrong interaction), LIGHT (intended lighting change), MOVE (intended character movement), FACE (intended
expression), OBJECT (expected object movement), POP (keyframe pop in the first 2-3 frames, removed by the standard trim).

| take | automatic flag (from s) | what it really is | verdict |
|---|---|---|---|
| d1_t1 | none | step, stop, look up | **use** |
| d2_t1 | none | too static: never looks behind the door (a story problem the QC cannot see) | retake (run 2) |
| d3_t1 | boil 2.38 | OBJECT/MOVE: the hand snaps away from the door fast | **use** (0.19-2.9 s) |
| d4_t1 | novel colours 0.44, drift 0.44, glare 1.12 | LIGHT + OBJECT: the door swings open, warm glow then cold grey light pours out: the story event itself | **use**; the white flash peak is brief, Kit stays readable |
| d5_t1 | novel colours 0.81, drift 1.19 | MOVE: Kit spins from back view to front in ~6 frames; reads as exaggerated (user note) | alternative takes t2/t3 in run 2; t1 only as fallback |
| d6_t1 | none | boot, dust puff, footprint stays | **use** |
| d7_t1 | none | finger stripe, hands up in confusion | **use** |
| d8_t1 | novel colours 0.88 | OBJECT: dust wiped off = new colours (intended). Real defect, not flagged: the sleeve fades to skin after ~1.9 s | **use 0.19-1.9 s**; t2 in run 2 |
| d9_t1 | boil 0.12 | POP (first frames), then lifts the photo and blows the dust off | **use** (trim) |
| d10_t1 | drift 0.0 | POP: the photo and the right hand jump in frames 0-2, steady afterwards | **use** (trim) |
| d10b_t1 | boil 1.31 | MOVE/OBJECT: the hand lifts the compass, the cord moves | **use** |
| d11_t1 | none | frozen head turn | **use** |
| d12_t1 | none | first second good (the frame drops, lands, cracks); then Kit walks out through the forest door, which contradicts d13. A PHYSICS/story error the QC passes | first 1.2 s usable; t2 in run 2 |
| d13_t1 | novel 0.5, drift 0.56, boil 0.62, flicker 1.06 | LIGHT + OBJECT: the forest door and its sunlight vanish = the story's key event; Kit runs and slams the wall | **use**: unmistakable |

None of the flags in run 1 is identity drift or an anatomy defect. The flags on d4, d8 and d13 are the intended
events (light, a door opening, a door vanishing, dust wiped away). The three real problems (d2 static, d12 walking
out, the d8 sleeve) were not flagged at all. Thresholds stay as they are: the QC is a pointer for the review, never
the gate for story clips with intended changes.
