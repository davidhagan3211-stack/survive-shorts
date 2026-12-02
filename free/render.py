"""Render a story, a few frames, the background gallery or the moves sheet.

    python free/render.py free/stories/volcano_dave                       # -> free/out/volcano_dave.mp4
    python free/render.py free/stories/volcano_dave --frames 0,120,300    # PNGs only (cheap check)
    python free/render.py --gallery                                       # every world x day/sunset/night
    python free/render.py --moves                                         # walk / run / climb / ... sheet
    python free/render.py --props                                         # every prop in the library
    python free/render.py free/stories/<name> --sheet    # frame 0 + one frame per beat, labelled (needs the voice)
                                                         # + <name>_mute.png: the same frames with no words
"""
import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from engine import biomes, fx, props, rig  # noqa: E402
from engine.core import SS, H, W, Cam, font  # noqa: E402
from engine.director import Story, render  # noqa: E402

OUT = Path(__file__).resolve().parent / "out"


def still(biome, tod, act="idle", face="happy", t=1.0, cam=(540, 1080, 0.9), facing=0.0, label=None):
    c = Cam(*cam)
    img = Image.new("RGB", (W * SS, H * SS))
    d = ImageDraw.Draw(img, "RGBA")
    env = {}
    biomes.draw_back(d, c, t, biome, tod, env)
    img = fx.tint(img, tod)
    d = ImageDraw.Draw(img, "RGBA")
    gy = biomes.BIOMES[biome]["ground_y"](540, t, env) - (160 if act in ("climb", "float", "dangle") else 0)
    g = rig.layout(t, 540, gy, act, None, 1.0, facing, {})
    rig.draw(d, c, g, t, {}, face, {})
    biomes.draw_front(d, c, t, biome, tod, env)
    fx.weather(d, t, biomes.BIOMES[biome].get("weather"), tod)
    out = fx.light(img.resize((W, H), Image.LANCZOS), tod)
    if label:
        ImageDraw.Draw(out).text((W / 2, 120), label, font=font(90), fill=(255, 226, 0), anchor="mm",
                                 stroke_width=10, stroke_fill=(20, 20, 30))
    return out


def sheet(tiles, cols, path, tw=270):
    th = int(tw * H / W)
    rows = (len(tiles) + cols - 1) // cols
    s = Image.new("RGB", (cols * tw, rows * th), (0, 0, 0))
    for i, im in enumerate(tiles):
        s.paste(im.resize((tw, th), Image.LANCZOS), ((i % cols) * tw, (i // cols) * th))
    s.save(path)
    print(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("story", nargs="?")
    ap.add_argument("--frames")
    ap.add_argument("--out")
    ap.add_argument("--gallery", action="store_true")
    ap.add_argument("--moves", action="store_true")
    ap.add_argument("--sheet", action="store_true")
    ap.add_argument("--props", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    if a.gallery:
        tiles = [still(b, tod, label=f"{b.upper()}") for tod in (0, 1, 2) for b in biomes.BIOMES]
        sheet(tiles, len(biomes.BIOMES), OUT / "gallery.png")
        return
    if a.moves:
        tiles = []
        for act, face, facing in (("walk", "happy", 1), ("run", "scared", 1), ("climb", "determined", 0),
                                  ("hop", "panic", 0), ("wave", "cheer", 0), ("wrap", "worried", 0),
                                  ("relieved", "relieved", 0), ("sad", "sad", 0), ("shock", "shocked", 0),
                                  ("shiver", "cold", 0), ("sit", "deadpan", 0), ("swim", "determined", 0),
                                  ("thumbs", "smug", 1), ("tie", "determined", 1), ("pull", "panic", 1),
                                  ("cover", "scared", 1), ("crawl", "panic", 1), ("hug", "worried", 0),
                                  ("tired", "sad", 1), ("hugsit", "cold", 0)):
            for t in (0.0, 0.15, 0.3):
                tiles.append(still("city", 0, act, face, t=t + 1.0, cam=(540, 1130, 1.05), facing=facing,
                                   label=act.upper() if t == 0 else None))
        sheet(tiles, 9, OUT / "moves.png", tw=200)
        return
    if a.props:
        P = {"pole": {"angle": 30}, "storm_wall": {"x": 900, "h": 900}, "sign": {"text": "CAR WASH 2 MILES"},
             "footprints": {"x": 330, "x1": 760, "n": 8}, "rope": None}
        tiles = []
        for name, fn in props.PROPS.items():
            c = Cam(540, 1150, 0.8)
            img = Image.new("RGB", (W * SS, H * SS))
            d = ImageDraw.Draw(img, "RGBA")
            biomes.draw_back(d, c, 1.0, "desert", 0, {})
            v = {"x": 540, "y": 1432, **P.get(name, {})}
            if name in ("yarn", "tangle", "pan", "lifebuoy", "satellite", "helicopter"):
                v["y"] = 1150
            fn(d, c, 1.0, v)
            if name == "yarn":
                props.string_path(d, c, 1.0, [(140, 1300), (400, 1432), (540, 1150)], {"whip": 0.3}, 1460)
            out = img.resize((W, H), Image.LANCZOS)
            ImageDraw.Draw(out).text((W / 2, 140), name.upper(), font=font(100), fill=(255, 226, 0), anchor="mm",
                                     stroke_width=10, stroke_fill=(20, 20, 30))
            tiles.append(out)
        sheet(tiles, 8, OUT / "props.png", tw=200)
        return
    story = Path(a.story)
    if a.sheet:
        s = Story(story)
        sents, cur = [], []
        for w in s.words:
            cur.append(w["w"])
            if w["end"]:
                sents.append(" ".join(cur))
                cur = []
        tiles, mute = [], []
        for b, t0 in enumerate([0.0] + s.beats):
            if b == 0:
                t, label = 0.0, "FRAME 0 (thumbnail)"
            else:
                bi = b - 1
                t1 = s.beats[bi + 1] if bi + 1 < len(s.beats) else s.total
                t, label = t0 + 0.75 * (t1 - t0), f"{bi}: " + (sents[bi] if bi < len(sents) else "")
            im = s.frame(int(t * 30))
            mute.append(im.copy())
            dr = ImageDraw.Draw(im)
            dr.rectangle([0, 1780, W, H], fill=(0, 0, 0))
            dr.text((W / 2, 1850), label[:46], font=font(44), fill=(255, 255, 255), anchor="mm")
            tiles.append(im)
        sheet(tiles, 5, OUT / f"{story.name}_beats.png", tw=300)
        sheet(mute, 5, OUT / f"{story.name}_mute.png", tw=300)     # no words at all: the mute test
        return
    if a.frames:
        s = Story(story)
        for n in a.frames.split(","):
            p = OUT / f"{story.name}_f{int(n):04d}.png"
            s.frame(int(n)).save(p)
            print(p)
        return
    out = Path(a.out) if a.out else OUT / f"{story.name}.mp4"
    s = render(story, out)
    print(f"done -> {out} ({s.total:.1f}s, {s.nframes} frames)")


if __name__ == "__main__":
    main()
