"""Check a story plan: python free/check.py free/stories/<name>

Prints every problem (one per line) and "N problem(s)" last; exit code 1 if there are any. Rules: free/PLAN_GUIDE.md.
Without the voice it checks the script and the plan. With the voice (vo.mp3 + words.json) it also checks the
framing of every beat: the hero on screen, not under a time badge, not down in the captions.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from engine import biomes, props as PR  # noqa: E402
from engine.director import SHOTS  # noqa: E402
from engine.fx import LIFE, WEATHER_N  # noqa: E402
from engine.rig import FACES  # noqa: E402

ACTS = {"idle", "walk", "run", "climb", "hop", "panic", "wave", "cheer", "torch", "torchwave", "dip", "dangle", "wrap",
        "scared", "shock", "worried", "relieved", "sad", "point", "shiver", "crouch", "look", "float", "swim", "sit"}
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
    need(56 <= nw <= 68, f"script has {nw} words (56-68: the voice speaks ~128 words/min, so that is ~30 s)")
    need(10 <= n <= 14, f"script has {n} sentences (10-14)")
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
        if t == "rope":
            prop_points[pr.get("id")] = set()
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
        if pr.get("type") == "rope":
            for end in ("from", "to"):
                anchor_ok(pr.get(end), f"rope {end}")
                need(str(pr.get(end, "")).partition(".")[2] not in NOT_ROPE,
                     f"rope {end} {pr.get(end)!r}: never to a head/top/neck (looks like a hanging): use belt_r or a hand")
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
    need(len(badges) >= 2, "add 2+ time badges (badges: [[beat, 0, \"HOUR 3\"], ...])")
    pops = 0
    for k in p.get("fx", []):
        if not beat_ok(k, "fx"):
            continue
        e = k[2]
        tp = e.get("type")
        need(tp in {"shake", "pop", "burst", "emit", "flash"}, f"fx: unknown type {tp!r}")
        if tp in ("pop", "burst", "emit"):
            anchor_ok(e.get("on"), f"fx {tp}")
        if tp in ("burst", "emit"):
            need(e.get("kind") in LIFE, f"fx {tp}: unknown kind {e.get('kind')!r} ({sorted(LIFE)})")
        if tp == "emit" and "until" in e:
            need(isinstance(e["until"], list) and 0 <= e["until"][0] <= n, f"fx emit until {e['until']!r}")
        if tp == "pop":
            pops += 1
            need(1 <= len(str(e.get("text", "")).split()) <= 3, f"pop text {e.get('text')!r}: 1-3 words")
    need(pops >= 4, f"only {pops} pop words: add 4+ on the big moments")

    # ---- framing (needs the voice) ----
    if not bad and (folder / "words.json").exists() and (folder / "vo.mp3").exists():
        from engine.director import Story
        st = Story(folder)
        nb = len(st.beats)
        if not 26 <= st.vo_len <= 34:
            bad.append(f"the voice is {st.vo_len:.1f} s (26-34): cut or add words, then remake it with free/voice.py --redo")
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
    return bad


def main():
    bad = check(sys.argv[1])
    for b in bad:
        print("- " + b)
    print(f"{len(bad)} problem(s)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
