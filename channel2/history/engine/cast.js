// Cast v2 additions (2026-12-09): a jointed, feathered emu with a real run cycle (backward-bending legs), a big
// close-up emu head, an overhead emu, and keyframed acting for person() poses. Same ink, palette and face system.
import { INK, PAL, LINE, stroke, fillStroke, rng } from './style.js';
import { EXPR, eye, brow, hat } from './character.js';

const FEATHER = ['#4e4037', '#5f4e41', '#6d5a4a', '#3f342d'];
// p: { x, y (ground), h, flip, expr, gaze, ph (run/walk phase in cycles), gait: 'run'|'walk'|'stand'|'peck', neck (0 upright..1 forward), hat, tilt, squash }
export function emu2(c, u, p) {
  const h = p.h * u, f = p.flip ? -1 : 1, ph = (p.ph || 0) * Math.PI * 2, gait = p.gait || 'stand', e = { ...EXPR[p.expr || 'neutral'], _skin: '#8592b0' };
  const amp = gait === 'run' ? 1 : gait === 'walk' ? 0.45 : 0;
  const leg = off => { const s = Math.sin(ph + off), cc = Math.cos(ph + off);
    const a1 = -0.38 + 0.45 * s * amp, a2 = 0.62 + (gait === 'run' ? 0.55 : 0.35) * Math.max(0, cc) * amp - 0.35 * Math.max(0, -cc) * amp;
    const L1 = h * 0.22, L2 = h * 0.28, kx = Math.sin(a1) * L1, ky = Math.cos(a1) * L1, fx = kx + Math.sin(a1 + a2) * L2, fy = ky + Math.cos(a1 + a2) * L2;
    return { kx, ky, fx, fy, lift: Math.max(0, cc) * amp }; };
  const legs = [leg(0), leg(Math.PI)], hipY = -h * 0.47, low = Math.max(...legs.map(l => l.fy)), lift = -(hipY + low);
  const bob = gait === 'run' ? -Math.abs(Math.sin(ph)) * h * 0.05 : 0, sq = p.squash || 0;
  c.beginPath(); c.ellipse(p.x, p.y + h * 0.01, h * 0.17, h * 0.026, 0, 0, 7); c.fillStyle = 'rgba(31,35,64,0.22)'; c.fill();
  c.save(); c.translate(p.x, p.y + lift + bob); c.scale(f * (1 + sq * 0.15), 1 - sq * 0.15); c.rotate((gait === 'run' ? 0.12 : 0.03) + (p.lean || 0));
  const drawLeg = (l, back) => { const hx = h * 0.03; c.beginPath(); c.moveTo(hx, hipY); c.lineTo(hx + l.kx, hipY + l.ky); c.lineTo(hx + l.fx, hipY + l.fy);
    c.lineJoin = 'round'; c.lineCap = 'round'; c.lineWidth = h * 0.028 + LINE.main * 2 * u; c.strokeStyle = INK; c.stroke(); c.lineWidth = h * 0.028; c.strokeStyle = back ? '#77726a' : '#948e84'; c.stroke();
    c.beginPath(); c.arc(hx + l.kx, hipY + l.ky, h * 0.02, 0, 7); fillStroke(c, u, back ? '#77726a' : '#948e84', LINE.inner);
    const tx = hx + l.fx, ty = hipY + l.fy, toe = l.lift > 0.3 ? 0.9 : 0; c.beginPath();
    for (const a of [-0.45, 0, 0.45]) { c.moveTo(tx, ty); c.lineTo(tx + Math.cos(a - toe) * h * 0.07, ty + Math.sin(a - toe) * h * 0.012 + h * 0.008); }
    c.lineWidth = h * 0.012 + LINE.main * 1.2 * u; c.strokeStyle = INK; c.stroke(); };
  drawLeg(legs[1], true);
  // body: shaggy, droops at the back like a skirt
  const body = () => { c.beginPath(); const N = 34; for (let i = 0; i <= N; i++) { const a = i / N * Math.PI * 2, rr = 1 + (i % 2 ? 0.07 : -0.03), dr = Math.max(0, Math.sin(a)) * Math.max(0, -Math.cos(a)) * 0.35;
    const x = Math.cos(a) * h * 0.25 * rr - h * 0.03, y = -h * 0.58 + Math.sin(a) * h * 0.16 * rr + dr * h * 0.2; i ? c.lineTo(x, y) : c.moveTo(x, y); } c.closePath(); };
  body(); fillStroke(c, u, '#5a4a3e');
  c.save(); body(); c.clip(); const r = rng(p.seed || 5);
  for (let i = 0; i < 46; i++) { const x = -h * 0.27 + r() * h * 0.5, y = -h * 0.72 + r() * h * 0.3, l = h * (0.05 + r() * 0.05), sw = Math.sin((p.ph || 0) * 12 + i) * h * 0.006;
    c.beginPath(); c.moveTo(x, y); c.quadraticCurveTo(x - l * 0.6, y + l * 0.3, x - l + sw, y + l * 0.8); c.lineWidth = h * 0.006 + 1; c.strokeStyle = FEATHER[i % 4]; c.stroke(); }
  c.beginPath(); c.ellipse(h * 0.02, -h * 0.68, h * 0.18, h * 0.05, -0.1, 0, 7); c.fillStyle = 'rgba(255,255,255,0.08)'; c.fill(); c.restore();
  drawLeg(legs[0], false);
  // neck (S-curve), feathered at the base, bare blue skin near the head
  const nk = p.neck ?? (gait === 'run' ? 0.7 : gait === 'peck' ? 1.4 : 0.1), hx = h * (0.2 + nk * 0.12), hy = -h * (0.97 - nk * 0.22);
  const neck = () => { c.beginPath(); c.moveTo(h * 0.14, -h * 0.64); c.bezierCurveTo(h * 0.3, -h * 0.68, h * (0.12 + nk * 0.1), -h * (0.85 - nk * 0.15), hx, hy); };
  neck(); c.lineCap = 'round'; c.lineWidth = h * 0.065 + LINE.main * 2 * u; c.strokeStyle = INK; c.stroke(); c.lineWidth = h * 0.065; c.strokeStyle = '#8592b0'; c.stroke();
  c.beginPath(); c.moveTo(h * 0.12, -h * 0.63); c.quadraticCurveTo(h * 0.24, -h * 0.68, h * 0.22, -h * 0.75); c.lineWidth = h * 0.08; c.strokeStyle = '#5a4a3e'; c.stroke();
  c.save(); c.translate(hx, hy); c.rotate((p.tilt || 0) + nk * 0.25); const R = h * 0.072;
  c.beginPath(); c.ellipse(0, 0, R * 1.15, R, 0, 0, 7); fillStroke(c, u, '#8592b0');
  c.beginPath(); c.moveTo(R * 0.85, -R * 0.15); c.quadraticCurveTo(R * 2.1, R * 0.05, R * 0.9, R * 0.5); c.closePath(); fillStroke(c, u, '#3b3530', LINE.inner);
  c.beginPath(); c.moveTo(R * 1.0, R * 0.17); c.lineTo(R * 1.6, R * 0.2); stroke(c, u, LINE.inner * 0.6, '#6c645c');
  eye(c, u, R * 0.15, -R * 0.12, R * 0.52, e, 1, p.gaze || [0.5, 0]); brow(c, u, R * 0.15, -R * 0.12, R * 0.52, e.brow[0], e.brow[1], 1);
  if (p.hat) { c.save(); c.translate(-R * 0.1, R * 0.15); hat(c, u, R * 0.95, p.hat, PAL.hair[1]); c.restore(); }
  else for (let i = 0; i < 6; i++) { c.beginPath(); c.moveTo(-R * 0.5 + i * R * 0.18, -R * 0.8); c.quadraticCurveTo(-R * 0.65 + i * R * 0.18, -R * 1.1, -R * 0.85 + i * R * 0.18, -R * 1.15 + Math.sin((p.ph || 0) * 9 + i) * R * 0.06); stroke(c, u, LINE.inner * 1.1, '#3f342d'); }
  c.restore(); c.restore();
}

