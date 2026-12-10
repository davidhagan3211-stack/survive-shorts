// The Pastry War (1838) additions: a French bakery, pastry props, 1830s Mexican / French costumes helpers, a horse and carriage,
// the palace, Veracruz shore, the fortress, a field tent, the leg and its funeral. Additions only: nothing in the other engine files changes.
import { INK, PAL, LINE, stroke, fillStroke, rng } from './style.js';
import { person } from './character.js';
import { cached } from './sets.js';
import { clamp, lerp, ease, seg } from './kit.js';

const rr = (c, x, y, w, h, r) => { c.beginPath(); c.roundRect(x, y, w, h, r); };
const FRB = '#26357a', FRW = '#fbf8f0', FRR = '#c8323a';

// ---------------------------------------------------------------- person() plus a chef's toque, a clerk's eyeshade and a big curled moustache
function curls(c, u, r, k, col) {
  const cx = k * r * 0.42 + (1 - 0.32 * k) * k * r * 0.3, sx = 1 - 0.32 * k;
  for (const s of [-1, 1]) { if (k > 0.8 && s < 0) continue;
    c.save(); c.translate(cx, r * 0.52); c.scale(s * sx, 1); c.beginPath(); c.moveTo(0, 0); c.quadraticCurveTo(r * 0.55, r * 0.2, r * 0.98, -r * 0.02);
    c.quadraticCurveTo(r * 1.3, -r * 0.2, r * 1.22, -r * 0.5); c.quadraticCurveTo(r * 1.1, -r * 0.7, r * 0.95, -r * 0.55);
    c.lineCap = 'round'; c.lineWidth = r * 0.3 + LINE.main * 2 * u; c.strokeStyle = INK; c.stroke(); c.lineWidth = r * 0.3; c.strokeStyle = col; c.stroke(); c.restore(); }
}
export function toque(c, u, r) {
  c.beginPath(); c.moveTo(-r * 0.74, -r * 0.7); c.lineTo(-r * 0.82, -r * 1.85); c.bezierCurveTo(-r * 1.5, -r * 2.2, -r * 0.7, -r * 3.0, 0, -r * 2.7);
  c.bezierCurveTo(r * 0.7, -r * 3.0, r * 1.5, -r * 2.2, r * 0.82, -r * 1.85); c.lineTo(r * 0.74, -r * 0.7); c.closePath(); fillStroke(c, u, '#fffaf0');
  for (let i = -2; i <= 2; i++) { c.beginPath(); c.moveTo(i * r * 0.3, -r * 0.78); c.lineTo(i * r * 0.36, -r * 2.0); stroke(c, u, LINE.inner * 0.7, 'rgba(31,35,64,0.25)'); }
  rr(c, -r * 0.78, -r * 1.0, r * 1.56, r * 0.32, r * 0.08); fillStroke(c, u, '#efe6d0', LINE.inner);
}
export function eyeshade(c, u, r) {
  c.beginPath(); c.moveTo(-r * 1.0, -r * 0.5); c.quadraticCurveTo(0, -r * 1.3, r * 1.0, -r * 0.5); c.quadraticCurveTo(0, -r * 0.62, -r * 1.0, -r * 0.5); c.closePath(); fillStroke(c, u, '#3f8a5a', LINE.inner);
  c.beginPath(); c.moveTo(-r * 0.95, -r * 0.55); c.quadraticCurveTo(0, -r * 1.05, r * 0.95, -r * 0.55); stroke(c, u, LINE.inner * 1.4, '#2b5f3c');
}
export function P(c, u, p) {
  const own = p.hat === 'toque' || p.hat === 'eyeshade';
  if (!own && !p.curl) return person(c, u, p);
  person(c, u, { ...p, hat: own ? null : p.hat, moustache: p.curl ? null : p.moustache });
  const h = p.h * u, r = h * 0.21 * (p.hr || 1), k = clamp(p.turn || 0), pose = p.pose || {};
  c.save(); c.translate(p.x, p.y); c.scale(p.flip ? -1 : 1, 1); c.rotate(pose.lean || 0); c.translate(0, -h * 0.5 - r * 0.92); c.rotate(pose.tilt || 0); if (p.hy) c.scale(1, p.hy);
  if (p.curl && !p.back) curls(c, u, r, k, p.curl);
  if (p.hat === 'toque') toque(c, u, r); else if (p.hat === 'eyeshade') eyeshade(c, u, r);
  c.restore();
}
// Santa Anna after 1838: one leg ends at the knee in a bandage (the lower right leg is clipped away), crutch under the arm.
export function oneLeg(c, u, p, crutch = true) {
  const h = p.h * u, tw = h * 0.3 * (p.bw || 1) * (1 - 0.28 * clamp(p.turn || 0)), f = p.flip ? -1 : 1, lx = p.x + f * tw * 0.2 * (1 - 0.6 * clamp(p.turn || 0)), kneeY = p.y - h * 0.125 + (p.drop || 0);
  c.save(); c.beginPath(); c.rect(-5000, -5000, 10000, 10000); c.rect(lx - h * 0.1, kneeY, h * 0.2, h * 0.4); c.clip('evenodd');
  person(c, u, { ...p, pose: { ...p.pose, legL: [0.06, 0], legR: [-0.06, 0] } }); c.restore();
  rr(c, lx - h * 0.045, kneeY - h * 0.02, h * 0.09, h * 0.045, h * 0.01); fillStroke(c, u, '#f6f1e6', LINE.inner);
  if (crutch) { const ax = p.x + f * h * 0.1, ay = p.y - h * 0.47; c.beginPath(); c.moveTo(ax - f * h * 0.07, ay); c.lineTo(ax + f * h * 0.04, p.y + (p.drop || 0)); stroke(c, u, h * 0.025 + 6); stroke(c, u, h * 0.025, '#b98a52');
    c.beginPath(); c.moveTo(ax - f * h * 0.14, ay - h * 0.005); c.lineTo(ax + f * h * 0.01, ay - h * 0.005); stroke(c, u, h * 0.03 + 6); stroke(c, u, h * 0.03, '#b98a52'); }
}

