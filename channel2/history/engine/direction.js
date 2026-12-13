// Direction kit: camera, close-ups, dramatic backdrops, transitions, acting poses, reacting crowds, comic effects.
// Parameterised building blocks, not finished shots: vary seed, colours, angle, position and timing so episodes do not
// look alike (STYLE_GUIDE rules 14-18). Index: engine/CAPABILITIES.md. Additions only; no existing function changes.
import { INK, PAL, LINE, rng, fillStroke, stroke } from './style.js';
import { clamp, lerp, ease, seg } from './kit.js';
import { person } from './character.js';

const W = 1080, H = 1920, TAU = Math.PI * 2;

// ------------------------------------------------------------------ camera
// cam = { x, y, z, rot, ay }: world point (x, y) shown at screen (540, ay*1920) with zoom z (ay default 0.45).
export function applyCam(c, cam) { if (!cam) return; c.translate(540, (cam.ay ?? 0.45) * H); c.rotate(cam.rot || 0); c.scale(cam.z || 1, cam.z || 1); c.translate(-(cam.x ?? 540), -(cam.y ?? 864)); }
export const headOf = p => { const r = p.h * 0.21 * (p.hr || 1); return { x: p.x, y: p.y - p.h * 0.5 - r * 0.92, r }; };
// frame a person: 'face' (head diameter = fill x frame width), 'bust' (head + shoulders), 'body' (height = fill x frame height)
export function camOn(p, part = 'face', fill = 0.5, o = {}) {
  const hd = headOf(p);
  if (part === 'face') return { x: hd.x + (o.dx || 0), y: hd.y + (o.dy || 0), z: fill * W / (2 * hd.r), ay: o.ay ?? 0.4, rot: o.rot || 0 };
  if (part === 'bust') return { x: hd.x + (o.dx || 0), y: hd.y + hd.r * 1.3 + (o.dy || 0), z: fill * W / (3.4 * hd.r), ay: o.ay ?? 0.42, rot: o.rot || 0 };
  return { x: p.x + (o.dx || 0), y: p.y - p.h * 0.5 + (o.dy || 0), z: fill * H / p.h, ay: o.ay ?? 0.45, rot: o.rot || 0 };
}
export const camAt = (x, y, z = 1, o = {}) => ({ x, y, z, ay: o.ay ?? 0.45, rot: o.rot || 0 });
// move between two cams (zoom interpolated geometrically, so push-ins feel even)
export const camMove = (a, b, k, e = ease.io) => { const q = e(clamp(k)); return { x: lerp(a.x, b.x, q), y: lerp(a.y, b.y, q), z: Math.exp(lerp(Math.log(a.z || 1), Math.log(b.z || 1), q)), ay: lerp(a.ay ?? 0.45, b.ay ?? 0.45, q), rot: lerp(a.rot || 0, b.rot || 0, q) }; };
export const handheld = (cam, t, amp = 5, seed = 1) => ({ ...cam, x: cam.x + Math.sin(t * 1.7 + seed) * amp + Math.sin(t * 4.1 + seed * 3) * amp * 0.3, y: cam.y + Math.cos(t * 1.3 + seed * 2) * amp * 0.7, rot: (cam.rot || 0) + Math.sin(t * 0.9 + seed) * 0.004 });
export const dutch = (cam, a = 0.12) => ({ ...cam, rot: (cam.rot || 0) + a });
export const kick = (cam, t, at, amp = 26) => { const k = t - at; if (k < 0 || k > 0.45) return cam; const d = amp * Math.exp(-k * 9); return { ...cam, x: cam.x + Math.sin(k * 70) * d, y: cam.y + Math.cos(k * 55) * d }; };

