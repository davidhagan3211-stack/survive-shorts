"""Kit (concept C, hybrid) as a parametric vector character: one design, any shot size, any expression.
Coordinates: character space, feet at y=1000, top of cowlick ~y=10, x=0 centre. Head ~1/3 of height.
Parts are separate groups so the same file doubles as a cut-out rig (head, brows, eyes, lids, mouth, arms, legs)."""

INK = "#24160f"
SKIN, SKIN_SH, SKIN_HI = "#f3c9a2", "#d99a78", "#ffe2c6"
HAIR, HAIR_HI = "#1d2747", "#3a4d86"
JACKET, JACKET_SH, JACKET_HI = "#d8622a", "#a5431b", "#f2914f"
PANTS, PANTS_SH = "#1f5a5d", "#123d40"
BOOT, BOOT_SH = "#5c3a22", "#3d2414"
STRAP = "#c9b48a"
IRIS = "#5a321c"

EXPR = {
    # brow: (inner dy, outer dy, arch), eye: (scale x, scale y, pupil r, look x, look y),
    # lid: (upper 0..1, tilt deg [+ = angry], lower 0..1), mouth key, extras
    "neutral":       dict(brow=(0, 0, 6), eye=(1, 1, 13, 0, 0), lid=(0.12, 0, 0), mouth="smile_s"),
    "fear":          dict(brow=(-30, 6, -4), eye=(1.08, 1.12, 7, 0, -2), lid=(0, -8, 0), mouth="fear", sweat=True, tremble=True),
    "surprise":      dict(brow=(-38, -38, 14), eye=(1.12, 1.18, 16, 0, 0), lid=(0, 0, 0), mouth="o"),
    "confusion":     dict(brow=(-26, -34, 12), brow_r=(10, 14, 0), eye=(1, 1, 12, 6, -4), lid=(0.1, 0, 0), lid_r=(0.32, 6, 0), mouth="squiggle", mark="?"),
    "determination": dict(brow=(14, -4, -2), eye=(1, 0.96, 12, 0, 2), lid=(0.34, 14, 0.12), mouth="firm"),
    "happiness":     dict(brow=(-16, -10, 16), eye=(1, 1, 14, 0, 0), lid=(0.05, 0, 0.42), mouth="grin", blush=True),
    "suspicion":     dict(brow=(10, 0, -2), brow_r=(-4, -14, 6), eye=(1, 0.9, 11, 22, 0), lid=(0.5, 8, 0.25), lid_r=(0.34, 2, 0.15), mouth="side"),
}

def _brow(side, inner_dy, outer_dy, arch):
    s = 1 if side == "R" else -1          # R = character's left on screen right
    x0, x1, y = 26 * s, 112 * s, 206
    y0, y1 = y + inner_dy, y + outer_dy
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2 - arch
    t0, t1 = 15, 8                          # thick inner end, tapered outer end
    return (f'<path d="M{x0},{y0 - t0/2} Q{mx},{my - 12} {x1},{y1 - t1/2} '
            f'Q{x1 + 6*s},{y1 + 2} {x1},{y1 + t1/2} Q{mx},{my + 6} {x0},{y0 + t0/2} Z" '
            f'fill="{INK}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>')

def _eye(side, sx, sy, pr, lx, ly, lid_u, tilt, lid_l, uid):
    s = 1 if side == "R" else -1
    cx, cy, rx, ry = 60 * s, 272, 44 * sx, 52 * sy
    clip = f"eyeclip{uid}{side}"
    ix, iy = cx + lx, cy + ly + 4
    out = [f'<clipPath id="{clip}"><ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}"/></clipPath>',
           f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="#fffdf6"/>',
           f'<g clip-path="url(#{clip})">',
           f'<ellipse cx="{cx}" cy="{cy - ry*0.55}" rx="{rx}" ry="{ry*0.5}" fill="#d9dde8" opacity="0.55"/>',
           f'<circle cx="{ix}" cy="{iy}" r="{max(pr*2.0, 20)}" fill="{IRIS}"/>',
           f'<circle cx="{ix}" cy="{iy}" r="{max(pr*2.0, 20)*0.72}" fill="#7a4626" opacity="0.6"/>',
           f'<circle cx="{ix}" cy="{iy}" r="{pr}" fill="#0b0705"/>',
           f'<circle cx="{ix + 9}" cy="{iy - 11}" r="7.5" fill="#fff"/>',
           f'<circle cx="{ix - 8}" cy="{iy + 9}" r="3.2" fill="#fff" opacity="0.85"/>']
    # upper lid: skin plane rotated by tilt (+ = inner corner lower = angry), lid line drawn on its edge
    if lid_u > 0.001:
        ly_edge = cy - ry + 2 * ry * lid_u
        ang = tilt * s
        out.append(f'<g transform="rotate({ang} {cx} {ly_edge})"><rect x="{cx - rx - 30}" y="{ly_edge - 200}" '
                   f'width="{2*rx + 60}" height="200" fill="{SKIN}"/><line x1="{cx - rx - 30}" y1="{ly_edge}" '
                   f'x2="{cx + rx + 30}" y2="{ly_edge}" stroke="{INK}" stroke-width="6"/></g>')
    if lid_l > 0.001:
        ly_edge = cy + ry - 2 * ry * lid_l
        out.append(f'<path d="M{cx - rx - 10},{ly_edge + 14} Q{cx},{ly_edge - 16} {cx + rx + 10},{ly_edge + 14} '
                   f'L{cx + rx + 10},{cy + ry + 20} L{cx - rx - 10},{cy + ry + 20} Z" fill="{SKIN}" '
                   f'stroke="{INK}" stroke-width="5"/>')
    out.append('</g>')
    out.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="none" stroke="{INK}" stroke-width="6"/>')
    return "".join(out)

