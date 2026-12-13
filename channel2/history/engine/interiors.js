// Perspective interiors: one-point rooms with real depth (floor, side walls, ceiling converge on a vanishing point),
// period presets, wall furniture placed by depth, windows that throw light shafts, and foreground framing objects.
// Move `vp` and `back` to shoot the same room from another angle: the variety comes from the camera, not new code.
//   const R = room(c, { ...ROOMS.office1940, vp: [380, 900], rect: [x0, y0, x1, y1] (back wall), seed: 3, t });   // returns helpers for placing things
//   R.floorY(0.6) -> y of a floor line 60% of the way to the camera; R.scaleAt(0.6) -> character height factor
// Additions only. Index: engine/CAPABILITIES.md.
import { INK, PAL, LINE, rng, fillStroke, stroke } from './style.js';
import { lerp, clamp } from './kit.js';
import { shaft } from './light.js';

const TAU = Math.PI * 2;
export const ROOMS = {
  office1940: { wall: '#7d8a7a', side: '#6c786a', floor: 'boards', floorCol: '#6a4a32', ceil: 'plain', ceilCol: '#a9b1a3', wainscot: '#4e3a2c',
    items: ['filing', 'window', 'map', 'clock'], left: ['shelf', 'portrait'], right: ['door', 'filing'], lamp: true },
  palace: { wall: '#c9b48a', side: '#b8a278', floor: 'tiles', floorCol: '#e8e0cc', floorCol2: '#3a3a48', ceil: 'beams', ceilCol: '#8a6a4a', wainscot: '#8a2f3a',
    items: ['curtain', 'portrait', 'curtain'], left: ['window', 'window'], right: ['portrait', 'door'], chandelier: true },
  tavern: { wall: '#9a7a58', side: '#8a6a4a', floor: 'boards', floorCol: '#5a3e2a', ceil: 'beams', ceilCol: '#4a3426', wainscot: null,
    items: ['shelf', 'fireplace', 'shelf'], left: ['window', 'barrels'], right: ['door', 'portrait'], lamp: true },
  study: { wall: '#6b4a5a', side: '#5d4050', floor: 'carpet', floorCol: '#7a2f3a', ceil: 'plain', ceilCol: '#3e2e36', wainscot: '#3a2a22',
    items: ['shelf', 'window', 'shelf'], left: ['shelf', 'portrait'], right: ['shelf', 'clock'], lamp: true },
  cell: { wall: '#7a7670', side: '#6a665f', floor: 'stone', floorCol: '#5a5650', ceil: 'plain', ceilCol: '#4a4640', wainscot: null,
    items: ['window'], left: ['chains'], right: ['door'], lamp: false },
  hall: { wall: '#d8cbb0', side: '#c4b698', floor: 'tiles', floorCol: '#efe6d2', floorCol2: '#8a7a60', ceil: 'beams', ceilCol: '#6a5a48', wainscot: '#5a4632',
    items: ['banner', 'door', 'banner'], left: ['banner', 'window'], right: ['window', 'banner'], chandelier: true },
};

