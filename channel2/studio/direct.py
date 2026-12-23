"""VOICE DIRECTION, the permanent stage between the approved script and text-to-speech (owner, 2026-12-22).
A professional voice director (one Claude call, the owner's subscription, $0) finds the emotional beats and adds
ElevenLabs audio tags. The approved words never change; tags exist only in the TTS input, never in captions
(voice.py and pipeline.py drop everything in [brackets]).

    python3 channel2/studio/direct.py EPISODE_DIR     shots.json -> direction.json {"beats", "voice_text"}

If no valid direction comes back, the script's own voice_text is used: the stage can improve a take, never block it."""
import json, re, sys
from pathlib import Path

HERE = Path(__file__).parent
BEATS = ["opening", "setup", "suspense", "danger", "twist", "comedy", "emotion"]
PAUSES = ["", "short pause", "pause", "long pause"]
LOUD = re.compile(r"urgent|shout|yell|panic|intense|scream|frantic|desperate", re.I)
BANNED = re.compile(r"laugh|sing|music|accent|explosion|gunshot|applause|sound|cough|burp", re.I)
_S = lambda n: {"type": "string", "maxLength": n}
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["beats"], "properties": {"beats": {
    "type": "array", "minItems": 3, "maxItems": 14, "items": {
        "type": "object", "additionalProperties": False, "required": ["beat", "tag", "text", "pause_after", "why"], "properties": {
            "beat": {"type": "string", "enum": BEATS}, "tag": _S(30), "text": _S(400),
            "pause_after": {"type": "string", "enum": PAUSES}, "why": _S(120)}}}}}
words = lambda x: re.sub(r"[^a-z0-9 ]", "", re.sub(r"\[[^\]]*\]|[-—]", " ", x.lower())).split()


def check(d, narration):
    """The program's half of the rules: a list of problems, [] = usable."""
    b, errs = d.get("beats") or [], []
    if len(b) < 3 or any(not isinstance(x.get(k), str) for x in b for k in ("beat", "tag", "text", "pause_after")):
        return ["every beat needs beat, tag, text and pause_after (3 beats or more)"]
    a, c = words(narration), words(" ".join(x["text"] for x in b))
    if a != c:
        i = next((i for i, (x, y) in enumerate(zip(a, c)) if x != y), min(len(a), len(c)))
        errs.append(f"the words changed at word {i}: {' '.join(a[i:i + 4])!r} became {' '.join(c[i:i + 4])!r}")
    for i, x in enumerate(b):
        t = x["tag"].strip()
        if re.search(r"[\[\]<>]", t + x["text"]):
            errs.append(f"beat {i + 1}: no brackets or <markup> inside tag or text")
        if len(t.split()) > 3 or BANNED.search(t):
            errs.append(f"beat {i + 1}: tag {t!r} is not a short delivery cue")
        if i and t and t.lower() == b[i - 1]["tag"].strip().lower():
            errs.append(f"beats {i} and {i + 1} repeat the tag {t!r}")
        if i and x["pause_after"] and b[i - 1]["pause_after"]:
            errs.append(f"beats {i} and {i + 1} both end in a pause")
    if not b[0]["tag"].strip():
        errs.append("the opening needs a delivery tag")
    n, cur, loud = max(1, len(c)), "", 0
    for x in b:                                            # an untagged beat keeps the delivery before it
        cur = x["tag"].strip() or cur
        loud += len(words(x["text"])) * bool(LOUD.search(cur))
    if loud > n / 2:
        errs.append(f"loud delivery on {loud * 100 // n}% of the words (at most half)")
    if sum("shout" in x["tag"].lower() for x in b) > 1:
        errs.append("more than one shouted beat")
    if sum("whisper" in x["tag"].lower() for x in b) > 2:
        errs.append("more than two whispered beats")
    if sum(bool(x["pause_after"]) for x in b) > max(1, round(n / 25)):
        errs.append("too many pauses (one for every 25 words)")
    caps = lambda s: {w for w in re.findall(r"[A-Z]{3,}", s)}
    if len(caps(" ".join(x["text"] for x in b)) - caps(narration)) > 3:
        errs.append("more than 3 words in capitals")
    return errs


def voice_text(d):
    return " ".join(" ".join(p for p in ((f"[{x['tag'].strip()}]" if x["tag"].strip() else ""), x["text"].strip(),
                                         (f"[{x['pause_after']}]" if x["pause_after"] else "")) if p) for x in d["beats"])


def direct(narration, claude):
    p = (HERE / "prompts/voice_direct.md").read_text().replace("{NARRATION}", narration)
    d = claude.run("voice-direction", p, SCHEMA, lambda o: check(o, narration))
    return {**d, "voice_text": voice_text(d)}


def main(ep):
    from ai import AIError, ClaudeAI, ClaudeLimit
    ep = Path(ep); p = json.loads((ep / "shots.json").read_text()); own = p["voice_text"]
    nar = re.sub(r"\s+", " ", re.sub(r"\[[^\]]*\]", "", own)).strip()
    try:
        d = direct(nar, ClaudeAI(max_turns=10, timeout=600))
    except (AIError, ClaudeLimit) as e:
        print("voice direction failed, the script's own tags are used:", str(e)[:300]); d = {"beats": [], "voice_text": own}
    (ep / "direction.json").write_text(json.dumps(d, indent=1, ensure_ascii=False)); print(d["voice_text"])


if __name__ == "__main__":
    main(sys.argv[1])
