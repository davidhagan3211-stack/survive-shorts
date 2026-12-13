// Motion helpers, props and effects for the history engine (reusable; style: ../STYLE_GUIDE.md).
import { INK, PAL, LINE, stroke, fillStroke, rng, noteBox } from './style.js';

// ---------------------------------------------------------------- motion
export const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
export const lerp = (a, b, k) => a + (b - a) * k;
export const ease = { io: k => k < 0.5 ? 2 * k * k : 1 - (-2 * k + 2) ** 2 / 2, out: k => 1 - (1 - k) ** 3, in: k => k * k * k,
  back: k => 1 + 2.70158 * (k - 1) ** 3 + 1.70158 * (k - 1) ** 2, elastic: k => k === 0 || k === 1 ? k : 2 ** (-10 * k) * Math.sin((k * 10 - 0.75) * 2.094) + 1 };
export const seg = (t, a, b) => clamp((t - a) / (b - a));                 // 0..1 progress of t through [a, b]
export const pop = (t, at, dur = 0.35) => t < at ? 0 : ease.back(seg(t, at, at + dur));
// Walk / run cycles for person(): returns pose fields (legs, arms, bob) for phase in cycles.
export function walk(ph, amt = 1) { const s = Math.sin(ph * Math.PI * 2);
  return { legL: [0.35 * s * amt, -0.25 * Math.max(0, s) * amt], legR: [-0.35 * s * amt, -0.25 * Math.max(0, -s) * amt],
    armL: [0.15 - 0.35 * s * amt, -0.3], armR: [0.15 + 0.35 * s * amt, -0.3], bob: Math.abs(Math.cos(ph * Math.PI * 2)) * 8 * amt }; }
export function run(ph, amt = 1) { const s = Math.sin(ph * Math.PI * 2), w = walk(ph, 1.8 * amt);
  return { ...w, lean: -0.18 * amt, armL: [0.6 - 0.9 * s, -1.2], armR: [0.6 + 0.9 * s, -1.2], bob: w.bob * 2 }; }
export const shake = (t, amp, f = 22, seed = 1) => [Math.sin(t * f + seed) * amp, Math.cos(t * f * 1.3 + seed * 2) * amp];
export const blink = (t, seed = 0) => ((t + seed * 1.7) % 3.1) < 0.12;

// ---------------------------------------------------------------- props
export function lewisGun(c, u, x, y, s = 1, rot = 0, jam = 0) {   // a stylised WWI-era light machine gun on a bipod
  c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s);
  for (const a of [-0.35, 0.35]) { c.beginPath(); c.moveTo(150, 20); c.lineTo(150 + Math.sin(a) * 90, 120); stroke(c, u, 12); stroke(c, u, 6, '#6b6f78'); }
  c.beginPath(); c.roundRect(-120, -14, 120, 40, 12); fillStroke(c, u, '#7a5534');          // stock
  c.beginPath(); c.roundRect(-10, -26, 260, 52, 18); fillStroke(c, u, '#5c626e');           // cooling shroud
  for (let i = 0; i < 9; i++) { c.beginPath(); c.moveTo(20 + i * 25, -24); c.lineTo(20 + i * 25, 24); stroke(c, u, 2.5, 'rgba(31,35,64,0.5)'); }
  c.beginPath(); c.rect(250, -8, 70, 16); fillStroke(c, u, '#4a4f5a');                    // muzzle
  c.save(); c.translate(70, -40); c.rotate(jam * 0.6); c.beginPath(); c.ellipse(0, 0, 70, 16, 0, 0, 7); fillStroke(c, u, '#3f4450'); c.restore(); // pan magazine
  c.restore();
}