export function room(c, o) {
  const [x0, y0, x1, y1] = o.rect || [250, 560, 830, 1240], [vx, vy] = o.vp || [540, 860], K = o.depth ?? 2.6, r = rng(o.seed || 1), t = o.t || 0;
  const P = (x, y, d) => [vx + (x - vx) * (1 + d * K), vy + (y - vy) * (1 + d * K)];     // a back-wall point pulled toward the camera by d
  const quad = pts => { c.beginPath(); pts.forEach((p, i) => i ? c.lineTo(...p) : c.moveTo(...p)); c.closePath(); };
  // back wall, side walls, ceiling, floor (d = 1 reaches past the frame)
  quad([[x0, y0], [x1, y0], [x1, y1], [x0, y1]]); fillStroke(c, 1, o.wall, LINE.inner);
  quad([[x0, y0], [x0, y1], P(x0, y1, 2), P(x0, y0, 2)]); fillStroke(c, 1, o.side, LINE.inner);
  quad([[x1, y0], [x1, y1], P(x1, y1, 2), P(x1, y0, 2)]); fillStroke(c, 1, shadeCol(o.side, 0.12), LINE.inner);
  quad([[x0, y0], [x1, y0], P(x1, y0, 2), P(x0, y0, 2)]); fillStroke(c, 1, o.ceilCol, LINE.inner);
  const floorPts = [[x0, y1], [x1, y1], P(x1, y1, 2), P(x0, y1, 2)]; quad(floorPts); fillStroke(c, 1, o.floorCol, LINE.inner);
  c.save(); quad(floorPts); c.clip(); floor(c, o, x0, x1, y1, vx, vy, P); c.restore();
  if (o.ceil === 'beams') { c.save(); quad([[x0, y0], [x1, y0], P(x1, y0, 2), P(x0, y0, 2)]); c.clip(); for (let d = 0.15; d < 1; d += 0.22) { const a = P(x0, y0, d), b = P(x1, y0, d), a2 = P(x0, y0, d + 0.05), b2 = P(x1, y0, d + 0.05); quad([a, b, b2, a2]); fillStroke(c, 1, shadeCol(o.ceilCol, 0.25), LINE.inner); } c.restore(); }
  if (o.wainscot) { const h = (y1 - y0) * 0.28; quad([[x0, y1 - h], [x1, y1 - h], [x1, y1], [x0, y1]]); fillStroke(c, 1, o.wainscot, LINE.inner);
    for (const [xs, s] of [[x0, -1], [x1, 1]]) { quad([[xs, y1 - h], [xs, y1], P(xs, y1, 2), P(xs, y1 - h, 2)]); fillStroke(c, 1, shadeCol(o.wainscot, s > 0 ? 0.15 : 0), LINE.inner); } }
  // back-wall furniture, evenly spaced
  const items = o.items || [], n = items.length;
  items.forEach((k, i) => { const cx = lerp(x0, x1, (i + 0.5) / n), w = (x1 - x0) / n * 0.7; backItem(c, k, cx, y0, y1, w, r, t, o); });
  // side-wall furniture: drawn as perspective quads at depth slots
  for (const [side, list] of [['left', o.left || []], ['right', o.right || []]]) list.forEach((k, i) => sideItem(c, k, side, (i + 0.4) / (list.length + 0.3) * 0.75, side === 'left' ? x0 : x1, y0, y1, P, quad, o, t));
  if (o.chandelier) chandelier(c, (x0 + x1) / 2, y0 + 30, (x1 - x0) * 0.2, t);
  if (o.lamp) { const lx = lerp(x0, x1, 0.5), ly = y0 + 10; c.beginPath(); c.moveTo(lx, y0 - 40); c.lineTo(lx, ly + 60); stroke(c, 1, 4); c.beginPath(); c.moveTo(lx - 50, ly + 110); c.lineTo(lx - 20, ly + 60); c.lineTo(lx + 20, ly + 60); c.lineTo(lx + 50, ly + 110); c.closePath(); fillStroke(c, 1, '#3e5a4a', LINE.inner); c.beginPath(); c.arc(lx, ly + 112, 14, 0, TAU); fillStroke(c, 1, '#fff2c8', LINE.inner); }
  // helpers for staging: d 0 = against the back wall, 1 = at the camera
  const floorY = d => P(vx, y1, d)[1], scaleAt = d => 1 + d * K;
  return { floorY, scaleAt, P, x0, x1, y0, y1, vp: [vx, vy], depthOf: y => clamp((y - vy) / (y1 - vy) - 1) / K, windowLight: o._windows || [] };
}