MOUTHS = {
    "smile_s": f'<path d="M-30,366 Q0,384 32,362" fill="none" stroke="{INK}" stroke-width="7" stroke-linecap="round"/>',
    "o": (f'<ellipse cx="0" cy="372" rx="20" ry="27" fill="#5a1616" stroke="{INK}" stroke-width="7"/>'
          f'<ellipse cx="0" cy="384" rx="11" ry="9" fill="#d65a5a"/>'),
    "fear": (f'<path d="M-46,362 Q-30,352 -12,360 Q6,350 24,360 Q38,352 48,362 Q46,392 0,394 Q-44,392 -46,362 Z" '
             f'fill="#5a1616" stroke="{INK}" stroke-width="7" stroke-linejoin="round"/>'
             f'<path d="M-40,364 Q0,356 42,364 L40,375 Q0,368 -38,375 Z" fill="#fff"/>'
             f'<path d="M-34,386 Q0,378 34,386 L30,391 Q0,386 -30,391 Z" fill="#fff"/>'),
    "squiggle": f'<path d="M-24,372 Q-12,362 0,372 Q12,382 26,368" fill="none" stroke="{INK}" stroke-width="7" stroke-linecap="round" transform="translate(16 0)"/>',
    "firm": (f'<path d="M-34,370 Q0,364 34,370" fill="none" stroke="{INK}" stroke-width="8" stroke-linecap="round"/>'
             f'<path d="M-36,374 Q-40,378 -38,383 M36,374 Q40,378 38,383" stroke="{INK}" stroke-width="5" fill="none" stroke-linecap="round"/>'),
    "grin": (f'<path d="M-50,352 Q0,362 50,352 Q46,402 0,404 Q-46,402 -50,352 Z" fill="#5a1616" stroke="{INK}" '
             f'stroke-width="7" stroke-linejoin="round"/><path d="M-44,356 Q0,364 44,356 L42,368 Q0,374 -42,368 Z" fill="#fff"/>'
             f'<ellipse cx="4" cy="392" rx="22" ry="9" fill="#d65a5a"/>'),
    "side": f'<path d="M-6,370 Q16,366 40,360" fill="none" stroke="{INK}" stroke-width="7" stroke-linecap="round"/>',
}