// ---------------------------------------------------------------- flags and pastries
export function tricolour(c, u, x, y, w, t = 0, pole = true) {
  const hh = w * 0.62, N = 14, wv = k => Math.sin(t * 6 - k * 4) * hh * 0.09 * k;
  if (pole) { c.beginPath(); c.moveTo(x, y - 10); c.lineTo(x, y + w * 2); stroke(c, u, 12); stroke(c, u, 6, '#d9c9a8'); }
  for (let k = 0; k < N; k++) { c.fillStyle = [FRB, FRW, FRR][Math.floor(k * 3 / N)]; c.fillRect(x + k * w / N, y + wv(k / N), w / N + 1, hh); }
  c.beginPath(); c.moveTo(x, y); for (let k = 0; k <= N; k++) c.lineTo(x + k * w / N, y + wv(k / N)); for (let k = N; k >= 0; k--) c.lineTo(x + k * w / N, y + hh + wv(k / N)); c.closePath(); stroke(c, u, 5);
}
export function eclair(c, u, x, y, s = 1, rot = 0) {
  c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s);
  rr(c, -95, -28, 190, 56, 28); fillStroke(c, u, '#e3a85c', 5);
  rr(c, -90, -30, 180, 32, 16); fillStroke(c, u, '#5a3320', 4); rr(c, -70, -24, 90, 8, 4); c.fillStyle = 'rgba(255,255,255,0.35)'; c.fill();
  for (const sx of [-95, 95]) { c.beginPath(); c.arc(sx, 4, 9, 0, 7); fillStroke(c, u, '#fff6e0', 3); }
  c.restore();
}
export function cakeItem(c, u, x, y, s, kind) {            // sits on y; kinds: 0 layer cake, 1 eclair, 2 baguette, 3 tart, 4 croissant
  c.save(); c.translate(x, y); c.scale(s, s);
  if (kind === 0) { rr(c, -60, -34, 120, 34, 8); fillStroke(c, u, '#7a4a2e', 4); rr(c, -56, -72, 112, 40, 8); fillStroke(c, u, '#fff0d8', 4); rr(c, -52, -104, 104, 34, 8); fillStroke(c, u, '#ef9aa8', 4);
    c.beginPath(); c.arc(0, -114, 11, 0, 7); fillStroke(c, u, FRR, 3); }
  else if (kind === 1) eclair(c, u, 0, -28, 0.8, 0);
  else if (kind === 2) { c.rotate(-0.15); rr(c, -10, -180, 54, 190, 27); fillStroke(c, u, '#d79a4a', 5); for (let i = 0; i < 4; i++) { c.beginPath(); c.moveTo(-4, -150 + i * 38); c.lineTo(36, -132 + i * 38); stroke(c, u, 4, '#9a6428'); } }
  else if (kind === 3) { c.beginPath(); c.moveTo(-70, -10); c.lineTo(-58, -56); c.lineTo(58, -56); c.lineTo(70, -10); c.closePath(); fillStroke(c, u, '#d9a35a', 5); c.beginPath(); c.ellipse(0, -56, 58, 14, 0, 0, 7); fillStroke(c, u, '#e8403c', 4);
    for (const dx of [-30, 0, 30]) { c.beginPath(); c.arc(dx, -62, 9, 0, 7); fillStroke(c, u, '#fff0d8', 3); } }
  else { c.beginPath(); c.moveTo(-70, -8); c.bezierCurveTo(-60, -90, 60, -90, 70, -8); c.bezierCurveTo(40, -50, -40, -50, -70, -8); c.closePath(); fillStroke(c, u, '#e0a050', 5); for (const dx of [-30, 0, 30]) { c.beginPath(); c.moveTo(dx, -66); c.lineTo(dx, -32); stroke(c, u, 3, '#9a6428'); } }
  c.restore();
}
const EC = [[-130, -24, -0.1], [0, -24, 0.05], [130, -24, 0.1], [-65, -74, -0.05], [65, -74, 0.08], [0, -124, 0]];
export function eclairTray(c, u, x, y, s = 1, tilt = 0, skip = -1) {   // x, y = centre of the platter's top; a pyramid of eclairs
  c.save(); c.translate(x, y); c.rotate(tilt); c.scale(s, s);
  c.beginPath(); c.ellipse(0, 18, 230, 30, 0, 0, 7); fillStroke(c, u, '#c9d0d8', 6); c.beginPath(); c.ellipse(0, 8, 205, 20, 0, 0, 7); fillStroke(c, u, '#e8edf2', 4);
  EC.forEach(([ex, ey, er], i) => { if (i !== skip) eclair(c, u, ex, ey + 4, 0.85, er); });
  c.restore();
}
export function crumbs(c, x, y, t, n = 8, seed = 3) { const r = rng(seed); for (let i = 0; i < n; i++) { const k = (t * 1.3 + r()) % 1; c.beginPath(); c.arc(x + (r() - 0.5) * 160, y + k * 260, 5 + r() * 6, 0, 7); fillStroke(c, u1, '#e3a85c', 3); } }
const u1 = 1;