function floor(c, o, x0, x1, y1, vx, vy, P) {
  const w = x1 - x0;
  if (o.floor === 'boards' || o.floor === 'stone') { for (let i = -14; i <= 24; i++) { const x = x0 + w * i / 10; c.beginPath(); c.moveTo(x, y1); c.lineTo(...P(x, y1, 2)); stroke(c, 1, 3, 'rgba(31,35,64,0.35)'); }
    for (let d = 0.08; d < 2; d *= 1.55) { const a = P(x0 - w * 3, y1, d), b = P(x1 + w * 3, y1, d); c.beginPath(); c.moveTo(...a); c.lineTo(...b); stroke(c, 1, o.floor === 'stone' ? 3 : 2, 'rgba(31,35,64,0.25)'); } }
  else if (o.floor === 'tiles') { let row = 0; for (let d = 0, dn; d < 2; d = dn, row++) { dn = d === 0 ? 0.12 : d * 1.45; for (let i = -14; i < 24; i++) { if ((i + row) % 2) continue; const xa = x0 + w * i / 6, xb = x0 + w * (i + 1) / 6;
      c.beginPath(); [P(xa, y1, d), P(xb, y1, d), P(xb, y1, dn), P(xa, y1, dn)].forEach((p, j) => j ? c.lineTo(...p) : c.moveTo(...p)); c.closePath(); c.fillStyle = o.floorCol2 || PAL.paperDark; c.fill(); } } }
  else if (o.floor === 'carpet') { const g = c.createLinearGradient(0, y1, 0, 1920); g.addColorStop(0, 'rgba(0,0,0,0.25)'); g.addColorStop(1, 'rgba(255,255,255,0.05)'); c.fillStyle = g; c.fillRect(-500, y1, 2100, 1500); const a = P(x0 + w * 0.2, y1, 0.05), b = P(x1 - w * 0.2, y1, 0.05), cc = P(x1 - w * 0.2, y1, 0.8), dd = P(x0 + w * 0.2, y1, 0.8); c.beginPath(); [a, b, cc, dd].forEach((p, j) => j ? c.lineTo(...p) : c.moveTo(...p)); c.closePath(); c.lineWidth = 10; c.strokeStyle = PAL.mustard; c.stroke(); }
  const g = c.createLinearGradient(0, y1, 0, y1 + 140); g.addColorStop(0, 'rgba(14,16,34,0.35)'); g.addColorStop(1, 'rgba(14,16,34,0)'); c.fillStyle = g; c.fillRect(-500, y1, 2100, 140);   // ambient occlusion at the wall
}

