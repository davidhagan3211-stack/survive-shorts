# Snowplough demo 1: assessment (2026-12-15, after the owner's review)

The owner scored it about 70/100. The hybrid format and the characters are approved and final. Next comes execution, not
a change of direction.

## Facts from the runs
- **Pre-production story gate:** applied on every run. 10 runs went through it; 9 stopped there with 0 credits spent.
  - Single reviews scored 64, 72, 74 and 66.
  - With 3 reviews per check (owner's choice), the medians were 68, 74, 74 and 74.
  - The demo version (v7) scored 74/70/71, median 71: a FAIL. The owner overrode it for this one demo only.
- **Final creative gate:** 63/100, a FAIL against 75. Technical checks passed; the facts check passed.
- **Claude usage:**
  - Production (all runs, 23 Claude passes, Sonnet): about 2.0 eq. The demo run itself used 0.44 eq.
  - Development in this session: about 20 eq in 5 h, against a budget of 17. Development cost far more than production.
- **Time:** render 24.5 min. Demo run in total 30.6 min (story gate 50 s, voice 81 s, sound + mux about 3 min,
  final gate about 2 min).
- **Spend:** cash $0; ElevenLabs 305 credits.
- **Audio:**
  - Narrator: Joey (`mUfWEBhcigm8YlCDbmGP`), eleven_v3, stability 0.5, speed 1.0, deadpan.
  - Music: none (owner's choice).
  - SFX: 9 tracks, each licence read from its Freesound item. Three were wrong for their scene: the "horn" was a steam
    train horn, the "siren" a police siren, and the "scrape" was "ploughing the ground". Automatic search cannot hear;
    use hand-picked, listened-to sounds.
  - Loudness normalisation (-14 LUFS) says nothing about whether the audio is enjoyable.

## Visual gap to the four references
| gap | fixable with better reusable assets? |
|---|---|
| vehicles are primitive boxes (toy look): proportions, tyres, glass, mirrors, grilles | YES: professional glTF vehicles |
| environments look like a basic game: flat materials, no texture detail | YES: PBR textures (asphalt, snow, brick, siding) |
| lighting is flat: no night atmosphere, weak headlights, no contact shadows | YES: HDRI environment lighting + shadow/AO tuning |
| buildings and trees are simple | YES: better houses and trees |
| framing: clipped text, dark shots, tiny or huge characters | NO: shot direction (camera rules + a framing check) |
| characters do not touch the world (sit in cabs, hold phones, open doors) | PARTLY: card poses + attachment points on the assets |
| 50 s vs the references' 33-38 s; the ending logic is unclear | NO: script (about 85 words, the ending stated) |

## Free asset survey (run c2-asset-survey, metadata only, nothing downloaded)
- **Poly Haven: CC0, glTF, 1k-8k textures.** 1,003 HDRIs (night ones include cobblestone_street_night, blaubeuren_night
  and clarens_night) and 876 PBR textures (asphalt_snow, asphalt_01-07, brick, siding, roof, bark). Its 522 models are
  mostly props; there are almost no vehicles.
  Best use: lighting + materials, at the lowest cost and highest gain.
- **Sketchfab:** per-model licences, mostly CC BY (usable with a credit; the NC/ND/SA licences are refused).
  - Snowplow: 10 CC BY.
  - City bus: 17 CC BY, e.g. "Generic Town Bus" (56k faces) and "Generic civil service vehicles pack" (93k faces,
    includes an ambulance).
  - Ambulance: 20 CC BY.
  - Suburban house: 22 CC BY, e.g. "American House" (42k faces).
  - Street lamp: 20 CC BY. Truck interiors: few.

  Searching is public, but downloading needs a free Sketchfab account token (no payment).
- **ambientCG:** CC0 materials. The survey query returned 0, so this is not verified yet.
- **Kenney / Quaternius:** CC0 but low-poly toy style, which is exactly the look the owner rejects. Not checked by the
  survey.
- **Security:** use glTF/GLB only. It is a data format loaded by three.js GLTFLoader, with no code. No .blend files (they
  can carry scripts). Validate every file and keep each file under 25 MB.
- **Performance (an assumption until measured):** rendering is CPU (SwiftShader). Models of 50-100k faces with 2k
  textures may take the render from 24.5 min to roughly 35-60 min for a 36 s video. Decimate them and keep the number of
  shadow casters low. One still-frame test measures it.

## Most efficient route (no engine rebuild)
1. **Lighting + materials** in kit.js: an HDRI per mood (night, sunrise), plus PBR road, snow, brick and siding, plus
   contact shadows. Cheap.
2. **Hero assets**: swap 5-6 vetted CC BY glTF models (plough, bus, ambulance, car, house, street lamp) into the kit
   behind the same function names, decimated and with credits in the description. The robot stays our own (it is the
   story prop).
3. **ONE still-frame A/B test** (night street + plough) against the owner's target image, with a measured render time,
   before any video.
4. **Script**: about 85 words, 33-38 s, the ending stated plainly. The story gate runs first and keeps its 75 bar.
5. **Framing check** before the render: text inside the safe area, minimum character size, minimum brightness.
6. **Hand-picked SFX**, listened to and licence-checked.
