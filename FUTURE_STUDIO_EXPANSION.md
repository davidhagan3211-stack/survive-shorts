# Future studio expansion: niche research (2026-12-07)

**Status: research only.** No new channel, infrastructure, purchase or paid production starts from this document.
The immediate priority stays Channel 2 with the new protagonist (`channel2/character/hero/HERO_LOCKED.md`).

## How to read this

- **[V] verified:** YouTube's public listing, fetched on 2026-12-07 with `yt-dlp --flat-playlist`. The raw data
  is in `research/channel_stats_2026-12-07.json`.
  - "Recent median" = the median views of a channel's **last 30 uploads** in that tab (long videos or Shorts).
    This is a typical result, not a viral peak. The range (min–max) of the same 30 is given next to it.
  - Recent uploads are still accumulating views, so medians understate older lifetime figures a little.
  - Subscriber counts are given only where YouTube's search returned them.
- **[E] estimate / assumption:** our judgement or third-party figures (RPM, costs, competition). Treat these as
  planning ranges, not facts.
- **Limits:**
  - Individual video pages were refused by YouTube's bot check ("Sign in to confirm you're not a bot"), so no full
    video, transcript or retention figure was read.
  - Structures are inferred from titles, durations, thumbnails and our earlier frame-by-frame study of the two
    reference recordings.
  - "At least five channels per niche": the survival niche has fewer established *animated* channels than the
    others. This is itself a finding (below).

## Cross-niche findings

1. **Shorts and long videos are different businesses.** Many famous long-form channels get modest Shorts numbers
   [V]:
   - Simple History: long videos have a recent median of 323k, Shorts 12k.
   - Kings and Generals: long 294k, Shorts 53k.
   - Jared Owen: long 4.85M, Shorts 74k.

   Shorts-native channels are the opposite [V]:
   - Zack D. Films: Shorts median 4.35M.
   - Casual Geographic: Shorts median 4.7M.
   - Nutshell Animations: Shorts 998k, long 114k.
   - Charisma on Command: Shorts 929k.
2. **Shorts pay little.** Third-party estimates are a few cents per 1,000 views, typically ~$0.02–0.30, with
   business/finance at the top and entertainment at the bottom [E]. Revenue at our scale comes from long-form,
   sponsorships or volume. Shorts mainly build an audience.
3. **Monetisation risk is about sameness, not tools.**
   - YouTube's "inauthentic content" policy (renamed from "repetitious content" on 15 July 2025, clarified July
     2026) refuses monetisation to channels with too much generic/repetitive, unsatisfying, or AI-persona content.
     It is applied at channel level.
   - Using AI is allowed. Realistic synthetic content must be disclosed; non-realistic animation needs no
     disclosure, and the label does not affect reach.
   - Implication: every video needs a distinct story and real editorial work. A template with swapped nouns is
     exactly what the policy targets.
4. **Audiences reward "made by people".** Serious History (873k subscribers) puts "[NO AI]" in its titles [V].
   - At least a dozen tiny "Would You Survive?" channels sit at 1–1,000 subscribers [V, YouTube search].
   - Copycats can still win: "Zeck Felms", a parody of Zack D. Films, has a recent Shorts median of 1.7M [V]. It
     wins with jokes, not by copying the look.
5. **Topic title patterns that recur across the top performers** [V, titles]:
   - "What happens if you…" / "How X works" (a concrete object or situation);
   - "The rise and fall of…" / "What happened to…";
   - "N disturbing true … stories";
   - "Could you survive…".

---

## 1. Animated what-if scenarios

- **Reference channels and typical recent results [V]:**

| channel | recent median (range) | notes |
|---|---|---|
| Zack D. Films | Shorts 4.35M (1.1M–11M); long 5.75M (mostly compilations), ~30M subscribers | 3D cartoon "how / what happens" Shorts |
| Zeck Felms | Shorts 1.7M (423k–20M), 1.32M subscribers | comedic parody of the format |
| Nutshell Animations | Shorts 998k (311k–12M), 11.2M subscribers | animation memes from many artists (curation) |
| The Infographics Show | Shorts 347k; long 263k | "What happens when…", "What if you jumped…" |
| What If | Shorts 43k; long 392k, 9M subscribers | space/science what-ifs |
| Kurzgesagt | Shorts 1.35M; long 6.55M | science; very high production |
| Oddball Films (our R2 reference) | Shorts 9.7k (1.1k–21k), 8 Shorts | young channel, see the Oddball section below |

