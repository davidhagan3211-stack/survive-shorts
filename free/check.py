"""Check a story plan: python free/check.py free/stories/<name>

Prints every problem (one per line) and "N problem(s)" last; exit code 1 if there are any. Rules: free/PLAN_GUIDE.md.
Without the voice it checks the script, the plan and the story rules on a stand-in timing (2.4 s per sentence).
With the voice (vo.mp3 + words.json) it uses the real timing and also checks the framing of every beat: the hero on
screen, not under a time badge, not down in the captions, signs fully inside the frame, the key object on screen.

The house rules it enforces (see PLAN_GUIDE.md "Story rules"):
  mute test        every sentence changes something on screen; a story_map says what each sentence is for
  constant motion  the camera moves at least every 2 sentences, the hero is never idle for 3 in a row
  varied shots     4+ different kinds of shot, never the same shot twice in a row
  key object       key_object (prop ids) + key_word: in the title, said 3+ times, on screen most of the video
  weather          a sentence about a storm = a stormy sky (never sunny) + storm weather; night/sunset/dawn words
                   and badges match the sky
  text in frame    every sign fully inside the frame whenever it is on screen
  badges           points in time (HOUR 3, NOON, NIGHT, DAY 2), counting one way only, matching the script
  named objects    every object the script names is drawn as THAT object (no stand-ins) and is on screen when said
  captions         2-4 word chunks that read on their own: never one word, never ending on "the", "of"...
  hero size        the hero fills 1/3+ of the frame height most of the time; small (wide) shots only briefly
  ending           the last sentence ends on movement (a reaction, an action, a zoom), never a long still shot
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from engine import biomes, props as PR  # noqa: E402
from engine.director import SHOTS  # noqa: E402
from engine import fx as FXW  # noqa: E402
from engine.fx import LIFE, WEATHER_N  # noqa: E402
from engine.rig import FACES  # noqa: E402

ACTS = {"idle", "walk", "run", "climb", "hop", "panic", "wave", "cheer", "torch", "torchwave", "dip", "dangle", "wrap",
        "scared", "shock", "worried", "relieved", "sad", "point", "shiver", "crouch", "look", "float", "swim", "sit",
        "thumbs", "tie", "pull", "cover", "crawl", "hug", "tired", "hugsit"}
TAGS = {"whispers", "gasps", "nervously", "excited", "panicking", "hopeful", "shouting", "tense, whispering",
        "determined", "laughs", "triumphant", "deadpan", "sighs", "screams", "relieved", "suspenseful", "tense",
        "whispering", "nervous", "scared", "sad", "curious", "sarcastic", "dramatic", "shocked", "panicked"}
ACTOR_POINTS = {"head", "top", "neck", "hip", "belt_c", "belt_r", "hand_l", "hand_r", "foot_l", "foot_r", "feet_c",
                "held_top", "box", "sh_l", "sh_r", "el_l", "el_r", "knee_l", "knee_r"}
NOT_ROPE = {"head", "top", "neck"}
TIME_JUMP = re.compile(
    r"\b(by (hour|day|noon|sunset|sunrise|nightfall|midnight|morning|night|dawn|dusk|lunch|then|the (next|second|third))"
    r"|at (noon|midnight|dawn|dusk|sunset|sunrise|night|hour)|(hours?|minutes?|days?|weeks?|seconds?) later"
    r"|that (night|evening|morning|afternoon)|next (morning|day|night)|day (one|two|three|four|five|six|seven|\d+)"
    r"|hour (one|two|three|four|five|six|\d+)|the next day|on day|after (an hour|a day|two|three|ten))\b", re.I)
STATE = {"feet": {"shoes", "bare", "wrapped"}, "backpack": {"back", "hand", "none"}}
LENGTHS = {   # words, sentences, voice seconds, pop words, badges
    "short": dict(words=(56, 68), sents=(10, 14), secs=(26, 34), pops=4, badges=2),
    "long": dict(words=(95, 130), sents=(16, 26), secs=(44, 62), pops=6, badges=3),
}
ROLES = {"setup", "problem", "reaction", "clue", "help", "turn", "twist", "payoff"}
STORM_W = re.compile(r"\b(storms?|sandstorm|blizzard|hurricane|tornado|thunder\w*|lightning|monsoon|typhoon|gales?|rain\w*)\b", re.I)
CALM_W = re.compile(r"\b(passed|ended|over|cleared|stopped|calm\w*|gone|weakened|died down|after)\b", re.I)
NIGHT_W = re.compile(r"\b(night|midnight|dark|moon|stars)\b", re.I)
DUSK_W = re.compile(r"\b(sunset|dusk)\b", re.I)
DAY_W = re.compile(r"\b(noon|morning|sunrise|dawn|midday|sunny)\b", re.I)
NUMW = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen "
                                   "fourteen fifteen sixteen seventeen eighteen nineteen twenty".split())}
NUMW.update({"thirty": 30, "forty": 40, "fifty": 50, "hundred": 100})
PHASE = {"DAWN": 6, "SUNRISE": 6, "MORNING": 8, "NOON": 12, "MIDDAY": 12, "AFTERNOON": 15, "SUNSET": 19, "DUSK": 19,
         "EVENING": 20, "NIGHT": 22, "MIDNIGHT": 24}
UNIT_H = {"MINUTE": 1 / 60, "HOUR": 1, "DAY": 24, "WEEK": 168}
# Objects a script may name -> the prop types that ARE that object (no stand-ins: a car is never a snowplow).
OBJECTS = {
    "flashlights?": {"flashlight"}, "tents?": {"tent"}, "snow ?plows?|snow ?ploughs?|plows?|ploughs?": {"snowplow"},
    "cars?": {"car"}, "helicopters?|choppers?": {"helicopter"}, "rafts?": {"raft"}, "sharks?": {"shark_fin"},
    "palm trees?|palms?": {"palm_tree"}, "cactus|cacti|cactuses": {"cactus"}, "icebergs?": {"iceberg"},
    "igloos?": {"igloo"}, "rockets?": {"rocket"}, "crates?|boxes": {"crate"}, "ladders?": {"ladder"},
    "signs?|signposts?": {"sign"}, "boulders?": {"boulder"}, "trees?": {"tree", "palm_tree"},
    "lamp ?posts?|street ?lights?": {"lamp_post"}, "satellites?": {"satellite"}, "lifebuoys?|life rings?": {"lifebuoy"},
    "fishing rods?|rods?|poles?|sticks?": {"pole"}, "frying pans?|pans?": {"pan"},
    "string|yarn": {"yarn", "string", "tangle"}, "ropes?": {"rope", "string"}, "fox|foxes": {"fox"},
    "footprints?|tracks": {"footprints"}, "dunes?": {"dune"}, "roads?": {"road"},
    "campfires?|bonfires?": {"campfire"}, "fires?|flames?": {"campfire", "flame"},
    "wall of sand|sand wall": {"storm_wall"},
}
# Things scripts like to name that the engine can't draw yet: build the prop first (props.py) or change the line.
NO_PROP = ("phones?|smartphones?|knife|knives|boats?|ships?|trucks?|lorry|lorries|planes?|airplanes?|jets?|bears?|"
           "wolf|wolves|dogs?|cats?|horses?|snakes?|spiders?|maps?|compass(es)?|radios?|mirrors?|bottles?|blankets?|"
           "umbrellas?|kites?|drones?|bikes?|bicycles?|trains?|buses|tractors?|sleds?|sledges?|skis?|axes?|hammers?|"
           "lighters?|matches|whistles?|cameras?|laptops?|torch(es)?|buckets?|shovels?|candles?|lanterns?|"
           "binoculars|parachutes?|balloons?|kayaks?|canoes?|surfboards?|jetpacks?")


def num(word):
    word = word.lower().strip(",.!?")
    if word.isdigit():
        return int(word)
    parts = word.split("-")
    if all(p in NUMW for p in parts):
        return sum(NUMW[p] for p in parts)
    return None


def badge_time(text, prev):
    """Badge -> hours since the start (start = day 1, 8 am), or None if it is not a point in time."""
    t = text.upper().strip(" !.")
    if t in PHASE:
        day = int(max(prev, 0) // 24)
        v = day * 24 + PHASE[t]
        return v + 24 if v <= prev else v
    m = re.fullmatch(r"(MINUTE|HOUR|DAY|WEEK) (\d+)", t)
    if m:
        n = int(m.group(2))
        return 8 + n / 60 if m.group(1) == "MINUTE" else 8 + n if m.group(1) == "HOUR" else (n - 1) * UNIT_H[m.group(1)] + 8
    return None


def plain(voice_text):
    return re.sub(r"\[[^\]]*\]\s*", "", voice_text).strip()


def sentences(voice_text):
    """Same rule as free/voice.py: a sentence ends at . ! ? (not "...") before a word that starts with a capital."""
    toks = plain(voice_text).split()
    out, cur = [], []
    for i, tok in enumerate(toks):
        cur.append(tok)
        nxt = toks[i + 1] if i + 1 < len(toks) else ""
        nxt_cap = nxt.lstrip("\"'(")[:1].isupper()
        if (re.search(r"[.!?][\"')]*$", tok) and not tok.rstrip("\"')").endswith("...") and (nxt_cap or not nxt)) or not nxt:
            out.append(" ".join(cur))
            cur = []
    return out


def words(text):
    return [w for w in text.split() if re.search(r"[A-Za-z0-9]", w)]


def check(folder):
    folder = Path(folder)
    p = json.loads((folder / "plan.json").read_text())
    bad = []

    def need(cond, msg):
        if not cond:
            bad.append(msg)

    # ---- the script ----
    title = p.get("title_text", "")
    need(title.upper() == title and title.startswith("WOULD YOU SURVIVE") and title.endswith("?")
         and 5 <= len(words(title)) <= 8, f'title_text must be "WOULD YOU SURVIVE ...?", ALL CAPS, 5-8 words: {title!r}')
    vt = p.get("voice_text", "")
    for tag in re.findall(r"\[([^\]]*)\]", vt):
        need(tag.strip().lower() in TAGS, f"unknown voice tag [{tag}] (see PLAN_GUIDE.md)")
    S = sentences(vt)
    n = len(S)
    nw = len(words(plain(vt)))
    size = p.get("length", "short")
    need(size in LENGTHS, f'length must be "short" (30 s, the bot) or "long" (45-60 s), got {size!r}')
    LN = LENGTHS.get(size, LENGTHS["short"])
    need(LN["words"][0] <= nw <= LN["words"][1], f"script has {nw} words ({LN['words'][0]}-{LN['words'][1]} for a "
         f"{size} video: the voice speaks ~128 words/min)")
    need(LN["sents"][0] <= n <= LN["sents"][1], f"script has {n} sentences ({LN['sents'][0]}-{LN['sents'][1]})")
    for i, s in enumerate(S):
        need(len(words(s)) <= 12, f"sentence {i} has {len(words(s))} words (12 max): {s!r}")
    need(len(TIME_JUMP.findall(plain(vt))) >= 2, "fewer than 2 time jumps (By hour three, / At noon, / That night, ...)")
    actors = p.get("actors", {})
    need(1 <= len(actors) <= 2, "1-2 actors")
    hero = next(iter(actors), None)
    name = (p.get("hero_name") or (hero or "")).strip()
    need(bool(S) and name and name.lower() in S[0].lower(), f"sentence 0 must name the hero ({name!r}): {S[0] if S else ''!r}")

    # ---- the plan ----
    def beat_ok(k, where):
        ok = isinstance(k, list) and len(k) >= 3 and isinstance(k[0], int) and 0 <= k[0] <= n and \
            isinstance(k[1], (int, float)) and -0.5 <= k[1] <= 6
        need(ok, f"{where}: bad key {str(k)[:70]} (want [beat 0-{n}, offset 0-6, value])")
        return ok

    biome = p.get("biome")
    need(biome in biomes.BIOMES, f"biome {biome!r} is not one of {sorted(biomes.BIOMES)}")
    ids = set(actors)
    prop_points = {}
    for pr in p.get("props", []):
        t = pr.get("type")
        if t in ("rope", "string"):
            prop_points[pr.get("id")] = {"box", "mid", "end"}
            for k in pr.get("track", []):
                beat_ok(k, f"{t} {pr.get('id')}")
            continue
        need(t in PR.PROPS, f"prop {pr.get('id')!r}: unknown type {t!r}")
        if t in PR.PROPS:
            prop_points[pr.get("id")] = set(PR.PROPS[t](None, None, 0, {"x": 0, "y": 0})) | {"box"}
        for k in pr.get("track", []):
            beat_ok(k, f"prop {pr.get('id')}")
    ids |= set(prop_points)

    def anchor_ok(ref, where):
        if isinstance(ref, list) and len(ref) == 2:
            return True
        aid, _, pt = str(ref).partition(".")
        if aid in actors:
            ok = not pt or pt in ACTOR_POINTS
        else:
            ok = aid in prop_points and (not pt or pt in prop_points[aid])
        need(ok, f"{where}: unknown anchor {ref!r}")
        return ok

    for pr in p.get("props", []):
        if pr.get("attach"):
            anchor_ok(pr["attach"], f"prop {pr.get('id')} attach")
        if pr.get("type") in ("rope", "string"):
            for end in ("from", "to"):
                anchor_ok(pr.get(end), f"{pr['type']} {end}")
                need(str(pr.get(end, "")).partition(".")[2] not in NOT_ROPE,
                     f"{pr['type']} {end} {pr.get(end)!r}: never to a head/top/neck (looks like a hanging): use belt_r or a hand")
            for v in pr.get("via", []):
                anchor_ok(v, f"{pr['type']} via")
    for aid, a in actors.items():
        for k in a.get("track", []):
            beat_ok(k, f"{aid} track")
        for k in a.get("act", []):
            if beat_ok(k, f"{aid} act"):
                need(k[2] in ACTS, f"{aid}: unknown action {k[2]!r}")
        for k in a.get("face", []):
            if beat_ok(k, f"{aid} face"):
                need(k[2] in FACES, f"{aid}: unknown face {k[2]!r}")
        for k in a.get("state", []):
            if beat_ok(k, f"{aid} state"):
                for f, v in k[2].items():
                    if f in STATE:
                        need(v in STATE[f], f"{aid} state {f}={v!r} (one of {sorted(STATE[f])})")
        need(len({k[2] for k in a.get("act", [])}) >= (5 if aid == hero else 1), f"{aid}: use more different actions")
    cam = p.get("camera", [])
    need(bool(cam) and cam[0][:2] == [0, 0] and cam[0][2].get("shot") == "cover",
         'camera must start with [0, 0, {"shot": "cover", "on": "<hero>"}] (frame 0 is the thumbnail)')
    for k in cam:
        if beat_ok(k, "camera"):
            s = k[2]
            if "frame" in s:
                for i in s["frame"]:
                    need(i in ids, f"camera frame: unknown id {i!r}")
            elif "zoom" not in s:
                need(s.get("shot") in SHOTS, f"camera: unknown shot {s.get('shot')!r} ({sorted(SHOTS)})")
                need(s.get("on") in actors, f"camera: shot must be 'on' an actor, got {s.get('on')!r}")
    for k in p.get("sky", []) + p.get("env", []):
        beat_ok(k, "sky/env")
    for k in p.get("weather", []):
        if beat_ok(k, "weather"):
            need(k[2] is None or k[2] in WEATHER_N, f"weather {k[2]!r} unknown")
    badges = p.get("badges", [])
    for k in badges:
        beat_ok(k, "badges")
    need(len(badges) >= LN["badges"], f"add {LN['badges']}+ time badges (badges: [[beat, 0, \"HOUR 3\"], ...])")
    pops = 0
    for k in p.get("fx", []):
        if not beat_ok(k, "fx"):
            continue
        e = k[2]
        tp = e.get("type")
        need(tp in {"shake", "pop", "burst", "emit", "flash", "card"}, f"fx: unknown type {tp!r}")
        if tp in ("pop", "burst", "emit"):
            anchor_ok(e.get("on"), f"fx {tp}")
        if tp in ("burst", "emit"):
            need(e.get("kind") in LIFE, f"fx {tp}: unknown kind {e.get('kind')!r} ({sorted(LIFE)})")
        if tp == "emit" and "until" in e:
            need(isinstance(e["until"], list) and 0 <= e["until"][0] <= n, f"fx emit until {e['until']!r}")
        if tp == "pop":
            pops += 1
            need(1 <= len(str(e.get("text", "")).split()) <= 3, f"pop text {e.get('text')!r}: 1-3 words")
    need(pops >= LN["pops"], f"only {pops} pop words: add {LN['pops']}+ on the big moments")
    if bad:
        return bad
    bad += story_rules(folder, p, S, n, hero, actors)
    bad += object_rules(folder, p, S, n)

    # ---- framing (needs the voice) ----
    if not bad and (folder / "words.json").exists() and (folder / "vo.mp3").exists():
        from engine.director import Story
        st = Story(folder)
        nb = len(st.beats)
        lo, hi = LN["secs"]
        if not lo <= st.vo_len <= hi:
            bad.append(f"the voice is {st.vo_len:.1f} s ({lo}-{hi}): cut or add words, then remake it with free/voice.py --redo")
        if nb != n:
            bad.append(f"the voice has {nb} sentences but the script has {n}: check the punctuation")
        badge_times = st.badges
        for b in range(min(nb, n)):
            t0 = st.beats[b]
            t1 = st.beats[b + 1] if b + 1 < nb else st.total
            for t in (t0 + 0.75 * (t1 - t0),):
                env, anchors, *_ = st.scene(t)
                camk = [k for k in st.cam_keys if k[0] <= t][-1][1]
                c = st.camera(t, anchors)
                g = anchors.get(hero)
                if not g or g["box"][3] < 0:
                    continue
                hx, hy = c.screen(*g["head"])
                r = 104 * c.z
                close_feet = camk.get("shot") == "feet" or camk.get("zoom_k", 1) > 1.3
                if not close_feet and not (-r < hx < 1080 + r and -r < hy < 1920 + r) and \
                        (camk.get("on") == hero or hero in camk.get("frame", [])):
                    bad.append(f"beat {b}: the camera is on {hero} but {hero} is off screen")
                showing = any(0 <= t - kt < 2.6 for kt, _ in badge_times)
                if showing and not close_feet and hy - r < 320 and hy + r > 150:
                    bad.append(f"beat {b}: {hero}'s head is under the time badge (move the camera: more 'dy' or zoom out)")
                if not close_feet and hy - r > 1380:
                    bad.append(f"beat {b}: {hero}'s head is down in the captions (frame higher)")
        bad += screen_rules(st, p, hero, min(nb, n))
        bad += voice_rules(st, p, S, hero, min(nb, n))
    return bad


def story_rules(folder, p, S, n, hero, actors):
    """The house rules that need times: on a stand-in timing if there is no voice yet (2.4 s a sentence)."""
    bad = []

    def need(cond, msg):
        if not cond:
            bad.append(msg)

    # -- mute test: every sentence is for something, and changes something on screen
    sm = p.get("story_map", [])
    need(len(sm) == n and all(r in ROLES for r in sm),
         f"story_map: one role per sentence ({n}), each one of {sorted(ROLES)} (every event must matter)")
    if len(sm) == n:
        need("problem" in sm and ("help" in sm or "turn" in sm) and sm[-1] in ("payoff", "twist"),
             "story_map needs a problem, a help/turn and must end on a payoff or twist")
    keyed = set()
    for a in actors.values():
        for f in ("track", "act", "face", "state"):
            keyed |= {k[0] for k in a.get(f, [])}
    for pr in p.get("props", []):
        keyed |= {k[0] for k in pr.get("track", [])}
    for f in ("camera", "fx", "sky", "env", "weather", "badges"):
        keyed |= {k[0] for k in p.get(f, [])}
    for b in range(n):
        need(b in keyed, f"beat {b} changes nothing on screen (mute test: '{S[b]}' must be shown, not just said)")
    # -- constant movement + varied shots
    cam = p.get("camera", [])
    cb = sorted({k[0] for k in cam})
    for b in range(n - 2):
        need(any(b <= x <= b + 2 for x in cb), f"beats {b}-{b + 2}: the camera never moves (move it every 1-2 beats)")
    kinds = set()
    for k in cam:
        sp = k[2]
        kinds.add("frame" if "frame" in sp else "point" if "zoom" in sp else sp.get("shot"))
    need(len(kinds) >= 4, f"only {len(kinds)} kinds of shot ({sorted(map(str, kinds))}): mix 4+ (wide, close, feet, low, "
         "frame, medium...)")
    for a_, b_ in zip(cam, cam[1:]):
        need(a_[2] != b_[2], f"camera {a_[:2]} and {b_[:2]}: the same shot twice in a row")
    acts = actors.get(hero, {}).get("act", [])
    run = 0
    for b in range(n):
        cur = [k[2] for k in acts if (k[0], k[1]) <= (b, 0.9)]
        idle = (cur[-1] if cur else "idle") == "idle" and not any(k[0] == b for k in acts)
        run = run + 1 if idle else 0
        need(run < 3, f"beat {b}: {hero} has been idle for 3 sentences (give them an action)")
    # -- key object
    ko, kw = p.get("key_object") or [], (p.get("key_word") or "").lower()
    ids = {pr.get("id") for pr in p.get("props", [])}
    need(bool(ko) and all(i in ids for i in ko) and bool(kw),
         'set "key_object": [prop ids] and "key_word" (the object the whole story turns on)')
    if kw:
        need(kw in p.get("title_text", "").lower(), f"key_word {kw!r} must be in the title")
        said = sum(1 for x in S if kw in x.lower())
        need(said >= (3 if p.get("length") == "long" else 2), f"key_word {kw!r} is said in only {said} sentence(s)")
    # -- weather and time of day match the words
    from engine.director import Story
    st = Story(folder, fake=n)
    for b in range(n):
        t = (st.beats[b] + (st.beats[b + 1] if b + 1 < n else st.total)) / 2
        sk = st.sky.at(t)
        wx = st.weather.at(t)[0]
        if STORM_W.search(S[b]) and not CALM_W.search(S[b]):
            need(sk["storm"] >= 0.5, f"beat {b} talks about a storm but the sky is not stormy (sky storm {sk['storm']:.1f}): "
                 "add [b, 0, {\"storm\": 0.8-1.2}] to sky; storms are never sunny")
        if sk["storm"] >= 0.5:
            need(wx in FXW.STORMY, f"beat {b}: stormy sky but weather is {wx!r} (use sandstorm / rain / snow / blizzard)")
        if NIGHT_W.search(S[b]):
            need(sk["tod"] >= 1.5, f"beat {b} says night/dark but the sky is not night (tod {sk['tod']:.1f}, want 2)")
        if DUSK_W.search(S[b]):
            need(0.6 <= sk["tod"] <= 1.6, f"beat {b} says sunset but tod is {sk['tod']:.1f} (want ~1)")
        near = " ".join(S[max(0, b - 1):b + 2])
        if 0.45 < sk["tod"] < 1.55 and not re.search(r"\b(sunset|dusk|evening|dawn|sunrise|night|morning)\b", near, re.I):
            need(False, f"beat {b}: the sky is half-way to sunset (tod {sk['tod']:.1f}: a pink/muddy tint) but the "
                 "script doesn't say sunset/dawn here: put the tod change right on the time-jump sentence")
        if DAY_W.search(S[b]) and not NIGHT_W.search(S[b]):
            need(sk["tod"] <= 1.2, f"beat {b} says morning/noon/dawn but tod is {sk['tod']:.1f} (want 0-1)")
    if STORM_W.search(p.get("title_text", "")):
        st0 = st.sky.at(0.0)["storm"]
        walls = [pr for pr in p.get("props", []) if pr.get("type") == "storm_wall"]
        _, anchors, *_ = st.scene(0.0)
        c = st.camera(0.0, anchors)
        on0 = False
        for pr in walls:
            if pr["id"] in anchors:
                x0, y0, x1, y1 = anchors[pr["id"]]["box"]
                (a, bb), (cc, dd) = c.screen(x0, y0), c.screen(x1, y1)
                on0 = on0 or (cc > 150 and a < 930)
        need(st0 >= 0.5 or on0, "the title promises a storm: frame 0 (the thumbnail) must show it (sky storm >= 0.5 or a "
             "storm_wall prop on screen)")
    # -- time badges: points in time, one direction, matching the script and the sky
    prev = 7.99
    for b, o, text in p.get("badges", []):
        tv = badge_time(text, prev)
        if tv is None:
            bad.append(f"badge {text!r}: use a point in time (HOUR 3, NOON, SUNSET, NIGHT, DAWN, DAY 2, WEEK 2), not a "
                       "duration or countdown")
            continue
        need(tv > prev, f"badge {text!r} goes back in time: badges must count forwards (one clear direction)")
        prev = tv
        if b < n:
            for m in re.finditer(r"\b(minute|hour|day|week)s? ([a-z0-9-]+)", S[b], re.I):
                v = num(m.group(2))
                if v is not None:
                    need(text.upper() == f"{m.group(1).upper()} {v}",
                         f"badge {text!r} at beat {b} must match the script ({m.group(0)!r} -> \"{m.group(1).upper()} {v}\")")
        sk = st.sky.at(st.T([b, o]) + 0.6)
        u = text.upper().strip(" !.")
        if u in ("NIGHT", "MIDNIGHT"):
            need(sk["tod"] >= 1.5, f"badge {text!r}: the sky must be night (tod 2) by then")
        if u in ("SUNSET", "DUSK", "EVENING"):
            need(0.6 <= sk["tod"] <= 1.7, f"badge {text!r}: the sky must be sunset (tod ~1)")
        if u in ("NOON", "MORNING", "MIDDAY", "AFTERNOON"):
            need(sk["tod"] <= 0.6, f"badge {text!r}: the sky must be day (tod 0)")
    return bad


def named_objects(text):
    """[(word, accepted prop types)] for every object named in the text, and [words] the engine can't draw."""
    found, missing = [], []
    for pat, types in OBJECTS.items():
        for m in re.finditer(r"\b(" + pat + r")\b", text, re.I):
            found.append((m.group(1).lower(), types))
    for m in re.finditer(r"\b(" + NO_PROP + r")\b", text, re.I):
        missing.append(m.group(1).lower())
    return found, missing