// ------------------------------------------------------------------ dramatic backdrops (rule 18), screen space
// kinds: sunset, night, dawn, storm, sunburst, flag, spotlight, war (red/ochre smoke). o: { cols, x, y, seed, horizon }
export function backdrop(c, kind, t = 0, o = {}) {
  const g = (stops, y0 = 0, y1 = H) => { const gr = c.createLinearGradient(0, y0, 0, y1); stops.forEach((s, i) => gr.addColorStop(i / (stops.length - 1), s)); c.fillStyle = gr; c.fillRect(0, 0, W, H); };
  const glow = (x, y, r, col) => { const gr = c.createRadialGradient(x, y, 0, x, y, r); gr.addColorStop(0, col); gr.addColorStop(1, 'rgba(0,0,0,0)'); c.fillStyle = gr; c.fillRect(0, 0, W, H); };
  const r = rng(o.seed || 7);
  if (kind === 'sunset') { g(o.cols || ['#2b2d5c', '#7a2f4f', '#d0563a', '#f2a24a', '#ffd98a']); const sy = o.y ?? (o.horizon ?? 1250); glow(o.x ?? 700, sy, 700, 'rgba(255,220,140,0.55)'); c.beginPath(); c.arc(o.x ?? 700, sy, 150, 0, TAU); fillStroke(c, 1, '#ffe2a0', LINE.inner); }
  else if (kind === 'night') { g(o.cols || ['#0c1230', '#1b2557', '#34407a']); for (let i = 0; i < 90; i++) { const x = r() * W, y = r() * H * 0.7, tw = 0.5 + 0.5 * Math.sin(t * 3 + i); c.fillStyle = `rgba(255,248,220,${0.35 + 0.5 * tw})`; c.fillRect(x, y, 4, 4); }
    const mx = o.x ?? 790, my = o.y ?? 330; glow(mx, my, 420, 'rgba(220,230,255,0.25)'); c.beginPath(); c.arc(mx, my, 110, 0, TAU); fillStroke(c, 1, '#f4efd8', LINE.inner); [[-30, -20, 22], [35, 25, 16], [10, 50, 10]].forEach(([a, b, rr]) => { c.beginPath(); c.arc(mx + a, my + b, rr, 0, TAU); c.fillStyle = 'rgba(31,35,64,0.12)'; c.fill(); }); }
  else if (kind === 'dawn') { g(o.cols || ['#7fa8d6', '#c9c3e0', '#f6c99a', '#fbe3b8']); glow(o.x ?? 300, o.y ?? 1300, 800, 'rgba(255,230,180,0.5)'); }
  else if (kind === 'storm') { g(o.cols || ['#14182a', '#2b3248', '#454d63']); const fl = o.flash != null && t > o.flash && t < o.flash + 0.25 ? 1 - (t - o.flash) / 0.25 : 0;
    if (fl) { c.fillStyle = `rgba(235,240,255,${0.55 * fl})`; c.fillRect(0, 0, W, H); c.beginPath(); let x = o.x ?? 700, y = 0; c.moveTo(x, y); while (y < 900) { x += (r() - 0.5) * 140; y += 60 + r() * 60; c.lineTo(x, y); } stroke(c, 1, 9, `rgba(255,250,210,${fl})`); }
    for (let i = 0; i < 5; i++) { c.beginPath(); c.ellipse((r() * W + t * 20 * (i + 1)) % (W + 400) - 200, 100 + i * 120, 380, 90, 0, 0, TAU); c.fillStyle = 'rgba(20,22,34,0.35)'; c.fill(); } }
  else if (kind === 'sunburst') { const [a, b] = o.cols || [PAL.mustard, '#f6d88a'], cx = o.x ?? 540, cy = o.y ?? 820, n = o.rays || 18, rot = t * (o.spin ?? 0.15);
    c.fillStyle = b; c.fillRect(0, 0, W, H); for (let i = 0; i < n; i++) { const a0 = rot + i * TAU / n; c.beginPath(); c.moveTo(cx, cy); c.arc(cx, cy, 2600, a0, a0 + TAU / n / 2); c.closePath(); c.fillStyle = a; c.fill(); } glow(cx, cy, 500, 'rgba(255,255,235,0.6)'); }
  else if (kind === 'flag') { const cols = o.cols || [PAL.teal, '#f4efe4', PAL.coral], n = cols.length, v = o.vertical !== false;
    for (let i = 0; i < n; i++) { c.fillStyle = cols[i]; c.beginPath(); for (let s = 0; s <= 40; s++) { const q = s / 40, wv = Math.sin(q * 6 + t * 2.4) * 26;
      if (v) c.lineTo(i * W / n + wv, q * H); else c.lineTo(q * W, i * H / n + wv); }
      for (let s = 40; s >= 0; s--) { const q = s / 40, wv = Math.sin(q * 6 + t * 2.4) * 26; if (v) c.lineTo((i + 1) * W / n + wv + 2, q * H); else c.lineTo(q * W, (i + 1) * H / n + wv + 2); } c.fill(); }
    c.fillStyle = 'rgba(31,35,64,0.12)'; c.fillRect(0, 0, W, H); }
  else if (kind === 'spotlight') { c.fillStyle = o.cols?.[0] || '#15131c'; c.fillRect(0, 0, W, H); const x = o.x ?? 540, y = o.y ?? 1500;
    c.beginPath(); c.moveTo(x - 60, -20); c.lineTo(x + 60, -20); c.lineTo(x + 380, y); c.lineTo(x - 380, y); c.closePath(); c.fillStyle = 'rgba(255,240,200,0.18)'; c.fill();
    c.beginPath(); c.ellipse(x, y, 400, 90, 0, 0, TAU); c.fillStyle = 'rgba(255,240,200,0.35)'; c.fill(); }
  else if (kind === 'war') { g(o.cols || ['#3a1c1c', '#8a3a24', '#d0803a']); for (let i = 0; i < 9; i++) { const x = (r() * W + t * 30) % (W + 300) - 150, y = 300 + r() * 900; c.beginPath(); c.arc(x, y, 140 + r() * 120, 0, TAU); c.fillStyle = 'rgba(40,24,24,0.28)'; c.fill(); } }
}

