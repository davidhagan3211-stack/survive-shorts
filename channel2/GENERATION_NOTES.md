# Channel 2 generation notes: what works, what doesn't (from Phase B and Phase B v2, 2026-12-05/06)

> Since 2026-12-06 (`CREATIVE_GUIDE.md` section 7): stills, pose swaps and composited moves are the default; Wan clips only where real motion changes the experience. These notes still apply to the clips and keyframes we do make.

## Best settings so far
- **Keyframes:** FLUX.2 klein 4B on an RTX A5000 (`c2-gpu-bench.yml`, `first_ok`), 720x1280. References: Kit's
  master and the scene's start frame. 2 seeds, picked by eye. ~16 s per image with 2-3 references, ~$0.002 per image.
  End frames are edits of the approved start frame ("keep exact framing" stated explicitly).
- **Clips:** Wan 2.2 I2V A14B Q8 + lightx2v 4-step LoRA, 2+2 steps, 49 frames at 16 fps, 720x1280, flow_shift 5,
  RTX 3090 ($0.22/h). Measured: ~290-360 s per clip after a ~10-min first-clip download, $0.026 per clip.
  3+3 steps cost +40 % time and were not visibly better.
- **Assembly:** cut, `minterpolate` to 30 fps, lanczos to 1080x1920, synthesised SFX.

## What the model does well
- Close-up facial acting from a start frame alone: blinks, glances, brows, surprise -> suspicion -> wonder (all of
  the s and x takes are usable end to end).
- Walking **without** an end frame: real forward progress, clean alternating legs, planted boots (w_t3).
- Short hand-to-object contacts **with** an end frame showing the contact (reach -> grip).

## Limitations found (design stories around them)
1. **Big state changes from a start frame alone drift.** Asked to open a door, Wan turned Kit to face the camera,
   removed his satchel, changed his jacket and left the door shut (4/4 takes). Rule: any change of state (door
   opens, object picked up or dropped, an object appears or disappears) gets a first AND last frame.
2. **An end frame too far from the start makes the character walk in place** (w_t1, w_t2): the model meets the end
   pose without covering the distance. Use start-only for travel, and cut on the motion.
3. **Keyframe pop:** the first 2-3 frames jump in grade and pose. Trim 3 frames from every take.
4. **The image model cannot open a door** in an edit (6/6 attempts kept it closed); it can show a door ajar with light.
   Write shots so that a large opening is shown from the other side or after a cut.
5. **Hand-only inserts grow a different person** if the prompt describes a face (Phase B c4). Prompts for inserts
   describe only what is in frame.
6. **Bright light floods hide the face** (Phase B c5). Keep reveal light soft and directional.
7. **The image model's lettering is unreliable:** text (titles, dates) is composited in the edit.
8. **A short pod deadline wastes money if the download is slow:** a 45-min 4090 pod finished no clip ($0.24).
   Clip pods get >= 60 min, and batches are large enough to amortise the ~10-15-min model download.

## Automatic QC (`channel2/qc/qc_clips.py`): the "red final frame at 3 s" finding
Many clean takes showed their last tile (3.00 s) in red. **It was a display bug, not a defect and not a strict
threshold:** a clean 49-frame take has clean_until = round(49/16, 2) = 3.06 s, and the sheet computed the red
border from int(3.06 x 16) = int(48.96) = 48, painting frame 48 red. No take had a real FAIL at 3.0 s (checked on
all 31 takes). Fixed by rounding (2026-12-06); the gate in `assemble.py` was never affected.
The opposite matters more: o_t1 and o_steps33 **pass** the automatic QC end to end, yet they fail by eye (gradual
identity drift stays under the colour-drift threshold). So the thresholds are not too strict, and they stay as they
are; the frame-by-frame visual review remains mandatory for every take.