- **Structures:** question title → the situation shown in the first second → a rule or obstacle → escalation → a
  surprising consequence or fact → a quick button.
  - Shorts: 30–60 s. Long-form: compilations of Shorts (Zack D.) or 15–25 min deep dives (What If).
- **Common topics:** everyday objects and machines (lifts, waterslides, car washes), the body (swallowing gum,
  holding in a fart), disasters, space, "what happens if you…" dares.
- **Competition [E]:** very high at the top (Zack D. Films sets the bar), but the format is broad. The winners have
  a recognisable character and a strong joke.
- **Production:** a recurring cartoon character, a set per premise, cause-and-effect gags, signs and cutaways,
  narration, captions, SFX.
- **Fit with our infrastructure: high.** This is Channel 2's format. Uses: the new hero, free animatic tools, FLUX.2
  klein keyframes, optional Wan clips, ElevenLabs narration.
- **Cost per 60-s Short [E]:** $0.20–0.70 GPU (~30–40 keyframes + ≤3 clips) + ~1,000 ElevenLabs characters. A long
  video ≈ 10–15× that.
- **Automation [E]:** medium. Ideas, scripts, animatics and assembly automate well. Quality judgement (does the gag
  land?) needs a human review gate.
- **Shorts / long:** strongest in Shorts. Long-form works as themed compilations once there is a library.
- **Copyright / monetisation:** original characters and premises only. The inauthentic-content risk is high if
  premises are swapped into one template.
  - Science claims must be right (labelled facts); fiction must be framed as fiction.
- **Ten original ideas:**
  1. What happens if you fall asleep inside an IKEA?
  2. …if the lift skips your floor forever?
  3. …if you get locked inside a museum diorama?
  4. …if every vending machine in town obeys you?
  5. …if you get stuck on an airport baggage carousel overnight?
  6. …if gravity reversed for one second every hour?
  7. …if you swallowed a tiny submarine?
  8. …if you won a lifetime supply of everything at once?
  9. …if your shadow went on holiday without you?
  10. …if a self-driving car took you hostage politely?

## 2. Survival adventures

- **Reference channels [V]:**

| channel | recent median (range) | notes |
|---|---|---|
| Casual Geographic | Shorts 4.7M (2.8M–8.6M); long 2.35M, 4.34M subscribers | animal survival/nature, comic tone |
| How to Survive Show | long 187k (9.2k–2.3M), Shorts 5.8k, 2.14M subscribers | real survival stories |
| Survive History | long 262k, Shorts 68k, 417k subscribers | "Could you survive 24 h in a WW1 trench?" |
| DanPlan | long 297k, Shorts 58k, 2.03M subscribers | "Can you survive [film/TV world]?", comedic animation |
| Serious History | long 1.25M, 873k subscribers | "[NO AI]" history incl. survival themes |
| The Infographics Show | (as above) | survival "what happens" Shorts |
| R1 (our original reference) | TikTok stick-figure castaway story | not on YouTube under a known handle; not measured |

- **Finding:** dedicated *animated survival-fiction* Shorts channels are mostly tiny or new (≤1,000 subscribers)
  [V]. The established survival channels are history/true-story (long-form) or animal/nature.
  - There is room for a high-quality character-led survival-story Short [E], with a strong character and real
    variety rather than "you wake up on an island" templates.
- **Structures:**
  - Fiction: "you're stranded" hook → problems in sequence (water, food, fire, shelter) → a threat → a clever fix
    → a twist.
  - True stories: the disaster → the minute-by-minute → the escape → the aftermath.
- **Common topics:** islands, deserts, Antarctica, plane crashes, prisons, historical battles, animals.
- **Competition [E]:** medium in fiction, high in true-story long-form.
- **Production / fit: high.** It matches R1's look and our hero. Environments are the expensive part, so reuse
  plates across stories.
- **Cost [E]:** as niche 1.
- **Automation [E]:** medium.
- **Shorts / long:** fiction suits Shorts. True stories suit long-form (research-heavy).
- **Copyright / monetisation:**
  - Real survivors' stories need careful sourcing and respectful treatment. Never invent details in true
    stories.
  - Fiction must not reuse R1's island arc beat-for-beat.
- **Ten original ideas:**
  1. Could you survive a week in a closed theme park in winter?
  2. …a night locked in a supermarket freezer?
  3. …stranded on a floating ice cube the size of a car?
  4. …lost in a corn maze that keeps growing?
  5. …a broken-down cable car over a canyon?
  6. …a desert with only a vending machine?
  7. …a sinking houseboat in a flood?
  8. …a lighthouse in a hurricane?
  9. …a ship's cargo container at sea?
  10. …a broken ski lift at night?

