// Stickman acting for Blender: the approved 2D characters (simple/stickfig.js) drawn per frame to transparent PNGs,
// which ship/opening Blender scenes map onto card planes. Keyframed poses are eased between keys; the expression
// switches at each key. Canvas 768 x 1152, figure H 860 px, feet on y 1100 (Blender: card height = h * 1152 / 860, ground 52 px up).
//   node cards.mjs <cards.json> <out dir> [name ...]
// cards.json: { "<name>": { "ch": "HERO", "view": "side"|"front", "face": 1|-1, "frames": N, "back": false,
//                           "px": 1|2 (2 = close-ups), "keys": [{ "f": 0, "pose": "stand"|{...}, "expr": "scared" }, ...] } }
import { createRequire } from 'node:module';
import fs from 'node:fs'; import path from 'node:path';
const { chromium } = createRequire(import.meta.url)('playwright');
const here = path.dirname(new URL(import.meta.url).pathname);
const FIG = fs.readFileSync(path.resolve(here, '../../../../simple/stickfig.js'), 'utf8');
const [specFile, out, ...only] = process.argv.slice(2);
const spec = JSON.parse(fs.readFileSync(specFile, 'utf8'));
const TEAL = '#17a398', ORANGE = '#f27a1a', NAVY = '#1f2a4a';
const CAST = {                     // = sets.js cast presets (director pack art bible); keep in step
  HERO: { name: 'HERO', h: 1.0, hr: 1.05, shirt: TEAL, body: 'bean', hair: 'none' },
  OFF_A: { name: 'OFFICER A', h: 1.04, hr: 1.0, shirt: NAVY, body: 'bean', vest: ORANGE, under: NAVY, hat: 'cap', hatCol: NAVY, hatBadge: '#e0b43a', hair: 'none' },
  OFF_B: { name: 'OFFICER B', h: 1.02, hr: 1.0, shirt: '#f2c522', body: 'bean', vest: '#f2c522', under: NAVY, hat: 'cap', hatCol: NAVY, hatBadge: '#e0b43a', hair: 'none' },
  KID: { name: 'CHILD', h: 0.66, hr: 1.22, shirt: '#f5c518', body: 'bean', hair: 'none' },
};
CAST.HERO_VEST = { ...CAST.HERO, vest: ORANGE, under: TEAL }; CAST.KID_VEST = { ...CAST.KID, vest: ORANGE, under: '#f5c518' };

const browser = await chromium.launch();
const page = await browser.newPage();
await page.setContent('<canvas id=c width=768 height=1152></canvas>');
await page.addScriptTag({ content: FIG });
for (const [name, s] of Object.entries(spec)) {
  if (only.length && !only.includes(name)) continue;
  const dir = path.join(out, name); fs.mkdirSync(dir, { recursive: true });
  const ch = CAST[s.ch] || s.ch;
  for (let f = 0; f < s.frames; f++) {
    const url = await page.evaluate(({ s, ch, f }) => {
      const F = window.StickFig, c = document.getElementById('c'), px = s.px || 1;
      if (c.width !== 768 * px) { c.width = 768 * px; c.height = 1152 * px; }
      const g = c.getContext('2d'); g.setTransform(px, 0, 0, px, 0, 0);
      const P = (p) => typeof p === 'string' ? { ...F.POSES[p] } : { ...p };
      const keys = s.keys; let i = 0; while (i < keys.length - 1 && keys[i + 1].f <= f) i++;
      const a = keys[i], b = keys[Math.min(i + 1, keys.length - 1)];
      let u = b.f > a.f ? Math.min(1, (f - a.f) / (b.f - a.f)) : 0; u = u * u * (3 - 2 * u);   // smoothstep
      const pa = P(a.pose), pb = P(b.pose), pose = {};
      for (const k of new Set([...Object.keys(pa), ...Object.keys(pb)])) {
        const z = (k === 'air' || k === 'lean') ? 0 : undefined, x = pa[k] ?? z ?? pb[k], y = pb[k] ?? z ?? pa[k];
        pose[k] = Array.isArray(x) ? x.map((v, j) => v + (y[j] - v) * u) : typeof x === 'number' ? x + (y - x) * u : x;
      }
      g.clearRect(0, 0, 768, 1152);   // (in the scaled space)
      const J = F.fig(g, { x: 384, y: 1100, H: 860, ch, expr: (u > 0.5 && b.expr) ? b.expr : (a.expr || 'neutral'),
        face: s.face || 1, view: s.view || 'side', shadow: false, pose });
      if (s.back) { g.fillStyle = '#fff'; g.strokeStyle = '#161616'; g.lineWidth = 860 * 0.011 * 1.1; g.beginPath(); g.arc(J.head[0], J.head[1], J.r, 0, 7); g.fill(); g.stroke(); }
      return c.toDataURL('image/png');
    }, { s, ch, f });
    fs.writeFileSync(path.join(dir, String(f + 1).padStart(4, '0') + '.png'), Buffer.from(url.split(',')[1], 'base64'));
  }
  console.log(name, s.frames, 'frames');
}
await browser.close();
