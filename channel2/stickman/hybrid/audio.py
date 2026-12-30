"""Hybrid episode audio (Minute Mayhem, 2026-12-14): realistic sound effects + the narration, NO music (owner, option 1).

    python3 audio.py fetch <episode dir> <work dir>     -> work/sfx/<id>.wav + work/sfx.json (licence per file)
    python3 audio.py mix <episode dir> <work dir> <out dir>   -> out/audio.wav (voice + SFX at the timeline's times)

Sound effects come from Freesound via the Openverse API (no key). Each file's licence is read from the item and
re-checked here: CC0 or CC BY only (share-alike, non-commercial, no-derivatives and sampling+ are refused). The title
must match the sound asked for, and the length must fit, so a wrong recording is not used just because it is free.
"""
import json
import math
import os
import re
import subprocess
import sys
import time
import urllib.parse
from pathlib import Path

UA = "stick-happens-audio/1.0 (GitHub Actions)"
# id -> (single-word/short queries tried in order, title regex, min s, max s)
WANT = {
    "wind": (["blizzard", "wind", "storm wind"], r"wind|blizzard|storm|gust", 12, 600),
    # sinking ship ep001 (director pack, 2026-12-20)
    "underwater": (["underwater", "underwater ambience", "bubbles underwater", "hydrophone sea"], r"^(?!.*river)(?=.*(underwater|bubbl|submerg|hydrophone))", 3, 600),
    "storm_sea": (["ocean storm", "stormy sea", "storm waves", "waves crashing", "sea waves", "surf"], r"storm|wave|ocean|sea|surf", 8, 600),
    "creak": (["ship creak", "creaking wood", "creak"], r"creak|groan|hull|ship|wood", 1, 60),
    "boom": (["low boom", "deep impact", "sub boom"], r"boom|impact|hit|thud|rumble", 0.5, 10),
    "splash": (["splash", "water splash", "jump in water"], r"splash|water|jump|plop", 0.3, 8),
    "water_pour": (["water flowing", "water pouring", "flood water"], r"water|flow|pour|stream|flood|trickle|gush", 3, 600),
    "slosh": (["water slosh", "water splashing", "wading water", "splash"], r"^(?!.*(canister|bottle))(?=.*(slosh|splash|wad))", 2, 300),
    "birds": (["birds", "birdsong", "morning birds"], r"bird|chirp|dawn|morning|song", 10, 600),
    "beep": (["beep", "error", "alarm beep"], r"beep|error|alarm|bleep", 0.2, 5),
    "horn": (["horn", "car horn", "honk"], r"horn|honk", 0.3, 6),
    "siren": (["siren", "ambulance"], r"siren|ambulance", 2, 60),
    "vibrate": (["vibrate", "vibration", "phone vibrate"], r"vibrat|buzz", 0.3, 10),
    "engine": (["diesel", "truck engine", "engine idle"], r"diesel|truck|engine|idle|lorry", 6, 600),
    "scrape": (["plow", "snow shovel", "scrape"], r"plow|plough|shovel|scrap|snow", 2, 300),
    "cash": (["cash register", "coins", "money"], r"cash|register|coin|money|till", 0.3, 6),
    "clunk": (["thud", "clunk", "metal hit"], r"thud|clunk|knock|bang|metal|hit", 0.15, 4),
    # sinking ship ep001 v2 full episode (2026-12-21)
    "glass": (["glass shatter", "glass break", "window smash"], r"glass|shatter|smash|break", 0.3, 8),
    "rattle": (["door handle", "door rattle", "locked door"], r"door|handle|rattle|lock", 0.3, 8),
    "knock": (["door knock", "banging door", "knocking"], r"knock|bang|pound|door", 0.3, 8),
    "slam": (["door slam", "heavy door", "slam"], r"slam|door|bang", 0.2, 5),
    "door_open": (["door creak", "creaking door", "door opening"], r"door|creak|open", 0.5, 8),
    "alarm": (["ship alarm", "emergency alarm", "alarm bell"], r"alarm|siren|emergency|bell|klaxon", 3, 600),
    "slide": (["suitcase", "luggage", "dragging furniture", "dragging", "scraping"], r"suitcase|luggage|trolley|drag|scrap|furniture", 0.5, 12),
    "crowd": (["crowd panic", "crowd screaming", "crowd"], r"crowd|panic|scream|people|chaos", 3, 600),
    "cry": (["child crying", "kid crying", "baby crying"], r"cry|crying|sob|child|kid|baby", 1.5, 120),
    "crash": (["wave crash", "big wave", "waves crashing"], r"wave|crash|surf|ocean|sea", 1, 30),
    "shiphorn": (["ship horn", "foghorn", "boat horn"], r"horn|foghorn|ship|boat", 1, 30),
    "calm_sea": (["calm sea", "gentle waves", "sea waves"], r"sea|wave|ocean|shore|calm", 10, 600),
    "gulls": (["seagulls", "gulls", "seagull"], r"gull|seagull|bird", 3, 300),
    # cinematic benchmark v3 (2026-12-21)
    "spark": (["electric spark", "sparks", "electrical short", "zap"], r"spark|electric|short|zap|arc", 0.2, 6),
    "thunder": (["thunder", "thunderclap", "thunder storm"], r"thunder", 1, 30),
    "squeak": (["rubber duck", "squeaky toy", "squeak"], r"duck|squeak|toy", 0.1, 4),
}
# licensed MUSIC (owner 2026-12-21: the finished film has music): Openverse category=music, any source, CC0/CC BY only
MUSIC = {
    "music_tense": (["cinematic tension", "suspense", "dark cinematic", "dramatic tension"],
                    r"tens|suspens|dark|dramatic|cinematic|thriller|danger|storm|epic", 45, 900),
    "music_warm": (["hopeful piano", "emotional piano", "uplifting piano", "hope"],
                   r"hope|piano|emotion|uplift|warm|gentle|calm|tender|light", 20, 900),
}
WANT.update(MUSIC)
OK = re.compile(r"^(cc0|by)$")