## 3. Strange historical events

- **Reference channels [V]:**

| channel | recent median |
|---|---|
| OverSimplified | long 39.5M (2.5M–106M), very rare uploads |
| History Matters | long 949k (short animated "Why did…?" videos, ~9 min) |
| HistoryMarche | long 301k, Shorts 523k (56k–5.3M) |
| The Armchair Historian | long 378k, Shorts 182k |
| Simple History | long 323k, Shorts 12k |
| Kings and Generals | long 294k, Shorts 53k |
| Weird History | long 93k |
| Serious History | long 1.25M |

- **Structures:** "Why did X happen?" / "The strangest…" / "What life was really like…". Context → the odd event →
  why it happened → consequences → a punchline fact.
- **Common topics:** odd wars (the Pig War), inventions gone wrong, royal oddities, hidden weapons, weird jobs,
  daily life in the past.
- **Competition [E]:** high in long-form military history. Lower for *funny strange-history Shorts*.
- **Production:** research and fact-checking are the main costs. The visuals suit illustrated stills, maps and
  counters.
- **Fit:** medium-high. Our hero could "visit" the event.
- **Cost [E]:** like niche 1 plus 1–3 h of research per Short.
- **Automation [E]:** medium-low. Facts need human verification (we must not publish model-invented history).
- **Shorts / long:** both. Long-form pays better.
- **Copyright / monetisation:** historical facts are free. Images/maps must be our own or public domain. Avoid
  graphic violence for ad suitability.
- **Ten original ideas:**
  1. The Great Emu War, from the emus' side.
  2. The 1904 Olympic marathon (strychnine and a car ride).
  3. The Dancing Plague of 1518.
  4. The man who sold the Eiffel Tower, twice.
  5. The London Beer Flood of 1814.
  6. The Boston Molasses Flood.
  7. Why a Victorian king had a "hermit" on staff (ornamental hermits).
  8. The war over a bucket (1325, Modena vs Bologna).
  9. Tulip mania in 60 seconds.
  10. The first speeding ticket (1896, 8 mph).

## 4. Animated horror stories

- **Reference channels [V]:**

| channel | recent median |
|---|---|
| MrBallen | long 1.4M, Shorts 133k |
| Mr. Nightmare | long 995k, Shorts 290k |
| Lazy Masquerade | long 761k |
| Llama Arts | long 665k (animated) |
| Horror Shorts Party | long 377k, Shorts 28k, 1.71M subscribers (animated "true" stories) |
| CreepsMcPasta | long 62k, Shorts 10k (narration) |

- **Structures:** "3 disturbing TRUE … stories" compilations (long); a single cold-open scare with an ambiguous
  ending (Shorts); rules horror; found footage.
- **Common topics:** home alone, road trips, hiking, sleepovers, internet mysteries, night shifts.
- **Competition [E]:** high and saturated in narration; lower for well-animated original stories.
- **Production:** dark environments, an atmospheric soundscape, a strong narrator. Animation can be minimal
  (stills, slow pushes).