// Big close-up head on a neck rising from below frame (hooks, reaction shots). x, y = head centre, R = head radius.
export function emuHeadCU(c, u, x, y, R, expr = 'deadpan', gaze = [-0.3, 0.2], tilt = 0, hatKind = null) {
  const e = { ...EXPR[expr], _skin: '#8592b0' };
  c.beginPath(); c.moveTo(x - R * 0.2, y); c.bezierCurveTo(x - R * 0.9, y + R * 2, x + R * 0.6, y + R * 2.6, x - R * 0.2, y + R * 4.5);
  c.lineWidth = R * 1.15 + 14 * u; c.strokeStyle = INK; c.stroke(); c.lineWidth = R * 1.15; c.strokeStyle = '#8592b0'; c.stroke();
  const r = rng(3); c.fillStyle = 'rgba(31,35,64,0.12)'; for (let i = 0; i < 60; i++) { c.beginPath(); c.arc(x - R * 0.6 + r() * R * 0.9, y + R * 0.8 + r() * R * 3, R * 0.03, 0, 7); c.fill(); }
  c.save(); c.translate(x, y); c.rotate(tilt);
  c.beginPath(); c.ellipse(0, 0, R * 1.15, R, 0, 0, 7); fillStroke(c, u, '#8592b0', 12);
  c.beginPath(); c.moveTo(R * 0.8, -R * 0.2); c.quadraticCurveTo(R * 2.3, R * 0.05, R * 0.85, R * 0.55); c.closePath(); fillStroke(c, u, '#3b3530', 10);
  c.beginPath(); c.moveTo(R * 0.95, R * 0.16); c.lineTo(R * 1.7, R * 0.2); stroke(c, u, 5, '#6c645c');
  c.beginPath(); c.ellipse(R * 1.25, R * 0.0, R * 0.05, R * 0.03, 0, 0, 7); c.fillStyle = INK; c.fill();
  eye(c, u, R * 0.1, -R * 0.12, R * 0.5, e, 1, gaze); brow(c, u, R * 0.1, -R * 0.12, R * 0.5, e.brow[0], e.brow[1], 1);
  if (hatKind) { c.save(); c.translate(-R * 0.1, R * 0.15); hat(c, u, R * 0.95, hatKind, PAL.hair[1]); c.restore(); }
  else for (let i = 0; i < 16; i++) { const x0 = -R * 0.75 + i * R * 0.09; c.beginPath(); c.moveTo(x0, -R * 0.82); c.quadraticCurveTo(x0 - R * 0.15, -R * 1.05, x0 - R * 0.3, -R * (1.0 + (i % 3) * 0.06)); stroke(c, u, 6, i % 2 ? '#3f342d' : '#5a4a3e'); }
  c.restore();
}

