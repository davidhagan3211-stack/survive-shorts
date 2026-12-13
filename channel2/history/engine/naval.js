// Age-of-sail ships, frozen seas and the people on them (1600s-1850s): reusable for any naval story.
// manOfWar(): a big three-masted ship of the line with shrouds and ratlines, yards, furled or set sails, two gun
// decks, stern gallery, flag, and optional winter (snow on every yard, icicles, an ice collar at the waterline).
// Drawn facing right; flip with c.scale(-1, 1). Built to be shown HUGE (low camera, it towers over people).
// iceField(): perspective sea ice with snow drifts, sheen and cracks that grow from impact points.
// railCrew(): sailors leaning over a ship's rail, reacting. Index: engine/CAPABILITIES.md. Additions only.
import { INK, PAL, LINE, rng, fillStroke, stroke } from './style.js';
import { clamp, lerp, ease } from './kit.js';
import { head, hat } from './character.js';

const TAU = Math.PI * 2, W = 1080, H = 1920;
const FLAGS = { dutch: ['#c8323a', '#f4efe4', '#26357a'], france: ['#26357a', '#f4efe4', '#c8323a'], uk: null, spain: ['#c8323a', '#f2c94c', '#c8323a'], plain: ['#f4efe4'] };

export function shipFlag(c, x, y, w, kind, t, o = {}) {
  const cols = FLAGS[kind] || FLAGS.plain, h = w * 0.62, wave = (k) => Math.sin(t * 5 + k * 4) * w * 0.06 * k;
  c.save(); c.translate(x, y); const n = cols.length;
  for (let i = 0; i < n; i++) { c.beginPath(); const vertical = kind === 'france';
    if (vertical) { const x0 = i / n * w, x1 = (i + 1) / n * w; c.moveTo(x0, wave(x0 / w)); c.lineTo(x1, wave(x1 / w)); c.lineTo(x1, h + wave(x1 / w)); c.lineTo(x0, h + wave(x0 / w)); }
    else { const y0 = i / n * h, y1 = (i + 1) / n * h; c.moveTo(0, y0); for (let k = 0; k <= 6; k++) c.lineTo(k / 6 * w, y0 + wave(k / 6)); for (let k = 6; k >= 0; k--) c.lineTo(k / 6 * w, y1 + wave(k / 6)); }
    c.closePath(); c.fillStyle = cols[i]; c.fill(); }
  c.beginPath(); c.moveTo(0, 0); for (let k = 0; k <= 6; k++) c.lineTo(k / 6 * w, wave(k / 6)); for (let k = 6; k >= 0; k--) c.lineTo(k / 6 * w, h + wave(k / 6)); c.closePath(); stroke(c, 1, (o.lw || 3));
  c.restore();
}

