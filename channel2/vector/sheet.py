"""Kit model sheet: full body + 6 expressions (same parametric design). Writes SVG; render with render.js."""
import sys
from kit import full, head, DEFS
out = sys.argv[1]
W, H = 1920, 1080
p = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', DEFS,
     '<rect width="100%" height="100%" fill="#efe4cf"/>',
     '<text x="40" y="70" font-family="DejaVu Sans" font-weight="bold" font-size="44" fill="#3b2a1e">KIT  (concept C, hybrid) - vector rig test</text>']
# full body, scale 0.9
p.append(f'<g transform="translate(330 100) scale(0.92)">{full("neutral", uid="fb")}</g>')
names = ["fear", "surprise", "confusion", "determination", "happiness", "suspicion"]
for i, n in enumerate(names):
    cx, cy = 820 + (i % 3) * 370, 140 + (i // 3) * 470
    p.append(f'<rect x="{cx - 170}" y="{cy - 20}" width="340" height="420" rx="18" fill="#f7efe0" stroke="#cdbb9b" stroke-width="3"/>')
    p.append(f'<g transform="translate({cx} {cy - 10}) scale(0.88)">{head(n, uid=n[:3] + str(i))}</g>')
    p.append(f'<text x="{cx}" y="{cy + 385}" text-anchor="middle" font-family="DejaVu Sans" font-weight="bold" '
             f'font-size="30" fill="#3b2a1e">{n.upper()}</text>')
p.append('</svg>')
open(out, "w").write("".join(p))
