// Winter 1795 / Den Helder set pieces (additions only): ice field, frozen ships, deck and rail, frosted cannon, hoof socks,
// horse head and legs for close-ups, Dutch flag, parchment props. Used by episodes/fleet_captured_by_ep86.js.
import { INK, PAL, LINE, stroke, fillStroke, rng } from './style.js';
import { clamp, lerp, ease } from './kit.js';
import { mix } from './sets.js';

const W = 1080, H = 1920, TAU = Math.PI * 2;
const SNOW = '#f4fbff', ICEB = '#bfe0ee';

// ice field from horizon y to the bottom: gradient, cracks, twinkling glitter
export function iceGround(c, y, t = 0, o = {}) {
  const r = rng(o.seed || 4), g = c.createLinearGradient(0, y, 0, H); g.addColorStop(0, o.top || '#e9f6fb'); g.addColorStop(1, o.bot || '#a9d3e6');
  c.fillStyle = g; c.fillRect(-200, y, W + 400, H - y + 200);
  c.strokeStyle = INK; c.globalAlpha = 0.35; c.lineWidth = 3; c.lineCap = 'round';
  for (let i = 0; i < (o.cracks ?? 9); i++) { let x = r() * W, yy = y + 30 + r() * (H - y - 60); c.beginPath(); c.moveTo(x, yy); for (let j = 0; j < 4; j++) { x += (r() - 0.5) * 220; yy += 20 + r() * 50; c.lineTo(x, yy); } c.stroke(); }
  c.globalAlpha = 1;
  for (let i = 0; i < (o.glitter ?? 40); i++) { const x = r() * W, yy = y + 10 + r() * (H - y), tw = Math.max(0, Math.sin(t * 4 + i * 1.7)); if (tw < 0.2) continue; const s = 8 + 22 * tw * (0.4 + (yy - y) / (H - y));
    c.save(); c.translate(x, yy); c.fillStyle = '#fff'; c.beginPath(); c.moveTo(0, -s); c.lineTo(s * 0.18, -s * 0.18); c.lineTo(s, 0); c.lineTo(s * 0.18, s * 0.18); c.lineTo(0, s); c.lineTo(-s * 0.18, s * 0.18); c.lineTo(-s, 0); c.lineTo(-s * 0.18, -s * 0.18); c.closePath(); c.fill(); c.restore(); }
}

export function icicles(c, x0, x1, y, n = 10, seed = 3, len = 90, col = '#e6f5fb') {
  const r = rng(seed);
  for (let i = 0; i < n; i++) { const x = lerp(x0, x1, (i + r() * 0.6) / n), w = 10 + r() * 14, l = len * (0.4 + r() * 0.9);
    c.beginPath(); c.moveTo(x - w, y); c.lineTo(x + w, y); c.lineTo(x + w * 0.1, y + l); c.closePath(); fillStroke(c, 1, col, 3); }
}

