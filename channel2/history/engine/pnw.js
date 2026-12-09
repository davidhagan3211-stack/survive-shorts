// Pacific Northwest, 1850s-70s (Pig War set, 2026-12-09): a pig character, steam warships, field cannon, flags,
// conifer forest, snowy peaks, a settler's cabin and potato patch, army camps, and three interiors (admiral's cabin,
// governor's office, a palace study). Channel style; reusable for any 19th-century coast/frontier story.
import { INK, PAL, LINE, stroke, fillStroke, rng } from './style.js';
import { EXPR, eye, brow } from './character.js';
import { cached, blit, plane, mix, ridge, cloud } from './sets.js';

// ---------------------------------------------------------------- the pig (black, white socks, pink snout)
export function pig(c, u, p) {
  const h = p.h * u, f = p.flip ? -1 : 1, e = { ...EXPR[p.expr || 'neutral'], _skin: '#3a3440' }, ph = (p.ph || 0) * Math.PI * 2, run = p.gait === 'run' ? 1 : p.gait === 'walk' ? 0.5 : 0;
  if (!p.ghost) { c.beginPath(); c.ellipse(p.x, p.y, h * 0.55, h * 0.06, 0, 0, 7); c.fillStyle = 'rgba(31,35,64,0.22)'; c.fill(); }
  c.save(); c.translate(p.x, p.y - Math.abs(Math.sin(ph)) * h * 0.06 * run); c.scale(f, 1); c.rotate(p.lean || 0); if (p.ghost) c.globalAlpha = 0.85;
  const body = p.ghost ? '#f4f0fa' : '#2e2a33';
  if (p.wings) for (const k of [0, 1]) { c.save(); c.translate(-h * 0.1, -h * 0.75); c.rotate(-0.5 - Math.sin(p.ph * 6.28 * 3) * 0.4 - k * 0.2); c.beginPath(); c.ellipse(-h * 0.25, -h * 0.1, h * 0.3, h * 0.14, 0.3, 0, 7); fillStroke(c, u, '#ffffff'); c.restore(); }
  for (const [lx, off] of [[-0.32, 0], [-0.18, Math.PI], [0.22, Math.PI], [0.36, 0]]) { const a = Math.sin(ph + off) * 0.5 * run; c.save(); c.translate(lx * h, -h * 0.3); c.rotate(a);
    c.beginPath(); c.roundRect(-h * 0.05, 0, h * 0.1, h * 0.3, h * 0.04); fillStroke(c, u, body); c.beginPath(); c.roundRect(-h * 0.055, h * 0.22, h * 0.11, h * 0.09, h * 0.03); fillStroke(c, u, p.ghost ? '#fff' : '#f3ece4', LINE.inner); c.restore(); }
  c.beginPath(); c.ellipse(0, -h * 0.5, h * 0.52, h * 0.32, 0, 0, 7); fillStroke(c, u, body);
  c.beginPath(); c.ellipse(-h * 0.05, -h * 0.62, h * 0.35, h * 0.1, 0, 0, 7); c.fillStyle = 'rgba(255,255,255,0.1)'; c.fill();
  c.beginPath(); c.moveTo(-h * 0.52, -h * 0.55); c.bezierCurveTo(-h * 0.7, -h * 0.75, -h * 0.55, -h * 0.85, -h * 0.65, -h * 0.68 + Math.sin(ph * 2) * h * 0.03); stroke(c, u, LINE.main * 0.9, INK);
  c.save(); c.translate(h * 0.48, -h * 0.62); c.rotate(p.tilt || 0); const R = h * 0.26;
  c.beginPath(); c.ellipse(0, 0, R, R * 0.9, 0, 0, 7); fillStroke(c, u, body);
  for (const sd of [-1, 1]) { c.beginPath(); c.moveTo(sd * R * 0.2 - R * 0.2, -R * 0.75); c.quadraticCurveTo(sd * R * 0.6, -R * 1.5, sd * R * 0.9 + R * 0.1, -R * 0.4); c.closePath(); fillStroke(c, u, body, LINE.inner); }
  const chew = p.chew ? Math.abs(Math.sin(p.chew * 14)) * R * 0.08 : 0;
  c.beginPath(); c.ellipse(R * 0.7, R * 0.25 + chew, R * 0.42, R * 0.32, 0, 0, 7); fillStroke(c, u, '#e8a0a8');
  for (const sd of [-1, 1]) { c.beginPath(); c.ellipse(R * 0.7 + sd * R * 0.13, R * 0.25 + chew, R * 0.06, R * 0.1, 0, 0, 7); c.fillStyle = '#7a3a48'; c.fill(); }
  for (const sd of [-1, 1]) { eye(c, u, sd * R * 0.32 + R * 0.05, -R * 0.15, R * 0.22, e, sd, p.gaze || [0.4, 0]); brow(c, u, sd * R * 0.32 + R * 0.05, -R * 0.15, R * 0.22, e.brow[0], e.brow[1], sd); }
  if (p.potato) { c.beginPath(); c.ellipse(R * 1.15, R * 0.55 + chew, R * 0.3, R * 0.2, 0.3, 0, 7); fillStroke(c, u, '#c9a26b', LINE.inner); }
  if (p.tag) { c.beginPath(); c.rect(-R * 0.75, -R * 0.7, R * 0.35, R * 0.25); fillStroke(c, u, '#e2b84a', LINE.inner * 0.8); }
  c.restore();
  if (p.halo) { c.beginPath(); c.ellipse(h * 0.5, -h * 1.05, h * 0.22, h * 0.06, 0, 0, 7); c.lineWidth = h * 0.04; c.strokeStyle = '#f6d365'; c.stroke(); }
  c.restore();
}

