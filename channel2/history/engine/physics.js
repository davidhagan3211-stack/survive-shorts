// Physics for physical comedy and destruction: closed-form, deterministic (any frame renders alone, no state), so
// the renderer can jump to any time. Everything is in screen px and seconds; g ~ 3200 px/s^2 reads as real at 1080 wide.
// Index and "when to use": engine/CAPABILITIES.md. Additions only.
import { INK, LINE, rng, fillStroke } from './style.js';
import { clamp } from './kit.js';

export const G = 3200;

// a thrown/dropped object: position at time t, bouncing on floorY with restitution e, sliding with friction mu.
// returns { x, y, rot, vy, landed, hits: [times of each bounce] } -> use hits for sfx + squash + dust
export function ballistic(t, o) {
  const { t0 = 0, x0, y0, vx = 0, vy = 0, g = G, floor = 1700, e = 0.45, mu = 0.6, spin = 6, maxBounces = 4 } = o;
  let tt = t - t0; if (tt <= 0) return { x: x0, y: y0, rot: 0, vy, landed: false, hits: [] };
  let x = x0, y = y0, ux = vx, uy = vy, tAbs = t0, hits = [], rot = 0;
  for (let b = 0; b <= maxBounces; b++) {
    const disc = uy * uy + 2 * g * (floor - y), th = (-uy + Math.sqrt(Math.max(0, disc))) / g;   // time to hit the floor
    if (tt < th) return { x: x + ux * tt, y: y + uy * tt + 0.5 * g * tt * tt, rot: rot + spin * tt * Math.sign(ux || 1), vy: uy + g * tt, landed: false, hits };
    x += ux * th; y = floor; rot += spin * th * Math.sign(ux || 1); tt -= th; tAbs += th; hits.push(+tAbs.toFixed(3));
    uy = -(uy + g * th) * e; ux *= mu; if (Math.abs(uy) < 140) break;
  }
  const slide = Math.min(tt, 0.35), sx = ux * (slide - slide * slide / 0.7);           // decelerating slide, then rest
  return { x: x + sx, y: floor, rot: rot + spin * 0.15 * Math.sign(ux || 1) * (1 - Math.exp(-tt * 6)), vy: 0, landed: true, hits };
}

// topple: an upright thing (tower, statue, person, domino) pivoting on its base; returns angle 0..target with a bounce,
// and `hit` = the impact time (sfx, shake, dust).
export function topple(t, at, o = {}) {
  const { dur = 0.9, to = Math.PI / 2, wobble = 0.12 } = o; const k = (t - at) / dur;
  if (k <= 0) return { a: 0, hit: at + dur, down: false };
  if (k < 1) return { a: to * k * k * k * (1 + 0.15 * (1 - k)), hit: at + dur, down: false };      // slow start, fast end
  const s = t - at - dur; return { a: to - Math.abs(Math.sin(s * 14)) * wobble * Math.exp(-s * 6) * Math.sign(to), hit: at + dur, down: true };
}
// domino chain: n pieces, each starts toppling when the previous one hits it
export function chain(t, at, n, o = {}) { const gap = o.gap ?? 0.18; return Array.from({ length: n }, (_, i) => topple(t, at + i * gap, o)); }

// pendulum / swinging sign / chandelier: damped angle
export const swing = (t, at, amp = 0.5, f = 1.4, damp = 0.8) => t < at ? 0 : amp * Math.sin((t - at) * f * Math.PI * 2) * Math.exp(-(t - at) * damp);
// jelly settle after an impact (scale for squash or a value to add): 0 when settled
export const wobble = (t, at, amp = 0.25, f = 9, damp = 5) => t < at ? 0 : amp * Math.sin((t - at) * f) * Math.exp(-(t - at) * damp);
// camera/screen shake that decays from each impact time in hits[]
export function impactShake(t, hits, amp = 22) { let s = 0; for (const h of hits) if (t >= h) s += amp * Math.exp(-(t - h) * 9); return [Math.sin(t * 71) * s, Math.cos(t * 53) * s * 0.7]; }

// slip on a banana peel / ice / soap: feet fly forward, body rotates back, lands flat. Returns { lean, dy, dx, hit }.
export function slip(t, at, o = {}) {
  const { dur = 0.55, dir = 1, h = 600 } = o, k = clamp((t - at) / dur);
  if (t < at) return { lean: 0, dy: 0, dx: 0, hit: at + dur };
  const up = Math.sin(k * Math.PI) * h * 0.35, rot = -(Math.PI / 2) * k * k;      // feet first, then the back hits
  return { lean: rot * dir, dy: -up, dx: dir * h * 0.25 * k, hit: at + dur, down: k >= 1 };
}