def curl(url, dst=None, tries=3):
    # Openverse throttles anonymous searches per minute (run 50769589733 lost music + 12 SFX to it):
    # API calls get more tries and minute-scale waits, downloads keep the short ones.
    api = "api.openverse.org" in url
    if api:
        tries = 3
    for k in range(tries):
        r = subprocess.run(["curl", "-sL", "--fail", "--max-time", "90", "-A", UA] + (["-o", str(dst)] if dst else []) + [url],
                           capture_output=True)
        if r.returncode == 0:
            return r.stdout
        if k < tries - 1:
            time.sleep((20, 40)[min(k, 1)] if api else 4 * (k + 1))
    raise RuntimeError(f"download failed ({r.returncode}): {url[:90]}")


def length(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


COMMONS_Q = {"music_tense": ["Kevin MacLeod suspense", "Kevin MacLeod tension", "Kevin MacLeod dark", "suspense music"],
             "music_warm": ["Kevin MacLeod piano", "Kevin MacLeod hope", "Kevin MacLeod gentle", "piano music calm"]}
LIC_OK = re.compile(r"^(cc0|cc-zero|public domain|pd\b|pd-|cc by \d|cc-by-\d)", re.I)


def commons(sid, d):
    """Second source (no key, not throttled like anonymous Openverse): Wikimedia Commons audio,
    CC0 / public domain / CC BY only (BY-SA, NC and ND refused). Returns a pick or None."""
    qs, rx, lo, hi = WANT[sid]
    for q in COMMONS_Q.get(sid, qs):
        url = ("https://commons.wikimedia.org/w/api.php?action=query&format=json&generator=search&gsrnamespace=6&gsrlimit=15"
               "&prop=imageinfo&iiprop=url|extmetadata|mediatype&gsrsearch=" + urllib.parse.quote(q + " filetype:audio"))
        try:
            pages = (json.loads(curl(url)).get("query") or {}).get("pages") or {}
        except Exception as e:
            print("commons:", q, e); continue
        for pg in sorted(pages.values(), key=lambda x: x.get("index", 99)):
            ii = (pg.get("imageinfo") or [{}])[0]; md = ii.get("extmetadata") or {}
            val = lambda k: re.sub(r"<[^>]+>", "", str((md.get(k) or {}).get("value", ""))).strip()
            lic, title = val("LicenseShortName"), pg.get("title", "").replace("File:", "")
            if not LIC_OK.match(lic) or re.search(r"\bsa\b|-sa|nc|nd\b", lic, re.I) or ii.get("mediatype") != "AUDIO":
                continue
            if not re.search(rx, title + " " + val("ImageDescription") + " " + val("Categories"), re.I):
                continue
            raw, wav = d / f"{sid}.src", d / f"{sid}.wav"
            try:
                curl(ii["url"], raw)
            except Exception as e:
                print("download:", title, e); continue
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-ac", "2", "-ar", "48000", str(wav)], check=False)
            sec = length(wav)
            if not (lo <= sec <= hi):
                continue
            who = val("Artist") or "unknown"
            return {"id": sid, "title": title, "creator": who, "licence": lic, "licence_url": val("LicenseUrl"),
                    "page": ii.get("descriptionurl"), "seconds": round(sec, 2), "query": q, "source": "Wikimedia Commons",
                    "credit": f'"{title}" by {who} ({ii.get("descriptionurl")}), {lic}'}
        time.sleep(1)
    return None


def pinned(p, wav, raw):
    """a known sound: its own page names the audio file (Freesound og:audio / Commons original); no search, no throttle"""
    try:
        page = p["page"]
        if "wikimedia.org" in page:
            name = urllib.parse.unquote(page.split("File:")[-1].split("?")[0]) if "File:" in page else p["title"]
            src = "https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(name)
        else:
            html = curl(page).decode("utf-8", "ignore")
            m = re.search(r'og:audio"\s+content="([^"]+)"', html) or re.search(r'(https://cdn\.freesound\.org/previews/[^"\s]+?\.mp3)', html)
            src = "https://" + m.group(1).split("https://")[-1]
        curl(src, raw)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-ac", "2", "-ar", "48000", str(wav)], check=False)
        return length(wav) > 0.1
    except Exception as e:
        print("pinned:", p.get("title"), e); return False


def fetch(ep, work):
    plan = json.loads((Path(ep) / "shots.json").read_text())
    need = list(dict.fromkeys(x["id"] for x in plan.get("sfx", [])))      # the plan's order: the search throttles, so essentials first
    d = Path(work) / "sfx"; d.mkdir(parents=True, exist_ok=True)
    got, missing = {}, []
    ov_dead = False
    pf = os.environ.get("SFX_PINS"); pins = json.loads(Path(pf).read_text())["sfx"] if pf else {}
    for sid in need:
        if sid in pins and pinned(pins[sid], d / f"{sid}.wav", d / f"{sid}.src"):
            got[sid] = pins[sid]; print(f"sfx {sid}: pinned {pins[sid]['title']}"); continue
        qs, rx, lo, hi = WANT[sid]
        pick = None
        for q in ([] if ov_dead else qs):
            url = ("https://api.openverse.org/v1/audio/?page_size=20&license=cc0,by&mature=false&"
                   + ("category=music&" if sid in MUSIC else "source=freesound&") + "q=" + urllib.parse.quote(q))
            time.sleep(3)  # stay under the anonymous burst limit
            try:
                rows = json.loads(curl(url)).get("results", [])
            except Exception as e:
                print("openverse:", q, e); ov_dead = True; break  # throttled: switch to Commons for the rest
            for r in rows:
                lic, dur, title = str(r.get("license", "")).lower(), (r.get("duration") or 0) / 1000, str(r.get("title", ""))
                text = title + " " + " ".join(t.get("name", "") for t in r.get("tags") or [])
                if not OK.match(lic) or not re.search(rx, title, re.I) or not (lo <= dur <= hi) or not r.get("url"):
                    continue
                raw = d / f"{sid}.src"
                try:
                    curl(r["url"], raw)
                except Exception as e:
                    print("download:", title, e); continue
                wav = d / f"{sid}.wav"
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-ac", "2", "-ar", "48000", str(wav)], check=False)
                if length(wav) < min(lo, 0.15):
                    continue
                lname = "CC0 1.0" if lic == "cc0" else f"CC BY {r.get('license_version', '')}".strip()
                pick = {"id": sid, "title": title, "creator": r.get("creator"), "licence": lname, "licence_url": r.get("license_url"),
                        "page": r.get("foreign_landing_url"), "seconds": round(length(wav), 2), "query": q, "tags": text[:160],
                        "credit": f'"{title}" by {r.get("creator")} ({r.get("foreign_landing_url")}), {lname}'}
                break
            if pick:
                break
            time.sleep(1.5)
        if not pick:
            pick = commons(sid, d)
        if pick:
            got[sid] = pick; print(f"sfx {sid}: {pick['title']} ({pick['licence']}, {pick['seconds']} s)")
        else:
            missing.append(sid); print(f"sfx {sid}: NOT FOUND (left out)")
    (Path(work) / "sfx.json").write_text(json.dumps({"sfx": got, "missing": missing}, indent=1))


def onset_gain(f):
    """(start of the sound in s, gain in dB to a -4 dBFS peak): recordings start with silence and vary by 30 dB"""
    import array
    x = array.array("h"); x.frombytes(subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-t", "20", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"], capture_output=True).stdout)
    pk = max((abs(v) for v in x), default=0)
    if pk < 30: return 0.0, 0.0
    i = next(k for k, v in enumerate(x) if abs(v) > 0.2 * pk)
    return max(0.0, i / 8000 - 0.015), min(30.0, 20 * math.log10(0.63 * 32768 / pk))


