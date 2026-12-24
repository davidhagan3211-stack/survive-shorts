"""Which engine draws which episode frame (0-based, 30 fps), from ep/cues.json: the ONE place the cut list lives.
  segs.py matrix REQUEST_JSON            -> matrix=... / n=... for the workflow
  segs.py assemble DL_DIR... OUT_DIR     -> OUT_DIR/s1_NNNN.png (later DL_DIRs win; ship shot = characters over the ship plate)"""
import glob, json, math, os, sys
D = os.path.dirname(os.path.abspath(__file__)); Q = json.load(open(os.path.join(D, "cues.json")))["phrases"]; S0 = [a for a, b in Q]
FPS = 30; F = lambda t: math.ceil(t * FPS - 1e-6)
EXT = (F(S0[1] - 0.12), F(S0[2] - 0.2) - 1)                  # the liner in the storm (ship.py, view broad)
MID, TRAP, DIVE, STORM = F(S0[8] - 0.12), F(S0[15] - 0.22), F(S0[22] + 0.32), F(S0[29] - 0.1)
SHIP = (F(S0[30] - 0.08), F(S0[31] - 0.15) - 1); END = round((Q[36][1] + 1.9) * FPS)            # frames 0..END-1
SEG = [("cabin", 0, EXT[0] - 1), ("cabin", EXT[1] + 1, MID - 1), ("mid", MID, TRAP - 1), ("trap", TRAP, DIVE - 1), ("dive", DIVE, STORM - 1), ("storm", STORM, END - 1), ("ship", *SHIP), ("ext", *EXT)]
if __name__ == "__main__" and sys.argv[1] == "matrix":
    r = json.load(open(sys.argv[2])); want = r.get("redo") or [[0, END]]; plates = r.get("plates", not r.get("redo")); jobs = []
    for k, a, b in SEG:
        c = r.get("ship_chunk", r["chunk"]) if k in ("ship", "ext") else r["chunk"]
        for x, y in want if k not in ("ship", "ext") else ([[0, END]] if plates else []):
            p, q = max(a, x), min(b, y)
            while p <= q: e = min(q, p + c - 1); jobs.append({"k": k, "a": p, "b": e}); p = e + 1
    if r.get("edit_only"): jobs = []
    print("matrix=" + json.dumps({"include": jobs})); print("n=%d" % len(jobs))
elif __name__ == "__main__" and sys.argv[1] == "assemble":
    from PIL import Image
    *dls, out = sys.argv[2:]; os.makedirs(out, exist_ok=True); src, pl = {}, {}
    for d in dls:
        for p in sorted(glob.glob(d + "/**/*.png", recursive=True)):
            n = os.path.basename(p)[:-4]; (src if n[:2] == "e_" else pl)[int(n[-4:])] = p
    r = json.load(open(os.path.join(D, "request.json"))); G = [(F(Q[int(k)][0] - 0.12), F((Q + [[999]])[int(k) + 1][0] - 0.12), [round(255 * (i / 255) ** g) for i in range(256)] * 3) for k, g in r.get("grade", {}).items()]     # phone-screen lift: gamma per phrase
    miss = []; R = Image.LANCZOS; S = (1080, 1920)
    for f in range(END):
        if EXT[0] <= f <= EXT[1]: im = Image.open(pl[f]).convert("RGB")
        elif f not in src: miss.append(f); continue
        elif SHIP[0] <= f <= SHIP[1]:
            if f not in pl: miss.append(f); continue
            fg = Image.open(src[f]).convert("RGBA").resize(S, R); im = Image.open(pl[f]).convert("RGB").resize(S, R); im.paste(fg, (0, 0), fg)
        else: im = Image.open(src[f]).convert("RGB")
        for a, b, lut in G:
            if a <= f < b: im = im.point(lut)
        (im if im.size == S else im.resize(S, R)).save(f"{out}/s1_{f:04d}.png", compress_level=1)
    print("frames", END - len(miss), "of", END, "missing", miss[:40]); assert not miss
elif __name__ == "__main__": print(SEG, END)
