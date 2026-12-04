# ref01: "What Happens If You Dive After Your Luggage?" (Oddball Films)

Source: https://youtube.com/shorts/A9W1Bc81yCo · 72.4 s · 360x640 · analysed 2026-12-04.

## How this was analysed (what is evidence and what isn't)
- **Gemini (watches and listens) was unavailable**: 503 "high demand" six times, 404 on the other models. The user
  chose the local method instead.
- **Seen:** 23 scene-change frames, a frame every 2 s (contact sheets), 1-2 fps strips of 0-4 s and 36-52 s.
- **Read:** YouTube's automatic English captions (word-for-word narration with timings, about ±0.5 s).
- **Measured:** hard cuts (ffmpeg scene score 0.12/0.18/0.28), pauses (silencedetect -38/-45 dB), loudness per
  0.5 s, narrator pitch (autocorrelation F0 on the mixed track, so music under the voice can bias it).
- **Not established (nobody listened):** voice timbre, accent, age, the music's style/instruments, which sound
  effects play. Anything below about sound is a measurement, not an opinion.

## Format
2D flat cartoon (thick outlines, flat colours, simple round characters), vertical 9:16. A "what happens if"
premise from everyday life, told by an off-screen narrator as one continuous chain of cause and effect.
Word-by-word burned-in captions for the whole video.

## Timestamped breakdown
Times are source seconds. "Cut" = a hard cut measured by ffmpeg; within shots the camera keeps moving.

| time | narration (captions) | picture | camera | performance / gag |
|---|---|---|---|---|
| 0.0-3.6 | "Have you ever thought about diving after your luggage at the airport?" | Check-in hall: a man in a floral shirt crawls, then dives head-first onto the bag-drop belt (BAG DROP 7) while his wife watches; departures board top-left | one continuous pan following him left to right, foreground blurred (depth of field) | the absurd act **is already happening at 0 s**; gritted-teeth face, sweat drops |
| 3.6-7.0 | "Well, this guy decided to find out where it went." | He disappears through the belt's rubber flaps; the check-in agent gapes | cut; then a blurred whip/zoom transition (6-7 s) | agent's shocked face, mouth open |
| 7.0-11.9 | "He landed on an enormous conveyor belt…" | A gigantic multi-level baggage hall; he's a tiny figure among dozens of moving cases | wide, slow vertical move | scale gag: tiny man, huge machine |
| 11.9-14.5 | "…where a scanner was reading the barcode on every suitcase." | SCAN unit with a red beam over the belt | medium | world detail (labels, signs) explains the rule |
| 14.5-16.6 | "Unfortunately, he didn't have a barcode," | Close-up in red light, big **?** over his head, sweat drop | punch-in close-up | cartoon symbols for thought |
| 16.6-18.3 | "so the machine spat him into a pile of unidentified luggage." | Heap of cases labelled UNIDENTIFIED | cut, wide | consequence follows instantly |
| 18.3-24.2 | "After getting tangled up with somebody's suitcase, he was dragged through a security scanner." | Tangled with a pink flowered case, pulled towards X-RAY | tracking along the belt | the pink case becomes a recurring prop to the end |
| 24.2-26.9 | "The security officer was rather confused…" | Bored officer at a monitor, coffee mug | cut to a new character | understatement in the words |
| 26.9-30.9 | "…to discover a human skeleton with a small rubber duck sitting inside his stomach." | X-ray screen: skeleton, yellow rubber duck in the stomach | insert on the screen | **the specific absurd detail** is the joke |
| 30.9-32.1 | (continues) | Officer recoils, mug flies, "!!" | cut | reaction shot sells the gag |
| 32.1-36.5 | "He eventually found himself surrounded by hundreds of suitcases being sorted for different flights." | Top-down: him on a belt, arms up; then a huge overhead of hundreds of cases | overhead, pull-out | scale again |
| 36.5-39.5 | "After being launched down the wrong conveyor belt," | LISBON / NAPLES diverter sign; he shoots down the NAPLES belt | cut; speed lines, motion blur | signage tells the story without words |
| 39.5-50.7 | "he landed head first inside a baggage cart. A confused baggage handler pulled him out, slapped a heavy luggage sticker on his forehead, and loaded him onto the plane." | Legs sticking out of a cart; handler with ear defenders (**?**); HEAVY sticker; belt-loader into the plane | 11 s with no hard cut: pans and punch-ins between moments | handler's big grin in the two-shot; sticker stays on him to the end |
| 50.7-52.4 | "Several hours later," | Plane above the clouds; cutaway of the hold under the passengers | two quick cuts | time-skip in 1.7 s |
| 52.4-55.6 | "his wife was waiting patiently at baggage reclaim." | Reclaim hall, clock, RECLAIM 3 · OB 112 sign | cut | setup for the payoff |
| 55.6-61.2 | "First came their suitcase, then came her husband, looking like he'd been through a washing machine." | The pink case, then him on the carousel: spiral eyes, HEAVY sticker, labels | cut, then tracking with the carousel | rule of three; callback props |
| 61.2-64 | "She grabbed the suitcase and walked away." | She takes the case and leaves without him | cut | **deadpan anticlimax**: the side character is the punchline |
| 64-72.4 | "Unfortunately, nobody collected him, so he spent the next 3 hours going round in circles." | Wide: he lies on the carousel going round while the clock moves and people come and go | static wide, time passing | ending implies it never stops (a loop) |