// ---------------------------------------------------------------- flags (1859: 32-star US flag simplified; Union flag)
export function flag(c, u, x, y, w, kind, t = 0, pole = true) {
  const hgt = w * 0.55, N = 12;
  if (pole) { c.beginPath(); c.moveTo(x, y); c.lineTo(x, y + w * 1.6); stroke(c, u, Math.max(3, w * 0.06) + 4); stroke(c, u, Math.max(3, w * 0.06), '#d9c9a8'); }
  const wv = (k) => Math.sin(t * 6 - k * 4) * hgt * 0.08 * k;
  const draw = () => { if (kind === 'us') { for (let i = 0; i < 13; i++) { c.fillStyle = i % 2 ? '#fff' : '#c8323a'; c.fillRect(x, y + i * hgt / 13, w, hgt / 13 + 1); }
      c.fillStyle = '#2c3d6b'; c.fillRect(x, y, w * 0.42, hgt * 0.54); c.fillStyle = '#fff'; for (let i = 0; i < 4; i++) for (let j = 0; j < 6; j++) { c.beginPath(); c.arc(x + w * 0.04 + j * w * 0.065, y + hgt * 0.07 + i * hgt * 0.12, w * 0.013, 0, 7); c.fill(); } }
    else { c.fillStyle = '#26357a'; c.fillRect(x, y, w, hgt); c.save(); c.beginPath(); c.rect(x, y, w, hgt); c.clip();
      for (const [a, b, col, lw] of [[[x, y], [x + w, y + hgt], '#fff', hgt * 0.2], [[x + w, y], [x, y + hgt], '#fff', hgt * 0.2], [[x, y], [x + w, y + hgt], '#c8323a', hgt * 0.07], [[x + w, y], [x, y + hgt], '#c8323a', hgt * 0.07]]) { c.beginPath(); c.moveTo(...a); c.lineTo(...b); c.lineWidth = lw; c.strokeStyle = col; c.stroke(); }
      c.fillStyle = '#fff'; c.fillRect(x + w * 0.42, y, w * 0.16, hgt); c.fillRect(x, y + hgt * 0.36, w, hgt * 0.28); c.fillStyle = '#c8323a'; c.fillRect(x + w * 0.46, y, w * 0.08, hgt); c.fillRect(x, y + hgt * 0.43, w, hgt * 0.14); c.restore(); } };
  // wave by drawing the flag in vertical slices offset by a sine
  c.save(); for (let k = 0; k < N; k++) { c.save(); c.beginPath(); c.rect(x + k * w / N, y - hgt, w / N + 1, hgt * 3); c.clip(); c.translate(0, wv(k / N)); draw(); c.restore(); }
  c.beginPath(); c.moveTo(x, y); for (let k = 0; k <= N; k++) c.lineTo(x + k * w / N, y + wv(k / N)); for (let k = N; k >= 0; k--) c.lineTo(x + k * w / N, y + hgt + wv(k / N)); c.closePath(); stroke(c, u, Math.max(2, w / 40)); c.restore();
}