// ---------------------------------------------------------------- the bakery (cached back wall) and its live shelves
export function bakery(key = 'bakery') { return cached(key, 1080, 1920, c => {
  c.fillStyle = '#f2d9b8'; c.fillRect(0, 0, 1080, 1920); for (let x = 0; x < 1080; x += 90) { c.fillStyle = 'rgba(239,91,76,0.10)'; c.fillRect(x, 330, 45, 1000); }
  for (let i = 0; i < 12; i++) { c.beginPath(); c.moveTo(i * 90, 0); c.lineTo(i * 90 + 90, 0); c.lineTo(i * 90 + 90, 200); c.arc(i * 90 + 45, 200, 45, 0, Math.PI); c.closePath(); fillStroke(c, 1, i % 2 ? FRW : PAL.coral, 5); }
  c.save(); c.translate(540, 300); rr(c, -330, -58, 660, 116, 20); fillStroke(c, 1, '#7a4a2e'); rr(c, -312, -44, 624, 88, 12); fillStroke(c, 1, '#e8b83a', 4);
  c.font = '900 64px "Inter", sans-serif'; c.fillStyle = INK; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText('PÂTISSERIE', 0, 4); c.restore();
  for (const y of [660, 930, 1200]) { rr(c, 40, y, 1000, 30, 6); fillStroke(c, 1, '#8a5a34'); for (const x of [120, 540, 960]) { c.beginPath(); c.moveTo(x, y + 30); c.lineTo(x - 30, y + 90); c.lineTo(x, y + 90); c.closePath(); fillStroke(c, 1, '#6e4a2c', 4); } }
  c.fillStyle = '#d9c3a0'; c.fillRect(0, 1360, 1080, 560); for (let y = 1360, j = 0; y < 1920; y += 70, j++) for (let x = (j % 2) * 70 - 70; x < 1080; x += 140) { c.fillStyle = '#b9a07c'; c.fillRect(x, y, 70, 70); }
  c.beginPath(); c.moveTo(0, 1360); c.lineTo(1080, 1360); stroke(c, 1, 8);
  rr(c, 600, 1230, 520, 90, 10); fillStroke(c, 1, '#7a4a2e'); rr(c, 610, 1320, 500, 170, 6); fillStroke(c, 1, '#8a5a34'); for (let i = 0; i < 4; i++) { c.beginPath(); c.moveTo(610 + i * 125, 1320); c.lineTo(610 + i * 125, 1490); stroke(c, 1, 4, 'rgba(31,35,64,0.35)'); } }); }
const SH = [[660, 0], [930, 1], [1200, 2]];
export function shelfCakes(c, u, stock = 1, cut = 1e9) {                         // live cakes on the three shelves; stock 1 full .. 0 bare
  let i = 0; for (const [y] of SH) for (let k = 0; k < 8; k++, i++) { if ((i * 0.618) % 1 > stock || 110 + k * 120 > cut) continue; cakeItem(c, u, 110 + k * 120, y, 0.78, (i + k) % 5); }
}
export function basket(c, u, x, y, s = 1) { c.save(); c.translate(x, y); c.scale(s, s); for (let i = 0; i < 3; i++) cakeItem(c, u, -90 + i * 90, -150 + (i % 2) * 24, 1.1, 2);
  rr(c, -190, -150, 380, 150, 24); fillStroke(c, u, '#c98f4a'); for (let i = 0; i < 6; i++) { c.beginPath(); c.moveTo(-170 + i * 68, -148); c.lineTo(-150 + i * 68, -4); stroke(c, u, 4, 'rgba(31,35,64,0.3)'); } c.restore(); }
export function cakeStand(c, u, x, y, s = 1, n = 3) { c.save(); c.translate(x, y); c.scale(s, s); c.beginPath(); c.moveTo(0, 0); c.lineTo(0, -330); stroke(c, u, 14); stroke(c, u, 8, '#d9c9a8');
  for (let i = 0; i < n; i++) { const yy = -90 - i * 110, w = 230 - i * 45; c.beginPath(); c.ellipse(0, yy, w, 24, 0, 0, 7); fillStroke(c, u, '#e8edf2', 5); cakeItem(c, u, -w * 0.4, yy - 8, 0.62, i * 2); cakeItem(c, u, w * 0.4, yy - 8, 0.62, i * 2 + 1); }
  c.restore(); }
export function flour(c, x, y, k, seed = 4, size = 120) { if (k <= 0 || k >= 1) return; const r = rng(seed); c.save(); c.globalAlpha = (1 - k) * 0.9; c.fillStyle = '#fffaf0'; for (let i = 0; i < 12; i++) { const a = r() * 6.28, d = k * size * (0.4 + r()); c.beginPath(); c.arc(x + Math.cos(a) * d, y + Math.sin(a) * d * 0.8, size * (0.2 + k * 0.3) * (0.6 + r() * 0.5), 0, 7); c.fill(); } c.restore(); }

