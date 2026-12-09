"""Grey mannequin pose guides (our own drawings) for reference-conditioned pose control. 832x1248 PNGs.
Each pose: 2D joints in a 832x1248 frame; near-side limbs light grey, far-side limbs darker."""
import json, subprocess, sys, pathlib
P = {
 # joints: head, neck, pelvis, near/far shoulder, elbow, wrist, hip, knee, ankle, toe
 "walk":   dict(head=(420,250), neck=(420,360), pelvis=(410,640),
                n=dict(sh=(440,390), el=(470,520), wr=(520,620), hip=(420,650), kn=(480,840), an=(520,1030), toe=(580,1045)),
                f=dict(sh=(395,390), el=(360,510), wr=(340,620), hip=(400,650), kn=(370,850), an=(300,1020), toe=(340,1050))),
 "run":    dict(head=(470,260), neck=(450,365), pelvis=(400,620),
                n=dict(sh=(470,395), el=(560,470), wr=(600,380), hip=(410,630), kn=(560,760), an=(520,930), toe=(580,950)),
                f=dict(sh=(430,395), el=(330,470), wr=(300,560), hip=(390,630), kn=(330,820), an=(200,900), toe=(170,960))),
 "reach":  dict(head=(400,270), neck=(410,380), pelvis=(400,650),
                n=dict(sh=(440,410), el=(560,400), wr=(680,390), hip=(410,660), kn=(450,850), an=(480,1040), toe=(540,1050)),
                f=dict(sh=(385,405), el=(350,520), wr=(340,620), hip=(390,660), kn=(350,850), an=(330,1040), toe=(390,1050))),
 "crouch": dict(head=(470,520), neck=(450,620), pelvis=(370,840),
                n=dict(sh=(470,650), el=(560,760), wr=(620,880), hip=(380,850), kn=(540,860), an=(500,1040), toe=(570,1050)),
                f=dict(sh=(430,650), el=(420,780), wr=(450,900), hip=(360,850), kn=(300,960), an=(330,1050), toe=(400,1055))),
}
def svg(p):
    L = lambda a, b, w, c: f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" stroke="{c}" stroke-width="{w}" stroke-linecap="round"/>'
    o = ['<svg xmlns="http://www.w3.org/2000/svg" width="832" height="1248"><rect width="832" height="1248" fill="#ffffff"/>']
    for side, c in (("f", "#5b5b5b"), ("n", None)):
        s = p[side]; col = c or "#9a9a9a"
        o += [L(s["hip"], s["kn"], 62, col), L(s["kn"], s["an"], 52, col), L(s["an"], s["toe"], 34, col)]
        if side == "f":
            o += [L(s["sh"], s["el"], 44, col), L(s["el"], s["wr"], 38, col), f'<circle cx="{s["wr"][0]}" cy="{s["wr"][1]}" r="24" fill="{col}"/>']
        if side == "f":
            o.append(L(p["neck"], p["pelvis"], 150, "#8a8a8a"))           # torso
            o.append(L(p["head"], p["neck"], 40, "#8a8a8a"))
            o.append(f'<circle cx="{p["head"][0]}" cy="{p["head"][1]}" r="92" fill="#a5a5a5"/>')
    s = p["n"]
    o += [L(s["sh"], s["el"], 44, "#c4c4c4"), L(s["el"], s["wr"], 38, "#c4c4c4"), f'<circle cx="{s["wr"][0]}" cy="{s["wr"][1]}" r="24" fill="#c4c4c4"/>']
    o.append('</svg>'); return "".join(o)
out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
for k, p in P.items():
    (out / f"{k}.svg").write_text(svg(p))
    subprocess.run(["node", str(pathlib.Path(__file__).parent.parent / "vector/render.js"), str(out / f"{k}.svg"), str(out / f"{k}.png"), "832", "1248"], check=True)
    (out / f"{k}.svg").unlink()