export function truck(c, u, x, y, s = 1, t = 0, bounce = 0) {     // 1930s flatbed truck, wheels turn, body bounces
  c.save(); c.translate(x, y); c.scale(s, s);
  const b = Math.abs(Math.sin(t * 9)) * -30 * bounce, tilt = Math.sin(t * 7.3) * 0.06 * bounce;
  for (const wx of [-170, 160]) { c.save(); c.translate(wx, 0); c.rotate(t * 12); c.beginPath(); c.arc(0, 0, 58, 0, 7); fillStroke(c, u, '#2d2f38');
    c.beginPath(); c.arc(0, 0, 26, 0, 7); fillStroke(c, u, '#c9c3bb', LINE.inner); for (let i = 0; i < 4; i++) { c.rotate(1.57); c.beginPath(); c.moveTo(0, 0); c.lineTo(0, 24); stroke(c, u, 4); } c.restore(); }
  c.translate(0, b); c.rotate(tilt);
  c.beginPath(); c.roundRect(-300, -120, 360, 70, 10); fillStroke(c, u, '#6e4a2c');               // flatbed
  for (let i = 0; i < 5; i++) { c.beginPath(); c.moveTo(-290 + i * 72, -118); c.lineTo(-290 + i * 72, -52); stroke(c, u, 3, 'rgba(31,35,64,0.4)'); }
  c.beginPath(); c.moveTo(60, -50); c.lineTo(60, -230); c.lineTo(170, -230); c.quadraticCurveTo(220, -200, 230, -130); c.lineTo(300, -120); c.lineTo(300, -50); c.closePath(); fillStroke(c, u, PAL.teal); // cab
  c.beginPath(); c.roundRect(85, -205, 80, 70, 10); fillStroke(c, u, '#cfe8f0', LINE.inner);
  c.beginPath(); c.moveTo(-310, -45); c.lineTo(310, -45); stroke(c, u, 14);
  c.restore(); return { deckY: y + (-120 + b) * s, tilt };
}

export function crate(c, u, x, y, w, h, label) {
  c.beginPath(); c.roundRect(x - w / 2, y - h, w, h, 8); fillStroke(c, u, '#b98a52');
  c.beginPath(); c.moveTo(x - w / 2, y - h); c.lineTo(x + w / 2, y); c.moveTo(x + w / 2, y - h); c.lineTo(x - w / 2, y); stroke(c, u, 4, 'rgba(31,35,64,0.35)');
  if (label) { c.font = `900 ${h * 0.22}px "Inter", sans-serif`; const lw = c.measureText(label).width + 40; c.beginPath(); c.roundRect(x - lw / 2, y - h * 0.68, lw, h * 0.36, 8); fillStroke(c, u, PAL.paper, LINE.inner); c.fillStyle = INK; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(label, x, y - h / 2); }
}

export function wheat(c, u, x0, x1, y, h, t = 0, eaten = 0, seed = 3) {  // a band of wheat, sways; `eaten` 0..1 removes stalks
  const r = rng(seed);
  for (let x = x0; x < x1; x += 13) { const k = r(); if (k < eaten) { c.beginPath(); c.moveTo(x, y); c.lineTo(x + 2, y - h * 0.15); stroke(c, u, 4, '#a0742a'); continue; }
    const sw = Math.sin(t * 1.6 + x * 0.02) * 10, hh = h * (0.8 + k * 0.3);
    c.beginPath(); c.moveTo(x, y); c.quadraticCurveTo(x + sw * 0.3, y - hh * 0.5, x + sw, y - hh); stroke(c, u, 4, '#c98f22');
    c.beginPath(); c.ellipse(x + sw, y - hh - 12, 6, 16, sw * 0.02, 0, 7); c.fillStyle = '#e8b13f'; c.fill(); }
}

export function sky(c, x, y, w, h, top, bottom) { const g = c.createLinearGradient(0, y, 0, y + h); g.addColorStop(0, top); g.addColorStop(1, bottom); c.fillStyle = g; c.fillRect(x, y, w, h); }
export function hills(c, u, x, y, w, col, amp = 50, seed = 1) {
  const r = rng(seed); c.beginPath(); c.moveTo(x, 4000); c.lineTo(x, y);
  for (let i = 0; i <= 10; i++) c.quadraticCurveTo(x + (i - 0.5) * w / 10, y - amp * (0.4 + r()), x + i * w / 10, y);
  c.lineTo(x + w, 4000); c.closePath(); fillStroke(c, u, col, LINE.inner);
}
export function fence(c, u, x0, x1, y) { for (let x = x0; x < x1; x += 170) { c.fillStyle = '#7a5a3a'; c.beginPath(); c.roundRect(x, y - 110, 18, 120, 4); fillStroke(c, u, '#7a5a3a', LINE.inner); }
  for (const yy of [y - 90, y - 50]) { c.beginPath(); c.moveTo(x0, yy); c.lineTo(x1, yy); stroke(c, u, 12); stroke(c, u, 6, '#8a6a46'); } }