// a frozen three-master seen from the side (facing right), hull locked in ice. L = hull length; x, y = waterline centre
export function iceShip(c, x, y, L, t = 0, o = {}) {
  const k = L / 800, f = o.flip ? -1 : 1, lw = Math.max(2, 6 * k);
  c.save(); c.translate(x, y); c.scale(f, 1);
  for (const [mx, mh] of [[-0.28, 0.85], [0.04, 1.0], [0.34, 0.75]]) {
    c.beginPath(); c.moveTo(mx * L, -L * 0.1); c.lineTo(mx * L, -L * mh); stroke(c, 1, lw * 2.2); stroke(c, 1, lw * 1.2, '#7a5a3a');
    for (const [yy, ww] of [[0.3, 0.2], [0.5, 0.15], [0.68, 0.1]]) { const Y = -L * yy * mh;
      c.beginPath(); c.roundRect(mx * L - ww * L, Y, ww * L * 2, L * 0.07 * mh, 6); fillStroke(c, 1, '#e9eef2', lw * 0.8);
      c.beginPath(); c.moveTo(mx * L - ww * L, Y); c.lineTo(mx * L + ww * L, Y); stroke(c, 1, lw * 2.4, SNOW);
      for (let q = -3; q <= 3; q++) { c.beginPath(); c.moveTo(mx * L + q * ww * L / 3.6, Y - 2); c.lineTo(mx * L + q * ww * L / 3.4, Y - 2 + 28 * k + (q % 2) * 12 * k); stroke(c, 1, Math.max(2, 5 * k), ICEB); } } }
  for (const [x1, y1, x2, y2] of [[-0.6, -0.12, -0.28, -0.8 * 0.85], [0.7, -0.14, 0.34, -0.75 * 0.75], [0.04, -0.9, 0.7, -0.14], [0.04, -0.9, -0.6, -0.12]]) { c.beginPath(); c.moveTo(x1 * L, y1 * L); c.lineTo(x2 * L, y2 * L); stroke(c, 1, Math.max(1.5, 3 * k), '#4a3a2a'); }
  c.beginPath(); c.moveTo(-0.52 * L, -L * 0.14); c.lineTo(0.5 * L, -L * 0.14); c.quadraticCurveTo(0.62 * L, -L * 0.1, 0.46 * L, L * 0.04); c.lineTo(-0.44 * L, L * 0.04); c.quadraticCurveTo(-0.5 * L, -L * 0.04, -0.52 * L, -L * 0.14); c.closePath(); fillStroke(c, 1, '#4b3526', lw);
  c.fillStyle = '#e8a33d'; c.fillRect(-0.5 * L, -L * 0.095, L * 1.0, L * 0.03);
  for (let i = 0; i < 9; i++) { c.fillStyle = '#1d1b24'; c.fillRect(-0.42 * L + i * 0.095 * L, -L * 0.062, L * 0.03, L * 0.024); }
  icicles(c, -0.5 * L, 0.5 * L, -L * 0.14, Math.round(14), 7, L * 0.09);
  c.beginPath(); c.moveTo(-0.62 * L, L * 0.06); for (let i = 0; i <= 8; i++) c.lineTo((-0.62 + i * 0.16) * L, L * (0.03 + (i % 2) * 0.03)); c.lineTo(0.7 * L, L * 0.16); c.lineTo(-0.62 * L, L * 0.16); c.closePath(); fillStroke(c, 1, SNOW, lw * 0.8);
  if (o.flag !== false) dutchFlag(c, 1, -0.5 * L, -L * 0.7, L * 0.12, t, true, true);
  c.restore();
}

// Dutch tricolour (red, white, blue, horizontal). stiff = frozen straight out
export function dutchFlag(c, u, x, y, w, t = 0, pole = true, stiff = false) {
  const hh = w * 0.62, N = 12, wv = k => stiff ? Math.sin(t * 1.5 - k * 3) * hh * 0.015 * k : Math.sin(t * 6 - k * 4) * hh * 0.09 * k;
  if (pole) { c.beginPath(); c.moveTo(x, y - 10); c.lineTo(x, y + w * 1.2); stroke(c, u, 10); stroke(c, u, 5, '#d9c9a8'); }
  for (let k = 0; k < N; k++) for (let b = 0; b < 3; b++) { c.fillStyle = ['#c8323a', '#f6f1e6', '#26357a'][b]; c.fillRect(x + k * w / N, y + wv(k / N) + b * hh / 3, w / N + 1, hh / 3 + 1); }
  c.beginPath(); c.moveTo(x, y); for (let k = 0; k <= N; k++) c.lineTo(x + k * w / N, y + wv(k / N)); for (let k = N; k >= 0; k--) c.lineTo(x + k * w / N, y + hh + wv(k / N)); c.closePath(); stroke(c, u, 4);
}

