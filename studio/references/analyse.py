"""Reference analysis pipeline (user request 2026-12-04): a YouTube link or a local video file in, measured creative
characteristics out. Local tools only (yt-dlp, ffmpeg, numpy): production never depends on one AI service.
Gemini (via the /watch skill) is an optional extra for what needs listening; see --gemini.

    python3 studio/references/analyse.py URL_OR_FILE --id ref02_xyz            # new reference -> studio/references/ref02_xyz/
    python3 studio/references/analyse.py FILE --id ours_gravity_v5 --words BOARD_OR_WORDS.json --ours
    python3 studio/references/analyse.py --compare ref01_A9W1Bc81yCo ours_gravity_v5   # side-by-side table
    python3 studio/references/analyse.py URL --id ref02_xyz --gemini           # also ask Gemini (backoff, 4 tries max)

Writes into the folder: measurements.json, measured.md (timestamped tables), sheet_*.png (a frame every 2 s),
transcript.txt, and (with --gemini) gemini.md. Claude then writes analysis.md (creative observations, marked as
subjective) + techniques.md, and merges them into STYLE_GUIDE.md (README.md). Downloads stay outside git.

What is MEASURED here: duration, hard cuts and shot lengths, on-screen motion per second (animation/camera
activity), static stretches, loudness curve, integrated loudness and range, pauses, the floor under the voice,
narrator pitch and its range, words, words per minute, sentence lengths, word gaps, caption timing (YouTube
automatic captions carry per-word times), the hook (words and cuts in the first 3 s).
What is NOT (needs listening: Gemini or a person): voice character, emotion, music style, which sound effects.
"""
import argparse, glob, json, os, re, subprocess, sys, time
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
CACHE = Path(os.environ.get("REF_CACHE", Path.home() / ".cache/never-solved-refs"))
WATCH = sorted(glob.glob(str(Path.home() / ".claude/plugins/cache/claude-video/watch/*/skills/watch/scripts/watch.py")))


def sh(*a, **k):
    return subprocess.run(list(a), capture_output=True, text=True, **k)


# ---------------------------------------------------------------- fetch
def fetch(src, work):
    work.mkdir(parents=True, exist_ok=True)
    if os.path.exists(src):
        return Path(src).resolve(), None, {"title": Path(src).name, "source": str(Path(src).resolve())}
    v = work / "video.mp4"
    if not v.exists():
        r = sh("yt-dlp", "-q", "-f", "bv*[height<=720]+ba/b[height<=720]/b", "--merge-output-format", "mp4", "-o", str(v), src)
        if r.returncode:
            sys.exit("download failed: " + r.stderr[-400:])
    sh("yt-dlp", "-q", "--skip-download", "--write-auto-subs", "--write-subs", "--sub-langs", "en.*,en",
       "--sub-format", "json3", "-o", str(work / "subs"), src)
    meta = json.loads(sh("yt-dlp", "-j", "--skip-download", src).stdout or "{}")
    subs = sorted(work.glob("subs*.json3"))
    return v, (subs[0] if subs else None), {"title": meta.get("title"), "uploader": meta.get("uploader"), "source": src}


def words_from_json3(p):
    """YouTube automatic captions: per-word start times (tOffsetMs). End = next word's start (capped)."""
    ev = json.load(open(p)).get("events", [])
    out = []
    for e in ev:
        t0 = e.get("tStartMs", 0)
        for s in e.get("segs") or []:
            w = s.get("utf8", "").strip()
            if not w or w == "\n":
                continue
            out.append({"w": w, "s": (t0 + s.get("tOffsetMs", 0)) / 1000})
    out.sort(key=lambda x: x["s"])
    for i, w in enumerate(out):
        nxt = out[i + 1]["s"] if i + 1 < len(out) else w["s"] + 0.4
        w["e"] = min(nxt, w["s"] + 0.8)
        w["end"] = bool(re.search(r"[.?!]$", w["w"]))
    return out


def words_from_file(p):
    d = json.load(open(p))
    return d["words"] if isinstance(d, dict) else d


# ---------------------------------------------------------------- picture
def probe(v):
    r = json.loads(sh("ffprobe", "-v", "error", "-show_entries", "format=duration:stream=width,height,r_frame_rate",
                      "-of", "json", str(v)).stdout)
    st = [s for s in r["streams"] if "width" in s][0]
    return float(r["format"]["duration"]), st["width"], st["height"]


def cuts(v, th=0.18, merge=0.25):
    r = sh("ffmpeg", "-v", "info", "-i", str(v), "-vf", f"select='gt(scene,{th})',showinfo", "-an", "-f", "null", "-")
    ts = [float(x) for x in re.findall(r"pts_time:([0-9.]+)", r.stderr)]
    out = []
    for t in ts:
        if not out or t - out[-1] > merge:
            out.append(round(t, 2))
    return out