// ---------------------------------------------------------------- ships and guns
export function warship(c, u, x, y, L, t = 0, o = {}) {   // steam-and-sail warship of the 1850s, facing right
  const roll = Math.sin(t * 1.3 + (o.seed || 0)) * 0.015, bob = Math.sin(t * 1.7 + (o.seed || 0)) * L * 0.006, k = L / 1000, lw = Math.max(2, 7 * k);
  c.save(); c.translate(x, y + bob); c.rotate(roll);
  for (const mx of [-0.3, 0.05, 0.36]) { c.beginPath(); c.moveTo(mx * L, -L * 0.09); c.lineTo(mx * L, -L * 0.62); stroke(c, u, lw * 2.2); stroke(c, u, lw * 1.2, '#8a6a46');
    for (const [yy, ww] of [[-0.25, 0.17], [-0.4, 0.13], [-0.53, 0.09]]) { c.beginPath(); c.moveTo(mx * L - ww * L, yy * L); c.lineTo(mx * L + ww * L, yy * L); stroke(c, u, lw * 1.2); c.beginPath(); c.ellipse(mx * L, yy * L + L * 0.012, ww * L * 0.95, L * 0.018, 0, 0, 7); fillStroke(c, u, '#f1ead8', lw * 0.6); } }
  c.beginPath(); c.moveTo(0.42 * L, -L * 0.1); c.lineTo(0.66 * L, -L * 0.2); stroke(c, u, lw * 1.4, '#8a6a46');
  if (o.funnel !== false) { c.beginPath(); c.rect(-0.1 * L, -L * 0.26, L * 0.07, L * 0.18); fillStroke(c, u, '#2a2a30', lw); for (let i = 0; i < 4; i++) { const s = (t * 0.5 + i / 4) % 1; c.beginPath(); c.arc(-0.065 * L - s * L * 0.25, -L * (0.3 + s * 0.25), L * (0.03 + s * 0.05), 0, 7); c.fillStyle = `rgba(90,90,100,${0.5 * (1 - s)})`; c.fill(); } }
  c.beginPath(); c.moveTo(-0.5 * L, -L * 0.1); c.lineTo(0.48 * L, -L * 0.1); c.quadraticCurveTo(0.56 * L, -L * 0.07, 0.5 * L, L * 0.02); c.lineTo(-0.44 * L, L * 0.03); c.quadraticCurveTo(-0.52 * L, -L * 0.02, -0.5 * L, -L * 0.1); c.closePath(); fillStroke(c, u, '#1f1d24', lw);
  c.fillStyle = '#f1ead8'; c.fillRect(-0.48 * L, -L * 0.065, 0.95 * L, L * 0.028);
  for (let i = 0; i < 11; i++) { const gx = -0.42 * L + i * 0.08 * L; c.fillStyle = '#1f1d24'; c.fillRect(gx, -L * 0.062, L * 0.025, L * 0.022); if (o.guns) { c.beginPath(); c.rect(gx + L * 0.005, -L * 0.056, -0, L * 0.01); c.fillRect(gx + L * 0.002, -L * 0.058 + L * 0.03 * 0, L * 0.02, L * 0.015); c.fillStyle = '#2a2a30'; c.fillRect(gx + L * 0.004, -L * 0.045, L * 0.016, L * 0.03 * (o.guns)); } }
  if (o.ensign !== false) flag(c, u, -0.5 * L - L * 0.1, -L * 0.24, L * 0.1, 'uk', t, false);
  c.restore();
}
export function cannon(c, u, x, y, s = 1, rot = -0.15, recoil = 0) { c.save(); c.translate(x - recoil * 40 * s, y); c.scale(s, s);
  c.save(); c.rotate(rot); c.beginPath(); c.moveTo(-60, -22); c.lineTo(150, -14); c.lineTo(150, 14); c.lineTo(-60, 22); c.closePath(); fillStroke(c, 1 / s, '#a8793a'); c.beginPath(); c.arc(-62, 0, 24, 0, 7); fillStroke(c, 1 / s, '#a8793a'); c.beginPath(); c.rect(140, -18, 16, 36); fillStroke(c, 1 / s, '#8a5f2a'); c.restore();
  c.beginPath(); c.moveTo(-20, 10); c.lineTo(-160, 70); c.lineTo(-150, 84); c.lineTo(20, 30); c.closePath(); fillStroke(c, 1 / s, '#6e4a2c');
  c.beginPath(); c.arc(0, 40, 52, 0, 7); fillStroke(c, 1 / s, '#7a5534'); c.beginPath(); c.arc(0, 40, 14, 0, 7); fillStroke(c, 1 / s, '#3a2a1e'); for (let i = 0; i < 6; i++) { const a = i * Math.PI / 3; c.beginPath(); c.moveTo(Math.cos(a) * 14, 40 + Math.sin(a) * 14); c.lineTo(Math.cos(a) * 48, 40 + Math.sin(a) * 48); stroke(c, 1 / s, 5); } c.restore(); }