// ------------------------------------------------------------------ transitions (screen space, k 0..1 = progress of the shot's opening)
export function transition(c, kind, k, o = {}) {
  if (kind === 'whip') { const a = 1 - ease.out(k); c.save(); c.globalAlpha = a * 0.85; for (let i = 0; i < 26; i++) { const y = (i * 97 + 13) % H, len = 300 + (i * 53) % 500; c.fillStyle = i % 3 ? 'rgba(255,255,255,0.55)' : 'rgba(31,35,64,0.25)'; c.fillRect(((i * 211) % W) - len / 2, y, len, 10 + (i % 4) * 6); } c.restore(); }
  else if (kind === 'iris') { const rr = lerp(0, 1300, ease.io(k)); c.save(); c.beginPath(); c.rect(0, 0, W, H); c.arc(o.ix ?? 540, o.iy ?? 860, rr, 0, TAU, true); c.fillStyle = INK; c.fill('evenodd'); c.restore(); }
  else if (kind === 'flash') { c.save(); c.globalAlpha = 1 - k; c.fillStyle = o.flashCol || '#fff8e6'; c.fillRect(0, 0, W, H); c.restore(); }
  else if (kind === 'ink') { const x = lerp(-200, W + 400, ease.io(k)); c.save(); c.beginPath(); c.moveTo(x, 0); c.lineTo(W + 600, 0); c.lineTo(W + 600, H); c.lineTo(x - 400, H); c.closePath(); c.fillStyle = o.inkCol || INK; c.fill(); c.restore(); }
  else if (kind === 'drop') { c.save(); c.globalAlpha = 1 - k; c.fillStyle = INK; c.fillRect(0, 0, W, H * (1 - ease.out(k))); c.restore(); }
}

