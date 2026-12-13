// Weather and living elements: lightning, wind, water (sea, waves, splashes, ripples), fire (flames, torches, candles,
// embers, burning buildings), dust, wind-blown rain, birds. Deterministic in t. Index: engine/CAPABILITIES.md.
// Rule (house rule): weather matches the story. A storm is a dark sky, never a sunny one. Additions only.
import { INK, LINE, rng, fillStroke, stroke } from './style.js';
import { clamp, lerp } from './kit.js';

const W = 1080, H = 1920, TAU = Math.PI * 2;

// ------------------------------------------------------------------ lightning
// strikes = [times]; returns the sky flash level 0..1 at t (use it to brighten the scene or drive grade()).
export function flashAt(t, strikes, dur = 0.35) { let f = 0; for (const s of strikes) if (t >= s && t < s + dur) f = Math.max(f, (t - s < 0.06 ? 1 : 0.55) * (1 - (t - s) / dur) + ((t - s) > 0.1 && (t - s) < 0.14 ? 0.5 : 0)); return clamp(f); }
// a forked bolt from (x, y0) down to y1 at each strike time; draw in screen or world space
export function lightning(c, t, strikes, x, y0, y1, o = {}) {
  for (const [n, s] of strikes.entries()) { const age = t - s; if (age < 0 || age > (o.dur || 0.25)) continue;
    const r = rng((o.seed || 3) + n * 7), segs = 11, pts = [[x + (r() - 0.5) * 100, y0]];
    for (let i = 1; i <= segs; i++) pts.push([pts[i - 1][0] + (r() - 0.5) * 140, lerp(y0, y1, i / segs)]);
    const alpha = age < 0.05 ? 1 : 0.6 * (1 - age / (o.dur || 0.25));
    c.save(); c.globalAlpha = alpha; c.lineJoin = 'miter';
    for (const [w, col] of [[34, 'rgba(170,190,255,0.25)'], [14, 'rgba(210,220,255,0.7)'], [5, '#ffffff']]) {
      c.beginPath(); pts.forEach(([px, py], i) => i ? c.lineTo(px, py) : c.moveTo(px, py)); c.lineWidth = w; c.strokeStyle = col; c.stroke();
      const b = pts[4], bend = [b[0] + (r() - 0.5) * 300, b[1] + 260]; c.beginPath(); c.moveTo(b[0], b[1]); c.lineTo((b[0] + bend[0]) / 2 + 40, (b[1] + bend[1]) / 2); c.lineTo(bend[0], bend[1]); c.lineWidth = w * 0.6; c.stroke(); }
    c.restore(); }
}

// ------------------------------------------------------------------ wind
// sway(t, x, strength): an angle for anything rooted (trees, flags, banners, hair, coats); x de-synchronises neighbours
export const sway = (t, x = 0, strength = 1) => strength * (0.06 * Math.sin(t * 2.1 + x * 0.013) + 0.03 * Math.sin(t * 5.3 + x * 0.031)) + strength * 0.04;
// gusting leaves/papers/hats crossing the frame (dir 1 = to the right)
export function gust(c, t, o = {}) {
  const r = rng(o.seed || 31), n = o.n || 14, dir = o.dir || 1, cols = o.cols || ['#c98a3a', '#8aa64a', '#b45a3a'];
  for (let i = 0; i < n; i++) { const sp = 500 + r() * 500, ph = (t * sp / (W + 400) + r()) % 1, x = dir > 0 ? -200 + ph * (W + 400) : W + 200 - ph * (W + 400), y = (o.y0 ?? 200) + r() * (o.h ?? 1400) + Math.sin(t * 3 + i) * 60;
    c.save(); c.translate(x, y); c.rotate(t * (4 + r() * 6) + i); c.beginPath(); c.ellipse(0, 0, 18, 8, 0, 0, TAU); fillStroke(c, 1, cols[i % cols.length], LINE.inner * 0.6); c.restore(); }
}
// wind-driven rain with a slant and ground splashes (heavier than direction.js rain())
export function storm(c, t, o = {}) {
  const r = rng(o.seed || 41), n = o.n || 220, slant = o.slant ?? 0.35, ground = o.ground ?? H, len = o.len || 70;
  c.save(); c.strokeStyle = o.col || 'rgba(205,218,240,0.55)'; c.lineWidth = 3; c.beginPath();
  for (let i = 0; i < n; i++) { const sp = 2400 + r() * 900, y = ((r() * H + t * sp) % (H + 200)) - 100, x = ((r() * (W + 600) + y * slant) % (W + 600)) - 300;
    c.moveTo(x, y); c.lineTo(x + len * slant, y + len); }
  c.stroke(); c.restore();
  c.save(); c.strokeStyle = 'rgba(220,230,245,0.6)'; c.lineWidth = 2.5;
  for (let i = 0; i < (o.splashes ?? 26); i++) { const ph = (t * 3 + r()) % 1, x = r() * W; if (ph > 0.25) continue; const s = ph / 0.25;
    c.beginPath(); c.ellipse(x, ground - r() * 30, 8 + s * 22, 3 + s * 6, 0, Math.PI, TAU); c.globalAlpha = 1 - s; c.stroke(); }
  c.restore();
}

