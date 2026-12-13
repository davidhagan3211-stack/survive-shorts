// Cinematic light for the 2D engine: darkness with light pools, window shafts, cast shadows (floor and noir wall
// shadows), silhouettes, rim light, colour grades and flicker. Screen-space or world-space: call inside or outside
// the camera as needed. Additions only. Index: engine/CAPABILITIES.md.
import { INK, rng } from './style.js';
import { clamp } from './kit.js';

const W = 1080, H = 1920, TAU = Math.PI * 2;
const pad = (w, h) => { const cv = document.createElement('canvas'); cv.width = w; cv.height = h; return cv; };
let SIL, DARK;

// colour grade over everything drawn so far. mood: noir, candle, dusk, night, tense, golden, cold, sepia; a = strength
const GRADES = { noir: '#5f6c8f', candle: '#d89a5a', dusk: '#b0708a', night: '#3d4f8a', tense: '#8a9a6a', golden: '#f0b860', cold: '#8fb0d0', sepia: '#c9a878' };
export function grade(c, mood, a = 0.45) { c.save(); c.setTransform(1, 0, 0, 1, 0, 0); c.globalCompositeOperation = 'multiply'; c.globalAlpha = a; c.fillStyle = GRADES[mood] || mood; c.fillRect(0, 0, W, H); c.restore(); }

// darkness with holes: lights [{x, y, r, soft 0..1}] (screen coordinates), amb 0..1 = how dark, col = shadow colour
export function darkness(c, lights = [], amb = 0.7, col = '#0e1022') {
  DARK = DARK || pad(W, H); const d = DARK.getContext('2d'); d.globalCompositeOperation = 'source-over'; d.clearRect(0, 0, W, H);
  d.globalAlpha = amb; d.fillStyle = col; d.fillRect(0, 0, W, H); d.globalAlpha = 1; d.globalCompositeOperation = 'destination-out';
  const m = c.getTransform(), sc = Math.hypot(m.a, m.b);           // lights are given in the same (world) coordinates as the drawing
  for (const L0 of lights) { const L = { ...L0, x: m.a * L0.x + m.c * L0.y + m.e, y: m.b * L0.x + m.d * L0.y + m.f, r: L0.r * sc }; const g = d.createRadialGradient(L.x, L.y, L.r * (1 - (L.soft ?? 0.7)), L.x, L.y, L.r); g.addColorStop(0, `rgba(0,0,0,${L.a ?? 1})`); g.addColorStop(1, 'rgba(0,0,0,0)'); d.fillStyle = g; d.fillRect(0, 0, W, H); }
  c.save(); c.setTransform(1, 0, 0, 1, 0, 0); c.drawImage(DARK, 0, 0); c.restore();
}
// warm additive light pool (lamp, candle, fire, torch)
export function pool(c, x, y, r, col = '255,214,150', a = 0.5) { c.save(); c.globalCompositeOperation = 'screen'; const g = c.createRadialGradient(x, y, 0, x, y, r); g.addColorStop(0, `rgba(${col},${a})`); g.addColorStop(1, `rgba(${col},0)`); c.fillStyle = g; c.fillRect(x - r, y - r, 2 * r, 2 * r); c.restore(); }
// a beam of light: from the quad `src` (4 points, e.g. a window) pushed along (dx, dy); dust motes float inside it
export function shaft(c, src, dx, dy, o = {}) {
  const dst = src.map(([x, y]) => [x + dx, y + dy]), col = o.col || '255,236,190', a = o.a ?? 0.32;
  c.save(); c.globalCompositeOperation = 'screen';
  const pairs = [[0, 1], [1, 2], [2, 3], [3, 0]];
  for (const [i, j] of pairs) { c.beginPath(); c.moveTo(...src[i]); c.lineTo(...src[j]); c.lineTo(...dst[j]); c.lineTo(...dst[i]); c.closePath();
    const g = c.createLinearGradient(src[0][0], src[0][1], src[0][0] + dx, src[0][1] + dy); g.addColorStop(0, `rgba(${col},${a * 0.5})`); g.addColorStop(1, `rgba(${col},0)`); c.fillStyle = g; c.fill(); }
  c.beginPath(); dst.forEach((p, i) => i ? c.lineTo(...p) : c.moveTo(...p)); c.closePath(); c.fillStyle = `rgba(${col},${a * 0.45})`; c.fill();
  if (o.t != null) { const r = rng(o.seed || 4); c.fillStyle = `rgba(${col},0.8)`; for (let i = 0; i < (o.motes ?? 26); i++) { const k = (r() + o.t * 0.03 * (0.5 + r())) % 1, s = r(), x = src[0][0] + (src[2][0] - src[0][0]) * s + dx * k, y = src[0][1] + (src[2][1] - src[0][1]) * s + dy * k + Math.sin(o.t + i) * 8; c.fillRect(x, y, 4, 4); } }
  c.restore();
}
export const flicker = (t, seed = 1, amt = 0.12) => 1 - amt * (0.5 + 0.5 * Math.sin(t * 23 + seed) * Math.sin(t * 7.3 + seed * 3));