def head(expr="neutral", uid="h", light="cinematic"):
    e = EXPR[expr]
    br_l = e["brow"]; br_r = e.get("brow_r", e["brow"])
    lid_l = e["lid"]; lid_r = e.get("lid_r", e["lid"])
    sx, sy, pr, lx, ly = e["eye"]
    hp = ("M0,92 C98,92 156,156 156,256 C156,350 96,420 0,420 C-96,420 -156,350 -156,256 C-156,156 -98,92 0,92 Z")
    g = [f'<g id="head_{uid}">',
         # ears
         f'<ellipse cx="-150" cy="282" rx="26" ry="32" fill="{SKIN}" stroke="{INK}" stroke-width="6"/>',
         f'<ellipse cx="150" cy="282" rx="26" ry="32" fill="{SKIN}" stroke="{INK}" stroke-width="6"/>',
         f'<path d="M-152,272 q-10,10 0,22 M152,272 q10,10 0,22" stroke="{SKIN_SH}" stroke-width="5" fill="none"/>',
         f'<clipPath id="hc{uid}"><path d="{hp}"/></clipPath>',
         f'<path d="{hp}" fill="{SKIN}"/>',
         f'<g clip-path="url(#hc{uid})">',
         # cinematic shading: shadow side + under-hair band + rim
         f'<ellipse cx="-120" cy="300" rx="120" ry="190" fill="{SKIN_SH}" opacity="0.55" filter="url(#soft)"/>',
         f'<ellipse cx="0" cy="190" rx="170" ry="40" fill="{SKIN_SH}" opacity="0.6" filter="url(#soft)"/>',
         f'<ellipse cx="0" cy="425" rx="120" ry="40" fill="{SKIN_SH}" opacity="0.5" filter="url(#soft)"/>',
         f'<ellipse cx="135" cy="260" rx="26" ry="120" fill="{SKIN_HI}" opacity="0.8" filter="url(#soft)"/>',
         '</g>',
         f'<path d="{hp}" fill="none" stroke="{INK}" stroke-width="7"/>']
    if e.get("blush"):
        g.append('<ellipse cx="-92" cy="330" rx="26" ry="13" fill="#ef7f72" opacity="0.55" filter="url(#soft)"/>'
                 '<ellipse cx="92" cy="330" rx="26" ry="13" fill="#ef7f72" opacity="0.55" filter="url(#soft)"/>')
    g.append(_eye("L", sx, sy, pr, lx, ly, *lid_l, uid))
    g.append(_eye("R", sx, sy, pr, lx, ly, *lid_r, uid))
    # nose
    g.append(f'<ellipse cx="4" cy="322" rx="17" ry="13" fill="{SKIN_SH}" opacity="0.7"/>'
             f'<path d="M-12,316 Q4,338 20,318" fill="none" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>')
    g.append(MOUTHS[e["mouth"]])
    # hair: mass + fringe, then cowlick (the silhouette signature)
    hair = ("M-162,250 L-178,182 L-150,170 L-172,112 L-128,120 L-126,62 L-80,90 L-56,42 L-20,82 L10,46 L40,84 L80,52 "
            "L96,96 L142,78 L136,126 L174,128 L152,172 L176,206 L160,250 L140,212 L124,186 L100,198 L88,168 L58,192 "
            "L36,160 L6,188 L-20,158 L-50,190 L-74,162 L-104,196 L-118,172 L-142,214 Z")
    g.append(f'<path d="{hair}" fill="{HAIR}" stroke="{INK}" stroke-width="7" stroke-linejoin="round"/>')
    g.append(f'<path d="M-110,120 L-70,104 L-40,74 M20,96 L58,70 L84,104 M112,112 L140,140" stroke="{HAIR_HI}" '
             f'stroke-width="9" stroke-linecap="round" fill="none" opacity="0.9"/>')
    cow = "M-6,80 C-34,34 -12,-2 26,4 C60,10 62,50 34,56 C16,59 10,42 22,36"
    g.append(f'<path d="{cow}" fill="none" stroke="{INK}" stroke-width="34" stroke-linecap="round"/>'
             f'<path d="{cow}" fill="none" stroke="{HAIR}" stroke-width="21" stroke-linecap="round"/>'
             f'<path d="M-14,50 C-18,24 0,10 22,12" fill="none" stroke="{HAIR_HI}" stroke-width="6" stroke-linecap="round"/>')
    g.append(_brow("L", *br_l))
    g.append(_brow("R", *br_r))
    if e.get("sweat"):
        g.append(f'<path d="M150,180 Q164,206 156,218 Q144,224 140,210 Q140,198 150,180 Z" fill="#bfe6ff" stroke="{INK}" stroke-width="4"/>')
    if e.get("mark") == "?":
        g.append(f'<text x="150" y="120" font-family="DejaVu Sans" font-weight="bold" font-size="90" fill="#ffd34d" '
                 f'stroke="{INK}" stroke-width="5" paint-order="stroke">?</text>')
    g.append("</g>")
    return "".join(g)