function backItem(c, k, cx, y0, y1, w, r, t, o) {
  const H = y1 - y0, rr = (x, y, ww, hh, col, lw = LINE.inner) => { c.beginPath(); c.rect(x, y, ww, hh); fillStroke(c, 1, col, lw); };
  if (k === 'window') { const ww = w * 0.8, hh = H * 0.45, x = cx - ww / 2, y = y0 + H * 0.14; rr(x - 10, y - 10, ww + 20, hh + 20, '#4e3a2c'); const g = c.createLinearGradient(0, y, 0, y + hh); g.addColorStop(0, o.night ? '#1b2557' : '#9fc4e0'); g.addColorStop(1, o.night ? '#34407a' : '#e6eef0'); c.fillStyle = g; c.fillRect(x, y, ww, hh);
    c.beginPath(); c.moveTo(cx, y); c.lineTo(cx, y + hh); c.moveTo(x, y + hh / 2); c.lineTo(x + ww, y + hh / 2); stroke(c, 1, 8, '#4e3a2c'); (o._windows = o._windows || []).push([[x, y], [x + ww, y], [x + ww, y + hh], [x, y + hh]]); }
  else if (k === 'portrait') { const ww = w * 0.55, hh = ww * 1.3, x = cx - ww / 2, y = y0 + H * 0.15; rr(x - 14, y - 14, ww + 28, hh + 28, '#c9a04a', LINE.main * 0.6); rr(x, y, ww, hh, '#3e3a48'); c.beginPath(); c.arc(cx, y + hh * 0.42, ww * 0.22, 0, TAU); fillStroke(c, 1, PAL.skins[r() * 5 | 0], LINE.inner); c.beginPath(); c.ellipse(cx, y + hh, ww * 0.42, hh * 0.32, 0, Math.PI, TAU); fillStroke(c, 1, [PAL.navy, PAL.plum, PAL.rust][r() * 3 | 0], LINE.inner); }
  else if (k === 'map') { const ww = w * 0.9, hh = ww * 0.7, x = cx - ww / 2, y = y0 + H * 0.12; rr(x, y, ww, hh, '#e9dcb8'); for (let i = 0; i < 4; i++) { c.beginPath(); c.ellipse(x + ww * (0.2 + r() * 0.6), y + hh * (0.2 + r() * 0.6), ww * 0.12, hh * 0.1, r(), 0, TAU); fillStroke(c, 1, '#9ab07a', 2); } for (let i = 0; i < 3; i++) { c.beginPath(); c.arc(x + ww * r(), y + hh * r(), 7, 0, TAU); fillStroke(c, 1, PAL.coral, 2); } }
  else if (k === 'clock') { const rr2 = w * 0.18, y = y0 + H * 0.2; c.beginPath(); c.arc(cx, y, rr2, 0, TAU); fillStroke(c, 1, '#f4efe0'); const a = t * 0.5; c.beginPath(); c.moveTo(cx, y); c.lineTo(cx + Math.sin(a) * rr2 * 0.8, y - Math.cos(a) * rr2 * 0.8); c.moveTo(cx, y); c.lineTo(cx + Math.sin(a / 12) * rr2 * 0.5, y - Math.cos(a / 12) * rr2 * 0.5); stroke(c, 1, 5); }
  else if (k === 'filing') { const ww = w * 0.6, hh = H * 0.55, x = cx - ww / 2, y = y1 - hh; rr(x, y, ww, hh, '#5a6a6a'); for (let i = 0; i < 4; i++) { rr(x + 10, y + 10 + i * hh / 4, ww - 20, hh / 4 - 16, '#6e7f7f'); c.fillStyle = INK; c.fillRect(cx - 16, y + 26 + i * hh / 4, 32, 8); } }
  else if (k === 'shelf') { const ww = w * 0.9, hh = H * 0.75, x = cx - ww / 2, y = y1 - hh; rr(x, y, ww, hh, '#5a3e2a'); for (let s = 0; s < 4; s++) { const sy = y + 20 + s * hh / 4; let bx = x + 12; while (bx < x + ww - 30) { const bw = 14 + r() * 18, bh = hh / 4 - 30 - r() * 30; c.beginPath(); c.rect(bx, sy + hh / 4 - 22 - bh, bw, bh); fillStroke(c, 1, [PAL.rust, PAL.navy, PAL.moss, PAL.mustard, PAL.plum][r() * 5 | 0], 2); bx += bw + 3; } c.fillStyle = '#3a2818'; c.fillRect(x, sy + hh / 4 - 22, ww, 10); } }
  else if (k === 'curtain') { const ww = w * 0.8, x = cx - ww / 2; for (let i = 0; i < 5; i++) { c.beginPath(); c.moveTo(x + i * ww / 5, y0); c.quadraticCurveTo(x + (i + 0.5) * ww / 5 + Math.sin(t + i) * 6, (y0 + y1) / 2, x + i * ww / 5, y1); c.lineTo(x + (i + 1) * ww / 5, y1); c.quadraticCurveTo(x + (i + 0.5) * ww / 5, (y0 + y1) / 2, x + (i + 1) * ww / 5, y0); c.closePath(); fillStroke(c, 1, i % 2 ? '#8a2f3a' : '#a23a46', 2); } }
  else if (k === 'door') { const ww = w * 0.6, hh = H * 0.7, x = cx - ww / 2, y = y1 - hh; rr(x - 12, y - 12, ww + 24, hh + 12, '#3e2a1e'); rr(x, y, ww, hh, o.doorOpen ? '#14121c' : '#6a4a32'); if (!o.doorOpen) { rr(x + 16, y + 20, ww - 32, hh * 0.4, '#5a3e2a'); c.beginPath(); c.arc(x + ww - 26, y + hh * 0.55, 8, 0, TAU); fillStroke(c, 1, PAL.mustard, 2); } }
  else if (k === 'fireplace') { const ww = w * 0.9, hh = H * 0.42, x = cx - ww / 2, y = y1 - hh; rr(x, y, ww, hh, '#8a7a6a'); c.beginPath(); c.rect(x + ww * 0.2, y + hh * 0.3, ww * 0.6, hh * 0.7); fillStroke(c, 1, '#1a1214', LINE.inner); for (let i = 0; i < 3; i++) { const fh = hh * (0.35 + 0.1 * Math.sin(t * 9 + i * 2)); c.beginPath(); c.moveTo(cx - ww * 0.2 + i * ww * 0.2, y + hh); c.quadraticCurveTo(cx - ww * 0.25 + i * ww * 0.2, y + hh - fh * 0.6, cx - ww * 0.13 + i * ww * 0.2, y + hh - fh); c.quadraticCurveTo(cx - ww * 0.05 + i * ww * 0.2, y + hh - fh * 0.5, cx - ww * 0.06 + i * ww * 0.2, y + hh); c.fillStyle = i % 2 ? '#f2b33d' : '#ef5b4c'; c.fill(); } }
  else if (k === 'banner') { const ww = w * 0.5, x = cx - ww / 2, y = y0 + 20, hh = H * 0.55; c.beginPath(); c.moveTo(x, y); c.lineTo(x + ww, y); c.lineTo(x + ww, y + hh); c.lineTo(cx, y + hh - ww * 0.3); c.lineTo(x, y + hh); c.closePath(); fillStroke(c, 1, o.bannerCol || '#8a2f3a', LINE.inner); c.beginPath(); c.arc(cx, y + hh * 0.35, ww * 0.22, 0, TAU); fillStroke(c, 1, PAL.mustard, 2); }
  else if (k === 'barrels') { for (let i = 0; i < 2; i++) { const bx = cx - w * 0.25 + i * w * 0.4, by = y1 - H * 0.2; c.beginPath(); c.ellipse(bx, by, w * 0.17, H * 0.2, 0, 0, TAU); fillStroke(c, 1, '#7a5232'); } }
  else if (k === 'chains') { for (let i = 0; i < 8; i++) { c.beginPath(); c.ellipse(cx, y0 + H * 0.2 + i * 26, 9, 15, i % 2 ? 0 : 1.57, 0, TAU); stroke(c, 1, 5, '#4a4a52'); } }
}