// wooden deck floor in perspective from y0 down; snow drifts in the corners
export function deck(c, y0, vx = 540, o = {}) {
  c.fillStyle = o.col || '#7a5a3e'; c.fillRect(-100, y0, W + 200, H - y0 + 100);
  c.strokeStyle = 'rgba(31,35,64,0.5)'; c.lineWidth = 4;
  for (let i = -10; i <= 20; i++) { c.beginPath(); c.moveTo(vx + (i - 5) * 22, y0); c.lineTo(vx + (i - 5) * 150, H + 50); c.stroke(); }
  for (let i = 1; i < 6; i++) { const yy = y0 + (H - y0) * (i / 6) ** 1.6; c.beginPath(); c.moveTo(-100, yy); c.lineTo(W + 100, yy); c.stroke(); }
  c.fillStyle = SNOW; for (const [sx, sy, sw] of o.drifts || [[80, y0 + 90, 260], [980, y0 + 260, 330]]) { c.beginPath(); c.ellipse(sx, sy, sw, sw * 0.16, 0, 0, TAU); fillStroke(c, 1, SNOW, 4); }
}

// bulwark rail (a plank wall with posts and icicles) between y and the bottom; used as an opaque foreground
export function rail(c, y, o = {}) {
  c.beginPath(); c.rect(-50, y, W + 100, H - y + 50); fillStroke(c, 1, o.col || '#5b4130', 6);
  c.beginPath(); c.roundRect(-50, y - 30, W + 100, 56, 14); fillStroke(c, 1, '#7a5a3e', 6);
  c.beginPath(); c.roundRect(-50, y - 36, W + 100, 22, 10); fillStroke(c, 1, SNOW, 4);
  for (let x = 60; x < W + 60; x += 250) { c.beginPath(); c.roundRect(x - 22, y - 120, 44, 100, 10); fillStroke(c, 1, '#4a3526', 5); c.beginPath(); c.roundRect(x - 26, y - 130, 52, 24, 10); fillStroke(c, 1, SNOW, 4); }
  for (let x = 120; x < W; x += 180) { c.beginPath(); c.moveTo(x, y + 60); c.lineTo(x, H); stroke(c, 1, 3, 'rgba(31,35,64,0.4)'); }
  icicles(c, 0, W, y + 24, 12, o.seed || 5, 110);
}

// ice-furred cannon (the pnw cannon plus frost); plug = icicle plug in the muzzle
export function frostFur(c, x, y, w, h, seed = 2, n = 14) {
  const r = rng(seed); c.fillStyle = SNOW;
  for (let i = 0; i < n; i++) { c.beginPath(); c.ellipse(x + r() * w, y + (r() - 0.5) * h * 0.4, 10 + r() * 22, 8 + r() * 14, 0, 0, TAU); c.fill(); }
}
export function frostCannon(c, x, y, s = 1, o = {}) {
  c.save(); c.translate(x, y); c.scale(s, s); c.rotate(o.rot ?? -0.06);
  c.beginPath(); c.moveTo(-80, 90); c.lineTo(-40, 80); c.lineTo(140, 90); c.lineTo(120, 130); c.lineTo(-90, 130); c.closePath(); fillStroke(c, 1 / s, '#6e4a2c', 5);
  for (const wx of [-30, 90]) { c.beginPath(); c.arc(wx, 130, 44, 0, TAU); fillStroke(c, 1 / s, '#7a5534', 5); c.beginPath(); c.arc(wx, 130, 10, 0, TAU); fillStroke(c, 1 / s, '#3a2a1e', 3); }
  c.beginPath(); c.moveTo(-170, -34); c.quadraticCurveTo(-190, 0, -170, 34); c.lineTo(250, 46); c.lineTo(250, -46); c.closePath(); fillStroke(c, 1 / s, '#3b3e47', 6);
  c.beginPath(); c.roundRect(236, -58, 36, 116, 10); fillStroke(c, 1 / s, '#4a4e59', 5);
  c.beginPath(); c.ellipse(272, 0, 20, 40, 0, 0, TAU); fillStroke(c, 1 / s, '#15161c', 4);
  c.beginPath(); c.moveTo(-20, -44); c.quadraticCurveTo(-5, -80, 20, -44); fillStroke(c, 1 / s, '#4a4e59', 4);
  c.beginPath(); c.moveTo(-10, -52); c.lineTo(14, -60); c.lineTo(10, -90); c.lineTo(-12, -86); c.closePath(); fillStroke(c, 1 / s, '#9a7a52', 3);
  frostFur(c, -150, -40, 380, 90, o.seed || 2, 16);
  c.beginPath(); c.moveTo(-170, -34); c.quadraticCurveTo(0, -80, 250, -46); stroke(c, 1 / s, 22, SNOW); c.restore();
  if (o.icicles !== false) { c.save(); c.translate(x, y); c.scale(s, s); icicles(c, -150, 240, 40, 7, 9, 70); c.restore(); }
  if (o.plug) { c.save(); c.translate(x, y); c.scale(s, s); c.beginPath(); c.moveTo(262, -22); c.lineTo(340, 0); c.lineTo(262, 22); c.closePath(); fillStroke(c, 1 / s, '#dff3fb', 4); c.restore(); }
}