// ---------------------------------------------------------------- money, forms, scale
export function pesoSack(c, u, x, y, s = 1, rot = 0) {   // x, y = bottom centre
  c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s);
  c.beginPath(); c.moveTo(-170, 0); c.bezierCurveTo(-260, -150, -150, -330, -60, -380); c.lineTo(60, -380); c.bezierCurveTo(150, -330, 260, -150, 170, 0); c.closePath(); fillStroke(c, u, '#c9a26b');
  c.beginPath(); c.moveTo(-70, -372); c.quadraticCurveTo(0, -330, 70, -372); stroke(c, u, 10, '#7a5a34'); c.beginPath(); c.moveTo(-70, -380); c.quadraticCurveTo(-110, -450, -30, -440); c.moveTo(70, -380); c.quadraticCurveTo(110, -450, 30, -440); stroke(c, u, 8);
  c.font = '900 190px "Inter", sans-serif'; c.fillStyle = '#6a4a22'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText('$', 0, -170);
  for (const [cx, cy] of [[-60, -395], [10, -410], [60, -392]]) { c.beginPath(); c.ellipse(cx, cy, 30, 12, 0.2, 0, 7); fillStroke(c, u, '#e8b83a', 3); }
  c.restore();
}
export function miniBakery(c, u, x, y, s = 1, rot = 0) {  // the doll-size shop; x, y = bottom centre
  c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s);
  rr(c, -90, -120, 180, 120, 6); fillStroke(c, u, '#f2d9b8', 5); for (let i = 0; i < 6; i++) { c.beginPath(); c.moveTo(-90 + i * 30, -120); c.lineTo(-90 + i * 30 + 30, -120); c.lineTo(-90 + i * 30 + 30, -150); c.lineTo(-90 + i * 30, -150); c.closePath(); fillStroke(c, u, i % 2 ? FRW : PAL.coral, 3); }
  rr(c, -20, -80, 40, 80, 4); fillStroke(c, u, '#7a4a2e', 3); rr(c, -76, -100, 38, 40, 4); fillStroke(c, u, '#9fd0e6', 3); rr(c, 38, -100, 38, 40, 4); fillStroke(c, u, '#9fd0e6', 3); c.restore();
}
export function claimForm(c, u, x, y, w = 300, rot = 0, flutter = 0) {
  c.save(); c.translate(x, y); c.rotate(rot); c.scale(1 + flutter * 0.05, 1 - flutter * 0.05); const h = w * 1.3;
  rr(c, -w / 2, -h / 2, w, h, 6); fillStroke(c, u, '#fbf3df', 5); for (let i = 0; i < 6; i++) { c.beginPath(); c.moveTo(-w * 0.38, -h * 0.3 + i * h * 0.11); c.lineTo(w * 0.38 - (i % 3) * w * 0.12, -h * 0.3 + i * h * 0.11); stroke(c, u, 5, '#6a6a7a'); }
  c.beginPath(); c.arc(w * 0.22, h * 0.36, w * 0.1, 0, 7); fillStroke(c, u, FRR, 4); c.restore();
}
export function seesaw(c, u, x, y, tilt) {   // fulcrum at x, y (top of the triangle); plank rotates by tilt (+ = right end down)
  c.beginPath(); c.moveTo(x - 90, y + 260); c.lineTo(x, y); c.lineTo(x + 90, y + 260); c.closePath(); fillStroke(c, u, '#8a5a34');
  c.save(); c.translate(x, y); c.rotate(tilt); rr(c, -420, -26, 840, 40, 10); fillStroke(c, u, '#c98f4a'); c.restore();
}

