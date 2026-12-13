// Maps you could play a board game on (stage 4): territory changes by a PHYSICAL action, never a plain recolour.
// A region is a paper patch that lifts (big soft shadow = height), slaps down (shake + scraps), peels at a corner,
// or is torn off; borders are cut along a dashed line; game tokens hop along routes; flags get planted.
// Idea from Lemo Opuscar's comic-history "native moves", re-made in our style (Natural Earth paths via map.js).
// Additions only. Index: engine/CAPABILITIES.md.
import { INK, PAL, LINE, rng, fillStroke, stroke } from './style.js';
import { clamp, lerp, ease } from './kit.js';

const TAU = Math.PI * 2;
const bboxOf = pts => { let a = 1e9, b = 1e9, c = -1e9, d = -1e9; for (const [x, y] of pts) { a = Math.min(a, x); b = Math.min(b, y); c = Math.max(c, x); d = Math.max(d, y); } return [a, b, c, d]; };
// outer ring of a GeoJSON geometry projected by P (largest polygon), for centroids and effects
export function ringOf(geom, P) { const polys = geom.type === 'Polygon' ? [geom.coordinates] : geom.coordinates; let best = null, bs = -1;
  for (const p of polys) { const pts = p[0].map(P), [a, b, c, d] = bboxOf(pts), s = (c - a) * (d - b); if (s > bs) { bs = s; best = pts; } } return best; }
export const centerOf = pts => { const [a, b, c, d] = bboxOf(pts); return [(a + c) / 2, (b + d) / 2]; };

// a region as a paper patch. state:
//   lift  k 0..1: rises (shadow grows and offsets, patch scales 1 -> 1.06)
//   slap  k 0..1: falls from lifted and lands with an overshoot (call shake/scraps at k = 0.35 yourself, or use slapFX)
//   peel  k 0..1: one corner curls up showing the paper back (it "won't lie flat")
//   flat: lying on the map with a thin paper-edge shadow
// o: { col, edge ('#f6efdc' cream rim), dashed (print a cut line inside the edge) }
export function patch(c, path, ring, state = 'flat', k = 1, o = {}) {
  const [cx, cy] = centerOf(ring), col = o.col || PAL.coral;
  let h = 0, s = 1; if (state === 'lift') { h = ease.out(clamp(k)); s = 1 + 0.06 * h; } else if (state === 'slap') { const q = clamp(k / 0.35); h = 1 - ease.in(q); s = 1 + 0.06 * h; if (k > 0.35) { const r = (k - 0.35) / 0.65; s = 1 - 0.03 * Math.exp(-r * 8) * Math.cos(r * 30); h = 0; } }
  c.save(); c.translate(cx, cy); c.scale(s, s); c.translate(-cx, -cy);
  c.save(); c.translate(6 + 40 * h, 6 + 40 * h); c.fillStyle = `rgba(14,16,34,${0.22 + 0.12 * h})`; if (h > 0.05) c.filter = `blur(${Math.round(4 + 18 * h)}px)`; c.fill(path); c.filter = 'none'; c.restore();   // height is shadow
  c.translate(0, -30 * h);
  c.fillStyle = col; c.fill(path); c.lineWidth = 10; c.strokeStyle = o.edge || '#f6efdc'; c.stroke(path); c.lineWidth = LINE.map; c.strokeStyle = INK; c.stroke(path);
  if (o.dashed) { c.save(); c.clip(path); c.setLineDash([14, 10]); c.lineWidth = 3; c.strokeStyle = 'rgba(31,35,64,0.6)'; c.translate(cx, cy); c.scale(0.92, 0.92); c.translate(-cx, -cy); c.stroke(path); c.restore(); }
  if (state === 'peel' && k > 0) { const [x0, y0, x1, y1] = bboxOf(ring), cw = (x1 - x0) * 0.32 * ease.out(clamp(k)), px = x1, py = y0;     // top-right corner curls toward the centre
    c.beginPath(); c.moveTo(px - cw, py); c.quadraticCurveTo(px - cw * 0.3, py + cw * 0.2, px, py + cw); c.lineTo(px - cw * 0.8, py + cw * 0.9); c.closePath(); fillStroke(c, 1, '#efe3c6', LINE.inner);
    c.beginPath(); c.moveTo(px - cw, py); c.lineTo(px, py); c.lineTo(px, py + cw); c.closePath(); c.fillStyle = 'rgba(14,16,34,0.25)'; c.fill(); }
  c.restore();
}
// paper scraps and ink burst when a patch slaps down (k 0..1 after the landing)
export function slapFX(c, x, y, k, seed = 2) { if (k <= 0 || k >= 1) return; const r = rng(seed); for (let i = 0; i < 14; i++) { const a = r() * TAU, v = 160 + r() * 260, px = x + Math.cos(a) * v * k, py = y + Math.sin(a) * v * k * 0.6 - 200 * k * (1 - k); c.save(); c.translate(px, py); c.rotate(k * 6 * (r() - 0.5)); c.globalAlpha = 1 - k; c.fillStyle = r() < 0.5 ? '#f6efdc' : INK; c.fillRect(-10, -6, 20, 12); c.restore(); }
  for (let i = 0; i < 10; i++) { const a = i * TAU / 10, r0 = 60 + 200 * ease.out(k); c.beginPath(); c.moveTo(x + Math.cos(a) * r0, y + Math.sin(a) * r0 * 0.6); c.lineTo(x + Math.cos(a) * (r0 + 50), y + Math.sin(a) * (r0 + 50) * 0.6); stroke(c, 1, 8 * (1 - k), INK); } }