def object_rules(folder, p, S, n):
    """No stand-ins: every object the title or a sentence names exists as that kind of prop and is shown in that
    beat (the title's objects in frame 0)."""
    from engine.director import Story
    bad = []
    st = Story(folder, fake=n)
    props_ = p.get("props", [])
    for b, text in [(-1, p.get("title_text", ""))] + list(enumerate(S)):
        found, missing = named_objects(text)
        where = "the title" if b < 0 else f"sentence {b}"
        for w in missing:
            bad.append(f"{where} names a {w!r} but the engine can't draw one: build the prop first (free/engine/props.py)"
                       " or change the sentence (no stand-ins)")
        for w, types in found:
            mine = [pr for pr in props_ if pr.get("type") in types]
            if not mine:
                swapped = [pr["id"] for pr in props_ if w.rstrip("s") in pr.get("id", "").lower()]
                bad.append(f"{where} names a {w!r} but no prop of type {sorted(types)} is in the plan"
                           + (f" ({swapped} is a stand-in: not allowed)" if swapped else ""))
                continue
            if b < 0:
                ts = [0.0]
            else:
                t0 = st.beats[b]
                t1 = st.beats[b + 1] if b + 1 < n else st.total
                ts = [t0 + u * (t1 - t0) for u in (0.1, 0.4, 0.7, 0.95)]
            shown = False
            for t in ts:
                _, anchors, *_ = st.scene(t)
                shown = shown or any(pr["id"] in anchors for pr in mine)
            if not shown:
                bad.append(f"{where} names a {w!r}: show a {sorted(types)[0]} prop in that beat ({'frame 0' if b < 0 else 'show it'})")
    return bad