// ---------------------------------------------------------------- transport and animals
export function horse(c, u, x, y, s = 1, o = {}) {   // facing right; o.rear 0..1 rears up; o.ph gallop phase; o.rider(c, sx, sy) draws a rider at the saddle
  const col = o.col || '#9a6a3c', dk = '#5e3b20', rear = o.rear || 0, ph = (o.ph || 0) * Math.PI * 2;
  c.save(); c.translate(x, y); c.translate(-100 * s, 0); c.rotate(-rear * 0.8); c.translate(100 * s, 0);
  const leg = (hx, hy, a1, a2, shade) => { const L = 100 * s, kx = hx + Math.sin(a1) * L, ky = hy + Math.cos(a1) * L, fx = kx + Math.sin(a1 + a2) * L, fy = ky + Math.cos(a1 + a2) * L;
    c.beginPath(); c.moveTo(hx, hy); c.lineTo(kx, ky); c.lineTo(fx, fy); c.lineCap = 'round'; c.lineJoin = 'round'; c.lineWidth = 34 * s + LINE.main * 2 * u; c.strokeStyle = INK; c.stroke(); c.lineWidth = 34 * s; c.strokeStyle = shade; c.stroke();
    c.beginPath(); c.ellipse(fx + 6 * s, fy, 22 * s, 14 * s, 0, 0, 7); fillStroke(c, u, dk, LINE.inner); };
  const gl = (off, fr) => rear > 0.3 && fr ? [1.0 + off * 0.2, -1.5] : [0.55 * Math.sin(ph + off) * (o.ph ? 1 : 0), -0.5 * Math.max(0, Math.cos(ph + off)) * (o.ph ? 1 : 0)];
  let [a, b] = gl(Math.PI, false); leg(-95 * s, -205 * s, a, b, dk); [a, b] = gl(0.4, true); leg(95 * s, -205 * s, a, b, dk);
  c.beginPath(); c.moveTo(-148 * s, -250 * s); c.bezierCurveTo(-250 * s, -250 * s, -230 * s, -130 * s, -210 * s, -90 * s + Math.sin(ph) * 20 * s); c.lineWidth = 36 * s + LINE.main * 2 * u; c.strokeStyle = INK; c.stroke(); c.lineWidth = 36 * s; c.strokeStyle = '#3a2418'; c.stroke();
  c.beginPath(); c.ellipse(0, -230 * s, 160 * s, 78 * s, 0, 0, 7); fillStroke(c, u, col);
  c.beginPath(); c.moveTo(90 * s, -270 * s); c.quadraticCurveTo(150 * s, -340 * s, 190 * s, -400 * s); c.lineWidth = 92 * s + LINE.main * 2 * u; c.strokeStyle = INK; c.stroke(); c.lineWidth = 92 * s; c.strokeStyle = col; c.stroke();
  for (let i = 0; i < 6; i++) { c.beginPath(); c.moveTo((100 + i * 17) * s, (-330 - i * 12) * s); c.lineTo((70 + i * 15) * s, (-300 - i * 12) * s + 6 * s); stroke(c, u, 10 * s, '#3a2418'); }
  c.save(); c.translate(215 * s, -410 * s); c.rotate(0.7); c.beginPath(); c.ellipse(0, 0, 78 * s, 44 * s, 0, 0, 7); fillStroke(c, u, col); c.beginPath(); c.ellipse(52 * s, 10 * s, 28 * s, 30 * s, 0, 0, 7); fillStroke(c, u, '#c7936a', LINE.inner);
  c.beginPath(); c.arc(-8 * s, -12 * s, 9 * s, 0, 7); c.fillStyle = INK; c.fill(); c.beginPath(); c.moveTo(-40 * s, -30 * s); c.lineTo(-52 * s, -75 * s); c.lineTo(-14 * s, -40 * s); c.closePath(); fillStroke(c, u, col, LINE.inner); c.restore();
  rr(c, -70 * s, -310 * s, 120 * s, 40 * s, 10 * s); fillStroke(c, u, FRR, LINE.inner);
  [a, b] = gl(0, false); leg(-95 * s, -205 * s, a, b, col); [a, b] = gl(Math.PI + 0.4, true); leg(95 * s, -205 * s, a, b, col);
  if (o.rider) o.rider(c, -10 * s, -310 * s);
  c.restore();
}
export function carriage(c, u, x, y, t = 0) {   // a little black coach with yellow wheels; x, y = ground under the middle
  c.save(); c.translate(x, y);
  for (const wx of [-120, 120]) { c.save(); c.translate(wx, -70); c.rotate(-t * 9); c.beginPath(); c.arc(0, 0, 70, 0, 7); fillStroke(c, u, '#e8b83a'); for (let i = 0; i < 6; i++) { c.rotate(Math.PI / 3); c.beginPath(); c.moveTo(0, 0); c.lineTo(0, 66); stroke(c, u, 5); } c.beginPath(); c.arc(0, 0, 14, 0, 7); fillStroke(c, u, INK, 3); c.restore(); }
  c.save(); c.translate(0, Math.sin(t * 22) * 4); rr(c, -200, -330, 400, 230, 40); fillStroke(c, u, '#26357a'); rr(c, -160, -300, 130, 120, 14); fillStroke(c, u, '#9fd0e6', LINE.inner); rr(c, 20, -300, 130, 120, 14); fillStroke(c, u, '#9fd0e6', LINE.inner);
  c.beginPath(); c.moveTo(-230, -330); c.quadraticCurveTo(0, -400, 230, -330); c.lineTo(200, -310); c.lineTo(-200, -310); c.closePath(); fillStroke(c, u, '#1b1d2b'); c.restore(); c.restore();
}

// ---------------------------------------------------------------- the palace
export function palace(key = 'palace') { return cached(key, 1080, 1920, c => {
  c.fillStyle = '#2c3d6b'; c.fillRect(0, 0, 1080, 1920); for (let y = 120; y < 1300; y += 130) for (let x = (y / 130 % 2) * 65; x < 1080; x += 130) { c.beginPath(); c.moveTo(x, y - 24); c.lineTo(x + 14, y); c.lineTo(x, y + 24); c.lineTo(x - 14, y); c.closePath(); c.fillStyle = 'rgba(226,184,74,0.55)'; c.fill(); }
  for (const [x0, sd] of [[0, 1], [1080, -1]]) { c.beginPath(); c.moveTo(x0, 0); c.lineTo(x0 + sd * 240, 0); c.quadraticCurveTo(x0 + sd * 120, 650, x0 + sd * 180, 1320); c.lineTo(x0, 1320); c.closePath(); fillStroke(c, 1, '#8a1f2a'); for (let i = 1; i < 5; i++) { c.beginPath(); c.moveTo(x0 + sd * i * 40, 0); c.quadraticCurveTo(x0 + sd * (i * 40 - 30), 650, x0 + sd * (i * 30 + 20), 1320); stroke(c, 1, 3, 'rgba(31,35,64,0.35)'); } }
  c.fillStyle = '#e9dcbc'; c.fillRect(0, 1320, 1080, 600); for (let y = 1320, j = 0; y < 1920; y += 100, j++) for (let x = (j % 2) * 100 - 100; x < 1080; x += 200) { c.fillStyle = '#2a2530'; c.fillRect(x, y, 100, 100); }
  c.beginPath(); c.moveTo(0, 1320); c.lineTo(1080, 1320); stroke(c, 1, 8); }); }
