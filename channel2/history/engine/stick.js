// Stickman rig for the Stickman Division (Animation Empire): simple design, not simple animation. Same pose format as
// character.js / rig.js (lean, tilt, armL/armR [shoulder, elbow], legL/legR [hip, knee]; angles from straight down,
// positive = forward), so cycle(), BODY, GESTURES, perform(), act() and physics.js drive it unchanged. Additions:
//   - two-bone IK: reachR/reachL/footR/footL = world [x, y] targets (hands on buttons, feet on steps)
//   - auto-grounding: the lowest foot stands on p.y (crouches lower the hips by themselves); p.air = free hip position
//   - squash & stretch about the feet (p.sq = [sx, sy]), whole-body rotation (p.rot, tumbling), smear trails (smear())
//   - an acting face on a plain head (eyes, lids, brows, mouth), a signature tuft and a scarf with follow-through
// Index: engine/CAPABILITIES.md. Facing right; p.flip faces left. Returns world joint positions for props.
import { clamp, lerp } from './kit.js';
import { simpleSkin } from './simpleskin.js';

const TAU = Math.PI * 2;
export const STICK_INK = '#1b1d2a';
// expressions: [eye h scale, lid 0..1, brow angle, brow lift, mouth: 'line'|'smile'|'grin'|'O'|'frown'|'wavy'|'smirk', pupils 'dot'|'x'|'spiral'|'shut']
const FACE = {
  neutral: [1, 0, 0, 0, 'line', 'dot'], sly: [0.8, 0.5, 0.25, 0, 'smirk', 'dot'], shock: [1.45, 0, -0.35, 0.5, 'O', 'dot'],
  angry: [0.9, 0.25, 0.55, -0.2, 'frown', 'dot'], furious: [0.85, 0.3, 0.75, -0.3, 'grit', 'dot'], smug: [1, 0, 0.1, 0.1, 'grin', 'shut'],
  happy: [1.1, 0, -0.15, 0.25, 'grin', 'dot'], scared: [1.3, 0, -0.45, 0.45, 'wavy', 'dot'], dizzy: [1, 0, 0, 0.1, 'wavy', 'x'],
  deadpan: [0.75, 0.55, 0, 0, 'line', 'dot'], determined: [0.9, 0.2, 0.5, -0.1, 'line', 'dot'], squint: [0.5, 0.6, 0.35, -0.1, 'line', 'dot'],
  sad: [0.95, 0.2, -0.4, 0.3, 'wavy', 'dot'], confused: [1, 0, 0.2, 0.2, 'wavy', 'dot'], surprised: [1.45, 0, -0.35, 0.5, 'O', 'dot'],
  curious: [1.15, 0, -0.25, 0.35, 'smirk', 'dot'], dazed: [1, 0.3, -0.1, 0.1, 'O', 'spiral'], pain: [0.6, 0.0, -0.4, 0.2, 'wavy', 'shut'],
};

// two-bone IK in the limb convention (angle from straight down, sin -> x, cos -> y): returns [upper, lower] world angles
export function ik2(ax, ay, tx, ty, L1, L2, bend = 1) {
  const dx = tx - ax, dy = ty - ay, d = clamp(Math.hypot(dx, dy), Math.abs(L1 - L2) + 1e-3, L1 + L2 - 1e-3), phi = Math.atan2(dx, dy);
  const al = Math.acos(clamp((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d), -1, 1)), a1 = phi + bend * al;
  const kx = ax + Math.sin(a1) * L1, ky = ay + Math.cos(a1) * L1; return [a1, Math.atan2(tx - kx, ty - ky)];
}

