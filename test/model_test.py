"""Seedance 2.0 Fast model test on fal.ai: see real clips and real cost before building the bot.

    ~/town-shorts/.venv/bin/python test/model_test.py probe     # free: checks the fal key
    ~/town-shorts/.venv/bin/python test/model_test.py run       # the whole test (~$5.75 estimated)
    ~/town-shorts/.venv/bin/python test/model_test.py spend     # what has been spent so far

`run` does, skipping anything already made (so re-running only redoes what failed):
  1. start.png       Seedream 4.5 start image (characters big, room for the title)          ~$0.04
  2. c480_1..3.mp4   3 x 10 s Seedance clips at 480p, each starting on the last frame of the one before  ~$3.27
  3. volcano_480.mp4 the full test Short: title card on frame 0, Brian voice, captions, upscaled to 1080x1920
  4. c720_1.mp4      clip 1 again at 720p, to compare sharpness                              ~$2.42
fal returns no usage numbers, so each clip's cost is worked out from its real size and length with fal's published
formula (tokens = w*h*seconds*24/1024 at $0.0112 per 1,000) and logged to test/out/spend.jsonl. Check it against
fal's billing page after the test. It stops before any call that would take the test past TEST_CAP_USD.
"""
import asyncio
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "test" / "out"
STORY = json.loads((ROOT / "test" / "story.json").read_text())
FONT = ROOT / "assets" / "fonts" / "Montserrat-900.ttf"
SPEND = OUT / "spend.jsonl"

QUEUE = "https://queue.fal.run/"
VIDEO_MODEL = "bytedance/seedance-2.0/fast/image-to-video"
IMAGE_MODEL = "fal-ai/bytedance/seedream/v4.5/text-to-image"
TEST_CAP_USD = 10.0
USD_PER_1K_TOKENS = 0.0112      # fal's page also shows $0.014 in one place: the test tells us which is real
IMAGE_USD = 0.04
EST_SIZE = {"480p": (480, 864), "720p": (720, 1280)}

VOICE, RATE, PITCH = "en-US-BrianNeural", "-19%", "+22Hz"   # town-shorts defaults: speed 0.81 (~160 wpm)


def key():
    for line in (ROOT / "keys.env").read_text().splitlines():
        if line.startswith("FAL_KEY=") and line.split("=", 1)[1].strip():
            return line.split("=", 1)[1].strip()
    sys.exit("No FAL_KEY in keys.env yet.")


def http(url, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": f"Key {key()}", "Content-Type": "application/json"},
                                 method="POST" if body is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{url.split('?')[0]} -> HTTP {e.code}: {e.read()[:400].decode(errors='replace')}") from None


def fal(model, body, label):
    """Submit to fal's queue, wait, return the result JSON."""
    t0 = time.time()
    sub = http(QUEUE + model, body)
    print(f"{label}: request {sub['request_id']} ...", flush=True)
    while True:
        time.sleep(10)
        st = http(sub["status_url"])
        if st.get("status") == "COMPLETED":
            break
        if time.time() - t0 > 1800:
            raise RuntimeError(f"{label}: still not done after 30 min")
    res = http(sub["response_url"])
    if "detail" in res and not any(k in res for k in ("video", "images")):
        raise RuntimeError(f"{label}: {res['detail']}")
    return res, (time.time() - t0) / 60


def spent():
    return sum(json.loads(l)["usd"] for l in SPEND.read_text().splitlines()) if SPEND.exists() else 0.0


def log_spend(step, **kw):
    with SPEND.open("a") as f:
        f.write(json.dumps({"step": step, "time": time.strftime("%Y-%m-%d %H:%M:%S"), **kw}) + "\n")


def guard(est, what):
    if spent() + est > TEST_CAP_USD:
        sys.exit(f"Stopping before {what}: ${spent():.2f} spent + ~${est:.2f} would pass the ${TEST_CAP_USD} test cap.")


def download(url, path):
    with urllib.request.urlopen(url, timeout=300) as r:
        path.write_bytes(r.read())


def probe(path):
    o = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                 "stream=width,height:format=duration", "-of", "json", str(path)])
    j = json.loads(o)
    return j["streams"][0]["width"], j["streams"][0]["height"], float(j["format"]["duration"])