// cut along a border: a dashed line printed along the ring, drawn up to progress k, with scissors at the tip
export function cutLine(c, ring, k, o = {}) { const n = Math.max(2, Math.floor(ring.length * clamp(k))); c.save(); c.setLineDash([16, 12]); c.lineDashOffset = -(o.t || 0) * 40; c.beginPath(); ring.slice(0, n).forEach((p, i) => i ? c.lineTo(...p) : c.moveTo(...p)); stroke(c, 1, 6, o.col || INK); c.restore();
  if (k > 0 && k < 1) { const [x, y] = ring[n - 1], [x0, y0] = ring[Math.max(0, n - 4)], a = Math.atan2(y - y0, x - x0), open = 0.35 + 0.25 * Math.sin((o.t || 0) * 30); scissors(c, x, y, a, open, o.s || 1); } }
export function scissors(c, x, y, a = 0, open = 0.4, s = 1) { c.save(); c.translate(x, y); c.rotate(a); c.scale(s, s);
  for (const sg of [-1, 1]) { c.save(); c.rotate(sg * open / 2); c.beginPath(); c.moveTo(0, 0); c.lineTo(-90, sg * 8); c.lineTo(-90, -sg * 2); c.closePath(); fillStroke(c, 1, '#c9ced6', LINE.inner); c.beginPath(); c.ellipse(28, -sg * 16, 20, 13, 0, 0, TAU); c.lineWidth = 10; c.strokeStyle = '#c8463a'; c.stroke(); c.restore(); }
  c.beginPath(); c.arc(0, 0, 6, 0, TAU); fillStroke(c, 1, PAL.mustard, 2); c.restore(); }
// a board-game token hopping along route points (k 0..1 progress; hops = number of hops)
export function token(c, pts, k, o = {}) { const n = pts.length - 1, f = clamp(k) * n, i = Math.min(n - 1, Math.floor(f)), q = f - i, hops = o.hops || 1;
  const [x0, y0] = pts[i], [x1, y1] = pts[i + 1], x = lerp(x0, x1, q), y = lerp(y0, y1, q) - Math.abs(Math.sin(q * Math.PI * hops)) * (o.hop ?? 60), s = o.s || 1, col = o.col || PAL.coral;
  c.beginPath(); c.ellipse(lerp(x0, x1, q), lerp(y0, y1, q), 34 * s, 12 * s, 0, 0, TAU); c.fillStyle = 'rgba(14,16,34,0.3)'; c.fill();
  c.save(); c.translate(x, y); c.scale(s, s); c.beginPath(); c.moveTo(-30, 0); c.quadraticCurveTo(-34, -40, -14, -56); c.arc(0, -72, 22, Math.PI * 0.75, Math.PI * 2.25); c.quadraticCurveTo(34, -40, 30, 0); c.closePath(); fillStroke(c, 1, col, LINE.inner * 1.3); c.beginPath(); c.ellipse(-8, -76, 6, 9, -0.4, 0, TAU); c.fillStyle = 'rgba(255,255,255,0.5)'; c.fill(); c.restore(); }
// a flag planted with a thump: k 0..1 (drops from above, wobbles); cols = stripes, vertical by default
export function plantFlag(c, x, y, k, cols = [PAL.navy, '#f4efe4', PAL.coral], o = {}) { if (k <= 0) return; const drop = (1 - ease.in(clamp(k / 0.3))) * 260, wob = k > 0.3 ? Math.exp(-(k - 0.3) * 8) * Math.sin((k - 0.3) * 40) * 0.25 : 0, s = o.s || 1, t = o.t || 0;
  c.save(); c.translate(x, y - drop); c.rotate(wob); c.scale(s, s); c.beginPath(); c.moveTo(0, 0); c.lineTo(0, -230); stroke(c, 1, 8, '#5a3e2a');
  const fw = 150, fh = 100;
  for (let i = 0; i < cols.length; i++) { c.beginPath(); for (let j = 0; j <= 12; j++) { const q = j / 12, wv = Math.sin(q * 5 + t * 5) * 9 * q; c.lineTo(q * fw, -230 + (o.horizontal ? i * fh / cols.length : 0) + wv); }
    for (let j = 12; j >= 0; j--) { const q = j / 12, wv = Math.sin(q * 5 + t * 5) * 9 * q; c.lineTo(q * fw, -230 + (o.horizontal ? (i + 1) * fh / cols.length : fh) + wv); } c.closePath();
    if (!o.horizontal) { c.save(); c.clip(); c.fillStyle = cols[i]; c.fillRect(i * fw / cols.length, -260, fw / cols.length + 1, fh + 60); c.restore(); } else { c.fillStyle = cols[i]; c.fill(); } }
  c.beginPath(); for (let j = 0; j <= 12; j++) { const q = j / 12; c.lineTo(q * fw, -230 + Math.sin(q * 5 + t * 5) * 9 * q); } for (let j = 12; j >= 0; j--) { const q = j / 12; c.lineTo(q * fw, -230 + fh + Math.sin(q * 5 + t * 5) * 9 * q); } c.closePath(); stroke(c, 1, LINE.inner);
  c.restore(); if (k > 0.3 && k < 0.6) { c.beginPath(); c.ellipse(x, y, 90 * (k - 0.3) * 4, 20 * (k - 0.3) * 4, 0, 0, TAU); stroke(c, 1, 5 * (1 - (k - 0.3) / 0.3), INK); } }
