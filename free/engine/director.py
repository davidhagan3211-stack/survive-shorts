"""Story folder (plan.json + vo.mp3 + words.json) -> frames -> the finished video.

Every time in a plan is [beat, seconds-after]: beat n starts when sentence n starts in the voice (a touch early, so
the picture leads the words). So plans never need re-timing when the voice changes.

plan.json (see free/stories/volcano_dave/plan.json for a full example):
  title_text, voice_text, biome, cover_on
  actors:  {id: {look, track: [[b,o,{x,y,facing}]], act: [[b,o,name]], face: [[b,o,name]], state: [[b,o,{...}]]}}
  props:   [{id, type, track: [[b,o,{...}]], attach: "actor.point", z: -1|1}]   type "rope": from/to anchors
  camera:  [[b,o,{shot: close|medium|full|wide|feet|cover, on: id} | {frame: [ids], pad} | {x,y,zoom}, in_seconds]]
  sky:     [[b,o,{tod}]]  (0 day, 1 sunset, 2 night)   env: [[b,o,{...}]]   weather: [[b,o,kind|null]]
  fx:      [[b,o,{type: shake|pop|burst|emit|flash, ...}]]   badges: [[b,o,"TEXT"]]
"""
import json
import math
import os
import subprocess
import sys
from multiprocessing import Pool
from pathlib import Path

from PIL import Image, ImageDraw

from . import biomes, fx, props, rig
from .core import FPS, GROUND, H, SS, W, Steps, Track, clamp, ease, lerp, noise

SHOTS = {  # zoom, how far above the feet the frame centre sits
    "cover": (1.55, 560), "close": (1.5, 320), "medium": (1.2, 330), "full": (1.06, 350), "wide": (0.82, 400),
    "feet": (1.32, 215), "low": (0.74, 690),       # low = hero small at the bottom, the sky / a storm towering above
}
STEP_FIELDS = (str, bool, type(None))
LINES = ("rope", "string")
FLAGS = {"show", "eyes", "driver", "engine", "knot", "clang", "on", "sniff"}   # on/off fields: switch, never ease      # drawn between anchors: {"type": "string", "from": ..., "via": [...], "to": ...}


class Fields:
    """Keys of dicts -> numbers ease, words/flags switch at their key time."""

    def __init__(self, keys, default=None):
        per = {}
        for t, v in sorted(keys, key=lambda k: k[0]):
            for k, val in v.items():
                per.setdefault(k, []).append((t, val))
        for k, val in (default or {}).items():
            per.setdefault(k, []).insert(0, (-1.0, val))
        self.f = {}
        for k, ks in per.items():
            if k not in FLAGS and all(isinstance(v, (int, float)) and not isinstance(v, bool) for _, v in ks):
                self.f[k] = Track([(t, {k: v}) for t, v in ks])
            else:
                self.f[k] = Steps(ks)

    def at(self, t):
        out = {}
        for k, tr in self.f.items():
            out[k] = tr.at(t)[k] if isinstance(tr, Track) else tr.at(t)[0]
        return out


