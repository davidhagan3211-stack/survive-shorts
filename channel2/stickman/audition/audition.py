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
import urllib.error
from pathlib import Path

AUD = Path("aud"); AUD.mkdir(exist_ok=True)
UA = {"User-Agent": "minute-mayhem-audition/1.0 (GitHub Actions)"}
OK_LIC = re.compile(r"^(cc0|cc-zero|public domain|pd\b.*|cc by \d(\.\d)?( [a-z]+)?|cc-by-\d(\.\d)?)$", re.I)
BAD_LIC = re.compile(r"\b(sa|nc|nd)\b|share|noncommercial|noderiv", re.I)


def get(url, binary=False, limit=40_000_000):
    """GET with polite pacing for Wikimedia (1.5 s between calls, back off on 429)."""
    import time
    for wait in (0, 15, 40, 90):
        time.sleep(wait + (1.5 if "wikimedia" in url else 0))
        req = urllib.request.Request(url, headers=UA)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read(limit + 1)
                if len(data) > limit:
                    raise ValueError("too large")
                return (data, r.headers.get("Content-Type", "")) if binary else data.decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
    raise RuntimeError("rate limited (429) after retries")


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
    import subprocess
    f = AUD / name
    subprocess.run(["curl", "-sL", "--fail", "--max-time", "120", "--max-filesize", "40000000", "-A", UA["User-Agent"],
                    "-o", str(f), c["url"]], check=True)
    return f if length(f) > 1 else None


# ---------- music ----------
SENT = {"Gathering Darkness", "Darkening Developments", "Final Battle of the Dark Wizards", "Prelude and Action", "Darkest Child",
        "Darkness is Coming", "Exciting Trailer", "An Upsetting Theme"}   # batch 1 (too dark for the brief)
MOODS = "suspenseful|mysterious|driving|grooving|pulse|tension|investigat|curious|sneak|minimal"
NOT = "humorous|comedy|comic|silly|bouncy|polka|children|kids|christmas|holiday|elevator|lounge|whimsical|quirky|carnival|circus|eerie|unnerving|horror|wizard|epic|aggressive|darkness|creepy|spooky|halloween|medieval|march"
GENRES = "synth|electric|electronic|drum machine|bass|piano|pulse|modern"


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
        text = " ".join(str(p.get(k, "")) for k in ("title", "feel", "description", "instruments")).lower()
        if re.search(NOT, text) or not re.search(MOODS, text) or p.get("title") in SENT:
            continue
        try:
            bpm = float(p.get("bpm") or 0)
        except ValueError:
            bpm = 0
        s = len(re.findall(MOODS, text)) + 2 * bool(re.search(GENRES, str(p.get("instruments", "")).lower())) + (1 if 85 <= bpm <= 130 else -1)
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


# batch 3 (owner 2026-12-14: all 8 incompetech previews "very boring"): energetic, modern, beat-driven instrumentals
# from ccMixter. The licence is read per upload from its license_url: CC BY or CC0 only (no NC/SA/ND, no sampling+).
CC_TAGS = "hip_hop,electronic,funk,funky,upbeat,trip_hop,beat,groove,dubstep,electro"
CC_NOT = "ambient|piano|classical|acoustic|lullaby|ballad|sad|vocal|singing|lyrics|rap_vocal|spoken|christmas|kids"