// ---------------------------------------------------------------- scenery
export function conifer(c, x, y, h, col = '#2f5d4a', haze = 0, sky = '#cfe3ea', seed = 1) { const r = rng(seed), k = v => mix(v, sky, haze), lw = Math.max(1.5, h / 90);
  c.beginPath(); c.rect(x - h * 0.03, y - h * 0.2, h * 0.06, h * 0.2); c.fillStyle = k('#5a3e2b'); c.fill();
  for (let i = 0; i < 6; i++) { const ty = y - h * (0.12 + i * 0.15), w = h * (0.32 - i * 0.045) * (0.9 + r() * 0.2); c.beginPath(); c.moveTo(x - w, ty); c.quadraticCurveTo(x - w * 0.4, ty - h * 0.08, x, ty - h * 0.26); c.quadraticCurveTo(x + w * 0.4, ty - h * 0.08, x + w, ty); c.quadraticCurveTo(x, ty - h * 0.04, x - w, ty); c.closePath();
    c.fillStyle = k(i % 2 ? col : mix(col, '#000000', 0.12)); c.fill(); c.lineWidth = lw; c.strokeStyle = k(INK); c.stroke(); } }
export function snowPeak(c, x, y, w, h, haze = 0.4, sky = '#cfe3ea') { c.beginPath(); c.moveTo(x - w / 2, y); c.lineTo(x - w * 0.08, y - h); c.lineTo(x + w * 0.05, y - h * 0.94); c.lineTo(x + w / 2, y); c.closePath(); c.fillStyle = mix('#7f8fa6', sky, haze); c.fill();
  c.beginPath(); c.moveTo(x - w * 0.24, y - h * 0.55); c.lineTo(x - w * 0.08, y - h); c.lineTo(x + w * 0.05, y - h * 0.94); c.lineTo(x + w * 0.2, y - h * 0.58); c.lineTo(x + w * 0.06, y - h * 0.64); c.lineTo(x - w * 0.04, y - h * 0.54); c.lineTo(x - w * 0.12, y - h * 0.62); c.closePath(); c.fillStyle = mix('#ffffff', sky, haze * 0.4); c.fill(); }
export function logCabin(c, x, y, s = 1, doorOpen = 0) { c.save(); c.translate(x, y); c.scale(s, s); const u = 1 / s;
  c.beginPath(); c.moveTo(-330, -260); c.lineTo(0, -470); c.lineTo(330, -260); c.closePath(); fillStroke(c, u, '#6e5238'); for (let i = 1; i < 6; i++) { c.beginPath(); c.moveTo(-330 + i * 55, -260 - i * 35); c.lineTo(330 - i * 55, -260 - i * 35); stroke(c, u, 3, 'rgba(31,35,64,0.3)'); }
  c.beginPath(); c.rect(-300, -270, 600, 270); fillStroke(c, u, '#9a6b42'); for (let i = 0; i < 9; i++) { c.beginPath(); c.roundRect(-310, -270 + i * 30, 620, 30, 14); fillStroke(c, u, i % 2 ? '#a8764a' : '#9a6b42', 3); }
  c.beginPath(); c.rect(-220, -200, 110, 90); fillStroke(c, u, '#f2c96a'); c.beginPath(); c.moveTo(-165, -200); c.lineTo(-165, -110); c.moveTo(-220, -155); c.lineTo(-110, -155); stroke(c, u, 5);
  c.beginPath(); c.rect(40, -200, 120, 200); fillStroke(c, u, '#2a1e14'); c.save(); c.translate(40, -200); c.scale(1 - doorOpen * 0.8, 1); c.beginPath(); c.rect(0, 0, 120, 200); fillStroke(c, u / (1 - doorOpen * 0.8 || 1), '#6e4a2c'); c.restore();
  c.beginPath(); c.rect(180, -520, 60, 150); fillStroke(c, u, '#8a7a6a'); c.restore(); }