// ---------------------------------------------------------------- effects
export function dust(c, x, y, k, seed = 1, n = 7, size = 60) {            // a puff that grows and fades (k 0..1)
  const r = rng(seed); c.save(); c.globalAlpha = (1 - k) * 0.8; c.fillStyle = '#e9d6b0';
  for (let i = 0; i < n; i++) { const a = r() * 6.28, d = k * size * (0.6 + r()); c.beginPath(); c.arc(x + Math.cos(a) * d, y - Math.abs(Math.sin(a)) * d * 0.6, size * (0.3 + k * 0.5) * (0.6 + r() * 0.6), 0, 7); c.fill(); }
  c.restore();
}
export function speedLines(c, u, x, y, w, h, t, dir = -1) { c.save(); c.strokeStyle = 'rgba(255,255,255,0.75)'; c.lineCap = 'round';
  const r = rng(9); for (let i = 0; i < 14; i++) { const yy = y + r() * h, xx = x + ((r() * w - t * 900 * dir) % w + w) % w, l = 80 + r() * 140; c.lineWidth = 6 * u; c.beginPath(); c.moveTo(xx, yy); c.lineTo(xx - l * dir, yy); c.stroke(); } c.restore(); }
export function burst(c, u, x, y, r0, k, col = PAL.mustard, spikes = 12) {   // impact star
  if (k <= 0 || k >= 1) return; const s = ease.back(Math.min(1, k * 3)) * (1 - k * 0.3);
  c.save(); c.translate(x, y); c.scale(s, s); c.beginPath();
  for (let i = 0; i < spikes * 2; i++) { const a = i * Math.PI / spikes, rr = i % 2 ? r0 * 0.55 : r0; i ? c.lineTo(Math.cos(a) * rr, Math.sin(a) * rr) : c.moveTo(rr, 0); }
  c.closePath(); fillStroke(c, u, col); c.restore();
}
export function bubble(c, u, x, y, w, h, text, k = 1, tail = [0, 1]) {   // speech bubble that pops in
  if (k <= 0) return; c.save(); c.translate(x, y); c.scale(ease.back(Math.min(1, k)), ease.back(Math.min(1, k)));
  if (k > 0.5) noteBox(c, 'bubble', -w / 2, -h / 2, w / 2, h / 2);
  c.beginPath(); c.roundRect(-w / 2, -h / 2, w, h, 30); c.moveTo(tail[0] * w * 0.2 - 20, h / 2 - 2); c.lineTo(tail[0] * w * 0.35, h / 2 + 60 * tail[1]); c.lineTo(tail[0] * w * 0.2 + 25, h / 2 - 2);
  fillStroke(c, u, '#fffaf0'); let fs = h * 0.36; c.font = `900 ${fs}px "Inter", sans-serif`; const tw = c.measureText(text).width; if (tw > w - 50) { fs *= (w - 50) / tw; c.font = `900 ${fs}px "Inter", sans-serif`; } c.fillStyle = INK; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(text, 0, 4); c.restore();
}
export function wash(c, col, a) { if (a <= 0) return; c.save(); c.globalAlpha = a; c.fillStyle = col; c.fillRect(0, 0, c.canvas.width, c.canvas.height); c.restore(); }
export function vignette(c, a = 0.35) { const W = c.canvas.width, H = c.canvas.height, g = c.createRadialGradient(W / 2, H * 0.45, W * 0.35, W / 2, H * 0.5, H * 0.75);
  g.addColorStop(0, 'rgba(31,35,64,0)'); g.addColorStop(1, `rgba(31,35,64,${a})`); c.fillStyle = g; c.fillRect(0, 0, W, H); }
export function stampText(c, u, x, y, text, k, col = PAL.coral, rot = -0.12) {   // slammed rubber stamp
  if (k <= 0) return; const s = k < 0.25 ? 2.2 - 1.2 * ease.out(k / 0.25) : 1;
  c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s); c.globalAlpha = Math.min(1, k * 4);
  c.font = `900 ${90}px "Inter", sans-serif`; const w = c.measureText(text).width + 70; if (k > 0.25) noteBox(c, 'label', -w / 2, -70, w / 2, 70); c.beginPath(); c.roundRect(-w / 2, -70, w, 140, 18);
  c.lineWidth = 12; c.strokeStyle = col; c.stroke(); c.fillStyle = col; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(text, 0, 6); c.restore();
}
