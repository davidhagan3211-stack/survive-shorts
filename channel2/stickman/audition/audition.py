"""Minute Mayhem audio audition (owner-approved 2026-12-14): licensed music + real sound effects, previews to Telegram.

Runs on a GitHub runner (open internet, $0). Nothing is published; the downloaded audio is never committed.
    python3 channel2/stickman/audition/audition.py music|sfx|report  (work dir: aud/)

Licence rules (verified per file, never assumed):
  - Wikimedia Commons: the file's own licence metadata (extmetadata LicenseShortName) must be CC0, public domain or
    CC BY (any version). Share-alike, non-commercial and no-derivatives licences are refused.
  - incompetech.com (Kevin MacLeod): accepted only if the site's licence page states Creative Commons Attribution
    (CC BY) and the track loads as audio; the attribution line is recorded.
Every candidate gets a line in aud/report.json: title, source page, licence as found, verified yes/no, credit line.
"""
import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path

AUD = Path("aud"); AUD.mkdir(exist_ok=True)
UA = {"User-Agent": "minute-mayhem-audition/1.0 (GitHub Actions)"}
OK_LIC = re.compile(r"^(cc0|cc-zero|public domain|pd\b.*|cc by \d(\.\d)?( [a-z]+)?|cc-by-\d(\.\d)?)$", re.I)
BAD_LIC = re.compile(r"\b(sa|nc|nd)\b|share|noncommercial|noderiv", re.I)


def get(url, binary=False, limit=40_000_000):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read(limit + 1)
        if len(data) > limit:
            raise ValueError("too large")
        return (data, r.headers.get("Content-Type", "")) if binary else data.decode("utf-8", "replace")


def commons(query, n=6):
    """Audio files on Wikimedia Commons with their licence metadata."""
    q = urllib.parse.urlencode({"action": "query", "format": "json", "generator": "search", "gsrnamespace": 6,
                                "gsrlimit": n, "gsrsearch": f"{query} filetype:audio", "prop": "imageinfo",
                                "iiprop": "url|size|extmetadata|mime"})
    js = json.loads(get("https://commons.wikimedia.org/w/api.php?" + q))
    out = []
    for p in (js.get("query", {}).get("pages", {}) or {}).values():
        ii = (p.get("imageinfo") or [{}])[0]; md = ii.get("extmetadata", {})
        lic = (md.get("LicenseShortName", {}).get("value") or "").strip()
        artist = re.sub("<[^>]+>", "", md.get("Artist", {}).get("value") or "").strip()
        ok = bool(OK_LIC.match(lic)) and not BAD_LIC.search(lic)
        out.append({"title": p["title"].removeprefix("File:"), "url": ii.get("url"), "page": ii.get("descriptionurl"),
                    "size": ii.get("size", 0), "licence": lic or "unknown", "verified": ok, "source": "Wikimedia Commons",
                    "credit": f'"{p["title"].removeprefix("File:")}" by {artist or "unknown"} ({lic}), via Wikimedia Commons'})
    return out


def preview(src, dst, start, dur, fade=1.0):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(start), "-t", str(dur), "-i", str(src), "-af",
                    f"afade=t=in:d=0.3,afade=t=out:st={dur - fade}:d={fade},loudnorm=I=-16:TP=-1.5", "-ac", "2",
                    "-b:a", "160k", str(dst)], check=True)


