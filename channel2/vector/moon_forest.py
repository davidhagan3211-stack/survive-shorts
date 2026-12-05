"""Hand-built vector environment (procedural SVG): moonlit misty forest, 1080x1920, layered for parallax,
with Kit holding a lantern. Our own original artwork. python3 moon_forest.py out.svg"""
import math, random, sys
from kit import full, DEFS
R = random.Random(7)
W, H = 1080, 1920
o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', DEFS.replace('</defs>', '')]
o.append('''
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#071622"/><stop offset=".45" stop-color="#0f3140"/><stop offset=".75" stop-color="#1b4c52"/><stop offset="1" stop-color="#0c2328"/></linearGradient>
<radialGradient id="moonglow"><stop offset="0" stop-color="#e9f3d9" stop-opacity=".9"/><stop offset=".25" stop-color="#9fd0c4" stop-opacity=".35"/><stop offset="1" stop-color="#4d8f8a" stop-opacity="0"/></radialGradient>
<radialGradient id="lglow"><stop offset="0" stop-color="#ffd27a" stop-opacity=".95"/><stop offset=".3" stop-color="#ff9e3d" stop-opacity=".35"/><stop offset="1" stop-color="#ff7a1a" stop-opacity="0"/></radialGradient>
<linearGradient id="beam" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#cfeee0" stop-opacity=".22"/><stop offset="1" stop-color="#cfeee0" stop-opacity="0"/></linearGradient>
<linearGradient id="water" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7cc0b6"/><stop offset="1" stop-color="#16424a"/></linearGradient>
<filter id="paint" x="-10%" y="-10%" width="120%" height="120%"><feTurbulence type="fractalNoise" baseFrequency="0.035" numOctaves="3" seed="3"/><feDisplacementMap in="SourceGraphic" scale="9"/></filter>
<filter id="fog" x="-30%" y="-80%" width="160%" height="260%"><feTurbulence type="fractalNoise" baseFrequency="0.006 0.02" numOctaves="4" seed="9" result="n"/><feColorMatrix in="n" type="matrix" values="0 0 0 0 .62  0 0 0 0 .82  0 0 0 0 .80  0 0 0 1.6 -.55" result="f"/><feComposite in="f" in2="SourceGraphic" operator="in"/><feGaussianBlur stdDeviation="6"/></filter>
<filter id="night"><feColorMatrix type="matrix" values=".72 .05 .05 0 0  .05 .78 .08 0 0  .08 .12 .9 0 .02  0 0 0 1 0"/></filter><filter id="blur2"><feGaussianBlur stdDeviation="2.5"/></filter><filter id="blur6"><feGaussianBlur stdDeviation="7"/></filter><filter id="blur20"><feGaussianBlur stdDeviation="22"/></filter>
<filter id="grain"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="5"/><feColorMatrix type="saturate" values="0"/><feComponentTransfer><feFuncA type="table" tableValues="0 .07"/></feComponentTransfer><feComposite in2="SourceGraphic" operator="in"/></filter>
<radialGradient id="vig" cx=".5" cy=".5" r=".75"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".7"/></radialGradient>
</defs>''')
o.append(f'<rect width="{W}" height="{H}" fill="url(#sky)"/>')
# moon + glow + stars
o.append('<circle cx="700" cy="420" r="520" fill="url(#moonglow)"/><circle cx="700" cy="420" r="120" fill="#f1f5df"/>'
         '<circle cx="660" cy="390" r="26" fill="#d9e2c6" opacity=".7"/><circle cx="740" cy="460" r="18" fill="#d9e2c6" opacity=".6"/>')
for _ in range(60):
    o.append(f'<circle cx="{R.uniform(0,W):.0f}" cy="{R.uniform(0,700):.0f}" r="{R.uniform(.8,2.2):.1f}" fill="#e8f4ff" opacity="{R.uniform(.3,.9):.2f}"/>')