export function mug(c, x, y, s = 1, rot = 0) {
  c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s);
  c.beginPath(); c.roundRect(-34, -44, 68, 80, 10); fillStroke(c, 1 / s, '#c9a24a', 5);
  c.beginPath(); c.arc(40, -4, 22, -1.3, 1.3); stroke(c, 1 / s, 9, '#c9a24a'); c.beginPath(); c.ellipse(0, -44, 34, 8, 0, 0, TAU); fillStroke(c, 1 / s, '#6b3a22', 4); c.restore();
}
export function teaCup(c, x, y, s = 1, t = 0) {
  c.save(); c.translate(x, y); c.scale(s, s);
  c.beginPath(); c.ellipse(0, 12, 54, 10, 0, 0, TAU); fillStroke(c, 1 / s, '#f4efe4', 4);
  c.beginPath(); c.moveTo(-34, -30); c.lineTo(34, -30); c.quadraticCurveTo(30, 14, 0, 14); c.quadraticCurveTo(-30, 14, -34, -30); fillStroke(c, 1 / s, '#f4efe4', 4);
  c.beginPath(); c.arc(38, -12, 14, -1.2, 1.2); stroke(c, 1 / s, 6);
  for (let i = 0; i < 3; i++) { const p = (t * 0.8 + i / 3) % 1; c.beginPath(); c.moveTo(-10 + i * 10, -40 - p * 50); c.quadraticCurveTo(-18 + i * 10, -55 - p * 50, -8 + i * 10, -66 - p * 50); stroke(c, 1 / s, 5, `rgba(255,255,255,${0.8 - p * 0.8})`); }
  c.restore();
}

// cloth sock drawn as a grey-white wrap around a lower leg between (x, y0) and (x, y1)
export function sock(c, x, y0, y1, wdt, prog = 1, col = '#e8dfc8') {
  const yy = lerp(y1, y0, ease.out(clamp(prog))); c.save(); c.beginPath(); c.roundRect(x - wdt / 2, yy, wdt, y1 - yy, 12); fillStroke(c, 1, col, 5);
  c.beginPath(); c.rect(x - wdt / 2, yy, wdt, y1 - yy); c.clip(); c.strokeStyle = 'rgba(31,35,64,0.4)'; c.lineWidth = 4;
  for (let q = yy + 14; q < y1; q += 26) { c.beginPath(); c.moveTo(x - wdt / 2, q); c.lineTo(x + wdt / 2, q - 16); c.stroke(); } c.restore();
}

