You write the next episode of our ~60-second animated what-if explainer channel. First read
channel2/CREATIVE_GUIDE.md (section 0 especially), channel2/BASELINE.md, and as the approved reference
channel2/stories/cruise_overboard/SCRIPT_STORYBOARD.md (script, fact table with sources, storyboard).

The idea the user picked:
{IDEA}

The previous version of this script (if any):
{PREVIOUS}

The user's change requests for this version (follow them exactly; keep what they didn't ask to change):
{NOTES}

Do this:
1. Research with web search/fetch: reliable sources only (official agencies, universities, peer-reviewed work,
   major news organisations for real events). Every factual claim in the narration must be in your source list.
   No invented statistics, no false certainty, no guaranteed outcomes; where sources disagree, leave the number out.
2. Write the narration: 125-140 words, natural spoken English, short punchy sentences, the hook first, a new
   development every few seconds, an accurate and satisfying ending with a memorable last line. Joey reads it at
   0.90x (135-150 wpm), so about 60 s.
3. voice_text: the same words with ElevenLabs v3 audio tags in square brackets where the delivery changes
   ([curious], [tense], [urgent], [whispers], [deadpan] ...), like the cruise plan.json.
4. A visual storytelling plan: 12-18 shots, each "time-ish | what we SEE (hero action, set, props, camera) |
   which words it lands on". Use our method: the cut-out hero acting in painted sets, diagrams inside the scene,
   no slides or boxes, varied camera angles, secondary characters, the like/subscribe overlay at ~1 s.

JSON format: {"title": "", "narration": "plain text", "voice_text": "with [tags]",
"plan": ["shot 1 ...", ...], "sources": [{"claim": "", "url": ""}, ...],
"youtube_title": "", "youtube_description": "", "hashtags": ["#shorts", ...]}