class Story:
    def __init__(self, folder, fake=None):
        """fake = number of sentences: no voice needed, every beat 2.4 s (for checking a plan before the voice)."""
        self.dir = Path(folder).resolve()
        self.plan = json.loads((self.dir / "plan.json").read_text())
        if fake:
            self.words, self.vo_len = [], fake * 2.4
            self.beats = [i * 2.4 for i in range(fake)]
        else:
            self.words = json.loads((self.dir / "words.json").read_text())
            self.vo_len = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                                         "-of", "csv=p=0", str(self.dir / "vo.mp3")]).decode())
            starts, new = [], True
            for w in self.words:
                if new:
                    starts.append(w["s"])
                    new = False
                if w["end"]:
                    new = True
            self.beats = [0.0] + [max(0.0, s - 0.12) for s in starts[1:]]
        self.total = self.vo_len + 0.7
        self.nframes = round(self.total * FPS)
        p = self.plan
        self.biome = p["biome"]
        self.env = Fields(self.keys(p.get("env", [])))
        self.sky = Fields(self.keys(p.get("sky", [])), {"tod": 0.0, "storm": 0.0, "wind_dir": 1.0})
        self.weather = Steps(self.keys(p.get("weather", [])), biomes.BIOMES[self.biome].get("weather"))
        self.badges = self.keys(p.get("badges", []))
        self.fx = self.keys(p.get("fx", []))
        self.cam_keys = [(self.T(k), k[2], k[3] if len(k) > 3 else 0.6) for k in p["camera"]]
        self.actors = {}
        for i, (aid, a) in enumerate(p.get("actors", {}).items()):
            self.actors[aid] = dict(
                look=a.get("look", {}), seed=i * 1.7,
                track=Fields(self.keys(a.get("track", [])), {"x": 540.0, "y": 0.0, "facing": 0.0}),
                act=Steps(self.keys(a.get("act", [])), "idle"), face=Steps(self.keys(a.get("face", [])), "neutral"),
                state=Fields(self.keys(a.get("state", []))))
        self.props = []
        for pr in p.get("props", []):
            self.props.append(dict(pr, fields=Fields(self.keys(pr.get("track", [])))))

    def T(self, key):
        b, off = key[0], key[1]
        return (self.beats[b] if b < len(self.beats) else self.total) + off

    def keys(self, lst):
        return [(self.T(k), k[2]) for k in lst]

    # ---- one frame -------------------------------------------------------------------------------------
    def scene(self, t):
        """Everything's position at time t (no drawing): anchors for the camera, ropes, effects."""
        env = dict(self.env.at(t))
        sk = self.sky.at(t)
        env["storm"] = sk["storm"]
        wind = clamp(max(sk["storm"], env.get("wind", 0)))
        wdir = 1 if sk["wind_dir"] >= 0 else -1
        B = biomes.BIOMES[self.biome]
        anchors, actors, plist = {}, [], []
        dunes = []
        for pr in self.props:
            if pr["type"] in LINES or pr.get("attach"):
                continue
            v = pr["fields"].at(t)
            if v.get("show", 1) < 0.5:
                continue
            if "x" in v:                                   # its speed: wheels turn, legs trot, cars bounce
                v = dict(v, vx=(pr["fields"].at(t + 0.05).get("x", 0) - pr["fields"].at(t - 0.05).get("x", 0)) * 10)
            v = dict(v, wind=wind, tod=sk["tod"])
            a = props.PROPS[pr["type"]](None, None, t, v)
            anchors[pr["id"]] = a
            plist.append((pr, v))
            if pr["type"] == "dune":
                dunes.append(v)
        for aid, a in self.actors.items():
            pos = a["track"].at(t)
            if pos.get("show", 1) < 0.5:                  # hidden (inside a car, off in the storm...)
                continue
            act, since, prev = a["act"].at(t)
            facing = pos["facing"]
            if act in ("walk", "run"):
                vx = a["track"].at(t + 0.05)["x"] - a["track"].at(t - 0.05)["x"]
                if abs(vx) > 0.3:
                    facing = 1 if vx > 0 else -1
            if act == "look":
                facing = 0.9 * math.sin(t * 1.7)
            gy = B["ground_y"](pos["x"], t, env) + pos["y"] - sum(props.dune_h(v, pos["x"]) for v in dunes)
            state = dict(a["state"].at(t))
            state.setdefault("wind", wind)
            state.setdefault("wind_dir", wdir)
            g = rig.layout(t, pos["x"], gy, act, prev, since, facing, state, a["seed"])
            anchors[aid] = g
            actors.append((aid, a, g, state))
        for pr in self.props:
            if pr.get("attach"):
                v = pr["fields"].at(t)
                if v.get("show", 1) < 0.5:
                    continue
                aid, pt = pr["attach"].split(".")
                if aid not in anchors:
                    continue
                v = dict(v, x=anchors[aid][pt][0] + v.get("dx", 0), y=anchors[aid][pt][1] + v.get("dy", 0),
                         wind=wind, tod=sk["tod"])
                anchors[pr["id"]] = props.PROPS[pr["type"]](None, None, t, v)
                plist.append((pr, v))
        ropes = []
        for pr in self.props:
            if pr["type"] in LINES:
                v = pr["fields"].at(t)
                if v.get("show", 1) < 0.5 or (pr["type"] == "rope" and v.get("drop", 0) <= 0.01):
                    continue
                ends = [pr["from"]] + list(pr.get("via", [])) + [pr["to"]]
                pts = [self.anchor(anchors, e) for e in ends]
                if all(pts):
                    if pr["type"] == "rope":
                        a, b = pts[0], pts[-1]
                        xs, ys = (a[0], b[0]), (a[1], b[1])
                        anchors[pr["id"]] = dict(box=(min(xs) - 20, min(ys) - 20, max(xs) + 20, max(ys) + 20))
                    else:
                        v = dict(v, whip=max(v.get("whip", 0), 0.0))
                        anchors[pr["id"]] = props.string_path(None, None, t, pts, v, GROUND + 30)
                    ropes.append((pr["type"], pts, v))
        return env, anchors, actors, plist, ropes

    @staticmethod
    def anchor(anchors, ref):
        if isinstance(ref, (list, tuple)):
            return tuple(ref)
        aid, _, pt = ref.partition(".")
        a = anchors.get(aid)
        if not a:
            return None
        return a.get(pt or "box") if pt else ((a["box"][0] + a["box"][2]) / 2, (a["box"][1] + a["box"][3]) / 2)

    def shot(self, spec, anchors):
        if "zoom" in spec:
            return spec.get("x", 540), spec.get("y", 960), spec["zoom"]
        if "frame" in spec:
            boxes = [anchors[i]["box"] for i in spec["frame"] if i in anchors]
            if not boxes:
                return 540, 1000, 1.0
            pad = spec.get("pad", 120)
            x0, y0 = min(b[0] for b in boxes) - pad, min(b[1] for b in boxes) - pad
            x1, y1 = max(b[2] for b in boxes) + pad, max(b[3] for b in boxes) + pad
            z = clamp(min(W * 0.92 / (x1 - x0), 1250 / (y1 - y0)), spec.get("min", 0.62), spec.get("max", 1.6))
            return (x0 + x1) / 2, (y0 + y1) / 2 + 110 / z, z
        g = anchors.get(spec.get("on", ""))
        if not g:
            return 540, 1000, 1.0
        z, up = SHOTS[spec.get("shot", "medium")]
        feet = g["box"][3] - 30
        return g["hip"][0] + spec.get("dx", 0), feet - up + spec.get("dy", 0), z * spec.get("zoom_k", 1)

    def camera(self, t, anchors):
        ks = self.cam_keys
        k = 0
        for i, (kt, _, _) in enumerate(ks):
            if t >= kt:
                k = i
        cur = self.shot(ks[k][1], anchors)
        if k > 0:
            prev = self.shot(ks[k - 1][1], anchors)
            cur = lerp(prev, cur, ease((t - ks[k][0]) / max(0.05, ks[k][2])))
        cx, cy, z = cur
        end = clamp((t - (self.total - 2.2)) / 2.2)       # the last 2 s always push in a little: never a still end
        z *= 1 + 0.09 * ease(end)
        cx += 7 * noise(t * 0.35, 1)                       # a little handheld drift
        cy += 6 * noise(t * 0.3, 2)
        z *= 1 + 0.012 * noise(t * 0.25, 3)
        for kt, e in self.fx:                              # screen shake
            if e["type"] == "shake" and 0 <= t - kt < e.get("dur", 0.5):
                k2 = (1 - (t - kt) / e.get("dur", 0.5)) ** 2 * e.get("power", 18)
                cx += k2 * noise(t * 47, 5) / z
                cy += k2 * noise(t * 53, 7) / z
        return rig_cam(cx, cy, z)

    def frame(self, i):
        t = i / FPS
        env, anchors, actors, plist, ropes = self.scene(t)
        tod = self.sky.at(t)["tod"]
        cam = self.camera(t, anchors)
        img = Image.new("RGB", (W * SS, H * SS))
        d = ImageDraw.Draw(img, "RGBA")
        biomes.draw_back(d, cam, t, self.biome, tod, env)
        haze = biomes.BIOMES[self.biome].get("haze", (150, 170, 205))
        img = fx.tint(img, tod, env.get("storm", 0), haze)          # the world darkens; what follows stays clean
        d = ImageDraw.Draw(img, "RGBA")
        for pr, v in plist:
            if pr.get("z", 1) < 0:
                props.PROPS[pr["type"]](d, cam, t, v)
        for aid, a, g, state in actors:
            rig.draw(d, cam, g, t, a["look"], a["face"].at(t)[0], state, a["seed"])
        for pr, v in plist:
            if pr.get("z", 1) >= 0:
                props.PROPS[pr["type"]](d, cam, t, v)
        for kind, pts, v in ropes:
            if kind == "rope":
                props.rope(d, cam, t, pts[0], pts[-1], v.get("drop", 1), v.get("sway", 1))
            else:
                props.string_path(d, cam, t, pts, v, GROUND + 30)
        if self.biome in ("desert", "arctic"):             # feet kick up sand / snow
            for aid, a, g, state in actors:
                act = a["act"].at(t)[0]
                if act in ("walk", "run"):
                    rate = 1.7 if act == "walk" else 2.8
                    for n2, side in (("l", 0.0), ("r", 0.5)):
                        u = (t * rate + side) % 1
                        fx_, fy = g["foot_" + n2]
                        cl = (246, 222, 170) if self.biome == "desert" else (250, 252, 255)
                        for j in range(2):
                            from .core import circ
                            circ(d, cam, fx_ - g["facing"] * (30 + 60 * u) + j * 24, fy + 8 - 30 * u * (1 + j),
                                 (8 + 18 * u) * (1 - 0.3 * j), cl, line=None)
        for n, (kt, e) in enumerate(self.fx):
            if e["type"] == "burst":
                at = self.anchor(anchors, e["on"])
                if at:
                    fx.burst(d, cam, t, kt, at[0] + e.get("dx", 0), at[1] + e.get("dy", 0), e["kind"], e.get("n", 22), n * 13)
            elif e["type"] == "emit":
                t1 = self.T(e["until"]) if "until" in e else kt + e.get("dur", 1.5)
                at = self.anchor(anchors, e["on"])
                if at and kt <= t <= t1 + 2:
                    fx.emit(d, cam, t, kt, t1, at[0] + e.get("dx", 0), at[1] + e.get("dy", 0), e["kind"], e.get("rate", 8), n * 17)
        biomes.draw_front(d, cam, t, self.biome, tod, env)
        fx.weather(d, t, self.weather.at(t)[0], tod)
        img = img.resize((W, H), Image.LANCZOS)
        flash = 0.0
        for kt, e in self.fx:
            if e["type"] == "flash" and 0 <= t - kt < e.get("dur", 0.25):
                flash = max(flash, 1 - (t - kt) / e.get("dur", 0.25))
        img = fx.light(img, tod, flash, storm=env.get("storm", 0),
                       haze=haze)
        for kt, e in self.fx:
            if e["type"] == "pop" and 0 <= t - kt < e.get("dur", 1.1):
                at = self.anchor(anchors, e["on"]) if isinstance(e["on"], str) else tuple(e["on"])
                if at:
                    sx, sy = cam.screen(at[0] + e.get("dx", 0), at[1] + e.get("dy", 0))
                    fx.pop_text(img, t - kt, e["text"], sx, sy, e.get("color", "#ffde00"), e.get("size", 130),
                                e.get("rot", -8), e.get("dur", 1.1))
        for j, (kt, text) in enumerate(self.badges):
            nxt = self.badges[j + 1][0] if j + 1 < len(self.badges) else 1e9
            fx.badge(img, t - kt, text, min(2.6, nxt - kt))
        for kt, e in self.fx:
            if e["type"] == "card":
                fx.card(img, t - kt, e["text"], e.get("dur", 2.0), e.get("color", "#ffde00"), e.get("y", 820),
                        e.get("size", 150))
        fx.title(img, t, self.plan["title_text"])
        return img