export function railFence(c, x0, x1, y, h) { for (let x = x0, i = 0; x < x1; x += h * 1.4, i++) { const zx = x + (i % 2 ? h * 0.2 : 0); c.beginPath(); c.moveTo(zx, y); c.lineTo(zx + h * 0.1, y - h); stroke(c, 1, Math.max(3, h / 14) + 4); stroke(c, 1, Math.max(3, h / 14), '#8a6a46');
  for (const k of [0.3, 0.6, 0.9]) { c.beginPath(); c.moveTo(zx, y - h * k); c.lineTo(zx + h * 1.4, y - h * k + (i % 2 ? -h * 0.08 : h * 0.08)); stroke(c, 1, Math.max(3, h / 12) + 4); stroke(c, 1, Math.max(3, h / 12), '#9e7c52'); } } }
export function potatoPatch(c, x0, x1, y, rows = 3, eaten = 0, t = 0) { const r = rng(5); for (let j = 0; j < rows; j++) for (let x = x0 + j * 30; x < x1; x += 120) { const yy = y + j * 70, gone = r() < eaten;
  c.beginPath(); c.ellipse(x, yy, 60, 22, 0, Math.PI, 0); fillStroke(c, 1, '#6b4a30', 4);
  if (gone) { c.beginPath(); c.ellipse(x, yy - 4, 26, 10, 0, 0, 7); c.fillStyle = '#3e2a1c'; c.fill(); continue; }
  for (let k = 0; k < 5; k++) { const a = -2.4 + k * 0.45 + Math.sin(t * 2 + x) * 0.05; c.beginPath(); c.ellipse(x + Math.cos(a) * 30, yy - 20 + Math.sin(a) * 30, 18, 9, a, 0, 7); fillStroke(c, 1, k % 2 ? '#5f8a3a' : '#6f9a46', 3); } } }
export function potato(c, x, y, s = 30, rot = 0) { c.save(); c.translate(x, y); c.rotate(rot); c.beginPath(); c.ellipse(0, 0, s, s * 0.7, 0, 0, 7); fillStroke(c, 1, '#c9a26b', Math.max(2, s / 8)); for (const [dx, dy] of [[-0.3, -0.2], [0.3, 0.1], [0, 0.3]]) { c.beginPath(); c.arc(dx * s, dy * s, s * 0.06, 0, 7); c.fillStyle = '#8a6a46'; c.fill(); } c.restore(); }
export function wedgeTent(c, x, y, h, col = '#efe8d6') { c.beginPath(); c.moveTo(x - h * 0.7, y); c.lineTo(x - h * 0.2, y - h); c.lineTo(x + h * 0.5, y - h * 0.95); c.lineTo(x + h * 0.9, y); c.closePath(); fillStroke(c, 1, col, Math.max(2, h / 50));
  c.beginPath(); c.moveTo(x - h * 0.7, y); c.lineTo(x - h * 0.2, y - h); c.lineTo(x + h * 0.05, y); c.closePath(); fillStroke(c, 1, mix(col, '#000000', 0.12), Math.max(2, h / 50)); c.beginPath(); c.moveTo(x - h * 0.2, y - h); c.lineTo(x - h * 0.28, y); c.lineTo(x - h * 0.1, y); c.closePath(); c.fillStyle = '#3b3530'; c.fill(); }