def tree(x, base, h, w, col, branches=True, moss=None, lean=0):
    top = base - h
    p = [f'<g filter="url(#paint)">']
    tw = w * 0.35
    trunk = (f'M{x - w/2},{base} C{x - tw},{base - h*0.3} {x - tw*0.8 + lean},{base - h*0.7} {x - tw*0.4 + lean},{top} '
             f'L{x + tw*0.4 + lean},{top} C{x + tw*0.8 + lean},{base - h*0.7} {x + tw},{base - h*0.3} {x + w/2},{base} Z')
    p.append(f'<path d="{trunk}" fill="{col}"/>')
    # roots
    for s in (-1, 1):
        p.append(f'<path d="M{x + s*tw*0.6},{base - 40} Q{x + s*w*0.9},{base - 10} {x + s*w*1.3},{base + 6} L{x + s*w*0.4},{base + 4} Z" fill="{col}"/>')
    if branches:
        for i in range(R.randint(3, 6)):
            by = base - h * R.uniform(0.35, 0.95); s = R.choice((-1, 1)); L = R.uniform(0.25, 0.6) * h * 0.5
            bx = x + lean * (base - by) / h
            ex, ey = bx + s * L, by - L * R.uniform(0.2, 0.8)
            p.append(f'<path d="M{bx},{by} Q{(bx+ex)/2},{by - L*0.1} {ex},{ey}" stroke="{col}" stroke-width="{max(3, tw*0.35):.0f}" fill="none" stroke-linecap="round"/>')
            for k in range(3):
                tx, ty = ex + s * R.uniform(10, 60), ey - R.uniform(10, 70)
                p.append(f'<path d="M{ex},{ey} Q{(ex+tx)/2 + s*8},{(ey+ty)/2} {tx},{ty}" stroke="{col}" stroke-width="{max(2, tw*0.12):.0f}" fill="none" stroke-linecap="round"/>')
    if moss:
        for i in range(10):
            my = base - h * R.uniform(0.05, 0.6)
            p.append(f'<ellipse cx="{x + lean*(base-my)/h + R.uniform(-tw, tw):.0f}" cy="{my:.0f}" rx="{R.uniform(8, tw*0.6):.0f}" ry="{R.uniform(6, 22):.0f}" fill="{moss}" opacity=".75"/>')
        # moon rim light on the right edge
        p.append(f'<path d="M{x + tw*0.4 + lean},{top} C{x + tw*0.8 + lean},{base - h*0.7} {x + tw},{base - h*0.3} {x + w/2},{base}" stroke="#8fc9bd" stroke-width="5" fill="none" opacity=".55"/>')
    p.append('</g>')
    return "".join(p)

# far layer
o.append('<g opacity=".55" filter="url(#blur6)">')
for i in range(14):
    o.append(tree(R.uniform(-50, W + 50), 1180, R.uniform(500, 800), R.uniform(30, 60), "#1d4a4f", branches=True))
o.append('</g>')
o.append(f'<rect x="-100" y="900" width="{W+200}" height="380" fill="#9cd0c6" opacity=".55" filter="url(#fog)"/>')
# moon beams
for a, wdt in ((-22, 120), (-14, 70), (-6, 150), (4, 90)):
    o.append(f'<g transform="rotate({a} 700 420)" filter="url(#blur20)"><polygon points="{700 - wdt/3},420 {700 + wdt/3},420 {700 + wdt},1900 {700 - wdt},1900" fill="url(#beam)"/></g>')
# mid layer
o.append('<g opacity=".9" filter="url(#blur2)">')
for x, h, w in ((90, 1100, 90), (330, 950, 60), (880, 1050, 80), (1010, 900, 55)):
    o.append(tree(x, 1330, h, w, "#12333a", moss="#2f5e4a", lean=R.uniform(-30, 30)))