// x, y = the waterline under the middle of the hull; L = hull length in px
export function manOfWar(c, t, x, y, L, o = {}) {
  const k = L / 1000, lw = Math.max(1.5, 5 * k), r = rng(o.seed || 3), wood = o.wood || '#6b4a32', dark = '#3a2a1e', band = o.band || '#e8c45a';
  const winter = !!o.winter, roll = o.frozen ? 0 : Math.sin(t * 1.2 + (o.seed || 0)) * 0.012, snowCol = '#f6f8fb';
  c.save(); c.translate(x, y); c.rotate(roll + (o.list || 0));
  const masts = [[-0.3, 0.95], [0.05, 1.08], [0.34, 0.9]], deckY = -0.17 * L;
  // shrouds + ratlines behind the sails
  for (const [mx, mh] of masts) { const top = -mh * L * 0.82;
    for (const sd of [-1, 1]) { c.beginPath(); for (let i = 0; i < 5; i++) { const bx = mx * L + sd * (0.03 + i * 0.012) * L; c.moveTo(bx, deckY); c.lineTo(mx * L + sd * 0.004 * L, top * 0.62); } stroke(c, 1, lw * 0.35, 'rgba(31,35,64,0.75)');
      c.beginPath(); for (let j = 1; j < 9; j++) { const yy = lerp(deckY, top * 0.62, j / 9), ww = lerp(0.075, 0.006, j / 9) * L; c.moveTo(mx * L + sd * 0.006 * L, yy); c.lineTo(mx * L + sd * ww, yy); } stroke(c, 1, lw * 0.25, 'rgba(31,35,64,0.55)'); } }
  // stays from bowsprit and between masts
  c.beginPath(); c.moveTo(0.72 * L, -0.24 * L); c.lineTo(0.34 * L, -0.9 * 0.82 * L); c.moveTo(0.34 * L, -0.9 * 0.82 * L); c.lineTo(0.05 * L, -1.08 * 0.82 * L); c.moveTo(0.05 * L, -0.5 * L); c.lineTo(-0.3 * L, -0.95 * 0.82 * L);
  c.moveTo(0.72 * L, -0.24 * L); c.lineTo(0.34 * L, -0.45 * L); stroke(c, 1, lw * 0.4, 'rgba(31,35,64,0.8)');
  // masts, yards, sails
  for (const [mi, [mx, mh]] of masts.entries()) { const top = -mh * L * 0.82;
    c.beginPath(); c.moveTo(mx * L, deckY); c.lineTo(mx * L, top); stroke(c, 1, lw * 3.2); stroke(c, 1, lw * 2, '#8a6a46');
    c.beginPath(); c.rect(mx * L - 0.018 * L, top * 0.6 - 0.01 * L, 0.036 * L, 0.02 * L); fillStroke(c, 1, '#8a6a46', lw * 0.6);   // fighting top
    const yards = [[0.3, 0.2], [0.52, 0.16], [0.72, 0.12], [0.88, 0.08]];
    for (const [yk, yw] of yards) { const yy = top * yk, ww = yw * L * (mi === 1 ? 1.1 : 1);
      if (o.sails === 'set') { c.beginPath(); c.moveTo(mx * L - ww, yy); c.lineTo(mx * L + ww, yy); c.quadraticCurveTo(mx * L + ww * 1.08 + Math.sin(t * 2) * 4, yy - top * 0.09, mx * L + ww * 1.02, yy - top * 0.18 * (yk < 0.5 ? 1 : 0.8));
        c.lineTo(mx * L - ww * 1.02, yy - top * 0.18 * (yk < 0.5 ? 1 : 0.8)); c.quadraticCurveTo(mx * L - ww * 0.95, yy - top * 0.09, mx * L - ww, yy); fillStroke(c, 1, '#efe7d2', lw * 0.8); }
      c.beginPath(); c.moveTo(mx * L - ww, yy); c.lineTo(mx * L + ww, yy); stroke(c, 1, lw * 1.6);
      if (o.sails !== 'set') { c.beginPath(); c.moveTo(mx * L - ww * 0.95, yy + lw * 0.8);                   // furled sail: a lumpy bundle under the yard
        for (let q = 0; q <= 8; q++) c.lineTo(mx * L - ww * 0.95 + q / 8 * ww * 1.9, yy + lw * (1.6 + (q % 2) * 1.1));
        c.lineTo(mx * L + ww * 0.95, yy + lw * 0.8); c.closePath(); fillStroke(c, 1, '#e6dcc4', lw * 0.5);
        for (let q = 1; q < 4; q++) { c.beginPath(); c.moveTo(mx * L - ww + q / 4 * ww * 2, yy); c.lineTo(mx * L - ww + q / 4 * ww * 2, yy + lw * 2.6); stroke(c, 1, lw * 0.35); } }
      if (winter) { c.beginPath(); c.moveTo(mx * L - ww * 0.9, yy - lw * 0.5); c.quadraticCurveTo(mx * L, yy - lw * 2.2, mx * L + ww * 0.9, yy - lw * 0.5); c.closePath(); c.fillStyle = snowCol; c.fill();
        for (let i = 0; i < 6; i++) { const ix = mx * L - ww + (i + 0.5) / 6 * ww * 2, il = (6 + r() * 14) * k * 3; c.beginPath(); c.moveTo(ix - 3 * k, yy + lw * 2.5); c.lineTo(ix, yy + lw * 2.5 + il); c.lineTo(ix + 3 * k, yy + lw * 2.5); c.fillStyle = '#dff1fb'; c.fill(); } } }
    if (mi === 2 && o.flag) shipFlag(c, mx * L, top - 0.02 * L, 0.14 * L, o.flag, t, { lw: lw * 0.7 });
  }
  // bowsprit
  c.beginPath(); c.moveTo(0.42 * L, -0.15 * L); c.lineTo(0.78 * L, -0.27 * L); stroke(c, 1, lw * 2.6); stroke(c, 1, lw * 1.6, '#8a6a46');
  // hull: sheer line rising to bow and stern castle
  const hull = () => { c.beginPath(); c.moveTo(-0.5 * L, -0.27 * L); c.lineTo(-0.36 * L, -0.25 * L); c.quadraticCurveTo(0.05 * L, -0.15 * L, 0.38 * L, -0.19 * L); c.lineTo(0.46 * L, -0.22 * L);
    c.quadraticCurveTo(0.52 * L, -0.08 * L, 0.42 * L, 0.04 * L); c.lineTo(-0.42 * L, 0.04 * L); c.quadraticCurveTo(-0.52 * L, -0.1 * L, -0.5 * L, -0.27 * L); c.closePath(); };
  hull(); fillStroke(c, 1, wood, lw * 1.4);
  c.save(); hull(); c.clip();
  for (const [yy, hh] of [[-0.135, 0.028], [-0.075, 0.028]]) { c.fillStyle = band; c.fillRect(-0.6 * L, yy * L, 1.2 * L, hh * L);
    for (let i = 0; i < 13; i++) { const gx = -0.38 * L + i * 0.062 * L; c.fillStyle = dark; c.fillRect(gx, (yy + 0.004) * L, 0.022 * L, 0.02 * L); } }
  c.strokeStyle = 'rgba(31,35,64,0.25)'; c.lineWidth = lw * 0.4; for (let i = 1; i < 9; i++) { c.beginPath(); c.moveTo(-0.6 * L, (-0.3 + i * 0.04) * L); c.lineTo(0.6 * L, (-0.3 + i * 0.04) * L); c.stroke(); }
  c.fillStyle = 'rgba(31,35,64,0.18)'; c.fillRect(-0.6 * L, -0.02 * L, 1.2 * L, 0.08 * L);
  c.restore(); hull(); stroke(c, 1, lw * 1.4);
  for (let i = 0; i < 4; i++) { c.beginPath(); c.rect(-0.49 * L + i * 0.025 * L, -0.245 * L, 0.018 * L, 0.03 * L); fillStroke(c, 1, '#f2d27a', lw * 0.5); }   // stern windows
  c.beginPath(); c.moveTo(0.46 * L, -0.22 * L); c.quadraticCurveTo(0.5 * L, -0.27 * L, 0.48 * L, -0.31 * L); stroke(c, 1, lw * 2, band);       // figurehead scroll
  if (winter) { c.beginPath(); c.moveTo(-0.5 * L, -0.27 * L); c.lineTo(-0.36 * L, -0.25 * L); c.quadraticCurveTo(0.05 * L, -0.15 * L, 0.38 * L, -0.19 * L); c.lineTo(0.46 * L, -0.22 * L); c.lineWidth = lw * 2.4; c.strokeStyle = snowCol; c.stroke();
    for (let i = 0; i < 18; i++) { const ix = lerp(-0.45, 0.42, i / 17) * L, iy = (-0.215 + Math.abs(i / 17 - 0.45) * 0.07) * L, il = (10 + r() * 24) * k * 2.4; c.beginPath(); c.moveTo(ix - 4 * k, iy); c.lineTo(ix, iy + il); c.lineTo(ix + 4 * k, iy); c.fillStyle = '#dff1fb'; c.fill(); } }
  if (o.frozen) { c.beginPath(); c.ellipse(0, 0.03 * L, 0.6 * L, 0.06 * L, 0, 0, TAU); c.fillStyle = 'rgba(232,242,248,0.95)'; c.fill(); stroke(c, 1, lw * 0.6, 'rgba(31,35,64,0.35)');
    for (let i = 0; i < 9; i++) { const a = r() * Math.PI; c.beginPath(); c.moveTo(Math.cos(a) * 0.45 * L, 0.03 * L + Math.sin(a) * 0.02 * L); c.lineTo(Math.cos(a) * 0.62 * L, 0.03 * L + Math.sin(a) * 0.07 * L); stroke(c, 1, lw * 0.4, 'rgba(90,120,150,0.6)'); } }
  if (o.crew) o.crew(c, { deckY: -0.2 * L, rail: [-0.36 * L, 0.38 * L], L });
  c.restore();
}