// ---------------------------------------------------------------- backdrop: island meadow by the strait
export function pnw(key, o = {}) {
  const Wd = o.w || 2600, sky0 = o.sky0 || '#8fc3dc', sky1 = o.sky1 || '#e8f1ea', hz = o.horizon || 930;
  const sky = cached(key + 's', Wd, 1920, c => { const g = c.createLinearGradient(0, 0, 0, hz); g.addColorStop(0, sky0); g.addColorStop(1, sky1); c.fillStyle = g; c.fillRect(0, 0, Wd, 1920);
    const r = rng(3); for (let i = 0; i < 6; i++) cloud(c, r() * Wd, 160 + r() * 360, 170 + r() * 150, o.cloud || '#fbfcf8');
    snowPeak(c, Wd * 0.62, hz - 40, 900, 520, 0.5, sky1); ridge(c, 0, Wd, hz - 30, 160, mix('#5d7a8a', sky1, 0.55), 4, 80); });
  if (o.sea) { const far = cached(key + 'f', Wd, 1920, c => { c.fillStyle = o.water || '#4f8fa8'; c.fillRect(0, hz - 40, Wd, 420); for (let i = 0; i < 80; i++) { const x = (i * 131) % Wd, y = hz - 20 + (i % 9) * 45; c.beginPath(); c.moveTo(x, y); c.quadraticCurveTo(x + 20, y - 8, x + 40, y); c.lineWidth = 4; c.strokeStyle = 'rgba(255,255,255,0.4)'; c.stroke(); } });
    const mid = cached(key + 'm', Wd, 1920, c => { c.fillStyle = o.ground || '#d8c79a'; c.beginPath(); c.moveTo(0, hz + 400); for (let x = 0; x <= Wd; x += 100) c.lineTo(x, hz + 380 + Math.sin(x * 0.004) * 30); c.lineTo(Wd, 1920); c.lineTo(0, 1920); c.fill();
      c.fillStyle = 'rgba(255,255,255,0.5)'; c.fillRect(0, hz + 372, Wd, 10); const r = rng(9); for (let i = 0; i < 40; i++) { c.beginPath(); c.arc(r() * Wd, hz + 450 + r() * 900, 6 + r() * 8, 0, 7); c.fillStyle = 'rgba(120,100,70,0.35)'; c.fill(); }
      for (const x of [80, 260, Wd - 300, Wd - 120]) conifer(c, x, hz + 420, 520, '#2f5d4a', 0.05, sky1, x); });
    return { sky, far, mid, hz, w: Wd }; }
  const far = cached(key + 'f', Wd, 1920, c => { c.fillStyle = o.water || '#4f8fa8'; c.fillRect(0, hz - 40, Wd, 120); for (let i = 0; i < 30; i++) { c.beginPath(); c.moveTo((i * 97) % Wd, hz - 20 + (i % 4) * 22); c.lineTo((i * 97) % Wd + 40, hz - 20 + (i % 4) * 22); c.lineWidth = 3; c.strokeStyle = 'rgba(255,255,255,0.4)'; c.stroke(); }
    ridge(c, 0, Wd, hz + 40, 90, mix('#3f6a55', sky1, 0.35), 7, 50); const r = rng(8); for (let i = 0; i < 70; i++) conifer(c, r() * Wd, hz + 60 + r() * 20, 110 + r() * 70, '#2f5d4a', 0.35, sky1, i); });
  const mid = cached(key + 'm', Wd, 1920, c => { c.fillStyle = o.ground || '#9bb55e'; c.fillRect(0, hz + 70, Wd, 1920);
    for (let i = 0; i < 14; i++) { c.beginPath(); c.moveTo(0, hz + 100 + i * i * 6); c.lineTo(Wd, hz + 104 + i * i * 6); stroke(c, 1, 3, 'rgba(60,90,30,0.2)'); }
    const r = rng(12); for (let i = 0; i < 16; i++) conifer(c, (i / 16) * Wd + r() * 80, hz + 190 + r() * 40, 380 + r() * 160, i % 3 ? '#2f5d4a' : '#3c6b52', 0.1, sky1, 30 + i);
    if (o.cabin) logCabin(c, Wd * 0.42, hz + 260, 0.5);
    if (o.camp) for (let i = 0; i < 9; i++) wedgeTent(c, Wd * 0.25 + i * 170, hz + 230 + (i % 2) * 30, 110);
    if (o.fence !== false) railFence(c, 0, Wd, hz + 330, 80); });
  return { sky, far, mid, hz, w: Wd };
}
export function drawPnw(c, B, cam) { blit(c, B.sky, cam, 0.08, -300); blit(c, B.far, cam, 0.25, -300); blit(c, B.mid, cam, 0.55, -300); }