// ------------------------------------------------------------------ acting: poses (arm/leg angle 0 = down, + = outward, PI = up; 2nd value = elbow/knee bend)
const P_ = {
  idle: () => ({}),
  cheer: (t, s) => ({ armL: [2.7 + Math.sin(t * 9 + s) * 0.25, 0.2], armR: [2.7 + Math.cos(t * 9 + s) * 0.25, 0.2] }),
  shrug: () => ({ armL: [0.9, -1.6], armR: [0.9, -1.6], tilt: 0.12 }),
  facepalm: () => ({ armR: [2.1, 1.6], tilt: -0.15, lean: 0.05 }),
  point: () => ({ armR: [1.6, 0.05], armL: [0.3, -0.3] }),
  pointUp: () => ({ armR: [2.8, 0.05] }),
  salute: () => ({ armR: [2.5, 2.0] }),
  think: () => ({ armR: [1.9, 1.9], armL: [0.6, -1.9], tilt: 0.1 }),
  recoil: (t, s) => ({ armL: [1.9, 0.6], armR: [1.9, 0.6], lean: -0.18, tilt: -0.15 }),
  cower: (t, s) => ({ armL: [2.4, 2.0], armR: [2.4, 2.0], lean: 0.1, legL: [0.4, -0.8], legR: [-0.4, 0.8], dy: 40 }),
  shout: (t, s) => ({ armR: [2.9 + Math.sin(t * 12 + s) * 0.12, 0.5], armL: [0.7, -0.6], lean: 0.08 }),
  plead: () => ({ armL: [1.2, 1.2], armR: [1.2, 1.2], lean: 0.12 }),
  present: () => ({ armR: [1.5, -0.2], armL: [1.0, -0.6] }),
  carry: () => ({ armL: [2.3, 1.2], armR: [2.3, 1.2] }),
  armsUp: () => ({ armL: [3.0, 0], armR: [3.0, 0] }),
  tremble: (t, s) => ({ armL: [0.5, -1.6], armR: [0.5, -1.6], dx: Math.sin(t * 60 + s) * 4 }),
  flail: (t, s, k = 1) => ({ armL: [2.2 + Math.sin(t * 17 + s) * 0.7 * k, 0.5 + Math.sin(t * 13 + s) * 0.4], armR: [2.0 + Math.cos(t * 15 + s) * 0.7 * k, 0.6], legL: [0.5 + Math.sin(t * 16 + s) * 0.5 * k, 0.3], legR: [-0.4 + Math.cos(t * 14 + s) * 0.5 * k, 0.4] }),
  jump: (t, s) => { const q = Math.abs(Math.sin(t * 5 + s)); return { armL: [2.8, 0.2], armR: [2.8, 0.2], legL: [0.3, 0.6 * q], legR: [-0.3, -0.6 * q], dy: -120 * q }; },
  sneak: (t, s) => ({ armL: [1.3, 1.5], armR: [1.1, 1.7], lean: 0.25, dy: 30 }),
  slump: () => ({ armL: [0.1, 0.1], armR: [0.1, 0.1], lean: 0.12, tilt: 0.3, dy: 20 }),
};
export const POSES = Object.keys(P_);
// act(name, t, seed) -> { pose, dx, dy, lean }. Spread into person(): person(c, 1, { ...spec, ...place(act('cheer', t, 2), x, y) })
export function act(name, t = 0, seed = 0, k = 1) { const q = (P_[name] || P_.idle)(t, seed, k), { dx = 0, dy = 0, lean = 0, tilt = 0, ...arms } = q; return { pose: { lean, tilt, ...arms }, dx, dy }; }
export const place = (a, x, y) => ({ pose: a.pose, x: x + a.dx, y: y + a.dy });
// anticipation + overshoot for any action: 0..1 with a small wind-up below 0 and a settle above 1
export const anticip = (t, at, d = 0.4) => { const k = (t - at) / d; if (k <= -0.4) return 0; if (k < 0) return -0.15 * Math.sin(-k / 0.4 * Math.PI); return ease.back(clamp(k)); };

