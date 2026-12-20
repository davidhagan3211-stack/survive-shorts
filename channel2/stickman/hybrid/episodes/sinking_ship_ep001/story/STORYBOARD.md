# Sinking Ship ep001, full episode v2 (owner brief 2026-12-20, opening scored 64/100)

Script: `script_v2.txt` (162 words, revised after an independent review that scored draft 1 at 58/100, narrator pgrhW9hvofgPx5pRzLWM, natural 1.0x, about 58-62 s paced).
Kept from the director pack: the cruise ship, the night storm, the flooded cabin, the red corridor, the tilt, the
sliding suitcases, the crying kid, the huge wave, the rescue lights, the orange lifeboat, the kid alive at the end.
Changed (owner brief: hook, clever decisions, complications): the hero is now active. Two clever decisions use ONE
rule the viewer learns in shot 3 (water pressure and the ship's roll decide when doors open). The key object is the
escape map on the cabin door: set up in shot 6, used in shot 12, punchline in shot 23: it was on every door, the hero was the only one who read it.

Why a viewer stays: 0-2 s glass bursts and water hits the bed (danger before any word); 3-5 s door won't open = clear
stakes; 6-9 s the "crazy" choice (wait) creates a question; every 4-6 s a new problem (tilt, crowd, kid, heavy door,
wave); the ending pays off the map from shot 6.

| # | time | line (caption chunks) | picture | set | camera |
|---|---|---|---|---|---|
| 1 | 0.0 | At three a.m., the ocean breaks through your cabin window. Too small to swim through. | porthole glass shatters inward, a jet of sea hits the bed, hero is thrown awake, arms up | cabin (bed, curtains, suitcase, lamp, framed print) | low, close, shake |
| 2 | 3.0 | The ship is sinking, | exterior: liner listing in a black storm, white water over the bow, lit windows | ship exterior (ship.py, reuse) | broad, slow track |
| 3 | 4.6 | and your door won't open. The sea is pinning it shut. | hero pulls the handle with both hands, feet braced; water pours in under the door from the corridor side | cabin door (opening shot 4, reuse) | over shoulder |
| 4 | 8.2 | So you do something crazy. You wait. | hero lets go, stands still in rising water, determined brows; bubbles, floating pillow | cabin | slow push-in |
| 5 | 10.6 | The water reaches your neck... | water at neck height (cutaway: corridor side of the door, water level equal), curtains floating, lamp sparks then dies | cabin | eye level, water line splits frame |
| 6 | 12.6 | and the pressure evens out. The door opens. You rip the escape map off it. | door drifts open, hero tears the laminated map off the back of the door (CLOSE on map) | cabin door | close insert on map |
| 7 | 16.4 | The lights go red. | corridor emergency red, EXIT sign, water ankle deep, a sofa floating | corridor (new) | wide, deep perspective |
| 8 | 18.0 | The ship tilts. Suitcases slide past you. | whole corridor rolls 15 deg; suitcases slide and hit the wall; hero grabs a handrail | corridor | dutch roll with the ship |
| 9 | 21.0 | Everyone fights for the main stairs. | crowd of stickmen jammed on a wide staircase, arms up, one crew member shouting | stairwell (new) | high angle |
| 10 | 24.0 | Your map shows a crew stairway. | CLOSE on map: finger traces a dashed line to CREW STAIRS; then hero turns away from the crowd | insert + corridor | insert then whip |
| 11 | 28.5 | You hear crying. | hero stops dead in a galley corridor, head turns, sound line | galley corridor (new, pans, hanging ladles swinging) | medium |
| 12 | 30.2 | A kid is trapped below. | through a grate: a small stickman (yellow tee) in a flooding cabin, pounding a door; mum's photo on the wall (sets up shot 21) | lower cabin | top-down through grate |
| 13 | 32.4 | His door is jammed uphill. You can't lift it. | hero pushes, the door rises like a hatch and slams back down | lower corridor | low angle, door looms |
| 14 | 35.0 | So you wait for the ship to roll back... | hero braces, eyes on the ceiling; pendant lamp swings the other way | lower corridor | slow push |
| 15 | 37.8 | and his door swings open. | door swings open by itself; the kid falls into the hero's arms | lower corridor | match on the door |
| 16 | 40.0 | You grab him and run. | narrow steel stairs, water chasing up behind them | crew stairs (new) | low, looking up, they run at camera |
| 17 | 43.2 | A huge wave hits. | open deck, wave towers over the rail and crashes across | deck (ship.py deck + wave sheet) | wide from the bow |
| 18 | 45.0 | You hold on. | hero wraps one arm round a rail, the other round the kid; spray everywhere | deck | close, rain |
| 19 | 47.0 | Rescue lights cut through the rain. | searchlight beams from a rescue ship sweep the deck; hero points | deck | reverse wide |
| 20 | 49.8 | (no words, 1 s) | orange lifeboat drops away from the dark ship | exterior | broad |
| 21 | 51.0 | On the rescue boat, his mum hugs him tight. "How did you know the way?" | blankets, dawn blue light, mum (pink dress) hugging the kid, looks at hero | rescue boat (new, lit) | medium two-shot |
| 22 | 55.0 | You show her the map. | hero unfolds the wet map, small smile | rescue boat | over shoulder on map |
| 23 | 57.0 | It was on every door. You were the only one who read it. | quick flash of every cabin door with the same map; mum laughs through tears; kid takes the hero's hand | rescue boat | close, beat, end |

Fiction label "FICTIONAL STORY" once, 0-2.6 s. Captions 1-3 words, Montserrat 900, key words yellow (kept).

## Audio
One narrator take; pace.py beats after "You wait.", "roll back...", "the map.", "every door.". Licensed CC0/CC BY only, verified
per file (audio.py): glass shatter + water jet (shot 1), storm sea (2, 17-20), door rattle (3), underwater room tone
(4-6), alarm whoop low under 7-10, metal groan on each tilt (8, 14), suitcase slides (8), crowd (9), crying (11-12),
door slam (13), wave crash (17), helicopter/ship horn (19), calm sea + gulls (21-23). Music: one licensed tense
underscore 0-47 s that drops out at the wave, then one warm piece 49 s-end. No footsteps.

## Render plan (render-time investigation, run 50659414605)
Measured: 218 frames at 1080x1920, Cycles CPU, 80 samples took 50 runner jobs, 16-53 min each (about 1,250
runner-minutes, 2 h 18 min wall on 12 runners). Per frame: shot 2 about 7.5 min, shots 1/4 about 5 min, shot 3
about 7 min (volume water). Causes: (1) max_bounces 10 + transmission 10 + transparent 16 in opening.py; (2) volume
absorption water in shots 3/4; (3) no persistent data, so every frame rebuilds the scene BVH; (4) 24 unique
frames a second for stickman cards that animate on twos; (5) 2-vCPU free runners.
Fixes for the episode (no new technology): bounces 4/2/4/8, adaptive sampling threshold 0.03, 48 samples + OIDN,
persistent data, water as surface shader not volume where the camera is above it, animate on twos (12 unique
frames/s, each held 2 frames) and static shots as one frame + a 2D push. Target about 1 min/frame and 720 frames,
so about 12 runner-hours: about 50 min wall on 15 runners. Only defective shots are re-rendered (per-shot chunks).