def rig_cam(cx, cy, z):
    from .core import Cam
    return Cam(cx, cy, z)


# ---- captions + video ------------------------------------------------------------------------------------
WEAK = {"a", "an", "the", "of", "to", "in", "on", "at", "for", "with", "and", "or", "but", "his", "her", "its",
        "their", "my", "your", "our", "into", "onto", "from", "by", "as", "was", "were", "is", "had", "has", "could",
        "would", "not", "no", "very", "so", "than", "that", "this", "these", "those", "only", "just", "every", "one"}


NO_START = {"of", "him", "her", "them", "it", "me", "us", "s", "off", "up", "out", "down", "away", "back"}
GOOD_START = {"at", "in", "on", "to", "with", "and", "but", "along", "over", "into", "behind", "under", "through",
              "across", "from", "as", "when", "then", "until", "after", "before", "while", "because", "so"}


def caption_chunks(words):
    """Words -> caption chunks of 2-4 words that read as phrases: split at sentence ends and commas / "...",
    never a lone word, never ending on a little word ("the", "a", "of", "his"...). Dynamic programming over all
    splits; a one-word sentence joins its neighbour."""
    n = len(words)
    if n < 2:
        return [words] if words else []

    def cost(i, j):                                   # chunk = words[i:j]
        k = j - i
        if not 2 <= k <= 4:
            return 1e9
        c = {2: 1.0, 3: 0.0, 4: 0.7}[k]
        for m in range(i, j - 1):                     # a break inside the chunk
            if words[m]["end"]:
                c += 9
            elif words[m].get("comma"):
                c += 3.5
        last = words[j - 1]
        if last["w"].lower() in WEAK and not last["end"]:
            c += 6
        if j < n and not (last["end"] or last.get("comma")):
            nxt = words[j]["w"].lower()
            if nxt in NO_START:
                c += 5
            elif nxt in GOOD_START:
                c -= 1.5
        return c

    best = [0.0] + [1e18] * n
    prev = [0] * (n + 1)
    for j in range(2, n + 1):
        for i in range(max(0, j - 4), j - 1):
            v = best[i] + cost(i, j)
            if v < best[j]:
                best[j], prev[j] = v, i
    out, j = [], n
    while j > 0:
        out.append(words[prev[j]:j])
        j = prev[j]
    return out[::-1]