// ------------------------------------------------------------------ water
// layered sea (waves): o = { y (horizon), amp, cols [far..near], chop (0 calm .. 1 storm), foam }
export function waves(c, t, o = {}) {
  const y0 = o.y ?? 1100, amp = o.amp ?? 30, chop = o.chop ?? 0.3, cols = o.cols || ['#5f8fb0', '#4d7fa3', '#3d6d93', '#2f5c82'], n = cols.length;
  // o.from/o.to: draw the back layers, then a ship or swimmer, then the front ones
  for (let L = o.from ?? 0; L < (o.to ?? n); L++) { const y = y0 + L * ((H - y0) / n) * 0.9, a = amp * (0.5 + L * 0.5) * (1 + chop * 1.5), f = 0.006 - L * 0.0008, sp = 0.8 + L * 0.5 + chop;
    c.beginPath(); c.moveTo(-10, H + 10);
    for (let x = -10; x <= W + 10; x += 20) c.lineTo(x, y + Math.sin(x * f + t * sp + L) * a + Math.sin(x * f * 2.7 - t * sp * 1.3) * a * 0.35 * chop);
    c.lineTo(W + 10, H + 10); c.closePath(); c.fillStyle = cols[L]; c.fill();
    if (o.foam !== false) { c.lineWidth = 4 + L * 2; c.strokeStyle = `rgba(255,255,255,${0.25 + chop * 0.4})`; c.beginPath();
      for (let x = -10; x <= W + 10; x += 20) { const yy = y + Math.sin(x * f + t * sp + L) * a + Math.sin(x * f * 2.7 - t * sp * 1.3) * a * 0.35 * chop; x === -10 ? c.moveTo(x, yy) : c.lineTo(x, yy); } c.stroke(); } }
}
// height of the sea surface at x (to float ships/barrels/people on it): same maths as waves() front layer 0
export function wavesY(t, x, o = {}) { const y0 = o.y ?? 1100, amp = o.amp ?? 30, chop = o.chop ?? 0.3, f = 0.006, sp = 0.8 + chop; return y0 + Math.sin(x * f + t * sp) * amp * 0.5 * (1 + chop * 1.5) + Math.sin(x * f * 2.7 - t * sp * 1.3) * amp * 0.175 * chop * (1 + chop * 1.5); }
// a giant curling wave (storm climax): k 0..1 = rise and curl
export function bigWave(c, x, y, k, o = {}) {
  const s = o.s || 1, h = 900 * s * k; if (k <= 0) return;
  c.save(); c.translate(x, y); c.beginPath(); c.moveTo(-700 * s, 0); c.bezierCurveTo(-300 * s, 0, -150 * s, -h * 0.9, 150 * s, -h);
  c.bezierCurveTo(350 * s, -h * 1.02, 420 * s, -h * 0.75, 300 * s, -h * 0.62); c.bezierCurveTo(250 * s, -h * 0.75, 120 * s, -h * 0.7, 100 * s, -h * 0.45);
  c.bezierCurveTo(200 * s, -h * 0.2, 400 * s, 0, 700 * s, 0); c.closePath(); fillStroke(c, 1, o.col || '#2f6a96');
  c.beginPath(); c.moveTo(150 * s, -h); c.bezierCurveTo(350 * s, -h * 1.02, 420 * s, -h * 0.75, 300 * s, -h * 0.62); c.lineWidth = 26 * s; c.strokeStyle = 'rgba(255,255,255,0.85)'; c.stroke();
  const r = rng(o.seed || 5); for (let i = 0; i < 14; i++) { c.beginPath(); c.arc(300 * s + (r() - 0.3) * 160 * s, -h * (0.62 + r() * 0.4), (8 + r() * 18) * s, 0, TAU); c.fillStyle = '#fff'; c.fill(); }
  c.restore();
}
// splash at (x, y) at time at: a crown of drops + a ring; size ~ how big the thing that fell in was
export function splash(c, t, at, x, y, o = {}) {
  const age = t - at; if (age < 0 || age > 1.2) return; const size = o.size || 1, r = rng(o.seed || 9), k = age / 1.2;
  c.save(); c.globalAlpha = 1 - k; c.beginPath(); c.ellipse(x, y, 60 * size + age * 260 * size, 14 * size + age * 50 * size, 0, 0, TAU); c.lineWidth = 6; c.strokeStyle = '#ffffff'; c.stroke();
  for (let i = 0; i < 16; i++) { const a = -Math.PI * (0.1 + r() * 0.8), v = (500 + r() * 700) * size, px = x + Math.cos(a) * v * age, py = y + Math.sin(a) * v * age + 0.5 * 3000 * age * age;
    if (py > y + 10) continue; c.beginPath(); c.ellipse(px, py, 9 * size, 13 * size, a, 0, TAU); c.fillStyle = o.col || '#dff1fb'; c.fill(); c.lineWidth = 2; c.strokeStyle = INK; c.stroke(); }
  c.restore();
}
export function ripples(c, t, x, y, o = {}) { c.save(); c.strokeStyle = o.col || 'rgba(255,255,255,0.6)'; c.lineWidth = 3;
  for (let i = 0; i < 3; i++) { const ph = (t * (o.speed || 0.6) + i / 3) % 1; c.globalAlpha = 1 - ph; c.beginPath(); c.ellipse(x, y, 20 + ph * (o.r || 140), 6 + ph * (o.r || 140) * 0.25, 0, 0, TAU); c.stroke(); } c.restore(); }

