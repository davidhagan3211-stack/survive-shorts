"""Pop captions (reference ref01, 2026-12-04; studio/references/STYLE_GUIDE.md): 1-3 words at a time, the word being
spoken turns yellow, each new chunk pops in (scale 112% -> 100% in 90 ms). Montserrat Black, white with a thick
black outline, placed in the lower-middle of the frame, clear of the Shorts UI.

    from studio.director.pop_captions import write_ass;  write_ass(words, "captions.ass", hide_until=0.0)
    python studio/director/pop_captions.py words.json out.ass        # standalone

words = [{w, s, e, end, comma?}] (free/voice.py format). Used by assemble.py when the board has "caption_style": "pop".
The daily stickman bot keeps its own captions (free/engine/director.py); this file is studio-only.
"""
import json, sys

WEAK = {"a", "an", "the", "of", "to", "his", "her", "their", "its", "my", "your", "and", "but", "or", "so", "in", "on",
        "at", "for", "with", "by", "from", "as", "into", "onto", "was", "is", "it", "that", "than", "right"}
YELLOW, WHITE = "&H0040E0FF&", "&H00FFFFFF&"     # ASS colours are BGR: yellow = #FFE040


def chunks(words, most=3):
    out, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        brk = w.get("end") or w.get("comma") or len(cur) >= most or nxt is None
        if brk and not (w.get("end") or w.get("comma")) and nxt is not None and w["w"].lower() in WEAK and len(cur) < most + 1:
            brk = False                                   # don't end a chunk on a little word: take one more
        if nxt is not None and (nxt.get("end") and not w.get("end") and not w.get("comma")) and len(cur) < most + 1:
            brk = False                                   # keep a sentence's last word with its neighbour
        if brk:
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    return out


def _ts(s):
    s = max(0.0, s)
    return f"{int(s // 3600)}:{int(s % 3600 // 60):02d}:{s % 60:05.2f}"


def write_ass(words, path, hide_until=0.0, size=92, margin_v=560):
    ev = []
    groups = chunks(words)
    for gi, g in enumerate(groups):
        g_end = groups[gi + 1][0]["s"] if gi + 1 < len(groups) else g[-1]["e"] + 0.5
        g_end = min(g_end, g[-1]["e"] + 0.6)              # don't hold a caption across a long pause
        for k, w in enumerate(g):
            s = w["s"] if k else g[0]["s"]
            e = g[k + 1]["s"] if k + 1 < len(g) else g_end
            if e <= hide_until or e - s < 0.01:
                continue
            pop = r"{\fscx112\fscy112\t(0,90,\fscx100\fscy100)}" if k == 0 else ""
            txt = " ".join((r"{\c" + (YELLOW if j == k else WHITE) + "}" + x["w"].upper()) for j, x in enumerate(g))
            ev.append(f"Dialogue: 0,{_ts(max(s, hide_until))},{_ts(e)},C,{pop}{txt}")
    open(path, "w").write(
        "[Script Info]\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 0\n\n[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, Outline, Shadow, "
        f"Alignment, MarginL, MarginR, MarginV\nStyle: C,Montserrat Black,{size},&H00FFFFFF,&H00000000,&H78000000,1,9,4,2,90,90,{margin_v}\n\n"
        "[Events]\nFormat: Layer, Start, End, Style, Text\n" + "\n".join(ev) + "\n")
    return len(ev)


if __name__ == "__main__":
    print(write_ass(json.load(open(sys.argv[1])), sys.argv[2]), "caption events")