def captions(words, path, hide_until=1.6):
    def ts(s):
        return f"{int(s // 3600)}:{int(s % 3600 // 60):02d}:{s % 60:05.2f}"
    groups = caption_chunks(words)
    ev = []
    for i, g in enumerate(groups):
        s = g[0]["s"]
        e = groups[i + 1][0]["s"] if i + 1 < len(groups) else g[-1]["e"] + 0.4
        if e <= hide_until:
            continue
        ev.append(f"Dialogue: 0,{ts(max(s, hide_until))},{ts(e)},C,{' '.join(x['w'] for x in g).upper()}")
    path.write_text("[Script Info]\nPlayResX: 1080\nPlayResY: 1920\n\n[V4+ Styles]\n"
                    "Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, Outline, Shadow, "
                    "Alignment, MarginV\nStyle: C,Montserrat Black,96,&H00FFFFFF,&H00000000,&H64000000,1,8,3,2,400\n\n"
                    "[Events]\nFormat: Layer, Start, End, Style, Text\n" + "\n".join(ev) + "\n")


_S = None


def _init(folder):
    global _S
    _S = Story(folder)


def _frame(i):
    return _S.frame(i).tobytes()


def render(folder, out_mp4, procs=None):
    from .core import FONT
    s = Story(folder)
    out_mp4 = Path(out_mp4).resolve()
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    ass = out_mp4.with_suffix(".ass")
    captions(s.words, ass)
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-i", str(s.dir / "vo.mp3"),
                           "-vf", f"ass={ass.name}:fontsdir={FONT.parent}", "-map", "0:v", "-map", "1:a",
                           "-t", f"{s.total:.2f}", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
                           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-af", "apad", out_mp4.name],
                          stdin=subprocess.PIPE, cwd=out_mp4.parent)
    with Pool(procs or os.cpu_count() or 2, initializer=_init, initargs=(str(folder),)) as pool:
        for n, b in enumerate(pool.imap(_frame, range(s.nframes), chunksize=3)):
            ff.stdin.write(b)
            if n % 150 == 0:
                print(f"frame {n}/{s.nframes}", flush=True)
    ff.stdin.close()
    if ff.wait():
        sys.exit("ffmpeg failed")
    return s
