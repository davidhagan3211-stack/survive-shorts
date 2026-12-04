"""Storyboard checker: the storytelling / cinematography / retention rules as hard checks (plain Python).

python studio/director/check_board.py studio/boards/<name>.json      -> exit 1 on any FAIL; WARN lines are advice
"""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from catalogue import CATALOGUE, MACROS, SHOTS as SHOT_DOC, SHOT_PARAMS, MOVES

LEG = {k for k, v in CATALOGUE.items() if v["layer"] == "legs"}
BODY = {k for k, v in CATALOGUE.items() if v["layer"] == "body"}
META = {k for k, v in CATALOGUE.items() if v["layer"] == "meta"}
FACES = set(CATALOGUE["face"]["params"]["face"]["desc"].split())
SHOTS = set(SHOT_DOC)
ROLES = {"hook", "setup", "problem", "reaction", "clue", "help", "turn", "twist", "payoff", "suspense", "discovery"}
STATIC_MAX = 1.0        # s without any body/leg action starting or running
SHOT_MAX = 3.0


def check(b):
    fails, warns = [], []
    F = fails.append
    W = warns.append
    D = b["duration"]
    beats = b["beats"]
    if b.get("fps", 30) < 30:
        F("fps must be >= 30")
    # beats tile the timeline
    t = 0.0
    for i, bt in enumerate(beats):
        if abs(bt["t"][0] - t) > 0.02:
            F(f"beat {i} starts at {bt['t'][0]} but the previous ends at {t}")
        t = bt["t"][1]
        for k in ("shows", "reveals", "role", "shot"):
            if k not in bt:
                F(f"beat {i} has no '{k}'")
        if bt.get("role") and bt["role"] not in ROLES:
            F(f"beat {i}: unknown role {bt['role']}")
    if abs(t - D) > 0.02:
        F(f"beats end at {t}, duration is {D}")
    acts, shots = [], []
    for i, bt in enumerate(beats):
        for d in bt.get("do", []):
            who, act, t0, t1 = d[:4]
            p = d[4] if len(d) > 4 else {}
            if act in MACROS:
                for k in p:
                    if k not in MACROS[act]["params"]:
                        F(f"beat {i}: macro {act} has no parameter '{k}'")
                # a macro is physical: count it as body action over its span
                acts.append(("macro:" + act, t0, t1 if t1 is not None else t0 + 1.0, p, i))
                continue
            if act == "sfx":
                continue
            if act not in LEG | BODY | META:
                F(f"beat {i}: unknown action '{act}'")
            if act in CATALOGUE:
                for k in p:
                    if k not in CATALOGUE[act]["params"] and k not in ("blend", "hold"):
                        F(f"beat {i}: {act} has no parameter '{k}' (catalogue: {sorted(CATALOGUE[act]['params'])})")
                if CATALOGUE[act]["status"] != "validated":
                    W(f"beat {i}: '{act}' is not validated yet: check it closely in the animatic")
            if act == "face" and p.get("face") not in FACES:
                F(f"beat {i}: unknown face '{p.get('face')}'")
            if act in LEG | BODY and (t1 is None or t1 <= t0):
                F(f"beat {i}: {act} needs an end time after its start")
            acts.append((act, t0, t1 if t1 is not None else t0, p, i))
        s = bt.get("shot")
        for sh in ([s] if isinstance(s, dict) else (s or [])):
            if sh.get("type") not in SHOTS:
                F(f"beat {i}: unknown shot type {sh.get('type')}")
            for k in sh:
                if k not in SHOT_PARAMS:
                    F(f"beat {i}: shot has no parameter '{k}'")
            if sh.get("move", "none") not in MOVES:
                F(f"beat {i}: unknown camera move {sh.get('move')}")
            shots.append(sh)
    shots.sort(key=lambda s: s["t"][0])
    phys = sorted([a for a in acts if (a[0] in LEG | BODY or a[0].startswith("macro:")) and a[0] != "stand"], key=lambda a: a[1])
    # 1. hook: something physical happens immediately
    if not phys or phys[0][1] > 0.3:
        F("hook: no physical action in the first 0.3 s")
    # 2. no static stretches (a held pose with only a face change is static)
    covered = 0.0
    last_change = 0.0
    for a in phys:
        if a[1] - last_change > STATIC_MAX and a[1] > covered:
            F(f"static: nothing physical from {last_change:.2f}s to {a[1]:.2f}s")
        covered = max(covered, a[2])
        last_change = max(last_change, a[1], min(a[2], a[1] + 1.5))
    if D - max(last_change, covered) > STATIC_MAX:
        F(f"static ending: nothing physical after {max(last_change, covered):.2f}s")
    # 3. narration: every sentence is shown by an action starting near it
    words = b.get("words", [])
    sent, cur = [], []
    for w in words:
        cur.append(w)
        if w.get("end"):
            sent.append(cur)
            cur = []
    if cur:
        sent.append(cur)
    for s in sent:
        a0, a1 = s[0]["s"] - 0.4, s[-1]["e"] + 0.2
        txt = " ".join(w["w"] for w in s)
        if not any(a0 <= a[1] <= a1 or (a[1] <= a0 and a[2] >= a1 and (a[0] in BODY or a[0].startswith("macro:"))) for a in phys):
            F(f"mute test: no visible action starts during \"{txt}\"")
    # 4. cinematography: varied, purposeful, short shots
    for i, sh in enumerate(shots):
        end = shots[i + 1]["t"][0] if i + 1 < len(shots) else D
        if end - sh["t"][0] > SHOT_MAX:
            F(f"shot {i} ({sh['type']}) lasts {end - sh['t'][0]:.1f}s > {SHOT_MAX}s")
        _pv = shots[i - 1] if i else None
        _same_fixed = (i and sh["type"] == "fixed" == _pv["type"] and "pos" in sh and "pos" in _pv
                       and sum((x - y) ** 2 for x, y in zip(sh["pos"], _pv["pos"])) ** 0.5 < 3.0)   # (2026-12-04) fixed: by camera position
        if (i and sh["type"] == shots[i - 1]["type"] and sh["type"] != "fixed" and abs(sh.get("az", 0) - shots[i - 1].get("az", 0)) < 30) or _same_fixed:
            F(f"shot {i}: same composition as the shot before ({sh['type']})")
    if len({s["type"] for s in shots}) < min(3, len(shots)):
        W("fewer than 3 kinds of shot")
    if shots and shots[0]["type"] in ("wide", "high") and shots[0].get("move", "none") == "none":
        W("a static wide opening is a weak hook: move the camera or open closer")
    if shots and shots[-1].get("move", "none") == "none":
        F("ending: the last shot needs a camera move (push in / orbit)")
    # 5. faces: expressive reactions
    faces = sorted(a[1] for a in acts if a[0] == "face")
    if len(faces) < max(2, int(D / 3)):
        F(f"faces: only {len(faces)} expression changes for {D:.0f}s (need one per ~3 s)")
    # 6. a payoff: the last beat is payoff/twist and something physical starts in the last second
    if beats and beats[-1].get("role") not in ("payoff", "twist"):
        F("ending: the last beat must be a payoff or twist")
    if not any(a[1] >= D - 1.0 for a in phys):
        F("ending: no physical action starts in the last second")
    # 7. (user, 2026-12-04) story standard: every beat documents its visible event; narration is never told by a face alone
    if b.get("story_standard"):
        NEED = ("narration", "visible", "motivation", "action", "object", "environment", "emotion", "camera", "sound", "continuity")
        for i, bt in enumerate(beats):
            st = bt.get("story") or {}
            miss = [k for k in NEED if not str(st.get(k, "")).strip()]
            if miss:
                F(f"beat {i}: story fields missing: {', '.join(miss)}")
        for s in sent:
            a0, a1 = s[0]["s"], s[-1]["e"]
            txt = " ".join(w["w"] for w in s)
            over = [bt for bt in beats if bt["t"][0] < a1 and bt["t"][1] > a0]
            shown = [bt for bt in over if (bt.get("story") or {}).get("visible", "").strip()]
            if not shown:
                F(f"story: no beat shows \"{txt}\" happening")
                continue
            def _types(bt):
                sh = bt.get("shot")
                return {x.get("type") for x in ([sh] if isinstance(sh, dict) else (sh or []))}
            if all(_types(bt) <= {"close", "xclose"} for bt in over):
                F(f"story: \"{txt}\" is only covered by face close-ups (show the event itself)")
    return fails, warns


if __name__ == "__main__":
    b = json.load(open(sys.argv[1]))
    fails, warns = check(b)
    for w in warns:
        print("WARN", w)
    for f in fails:
        print("FAIL", f)
    print("OK" if not fails else f"{len(fails)} problem(s)")
    sys.exit(1 if fails else 0)