def mix(ep, work, out):
    tl = json.loads((Path(out) / "timeline.json").read_text())
    S = json.loads((Path(work) / "sfx.json").read_text())["sfx"]
    end = tl["end"]
    ins, chains, labels = ["-i", str(Path(ep) / "vo.mp3")], [f"[0:a]aresample=48000,aformat=channel_layouts=stereo,apad=whole_dur={end}[v]"], ["[v]"]
    n, music = 1, []
    for i, c in enumerate(tl["sfx"]):
        if c["id"] not in S:
            continue
        f = Path(work) / "sfx" / f"{c['id']}.wav"; L = length(f)
        if c.get("t_end") is not None:            # a bed: loop/trim to the span, fade in and out
            span = max(0.5, c["t_end"] - c["t"]); fade = min(0.8, span / 3)
            ins += ["-stream_loop", "-1", "-i", str(f)]
            chain = f"[{n}:a]atrim=0:{span:.3f},asetpts=N/SR/TB,afade=t=in:d={fade:.2f},afade=t=out:st={span - fade:.3f}:d={fade:.2f}"
        else:                                     # a one-shot at its word
            on, lift = onset_gain(f) if tl.get("static") else (0.0, 0.0)
            ins += ["-i", str(f)]; mx = min(L - on, c.get("max", 4)); c = dict(c, gain=c.get("gain", -12) + lift)
            chain = f"[{n}:a]atrim={on:.3f}:{on + mx:.3f},asetpts=N/SR/TB,afade=t=out:st={max(0, mx - 0.15):.3f}:d=0.15"
        ms = int(c["t"] * 1000)
        chains.append(chain + f",volume={c.get('gain', -12)}dB,adelay={ms}|{ms}[s{i}]")
        (music if c["id"] in MUSIC else labels).append(f"[s{i}]"); n += 1
    if music:                                     # music bed ducked under the narrator (sidechain on the voice)
        chains[0] = chains[0].replace("[v]", "[v0]") + ";[v0]asplit=2[v][vk]"
        chains.append("".join(music) + f"amix=inputs={len(music)}:normalize=0,apad=whole_dur={end}[mus]")
        chains.append("[mus][vk]sidechaincompress=threshold=0.04:ratio=5:attack=30:release=400:makeup=1[md]"); labels.append("[md]")
    if tl.get("voice_first"):                     # an expressive narrator: his whispers levelled up, every effect dips while he speaks
        r_, d_ = tl["voice_first"]; fx = labels[1:]; k = len(fx)      # [voice ratio, effects ratio]; level only: never his speed or pitch
        comp = f"acompressor=threshold=0.012:ratio={r_}:attack=6:release=160:knee=6"
        q = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(Path(ep) / "vo.mp3"), "-af", comp + ",loudnorm=print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
        up = -16.5 - float(json.loads(q[q.rindex("{"):q.rindex("}") + 1])["input_i"])      # takes differ by 7 dB between voices: always the same level into the mix
        chains[0] = chains[0].replace("[0:a]", f"[0:a]{comp},volume={up:.1f}dB,alimiter=limit=0.9:level=false:attack=2:release=60,", 1)
        if fx:                                    # (an episode can lose every effect: then just the levelled voice)
            chains[0] = chains[0].replace("asplit=2[v][vk]", "asplit=3[v][vk][vf]") if music else chains[0].replace("[v]", "[v0]") + ";[v0]asplit=2[v][vf]"
            chains.append("".join(fx) + f"amix=inputs={k}:normalize=0,apad=whole_dur={end}[fx]")
            chains.append(f"[fx][vf]sidechaincompress=threshold=0.02:ratio={d_}:attack=12:release=260:makeup=1[fxd]"); labels = ["[v]", "[fxd]"]
            if tl.get("stem"): labels = [f"[{tl['stem']}]"]; chains.append("[fxd]anullsink" if tl["stem"] == "v" else "[v]anullsink")     # measuring only
    fc = ";".join(chains) + ";" + "".join(labels) + f"amix=inputs={len(labels)}:normalize=0:duration=first,atrim=0:{end},loudnorm=I=-14:TP=-1.5:LRA=11[a]"
    if tl.get("static"):                          # one fixed gain + limiter: quiet beats stay quiet (dynamic loudnorm lifts them)
        raw = Path(out) / "_raw.wav"; pre = fc.replace(",loudnorm=I=-14:TP=-1.5:LRA=11[a]", "[a]")
        subprocess.run(["ffmpeg", "-v", "error", "-y"] + ins + ["-filter_complex", pre, "-map", "[a]", "-ar", "48000", "-c:a", "pcm_f32le", str(raw)], check=True)
        r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(raw), "-af", "loudnorm=print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
        g = -14 - float(json.loads(r[r.rindex("{"):r.rindex("}") + 1])["input_i"])
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af", f"volume={g:.2f}dB,alimiter=limit=0.72:level=false:attack=3:release=80",
                        "-ar", "48000", str(Path(out) / "audio.wav")], check=True)
        raw.unlink(); print(f"audio.wav: fixed gain {g:+.1f} dB"); return
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + ins + ["-filter_complex", fc, "-map", "[a]", "-ar", "48000", str(Path(out) / "audio.wav")], check=True)
    print("audio.wav:", round(length(Path(out) / "audio.wav"), 2), "s;", len(labels) - 1, "sound cues")


if __name__ == "__main__":
    {"fetch": lambda: fetch(*sys.argv[2:4]), "mix": lambda: mix(*sys.argv[2:5])}[sys.argv[1]]()