# ---- 1. start image --------------------------------------------------------------------------------------
def start_image():
    p, u = OUT / "start.png", OUT / "start.url"
    if p.exists() and u.exists():
        return u.read_text().strip()
    guard(IMAGE_USD, "the start image")
    r, mins = fal(IMAGE_MODEL, {"prompt": STORY["style"] + " " + STORY["start_image"],
                                "image_size": {"width": 1440, "height": 2560}, "num_images": 1}, "start image")
    url = r["images"][0]["url"]
    download(url, p); u.write_text(url)
    log_spend("start.png", model=IMAGE_MODEL, usd=IMAGE_USD, minutes=round(mins, 1))
    print(f"start image -> {p}")
    return url


# ---- 2/4. clips ------------------------------------------------------------------------------------------
def clip(name, prompt, first_frame_url, res):
    mp4, last = OUT / f"{name}.mp4", OUT / f"{name}_last.url"
    if mp4.exists() and last.exists():
        return mp4, last.read_text().strip()
    w, h = EST_SIZE[res]
    guard(w * h * 10 * 24 / 1024 / 1000 * USD_PER_1K_TOKENS, name)
    r, mins = fal(VIDEO_MODEL, {"prompt": STORY["style"] + " " + prompt, "image_url": first_frame_url,
                                "resolution": res, "aspect_ratio": "9:16", "duration": "10",
                                "generate_audio": False, "return_last_frame": True}, name)
    download(r["video"]["url"], mp4)
    last_url = (r.get("last_frame") or {}).get("url")
    if not last_url:        # fallback: cut the last frame ourselves (then it has to be uploaded; not needed so far)
        raise RuntimeError(f"{name}: fal returned no last_frame")
    last.write_text(last_url)
    W, H, secs = probe(mp4)
    tokens = W * H * secs * 24 / 1024
    usd = tokens / 1000 * USD_PER_1K_TOKENS
    log_spend(name, model=VIDEO_MODEL, res=res, size=f"{W}x{H}", seconds=round(secs, 2), tokens=round(tokens),
              usd=round(usd, 4), usd_if_0014=round(tokens / 1000 * 0.014, 4), minutes=round(mins, 1))
    print(f"{name}: {W}x{H} {secs:.1f}s in {mins:.1f} min = ~${usd:.2f}")
    return mp4, last_url


# ---- 5. assemble -----------------------------------------------------------------------------------------
def voice():
    mp3, words = OUT / "vo.mp3", OUT / "words.json"
    if mp3.exists() and words.exists():
        return mp3, json.loads(words.read_text())
    import edge_tts

    async def go():
        c = edge_tts.Communicate(STORY["script"], VOICE, rate=RATE, pitch=PITCH, boundary="WordBoundary")
        out = []
        with mp3.open("wb") as f:
            async for ch in c.stream():
                if ch["type"] == "audio":
                    f.write(ch["data"])
                elif ch["type"] == "WordBoundary":
                    out.append({"w": ch["text"], "s": ch["offset"] / 1e7, "e": (ch["offset"] + ch["duration"]) / 1e7})
        return out
    w = asyncio.run(go())
    words.write_text(json.dumps(w))
    return mp3, w


def cover_png():
    """Frame-0 title card: huge bold yellow/white text, thick black outline, top third (over the start image)."""
    from PIL import Image, ImageDraw, ImageFont
    p = OUT / "title.png"
    W, H = 1080, 1920
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    words, lines, size = STORY["cover_text"].split(), [], 150
    while True:
        f = ImageFont.truetype(str(FONT), size)
        lines, cur = [], ""
        for w in words:
            t = (cur + " " + w).strip()
            if d.textlength(t, font=f) <= W - 100 or not cur:
                cur = t
            else:
                lines.append(cur); cur = w
        lines.append(cur)
        if max(d.textlength(l, font=f) for l in lines) <= W - 100 and len(lines) <= 4:
            break
        size -= 6
    y = 140
    for i, line in enumerate(lines):
        x = (W - d.textlength(line, font=f)) / 2
        fill = (255, 230, 0) if i == 0 else (255, 255, 255)
        d.text((x, y), line, font=f, fill=fill, stroke_width=14, stroke_fill=(0, 0, 0))
        y += int(size * 1.1)
    img.save(p)
    return p