// ------------------------------------------------------------------ fire
// layered flickering flame; size = height px; o.wind leans it. Draw embers() with it for a big fire.
export function flame(c, t, x, y, size = 200, o = {}) {
  const lean = (o.wind || 0) * 0.5, seed = o.seed || 1, layers = [['#e8452c', 1], ['#f7962f', 0.72], ['#ffd65a', 0.45], ['#fff6d0', 0.22]];
  c.save(); c.translate(x, y);
  for (const [col, sc] of layers) { const h = size * sc * (0.9 + 0.12 * Math.sin(t * 13 + seed) + 0.06 * Math.sin(t * 29 + seed * 3)), w = size * 0.42 * sc;
    c.beginPath(); c.moveTo(-w, 0); c.bezierCurveTo(-w * 1.1, -h * 0.45, -w * 0.3 + lean * h * 0.3, -h * 0.6, lean * h + Math.sin(t * 11 + seed) * w * 0.25, -h);
    c.bezierCurveTo(w * 0.3 + lean * h * 0.3, -h * 0.6, w * 1.1, -h * 0.45, w, 0); c.quadraticCurveTo(0, h * 0.12, -w, 0); c.fillStyle = col; c.fill(); }
  c.beginPath(); c.moveTo(-size * 0.42, 0); c.quadraticCurveTo(0, size * 0.05, size * 0.42, 0); stroke(c, 1, LINE.inner, 'rgba(31,35,64,0.5)');
  c.restore();
}
export function embers(c, t, x, y, o = {}) { const r = rng(o.seed || 13);
  for (let i = 0; i < (o.n || 18); i++) { const ph = (t * (0.4 + r() * 0.5) + r()) % 1, px = x + (r() - 0.5) * (o.w || 160) + Math.sin(t * 3 + i) * 30 + (o.wind || 0) * ph * 200, py = y - ph * (o.h || 600);
    c.globalAlpha = 1 - ph; c.fillStyle = i % 3 ? '#ffb347' : '#fff1b0'; c.fillRect(px, py, 6, 6); } c.globalAlpha = 1; }