// shatter / explode / crumble: n fragments from (x, y) at time `at`, flying and settling on the floor.
// kind: 'glass' (shards, light), 'wood' (planks), 'stone' (chunks), 'paper' (flutter slowly), 'china' (white + blue)
const FR = { glass: ['#d6ecf5', '#b7dbe9', '#ffffff'], wood: ['#8a6a4a', '#6b4e33', '#a8825a'], stone: ['#9a9488', '#7d776b', '#b9b2a4'], paper: ['#f6efdc', '#efe3c2', '#ffffff'], china: ['#fbf8f0', '#3e5aa8', '#fbf8f0'] };
export function shatter(c, t, at, x, y, o = {}) {
  if (t < at) return; const kind = o.kind || 'stone', r = rng(o.seed || 17), n = o.n || 18, floor = o.floor ?? y + 200, sz = o.size || 34, cols = o.cols || FR[kind];
  const g = kind === 'paper' ? 600 : G, life = o.life ?? 3;
  for (let i = 0; i < n; i++) {
    const ang = -Math.PI / 2 + (r() - 0.5) * (o.spread ?? 2.6), sp = (o.power || 1) * (500 + r() * 900), s = sz * (0.4 + r() * 0.8);
    const p = ballistic(t, { t0: at, x0: x, y0: y, vx: Math.cos(ang) * sp * (kind === 'paper' ? 0.4 : 1), vy: Math.sin(ang) * sp * (kind === 'paper' ? 0.5 : 1), g, floor: floor + (r() - 0.5) * 30, e: kind === 'glass' ? 0.3 : 0.2, spin: (r() - 0.5) * 18 });
    const fade = clamp(1 - (t - at - life) / 0.6), flut = kind === 'paper' ? Math.sin((t - at) * 6 + i) * 30 : 0;
    if (fade <= 0) continue;
    c.save(); c.globalAlpha = fade; c.translate(p.x + flut, p.y); c.rotate(p.rot + i);
    c.beginPath();
    if (kind === 'wood') c.rect(-s, -s * 0.18, s * 2, s * 0.36);
    else if (kind === 'paper') c.rect(-s * 0.6, -s * 0.8, s * 1.2, s * 1.6);
    else { const m = kind === 'glass' ? 3 : 5; for (let j = 0; j < m; j++) { const a = j / m * Math.PI * 2, rr = s * (0.5 + r() * 0.5) * (kind === 'glass' && j === 0 ? 1.8 : 1); j ? c.lineTo(Math.cos(a) * rr, Math.sin(a) * rr) : c.moveTo(Math.cos(a) * rr, Math.sin(a) * rr); } c.closePath(); }
    fillStroke(c, 1, cols[i % cols.length], LINE.inner); c.restore();
  }
}

// collapse: a rectangle (wall, tower, cake, stack of crates) breaks into a grid of blocks that fall with gravity,
// lowest first last. draw(c, bx, by, bw, bh, i) paints one block (clip to its cell); default = flat colour + ink.
export function collapse(c, t, at, rect, o = {}) {
  const [x0, y0, w, h] = rect, cols = o.cols || 4, rows = o.rows || 6, r = rng(o.seed || 7), bw = w / cols, bh = h / rows, floor = o.floor ?? y0 + h;
  for (let j = 0; j < rows; j++) for (let i = 0; i < cols; i++) {
    const bx = x0 + i * bw, by = y0 + j * bh, delay = (j / rows) * 0.25 + r() * 0.08, dir = (i - cols / 2 + 0.5) / cols;
    const p = t < at + delay ? { x: bx, y: by, rot: 0 } : ballistic(t, { t0: at + delay, x0: bx, y0: by, vx: dir * (o.spread ?? 500) + (r() - 0.5) * 160, vy: -(r() * 300), floor: floor - bh * (0.5 + r() * 0.5) - (rows - 1 - j) * bh * 0.15, e: 0.25, spin: (r() - 0.5) * 5 });
    c.save(); c.translate(p.x + bw / 2, p.y + bh / 2); c.rotate(p.rot * 0.4);
    if (o.draw) o.draw(c, -bw / 2, -bh / 2, bw, bh, j * cols + i);
    else { c.beginPath(); c.rect(-bw / 2, -bh / 2, bw, bh); fillStroke(c, 1, (o.palette || ['#c9a27a', '#b48c63'])[(i + j) % 2], LINE.inner); }
    c.restore();
  }
}

// rope / chain between two points that sags and swings (cables, washing lines, ship rigging, a rope bridge)
export function rope(c, a, b, t, o = {}) {
  const sag = (o.sag ?? 80) + Math.sin(t * (o.f || 2)) * (o.sway ?? 12), mx = (a[0] + b[0]) / 2 + Math.sin(t * (o.f || 2) * 0.7) * (o.sway ?? 12);
  c.beginPath(); c.moveTo(a[0], a[1]); c.quadraticCurveTo(mx, (a[1] + b[1]) / 2 + sag * 2, b[0], b[1]);
  c.lineWidth = (o.w || 6) + LINE.inner * 2; c.strokeStyle = INK; c.stroke(); c.lineWidth = o.w || 6; c.strokeStyle = o.col || '#a8825a'; c.stroke();
}