// ------------------------------------------------------------------ reacting crowd (background life, rule 15)
// o: { x0, x1, y, n, h, react ('cheer','gasp','boo','flee','laugh','idle', or a function i -> name), seed, spec(i) -> person spec, rows, back }
const FACE = { cheer: 'laughing', gasp: 'gasp', boo: 'furious', flee: 'panic', laugh: 'laughing', idle: 'neutral', shout: 'furious', recoil: 'shocked', cower: 'panic', point: 'shocked' };
const CROWD_COST = ['farmer', 'hbc', 'clerk17', 'doublet', 'farmer', 'redcoat'];
const CROWD_TINT = [{}, { torso: '#6b4a3a', sleeve: '#6b4a3a' }, { torso: '#3e5a4a', sleeve: '#3e5a4a' }, { torso: '#8a7a60', sleeve: '#8a7a60' }, { torso: '#5a4a6a', sleeve: '#5a4a6a' }];
const RX = { gasp: 'recoil', boo: 'shout', flee: 'flail', laugh: 'cheer' };
export function crowd(c, t, o) {
  const r = rng(o.seed || 3), rows = o.rows || 1, out = [];
  for (let row = rows - 1; row >= 0; row--) for (let i = 0; i < o.n; i++) {
    const q = (i + 0.5) / o.n, x = lerp(o.x0, o.x1, q) + (r() - 0.5) * 70 + (row % 2) * 40, h = (o.h || 560) * (1 - row * 0.16) * (0.88 + r() * 0.24), y = (o.y || 1700) - row * (o.h || 560) * 0.22;
    const re = typeof o.react === 'function' ? o.react(i, row) : (o.react || 'idle'), base = o.spec ? o.spec(i + row * o.n) : { costume: CROWD_COST[(i + row * 2 + (o.seed || 0)) % CROWD_COST.length], tint: CROWD_TINT[(i * 3 + row) % CROWD_TINT.length], skin: Math.floor(r() * 5), hairCol: i % 3, bw: 0.8 + r() * 0.45, hr: 0.92 + r() * 0.2, hat: r() < 0.35 ? ['straw', 'tophat', 'kepi', 'coif'][i % 4] : undefined };
    const a = act(RX[re] || re, t + r() * 0.7, i * 1.7 + row), flee = re === 'flee' ? ((t * 260 + i * 90) % 600) * (o.fleeDir || 1) : 0;
    out.push({ ...base, back: o.back ?? base.back, turn: base.turn ?? (re === 'flee' ? 1 : (r() < 0.5 ? 0.4 : 0)), flip: base.flip ?? (re === 'flee' ? (o.fleeDir || 1) < 0 : r() < 0.5), expr: base.expr || FACE[re] || 'neutral', h, ...place(a, x + flee, y) });
  }
  out.forEach(p => person(c, 1, p));
}