def captions_ass(words):
    """Two words at a time, bold white with black outline, a bit below the middle (his 'Quick' look, lower/smaller)."""
    def ts(s):
        return f"{int(s // 3600)}:{int(s % 3600 // 60):02d}:{s % 60:05.2f}"
    head = ("[Script Info]\nPlayResX: 1080\nPlayResY: 1920\n\n[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, Outline, Shadow, Alignment, MarginV\n"
            "Style: C,Montserrat Black,92,&H00FFFFFF,&H00000000,&H64000000,1,7,3,2,560\n\n"
            "[Events]\nFormat: Layer, Start, End, Style, Text\n")
    # mark sentence ends: walk the script's words alongside the voice's (the voice may join "24 hours" into one)
    toks, k = STORY["script"].split(), 0
    for w in words:
        n = len(w["w"].split())
        w["end"] = toks[min(k + n, len(toks)) - 1][-1:] in ".!?,"
        k += n
    groups, cur = [], []
    for w in words:                     # at most 2 words per caption, never across a full stop
        cur.append(w)
        if len(cur) == 2 or w["end"]:
            groups.append(cur); cur = []
    if cur:
        groups.append(cur)
    ev = []
    for i, g in enumerate(groups):
        end = groups[i + 1][0]["s"] if i + 1 < len(groups) else g[-1]["e"] + 0.4
        ev.append(f"Dialogue: 0,{ts(g[0]['s'])},{ts(end)},C,{' '.join(x['w'] for x in g).upper()}")
    p = OUT / "captions.ass"
    p.write_text(head + "\n".join(e for e in ev if e) + "\n")
    return p


def assemble(clips, out_name):
    mp3, words = voice()
    title, ass = cover_png(), captions_ass(words)
    vo_len = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                            "-of", "csv=p=0", str(mp3)]).decode())
    lst = OUT / "list.txt"
    lst.write_text("".join(f"file '{c.name}'\n" for c in clips))
    joined = OUT / "joined.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy",
                    str(joined)], check=True)
    vid_len = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                             "-of", "csv=p=0", str(joined)]).decode())
    total = max(vo_len + 0.6, 1)
    speed = vid_len / total            # stretch/squeeze the pictures to the voice length (his CapCut speed trick)
    out = OUT / out_name
    fc = (f"[0:v]setpts=PTS/{speed:.4f},scale=1080:1920:flags=lanczos,eq=saturation=1.15,"
          f"ass={ass.name}:fontsdir={FONT.parent}[v];"
          f"[2:v]format=rgba,fade=t=out:st=1.3:d=0.3:alpha=1[t];[v][t]overlay=0:0:enable='lt(t,1.6)'[o]")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", joined.name, "-i", mp3.name, "-loop", "1", "-t", "1.6",
                    "-i", title.name, "-filter_complex", fc, "-map", "[o]", "-map", "1:a", "-t", f"{total:.2f}",
                    "-c:v", "libx264", "-preset", "veryfast", "-threads", "2", "-crf", "20", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "160k", "-r", "30", out.name], check=True, cwd=OUT)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", out.name, "-frames:v", "1", f"{out.stem}_frame0.png"],
                   check=True, cwd=OUT)
    print(f"assembled -> {out} ({total:.1f}s, pictures x{speed:.2f} speed)")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    if cmd == "spend":
        for l in SPEND.read_text().splitlines() if SPEND.exists() else []:
            print(l)
        print(f"total ${spent():.2f} of ${TEST_CAP_USD} test cap (estimate: compare with fal's billing page)")
        return
    if cmd == "probe":   # status of a made-up request: costs nothing, tells us if the key is accepted
        try:
            http(QUEUE + "bytedance/seedance-2.0/requests/00000000-0000-0000-0000-000000000000/status")
        except RuntimeError as e:
            print(e, "\n(401/403 = bad key; 404/400 = key accepted)")
        return
    first = start_image()
    clips = []
    for i, prompt in enumerate(STORY["clips"], 1):
        mp4, first = clip(f"c480_{i}", prompt, first, "480p")
        clips.append(mp4)
    assemble(clips, "volcano_480.mp4")
    try:
        clip("c720_1", STORY["clips"][0], (OUT / "start.url").read_text().strip(), "720p")
    except RuntimeError as e:
        print(f"c720_1 skipped: {e}")
    print(f"\nTest spend so far: ${spent():.2f}")


if __name__ == "__main__":
    main()