export function stick(c, p) {
  p = { ...p };
  // knockout outline (sticker edge): the same figure drawn first in one colour and wider, so overlapping crowds and busy
  // backgrounds stay readable (p.knockout = colour, p.koW = extra width as a share of h)
  if (p.knockout && !p._ko && !p.dryRun) stick(c, { ...p, _ko: true, ink: p.knockout, farInk: p.knockout, scarf: p.scarf === false ? false : p.knockout, headCol: p.knockout, shadow: false, wet: 0, point: false });
  const h = p.h || 600, ink = p.ink || STICK_INK, f = p.flip ? -1 : 1, ko = p._ko ? (p.koW ?? 0.03) * h : 0;
  // p.solid: volume silhouette (tapered thick limbs, capsule torso, round hands, shoe feet); else the thin classic line
  const bulk = p.bulk || 1, lw = (p.solid ? 0.072 : (p.lw || 0.034)) * h * bulk + ko, wLow = p.solid ? 0.8 : 1, wArm = p.solid ? 0.78 : 0.92, wT = p.solid ? (0.13 * h * bulk + ko) : lw * 1.12;
  const pose = { lean: 0, tilt: 0, armL: [0.25, -0.2], armR: [0.15, -0.25], legL: [0.12, -0.05], legR: [-0.12, -0.05], ...(p.pose || {}) };
  const LL = h * 0.24, AL = h * 0.18, T = h * 0.3, R = h * 0.105 * (p.hr || 1), NECK = h * 0.03, lean = pose.lean;
  const toL = ([wx, wy]) => [(wx - p.x) * f, wy];                                       // world -> local x (feet origin)
  // legs: world angles straight from the pose (not rotated by lean); hip height from the lowest foot
  const legA = (L, tgt, side) => tgt ? null : [L[0], L[0] + L[1]];
  const foot = a => [Math.sin(a[0]) * LL + Math.sin(a[1]) * LL, Math.cos(a[0]) * LL + Math.cos(a[1]) * LL];
  let aL = legA(pose.legL, p.footL), aR = legA(pose.legR, p.footR);
  const drop = Math.max(aL ? foot(aL)[1] : 0, aR ? foot(aR)[1] : 0, (aL || aR) ? 0 : LL * 2);
  let hx = (p.dx || 0), hy = p.air ? toL(p.air)[1] - p.y : -drop - (p.dy || 0);
  if (p.air) hx = toL(p.air)[0];
  if (p.feet) {                       // planted feet: hip height p.hipH, feet at local x offsets p.feet = [back, front], lifts p.lift
    hy = -(p.hipH ?? LL * 1.92) - (p.dy || 0); const lift = p.lift || [0, 0];
    p = { ...p, footL: [p.x + p.feet[0] * f, p.y - lift[0]], footR: [p.x + p.feet[1] * f, p.y - lift[1]] };
  }
  if (p.footL) { const [tx, ty] = toL(p.footL); aL = ik2(hx, hy, tx, ty - p.y, LL, LL, 1); }
  if (p.footR) { const [tx, ty] = toL(p.footR); aR = ik2(hx, hy, tx, ty - p.y, LL, LL, 1); }
  const shx = hx + Math.sin(lean) * T, shy = hy - Math.cos(lean) * T;
  const armWorld = (A, tgt) => { if (tgt) { const [tx, ty] = toL(tgt); return ik2(shx, shy, tx, ty - p.y, AL, AL, p.elbow ?? -1); } return [A[0] - lean, A[0] + A[1] - lean]; };
  const aAR = armWorld(pose.armR, p.reachR), aAL = armWorld(pose.armL, p.reachL);
  const hd = lean + pose.tilt, hcx = shx + Math.sin(hd) * (NECK + R), hcy = shy - Math.cos(hd) * (NECK + R);
  const sq = p.sq || [1, 1], rot = p.rot || 0, piv = p.air || p.rot ? [hx, hy] : [0, 0];
  // world joints (for props; squash/rotation applied)
  const W = (x, y) => { let X = x - piv[0], Y = y - piv[1]; const cr = Math.cos(rot), sr = Math.sin(rot); [X, Y] = [X * cr - Y * sr, X * sr + Y * cr]; X += piv[0]; Y += piv[1];
    return [p.x + X * sq[0] * f, p.y + Y * sq[1]]; };
  const end = (x, y, a) => [x + Math.sin(a[0]) * AL + Math.sin(a[1]) * AL, y + Math.cos(a[0]) * AL + Math.cos(a[1]) * AL];
  const J = { hip: W(hx, hy), sh: W(shx, shy), head: { x: W(hcx, hcy)[0], y: W(hcx, hcy)[1], r: R * sq[1] }, handR: W(...end(shx, shy, aAR)), handL: W(...end(shx, shy, aAL)),
              footL: W(...[hx + foot(aL)[0], hy + foot(aL)[1]]), footR: W(...[hx + foot(aR)[0], hy + foot(aR)[1]]) };
  if (p.skin === 'simple') { const R2 = 0.15 * h * (p.shr || 1), q = W(shx + Math.sin(hd) * (0.025 * h + R2), shy - Math.cos(hd) * (0.025 * h + R2)); J.head = { x: q[0], y: q[1], r: R2 * sq[1] }; }   // the approved big head
  if (p.dryRun) return J;
  // shadow on the floor (stays on the floor when he jumps; shrinks with height)
  if (p.shadow !== false) { const sh = clamp(1 - (-hy - drop) / (h * 1.6), 0.25, 1); c.beginPath(); c.ellipse(p.x + hx * f, p.shadowY ?? p.y, h * 0.2 * sh, h * 0.028 * sh, 0, 0, TAU); c.fillStyle = `rgba(20,20,30,${0.22 * sh})`; c.fill(); }
  c.save(); c.translate(p.x, p.y); c.scale(f * sq[0], sq[1]); if (rot) { c.translate(piv[0], piv[1]); c.rotate(rot); c.translate(-piv[0], -piv[1]); }
  c.lineCap = 'round'; c.lineJoin = 'round'; c.strokeStyle = ink;
  if (p.skin === 'simple') { if (!p._ko) simpleSkin(c, p, { h, hx, hy, shx, shy, aL, aR, aAL, aAR, LL, AL, lean, hd }); c.restore(); return J; }   // owner-approved simple stickman look
  const seg = (x, y, a, L1, L2, w) => { const kx = x + Math.sin(a[0]) * L1, ky = y + Math.cos(a[0]) * L1, ex = kx + Math.sin(a[1]) * L2, ey = ky + Math.cos(a[1]) * L2;
    c.beginPath(); c.moveTo(x, y); c.lineTo(kx, ky); c.lineWidth = w; c.stroke(); c.beginPath(); c.moveTo(kx, ky); c.lineTo(ex, ey); c.lineWidth = w * wLow + (wLow < 1 ? ko * (1 - wLow) : 0); c.stroke(); return [ex, ey]; };
  const shoe = (fx, fy, w) => { if (p.solid) { c.beginPath(); c.ellipse(fx + h * 0.03, fy - w * 0.1, h * 0.055 + ko / 2, w * 0.45, 0, 0, TAU); c.fillStyle = c.strokeStyle; c.fill(); } else { c.beginPath(); c.moveTo(fx, fy); c.lineTo(fx + h * 0.045, fy); c.lineWidth = w; c.stroke(); } };
  // far limbs a touch lighter for depth
  c.globalAlpha = p.alpha ?? 1; c.strokeStyle = p.farInk || '#3a3d52';
  const fL = seg(hx, hy, aL, LL, LL, lw); const hL = seg(shx, shy, aAL, AL, AL, lw * wArm);
  shoe(fL[0], fL[1], lw);
  c.beginPath(); c.arc(hL[0], hL[1], lw * (p.solid ? 0.55 : 0.62), 0, TAU); c.fillStyle = c.strokeStyle; c.fill();
  c.strokeStyle = ink;
  // long coat (cast look): hangs from the shoulders past the hips, hem streams with the wind
  if (p.coat) { const wind = p.wind ?? 0.2, tt = p.t || 0, hem = hy + LL * 1.15, sw = Math.sin(tt * 5) * R * 0.12 * (0.4 + wind);
    c.beginPath(); c.moveTo(shx - R * 0.45, shy); c.lineTo(shx + R * 0.45, shy); c.lineTo(hx + R * 0.95 + sw, hem); c.quadraticCurveTo(hx - R * 0.1, hem + R * 0.25, hx - R * (1.05 + wind * 1.6) + sw, hem - wind * R * 0.6); c.closePath();
    c.fillStyle = p._ko ? ink : p.coat; c.fill(); c.lineWidth = (p.solid ? 0.022 * h : lw * 0.5) + ko; c.stroke(); }
  c.beginPath(); c.moveTo(hx, hy); c.lineTo(shx, shy); c.lineWidth = wT; c.stroke();                               // spine / torso capsule
  // scarf: knot at the neck, tail trailing behind with follow-through (p.wind = how much it streams)
  if (p.scarf !== false) { const sc = p.scarf || '#ef6a2e', wind = p.wind ?? 0.2, tt = p.t || 0, kx = shx + Math.sin(lean) * NECK * 0.4, ky = shy - Math.cos(lean) * NECK * 0.4;
    c.beginPath(); c.ellipse(kx, ky, R * 0.62, R * 0.24, lean, 0, TAU); c.fillStyle = sc; c.fill(); c.lineWidth = lw * 0.35; c.stroke();
    c.beginPath(); c.moveTo(kx - R * 0.3, ky); for (let i = 1; i <= 6; i++) { const q = i / 6; c.lineTo(kx - R * (0.3 + q * (0.6 + wind * 2.2)), ky + R * q * (1.6 - wind * 1.5) + Math.sin(tt * 14 + i) * R * 0.18 * (0.3 + wind) * q); }
    c.lineWidth = R * 0.42 + ko; c.strokeStyle = sc; c.stroke(); c.strokeStyle = ink; }
  const fR = seg(hx, hy, aR, LL, LL, lw);
  shoe(fR[0], fR[1], lw);
  // head (+ face)
  c.save(); c.translate(hcx, hcy); c.rotate(hd);
  if (p.headSq) c.scale(p.headSq[0], p.headSq[1]);
  c.beginPath(); c.arc(0, 0, R + (p._ko ? ko * 0.5 : 0), 0, TAU); c.fillStyle = p.headCol || '#fffdf7'; c.fill(); c.lineWidth = (p.solid ? 0.034 * h : lw * 0.95) + ko; c.stroke();
  // hats (cast looks): 'headband' (band + two tails streaming behind), 'beanie' (knit cap + pom-pom)
  if (p.hat === 'headband') { const hc = p._ko ? ink : (p.hatCol || '#e63946'), wind = p.wind ?? 0.2, tt = p.t || 0;
    c.save(); c.beginPath(); c.arc(0, 0, R + ko * 0.5 + 2, 0, TAU); c.clip(); c.fillStyle = hc; c.fillRect(-R * 1.2, -R * 0.62, R * 2.4, R * 0.36); c.restore();
    c.strokeStyle = hc; c.lineWidth = R * 0.2 + ko; for (const k of [0, 1]) { c.beginPath(); c.moveTo(-R * 0.95, -R * 0.45); c.quadraticCurveTo(-R * (1.4 + wind), -R * (0.5 - k * 0.3) + Math.sin(tt * 12 + k) * R * 0.15, -R * (1.6 + wind * 1.8), -R * (0.1 - k * 0.35 - wind * 0.3) + Math.sin(tt * 14 + k * 2) * R * 0.2); c.stroke(); } c.strokeStyle = ink; }
  if (p.hat === 'beanie') { const hc = p._ko ? ink : (p.hatCol || '#2a9d58');
    c.beginPath(); c.arc(0, -R * 0.08, R * 1.04 + ko * 0.5, Math.PI + 0.12, -0.12); c.closePath(); c.fillStyle = hc; c.fill(); c.lineWidth = (p.solid ? 0.024 * h : lw * 0.6) + ko; c.stroke();
    c.fillStyle = p._ko ? ink : 'rgba(255,255,255,0.22)'; c.fillRect(-R * 1.02, -R * 0.36, R * 2.04, R * 0.2);
    c.beginPath(); c.arc(R * 0.05, -R * 1.18, R * 0.24 + ko * 0.5, 0, TAU); c.fillStyle = p._ko ? ink : (p.pomCol || '#ffe08a'); c.fill(); c.stroke(); }
  // spiky hair (the rival): three sharp spikes swept back
  if (p.tuft === 'spikes') { c.beginPath(); c.moveTo(-R * 0.7, -R * 0.72); for (let i = 0; i < 3; i++) { c.lineTo(-R * (0.75 + i * 0.1) - R * 0.5, -R * (1.25 + i * 0.12)); c.lineTo(-R * 0.35 + i * R * 0.42, -R * (0.95 - i * 0.05)); }
    c.lineTo(R * 0.7, -R * 0.75); c.closePath(); c.fillStyle = p._ko ? ink : (p.hairCol || ink); c.fill(); c.lineWidth = (p.solid ? 0.02 * h : lw * 0.5) + ko; c.stroke(); }
  // signature tuft (three orange strands); flattens when wet
  else if (p.tuft !== false && !p.hat) { const wet = p.wet || 0, tt = p.t || 0; c.strokeStyle = p.scarf || '#ef6a2e'; c.lineWidth = (p.solid ? 0.03 * h : lw * 0.7 - ko) + ko;
    for (let i = -1; i <= 1; i++) { c.beginPath(); c.moveTo(i * R * 0.18, -R * 0.95); c.quadraticCurveTo(i * R * 0.35 + R * 0.25 * (1 - wet), -R * (1.45 - wet * 0.5), i * R * 0.5 + R * (0.1 + wet * 0.5) + Math.sin(tt * 6 + i) * R * 0.04, -R * (1.6 - wet * 0.9) + wet * R * 0.4); c.stroke(); }
    c.strokeStyle = ink; }
  let gz = p.gaze || [0.35, 0]; if (Math.abs(gz[0]) > 3 || Math.abs(gz[1]) > 3) { const [lx, ly] = toL(gz), dx = lx - hcx, dy = ly - p.y - hcy, m = Math.hypot(dx, dy) || 1; gz = [dx / m, dy / m * 0.9]; }   // a world point to look at
  if (!p._ko) face(c, R, p.solid ? 0.034 * h : lw, p.expr || 'neutral', gz, p.t || 0, p.blink, p.eyes, p.eyeCol);
  c.restore();
  const hR = seg(shx, shy, aAR, AL, AL, lw * (p.solid ? wArm : 0.95));
  c.beginPath(); c.arc(hR[0], hR[1], lw * (p.solid ? 0.58 : 0.66), 0, TAU); c.fillStyle = ink; c.fill();
  if (p.point) { c.beginPath(); c.moveTo(hR[0], hR[1]); c.lineTo(hR[0] + Math.sin(aAR[1]) * lw * 2.2, hR[1] + Math.cos(aAR[1]) * lw * 2.2); c.lineWidth = lw * 0.55; c.stroke(); }
  if (p.wet) for (let i = 0; i < 6; i++) { const q = ((p.t || 0) * 1.6 + i / 6) % 1, sx = lerp(-R, R, (i * 0.37) % 1) + hcx, sy = hcy + R + q * h * 0.7; c.beginPath(); c.ellipse(sx, sy, lw * 0.35, lw * 0.6, 0, 0, TAU); c.fillStyle = `rgba(90,160,230,${p.wet * (1 - q)})`; c.fill(); }
  c.restore();
  return J;
}