// a side-wall item at depth d (0 back .. 1 camera), drawn on the wall plane of x = xs
function sideItem(c, k, side, d, xs, y0, y1, P, quad, o, t) {
  const H = y1 - y0, span = 0.16, Q = (h, dd) => P(xs, y1 - H * h, dd);
  if (k === 'window') { const pts = [Q(0.75, d), Q(0.75, d + span), Q(0.3, d + span), Q(0.3, d)]; quad(pts); fillStroke(c, 1, '#4e3a2c', LINE.inner);
    const inner = [Q(0.72, d + 0.01), Q(0.72, d + span - 0.01), Q(0.33, d + span - 0.01), Q(0.33, d + 0.01)]; quad(inner); c.fillStyle = o.night ? '#22306a' : '#bcd6e8'; c.fill();
    (o._sideWindows = o._sideWindows || []).push(inner);
    if (o.shafts !== false && !o.night) shaft(c, inner, side === 'left' ? 520 : -520, 700, { t, a: 0.28 }); }
  else if (k === 'portrait') { const pts = [Q(0.78, d), Q(0.78, d + span * 0.8), Q(0.42, d + span * 0.8), Q(0.42, d)]; quad(pts); fillStroke(c, 1, '#c9a04a', LINE.inner); const inn = [Q(0.74, d + 0.015), Q(0.74, d + span * 0.8 - 0.015), Q(0.46, d + span * 0.8 - 0.015), Q(0.46, d + 0.015)]; quad(inn); c.fillStyle = '#3e3a48'; c.fill(); }
  else if (k === 'door') { quad([Q(0.72, d), Q(0.72, d + span), Q(0, d + span), Q(0, d)]); fillStroke(c, 1, o.doorOpen ? '#14121c' : '#6a4a32', LINE.inner); }
  else if (k === 'shelf') { quad([Q(0.85, d), Q(0.85, d + span * 1.3), Q(0, d + span * 1.3), Q(0, d)]); fillStroke(c, 1, '#5a3e2a', LINE.inner); for (let s = 1; s < 5; s++) { const a = Q(0.85 * s / 5, d), b = Q(0.85 * s / 5, d + span * 1.3); c.beginPath(); c.moveTo(...a); c.lineTo(...b); stroke(c, 1, 6, '#3a2818'); } }
  else if (k === 'filing') { quad([Q(0.5, d), Q(0.5, d + span), Q(0, d + span), Q(0, d)]); fillStroke(c, 1, '#5a6a6a', LINE.inner); }
  else if (k === 'clock') { const p = Q(0.7, d + span / 2); c.beginPath(); c.ellipse(p[0], p[1], 26 * (1 + d * 2.6) * 0.45, 26 * (1 + d * 2.6), 0, 0, TAU); fillStroke(c, 1, '#f4efe0', LINE.inner); }
  else if (k === 'banner') { quad([Q(0.95, d), Q(0.95, d + span * 0.6), Q(0.4, d + span * 0.6), Q(0.4, d)]); fillStroke(c, 1, o.bannerCol || '#8a2f3a', LINE.inner); }
  else if (k === 'barrels' || k === 'chains') backItem(c, k, P(xs, y1, d + span / 2)[0] + (side === 'left' ? 60 : -60), y0, P(xs, y1, d + span / 2)[1], 160, rng(3), t, o);
}