def voice_rules(st, p, S, hero, nb):
    """With the real timing: captions, the hero's size, the ending, and named objects actually on screen."""
    from engine.director import caption_chunks, WEAK
    bad = []
    for g in caption_chunks(st.words):
        txt = " ".join(w["w"] for w in g)
        if len(g) < 2 or len(g) > 4:
            bad.append(f"caption {txt!r}: {len(g)} word(s) (2-4): reword the sentence so it splits into phrases")
        elif g[-1]["w"].lower() in WEAK and not g[-1]["end"]:
            bad.append(f"caption {txt!r} ends on {g[-1]['w']!r}: reword so each caption reads on its own")
    # hero size: standing height on screen = 630 world units * zoom; 1/3 of the frame = 640 px
    small_run, worst, big, seen = 0.0, 0.0, 0, 0
    t, step = 1.6, 0.2
    while t < st.total - 0.1:
        _, anchors, *_ = st.scene(t)
        if hero in anchors:
            c = st.camera(t, anchors)
            seen += 1
            if 630 * c.z >= 620:
                big += 1
                small_run = 0.0
            else:
                small_run += step
                worst = max(worst, small_run)
        else:
            small_run = 0.0
        t += step
    if seen and big < 0.7 * seen:
        bad.append(f"{hero} fills 1/3 of the frame height in only {100 * big // seen}% of the video (want 70%+): use "
                   "close / medium / full / cover shots, frame shots with min 1.0, wide or low only for a moment")
    if worst > 2.05:
        bad.append(f"a wide shot keeps {hero} small for {worst:.1f} s (2 s max): cut back in closer sooner")
    # the ending moves: something starts in the last sentence after it begins, and keeps going to the end
    last = nb - 1
    t_last = st.beats[last]
    acts = p["actors"].get(hero, {})
    react = [k for f in ("act", "face", "track") for k in acts.get(f, []) if k[0] == last and k[1] >= 0.2]
    react += [k for pr in p.get("props", []) for k in pr.get("track", []) if k[0] == last and k[1] >= 0.2]
    cams = [k for k in p.get("camera", []) if k[0] == last]
    if not react or not cams:
        bad.append(f"the ending (sentence {last}) needs a reaction or action after it starts (an act/face/prop key "
                   "with offset 0.2+) AND a camera move: never end on a still shot")
    else:
        end_change = max(st.T(k) + (k[3] if len(k) > 3 else 0.6) for k in cams)
        end_change = max(end_change, max(st.T(k) for k in react))
        if end_change < st.total - 2.2:
            bad.append(f"the picture stops changing {st.total - end_change:.1f} s before the end: put the last reaction /"
                       " camera move later in the final sentence")
    # named objects visible on screen when they are said
    for b in range(nb):
        found, _ = named_objects(S[b])
        if not found or re.search(r"\b(no|gone|missing|vanished|lost|without|disappeared|nowhere)\b", S[b], re.I):
            continue                                       # "his car was gone": it is meant to be absent
        t0 = st.beats[b]
        t1 = st.beats[b + 1] if b + 1 < nb else st.total
        for w, types in found:
            ids = [pr["id"] for pr in p.get("props", []) if pr.get("type") in types]
            on = False
            for u in (0.2, 0.5, 0.8):
                t = t0 + u * (t1 - t0)
                _, anchors, *_ = st.scene(t)
                c = st.camera(t, anchors)
                for i in ids:
                    if i in anchors:
                        x0, y0, x1, y1 = anchors[i]["box"]
                        (a, bb), (cc, dd) = c.screen(x0, y0), c.screen(x1, y1)
                        on = on or (cc > 60 and a < 1020 and dd > 60 and bb < 1860)
            if not on:
                bad.append(f"beat {b} says {w!r} but no {sorted(types)[0]} is on screen then (frame it)")
    return bad