// render anything into a one-colour silhouette (draw(cx) draws in normal coordinates)
function silLayer(c, draw, col) { SIL = SIL || pad(W, H); const s = SIL.getContext('2d'); s.setTransform(1, 0, 0, 1, 0, 0); s.globalCompositeOperation = 'source-over'; s.clearRect(0, 0, W, H); s.setTransform(c.getTransform()); draw(s); s.setTransform(1, 0, 0, 1, 0, 0); s.globalCompositeOperation = 'source-in'; s.fillStyle = col; s.fillRect(0, 0, W, H); return SIL; }
// a figure as a flat silhouette (suspense: a shape in a doorway, against a window or a fire)
export function silhouette(c, draw, col = INK, a = 1) { const L = silLayer(c, draw, col); c.save(); c.globalAlpha = a; c.setTransform(1, 0, 0, 1, 0, 0); c.drawImage(L, 0, 0); c.restore(); }
// a cast shadow of a figure standing at foot point (x, y): o = { dir: -1/1 (away from the light), len (0.2 flat floor .. 1.2 long), a, wall: false }
// wall: true = a noir shadow thrown up a wall behind (scale > 1, offset dx, dy); the figure is drawn by draw(cx) as usual
export function castShadow(c, draw, x, y, o = {}) {
  const L = silLayer(c, draw, o.col || '#0e1022'), m = c.getTransform(), X = m.a * x + m.c * y + m.e, Y = m.b * x + m.d * y + m.f; x = X; y = Y;
  c.save(); c.setTransform(1, 0, 0, 1, 0, 0); c.globalAlpha = o.a ?? 0.35;
  if (o.wall) { const s = o.scale ?? 1.6; c.translate(x + (o.dx ?? 140), y + (o.dy ?? -80)); c.scale(s, s); c.translate(-x, -y); }
  else { c.translate(x, y); c.transform(1, 0, (o.dir ?? 1) * (o.len ?? 0.8) * 1.4, -(o.len ?? 0.8) * 0.28, 0, 0); c.translate(-x, -y); }
  c.drawImage(L, 0, 0); c.restore();
}
// rim light: a light-coloured silhouette offset behind the figure, then the figure on top (call it instead of draw)
export function rimLit(c, draw, dx = -10, col = '#ffe7b0', a = 0.9) { const L = silLayer(c, draw, col); c.save(); c.globalAlpha = a; c.setTransform(1, 0, 0, 1, 0, 0); c.drawImage(L, dx, -Math.abs(dx) * 0.4); c.restore(); draw(c); }
// soft contact shadow under anything standing on a floor
export function contact(c, x, y, w, a = 0.28) { const g = c.createRadialGradient(x, y, 0, x, y, w); g.addColorStop(0, `rgba(14,16,34,${a})`); g.addColorStop(1, 'rgba(14,16,34,0)'); c.save(); c.translate(x, y); c.scale(1, 0.22); c.translate(-x, -y); c.fillStyle = g; c.fillRect(x - w, y - w, 2 * w, 2 * w); c.restore(); }
// atmospheric depth: haze that thickens with distance (y0 far .. y1 near), and a fog band
export function depthHaze(c, y0, y1, col = '210,220,235', a = 0.45) { const g = c.createLinearGradient(0, y0, 0, y1); g.addColorStop(0, `rgba(${col},${a})`); g.addColorStop(1, `rgba(${col},0)`); c.fillStyle = g; c.fillRect(-400, y0, W + 800, y1 - y0); }
export function fogBand(c, y, h, t, col = '220,225,235', a = 0.22) { for (let i = 0; i < 7; i++) { const x = ((i * 260 + t * 25 * (1 + i % 3)) % (W + 800)) - 400, yy = y + Math.sin(i * 2) * h * 0.25, rx = 420, ry = h * 0.6; c.save(); c.translate(x, yy); c.scale(1, ry / rx); const g = c.createRadialGradient(0, 0, 0, 0, 0, rx); g.addColorStop(0, `rgba(${col},${a})`); g.addColorStop(1, `rgba(${col},0)`); c.fillStyle = g; c.fillRect(-rx, -rx, 2 * rx, 2 * rx); c.restore(); } }
export { clamp };
