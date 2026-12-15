You are animating a Stick Happens HISTORY episode with our APPROVED engine, unattended, inside GitHub Actions (4 CPU
cores, no GPU, ~4 hours left). The bar is the approved Defenestration of Prague demo: match or beat it.

Read first: channel2/history/STYLE_GUIDE.md (section 9 is binding), channel2/stories/{SLUG}/SCRIPT_STORYBOARD.md
(this episode's plan), channel2/history/FACTS_{SLUG}.md, and channel2/history/engine/CAPABILITIES.md (the index of
every engine function: open a source file only for the functions you use, not the whole engine). Study the approved
reference episode channel2/history/episodes/prague_window.js for the standard of direction (not as a template), and
episodes/_direction_test.js for the compact scaffold. Tools: render_video.mjs, audio.py, make_video.sh.

Inputs ready for you:
- voice take (already timed to ~140 wpm; never commit it): {VOICE}/vo.mp3 + {VOICE}/words.json
- revision notes (empty for a first version): {NOTES}

If channel2/history/episodes/{SLUG}.js already exists, an earlier attempt was interrupted (for example by the
Claude usage limit): continue from that work, check it, and finish it rather than starting over.

Build channel2/history/episodes/{SLUG}.js with the scaffold engine/episode.js (`episode({key, overlayAt, build})`,
no Mayhem Meter: rule 13) and the direction kit engine/direction.js (camOn
close-ups, backdrops, act() poses, reacting crowds, emotes, transitions), following the variety rules in
CAPABILITIES.md; spend the effort saved on story-specific sets, props, acting and jokes. Shots anchored to the spoken
words with T(word, after), captions, SFX events, music cues, `export const WORLD` if a map needs the
10m world, and `export const overlayAt = () => <seconds>` (the quiet moment for the like + subscribe overlay: after
the hook, 15-25 s, after the first act, never over a reveal, a payoff, a key number or a name badge). Never redesign the engine,
the characters' look, the narrator or the visual identity. New sets, props and costumes go into the engine only as
additions (new functions, or a new engine/<period>.js like prague.js); never change how an existing function draws.
SFX kinds must exist in audio.py (add new synthesised kinds there only by additions). Follow STYLE_GUIDE section 9
point by point (frame 0 mid-action; turned poses and interaction; full-body acting; two shots inside the setting;
three story-only jokes; the key object; varied compositions; at most one label at a time; motivated transitions;
accuracy: comedy only in pictures, every number and quote as in FACTS_{SLUG}.md) AND section 9 rules 13-17:
no Mayhem Meter (rule 13: a story counter only when it carries real information, drawn into the world); frame 0 an
extraordinary action image whose composition differs from the openings of the last three episodes in
channel2/history/episodes/ (read their first shot; no fleet/map/stamp-on-wide-shot repeat); a character in motion
within the first second; detailed sets (foreground, midground, background, period props, people or animals busy in
the background); and a visual gag at least every ~8 s. Prague is the quality bar, not a template to copy: take its
standard, not its opening layout or its sets. Rule 18: at least a third of the shots close-ups (a face,
hand or key object about half the frame), dramatic colour/light backgrounds, low/high/top-down/over-the-shoulder angles. Rule 19: a signature shot, at least four camera moves, one held
breath, at most ~3 whole-frame impacts, and at least 4 of 6 choices different from the last three episodes. Rule 20:
perspective interiors (room(), new angle per shot, foreground objects), motivated light and shadows (light.js),
suspense through darkness and silhouettes, face-to-face choreography (duo()); show, don't diagram. Maps change by
physical actions (mapfx.js: cut, lift, slap, peel, tokens, flags); acting with spring/squash/windup, impact frames
(max 2), multi-plane depth (motion.js layers) and comic panels where a split shows parallel action.
Stage 5 kit (choose what the story needs; never all of it): turning characters and acting beats (rig.js view,
perform/GESTURES, cycle walks and runs), physical comedy and destruction (physics.js), weather/water/fire matching
the story (weather.js), busy backgrounds (life.js bgLife, stalls) and picture hits placed on the spoken words with
their sound (sync.js hit). Naval or horse stories: naval.js (towering ships of the line, frozen sea ice
that cracks, sailors reacting at the rail) and animals.js (acting horses with real gaits).
Rule 21: whole believable bodies (horses ONLY via steed(), never loose legs/heads), close-ups of faces, hands or
key objects in action (never legs-only frames), lit readable dark scenes, each backdrop kind at most twice
(sunburst once), one label at a time; the build's composition audit must come back empty.

Work loop (keep within the time; stills cost little, full renders take ~10 min):
1. Check stills of every shot: cd channel2/history && node render_video.mjs {SLUG} {VOICE}/words.json /tmp/s.jpg
   --frames t1,t2,... (8-12 frames per strip); read each strip and fix: framing, text in frame, faces not covered,
   labels not overlapping, characters reading clearly, every sentence shown. Repeat until every shot is right.
2. Report the stage: python3 channel2/studio/cli.py progress {EP} assembly
3. Build the finished video: bash channel2/history/make_video.sh {SLUG} {VOICE} {OUT}  (renders, mixes sound,
   adds the overlay at overlayAt, compresses under 48 MB, writes {OUT}/video.mp4, {OUT}/sheet.png, {OUT}/build.json).
4. Read {OUT}/audit.json (automatic composition audit: text cut off or overlapping, more than one label, the
   retired Mayhem Meter, too-dark or empty stretches, with times) and {OUT}/sheet.png (one frame per 0.5 s); fix every
   audit problem and the weakest shots with stills, then rebuild. The quality gate fails any audit problem left.
   Maximum two rebuilds.
Corrections (when the notes above list problems with times or shots): change ONLY the shots inside those time ranges
(and a helper they need); leave every other shot exactly as it is; check stills of the changed shots; one rebuild.
Do not redesign scenes that passed.
5. Write {OUT}/meta.json: {"title": "<YouTube title, <= 70 chars, true, no clickbait lies>", "description": "<2-4
   sentences + the sources as plain URLs>", "hashtags": ["#shorts", "#history", ...4-6], "sources":
   [{"claim":"","url":""}], "issues": "<honest known issues, or empty>"}.
Run builds and renders in the foreground (no background watchers). Never upload anything, never publish, never spend money, never change the approved narration. Reply DONE at the end.