// perspective sea ice from horizon y0 to the bottom; cracks = [{ x, y, at, len, n, seed }] grow from impact times
export function iceField(c, t, o = {}) {
  const y0 = o.y0 ?? 900, r = rng(o.seed || 5), g = c.createLinearGradient(0, y0, 0, H);
  g.addColorStop(0, o.far || '#d7e5ee'); g.addColorStop(0.5, o.mid || '#c4d9e6'); g.addColorStop(1, o.near || '#e9f2f7'); c.fillStyle = g; c.fillRect(-400, y0, W + 800, H - y0 + 400);
  c.strokeStyle = 'rgba(255,255,255,0.7)'; c.lineWidth = 3; for (let i = 0; i < 14; i++) { const yy = y0 + Math.pow(r(), 1.6) * (H - y0), w = 60 + (yy - y0) * 0.6; c.beginPath(); c.moveTo(r() * W - w / 2, yy); c.lineTo(r() * W, yy); c.stroke(); }  // sheen
  if (o.shore !== false) { const sr = rng((o.seed || 5) + 1); c.fillStyle = o.shoreCol || '#aab6c4'; c.beginPath(); c.moveTo(-400, y0 + 4);      // far shore / dunes on the horizon
    for (let x = -400; x <= W + 400; x += 60) c.lineTo(x, y0 - 6 - sr() * 22); c.lineTo(W + 400, y0 + 4); c.closePath(); c.fill(); c.fillStyle = 'rgba(255,255,255,0.5)'; c.fillRect(-400, y0, W + 800, 6); }
  for (let i = 0; i < (o.drifts ?? 9); i++) { const yy = y0 + Math.pow(r(), 1.4) * (H - y0), s = 0.3 + (yy - y0) / (H - y0) * 1.4, xx = r() * W; c.beginPath(); c.ellipse(xx, yy, 140 * s, 26 * s, 0, Math.PI, TAU); c.fillStyle = '#f8fbfd'; c.fill(); c.lineWidth = 2; c.strokeStyle = 'rgba(120,150,175,0.35)'; c.stroke(); }
  for (const cr of o.cracks || []) crack(c, t, cr);
}
export function crack(c, t, cr) {
  const k = clamp((t - cr.at) / (cr.dur || 0.35)); if (k <= 0) return; const r = rng(cr.seed || 11), n = cr.n || 7, len = cr.len || 380;
  c.save(); c.lineJoin = 'miter';
  for (let i = 0; i < n; i++) { let a = (i / n) * TAU + r() * 0.5, px = cr.x, py = cr.y; const segs = 5;
    c.beginPath(); c.moveTo(px, py);
    for (let s = 1; s <= segs * k; s++) { a += (r() - 0.5) * 0.7; const sl = len / segs * (0.6 + r() * 0.6); px += Math.cos(a) * sl; py += Math.sin(a) * sl * (cr.flat ?? 0.35); c.lineTo(px, py); }
    c.lineWidth = 7; c.strokeStyle = 'rgba(40,70,100,0.75)'; c.stroke(); c.lineWidth = 2.5; c.strokeStyle = '#ffffff'; c.stroke(); }
  if (k < 1) for (let i = 0; i < 10; i++) { const a = -Math.PI * r(), d = k * (60 + r() * 140); c.beginPath(); c.moveTo(cr.x + Math.cos(a) * d, cr.y + Math.sin(a) * d * 1.4); c.lineTo(cr.x + Math.cos(a) * d + 10, cr.y + Math.sin(a) * d * 1.4 - 14); c.lineTo(cr.x + Math.cos(a) * d + 16, cr.y + Math.sin(a) * d * 1.4); c.closePath(); fillStroke(c, 1, '#e3f3fb', 2); }
  c.restore();
}