// ------------------------------------------------------------------ comic effects
export function emote(c, x, y, kind, k = 1, s = 1) {           // pops over a head: '!', '?', 'anger', 'hearts', 'zzz', 'sweat', 'idea'
  if (k <= 0) return; const q = ease.back(clamp(k)); c.save(); c.translate(x, y); c.scale(q * s, q * s);
  if (kind === '!' || kind === '?') { c.font = '900 130px "Inter", sans-serif'; c.textAlign = 'center'; c.lineWidth = 12; c.strokeStyle = INK; c.strokeText(kind, 0, 0); c.fillStyle = kind === '!' ? PAL.coral : PAL.mustard; c.fillText(kind, 0, 0); }
  else if (kind === 'anger') { c.rotate(0.3); for (let i = 0; i < 4; i++) { c.save(); c.rotate(i * Math.PI / 2); c.beginPath(); c.moveTo(12, -12); c.quadraticCurveTo(30, -30, 46, -14); stroke(c, 1, 12, PAL.coral); c.restore(); } }
  else if (kind === 'hearts') { for (let i = 0; i < 3; i++) { c.save(); c.translate((i - 1) * 50, -i * 20); c.beginPath(); c.moveTo(0, 12); c.bezierCurveTo(-30, -10, -12, -30, 0, -14); c.bezierCurveTo(12, -30, 30, -10, 0, 12); fillStroke(c, 1, PAL.coral, LINE.inner); c.restore(); } }
  else if (kind === 'zzz') { c.font = '900 60px "Inter", sans-serif'; c.fillStyle = '#fff'; c.lineWidth = 8; c.strokeStyle = INK; ['z', 'Z', 'Z'].forEach((z, i) => { c.strokeText(z, i * 30, -i * 40); c.fillText(z, i * 30, -i * 40); }); }
  else if (kind === 'sweat') { c.beginPath(); c.moveTo(0, -30); c.quadraticCurveTo(24, 6, 0, 18); c.quadraticCurveTo(-24, 6, 0, -30); fillStroke(c, 1, '#9fd3ea', LINE.inner); }
  else if (kind === 'idea') { c.beginPath(); c.arc(0, -10, 40, 0, TAU); fillStroke(c, 1, '#ffe27a', LINE.inner); c.fillStyle = '#c9c3bb'; c.fillRect(-18, 28, 36, 22); for (let i = 0; i < 7; i++) { const a = -Math.PI + i * Math.PI / 6; c.beginPath(); c.moveTo(Math.cos(a) * 58, -10 + Math.sin(a) * 58); c.lineTo(Math.cos(a) * 80, -10 + Math.sin(a) * 80); stroke(c, 1, 6, PAL.mustard); } }
  c.restore();
}
export function dizzy(c, x, y, t, rr = 80) { for (let i = 0; i < 4; i++) { const a = t * 6 + i * TAU / 4; c.save(); c.translate(x + Math.cos(a) * rr, y + Math.sin(a) * rr * 0.35); c.beginPath(); for (let j = 0; j < 10; j++) { const q = j % 2 ? 7 : 18, b = j * Math.PI / 5; c.lineTo(Math.cos(b) * q, Math.sin(b) * q); } c.closePath(); fillStroke(c, 1, PAL.mustard, LINE.inner); c.restore(); } }
export function confetti(c, t, o = {}) { const r = rng(o.seed || 14), cols = o.cols || [PAL.coral, PAL.mustard, PAL.teal, '#fff']; for (let i = 0; i < (o.n || 70); i++) { const x0 = r() * W, sp = 120 + r() * 200, ph = r() * 6, y = ((r() * 2000 + t * sp) % 2000) - 40; c.save(); c.translate(x0 + Math.sin(t * 3 + ph) * 30, y); c.rotate(t * 4 + ph); c.fillStyle = cols[i % cols.length]; c.fillRect(-9, -5, 18, 10); c.restore(); } }
// pieces thrown from (x, y): k 0..1 since the impact; o: { n, seed, cols, spread, size, grav }
export function debris(c, x, y, k, o = {}) { if (k <= 0 || k >= 1) return; const r = rng(o.seed || 5), cols = o.cols || ['#8a6a4a', '#5a4632', '#c9b48a'];
  for (let i = 0; i < (o.n || 16); i++) { const a = -Math.PI / 2 + (r() - 0.5) * (o.spread || 2.4), v = 600 + r() * 900, s = (o.size || 22) * (0.5 + r()), tt = k * 1.2;
    const px = x + Math.cos(a) * v * tt, py = y + Math.sin(a) * v * tt + (o.grav || 1600) * tt * tt; c.save(); c.translate(px, py); c.rotate(tt * (r() - 0.5) * 20); c.globalAlpha = 1 - k * k; c.beginPath(); c.moveTo(-s, -s * 0.6); c.lineTo(s, -s * 0.3); c.lineTo(s * 0.5, s * 0.7); c.closePath(); fillStroke(c, 1, cols[i % cols.length], LINE.inner); c.restore(); } }