def ccmixter():
    res = []
    for sort in ("rank", "num_scores"):
        url = ("https://ccmixter.org/api/query?f=json&limit=120&reqtags=instrumental&type=any&sort=" + sort
               + "&tags=" + urllib.parse.quote(CC_TAGS))
        try:
            import subprocess   # curl: ccmixter sends a header line longer than Python's http.client accepts
            rows = json.loads(subprocess.run(["curl", "-sL", "--max-time", "60", "-A", UA["User-Agent"], url],
                                             capture_output=True, check=True).stdout)
        except Exception as e:
            print("ccmixter query failed:", sort, e); continue
        print("ccmixter", sort, "rows:", len(rows), "keys:", list(rows[0].keys())[:25] if rows else [])
        for r in rows:
            lic = str(r.get("license_url", ""))
            tags = str(r.get("upload_tags", "")).lower()
            ok = bool(re.search(r"creativecommons\.org/(licenses/by/[\d.]+/?$|publicdomain/zero/)", lic))
            files = [f for f in r.get("files", []) if str(f.get("download_url", "")).lower().endswith(".mp3")]
            if not files or re.search(CC_NOT, tags):
                continue
            title, artist = r.get("upload_name", "?"), r.get("user_real_name") or r.get("user_name", "?")
            res.append({"title": f"{title} ({artist})", "url": files[0]["download_url"], "page": r.get("file_page_url", ""),
                        "licence": (r.get("license_name") or lic) + " (read from the upload's licence link)", "verified": ok,
                        "source": "ccMixter (ccmixter.org)",
                        "credit": f'"{title}" by {artist} (ccmixter.org), licensed {r.get("license_name") or lic} ({lic})',
                        "meta": {"tags": tags[:200], "licence_url": lic}})
    return res


def openverse():
    """Openverse (WordPress Foundation) audio index: music filtered to CC BY / CC0, the licence of each item read from
    the item itself (license + license_version) and re-checked with OK_LIC/BAD_LIC."""
    res = []
    for q in ("upbeat hip hop instrumental", "electronic beat", "funky groove", "trap beat", "lofi hip hop beat",
              "upbeat electronic", "chill hop", "breakbeat"):
        url = ("https://api.openverse.org/v1/audio/?page_size=20&category=music&license=by,cc0&mature=false&q="
               + urllib.parse.quote(q))
        try:
            rows = json.loads(get(url)).get("results", [])
        except Exception as e:
            print("openverse failed:", q, e); continue
        print("openverse", q, "results:", len(rows))
        for r in rows:
            lic = f'CC {str(r.get("license", "")).upper()} {r.get("license_version", "")}'.strip()
            if r.get("license") == "cc0":
                lic = "CC0"
            ok = bool(OK_LIC.match(lic.lower().replace("cc0 1.0", "cc0"))) and not BAD_LIC.search(lic)
            d = (r.get("duration") or 0) / 1000
            text = (str(r.get("title")) + " " + " ".join(t.get("name", "") for t in r.get("tags") or [])).lower()
            if not r.get("url") or (d and d < 45) or re.search(CC_NOT, text):
                continue
            title, artist = r.get("title", "?"), r.get("creator", "?")
            res.append({"title": f"{title} ({artist})", "url": r["url"], "page": r.get("foreign_landing_url", ""),
                        "licence": f"{lic} (from the item, via Openverse; source: {r.get('source')})", "verified": ok,
                        "source": f"{r.get('source')} via Openverse",
                        "credit": f'"{title}" by {artist}, {lic} ({r.get("license_url", "")}), {r.get("foreign_landing_url", "")}',
                        "meta": {"tags": text[:200], "genres": r.get("genres")}})
    return res


def music():
    cands = openverse() + ccmixter()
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
SFX = [("diesel engine", "diesel engine", "diesel|engine|truck"), ("snowplow", "plough / snow scrape", "snow|plow|plough|shovel"),
       ("wind storm", "blizzard wind", "wind|storm|blizzard"), ("siren", "ambulance siren", "siren|ambulance"),
       ("car horn", "car horn", "horn"), ("vibration phone", "phone buzz", "phone|vibrat|ring"), ("gavel", "auction gavel", "gavel|hammer"),
       ("bus", "bus", "bus"), ("car door", "car door", "door")]


def sfx():
    picked = []
    for q, label, must in SFX:
        try:
            cands = [c for c in commons(q, 12) if c["verified"] and 0 < (c.get("size") or 0) < 25_000_000 and re.search(must, c["title"].lower())]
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