// sailors leaning over a rail from x0 to x1 at y (rail top): heads, shoulders, arms on the rail. react(i) ->
// { expr, pose: 'lean'|'point'|'scope'|'scratch'|'shout', look: [gx, gy] }. Use inside manOfWar({ crew }) or alone.
const SKINS = PAL.skins;
export function railCrew(c, t, x0, x1, y, o = {}) {
  const n = o.n || 6, s = o.s || 1, r = rng(o.seed || 9), hats = o.hats || ['round', 'bicorne', 'slouch', null, 'round', 'kepi'], cols = o.cols || ['#2c3d6b', '#f4efe4', '#8a3a3a', '#2c3d6b', '#d9cfb5', '#3e5a4a'];
  for (let i = 0; i < n; i++) { const x = lerp(x0, x1, (i + 0.5) / n) + (r() - 0.5) * 30 * s, re = (o.react ? o.react(i, t) : {}) || {}, R = 46 * s * (0.9 + r() * 0.2), lean = re.pose === 'lean' ? 0.25 : re.pose === 'shout' ? 0.12 : 0.05;
    const bob = Math.sin(t * 3 + i) * 3 * s, hx = x + lean * 60 * s, hy = y - R * 1.5 + bob;
    c.beginPath(); c.ellipse(x, y - R * 0.2, R * 1.15, R * 0.9, 0, Math.PI, TAU); fillStroke(c, 1, cols[i % cols.length], LINE.main * 0.8);   // shoulders
    c.save(); c.translate(hx, hy); c.rotate(lean * 0.6 + (re.tilt || 0)); head(c, 1, R, SKINS[Math.floor(r() * 4)], re.expr || 'neutral', re.look || [0, 0.3], { turn: re.turn || 0 });
    const hk = hats[i % hats.length]; if (hk) hat(c, 1, R, hk, PAL.hair[Math.floor(r() * 3)]); c.restore();
    const arm = (ax, ay, bx, by) => { c.beginPath(); c.moveTo(ax, ay); c.lineTo(bx, by); c.lineCap = 'round'; c.lineWidth = 22 * s + LINE.main * 2; c.strokeStyle = INK; c.stroke(); c.lineWidth = 22 * s; c.strokeStyle = cols[i % cols.length]; c.stroke();
      c.beginPath(); c.arc(bx, by, 13 * s, 0, TAU); fillStroke(c, 1, SKINS[1], LINE.inner); };
    if (re.pose === 'point') arm(x + R * 0.6, y - R * 0.5, x + R * 2.4, y - R * 1.9);
    else if (re.pose === 'scope') { arm(x + R * 0.4, y - R * 0.3, hx + R * 0.7, hy + R * 0.1); c.save(); c.translate(hx + R * 0.7, hy - R * 0.05); c.rotate(-0.2); c.beginPath(); c.rect(0, -10 * s, R * 1.6, 20 * s); fillStroke(c, 1, '#c9a24a', LINE.inner); c.restore(); }
    else if (re.pose === 'scratch') arm(x - R * 0.6, y - R * 0.4, hx - R * 0.5, hy - R * 0.9);
    else if (re.pose === 'shout') arm(x - R * 0.6, y - R * 0.4, hx - R * 1.2, hy + R * 0.2);
    else { arm(x - R * 0.7, y - R * 0.4, x - R * 0.9, y + 4); arm(x + R * 0.7, y - R * 0.4, x + R * 0.9, y + 4); }
  }
  c.beginPath(); c.rect(x0 - 40 * s, y, x1 - x0 + 80 * s, 26 * s); fillStroke(c, 1, '#7a5a3c', LINE.main * 0.8);
  if (o.snow) { c.beginPath(); c.ellipse((x0 + x1) / 2, y + 2, (x1 - x0) / 2 + 40 * s, 10 * s, 0, Math.PI, TAU); c.fillStyle = '#f6f8fb'; c.fill(); }
}