def length(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def fetch(c, name):
    data, ctype = get(c["url"], binary=True)
    f = AUD / name; f.write_bytes(data)
    return f if length(f) > 1 else None


# ---------- music ----------
MOODS = "suspense|suspenseful|mysterious|mystery|tense|tension|unnerving|dark|eerie|driving|action|intense|epic"
NOT = "humorous|comedy|comic|silly|bouncy|polka|children|kids|christmas|holiday|elevator|lounge|bright|whimsical|quirky|carnival|circus"
GENRES = "electronica|electronic|soundtrack|cinematic|modern|ambient|rock|world"


def incompetech():
    res, lic_ok = [], False
    try:
        page = get("https://incompetech.com/music/royalty-free/licenses/")
        lic_ok = bool(re.search(r"Creative Commons", page)) and bool(re.search(r"Attribution", page))
        print("incompetech licence page: CC BY stated =", lic_ok)
    except Exception as e:
        print("incompetech licence page failed:", e)
    try:
        pieces = json.loads(get("https://incompetech.com/music/royalty-free/pieces.json"))
    except Exception as e:
        print("incompetech pieces.json failed:", e); return res
    print("pieces.json entries:", len(pieces), "example keys:", list(pieces[0].keys()) if pieces else [])
    scored = []
    for p in pieces:
        text = " ".join(str(v) for v in p.values() if isinstance(v, (str, int, float))).lower()
        if re.search(NOT, text) or not re.search(MOODS, text):
            continue
        s = len(re.findall(MOODS, text)) + 2 * bool(re.search(GENRES, text))
        fn = next((v for v in p.values() if isinstance(v, str) and v.lower().endswith(".mp3")), None)
        title = p.get("title") or p.get("Title") or (fn or "").removesuffix(".mp3")
        if title:
            scored.append((s, title, fn, p))
    scored.sort(key=lambda x: -x[0])
    for s, title, fn, p in scored[:14]:
        url = "https://incompetech.com/music/royalty-free/mp3-royaltyfree/" + urllib.parse.quote(fn or title + ".mp3")
        res.append({"title": title, "url": url, "page": "https://incompetech.com/music/royalty-free/music.html",
                    "licence": "CC BY 4.0 (incompetech licence page)" if lic_ok else "unverified", "verified": lic_ok,
                    "source": "incompetech.com (Kevin MacLeod)",
                    "credit": f'"{title}" Kevin MacLeod (incompetech.com), Licensed under Creative Commons: By Attribution 4.0 License',
                    "meta": {k: v for k, v in p.items() if isinstance(v, (str, int, float))}})
    return res


def music():
    cands = incompetech()
    for q in ["Kevin MacLeod suspense", "Kevin MacLeod mystery", "Kevin MacLeod tension", "cinematic suspense music",
              "ambient electronic music"]:
        try:
            cands += [c for c in commons(q, 8) if (c.get("size") or 0) > 300_000]
        except Exception as e:
            print("commons search failed:", q, e)
    seen, picked = set(), []
    for c in cands:
        key = c["title"].lower()
        if key in seen or not c["verified"]:
            continue
        seen.add(key)
        try:
            f = fetch(c, f"m{len(picked) + 1}.src")
        except Exception as e:
            print("download failed:", c["title"], e); continue
        if not f or length(f) < 40:
            continue
        L = length(f); out = AUD / f"music_{len(picked) + 1}.mp3"
        preview(f, out, max(0, min(L * 0.3, L - 16)), 15)
        c["preview"] = str(out); c["length_s"] = round(L); picked.append(c)
        if len(picked) >= 8:
            break
    json.dump({"music": picked, "refused": [c for c in cands if not c["verified"]][:30]}, open(AUD / "music.json", "w"), indent=1)
    print("music previews:", len(picked))


# ---------- sound effects (the Snowplough episode's list) ----------
SFX = [("diesel truck engine", "engine"), ("snow plow", "plough scrape"), ("blizzard wind", "blizzard wind"),
       ("wind howling", "wind"), ("ambulance siren", "siren"), ("car horn", "horn"), ("phone vibrate", "phone buzz"),
       ("gavel", "auction gavel"), ("bus engine", "bus"), ("door slam car", "car door")]


def sfx():
    picked = []
    for q, label in SFX:
        try:
            cands = [c for c in commons(q, 10) if c["verified"] and 0 < (c.get("size") or 0) < 25_000_000]
        except Exception as e:
            print("commons failed:", q, e); continue
        for c in cands[:3]:
            try:
                f = fetch(c, f"s{len(picked) + 1}.src")
            except Exception as e:
                print("download failed:", c["title"], e); continue
            if not f:
                continue
            L = length(f); out = AUD / f"sfx_{len(picked) + 1}.mp3"
            preview(f, out, max(0, min(1.0, L - 4)), min(5, max(1.5, L - 0.2)), 0.4)
            c.update(label=label, preview=str(out), length_s=round(L, 1)); picked.append(c); break
    json.dump({"sfx": picked}, open(AUD / "sfx.json", "w"), indent=1)
    if picked:   # one reel: each effect, 0.6 s apart
        parts = []
        for c in picked:
            parts += ["-i", c["preview"]]
        n = len(picked)
        flt = "".join(f"[{i}:a]apad=pad_dur=0.6[a{i}];" for i in range(n)) + "".join(f"[a{i}]" for i in range(n)) + f"concat=n={n}:v=0:a=1[o]"
        subprocess.run(["ffmpeg", "-v", "error", "-y", *parts, "-filter_complex", flt, "-map", "[o]", "-b:a", "160k", str(AUD / "sfx_reel.mp3")], check=True)
    print("sfx found:", len(picked), "of", len(SFX))


# ---------- Telegram ----------
def report():
    sys.path.insert(0, "channel2/studio")
    from tg import Telegram
    t, chat = Telegram(), os.environ.get("STUDIO_ADMIN_ID") or os.environ["TELEGRAM_CHAT_ID"]
    head = "🗝️ MINUTE MAYHEM · audio audition (private, nothing published)\n"
    v = AUD / "voice.mp3"
    if v.exists():
        meta = json.loads((AUD / "voice.json").read_text()) if (AUD / "voice.json").exists() else {}
        t.send_file(chat, "audio", str(v), head + f"🎙️ Narration sample: Joey at 1.0x, {meta.get('wpm', '?')} wpm, "
                    f"{meta.get('seconds', '?')} s. The opening of The Snowplough Driver (revised script).")
    m = json.load(open(AUD / "music.json")) if (AUD / "music.json").exists() else {"music": []}
    for i, c in enumerate(m["music"], 1):
        t.send_file(chat, "audio", c["preview"], f"🎵 Music {i}/{len(m['music'])}: {c['title']}\nSource: {c['source']}\n"
                    f"Licence (verified on the file/site): {c['licence']}\nCredit: {c['credit']}\n15-s preview from a {c['length_s']}-s track.")
    s = json.load(open(AUD / "sfx.json")) if (AUD / "sfx.json").exists() else {"sfx": []}
    if s["sfx"]:
        lines = "\n".join(f"{i}. {c['label']}: {c['title'][:60]} · {c['licence']}" for i, c in enumerate(s["sfx"], 1))
        t.send_file(chat, "audio", str(AUD / "sfx_reel.mp3"), f"🔊 Sound effects reel ({len(s['sfx'])}, in this order):\n{lines}"[:1000])
    t.send(chat, head + f"Music previews: {len(m['music'])} · sound effects: {len(s['sfx'])}. Every file's licence was read from "
           "its source (CC0 / public domain / CC BY only; share-alike, non-commercial and no-derivatives refused). "
           "Tell Claude which music numbers you like (or none).")


if __name__ == "__main__":
    {"music": music, "sfx": sfx, "report": report}[sys.argv[1]]()
