# YOU FOUND A DOOR THAT SHOULDN'T EXIST: pre-production (2026-12-06, FOR APPROVAL; nothing paid has started)

Files: `SCRIPT.md` (narration), `storyboard.json` (15 shots: timing, camera, mute-readable visual, action
anticipation -> action -> reaction, environment, sound, keyframes, takes), `studio/voice_audition/c2_door.json`.

## Story in 15 shots (~34.6 s)
| shot | time | narration | what we see (sound off) |
|---|---|---|---|
| d1 | 0.0 | There's a door in the middle of the forest. | lone arched door between two trees; Kit walks in, stops dead (frame 0 = thumbnail + title) |
| d2 | 2.4 | No walls. No house. Just... a door. | from behind the door: Kit leans round it; behind it, only forest |
| d3 | 4.6 | And the wood is warm. | his palm on the wood, light under the door, he flinches |
| d4 | 6.2 | You pull it open... | grip the iron ring, pull, the door creaks open (Phase B v2 assets) |
| d5 | 8.0 | ...and you're looking into your own bedroom. | over his shoulder: forest outside, a dusty bedroom inside the frame |
| d6 | 10.6 | Your bed. Your posters. | his boot steps from moss onto dusty boards, puff, footprint |
| d7 | 12.4 | Buried under twenty years of dust. | fingers drag a stripe through the dust on his desk |
| d8 | 14.2 | Your calendar says June... twenty years from now. | sleeve wipes the calendar: JUNE 2046 |
| d9 | 17.4 | On the bedside table: a photo of you. | he lifts a framed photo, blows the dust off |
| d10 | 20.0 | Older. Tired. Wearing the compass... Cracked. | the photo: Kit at ~37, the same compass, cracked; his hand grabs his own |
| d11 | 22.6 | Then... footsteps. Downstairs. | his head snaps to the door; dust trickles from the ceiling with each thud |
| d12 | 25.0 | Someone calls your name. | he backs away; the photo falls, the glass cracks |
| d13 | 27.2 | You run for the door. | he spins, lunges: plain wallpaper; palms slam it, dust burst |
| d14 | 29.4 | It's gone. | his fingers on the wallpaper, a faint door outline fading |
| d15 | 30.6 | And the voice coming up the stairs... is yours. | a shadow climbs the landing wall: the same cowlick, a compass swinging. Black. |

No walking for its own sake (d1 is the only walk, 2.4 s, and it ends on the hook). Every shot adds a fact or a
threat, and the key object (the compass) links the photo and the final shadow.

## New art needed (Kit is not redesigned)
- Set references, generated first and then used as references for every shot so the rooms stay the same: the lone
  door in the forest, the bedroom (dusty, a teenager's room: bed, rocket poster, desk, window, calendar,
  bedside table), and the landing and stairs.
- **Older Kit** (~37: the same face structure, eyes, cowlick and colours, with stubble and tired eyes) for the photo and the
  silhouette. It is an age variant of the locked design, shown to you for approval before any video uses it.
- 20 new keyframes (start, and end where the state changes: door, photo, drop, wall slam, shadow), 2 seeds each.
- Reused: the Phase B v2 forest door, reach and grip keyframes and the clean reach take; the door-open take from the
  retake now finishing, if it matches the establishing shot.

## Narrator auditions (needs your OK for the credits)
Three ElevenLabs premade voices read the same opening (226 characters, eleven_v3, stability 0.5), using the existing
`studio-audition.yml`: **Callum** (mysterious, with a grin), **Liam** (energetic, young), **Lily** (velvet
British, female). Never Solved's narrator is excluded so each channel has its own voice.
**Cost: ~700 credits** from the existing subscription, with no purchase. The final narration after your pick is about 560
credits, one take. The 3 MP3s go to Telegram.

## Generation settings (proven in Phase B v2)
- **Keyframes:** FLUX.2 klein 4B, 720x1280, references = Kit's master and the set reference (plus Older Kit for d10/d15), 2 seeds
  per frame, picked by eye. End frames are edits of the chosen start frame. RunPod RTX A5000 (`first_ok`).
- **Clips:** Wan 2.2 I2V A14B Q8 + lightx2v 4-step LoRA (2+2 steps), 49 frames at 16 fps (3.06 s), 720x1280,
  flow_shift 5, RTX 3090 first. Lessons from Phase B v2 are built in:
  - **First and last frame wherever the state changes.** The four start-only door takes all drifted: Kit turned to
    the camera, his satchel vanished and the door stayed shut. Start-only is kept for walking and face acting
    (the start-only walk was the only one with real forward progress).
  - **Trim the first 3 frames** (the keyframe "pop").
  - **Hand inserts have no face words** in the prompt.
  - **No camera zoom used to fake motion.**
- **Assembly** (free runner): cut, 30 fps, 1080x1920 lanczos, an original music bed (`studio/director/music.py`),
  event SFX (`sound.py`), word-by-word captions (`pop_captions.py`), and composited text (title, calendar year).
  Images never carry generated text.
- **QC gates:** automatic QC (`qc_clips.py`) plus a frame-by-frame visual review (`review.json`), then a mute
  viewing of the whole film. I reject morphing, substitution, vanishing objects, clothing changes and bad anatomy.

## Limits applied (channel2/GENERATION_NOTES.md)
- Every change of state (door opens, photo lifted, frame dropped, the door gone from the wall) has a first AND last
  frame; travel and facial acting are start-only; 3 frames trimmed from every take; insert prompts have no face words;
  soft directional light in the reveal; lettering composited; clip pods get a 100-min deadline and >= 15 clips so
  the ~10-15-min model download is paid once.

## Cost and time (realistic, from measured runs)
| item | estimate | cap I'd ask you to approve |
|---|---|---|
| keyframes: ~50 images in 2-3 A5000 batches (measured ~$0.013 per 8-image batch) | $0.05-0.10 | $0.25 |
| clips: 35 takes + ~8 retakes (measured $0.026 per clip on a 3090) in 2-3 pods of <= 100 min | $0.90-1.15 | $1.75 |
| ElevenLabs: auditions ~700 + final ~560 credits | credits only | no purchase |
| assembly, QC, music, SFX, captions, Telegram | free runners | $0 |
| **total** | **~$1.00-1.25** | **$2.00 maximum** |

Each paid batch keeps today's safeguards: a one-time approval file, hard ceilings per run, one pod, a deadline,
automatic termination, the reaper, and the approval consumed after the run.

**Time:**
- Auditions: about 10 minutes.
- Keyframes: about 1.5 h, including your approval of Older Kit and the sets.
- Clips: about 4 h of unattended GPU time.
- Assembly and review: about 1 h.

That is about 7 h from approval to Telegram, plus the time your decisions take.

## Workflow after approval
1. Audition run, then you pick the narrator, recorded in `channel2/channel.json`.
2. One voice take of the final script. `studio-voice.yml` gets an optional `narrator` input (default unchanged, so
   Never Solved is untouched). The storyboard is re-timed to the real words (free).
3. Keyframe batch A: set references, Older Kit, start frames. You get a gallery, and I choose the frames by eye.
4. Keyframe batch B: end frames.
5. Clip runs (3090, first and last frame), then automatic QC and a visual review of every take.
6. Assembly with narration, music, SFX and captions, then a mute review, then delivery to Telegram with costs, times
   and a quality report.
Publishing stays off.