export function throne(c, u, x, y, s = 1) {   // x, y = the floor under the seat
  c.save(); c.translate(x, y); c.scale(s, s);
  rr(c, -190, -40, 380, 40, 4); fillStroke(c, u, '#8a1f2a'); rr(c, -150, -80, 300, 40, 4); fillStroke(c, u, '#8a1f2a');
  rr(c, -110, -560, 220, 480, 40); fillStroke(c, u, '#e2b84a'); rr(c, -86, -530, 172, 300, 30); fillStroke(c, u, FRB, LINE.inner); rr(c, -130, -220, 260, 140, 16); fillStroke(c, u, '#e2b84a'); rr(c, -108, -250, 216, 50, 14); fillStroke(c, u, FRB, LINE.inner);
  c.beginPath(); c.arc(0, -580, 26, 0, 7); fillStroke(c, u, '#e2b84a'); c.restore();
}
export function gate(c, u, x, y, w, h, open = 0) {   // double palace doors; open 0..1 swings them toward the viewer's sides; x = centre, y = bottom
  rr(c, x - w / 2 - 30, y - h - 30, w + 60, h + 30, 20); fillStroke(c, u, '#c9bda4'); rr(c, x - w / 2, y - h, w, h, 10); fillStroke(c, u, '#3a2a1e');
  for (const sd of [-1, 1]) { c.save(); c.translate(x + sd * w / 2, y); c.scale(sd * -Math.cos(open * 1.3), 1); c.translate(0, 0); c.beginPath(); c.rect(0, -h, w / 2, h); fillStroke(c, u, '#7a4a2e'); c.beginPath(); c.rect(24, -h + 40, w / 2 - 48, h * 0.38); stroke(c, u, 4, '#c9a24a'); c.beginPath(); c.rect(24, -h * 0.5, w / 2 - 48, h * 0.42); stroke(c, u, 4, '#c9a24a'); c.beginPath(); c.arc(w / 2 - 30, -h * 0.45, 12, 0, 7); fillStroke(c, u, '#e2b84a', 3); c.restore(); }
}

// ---------------------------------------------------------------- Veracruz: sunset shore, smoke, the fortress, the field tent
export function sunsetSky(c, y0, y1) { const g = c.createLinearGradient(0, y0, 0, y1); g.addColorStop(0, '#6a4a7a'); g.addColorStop(0.45, '#ef8a5a'); g.addColorStop(1, '#f6cf7a'); c.fillStyle = g; c.fillRect(0, y0, 1080, y1 - y0); }
export function smokePuffs(c, x, y, t, n = 6, size = 90, col = 'rgba(70,64,80,0.7)') { const r = rng(17); c.fillStyle = col; for (let i = 0; i < n; i++) { const k = (t * 0.25 + r()) % 1; c.beginPath(); c.arc(x + (r() - 0.5) * size * 2 + k * 60, y - k * size * 3, size * (0.4 + k * 0.7), 0, 7); c.fill(); } }
export function dune(c, u, x0, x1, y, amp, col = '#e9c98b', seed = 2) { const r = rng(seed); c.beginPath(); c.moveTo(x0, 2400); c.lineTo(x0, y); const n = 8; for (let i = 1; i <= n; i++) c.quadraticCurveTo(x0 + (i - 0.5) * (x1 - x0) / n, y - amp * (0.3 + r()), x0 + i * (x1 - x0) / n, y); c.lineTo(x1, 2400); c.closePath(); fillStroke(c, u, col, LINE.inner); }
export function fortress(c, u, x, y, w, hit = 0, t = 0) {   // low stone sea-fort, x = centre, y = waterline; hit 0..1 knocks stones out of the wall
  c.save(); c.translate(x, y); const h = w * 0.34;
  rr(c, -w / 2, -h, w, h, 8); fillStroke(c, u, '#b9ae98', 6);
  for (let i = 0; i < 10; i++) { const bx = -w / 2 + i * w / 10 + w * 0.02; if (i === 4 && hit > 0.5) continue; rr(c, bx, -h - w * 0.05, w * 0.06, w * 0.06, 3); fillStroke(c, u, '#b9ae98', 4); }
  for (let j = 0; j < 4; j++) for (let i = 0; i < 9; i++) { c.beginPath(); c.moveTo(-w / 2 + i * w / 9 + (j % 2) * w * 0.05, -h * (0.15 + j * 0.22)); c.lineTo(-w / 2 + (i + 1) * w / 9 + (j % 2) * w * 0.05 - w * 0.03, -h * (0.15 + j * 0.22)); stroke(c, u, 2.5, 'rgba(31,35,64,0.25)'); }
  rr(c, -w * 0.08, -h * 0.7, w * 0.16, h * 0.7, w * 0.08); fillStroke(c, u, '#3a2a1e', 5); rr(c, w * 0.22, -h - w * 0.2, w * 0.14, w * 0.2, 6); fillStroke(c, u, '#b9ae98', 5);
  if (hit > 0) { c.beginPath(); c.ellipse(-w * 0.17, -h * 0.55, w * 0.07 * hit, w * 0.06 * hit, 0, 0, 7); fillStroke(c, u, '#3a2a1e', 4); }
  tricolourMx(c, u, w * 0.29, -h - w * 0.2, w * 0.2, t); c.restore();
}
function tricolourMx(c, u, x, y, w, t) { c.beginPath(); c.moveTo(x, y); c.lineTo(x, y - w * 1.2); stroke(c, u, 8); const hh = w * 0.6, N = 10; for (let k = 0; k < N; k++) { c.fillStyle = ['#2f6b4a', '#fbf8f0', '#c8323a'][Math.floor(k * 3 / N)]; c.fillRect(x + k * w / N, y - w * 1.2 + Math.sin(t * 6 - k) * 5, w / N + 1, hh); } }   // the Mexican colours: green, white, red
export function fieldTent(key = 'tent') { return cached(key, 1080, 1920, c => {
  c.fillStyle = '#e9dcbc'; c.fillRect(0, 0, 1080, 1920); for (let x = 0; x < 1080; x += 120) { c.fillStyle = 'rgba(181,86,46,0.16)'; c.fillRect(x, 0, 60, 1500); }
  c.beginPath(); c.moveTo(0, 0); c.lineTo(540, 160); c.lineTo(1080, 0); c.lineTo(1080, 420); c.lineTo(540, 560); c.lineTo(0, 420); c.closePath(); fillStroke(c, 1, '#d9c9a0', 6);
  c.fillStyle = '#9a7a52'; c.fillRect(0, 1480, 1080, 440); c.beginPath(); c.moveTo(0, 1480); c.lineTo(1080, 1480); stroke(c, 1, 8);
  c.beginPath(); c.rect(534, 120, 12, 360); fillStroke(c, 1, '#7a4a2e', 4);
  c.beginPath(); c.moveTo(900, 0); c.lineTo(900, 250); stroke(c, 1, 5); rr(c, 870, 250, 60, 90, 12); fillStroke(c, 1, '#e8b83a', 5); }); }
