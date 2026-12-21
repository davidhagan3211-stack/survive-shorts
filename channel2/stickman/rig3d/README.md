# rig3d: the Stick Happens character animation system (v1 + v2, 2026-12-21)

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

## v2 (owner review of v1: 65/100, "not the final production standard")

What the owner asked for, and what changed in `rig.py` (v1 benchmarks still run; the API only grew):

| owner's point | v2 |
|---|---|
| foot placement, floating, bouncing | **Pelvis reach:** every frame the hips sink until each planted or pinned foot is reachable, then the height is smoothed. The v1 floating came from a sprint stride that left the feet 1 m behind the hips, so the leg couldn't reach. **Stance timing:** each foot's ground contact now covers about one leg length, centred under the hips; the rest is swing or flight. The bob is smaller and lowest just after contact. |
| walk / run / sprint cycles | The stride grows with speed (1.1 to 1.8 leg lengths, a quick cartoon cadence). The swing share follows the stance rule. Running adds heel kick, knee drive, toe-off and heel strike. Arms pump with the elbows bent and driving back. |
| anticipation, momentum, follow-through, exaggeration | **Momentum lean:** the body leans into acceleration and back on a skid stop. **Head spring:** a damped spring on head pitch and roll. **Squash and stretch:** automatic landing squash from the hips' vertical acceleration, plus authored `squash()`. **Head pop:** `pop()`, also automatic on big expressions. **Strain tremble:** `shake()`. **Anticipation:** hips keys (crouch before the jump, lean before the pull). |
| hand contact | The mitten's **centre** lands on the target; v1 aimed the wrist, so hands sank into doors. With a `normal`, the palm lies flat on the surface (door, rail, floor). |
| weighted interactions | Feet can be pinned with `foot()`: a slip, a foot braced on the wall, sitting on the floor, a tucked jump. Roots can leave the floor (`path` z): jumps, standing on a bed, being held up. `calm` windows turn momentum off for carried characters. |
| expressions | Five new faces in the same drawing style: determined, effort (squeezed eyes, clenched teeth, sweat), terrified, joy, dizzy. |
| overlap, cropping | The clearance check now covers bed, floor, walls, door, frame and the other character. A new **crop check** projects heads and feet into the camera every third frame and lists anything off-screen. |
| head size | `Char(..., head_scale=)`. The benchmark renders A = 1.00 and B = 0.87, plus a side-by-side. |
| motion blur | Shutter 0.45 -> 0.2, and it opens **at** the frame: v1 blended the previous shot into the first frame of every cut (a visible ghost). |
| turning | Turning on the spot makes the feet step round, so the legs don't twist. `spin()` adds a full turn. |
| slow motion | `solve(..., times=)` takes story time per frame, so the gait, blur and expressions stay correct in slow motion. |

**bench2.py (15 s, 360 frames):**

1. Cutaway: the cabin is flooding, a terrified child stands on the bed.
2. Sprint down the ship corridor under red alarm beacons.
3. Slips on a burst-pipe puddle, in slow motion: legs fly, arms windmill, clear refracting drops and ripple rings.
4. Grabs the rail, scrambles, wipes his brow, sprints on and skids to a stop.
5. The jammed door: two yanks, then a foot braced on the wall and a heave. The door gives and slams the wall; he
   lands on his backside, dizzy, and springs up.
6. One take in the cabin: she sees him, he opens his arms, she crouches and jumps, he catches her with a weight
   dip, joy.
7. Sets her down, takes her hand, out of the door. They leap the next puddle together and stop at the end, relieved
   and joyful.

**Environment:** gold-diamond carpet runner, striped wallpaper, wainscot, ceiling beams, sconces, pulsing alarms,
lightning in the porthole, a clear flood with floating things, an end wall (no black void).

**Still not built (honest):** swimming, climbing, ladders, carrying objects, lip sync. Faces switch, they don't morph.
The big heads still limit staging: hugs are cheek to cheek and bodies sit 0.6 m apart. Render cost is unchanged at
about 3-4 min per native frame.
