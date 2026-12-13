// Expressive animals for acting, not decoration. steed(): a cartoon horse with a real gallop cycle (rotary gallop,
// suspension phase), flowing mane and tail, a face that acts (big eye, brow, ears, mouth), optional cloth-wrapped
// hooves, breath puffs in the cold, and a saddle point for a rider. Facing right; flip with c.scale(-1, 1).
// Index: engine/CAPABILITIES.md. Additions only.
import { INK, LINE, rng, fillStroke, stroke } from './style.js';
import { clamp, lerp } from './kit.js';

const TAU = Math.PI * 2;
// face presets: [brow tilt, brow height, lid 0..1, pupil size, mouth 'grin'|'O'|'flat'|'smirk'|'grit', ears angle]
const FACE = { calm: [0, 0, 0.3, 0.5, 'flat', 0.2], determined: [0.45, -0.1, 0.35, 0.45, 'grit', -0.5], panic: [-0.5, 0.35, 0, 0.3, 'O', 0.6], smug: [0.15, 0, 0.55, 0.45, 'smirk', 0],
  happy: [-0.1, 0.1, 0.1, 0.55, 'grin', 0.1], confused: [-0.35, 0.25, 0.1, 0.35, 'flat', 0.8], sneaky: [0.35, -0.05, 0.6, 0.45, 'smirk', -0.3] };
// gaits: phase offsets per leg [hindL, hindR, foreL, foreR] and swing amount
const GAITS = { gallop: { off: [0, 0.12, 0.42, 0.55], amp: 0.95, bob: 26, speed: 2.4 }, trot: { off: [0, 0.5, 0.5, 0], amp: 0.6, bob: 12, speed: 2.0 },
  walk: { off: [0, 0.5, 0.25, 0.75], amp: 0.4, bob: 5, speed: 1.1 }, tiptoe: { off: [0, 0.5, 0.25, 0.75], amp: 0.3, bob: 8, speed: 1.4, lift: 1 }, stand: { off: [0, 0, 0, 0], amp: 0, bob: 2, speed: 0.6 } };