def screen_rules(st, p, hero, nb):
    """With the real timing: signs fully inside the frame, the key object on screen most of the time."""
    bad = []
    signs = [pr["id"] for pr in p.get("props", []) if pr.get("type") == "sign"]
    ko = p.get("key_object") or []
    seen = 0
    flagged = set()
    for b in range(nb):
        t0 = st.beats[b]
        t1 = st.beats[b + 1] if b + 1 < nb else st.total
        hit = False
        for u in (0.15, 0.5, 0.85):
            t = t0 + u * (t1 - t0)
            env, anchors, *_ = st.scene(t)
            c = st.camera(t, anchors)
            for sid in signs:
                if sid in anchors and (b, sid) not in flagged:
                    x0, y0, x1, y1 = anchors[sid]["box"]
                    (a, bb), (cc, dd) = c.screen(x0, y0), c.screen(x1, y1)
                    visible = cc > 0 and a < 1080 and dd > 0 and bb < 1920
                    inside = a >= 0 and cc <= 1080 and bb >= 0 and dd <= 1920
                    if visible and not inside:
                        flagged.add((b, sid))
                        bad.append(f"beat {b}: sign {sid!r} is cut off by the frame edge (move the camera or the sign: "
                                   "all text must be fully inside the frame)")
            for i in ko:
                if i in anchors:
                    x0, y0, x1, y1 = anchors[i]["box"]
                    (a, bb), (cc, dd) = c.screen(x0, y0), c.screen(x1, y1)
                    if cc > 40 and a < 1040 and dd > 40 and bb < 1880:
                        hit = True
        seen += hit
    if ko and seen < 0.6 * nb:
        bad.append(f"the key object ({', '.join(ko)}) is on screen in only {seen}/{nb} beats (want 60%+): it is the "
                   "centre of the story, keep it in the picture")
    return bad


def main():
    bad = check(sys.argv[1])
    for b in bad:
        print("- " + b)
    print(f"{len(bad)} problem(s)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