// ---------------------------------------------------------------- interiors (cached; 1080x1920)
export function shipCabin(key = 'cabin') { return cached(key, 1080, 1920, c => {
  c.fillStyle = '#6e4a2c'; c.fillRect(0, 0, 1080, 1920); for (let x = 0; x < 1080; x += 90) { c.beginPath(); c.rect(x, 0, 90, 1300); fillStroke(c, 1, x % 180 ? '#7a5534' : '#6e4a2c', 4); }
  for (let i = 0; i < 4; i++) { const wx = 60 + i * 250; c.beginPath(); c.roundRect(wx, 260, 210, 380, 30); fillStroke(c, 1, '#8fc3dc'); const g = c.createLinearGradient(0, 260, 0, 640); g.addColorStop(0, '#9fd0e6'); g.addColorStop(0.65, '#d9ecef'); g.addColorStop(0.66, '#3f7f98'); g.addColorStop(1, '#2f6a82'); c.fillStyle = g; c.fill(); c.beginPath(); c.moveTo(wx + 105, 260); c.lineTo(wx + 105, 640); c.moveTo(wx, 450); c.lineTo(wx + 210, 450); stroke(c, 1, 10, '#5a3e2b'); }
  c.fillStyle = '#5a3e2b'; c.fillRect(0, 1300, 1080, 620); for (let y = 1300; y < 1920; y += 60) { c.beginPath(); c.moveTo(0, y); c.lineTo(1080, y); stroke(c, 1, 3, 'rgba(0,0,0,0.25)'); }
  c.beginPath(); c.moveTo(0, 230); c.lineTo(1080, 230); stroke(c, 1, 30, '#4a3020'); c.beginPath(); c.moveTo(0, 690); c.lineTo(1080, 690); stroke(c, 1, 18, '#4a3020');
  c.beginPath(); c.roundRect(120, 1180, 840, 60, 10); fillStroke(c, 1, '#7a5534'); c.beginPath(); c.rect(170, 1240, 40, 300); fillStroke(c, 1, '#5a3e2b'); c.beginPath(); c.rect(870, 1240, 40, 300); fillStroke(c, 1, '#5a3e2b');
  c.beginPath(); c.rect(220, 1120, 420, 70); c.fillStyle = '#e9dcbc'; c.fill(); stroke(c, 1, 5); c.save(); c.translate(430, 1150); for (let i = 0; i < 5; i++) { c.beginPath(); c.ellipse(-120 + i * 60, 0, 25, 12, 0, 0, 7); c.fillStyle = '#9bb55e'; c.fill(); } c.restore(); }); }
export function office(key = 'office', col = '#7a2030') { return cached(key, 1080, 1920, c => {
  c.fillStyle = '#e6d6b4'; c.fillRect(0, 0, 1080, 1920); for (let x = 0; x < 1080; x += 60) { c.fillStyle = x % 120 ? 'rgba(122,32,48,0.08)' : 'rgba(122,32,48,0.14)'; c.fillRect(x, 0, 30, 1300); }
  c.fillStyle = col; c.beginPath(); c.moveTo(0, 150); c.quadraticCurveTo(120, 700, 60, 1300); c.lineTo(0, 1300); c.fill(); c.beginPath(); c.moveTo(1080, 150); c.quadraticCurveTo(960, 700, 1020, 1300); c.lineTo(1080, 1300); c.fill();
  c.beginPath(); c.roundRect(330, 260, 420, 520, 10); fillStroke(c, 1, '#c9a24a', 12); c.beginPath(); c.rect(360, 290, 360, 460); fillStroke(c, 1, '#7d8a6a', 5);
  c.fillStyle = '#5a3e2b'; c.fillRect(0, 1300, 1080, 620); c.beginPath(); c.moveTo(0, 1300); c.lineTo(1080, 1300); stroke(c, 1, 14, '#3a2a1e'); }); }