function face(c, R, lw, expr, gaze, t, blink, eyes, eyeCol = '#7df9ff') {
  const [eh, lid, bA, bL, mouth, pup] = FACE[expr] || FACE.neutral, gx = gaze[0] * R * 0.25, gy = gaze[1] * R * 0.2, ex = R * 0.32;
  if (eyes === 'glow') {        // the mysterious one: two glowing slits, no mouth unless shocked or amused
    for (const s of [-1, 1]) { const x = s * ex * 0.8 + R * 0.18 + gx, y = -R * 0.1 + gy, g = c.createRadialGradient(x, y, 0, x, y, R * 0.45);
      g.addColorStop(0, eyeCol); g.addColorStop(1, 'rgba(125,249,255,0)'); c.fillStyle = g; c.fillRect(x - R * 0.45, y - R * 0.45, R * 0.9, R * 0.9);
      c.beginPath(); c.ellipse(x, y, R * 0.13, R * 0.07 * eh * (1 - lid * 0.5) + R * 0.02, -s * bA * 0.4, 0, TAU); c.fillStyle = '#fff'; c.fill(); }
    if (mouth === 'O' || mouth === 'smirk' || mouth === 'grin') { c.beginPath(); c.lineWidth = lw * 0.35; c.strokeStyle = eyeCol; c.moveTo(R * 0.08, R * 0.42); c.quadraticCurveTo(R * 0.25, R * 0.5, R * 0.4, R * 0.36); c.stroke(); }
    return; }
  const shut = pup === 'shut' || (blink ?? (Math.sin(t * 2.3) > 0.985));
  for (const s of [-1, 1]) { const x = s * ex * 0.8 + R * 0.18 + gx, y = -R * 0.12 + gy;
    if (pup === 'x') { c.beginPath(); for (const d of [-1, 1]) { c.moveTo(x - R * 0.12, y - d * R * 0.12); c.lineTo(x + R * 0.12, y + d * R * 0.12); } c.lineWidth = lw * 0.45; c.stroke(); }
    else if (pup === 'spiral') { c.beginPath(); for (let k = 0; k < 18; k++) { const a = k * 0.7 + t * 8 * s, r = k * R * 0.009; c.lineTo(x + Math.cos(a) * r, y + Math.sin(a) * r); } c.lineWidth = lw * 0.3; c.stroke(); }
    else if (shut) { c.beginPath(); c.arc(x, y + R * 0.05, R * 0.1, Math.PI * 1.1, Math.PI * 1.9); c.lineWidth = lw * 0.45; c.stroke(); }
    else { c.beginPath(); c.ellipse(x, y, R * 0.075 * (1 + (eh - 1) * 0.5), R * 0.13 * eh * (1 - lid * 0.6), 0, 0, TAU); c.fillStyle = STICK_INK; c.fill();
      if (lid > 0) { c.beginPath(); c.moveTo(x - R * 0.13, y - R * 0.13 * eh * (1 - lid) ); c.lineTo(x + R * 0.13, y - R * 0.13 * eh * (1 - lid)); c.lineWidth = lw * 0.35; c.stroke(); } }
    c.save(); c.translate(x, y - R * (0.32 + 0.12 * eh) - bL * R * 0.25); c.rotate(-bA * s * 0.9); c.beginPath(); c.moveTo(-R * 0.13, 0); c.lineTo(R * 0.13, 0); c.lineWidth = lw * 0.42; c.stroke(); c.restore(); }
  const mx = R * 0.22 + gx * 0.5, my = R * 0.42;
  c.beginPath(); c.lineWidth = lw * 0.4;
  if (mouth === 'O') { c.ellipse(mx, my, R * 0.11, R * 0.15, 0, 0, TAU); c.fillStyle = '#3a1520'; c.fill(); c.stroke(); }
  else if (mouth === 'grin') { c.moveTo(mx - R * 0.25, my - R * 0.05); c.quadraticCurveTo(mx, my + R * 0.28, mx + R * 0.25, my - R * 0.05); c.closePath(); c.fillStyle = '#3a1520'; c.fill(); c.stroke(); }
  else if (mouth === 'grit') { c.rect(mx - R * 0.22, my - R * 0.06, R * 0.44, R * 0.14); c.fillStyle = '#fff'; c.fill(); c.stroke(); c.beginPath(); for (let i = 1; i < 4; i++) { c.moveTo(mx - R * 0.22 + i * R * 0.11, my - R * 0.06); c.lineTo(mx - R * 0.22 + i * R * 0.11, my + R * 0.08); } c.stroke(); }
  else if (mouth === 'smile') { c.arc(mx, my - R * 0.12, R * 0.18, 0.3, Math.PI - 0.3); c.stroke(); }
  else if (mouth === 'smirk') { c.moveTo(mx - R * 0.15, my); c.quadraticCurveTo(mx + R * 0.05, my + R * 0.06, mx + R * 0.2, my - R * 0.1); c.stroke(); }
  else if (mouth === 'frown') { c.arc(mx, my + R * 0.18, R * 0.16, Math.PI + 0.4, -0.4); c.stroke(); }
  else if (mouth === 'wavy') { c.moveTo(mx - R * 0.2, my); for (let i = 1; i <= 4; i++) c.lineTo(mx - R * 0.2 + i * R * 0.1, my + (i % 2 ? -1 : 1) * R * 0.05); c.stroke(); }
  else { c.moveTo(mx - R * 0.14, my); c.lineTo(mx + R * 0.14, my); c.stroke(); }
}

// smear / motion trail: draw(k) is called for ghost copies k = 1..n (older = fainter) before the real frame
export function smear(c, draw, n = 4, a = 0.16) { for (let i = n; i >= 1; i--) { c.save(); c.globalAlpha = a * (1 - i / (n + 1)); draw(i); c.restore(); } }
// speed lines behind a fast mover (world space)
export function speedLines(c, x, y, dir, len = 300, n = 6, seed = 1, col = 'rgba(27,29,42,0.35)') {
  for (let i = 0; i < n; i++) { const yy = y + (i - n / 2) * 26 + Math.sin(seed * 7 + i * 3) * 10, l = len * (0.5 + ((i * 37 + seed) % 10) / 20);
    c.beginPath(); c.moveTo(x - dir * 40, yy); c.lineTo(x - dir * (40 + l), yy); c.lineWidth = 5; c.strokeStyle = col; c.lineCap = 'round'; c.stroke(); }
}