def motion(v, fps=10):
    """Mean absolute luma change between frames (64x114 grey), per second. A proxy for how much moves on screen
    (animation + camera). Cuts are excluded (they would dominate)."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(v), "-vf", f"fps={fps},scale=64:114,format=gray", "-f", "rawvideo", "-"],
                       capture_output=True).stdout
    a = np.frombuffer(r, np.uint8).reshape(-1, 114, 64).astype(np.float32)
    d = np.abs(np.diff(a, axis=0)).mean(axis=(1, 2))
    d[d > 40] = np.nan                                     # hard cuts
    n = len(d) // fps
    return [round(float(np.nanmean(d[i * fps:(i + 1) * fps])), 2) for i in range(n)]


def sheets(v, out, dur):
    for f in glob.glob(str(out / "sheet_*.png")):
        os.remove(f)
    sh("ffmpeg", "-v", "error", "-i", str(v), "-vf", "fps=0.5,scale=180:-1,tile=9x2:padding=2", str(out / "sheet_%02d.png"))


# ---------------------------------------------------------------- sound
def audio(v):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(v), "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         capture_output=True).stdout
    a = np.frombuffer(raw, "<i2") / 32768.0
    sr = 16000
    if len(a) < sr:
        return {}
    w = sr // 2
    db = [round(float(20 * np.log10(np.sqrt((a[i:i + w] ** 2).mean()) + 1e-9)), 1) for i in range(0, len(a) - w + 1, w)]
    r = sh("ffmpeg", "-v", "info", "-i", str(v), "-af", "ebur128", "-f", "null", "-").stderr
    I = re.findall(r"I:\s+(-?[0-9.]+) LUFS", r); LRA = re.findall(r"LRA:\s+([0-9.]+) LU", r)
    r = sh("ffmpeg", "-v", "info", "-i", str(v), "-af", "silencedetect=n=-38dB:d=0.25", "-f", "null", "-").stderr
    ss = [float(x) for x in re.findall(r"silence_start: ([0-9.]+)", r)]
    se = [float(x) for x in re.findall(r"silence_end: ([0-9.]+)", r)]
    sil = [(round(s, 2), round(e - s, 2)) for s, e in zip(ss, se)]
    # pitch (autocorrelation on 70-1000 Hz; on a mixed track music can bias it)
    try:
        import scipy.signal as sg
        b, aa = sg.butter(4, [70, 1000], "band", fs=sr); x0 = sg.lfilter(b, aa, a)
    except Exception:
        x0 = a
    f0 = []
    n, h = 640, 320
    for i in range(0, len(x0) - n, h):
        x = x0[i:i + n]
        if np.sqrt((x ** 2).mean()) < 0.02:
            continue
        x = x - x.mean(); c = np.correlate(x, x, "full")[n - 1:]; c /= c[0] + 1e-9
        lo, hi = sr // 320, sr // 70; k = lo + int(np.argmax(c[lo:hi]))
        if c[k] > 0.55:
            f0.append(sr / k)
    f0 = np.array(f0)
    pitch = {}
    if len(f0) > 50:
        st = 12 * np.log2(f0 / np.median(f0))
        pitch = {"median_hz": round(float(np.median(f0))), "range_semitones_p10_p90": round(float(np.percentile(st, 90) - np.percentile(st, 10)), 1)}
    return {"loudness_db_per_half_second": db, "integrated_lufs": float(I[-1]) if I else None,
            "loudness_range_lu": float(LRA[-1]) if LRA else None, "floor_db_p5": round(float(np.percentile(db, 5)), 1),
            "peak_db_p95": round(float(np.percentile(db, 95)), 1), "pauses_over_0_25s": sil,
            "pause_total_s": round(sum(d for _, d in sil), 2), "pitch": pitch}


# ---------------------------------------------------------------- words
def text_stats(words, dur):
    if not words:
        return {}
    clean = [re.sub(r"[^\w'’-]", "", w["w"]) for w in words]
    clean = [c for c in clean if c]
    span = words[-1]["e"] - words[0]["s"]
    sents, cur = [], []
    for w in words:
        cur.append(w)
        if w.get("end"):
            sents.append(cur); cur = []
    if cur:
        sents.append(cur)
    gaps = [round(words[i + 1]["s"] - words[i]["e"], 2) for i in range(len(words) - 1)]
    per5 = [sum(1 for w in words if k * 5 <= w["s"] < k * 5 + 5) / 5 * 60 for k in range(int(dur // 5) + 1)]
    return {"words": len(clean), "speech_span_s": round(span, 2), "wpm": round(len(clean) / max(span, 0.1) * 60),
            "wpm_per_5s": [round(x) for x in per5], "sentences": len(sents),
            "words_per_sentence": round(len(clean) / max(len(sents), 1), 1),
            "sentence_lengths": [len(s) for s in sents], "first_word_s": round(words[0]["s"], 2),
            "words_in_first_3s": sum(1 for w in words if w["s"] < 3),
            "word_gaps_over_0_3s": [(round(words[i]["e"], 2), g) for i, g in enumerate(gaps) if g > 0.3],
            "sentences_text": [" ".join(w["w"] for w in s) for s in sents]}


# ---------------------------------------------------------------- report
def report(m, out):
    d, c, sd = m["duration_s"], m["cuts"], m["shots"]
    L = [f"# Measured characteristics: {m['id']}", "",
         f"Source: {m['meta'].get('source')} · title: {m['meta'].get('title')} · {d:.1f} s · {m['size']}",
         f"Generated by studio/references/analyse.py on {m['date']}. Everything here is measured, none of it judged.", "",
         "## Picture",
         f"- Hard cuts: {len(c)} → {len(sd)} shots; average shot {np.mean(sd):.2f} s, median {np.median(sd):.2f} s, "
         f"longest {max(sd):.1f} s.",
         f"- Cut times: {', '.join(f'{x:.1f}' for x in c)}",
         f"- On-screen motion (mean luma change, 0-255 scale, per second): mean {np.nanmean(m['motion']):.2f}; "
         f"seconds below 0.5 (near-static): {sum(1 for x in m['motion'] if x == x and x < 0.5)} of {len(m['motion'])}.",
         f"- Motion per second: {m['motion']}", "", "## Sound"]
    a = m.get("audio", {})
    if a:
        L += [f"- Integrated loudness {a['integrated_lufs']} LUFS, loudness range {a['loudness_range_lu']} LU; "
              f"level p5 {a['floor_db_p5']} dB / p95 {a['peak_db_p95']} dB (0.5 s RMS).",
              f"- Pauses ≥ 0.25 s below -38 dB: {len(a['pauses_over_0_25s'])}, total {a['pause_total_s']} s: {a['pauses_over_0_25s']}",
              f"- Narrator pitch (mixed track): {a['pitch']}",
              f"- Loudness per 0.5 s: {a['loudness_db_per_half_second']}"]
    t = m.get("text", {})
    L += ["", "## Narration and captions"]
    if t:
        L += [f"- {t['words']} words, {t['sentences']} sentences ({t['words_per_sentence']} words each; lengths {t['sentence_lengths']}).",
              f"- {t['wpm']} words per minute over the speech span ({t['speech_span_s']} s); per 5 s: {t['wpm_per_5s']}.",
              f"- First word at {t['first_word_s']} s; {t['words_in_first_3s']} words in the first 3 s.",
              f"- Word gaps > 0.3 s (from word timings): {t['word_gaps_over_0_3s']}",
              f"- Word timing source: {m.get('words_source')}", "", "## Transcript by sentence"]
        L += [f"{i + 1}. {s}" for i, s in enumerate(t["sentences_text"])]
    else:
        L += ["- No word timings available (no captions; pass --words)."]
    L += ["", "## Shot list (cut to cut)", "| # | start | end | length |", "|---|---|---|---|"]
    edges = [0.0] + c + [d]
    L += [f"| {i + 1} | {edges[i]:.2f} | {edges[i + 1]:.2f} | {edges[i + 1] - edges[i]:.2f} |" for i in range(len(edges) - 1)]
    (out / "measured.md").write_text("\n".join(L) + "\n")


def analyse(a):
    out = HERE / a.id
    out.mkdir(parents=True, exist_ok=True)
    v, subs, meta = fetch(a.src, CACHE / a.id)
    dur, W, H = probe(v)
    c = [x for x in cuts(v) if 0.2 < x < dur - 0.2]
    edges = [0.0] + c + [dur]
    words, wsrc = [], None
    if a.words:
        words, wsrc = words_from_file(a.words), f"file {a.words}"
    elif subs:
        words, wsrc = words_from_json3(subs), "YouTube automatic captions (per-word start times; ±0.3 s)"
    m = {"id": a.id, "date": time.strftime("%Y-%m-%d"), "meta": meta, "ours": a.ours, "duration_s": round(dur, 2),
         "size": f"{W}x{H}", "cuts": c, "shots": [round(edges[i + 1] - edges[i], 2) for i in range(len(edges) - 1)],
         "motion": motion(v), "audio": audio(v), "text": text_stats(words, dur), "words_source": wsrc}
    json.dump(m, open(out / "measurements.json", "w"), indent=1)
    if words:
        (out / "transcript.txt").write_text("\n".join(f"[{w['s']:6.2f}] {w['w']}" for w in words) + "\n")
    sheets(v, out, dur)
    report(m, out)
    print(f"{out}: measured.md, measurements.json, sheets; {len(c)} cuts, {m['text'].get('wpm')} wpm")
    if a.gemini:
        gemini(a.src if not os.path.exists(a.src) else str(v), out)


QUESTION = ("Creative reference study for an animated YouTube Short. Separate MEASURED facts from SUBJECTIVE opinion. "
            "Describe, with timestamps: the narrator's personality, vocal energy, emotional delivery and emphasis; how "
            "suspense is built; the music (style, instruments, tempo, where it changes or stops, volume against the voice); "
            "every sound effect and what it is synced to; comedic delivery and timing of each joke; how the ending lands.")


def gemini(src, out, waits=(0, 120, 480, 1200)):
    """Ask Gemini (through the /watch skill) with backoff; stops after len(waits) tries. Never required."""
    if not WATCH:
        print("gemini: /watch skill not installed; skipped"); return False
    for i, w in enumerate(waits):
        time.sleep(w)
        r = sh(sys.executable, WATCH[-1], src, "--engine", "gemini", "--question", QUESTION,
               env=dict(os.environ, WATCH_GEMINI_TIMEOUT="900"))
        txt = r.stdout + r.stderr
        if "## Answer" in txt and "(failed)" not in txt:
            (out / "gemini.md").write_text("# Gemini (listened): subjective observations, not measurements\n\n"
                                           f"Retrieved {time.strftime('%Y-%m-%d %H:%M')}.\n\n" + txt[txt.index("## Answer"):])
            print(f"gemini: ok on try {i + 1}"); return True
        why = re.findall(r"Gemini [a-z]+:.{0,120}", txt)
        print(f"gemini try {i + 1} failed: {why[0] if why else txt[-200:]}")
    (out / "gemini_status.txt").write_text(f"{time.strftime('%Y-%m-%d %H:%M')}: Gemini unavailable after {len(waits)} tries\n")
    return False


def compare(ids):
    ms = [json.load(open(HERE / i / "measurements.json")) for i in ids]
    rows = [("length (s)", lambda m: f"{m['duration_s']:.1f}"),
            ("hard cuts", lambda m: len(m["cuts"])),
            ("average shot (s)", lambda m: f"{np.mean(m['shots']):.2f}"),
            ("on-screen motion (mean)", lambda m: f"{np.nanmean(m['motion']):.2f}"),
            ("near-static seconds", lambda m: sum(1 for x in m["motion"] if x == x and x < 0.5)),
            ("words", lambda m: m["text"].get("words", "-")),
            ("words per minute", lambda m: m["text"].get("wpm", "-")),
            ("words per sentence", lambda m: m["text"].get("words_per_sentence", "-")),
            ("first word at (s)", lambda m: m["text"].get("first_word_s", "-")),
            ("word gaps > 0.3 s", lambda m: len(m["text"].get("word_gaps_over_0_3s", [])) if m["text"] else "-"),
            ("pauses ≥ 0.25 s (audio)", lambda m: len(m["audio"].get("pauses_over_0_25s", []))),
            ("integrated loudness (LUFS)", lambda m: m["audio"].get("integrated_lufs")),
            ("loudness range (LU)", lambda m: m["audio"].get("loudness_range_lu")),
            ("level floor p5 (dB)", lambda m: m["audio"].get("floor_db_p5")),
            ("pitch range p10-p90 (st)", lambda m: m["audio"].get("pitch", {}).get("range_semitones_p10_p90"))]
    L = ["| measure | " + " | ".join(ids) + " |", "|---|" + "---|" * len(ids)]
    for name, f in rows:
        L.append(f"| {name} | " + " | ".join(str(f(m)) for m in ms) + " |")
    print("\n".join(L))
    return "\n".join(L)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("src", nargs="?")
    p.add_argument("--id")
    p.add_argument("--words", help="words.json or board.json with 'words' (our own videos)")
    p.add_argument("--ours", action="store_true")
    p.add_argument("--gemini", action="store_true")
    p.add_argument("--gemini-only", action="store_true")
    p.add_argument("--compare", nargs="+")
    a = p.parse_args()
    if a.compare:
        t = compare(a.compare)
        (HERE / ("comparison_" + "_vs_".join(x.split("_")[0] for x in a.compare) + ".md")).write_text(t + "\n")
    elif a.gemini_only:
        gemini(a.src, HERE / a.id)
    else:
        analyse(a)