def _limb(pts, w_out, w_in, col):
    d = "M" + " L".join(f"{x},{y}" for x, y in pts)
    return (f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="{w_out}" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{w_in}" stroke-linecap="round" stroke-linejoin="round"/>')

def body(pose="stand", uid="b", lantern=False):
    """pose: stand | reach_lantern (right arm raised holding a lantern)"""
    g = [f'<g id="body_{uid}">']
    # backpack behind
    g.append(f'<rect x="-120" y="455" width="240" height="190" rx="40" fill="#b59a6a" stroke="{INK}" stroke-width="7"/>')
    # legs
    g.append(_limb([(-48, 690), (-56, 830), (-60, 940)], 64, 50, PANTS))
    g.append(_limb([(48, 690), (58, 830), (62, 940)], 64, 50, PANTS))
    g.append(f'<path d="M-30,700 L-40,930" stroke="{PANTS_SH}" stroke-width="10" opacity="0.6"/>')
    for s in (-1, 1):
        g.append(f'<path d="M{s*60 - 46},{935} Q{s*60 - 46},{905} {s*60},{905} Q{s*60 + 52},{905} {s*60 + 66 * (1 if s > 0 else 1)},{960} '
                 f'L{s*60 + 66},{992} L{s*60 - 50},{992} Z" fill="{BOOT}" stroke="{INK}" stroke-width="7" stroke-linejoin="round"/>')
        g.append(f'<path d="M{s*60 - 50},{978} L{s*60 + 66},{978}" stroke="{BOOT_SH}" stroke-width="12"/>')
    # torso (jacket)
    torso = "M-100,452 Q-118,560 -96,712 L96,712 Q118,560 100,452 Q0,420 -100,452 Z"
    g.append(f'<path d="{torso}" fill="{JACKET}" stroke="{INK}" stroke-width="7" stroke-linejoin="round"/>')
    g.append(f'<path d="M-96,470 Q-110,590 -88,705 L-40,705 Q-60,590 -50,462 Z" fill="{JACKET_SH}" opacity="0.7"/>')
    g.append(f'<path d="M70,470 Q84,580 74,700" stroke="{JACKET_HI}" stroke-width="10" fill="none" opacity="0.8" stroke-linecap="round"/>')
    g.append(f'<path d="M0,444 L0,710" stroke="{INK}" stroke-width="5"/><path d="M-70,600 h46 v40 h-46 Z M24,600 h46 v40 h-46 Z" '
             f'fill="none" stroke="{JACKET_SH}" stroke-width="6"/>')
    # hood collar
    g.append(f'<path d="M-104,456 Q-70,410 0,430 Q70,410 104,456 Q60,478 0,470 Q-60,478 -104,456 Z" fill="{JACKET_SH}" '
             f'stroke="{INK}" stroke-width="7" stroke-linejoin="round"/>')
    # straps
    g.append(f'<path d="M-78,462 Q-84,560 -70,640 M78,462 Q84,560 70,640" stroke="{INK}" stroke-width="22" fill="none"/>'
             f'<path d="M-78,462 Q-84,560 -70,640 M78,462 Q84,560 70,640" stroke="{STRAP}" stroke-width="13" fill="none"/>')
    # arms
    g.append(_limb([(-98, 470), (-128, 580), (-120, 672)], 52, 38, JACKET))
    g.append(f'<circle cx="-120" cy="684" r="25" fill="{SKIN}" stroke="{INK}" stroke-width="6"/>')
    if pose == "reach_lantern":
        g.append(_limb([(98, 470), (170, 470), (214, 400)], 52, 38, JACKET))
        g.append(f'<circle cx="220" cy="392" r="25" fill="{SKIN}" stroke="{INK}" stroke-width="6"/>')
        if lantern:
            g.append(lantern_svg(222, 380))
    else:
        g.append(_limb([(98, 470), (128, 580), (120, 672)], 52, 38, JACKET))
        g.append(f'<circle cx="120" cy="684" r="25" fill="{SKIN}" stroke="{INK}" stroke-width="6"/>')
    g.append("</g>")
    return "".join(g)

def lantern_svg(x, y):
    return (f'<g transform="translate({x} {y})">'
            f'<path d="M-14,0 Q0,-26 14,0" fill="none" stroke="{INK}" stroke-width="5"/>'
            f'<rect x="-30" y="4" width="60" height="14" rx="4" fill="#8a6a2a" stroke="{INK}" stroke-width="5"/>'
            f'<rect x="-26" y="18" width="52" height="70" rx="10" fill="#ffd36b" stroke="{INK}" stroke-width="5"/>'
            f'<ellipse cx="0" cy="56" rx="10" ry="18" fill="#fff6c8"/>'
            f'<path d="M-26,40 h52 M-12,18 v70 M12,18 v70" stroke="#8a6a2a" stroke-width="4"/>'
            f'<rect x="-32" y="86" width="64" height="14" rx="4" fill="#8a6a2a" stroke="{INK}" stroke-width="5"/></g>')

DEFS = ('<defs><filter id="soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="14"/></filter></defs>')

def full(expr="neutral", pose="stand", uid="f", lantern=False):
    return body(pose, uid, lantern) + head(expr, uid)