export function smoke(c, x, y, t, o = {}) { const r = rng(o.seed || 9); for (let i = 0; i < (o.n || 8); i++) { const ph = (t * (o.speed || 0.5) + i / (o.n || 8)) % 1, rr = 30 + ph * (o.size || 120); c.beginPath(); c.arc(x + Math.sin(ph * 5 + i) * 40 + ph * (o.drift || 60), y - ph * (o.rise || 500), rr, 0, TAU); c.fillStyle = `rgba(${o.rgb || '70,70,80'},${0.45 * (1 - ph)})`; c.fill(); } }
export function rain(c, t, k = 1, o = {}) { const r = rng(o.seed || 21); c.save(); c.strokeStyle = 'rgba(200,215,235,0.55)'; c.lineWidth = 4; c.beginPath(); for (let i = 0; i < 160 * k; i++) { const x = r() * (W + 300), y = (r() * H + t * (1500 + r() * 500)) % (H + 100) - 50; c.moveTo(x - y * 0.15, y); c.lineTo(x - y * 0.15 - 18, y + 60); } c.stroke(); c.restore(); }
export function snow(c, t, k = 1, o = {}) { const r = rng(o.seed || 22); c.fillStyle = 'rgba(255,255,255,0.85)'; for (let i = 0; i < 120 * k; i++) { const x = (r() * W + Math.sin(t + i) * 40) % W, y = (r() * H + t * (80 + r() * 120)) % H, s = 3 + r() * 7; c.beginPath(); c.arc(x, y, s, 0, TAU); c.fill(); } }
export function impactRings(c, x, y, k, col = '#fff') { if (k <= 0 || k >= 1) return; for (let i = 0; i < 3; i++) { const q = clamp(k * 1.4 - i * 0.15); if (q <= 0) continue; c.beginPath(); c.ellipse(x, y, 60 + q * 380, 20 + q * 110, 0, 0, TAU); stroke(c, 1, 14 * (1 - q), col); } }
// a label-free scale comparison bar row (honest scale: values drawn proportional): items [{v, col, label}]
export function compareBars(c, x, y, w, h, items, k = 1) { const mx = Math.max(...items.map(i => i.v)); items.forEach((it, i) => { const bw = w / items.length * 0.7, bx = x + i * w / items.length + bw * 0.2, bh = h * it.v / mx * ease.out(clamp(k * 1.3 - i * 0.15)); c.beginPath(); c.rect(bx, y - bh, bw, bh); fillStroke(c, 1, it.col || PAL.teal, LINE.inner); }); }
// blend two act() results (k 0..1): smooth pose changes instead of popping between poses
export function blend(a, b, k) { const q = ease.io(clamp(k)), pose = {}; for (const key of new Set([...Object.keys(a.pose), ...Object.keys(b.pose)])) { const x = a.pose[key] ?? (Array.isArray(b.pose[key]) ? [0.2, -0.15] : 0), y = b.pose[key] ?? (Array.isArray(x) ? [0.2, -0.15] : 0);
  pose[key] = Array.isArray(x) ? [lerp(x[0], y[0], q), lerp(x[1], y[1], q)] : lerp(x, y, q); } return { pose, dx: lerp(a.dx, b.dx, q), dy: lerp(a.dy, b.dy, q) }; }