export function street(key = 'street') { return cached(key, 1080, 1920, c => {
  sunsetSky(c, 0, 900); const r = rng(8);
  for (let i = 0, x = -40; x < 1100; i++) { const w = 150 + r() * 90, h = 420 + r() * 300; rr(c, x, 1180 - h, w, h, 6); fillStroke(c, 1, ['#e8b8a0', '#f2d9b8', '#d9a07a', '#c9d6b0'][i % 4], 5);
    for (let j = 0; j < 3; j++) for (let k = 0; k < 2; k++) { rr(c, x + 24 + k * (w / 2 - 6), 1180 - h + 40 + j * 110, w / 2 - 40, 70, 6); fillStroke(c, 1, '#3a4a6a', 3); } x += w; }
  c.fillStyle = '#c9a26b'; c.fillRect(0, 1180, 1080, 740); c.beginPath(); c.moveTo(0, 1180); c.lineTo(1080, 1180); stroke(c, 1, 8);
  c.beginPath(); c.moveTo(-20, 560); c.quadraticCurveTo(540, 700, 1100, 540); stroke(c, 1, 5);
  for (let i = 0; i < 12; i++) { const x = 20 + i * 92, y = 560 + Math.sin(i / 11 * Math.PI) * 78 + 10 - i * 1.6; c.beginPath(); c.moveTo(x, y); c.lineTo(x + 40, y + 6); c.lineTo(x + 20, y + 70); c.closePath(); fillStroke(c, 1, [FRR, '#2f6b4a', FRW][i % 3], 4); } }); }