// big horse head in profile facing right with a droopy "unimpressed" eye. o: lid 0..1, look (px down), snort 0..1 (steam), t
export function horseHead(c, x, y, s = 1, o = {}) {
  const col = o.col || '#9a6a3c', dk = '#5e3b20';
  c.save(); c.translate(x, y); c.rotate(o.rot || 0); c.scale(s, s);
  c.beginPath(); c.moveTo(-150, -230); c.quadraticCurveTo(-210, -40, -100, 110); c.quadraticCurveTo(-60, 150, 20, 120); c.lineTo(70, 20); c.lineTo(-90, -250); c.closePath(); c.fillStyle = dk; c.fill();   // mane
  c.beginPath(); c.moveTo(-120, -260); c.bezierCurveTo(60, -300, 150, -170, 240, 40); c.bezierCurveTo(300, 160, 320, 230, 270, 270); c.bezierCurveTo(200, 300, 90, 250, 20, 160); c.bezierCurveTo(-60, 60, -130, -60, -120, -260); c.closePath(); fillStroke(c, 1 / s, col, 8);
  c.beginPath(); c.ellipse(262, 230, 78, 62, -0.3, 0, TAU); fillStroke(c, 1 / s, '#c7936a', 6);
  c.beginPath(); c.ellipse(292, 214, 11, 18, -0.3, 0, TAU); c.fillStyle = INK; c.fill();
  c.beginPath(); c.moveTo(-10, -280); c.lineTo(10, -400); c.lineTo(80, -270); c.closePath(); fillStroke(c, 1 / s, col, 7);
  const ex = 120, ey = -30, lid = o.lid ?? 0.5;
  c.beginPath(); c.ellipse(ex, ey, 52, 40, 0.2, 0, TAU); c.fillStyle = '#fffaf0'; c.fill(); c.save(); c.clip();
  c.beginPath(); c.arc(ex + 14, ey + 6 + (o.look || 0), 24, 0, TAU); c.fillStyle = INK; c.fill(); c.beginPath(); c.arc(ex + 22, ey - 2 + (o.look || 0), 7, 0, TAU); c.fillStyle = '#fff'; c.fill();
  c.fillStyle = col; c.fillRect(ex - 70, ey - 50, 140, 20 + 80 * lid); c.restore();
  c.beginPath(); c.ellipse(ex, ey, 52, 40, 0.2, 0, TAU); stroke(c, 1 / s, 6); c.beginPath(); c.moveTo(ex - 56, ey - 40 + 80 * lid); c.lineTo(ex + 58, ey - 30 + 80 * lid); stroke(c, 1 / s, 8);
  c.beginPath(); c.moveTo(ex - 46, ey - 74 + 12 * (1 - lid)); c.quadraticCurveTo(ex + 6, ey - 94, ex + 60, ey - 62); stroke(c, 1 / s, 9, dk);
  c.restore();
  if (o.snort) for (let i = 0; i < 4; i++) { const p = clamp(o.snort * 1.4 - i * 0.18); if (p <= 0) continue; c.beginPath(); c.arc(x + (292 + p * 160) * s, y + (214 + p * 60 - i * 8) * s, (20 + p * 50) * s, 0, TAU); c.fillStyle = `rgba(255,255,255,${0.8 * (1 - p)})`; c.fill(); }
}

// a stylised thick leg for ice-level close-ups: from hip (x, y0) to a foot at (fx, fy); sock covers the lower part
export function horseLeg(c, x0, y0, fx, fy, o = {}) {
  const col = o.col || '#9a6a3c', wd = o.w || 70, kx = (x0 + fx) / 2 + (o.bend ?? 40), ky = (y0 + fy) / 2 - 10;
  c.beginPath(); c.moveTo(x0, y0); c.lineTo(kx, ky); c.lineTo(fx, fy - (o.hoof || 50)); c.lineCap = 'round'; c.lineJoin = 'round'; c.lineWidth = wd + 10; c.strokeStyle = INK; c.stroke(); c.lineWidth = wd; c.strokeStyle = col; c.stroke();
  if (o.sock !== false) { c.beginPath(); c.moveTo(kx * 0.3 + fx * 0.7, ky * 0.3 + (fy - 50) * 0.7); c.lineTo(fx, fy - 50); c.lineWidth = wd + 22; c.strokeStyle = INK; c.stroke(); c.lineWidth = wd + 12; c.strokeStyle = '#e8dfc8'; c.stroke(); }
  c.beginPath(); c.ellipse(fx + 6, fy - 20, wd * 0.62, 30, 0, 0, TAU); fillStroke(c, 1, '#e8dfc8', 5);
}