// ------------------------------------------------------------------ two-person choreography (faces each other, never the viewer)
// duo(c, t, { a: specA, b: specB, x, y, gap, h, kind, k, seed, prop(c, x, y, k) }): A stands left facing right, B right facing left.
// kind: argue, whisper, handover, shove, handshake, conspire, accuse, plead. k 0..1 = progress of the beat (default from t).
export function duo(c, t, o) {
  const k = clamp(o.k ?? 0.5), gap = o.gap ?? 380, h = o.h || 720, x = o.x ?? 540, y = o.y ?? 1650, s = o.seed || 0;
  let A = act('idle', t, s), B = act('idle', t, s + 1), ea = 'neutral', eb = 'neutral', ax = x - gap / 2, bx = x + gap / 2, lean = 0;
  const K = o.kind || 'argue';
  if (K === 'argue') { const turnA = Math.sin(t * 2.2 + s) > 0; A = act(turnA ? 'shout' : 'point', t, s); B = act(turnA ? 'recoil' : 'shout', t, s + 1); ea = turnA ? 'furious' : 'rage'; eb = turnA ? 'shocked' : 'furious'; ax += 20 * Math.sin(t * 2.2); bx -= 20 * Math.sin(t * 2.2 + 1); }
  else if (K === 'whisper') { A = { pose: { armR: [1.9, 1.7], lean: 0.25, tilt: 0.15 }, dx: 0, dy: 10 }; B = act(k > 0.5 ? 'recoil' : 'idle', t, s); ea = 'scheming'; eb = k > 0.5 ? 'gasp' : 'calm'; ax = x - gap * 0.3; }
  else if (K === 'handover') { A = blend(act('idle', t), { pose: { armR: [1.55, -0.1] }, dx: 0, dy: 0 }, k * 3); B = blend(act('idle', t), { pose: { armR: [1.55, -0.1] }, dx: 0, dy: 0 }, k * 3 - 1); ea = 'smug'; eb = k > 0.7 ? 'shocked' : 'neutral'; }
  else if (K === 'shove') { A = blend(act('idle', t), { pose: { armL: [1.6, 0.1], armR: [1.6, 0.1], lean: 0.2 }, dx: 30, dy: 0 }, k * 4); B = blend(act('idle', t), act('flail', t, s), k * 3 - 0.3); bx += 260 * ease.out(clamp(k * 1.5 - 0.3)); ea = 'furious'; eb = 'panic'; }
  else if (K === 'handshake') { const pump = Math.sin(t * 14) * 0.12 * (k > 0.3 ? 1 : 0); A = { pose: { armR: [1.45 + pump, -0.2] }, dx: 0, dy: 0 }; B = { pose: { armR: [1.45 - pump, -0.2] }, dx: 0, dy: 0 }; ea = 'proud'; eb = o.ebHandshake || 'smug'; ax = x - gap * 0.38; bx = x + gap * 0.38; }
  else if (K === 'conspire') { A = { pose: { armR: [1.2, 1.4], lean: 0.18 }, dx: 0, dy: 15 }; B = { pose: { armR: [1.2, 1.4], lean: 0.18 }, dx: 0, dy: 15 }; ea = eb = 'scheming'; ax = x - gap * 0.32; bx = x + gap * 0.32; }
  else if (K === 'accuse') { A = act('point', t, s); B = act(k > 0.4 ? 'cower' : 'recoil', t, s + 1); ea = 'furious'; eb = 'sheepish'; }
  else if (K === 'plead') { A = act('plead', t, s); B = act('think', t, s + 1); ea = 'crying'; eb = 'deadpan'; }
  const pa = { turn: 0.85, expr: ea, ...o.a, h, ...place(A, ax, y) }, pb = { turn: 0.85, flip: true, expr: eb, ...o.b, h, ...place(B, bx, y) };
  if (o.bFirst) { person(c, 1, pb); person(c, 1, pa); } else { person(c, 1, pa); person(c, 1, pb); }
  if (o.prop && K === 'handover') { const hx = lerp(ax + h * 0.2, bx - h * 0.2, ease.io(clamp(k * 1.6 - 0.3))); o.prop(c, hx, y - h * 0.52, k); }
  return { ax, bx, headA: headOf({ ...pa, x: pa.x, y: pa.y }), headB: headOf({ ...pb }) };
}

// ------------------------------------------------------------------ timing tricks (shot option `time: lt -> local time`)
// freeze(at): the action stops at local time `at` (a comedic freeze-frame; pair with a record-scratch sfx and a stamp/label)
export const freeze = at => lt => Math.min(lt, at);
// slowmo(at, rate, dur): normal speed, then `rate` x speed from `at` for `dur` s, then normal again
export const slowmo = (at, rate = 0.25, dur = 1) => lt => lt < at ? lt : lt < at + dur ? at + (lt - at) * rate : at + dur * rate + (lt - at - dur);
// crash zoom: a fast punch-in from cam a to cam b over d seconds starting at local time at (use at most ~3 whole-frame impacts per film)
export const crashZoom = (a, b, lt, at = 0, d = 0.18) => camMove(a, b, (lt - at) / d, ease.in);
export { seg };