// ---------------------------------------------------------------- the leg and its funeral
export function leg(c, u, x, y, s = 1, rot = 0) {     // the leg: trouser cut at the knee, white sock stripe, a boot; x, y = bottom centre of the boot, upright
  c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s);
  rr(c, -34, -330, 68, 260, 14); fillStroke(c, u, '#f0e6cf', 5); rr(c, -34, -110, 68, 40, 6); fillStroke(c, u, '#fbf8f0', 4);
  c.beginPath(); c.moveTo(-40, -330); for (let i = 0; i <= 4; i++) c.lineTo(-40 + i * 20, -330 + (i % 2 ? 18 : -4)); stroke(c, u, 5);
  c.beginPath(); c.moveTo(-36, -80); c.lineTo(-36, -20); c.quadraticCurveTo(-40, 0, -10, 0); c.lineTo(90, 0); c.quadraticCurveTo(110, -2, 100, -28); c.quadraticCurveTo(50, -40, 36, -80); c.closePath(); fillStroke(c, u, '#4a2f1c', 6);
  c.beginPath(); c.moveTo(-34, -60); c.lineTo(34, -60); stroke(c, u, 4, '#7a4a2e'); c.restore();
}
export function coffin(c, u, x, y, s = 1) {   // tiny coffin on a gun carriage; x, y = ground under the middle
  c.save(); c.translate(x, y); c.scale(s, s);
  for (const wx of [-90, 100]) { c.beginPath(); c.arc(wx, -64, 64, 0, 7); fillStroke(c, u, '#6e4a2c'); c.beginPath(); c.arc(wx, -64, 16, 0, 7); fillStroke(c, u, '#e2b84a', 4); }
  rr(c, -180, -180, 330, 50, 10); fillStroke(c, u, '#3a4a3a'); c.beginPath(); c.moveTo(150, -160); c.lineTo(330, -170); c.lineTo(330, -146); c.lineTo(150, -140); c.closePath(); fillStroke(c, u, '#4a4f5a');
  c.beginPath(); c.moveTo(-90, -190); c.lineTo(-70, -250); c.lineTo(70, -250); c.lineTo(90, -190); c.closePath(); fillStroke(c, u, '#4a2f1c'); c.beginPath(); c.moveTo(-60, -204); c.lineTo(60, -204); stroke(c, u, 6, '#e2b84a');
  c.beginPath(); c.rect(-6, -240, 12, 30); fillStroke(c, u, '#e2b84a', 3); c.beginPath(); c.rect(-18, -230, 36, 10); fillStroke(c, u, '#e2b84a', 3);
  c.save(); c.translate(-90, -190); c.rotate(0.1); c.fillStyle = '#2f6b4a'; c.fillRect(0, 0, 22, 26); c.fillStyle = '#fbf8f0'; c.fillRect(22, 0, 22, 26); c.fillStyle = FRR; c.fillRect(44, 0, 22, 26); c.restore();
  c.restore();
}
export function spade(c, u, x, y, s = 1, rot = 0) { c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s); c.beginPath(); c.moveTo(0, -300); c.lineTo(0, 0); stroke(c, u, 18); stroke(c, u, 10, '#b98a52'); c.beginPath(); c.moveTo(-34, -300); c.lineTo(34, -300); stroke(c, u, 14);
  c.beginPath(); c.moveTo(-50, 0); c.lineTo(50, 0); c.lineTo(36, 110); c.quadraticCurveTo(0, 150, -36, 110); c.closePath(); fillStroke(c, u, '#b9c1c9'); c.restore(); }
export function drum(c, u, x, y, s = 1) { c.save(); c.translate(x, y); c.scale(s, s); rr(c, -70, -60, 140, 120, 14); fillStroke(c, u, '#c8323a', 5); c.beginPath(); c.ellipse(0, -60, 70, 20, 0, 0, 7); fillStroke(c, u, '#f1ead8', 4); c.restore(); }
export function candle(c, u, x, y, s = 1, t = 0) { c.save(); c.translate(x, y); c.scale(s, s); rr(c, -14, -110, 28, 110, 6); fillStroke(c, u, '#fffaf0', 4); c.beginPath(); c.ellipse(0, -128 + Math.sin(t * 15) * 3, 11, 20, 0, 0, 7); fillStroke(c, u, '#f6b43d', 3); c.restore(); }
export function umbrella(c, u, x, y, s = 1, rot = 0) { c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s); c.beginPath(); c.moveTo(0, -300); c.lineTo(0, 0); stroke(c, u, 12); stroke(c, u, 6, '#3a2a1e'); c.beginPath(); c.moveTo(0, -300); c.quadraticCurveTo(26, -220, 0, -140); c.quadraticCurveTo(-26, -220, 0, -300); fillStroke(c, u, '#1d1b24', 5); c.restore(); }
export function bottleShip(c, u, x, y, s = 1) { c.save(); c.translate(x, y); c.scale(s, s); c.beginPath(); c.moveTo(-30, 0); c.lineTo(-90, 0); c.quadraticCurveTo(-120, -60, -60, -100); c.lineTo(-30, -130); c.lineTo(-30, -190); c.lineTo(30, -190); c.lineTo(30, -130); c.lineTo(60, -100); c.quadraticCurveTo(120, -60, 90, 0); c.closePath();
  c.fillStyle = 'rgba(159,208,230,0.55)'; c.fill(); stroke(c, u, 5); c.beginPath(); c.moveTo(-60, -38); c.lineTo(60, -38); c.lineTo(48, -18); c.lineTo(-48, -18); c.closePath(); fillStroke(c, u, '#7a4a2e', 3); c.beginPath(); c.moveTo(0, -38); c.lineTo(0, -92); stroke(c, u, 3); c.beginPath(); c.moveTo(0, -90); c.lineTo(38, -42); c.lineTo(0, -42); c.closePath(); fillStroke(c, u, '#fffaf0', 3);
  rr(c, -20, -204, 40, 24, 4); fillStroke(c, u, '#b98a52', 4); c.restore(); }
export function calendar(c, u, x, y, s, label, sy = 1) { c.save(); c.translate(x, y); c.scale(s, s); rr(c, -150, -120, 300, 240, 14); fillStroke(c, u, '#fbf3df'); rr(c, -150, -120, 300, 56, 14); fillStroke(c, u, FRR, 5);
  c.fillStyle = '#fffaf0'; for (const dx of [-90, 90]) { c.beginPath(); c.arc(dx, -118, 10, 0, 7); c.fill(); stroke(c, u, 3); }
  c.save(); c.translate(0, 10); c.scale(1, Math.max(0.02, sy)); c.font = '900 46px "Inter", sans-serif'; c.fillStyle = INK; c.textAlign = 'center'; c.textBaseline = 'middle'; const [a, b] = label.split(' '); c.fillText(a, 0, -10); c.font = '900 64px "Inter", sans-serif'; c.fillText(b || '', 0, 50); c.restore(); c.restore(); }