- **Fit:** high technically (Episode 001's dark look). The tone would be a separate channel from the hero's comedy.
- **Cost [E]:** below niche 1 (fewer, slower shots).
- **Automation [E]:** medium-high, which is also why the format is crowded.
- **Shorts / long:** long compilations perform best. Shorts are a funnel.
- **Copyright / monetisation:**
  - "True" stories submitted by viewers need permission.
  - Creepypastas are often licensed by their authors (ask).
  - Violence and gore limit ads. Original fiction is safest.
- **Ten original ideas:**
  1. The night-shift rules at a 24-hour laundrette.
  2. The house where the doorbell rings from inside.
  3. The lift with a floor 0.
  4. A lighthouse logbook that writes itself.
  5. The motel that charges by the scream.
  6. A ski-lift at closing time.
  7. The voice note from tomorrow.
  8. The baby monitor picks up a second baby.
  9. The supermarket after the lights go out.
  10. The tour guide who isn't on the schedule.

## 5. Business and money stories

- **Reference channels [V]:**

| channel | recent median |
|---|---|
| Wendover Productions | long 1.0M |
| ColdFusion | long 1.0M, Shorts 48k |
| MagnatesMedia | long 823k, Shorts 69k |
| Business Casual | long 413k |
| Modern MBA | long 311k |
| Company Man | long 200k, 1.8M subscribers |

- **Structures:** "The rise and fall of X"; "Why X suddenly disappeared"; "How X really makes money"; scandal
  documentaries.
- **Common topics:** restaurant chains, retailers, scams, airlines, tech giants, margins.
- **Competition [E]:** high in long-form. Shorts are underused by the big channels (their Shorts medians are
  low).
- **Production:** research, charts, stock/archival footage or illustrations. Light animation.
- **Fit:** medium (charts and stills are easy). Research is the bottleneck.
- **Cost [E]:** low GPU; most of the cost is research time.
- **Automation [E]:** medium-low (facts and figures must be verified).
- **Shorts / long:** long-form has the best RPM of all niches [E]. Shorts are a funnel.
- **Copyright / monetisation:** logos and footage under fair use only with care. Financial claims need sources. Not
  investment advice.
- **Ten original ideas:**
  1. Why hotel minibars are disappearing.
  2. How a £1 shop makes money on £1.
  3. The company that sold ice before fridges.
  4. Why cinema popcorn costs so much.
  5. How claw machines decide when you win.
  6. The rise and fall of the video rental shop.
  7. How airlines make more from points than flights.
  8. Why supermarkets put milk at the back.
  9. The real cost of a "free" app.
  10. How a gum company sold a habit.

## 6. Psychology and human behaviour

- **Reference channels [V]:**

| channel | recent median |
|---|---|
| Charisma on Command | Shorts 929k (334k–9.7M), long 340k |
| Psych2Go | long 103k (Shorts views hidden in the listing) |
| The School of Life | long 96k, Shorts 45k |
| BrainCraft | long 31k, Shorts 9.9k |
| Sprouts | long 25k, Shorts 11.5k (up to 4.8M), 1.95M subscribers |
| Psychology In Seattle | long 9.4k |

- **Structures:** a relatable situation → the named bias/effect → a quick experiment or example → a takeaway.
  Charisma on Command uses film clips + practical advice.
- **Common topics:** dating, confidence, biases, habits, anxiety, social skills.
- **Competition [E]:** high, and the results are very uneven. Practical "how to" beats theory by a wide margin.
- **Production:** simple animation, a strong script. Accuracy matters (mental-health topics).
- **Fit:** medium. Our hero could act out experiments (the anchoring bias as a comedy sketch).
- **Cost [E]:** low.
- **Automation [E]:** medium.
- **Shorts / long:** Shorts work when practical and funny.
- **Copyright / monetisation:** medical/mental-health claims need care and sources. Avoid diagnosis-style content.
- **Ten original ideas:**
  1. Why you remember the one embarrassing thing.
  2. The "door effect": why you forget why you came in.
  3. Why a queue next to an empty one feels safer.
  4. The IKEA effect.
  5. Why you trust people who use your name.
  6. Why waiting 3 minutes feels like 10.
  7. Why the second slice is never as good.
  8. The decoy price trick at the cinema.
  9. Why you can't tickle yourself.
  10. Why we clap when the plane lands.

## 7. Engineering and how things work

- **Reference channels [V]:**

| channel | recent median |
|---|---|
| Jared Owen | long 4.85M, Shorts 74k |
| Animagraffs | long 3.0M, Shorts 99k |
| Real Engineering | long 1.8M, Shorts 471k |
| The B1M | long 1.3M, Shorts 66k |
| Practical Engineering | long 1.2M, Shorts 560k |
| Sabin Civil Engineering | long 818k, Shorts 171k, 6.96M subscribers |

- **Structures:** "How X works": an exploded/cutaway 3D model, step by step, with a satisfying assembly. Megaproject
  updates.
- **Common topics:** spacecraft, bridges, dams, escalators, aircraft parts, everyday infrastructure.
- **Competition [E]:** the long-form quality bar is very high (precise 3D models). Shorts are less contested.
- **Production:** accurate 3D models and research.
- **Fit:** low-medium for our 2D pipeline. Medium using our Blender studio (`studio/`), but that is a different
  look and needs modelling work.
- **Cost [E]:** mostly time (modelling). Rendering is free on Actions.
- **Automation [E]:** low (accuracy).
- **Shorts / long:** long-form is where these channels win.
- **Copyright / monetisation:** technical accuracy; brand/model likenesses with care.
- **Ten original ideas:**
  1. How a lift knows it's full.
  2. How an escalator handrail keeps up.
  3. How a car wash knows your car's shape.
  4. How a waterslide is built.
  5. How a bowling-pin machine resets.
  6. How a vending machine spots a fake coin.
  7. How airport baggage finds your plane.
  8. How a roller-coaster brakes without power.
  9. How a self-checkout weighs your shopping.
  10. How a revolving door stops wind.

  (Some of these overlap with what-ifs; a crossover format is possible.)

## 8. Mini documentaries

- **Reference channels [V]:**

| channel | recent median |
|---|---|
| LEMMiNO | long 6.4M (rare uploads) |
| fern | long 4.75M |
| Nexpo | long 3.75M |
| Johnny Harris | long 3.65M, Shorts 117k |
| Wendigoon | long 2.7M (~2 h videos) |
| Barely Sociable | long 2.1M |

- **Structures:** a mystery or investigation, slow-burn, 20–60 min, strong narration and original motion graphics;
  few or no Shorts.
- **Common topics:** internet mysteries, scams, crime, geopolitics, unexplained events.
- **Competition [E]:** a very high bar (writing, research, months per video), but huge rewards.
- **Production:** weeks of research and scripting per video; heavy motion design.
- **Fit:** low now. Our pipeline is built for Shorts.
- **Cost [E]:** mostly human time. A long-form narration costs ~15–30k ElevenLabs characters.
- **Automation [E]:** low (the research and the authorial voice are the product).
- **Shorts / long:** long-form only.
- **Copyright / monetisation:** fair-use footage, defamation risk in crime/scam stories, careful sourcing.
- **Ten original ideas:**
  1. The town that moved a whole church on rollers.
  2. The lighthouse keepers who vanished (Flannan Isles, 1900).
  3. The internet's longest-running anonymous puzzle hunts.
  4. The ghost ships of the Baltic.
  5. The village that's half underwater every spring.
  6. The forgotten theme parks of Europe.
  7. The mystery of the Pacific garbage-patch "islands".
  8. The bunkers under a city's car parks.
  9. How a fake country sold passports.
  10. The radio station that only broadcasts numbers.

---

## Oddball Films (the user's new reference): what could and could not be studied

- **Verified [V]:**
  - The channel has **8 public Shorts and no long videos**, with recent views of 1.1k–21k. "What Happens If You…"
    titles: waterslide (×2 uploads), chewing gum, bowling ball return, holding in a fart, diving after luggage,
    pressing the elevator button, where poop goes.
  - Our "Storytelling_Reference" recording (R2) is a montage of its videos.
- **Not possible:**
  - "At least 10 complete videos": only 8 exist.
  - None could be opened (YouTube's bot check), so there was no complete viewing, audio or ending.
- **What we can say:** the R2 recording (frame by frame, see `channel2/references/REFERENCE_ANALYSIS.md`) and the
  8 thumbnails, which are mid-video frames, show these techniques:
  - The hook is the predicament itself at frame 0.
  - A single, functional set per premise: a conveyor, a slide tube, a bowling return, a multi-level baggage
    system.
  - Cutaways show the invisible (the inside of the stomach).
  - Rule signs ("CARS ONLY").
  - Counters for time ("DAY 569 → 2,555").
  - "Meanwhile," cuts to other people affected.
  - A freeze frame + "Well," before the answer.
  - A rewind effect.
  - Bright flat vector art; one palette per premise.
- **Performance [V]:** a young, small channel. Its techniques are strong, but its numbers don't prove the format
  yet. Zack D. Films is the proven version of the same territory (4.35M recent Shorts median).

## Recommended order (when the user decides to expand) [E]

1. Make Channel 2 (the hero, what-if/survival comedy-adventure) reliably entertaining first.
2. Shared infrastructure already exists: artgen, animatic builder, voice, captions, sound, Telegram approvals, cost
   controls. Each new channel adds only its own narrator, look, creative guide and audience.
3. The most compatible next niches:
   - **strange history** (stills + research; the hero could cross over);
   - **animated horror** (Episode 001's dark pipeline already exists).
4. Then business stories (best long-form RPM, research-heavy).
5. Engineering and mini-documentaries need long-form craft we don't have yet.

## Sources

- Verified channel data: `research/channel_stats_2026-12-07.json` (YouTube public listings, 2026-12-07).
- Policy and money:
  - YouTube monetisation policies (support.google.com/youtube/answer/1311392);
  - inauthentic-content clarification, July 2026 (techcrunch.com/2026/07/20/youtube-clarifies-policies-around-ai-slop-and-upsetting-videos/;
    tubefilter.com/2026/07/13/youtube-inauthentic-content-monetization-policy-update/);
  - disclosure of altered or synthetic content (support.google.com/youtube/answer/14328491);
  - Shorts RPM ranges [E] (vidiq.com/blog/post/youtube-shorts-monetization/; influencermarketinghub.com/youtube-shorts-rpm/).
