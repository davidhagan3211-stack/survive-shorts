# Channel 2: clip QC and rejection rules (user, 2026-12-06, permanent)

Every generated take passes **two gates** before it can enter a film; `channel2/phaseB/assemble.py` refuses any
final cut that breaks either. Numbers never replace eyes.

## Gate 1: automatic (`channel2/qc/qc_clips.py`, free, runs after every paid run)
Writes `qc.json` (per take: `clean_until`, the time of the first automatic FAIL) and a contact sheet per take
(green border = passes, red = rejected). Catches:
- **character substitution / clothing change**: new colours enter the frame (novel-colour rise);
- **morphing / set change**: fast change in the frame's colour signature;
- **object disappearance**: tracked objects (`"qc": {"track": ...}` in shots.json) lost for 4+ frames;
- **overexposed lighting**: the bright area grows over 4 % of the frame, or more than 8 % is near-white;
- **flicker**: brightness jumps;
- **background instability / boiling**: motion the optical flow cannot explain;
- **faces in no-face inserts** (`"no_face": true`): a weak extra signal, because Haar misses illustrated profiles;
- **camera movement over 6 px/frame**: flagged for the visual gate.

Known limits (calibration.md):
- an object that is occluded and then disappears can pass (c2 take 3);
- slow natural colour drift is allowed.

## Gate 2: visual review (`review.json`, written after looking at EVERY take)
Look at the contact sheet (a frame every 0.375 s), then the full-size frames of every moment that matters: feet,
hands, the face, the key object. Record per take: `verdict` (approved/rejected), `segment` [start, end] s, notes.

**Reject the WHOLE take** (the model lost the character, so nothing in the take is trusted):
- character substitution: any other person or extra anatomy;
- major facial morphing (face shape, eyes, mouth no longer Kit's);
- clothing change (jacket, hoodie, satchel, boots, compass);
- anatomical distortion: extra or missing fingers or limbs, impossible joints;
- incorrect physical interaction: a hand passes through an object, a door moves without being pushed or pulled,
  the door does not turn on its hinges.

**Cut the take before the fault** (the part before it stays usable):
- object disappearance (door, handle, satchel);
- background instability, excessive flicker;
- overexposed light that hides the face;
- sliding or floating feet;
- motion that dies: walking in place, a frozen pose.

**Also check:**
- the camera does not hide poor animation (fast moves, blur, whip pans);
- every narrated action is visible;
- continuity with the next and previous shot: door appearance, handle side, Kit's facing direction, light direction.

**Acceptance for movement:**
- a walk shows alternating planted feet, arm swing opposite the legs, weight shift, real forward progression,
  and hair, jacket and satchel moving;
- an interaction shows reach, then contact, then force, then the object responding.