// Overhead emu (seen from above): body, neck and head pointing along `ang`; legs kick out behind when running.
export function emuTop(c, u, x, y, s, ang, ph = 0, run = 1) {
  c.save(); c.translate(x, y); c.rotate(ang); const k = Math.sin(ph * Math.PI * 2) * run;
  for (const sd of [-1, 1]) { c.beginPath(); c.moveTo(-s * 0.1, sd * s * 0.12); c.lineTo(-s * (0.5 + 0.25 * k * sd), sd * s * 0.2); stroke(c, u, s * 0.05 + 2, INK); }
  c.beginPath(); c.ellipse(0, 0, s * 0.45, s * 0.36, 0, 0, 7); fillStroke(c, u, '#5a4a3e', Math.max(2, s / 25));
  for (let i = 0; i < 6; i++) { c.beginPath(); c.moveTo(s * (0.2 - i * 0.08), -s * 0.18 + (i % 3) * s * 0.12); c.lineTo(s * (0.05 - i * 0.08), -s * 0.14 + (i % 3) * s * 0.12); stroke(c, u, Math.max(1.5, s / 40), '#3f342d'); }
  c.beginPath(); c.moveTo(s * 0.35, 0); c.lineTo(s * 0.68, Math.sin(ph * 6.28 * 2) * s * 0.04); stroke(c, u, s * 0.16 + 4, INK); stroke(c, u, s * 0.16, '#8592b0');
  c.beginPath(); c.ellipse(s * 0.74, 0, s * 0.14, s * 0.11, 0, 0, 7); fillStroke(c, u, '#8592b0', Math.max(2, s / 30));
  c.beginPath(); c.moveTo(s * 0.85, -s * 0.04); c.lineTo(s * 1.0, 0); c.lineTo(s * 0.85, s * 0.04); fillStroke(c, u, '#3b3530', Math.max(1.5, s / 40));
  c.restore();
}

// Keyframed acting: keys = [[t, {armL:[a,b], armR, legL, legR, lean, tilt}], ...]; eases between neighbours, holds at ends.
export function act(t, keys) {
  if (t <= keys[0][0]) return keys[0][1]; if (t >= keys[keys.length - 1][0]) return keys[keys.length - 1][1];
  let i = 0; while (keys[i + 1][0] < t) i++; const [t0, a] = keys[i], [t1, b] = keys[i + 1], k0 = (t - t0) / (t1 - t0), k = k0 < 0.5 ? 2 * k0 * k0 : 1 - (-2 * k0 + 2) ** 2 / 2;
  const o = {}; for (const key of new Set([...Object.keys(a), ...Object.keys(b)])) { const va = a[key] ?? b[key], vb = b[key] ?? a[key];
    o[key] = Array.isArray(va) ? va.map((v, j) => v + (vb[j] - v) * k) : typeof va === 'number' ? va + (vb - va) * k : (k < 0.5 ? va : vb); }
  return o;
}