function chandelier(c, x, y, w, t) { c.beginPath(); c.moveTo(x, y - 80); c.lineTo(x, y + 40); stroke(c, 1, 4); c.beginPath(); c.ellipse(x, y + 60, w, w * 0.18, 0, 0, TAU); stroke(c, 1, 8, '#c9a04a'); for (let i = -2; i <= 2; i++) { const cx = x + i * w * 0.45; c.fillStyle = '#f4efe0'; c.fillRect(cx - 6, y + 24, 12, 30); c.beginPath(); c.ellipse(cx, y + 14 + Math.sin(t * 11 + i) * 2, 7, 13, 0, 0, TAU); c.fillStyle = '#ffd27a'; c.fill(); } }
const shadeCol = (hex, k) => { const n = parseInt(hex.slice(1), 16), f = v => Math.max(0, Math.round(v * (1 - k))); return `rgb(${f(n >> 16)},${f((n >> 8) & 255)},${f(n & 255)})`; };

// foreground framing objects (depth): big, dark, partly out of frame. kind: chairBack, lampShade, curtainEdge, doorFrame,
// bottle, typewriter, plant, banister, crowdHeads. side -1 left, 1 right. Drawn last, usually outside the camera move.
export function foreground(c, kind, side = 1, o = {}) {
  const col = o.col || '#1a1826', x = side < 0 ? (o.x ?? 90) : 1080 - (o.x ?? 90), y = o.y ?? 1650, s = o.s || 1, t = o.t || 0;
  c.save(); c.translate(x, y); c.scale(s * (side < 0 ? 1 : -1), s); c.fillStyle = col; c.strokeStyle = col;
  if (kind === 'chairBack') { c.beginPath(); c.roundRect(-260, -380, 420, 700, 60); c.fill(); c.fillStyle = 'rgba(255,255,255,0.06)'; c.fillRect(-200, -330, 30, 600); }
  else if (kind === 'lampShade') { c.beginPath(); c.moveTo(-200, -700); c.lineTo(160, -700); c.lineTo(260, -420); c.lineTo(-300, -420); c.closePath(); c.fill(); c.fillRect(-20, -420, 40, 900); }
  else if (kind === 'curtainEdge') { for (let i = 0; i < 3; i++) { c.beginPath(); c.moveTo(-200 + i * 90, -2000); c.quadraticCurveTo(-140 + i * 90 + Math.sin(t + i) * 20, -900, -200 + i * 90, 400); c.lineTo(-110 + i * 90, 400); c.quadraticCurveTo(-60 + i * 90, -900, -110 + i * 90, -2000); c.fill(); } }
  else if (kind === 'doorFrame') { c.fillRect(-200, -2000, 170, 2600); c.fillRect(-200, -1900, 1400, 140); }
  else if (kind === 'bottle') { c.beginPath(); c.roundRect(-90, -420, 180, 520, 40); c.fill(); c.fillRect(-35, -560, 70, 160); }
  else if (kind === 'typewriter') { c.beginPath(); c.roundRect(-300, -220, 560, 260, 40); c.fill(); for (let i = 0; i < 6; i++) { c.beginPath(); c.arc(-230 + i * 80, -60, 24, 0, TAU); c.fillStyle = 'rgba(255,255,255,0.1)'; c.fill(); } }
  else if (kind === 'plant') { for (let i = 0; i < 7; i++) { c.save(); c.rotate(-0.9 + i * 0.3 + Math.sin(t + i) * 0.03); c.beginPath(); c.ellipse(0, -300, 50, 300, 0, 0, TAU); c.fill(); c.restore(); } }
  else if (kind === 'banister') { c.fillRect(-300, -560, 1400, 60); for (let i = 0; i < 6; i++) c.fillRect(-260 + i * 170, -500, 50, 800); }
  else if (kind === 'crowdHeads') { for (let i = 0; i < 4; i++) { c.beginPath(); c.arc(-120 + i * 260, -120 + (i % 2) * 40, 170, 0, TAU); c.fill(); c.beginPath(); c.ellipse(-120 + i * 260, 200, 230, 220, 0, 0, TAU); c.fill(); } }
  c.restore();
}