## Measurements
- **Length and density**: 72.4 s; 190 words, 13 sentences (14.6 words per sentence on average, built as chains
  with "so", "after", "unfortunately").
- **Speaking rate**: 2.7 words/s over the whole video, essentially non-stop. Only 3 pauses of 0.25 s or more
  in 72 s (1.1 s in total).
- **Cuts**: about 20 hard cuts (3.5 s average shot), but the camera moves inside shots. In the every-2-s
  contact sheet, every frame shows something new. Each sentence = one new place or gag (about 5.5 s per
  sentence).
- **Sound bed**: the track never goes silent (5th-percentile level -45 dBFS, no 0.25 s window below -46 dB).
  Something (music and/or ambience) runs under the voice the whole time. Its style can't be confirmed without
  listening.
- **Narrator pitch** (measured on the mixed track): median about 115 Hz (consistent with an adult male voice),
  p10-p90 spread about 14 semitones (a lively, varied delivery; a flat read is typically 5-8).
- **Captions**: 1-3 words at a time, upper case, heavy sans-serif, white with a black outline. The word being
  spoken (or a key word) is yellow. Lower-middle of the frame, on screen 100% of the time.

## What makes it work (observed)
1. **The act is the hook**: a direct question to the viewer ("Have you ever…?") while the absurd act is already
   happening on screen at 0 s.
2. **A chain of consequences**: every sentence is caused by the one before ("didn't have a barcode, so the
   machine spat him into…"). No sentence just describes; each one moves him somewhere worse.
3. **Specific, visual, absurd details** carry the jokes (rubber duck in the stomach, HEAVY sticker on the
   forehead), each shown big on screen as it is said.
4. **Side characters react** (check-in agent, security officer, handler, wife). The reaction is the laugh.
5. **Understatement** in the words ("rather confused", "looking like he'd been through a washing machine").
6. **Callbacks**: the pink suitcase and the HEAVY sticker come back at the end.
7. **Signs and labels tell the story** (BAG DROP 7, SCAN, UNIDENTIFIED, X-RAY, LISBON/NAPLES, RECLAIM 3).
8. **Cartoon symbols** for thoughts (?, !!, sweat drops, spiral eyes).
9. **Anticlimax ending**: the wife takes the suitcase, not him, and he loops on the carousel for 3 hours.
10. **No dead air**: continuous narration, a continuous sound bed, captions always on.
