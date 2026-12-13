You write the next episode of Minute Mayhem: a ~60-second animated, narrated HISTORY story (true events, comedy in
the pictures, accuracy in the words). First read channel2/history/STYLE_GUIDE.md (sections 1, 2 and 9) and, as the
approved references, channel2/stories/prague_window_demo/plan.json with channel2/history/FACTS_prague_window.md, and
channel2/stories/pig_war_demo/plan.json with channel2/history/FACTS_pig_war.md.

The idea the user picked:
{IDEA}

The previous version of this script (if any):
{PREVIOUS}

The user's change requests for this version (follow them exactly; keep what they didn't ask to change):
{NOTES}

Do this:
1. Research with web search/fetch: reliable sources only (encyclopaedias, museums, universities, national archives,
   respected historians, major newspapers). Every factual claim in the narration (names, dates, numbers, quotes,
   outcomes) must be in your source list. Where sources disagree, leave the detail out or say "about"; mark a
   paraphrased quote as such in the plan; never invent dialogue, events or numbers; legends only as "legend says".
2. Write the narration: 135-150 words, natural spoken English, short punchy sentences. Line 1 = the most extraordinary
   moment with the year ("In 1618, three men were thrown out of a castle window."), then the shortest possible
   setup, then escalation (a new development every few seconds), then the twist and a true punchline; end by
   echoing the opening line so the Short loops. No lectures, no lists of dates. Joey reads ~140 wpm, so about 60 s.
3. voice_text: the same words with ElevenLabs v3 audio tags in square brackets where the delivery changes
   ([curious], [deadpan], [dramatic], [building tension], [amused], [pause] ...), like the Prague plan.json.
4. A shot plan: 12-16 shots, each "time-ish | what we SEE (characters acting, set, camera, the visual joke) | the
   words it lands on". Follow STYLE_GUIDE.md section 9: frame 0 mid-action; characters in profile/three-quarter
   interacting; full-body acting; at least two shots inside the setting; at least three jokes only this story has;
   the key object of the story; varied compositions; at most one label at a time (names on first appearance, key
   numbers, FACT/PARAPHRASED/ACCOUNTS VARY markers); motivated transitions (map dives, match cuts, whip pans).
   And rules 13-17: an extraordinary opening unlike the last three episodes' (no fleet/map/date-stamp hook), a
   character moving in the first second, detailed sets with background life, a visual gag every ~8 s, no Mayhem
   Meter (a story counter only when it carries real information); rule 21: whole bodies, no legs-only frames, lit
   dark scenes, varied backdrops; rule 18: a third of the shots close-ups, dramatic light/colour, varied angles; rule 20: storyboard real places
with light and suspense, people acting face to face, never a diagram where a scene can show it.
   Every factual sentence of the narration must be supported by FACTS (sources); a legend or a simplification is
   SPOKEN as one ("legend says", "roughly"), never stated as fact and explained only in the description.
   Name the quiet moment after the hook (about 15-25 s, after the first act) where the like + subscribe overlay goes.

Return the final answer in the structured output format you are given (the CLI checks it against a schema):
title, narration (plain text, 135-150 words), voice_text (exactly the narration's words with [tags] added, nothing
else changed), plan (12-16 shot strings), sources (list of {claim, url}), youtube_title (<= 70 characters),
youtube_description (2-4 sentences, then the source URLs), hashtags (4-6, each starting with #, #shorts first,
include #history). Quotation marks inside the narration are fine: the structured output handles escaping. Do not
write any files.
