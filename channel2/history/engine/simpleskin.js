// SIMPLE SKIN (owner's approved stickman art direction, 2026-12-14; sheet channel2/stickman/simple/cast_sheet_v2.jpg).
// Draws a figure from the motion system's local geometry (stick.js computes hip/shoulder/limb angles; nothing about the
// movement changes): big round white head, oval dot eyes, expressive brows + mouth, thin black line limbs, a simple
// outlined torso (plain white or a coloured tee), black mitten hands, black oval shoes. No shading, no effects.
// Style keys (CAST styles in stickplus.js): skin:'simple', shirt (tee colour | null = plain body), tie, hair
// ('curl' | 'pony' | 'tuft' | 'none'), tieCol (pony hair tie), glasses, hr (head factor).
const INK = '#161616', PAPER = '#ffffff';
// the motion library's expression names -> the six approved simple expressions (+ neutral)
const MAP = { neutral: 'neutral', happy: 'happy', smug: 'happy', sly: 'happy', curious: 'confused', shock: 'surprised', surprised: 'surprised',
  angry: 'angry', furious: 'angry', determined: 'angry', scared: 'scared', pain: 'scared', dizzy: 'confused', dazed: 'confused', confused: 'confused',
  sad: 'sad', deadpan: 'neutral', squint: 'neutral' };
