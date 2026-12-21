// Face textures for the thin-3D stickmen (rig3d): the APPROVED face drawing (simple/stickfig.js face(), unchanged)
// on a transparent square, one PNG per character + expression. The square spans the head's front view: centre =
// head centre, half-width = head radius (rig.py projects it onto the front of the 3D head).
//   node faces.mjs <out dir>          -> <out>/<CHAR>_<expr>.png
import { createRequire } from 'node:module';
import fs from 'node:fs'; import path from 'node:path';
const { chromium } = createRequire(import.meta.url)('playwright');
const here = path.dirname(new URL(import.meta.url).pathname);
const FIG = fs.readFileSync(path.resolve(here, '../simple/stickfig.js'), 'utf8');
const out = process.argv[2] || 'faces'; fs.mkdirSync(out, { recursive: true });
const CAST = JSON.parse(fs.readFileSync(path.join(here, 'cast.json'), 'utf8'));
const EXPR = ['neutral', 'happy', 'sad', 'angry', 'confused', 'scared', 'surprised', 'worried', 'tired', 'relief', 'blink',
  'determined', 'effort', 'terrified', 'joy', 'dizzy'];
// v2 (owner 2026-12-21: "more expressive"): five extra faces drawn in the SAME style (ink, line weight, eye/brow/mouth
// positions of stickfig.js face()): determined, effort (squeezed eyes + clenched teeth), terrified (tiny pupils, open
// screaming mouth), joy (closed smiling eyes + open laugh), dizzy (spiral eyes). Sweat / tear drops in the stickfig blue.
const EXTRA = `function extraFace(c, u, e, w) {
  const INK = StickFig.INK, PAPER = StickFig.PAPER, E = [[-0.29 * u, -0.02 * u], [0.29 * u, -0.02 * u]];
  c.lineWidth = w; c.strokeStyle = INK; c.fillStyle = INK;
  const brow = (a) => { c.save(); c.lineWidth = w * 1.25; E.forEach(([x], i) => { const s = i ? 1 : -1, xi = x - s * 0.11 * u, xo = x + s * 0.13 * u;
    c.beginPath(); c.moveTo(xi, a[0] * u); c.quadraticCurveTo((xi + xo) / 2, (Math.min(a[0], a[1]) - 0.05) * u, xo, a[1] * u); c.stroke(); }); c.restore(); };
  const drop = (x, y, s) => { c.fillStyle = '#5aa9e6'; c.beginPath(); c.moveTo(x, y - s * 1.6); c.quadraticCurveTo(x + s, y - s * 0.2, x, y + s * 0.7);
    c.quadraticCurveTo(x - s, y - s * 0.2, x, y - s * 1.6); c.fill(); c.fillStyle = INK; };
  const my = 0.42 * u;
  if (e === 'determined') {
    for (const [x, y] of E) { c.beginPath(); c.ellipse(x, y + 0.01 * u, 0.07 * u, 0.09 * u, 0, 0, 7); c.fill(); }
    brow([-0.17, -0.36]);
    c.beginPath(); c.moveTo(-0.17 * u, my + 0.02 * u); c.quadraticCurveTo(0, my - 0.03 * u, 0.17 * u, my + 0.04 * u); c.stroke();
  } else if (e === 'effort') {
    E.forEach(([x, y], i) => { const s = i ? -1 : 1; c.beginPath(); c.moveTo(x - s * 0.1 * u, y - 0.08 * u); c.lineTo(x + s * 0.08 * u, y); c.lineTo(x - s * 0.1 * u, y + 0.08 * u); c.stroke(); });
    brow([-0.16, -0.34]);
    c.save(); c.lineWidth = w * 0.7; c.fillStyle = PAPER; c.beginPath(); c.roundRect(-0.26 * u, my - 0.1 * u, 0.52 * u, 0.22 * u, 0.07 * u); c.fill(); c.stroke();
    c.lineWidth = w * 0.45; c.beginPath(); c.moveTo(-0.24 * u, my + 0.01 * u); c.lineTo(0.24 * u, my + 0.01 * u);
    for (const k of [-0.13, 0, 0.13]) { c.moveTo(k * u, my - 0.1 * u); c.lineTo(k * u, my + 0.12 * u); } c.stroke(); c.restore();
    drop(0.92 * u, -0.45 * u, 0.08 * u); drop(-0.86 * u, -0.2 * u, 0.06 * u);
  } else if (e === 'terrified') {
    for (const [x, y] of E) { c.fillStyle = PAPER; c.beginPath(); c.ellipse(x, y - 0.02 * u, 0.16 * u, 0.2 * u, 0, 0, 7); c.fill(); c.stroke();
      c.fillStyle = INK; c.beginPath(); c.arc(x, y, 0.035 * u, 0, 7); c.fill(); }
    brow([-0.55, -0.42]);
    c.beginPath(); c.ellipse(0, my + 0.04 * u, 0.15 * u, 0.2 * u, 0, 0, 7); c.fill();
    c.fillStyle = '#d9534f'; c.beginPath(); c.ellipse(0, my + 0.15 * u, 0.08 * u, 0.06 * u, 0, 0, 7); c.fill();
    drop(0.95 * u, -0.5 * u, 0.09 * u);
  } else if (e === 'joy') {
    for (const [x, y] of E) { c.save(); c.lineWidth = w * 1.3; c.beginPath(); c.arc(x, y + 0.04 * u, 0.1 * u, Math.PI * 1.1, Math.PI * 1.9); c.stroke(); c.restore(); }
    brow([-0.4, -0.44]);
    c.beginPath(); c.moveTo(-0.27 * u, my - 0.08 * u); c.quadraticCurveTo(0, my - 0.02 * u, 0.27 * u, my - 0.08 * u);
    c.quadraticCurveTo(0.2 * u, my + 0.28 * u, 0, my + 0.28 * u); c.quadraticCurveTo(-0.2 * u, my + 0.28 * u, -0.27 * u, my - 0.08 * u); c.fill();
    c.fillStyle = '#d9534f'; c.beginPath(); c.ellipse(0, my + 0.18 * u, 0.1 * u, 0.06 * u, 0, 0, 7); c.fill();
  } else if (e === 'dizzy') {
    c.lineWidth = w * 0.55; for (const [x, y] of E) { c.beginPath(); for (let k = 0; k <= 40; k++) { const a = k * 0.45, r = 0.0036 * u * k; const px = x + Math.cos(a) * r, py = y + Math.sin(a) * r;
      k ? c.lineTo(px, py) : c.moveTo(px, py); } c.stroke(); }
    c.lineWidth = w; brow([-0.42, -0.3]);
    c.beginPath(); c.moveTo(-0.17 * u, my); for (let k = 1; k <= 6; k++) c.quadraticCurveTo(-0.17 * u + (k - 0.5) * 0.34 / 6 * u, my + (k % 2 ? -0.07 : 0.07) * u, -0.17 * u + k * 0.34 / 6 * u, my); c.stroke();
  }
}`;
const S = 512;
const browser = await chromium.launch(); const page = await browser.newPage();
await page.setContent(`<canvas id=c width=${S} height=${S}></canvas>`); await page.addScriptTag({ content: FIG }); await page.addScriptTag({ content: EXTRA });
for (const [name, ch] of Object.entries(CAST)) for (const e of EXPR) {
  const png = await page.evaluate(([ch, e, S]) => {
    const c = document.getElementById('c').getContext('2d'); c.clearRect(0, 0, S, S);
    const u = S / 2, w = u * 0.0807 / (ch.hr || 1);          // = head() line width relative to the head radius
    c.save(); c.translate(S / 2, S / 2); c.lineCap = 'round'; c.lineJoin = 'round'; c.strokeStyle = StickFig.INK;
    if (e === 'blink') {                                       // closed eyes: two short arcs, neutral mouth
      StickFig.face(c, u, 'tired', 0, w, ch);
    } else if (['determined', 'effort', 'terrified', 'joy', 'dizzy'].includes(e)) extraFace(c, u, e, w);
    else StickFig.face(c, u, e, 0, w, ch);
    c.restore(); return document.getElementById('c').toDataURL('image/png');
  }, [ch, e, S]);
  fs.writeFileSync(path.join(out, `${name}_${e}.png`), Buffer.from(png.split(',')[1], 'base64'));
}
await browser.close(); console.log('faces ->', out);