export function steed(c, t, x, y, s = 1, o = {}) {
  const col = o.col || '#a8693a', dk = o.dark || '#5e3b20', mane = o.mane || '#3a2418', G = GAITS[o.gait || 'gallop'], ph = t * G.speed + (o.seed || 0) * 0.3;
  const f = FACE[o.expr || 'determined'] || FACE.calm, rear = o.rear || 0, susp = o.gait === 'gallop' ? Math.max(0, Math.sin(ph * TAU)) : Math.abs(Math.sin(ph * TAU));
  c.save(); c.translate(x, y - susp * G.bob * s); c.scale(s, s); c.rotate(-rear * 0.7 + (o.pitch || 0));
  const legW = o.legW || 34, U = 108, Lo = 100;
  const leg = (hx, hy, p, fore, shade) => { const a = Math.sin(p * TAU) * G.amp * (fore ? 0.85 : 1), bend = (fore ? -1 : 1) * (0.3 + 0.9 * Math.max(0, Math.cos(p * TAU)) * G.amp) * (G.lift ? 1.6 : 1);
    const kx = hx + Math.sin(a) * U, ky = hy + Math.cos(a) * U, fx = kx + Math.sin(a + bend * (fore ? -1 : 1)) * Lo, fy = ky + Math.cos(a + bend * (fore ? -1 : 1)) * Lo;
    c.beginPath(); c.moveTo(hx, hy); c.lineTo(kx, ky); c.lineTo(fx, fy); c.lineCap = 'round'; c.lineJoin = 'round'; c.lineWidth = legW + LINE.main * 2; c.strokeStyle = INK; c.stroke(); c.lineWidth = legW; c.strokeStyle = shade; c.stroke();
    if (o.socks) { c.beginPath(); c.ellipse(fx, fy - 4, 24, 20, 0, 0, TAU); fillStroke(c, 1, o.sockCol || '#e9e0c8', LINE.inner); c.beginPath(); c.moveTo(fx - 18, fy - 18); c.lineTo(fx - 8, fy - 30); c.lineTo(fx + 2, fy - 18); stroke(c, 1, 3); }
    else { c.beginPath(); c.ellipse(fx + 6, fy, 20, 13, 0, 0, TAU); fillStroke(c, 1, '#2a1e14', LINE.inner); } };
  const p = i => (ph + G.off[i]) % 1;
  // far legs (darker), tail, body, neck, head, near legs
  leg(-110, -200, p(1), false, dk); leg(95, -205, p(3), true, dk);
  const tw = Math.sin(t * 7) * 0.25 + (o.gait === 'gallop' ? 0.5 : 0);
  c.beginPath(); c.moveTo(-160, -250); c.bezierCurveTo(-240, -260 + tw * 40, -300, -190 + tw * 90, -330, -150 + tw * 120); c.bezierCurveTo(-280, -170 + tw * 80, -230, -200, -170, -220); c.closePath(); fillStroke(c, 1, mane);
  c.beginPath(); c.moveTo(-180, -260); c.bezierCurveTo(-190, -330, 120, -335, 150, -270); c.bezierCurveTo(175, -215, 120, -160, 40, -165); c.bezierCurveTo(-60, -160, -170, -170, -180, -260); c.closePath(); fillStroke(c, 1, col);   // body
  c.beginPath(); c.ellipse(-120, -205, 40, 18, 0.3, 0, TAU); c.fillStyle = 'rgba(31,35,64,0.12)'; c.fill();
  c.save(); c.translate(120, -270); c.rotate(-0.15 + rear * 0.3 + (o.neck || 0));
  c.beginPath(); c.moveTo(-40, 20); c.quadraticCurveTo(10, -90, 70, -170); c.lineTo(140, -140); c.quadraticCurveTo(80, -60, 60, 40); c.closePath(); fillStroke(c, 1, col);    // neck
  for (let i = 0; i < 7; i++) { const mx = lerp(-30, 80, i / 6), my = lerp(10, -170, i / 6), fl = Math.sin(t * 9 + i) * 10 + (o.gait === 'gallop' ? 30 : 8); c.beginPath(); c.moveTo(mx, my); c.quadraticCurveTo(mx - 30 - fl, my + 10, mx - 40 - fl * 1.4, my + 40); c.lineTo(mx + 14, my + 14); c.closePath(); fillStroke(c, 1, mane, LINE.inner); }
  c.save(); c.translate(110, -160); c.rotate(0.55 + (o.headTilt || 0));      // head
  for (const sd of [-1, 1]) { c.save(); c.translate(-30 + sd * 14, -70); c.rotate(f[5] * (sd > 0 ? 1 : 0.8) - 0.2); c.beginPath(); c.moveTo(-12, 10); c.quadraticCurveTo(-6, -50, 4, -60); c.quadraticCurveTo(14, -30, 12, 10); c.closePath(); fillStroke(c, 1, sd > 0 ? col : dk, LINE.inner); c.restore(); }
  c.beginPath(); c.moveTo(-60, -50); c.bezierCurveTo(-30, -90, 40, -60, 110, 30); c.bezierCurveTo(130, 70, 90, 100, 60, 90); c.bezierCurveTo(10, 80, -70, 20, -60, -50); c.closePath(); fillStroke(c, 1, col);
  c.beginPath(); c.ellipse(85, 60, 42, 34, 0.5, 0, TAU); fillStroke(c, 1, '#d9a27a', LINE.inner);       // muzzle
  c.beginPath(); c.ellipse(100, 45, 7, 10, 0.5, 0, TAU); c.fillStyle = INK; c.fill();                     // nostril
  const mo = f[4]; c.beginPath();
  if (mo === 'O') { c.ellipse(70, 88, 14, 18, 0.3, 0, TAU); c.fillStyle = '#5a1d2b'; c.fill(); stroke(c, 1, LINE.inner); }
  else if (mo === 'grin' || mo === 'grit') { c.moveTo(45, 78); c.quadraticCurveTo(75, 100, 105, 80); c.lineTo(100, 90); c.quadraticCurveTo(75, 106, 50, 88); c.closePath(); fillStroke(c, 1, '#fffaf0', LINE.inner); if (mo === 'grit') for (let i = 0; i < 4; i++) { c.beginPath(); c.moveTo(55 + i * 12, 82); c.lineTo(55 + i * 12, 96); stroke(c, 1, 2); } }
  else if (mo === 'smirk') { c.moveTo(48, 84); c.quadraticCurveTo(80, 96, 104, 74); stroke(c, 1, LINE.inner * 1.2); }
  else { c.moveTo(50, 86); c.lineTo(100, 84); stroke(c, 1, LINE.inner * 1.2); }
  const ex = 0, ey = -15, er = 26;                                                                          // the acting eye
  c.beginPath(); c.ellipse(ex, ey, er, er * 1.15, 0, 0, TAU); fillStroke(c, 1, '#fffaf0', LINE.inner * 1.2);
  const gz = o.gaze || [0.4, 0]; c.beginPath(); c.arc(ex + gz[0] * er * 0.4, ey + gz[1] * er * 0.4, er * f[3], 0, TAU); c.fillStyle = INK; c.fill(); c.beginPath(); c.arc(ex + gz[0] * er * 0.4 - 5, ey + gz[1] * er * 0.4 - 6, 4, 0, TAU); c.fillStyle = '#fff'; c.fill();
  if (f[2] > 0) { c.beginPath(); c.ellipse(ex, ey, er + 2, er * 1.15 + 2, 0, Math.PI * 1.05, Math.PI * (1.05 + 0.9 * f[2] + 0.0)); c.lineTo(ex, ey - er * (1.15 - 2 * f[2])); c.closePath(); c.fillStyle = col; c.fill(); stroke(c, 1, LINE.inner); }
  c.save(); c.translate(ex, ey - er * 1.35 - f[1] * er); c.rotate(f[0]); c.beginPath(); c.moveTo(-er, 0); c.lineTo(er, 0); stroke(c, 1, 9, INK); c.restore();
  if (o.sweat) { c.beginPath(); c.moveTo(-50, -40); c.quadraticCurveTo(-62, -18, -50, -10); c.quadraticCurveTo(-38, -18, -50, -40); fillStroke(c, 1, '#bfe3f5', 2); }
  if (o.breath) { const bp = (t * 1.2) % 1; c.globalAlpha = 0.7 * (1 - bp); c.beginPath(); c.arc(130 + bp * 90, 70 + bp * 20, 14 + bp * 40, 0, TAU); c.fillStyle = '#ffffff'; c.fill(); c.globalAlpha = 1; }
  c.restore(); c.restore();
  if (o.saddle !== false) { c.beginPath(); c.moveTo(-60, -315); c.quadraticCurveTo(0, -300, 50, -318); c.lineTo(45, -285); c.quadraticCurveTo(0, -270, -55, -285); c.closePath(); fillStroke(c, 1, o.saddleCol || '#8a3a3a', LINE.inner);
    if (o.shabraque) { c.beginPath(); c.moveTo(-80, -300); c.lineTo(70, -300); c.lineTo(60, -220); c.lineTo(-90, -220); c.closePath(); fillStroke(c, 1, o.shabraque, LINE.inner); } }
  leg(-80, -205, p(0), false, col); leg(125, -205, p(2), true, col);
  if (o.rider) o.rider(c, -5, -320);
  c.restore();
}
// breath puffs, hoof snow/ice spray behind a running animal (screen space: pass the hoof line y and direction)
export function hoofSpray(c, t, x, y, o = {}) { const r = rng(o.seed || 7), dir = o.dir || 1;
  for (let i = 0; i < (o.n || 12); i++) { const ph = (t * 2.5 + r()) % 1, px = x - dir * ph * (180 + r() * 120), py = y - Math.sin(ph * Math.PI) * (60 + r() * 60);
    c.globalAlpha = 0.8 * (1 - ph); c.beginPath(); c.arc(px, py, 6 + r() * 10, 0, TAU); c.fillStyle = o.col || '#f4f9fc'; c.fill(); } c.globalAlpha = 1; }