o.append('</g>')
# ground + stream
o.append('<path d="M0,1300 Q300,1270 540,1300 T1080,1290 L1080,1920 L0,1920 Z" fill="#0d2a2c"/>')
o.append('<path d="M520,1305 C640,1330 700,1380 640,1450 C560,1540 380,1580 420,1700 C450,1800 700,1840 760,1920 L380,1920 C300,1840 220,1760 260,1660 C300,1560 470,1500 520,1440 C560,1390 500,1340 470,1310 Z" fill="url(#water)" opacity=".85"/>')
for i in range(26):
    y = R.uniform(1330, 1900); x = 520 + 160 * math.sin(y / 120) - 40
    o.append(f'<path d="M{x:.0f},{y:.0f} h{R.uniform(20, 70):.0f}" stroke="#d8f3ea" stroke-width="{R.uniform(1.5, 4):.1f}" opacity="{R.uniform(.25, .7):.2f}" stroke-linecap="round"/>')
# stones
for i in range(14):
    x, y = R.uniform(220, 860), R.uniform(1360, 1880); r = R.uniform(14, 40)
    o.append(f'<ellipse cx="{x:.0f}" cy="{y:.0f}" rx="{r*1.4:.0f}" ry="{r:.0f}" fill="#1f3f40" stroke="#0a1c1d" stroke-width="3"/>'
             f'<ellipse cx="{x + r*0.3:.0f}" cy="{y - r*0.4:.0f}" rx="{r*0.6:.0f}" ry="{r*0.3:.0f}" fill="#7fb3a8" opacity=".5"/>')
# low fog over ground
o.append(f'<rect x="-100" y="1250" width="{W+200}" height="300" fill="#bfe3da" opacity=".5" filter="url(#fog)"/>')
# Kit with lantern (mid-ground, right of the stream), cool moon key + warm lantern
o.append('<g transform="translate(800 1090) scale(0.62)" filter="url(#night)">' + full("fear", pose="reach_lantern", uid="k", lantern=True) + '</g>')
o.append('<circle cx="938" cy="1128" r="300" fill="url(#lglow)" style="mix-blend-mode:screen"/>')
# fireflies
for i in range(30):
    x, y = R.uniform(0, W), R.uniform(900, 1750)
    o.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{R.uniform(6, 14):.0f}" fill="#ffd66b" opacity=".25" filter="url(#blur6)"/><circle cx="{x:.0f}" cy="{y:.0f}" r="2.5" fill="#fff3b0"/>')
# foreground framing: big dark tree + ferns, defocused
o.append('<g filter="url(#blur6)">' + tree(-40, 1960, 1900, 230, "#050f12", branches=True) + '</g>')
def fern(x, y, L, ang, col):
    p = [f'<g transform="translate({x} {y}) rotate({ang})">', f'<path d="M0,0 Q{L*0.2},{-L*0.5} {L*0.1},{-L}" stroke="{col}" stroke-width="7" fill="none"/>']
    for k in range(1, 14):
        t = k / 14; px, py = L * 0.2 * t * (1 - t) * 4 * 0.5, -L * t; s = (1 - t) * L * 0.28 + 12
        for d in (-1, 1):
            p.append(f'<path d="M{px},{py} q{d*s*0.6},{-s*0.1} {d*s},{s*0.35} q{-d*s*0.5},{-s*0.05} {-d*s},{-s*0.35} Z" fill="{col}"/>')
    p.append('</g>'); return "".join(p)
o.append('<g filter="url(#blur6)">')
for x, L, a in ((60, 520, 18), (180, 420, -8), (1000, 560, -22), (900, 380, 10), (1080, 450, -40)):
    o.append(fern(x, 1960, L, a, "#04110f"))
o.append('</g>')
o.append(f'<rect width="{W}" height="{H}" fill="url(#vig)"/><rect width="{W}" height="{H}" filter="url(#grain)" fill="#fff"/></svg>')
open(sys.argv[1], "w").write("".join(o))