// gloved hand (mitten + cuff), pointing right by default. rot in radians
export function glove(c, x, y, s = 1, rot = 0, col = '#c9b48a') {
  c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s);
  c.beginPath(); c.roundRect(-110, -34, 90, 68, 12); fillStroke(c, 1 / s, '#2c3d6b', 5);
  c.beginPath(); c.roundRect(-30, -42, 120, 84, 30); fillStroke(c, 1 / s, col, 5); c.beginPath(); c.ellipse(30, -50, 36, 22, -0.5, 0, TAU); fillStroke(c, 1 / s, col, 5); c.restore();
}

// a stiff parchment sheet with centred text lines; for orders and the historian
export function paper(c, x, y, w, h, lines = [], o = {}) {
  c.save(); c.translate(x, y); c.rotate(o.rot || 0);
  c.beginPath(); c.roundRect(-w / 2, -h / 2, w, h, 10); fillStroke(c, 1, o.col || '#f1e6c8', 6);
  c.fillStyle = INK; c.textAlign = 'center'; c.textBaseline = 'middle';
  lines.forEach((l, i) => { c.font = `900 ${o.fs || 64}px "Inter", sans-serif`; let fs = o.fs || 64; const tw = c.measureText(l).width; if (tw > w - 60) { fs *= (w - 60) / tw; c.font = `900 ${fs}px "Inter", sans-serif`; } c.fillText(l, 0, -h / 2 + h * (i + 1) / (lines.length + 1)); });
  c.restore();
}

export function gull(c, x, y, s = 1, t = 0, flip = 1) {
  c.save(); c.translate(x, y); c.scale(s * flip, s);
  c.beginPath(); c.ellipse(0, 0, 40, 22, 0, 0, TAU); fillStroke(c, 1 / s, '#f4f4f0', 4);
  c.beginPath(); c.arc(38, -16, 15, 0, TAU); fillStroke(c, 1 / s, '#f4f4f0', 4); c.beginPath(); c.moveTo(50, -18); c.lineTo(72, -12); c.lineTo(50, -10); c.closePath(); fillStroke(c, 1 / s, '#e8a33d', 3);
  c.beginPath(); c.arc(42, -20, 3.5, 0, TAU); c.fillStyle = INK; c.fill();
  const fl = Math.sin(t * 10) * 18; c.beginPath(); c.moveTo(-10, -4); c.lineTo(-30, -40 - fl); c.lineTo(8, -8); c.closePath(); fillStroke(c, 1 / s, '#dedfe2', 4);
  c.restore();
}

// snow-and-ice spray under hooves: k 0..1 loops
export function spray(c, x, y, t, o = {}) {
  const r = rng(o.seed || 8); c.fillStyle = 'rgba(255,255,255,0.92)';
  for (let i = 0; i < (o.n || 18); i++) { const ph = (t * (o.speed || 1.6) + r()) % 1, a = -Math.PI / 2 + (r() - 0.5) * 2.4 + (o.dir || 0), v = 180 + r() * 380 * (o.s || 1), px = x + Math.cos(a) * v * ph, py = y + Math.sin(a) * v * ph + 900 * ph * ph, sz = (6 + r() * 12) * (1 - ph * 0.5) * (o.s || 1);
    c.beginPath(); c.arc(px, py, sz, 0, TAU); c.fill(); }
}

export function breath(c, x, y, t, s = 1, dir = 1) {
  for (let i = 0; i < 4; i++) { const p = (t * 0.7 + i / 4) % 1; c.beginPath(); c.arc(x + dir * p * 120 * s, y - p * 60 * s, (14 + p * 40) * s, 0, TAU); c.fillStyle = `rgba(255,255,255,${0.75 * (1 - p)})`; c.fill(); }
}