// a warm light pool around a fire (use under darkness() lights for night scenes)
export function glow(c, t, x, y, rad = 400, col = '255,170,80', a = 0.35) { const f = a * (0.85 + 0.15 * Math.sin(t * 17) * Math.sin(t * 7)), g = c.createRadialGradient(x, y, 0, x, y, rad);
  g.addColorStop(0, `rgba(${col},${f})`); g.addColorStop(1, `rgba(${col},0)`); c.fillStyle = g; c.fillRect(x - rad, y - rad, rad * 2, rad * 2); }
export function torch(c, t, x, y, s = 1, o = {}) { c.save(); c.translate(x, y); c.rotate(o.rot || 0); c.beginPath(); c.rect(-10 * s, 0, 20 * s, 150 * s); fillStroke(c, 1, '#6b4e33', LINE.inner);
  c.beginPath(); c.rect(-16 * s, -10 * s, 32 * s, 28 * s); fillStroke(c, 1, '#4a3a2c', LINE.inner); flame(c, t, 0, -8 * s, 110 * s, { seed: o.seed || x, wind: o.wind }); c.restore(); }
export function candle(c, t, x, y, s = 1, o = {}) { c.beginPath(); c.rect(x - 14 * s, y - 90 * s, 28 * s, 90 * s); fillStroke(c, 1, o.col || '#f4ecd6', LINE.inner); flame(c, t, x, y - 92 * s, 46 * s, { seed: o.seed || x }); }
// a building on fire: flames along a roof line + smoke column + embers. roof = [[x,y],...]
export function blaze(c, t, roof, o = {}) { for (const [i, [x, y]] of roof.entries()) flame(c, t, x, y, (o.size || 220) * (0.7 + (i % 3) * 0.2), { seed: i * 3 + 1, wind: o.wind });
  const m = roof[Math.floor(roof.length / 2)]; embers(c, t, m[0], m[1] - 100, { w: 400, h: 800, n: 30, wind: o.wind }); }

// ------------------------------------------------------------------ dust and ground life
// a dust kick at the feet of a runner/horse/cart (call each frame with t; at = footfall time or [times])
export function dustKick(c, t, x, y, o = {}) { const r = rng(o.seed || 3), every = o.every || 0.25;
  for (let i = 0; i < 4; i++) { const ph = ((t + i * every / 4) % every) / every, px = x - (o.dir || 1) * ph * 120 + (r() - 0.5) * 40, rr = 14 + ph * 46;
    c.globalAlpha = 0.45 * (1 - ph); c.beginPath(); c.arc(px, y - ph * 40, rr, 0, TAU); c.fillStyle = o.col || '#c9b48a'; c.fill(); } c.globalAlpha = 1; }
// a flock of birds (V-shapes flapping) crossing the sky: life in empty skies, or scattering on a bang (scatterAt)
export function birds(c, t, o = {}) { const r = rng(o.seed || 23), n = o.n || 7, dir = o.dir || 1;
  for (let i = 0; i < n; i++) { const sp = 120 + r() * 60, ox = r() * W, oy = (o.y ?? 300) + r() * (o.h ?? 200), sc = o.scatterAt != null && t > o.scatterAt ? (t - o.scatterAt) : 0;
    const x = ((ox + dir * t * sp + (r() - 0.5) * sc * 600) % (W + 200) + W + 200) % (W + 200) - 100, y = oy - sc * (200 + r() * 400) + Math.sin(t * 2 + i) * 10, f = Math.sin(t * (10 + sc * 10) + i * 2) * 14 * (o.s || 1);
    c.beginPath(); c.moveTo(x - 22 * (o.s || 1), y - f); c.quadraticCurveTo(x - 8, y - 6, x, y); c.quadraticCurveTo(x + 8, y - 6, x + 22 * (o.s || 1), y - f); stroke(c, 1, 4, o.col || INK); }
}