// g: the local geometry from stick.js (origin = feet point, facing +x, already flipped/squashed/rotated by the caller)
export function simpleSkin(c, p, g) {
  const { h, hx, hy, shx, shy, aL, aR, aAL, aAR, LL, AL, lean, hd } = g, lw = 0.012 * h, sh = p.shirt ?? null;
  const knee = (a) => [hx + Math.sin(a[0]) * LL, hy + Math.cos(a[0]) * LL], footP = (a) => { const k = knee(a); return [k[0] + Math.sin(a[1]) * LL, k[1] + Math.cos(a[1]) * LL]; };
  const elbow = (a) => [shx + Math.sin(a[0]) * AL, shy + Math.cos(a[0]) * AL], hand = (a) => { const e = elbow(a); return [e[0] + Math.sin(a[1]) * AL, e[1] + Math.cos(a[1]) * AL]; };
  const ln = (a, b) => { c.beginPath(); c.moveTo(a[0], a[1]); c.lineTo(b[0], b[1]); c.stroke(); };
  c.save(); c.globalAlpha = p.alpha ?? 1; c.lineCap = 'round'; c.lineJoin = 'round'; c.strokeStyle = INK; c.lineWidth = lw;
  const leg = (a) => { const k = knee(a), f = footP(a); ln([hx, hy], k); ln(k, f); c.fillStyle = INK; c.beginPath(); c.ellipse(f[0] + 0.022 * h, f[1] - 0.012 * h, 0.042 * h, 0.017 * h, 0, 0, 7); c.fill(); };
  const arm = (a, sleeve) => { const e = elbow(a), w = hand(a);
    if (sleeve && sh) { const s1 = [shx + (e[0] - shx) * 0.34, shy + (e[1] - shy) * 0.34]; c.save(); c.lineWidth = 0.062 * h + 2 * lw; c.strokeStyle = INK; ln([shx, shy], s1); c.lineWidth = 0.062 * h; c.strokeStyle = sh; ln([shx, shy], s1); c.restore(); }
    ln([shx, shy], e); ln(e, w); const q = Math.atan2(w[1] - e[1], w[0] - e[0]); c.fillStyle = INK; c.beginPath(); c.ellipse(w[0] + Math.cos(q) * 0.012 * h, w[1] + Math.sin(q) * 0.012 * h, 0.027 * h, 0.02 * h, q, 0, 7); c.fill(); };
  leg(aL); arm(aAL, true); leg(aR);
  // torso: a simple outlined shape from the hips to the shoulders (tee or plain body)
  const up = [Math.sin(lean), -Math.cos(lean)], v = [-up[1], up[0]], T = Math.hypot(shx - hx, shy - hy), P = (u, w) => [hx + up[0] * u + v[0] * w, hy + up[1] * u + v[1] * w];
  const wS = 0.105 * h, wH = 0.115 * h, tp = [P(T * 1.08, -wS * 0.3), P(T * 1.08, wS * 0.3), P(T * 0.98, wS / 2), P(-0.04 * T, wH / 2), P(-0.04 * T, -wH / 2), P(T * 0.98, -wS / 2)];
  c.beginPath(); tp.forEach((q, i) => i ? c.lineTo(q[0], q[1]) : c.moveTo(q[0], q[1])); c.closePath(); c.fillStyle = sh || PAPER; c.fill(); c.stroke();
  if (p.tie) { const a = P(T * 1.02, 0.02 * h), b = P(T * 0.45, 0.02 * h), w = 0.026 * h; c.beginPath(); c.moveTo(a[0] - w * 0.5, a[1]); c.lineTo(a[0] + w * 0.5, a[1]); c.lineTo(b[0] + w * 0.6, b[1]); c.lineTo(b[0], b[1] + w * 0.8); c.lineTo(b[0] - w * 0.6, b[1]); c.closePath(); c.fillStyle = p.tie; c.fill(); c.lineWidth = lw * 0.6; c.stroke(); c.lineWidth = lw; }
  arm(aAR, true);
  // head: big and round, sitting on a short neck
  const R = 0.15 * h * (p.shr || 1), nk = [hx + up[0] * T * 1.06, hy + up[1] * T * 1.06], hc = [shx + Math.sin(hd) * (0.025 * h + R), shy - Math.cos(hd) * (0.025 * h + R)];
  ln(nk, [hc[0] - Math.sin(hd) * R * 0.9, hc[1] + Math.cos(hd) * R * 0.9]);
  head(c, hc[0], hc[1], R, p, MAP[p.expr] || 'neutral', 1, lw * 1.08, (hd - lean) * 57.3 * 0.6 + lean * 57.3 * 0.4, p.t || 0, p.blink);
  c.restore();
}
export function head(c, cx, cy, u, st, expr, look, w, tilt = 0, t = 0, blink) {
  c.save(); c.translate(cx, cy); c.rotate(tilt * Math.PI / 180); c.lineCap = 'round'; c.lineJoin = 'round'; c.strokeStyle = INK; c.lineWidth = w;
  const bk = look || 1;
  if (st.hair === 'pony') { c.fillStyle = INK; c.beginPath(); c.moveTo(-bk * 0.6 * u, -0.78 * u); c.quadraticCurveTo(-bk * 1.5 * u, -0.9 * u, -bk * 1.42 * u, 0.1 * u + Math.sin(t * 5) * 0.04 * u);
    c.quadraticCurveTo(-bk * 1.2 * u, -0.3 * u, -bk * 0.86 * u, -0.42 * u); c.closePath(); c.fill();
    c.fillStyle = st.tieCol || '#e0b43a'; c.beginPath(); c.arc(-bk * 0.95 * u, -0.68 * u, 0.1 * u, 0, 7); c.fill(); c.lineWidth = w * 0.6; c.stroke(); c.lineWidth = w; }
  c.fillStyle = PAPER; c.beginPath(); c.arc(0, 0, u, 0, 7); c.fill(); c.stroke();
  if (st.hair === 'curl') { const s = -look * 0.12 * u; c.beginPath(); c.moveTo(s - 0.05 * u, -u); c.bezierCurveTo(s - 0.1 * u, -1.35 * u, s + 0.3 * u, -1.45 * u, s + 0.32 * u, -1.22 * u); c.stroke();
    c.beginPath(); c.moveTo(s + 0.1 * u, -0.99 * u); c.bezierCurveTo(s + 0.12 * u, -1.25 * u, s + 0.42 * u, -1.28 * u, s + 0.44 * u, -1.1 * u); c.stroke(); }
  if (st.hair === 'tuft') for (const a of [-104, -90, -76]) { const q = (a - look * 10) * Math.PI / 180, l = a === -90 ? 0.28 : 0.21; c.beginPath(); c.moveTo(Math.cos(q) * u, Math.sin(q) * u); c.lineTo(Math.cos(q) * u * (1 + l), Math.sin(q) * u * (1 + l)); c.stroke(); }
  face(c, u, expr, look, w, st, blink ?? (Math.sin(t * 2.3) > 0.985));
  c.restore();
}
function face(c, u, e, look, w, st, shut) {
  const sx = look * 0.3 * u, sp = look ? 0.2 * u : 0.29 * u, ey = -0.02 * u, E = [[sx - sp, ey], [sx + sp, ey]], big = e === 'surprised' || e === 'scared';
  c.lineWidth = w; c.fillStyle = INK;
  for (const [x, y] of E) {
    if (shut && !big) { c.beginPath(); c.moveTo(x - 0.08 * u, y); c.lineTo(x + 0.08 * u, y); c.stroke(); }
    else if (big) { c.fillStyle = PAPER; c.beginPath(); c.ellipse(x, y, 0.14 * u, 0.17 * u, 0, 0, 7); c.fill(); c.stroke(); c.fillStyle = INK; c.beginPath(); c.arc(x + look * 0.03 * u, y + 0.02 * u, 0.05 * u, 0, 7); c.fill(); }
    else { c.beginPath(); c.ellipse(x + look * 0.02 * u, y, 0.07 * u, 0.11 * u, 0, 0, 7); c.fill(); }
  }
  if (st.glasses) { c.save(); c.lineWidth = w * 1.1; for (const [x, y] of E) { c.beginPath(); c.arc(x, y, 0.2 * u, 0, 7); c.stroke(); }
    c.beginPath(); c.moveTo(E[0][0] + 0.2 * u, ey); c.lineTo(E[1][0] - 0.2 * u, ey); if (look) { c.moveTo(E[look > 0 ? 0 : 1][0] - look * 0.2 * u, ey); c.lineTo(-look * 0.72 * u, ey - 0.04 * u); } c.stroke(); c.restore(); }
  const B = { neutral: [-0.3, -0.31], happy: [-0.34, -0.37], sad: [-0.43, -0.27], angry: [-0.2, -0.4], confused: 'c', scared: [-0.5, -0.38], surprised: [-0.5, -0.5] }[e] || [-0.3, -0.31];
  c.save(); c.lineWidth = w * 1.25; const gy = st.glasses ? -0.07 : 0;
  E.forEach(([x], i) => { const side = i ? 1 : -1, xin = x - side * 0.11 * u, xout = x + side * 0.13 * u, a = B === 'c' ? (i ? [-0.46, -0.52] : [-0.27, -0.27]) : B;
    c.beginPath(); c.moveTo(xin, (a[0] + gy) * u); c.quadraticCurveTo((xin + xout) / 2, (Math.min(a[0], a[1]) + gy - 0.05) * u, xout, (a[1] + gy) * u); c.stroke(); });
  c.restore();
  const mx = sx * 0.9, my = 0.42 * u; c.beginPath();
  if (e === 'happy') { c.moveTo(mx - 0.24 * u, my - 0.05 * u); c.quadraticCurveTo(mx, my + 0.2 * u, mx + 0.24 * u, my - 0.05 * u); c.stroke(); }
  else if (e === 'sad') { c.moveTo(mx - 0.17 * u, my + 0.07 * u); c.quadraticCurveTo(mx, my - 0.08 * u, mx + 0.17 * u, my + 0.07 * u); c.stroke(); }
  else if (e === 'angry') { c.moveTo(mx - 0.18 * u, my + 0.06 * u); c.quadraticCurveTo(mx, my - 0.1 * u, mx + 0.18 * u, my + 0.06 * u); c.closePath(); c.fillStyle = INK; c.fill(); }
  else if (e === 'confused') { c.moveTo(mx - 0.17 * u, my); c.bezierCurveTo(mx - 0.06 * u, my - 0.09 * u, mx + 0.05 * u, my + 0.09 * u, mx + 0.17 * u, my - 0.03 * u); c.stroke(); }
  else if (e === 'scared') { c.moveTo(mx - 0.17 * u, my + 0.03 * u); for (let k = 1; k <= 6; k++) c.lineTo(mx - 0.17 * u + k * 0.34 / 6 * u, my + (k % 2 ? -0.04 : 0.03) * u); c.stroke(); }
  else if (e === 'surprised') { c.ellipse(mx, my + 0.02 * u, 0.08 * u, 0.12 * u, 0, 0, 7); c.fillStyle = INK; c.fill(); }
  else { c.moveTo(mx - 0.12 * u, my); c.quadraticCurveTo(mx, my + 0.04 * u, mx + 0.12 * u, my); c.stroke(); }
  if (e === 'sad') { c.fillStyle = '#5aa9e6'; drop(c, E[0][0], 0.2 * u, 0.07 * u); }
  if (e === 'scared') { c.fillStyle = '#5aa9e6'; drop(c, -(look || 1) * 0.92 * u, -0.5 * u, 0.08 * u); }
}
function drop(c, x, y, s) { c.beginPath(); c.moveTo(x, y - s * 1.6); c.quadraticCurveTo(x + s, y - s * 0.2, x, y + s * 0.7); c.quadraticCurveTo(x - s, y - s * 0.2, x, y - s * 1.6); c.fill(); }
