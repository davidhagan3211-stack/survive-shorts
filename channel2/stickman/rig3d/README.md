# rig3d: the Stick Happens character animation system (v1, 2026-12-21)

The owner's review of Sinking Ship ep001 v3 (2026-12-21): the environments improve, but the character animation is
"significantly below the standard". This is the investigation and the fix.

## Why the old characters failed (the hybrid "cards" method)

| symptom the owner saw | root cause in the old system |
|---|---|
| floating, sliding feet | characters were 2D flipbooks (`cards.mjs`) of a few keyframed poses, slid across the set separately; the feet never knew where the floor was |
| no real joints, stiff acting | poses were angle presets eased between 3-6 keys per shot; no walk/run cycles, no IK, no weight shift |
| clipping through doors, furniture, each other | a card is a flat plane facing the camera: it has no body to collide and can't reach around a door or another character |
| wrong scale / perspective / shadows | a billboard never turns with perspective; shadows were faked or missing; light was a tint (`lit`) |
| narrated actions not performed | a card can only show a pose, not touch an object; "you grab the handle" was a pose next to a handle |
| not native 1080 x 1920 | episodes rendered at res 0.5, on twos, to keep CI time down |

## Options considered

1. **Polish the 2D cards** (more keys, more poses): cheapest, but sliding, clipping and the missing contact are built
   into the method. Rejected.
2. **Rigged 2.5D cut-outs** (2D limb pieces on a 2D bone rig, still on a plane): real joints and IK, but still flat.
   It breaks at any camera angle that isn't side-on, and still can't wrap an arm around a 3D door or a person. Rejected for 3D sets.
3. **Thin 3D characters** (chosen): the same character as geometry in the 3D set. A white sphere head with the
   approved face drawing, thin black tube limbs, a coloured bean torso with an outline, mitten hands and oval shoes.
   Real perspective, light, shadows and contact. The look stays "simple stickman"; only the method changes.

## What rig.py does

- **Skeleton:** root -> hips -> spine -> neck -> head; shoulders -> elbows -> wrists; hips -> knees -> ankles. The
  proportions are exactly stickfig.js (T 0.25H, upper arm 0.15H, forearm 0.14H, thigh/shin 0.2H, head 0.15 x base H x hr).
- **Two-bone IK with pole vectors** on every limb, every frame. Knees bend forward and elbows back by default; poles
  are overridable (elbows out for a hug).
- **Gait planner:** a step every time the travelled distance crosses a speed-dependent step length. Each foot is
  planted where it lands and stays there until it lifts (no sliding). Swing arcs are higher when running, and a
  settle step brings the feet together when the body stops. It handles walking, running and stepping backward.
- **Body dynamics:** run lean, landing bob, breathing when idle, keyed crouch/lean (pushing, the barge, the hug).
  Arm swing runs opposite the legs.
- **Hands on things:** `hand(side, t0, t1, fn)` pins a hand to any moving world point, with eased blend-in and
  blend-out. Examples: a door handle that turns with the door, the door surface, the other character's back, a
  shared hand-hold point.
- **Head:** look-at targets with clamped turn and tilt, plus a nod in the run.
- **Expressions:** the approved `face()` drawing (stickfig.js, unchanged) rendered per expression (`faces.mjs`)
  and projected onto the front of the 3D head. Expressions switch on keys, with automatic blinks.
- **Outline:** an inverted hull gives the drawn black outline on the head and torso.
- **Clearance check:** `bench.py --check 1` measures every character capsule against the door leaf, door frame,
  walls and the other character, every second frame, and prints the worst cases.

## Benchmark (bench.py, 13 s, native 1080 x 1920, 24 fps, every frame rendered)

1. The hero runs toward the camera and stops at a jammed cabin door.
2. Two hands on the door: two shoves, then a shoulder barge. The door flies open.
3. The crying kid reacts: sad, then scared at the bang, then surprised, then relieved, with a hand up.
4. She runs to him. He crouches. A side hug: his arm round her back, her hand on his arm, heads cheek to cheek.
5. He takes her hand and leads her out; they run hand in hand toward the camera.

There are five camera set-ups with cuts and moves. Motion blur is on.

**Clearance:** the worst case left is 1-3 cm of limb overlap for a few frames as the hug arms close.

## Known limits (v1, honest)

- **Not yet built:** swimming, jumping, falling, climbing, ladders, sitting into furniture, carrying objects. The
  gait, IK and hand-pin parts are the base for them; each needs its own planner (for example, a ballistic root plus
  a landing crouch for jumps, and a stroke cycle plus a water-line bob for swimming).
- **Water:** the confetti look came from droplet spheres. The plan is real surfaces: an animated displaced water
  sheet for floods, the Ocean modifier with foam for the sea, and thin mesh splash sheets instead of balls.
- **Faces:** expressions switch, they don't morph. Mouths are drawn per expression; there is no lip sync.
- **Render cost:** about 3-4 min per native frame on a free 4-vCPU runner (Cycles, 24-32 spp). A 61 s episode at
  24 fps would be about 90 runner-hours, roughly 6 h of wall time at 14 runners, at $0. Options to cut it: Eevee
  (GPU-style raster on CPU via Mesa), fewer samples with denoising, or rendering on twos for calm shots.
- **Big heads:** big heads limit how close two characters can be. A hug must be cheek to cheek and side by side,
  and the cameras must avoid the doorway jambs. These are staging rules, now enforced by the clearance check.
