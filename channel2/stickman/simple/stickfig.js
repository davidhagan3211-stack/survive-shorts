// stickfig.js v2: the SIMPLE stickman renderer (owner's final art direction, 2026-12-14).
// Big round white head, oval dot eyes, expressive brows + mouth, thin black line limbs, a simple outlined torso
// (plain white or a coloured tee), black mitten hands, black oval shoes. No shading on characters.
// Plain browser script (canvas 2D): window.StickFig = { CHARS, POSES, fig, head, line }.
(function () {
  const INK = '#161616', PAPER = '#ffffff';
  // four original characters (working names). h = height factor, hr = head factor, shirt = tee colour (null = plain body)
  const CHARS = {
    sam: { name: 'SAM', h: 1.00, hr: 1.00, shirt: '#e5762f', hair: 'curl', note: 'the hero · orange tee · two hair strands' },
    lou: { name: 'LOU', h: 1.16, hr: 0.90, shirt: null, tie: '#2c3e70', hair: 'none', note: 'tall · plain white body · navy tie' },
    mia: { name: 'MIA', h: 0.90, hr: 1.04, shirt: '#3c9a6a', hair: 'pony', tieCol: '#e0b43a', note: 'small · green tee · ponytail' },
    gus: { name: 'GUS', h: 0.96, hr: 1.10, shirt: '#3d6db3', hair: 'tuft', glasses: true, note: 'round glasses · blue tee · tuft' },
  };
  let seed = 7; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647) - 0.5;
  function line(c, a, b) {                       // hand-drawn: a tiny deterministic bow in every line
    const dx = b[0] - a[0], dy = b[1] - a[1], L = Math.hypot(dx, dy) || 1, k = rnd() * 0.03 * L;
    c.beginPath(); c.moveTo(a[0], a[1]); c.quadraticCurveTo((a[0] + b[0]) / 2 - dy / L * k, (a[1] + b[1]) / 2 + dx / L * k, b[0], b[1]); c.stroke();
  }
  const seg = (p, ang, len, f) => [p[0] + Math.sin(ang * Math.PI / 180) * len * f, p[1] + Math.cos(ang * Math.PI / 180) * len];
  function ik(s, t, l1, l2) {                     // two-bone reach; the lower elbow
    const dx = t[0] - s[0], dy = t[1] - s[1], d = Math.max(1, Math.min(Math.hypot(dx, dy), l1 + l2 - 0.01));
    const base = Math.atan2(dy, dx), a = Math.acos(Math.max(-1, Math.min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))));
    const e1 = [s[0] + Math.cos(base + a) * l1, s[1] + Math.sin(base + a) * l1], e2 = [s[0] + Math.cos(base - a) * l1, s[1] + Math.sin(base - a) * l1];
    return [e1[1] > e2[1] ? e1 : e2, [s[0] + Math.cos(base) * d, s[1] + Math.sin(base) * d]];
  }
  // POSES: angles in degrees from straight down, + = toward the facing side. N = near (front view: screen right)
  const POSES = {
    stand: { lean: 0,  armN: [10, 4],    armF: [-8, -3],    legN: [6, 1],     legF: [-6, -1] },
    front: { lean: 0,  armN: [16, 8],    armF: [-16, -8],   legN: [7, 2],     legF: [-7, -2] },
    walk:  { lean: 4,  armN: [-26, -10], armF: [28, 50],    legN: [26, 6],    legF: [-22, -40] },
    run:   { lean: 15, armN: [62, 150],  armF: [-55, -15],  legN: [72, 8],    legF: [-38, -100] },
    sit:   { lean: -3, armN: [30, 82],   armF: [24, 76],    legN: [90, 4],    legF: [86, 0] },
    jump:  { lean: -4, armN: [128, 150], armF: [-128, -150], legN: [55, -20], legF: [-35, -95], air: 0.28 },
  };
  // fig(c, {x, y (ground), H, ch, pose, expr, face: 1|-1, view: 'front'|'side', shadow}) -> joints; c = null only measures
  function fig(c, o) {
    const C = typeof o.ch === 'object' ? o.ch : CHARS[o.ch], H = o.H * C.h, f = o.face || 1, front = o.view === 'front', p = typeof o.pose === 'string' ? POSES[o.pose] : o.pose;
    const r = 0.15 * o.H * C.hr, T = 0.25 * H, U = 0.15 * H, F = 0.14 * H, TH = 0.2 * H, SH = 0.2 * H, lw = 0.011 * o.H;
    const le = (p.lean || 0) * Math.PI / 180, up = [Math.sin(le) * f, -Math.cos(le)], v = [-up[1], up[0]];
    const hipW = front ? 0.035 * H : 0, leg = (q) => { const k = seg([0, 0], q[0], TH, f); return [k, seg(k, q[1], SH, f)]; };
    const lN = leg(p.legN), lF = leg(p.legF);
    const hy = p.hip != null ? o.y - p.hip * H : o.y - Math.max(lN[1][1], lF[1][1]) - (p.air || 0) * H, hip = [o.x, hy];
    const P = (u, w) => [hip[0] + up[0] * u + v[0] * w, hip[1] + up[1] * u + v[1] * w];
    const hN = P(0, hipW), hF = P(0, -hipW), mv = (b, q) => [q[0] + b[0], q[1] + b[1]];
    const L = { N: [mv(hN, lN[0]), mv(hN, lN[1])], F: [mv(hF, lF[0]), mv(hF, lF[1])] };
    const wS = front ? 0.15 * H : 0.1 * H, wH = front ? 0.16 * H : 0.11 * H, neck = P(T, 0);
    const sN = front ? P(T * 0.84, wS * 0.47) : P(T * 0.86, 0), sF = front ? P(T * 0.84, -wS * 0.47) : sN;
    const hc = [neck[0] + up[0] * (r + 0.02 * H), neck[1] + up[1] * (r + 0.02 * H)];
    const arm = (q, s) => q.to ? ik(s, q.to, U, F) : (() => { const e = seg(s, q[0], U, f); return [e, seg(e, q[1], F, f)]; })();
    const A = { N: arm(p.armN, sN), F: arm(p.armF, sF) };
    const J = { hip, neck, head: hc, r, handN: A.N[1], handF: A.F[1], footN: L.N[1], footF: L.F[1], H };
    if (!c) return J;
    c.save(); c.lineCap = 'round'; c.lineJoin = 'round'; c.strokeStyle = INK; c.lineWidth = lw;
    if (o.shadow !== false) { const k = p.air ? 0.6 : 1; c.fillStyle = 'rgba(0,0,0,0.16)'; c.beginPath(); c.ellipse(o.x, o.y + 0.006 * H, 0.17 * H * k, 0.022 * H * k, 0, 0, 7); c.fill(); }
    const foot = (k, j, side) => { const d = front ? [side * 0.018 * H, 0] : [f * 0.022 * H, -0.006 * H]; c.fillStyle = INK; c.beginPath();
      c.ellipse(j[1][0] + d[0], j[1][1] + d[1] - 0.006 * H, 0.04 * H, 0.016 * H, 0, 0, 7); c.fill(); };
    const legD = (s, j, side) => { line(c, s, j[0]); line(c, j[0], j[1]); foot(0, j, side); };
    const sleeve = (s, j) => {
      if (C.shirt) { const e = [s[0] + (j[0][0] - s[0]) * 0.32, s[1] + (j[0][1] - s[1]) * 0.32], sw = 0.06 * H;   // short sleeve
        c.save(); c.lineWidth = sw + 2 * lw; c.strokeStyle = INK; c.beginPath(); c.moveTo(s[0], s[1]); c.lineTo(e[0], e[1]); c.stroke();
        c.lineWidth = sw; c.strokeStyle = C.shirt; c.stroke(); c.restore(); } };
    const armD = (s, j, sl = true) => { if (sl) sleeve(s, j);
      line(c, s, j[0]); line(c, j[0], j[1]);
      const a = Math.atan2(j[1][1] - j[0][1], j[1][0] - j[0][0]); c.fillStyle = INK; c.beginPath();       // mitten hand
      c.ellipse(j[1][0] + Math.cos(a) * 0.012 * H, j[1][1] + Math.sin(a) * 0.012 * H, 0.026 * H, 0.019 * H, a, 0, 7); c.fill(); };
    legD(hF, L.F, -1); legD(hN, L.N, 1);
    if (!front) armD(sF, A.F); else { sleeve(sF, A.F); sleeve(sN, A.N); }
    // torso: a simple outlined shape (tee or plain white body)
    const tp = [P(T, -wS * 0.3), P(T, wS * 0.3), P(T * 0.9, wS / 2), P(-0.03 * T, wH / 2), P(-0.03 * T, -wH / 2), P(T * 0.9, -wS / 2)];
    if (C.body === 'bean') {                     // rounder role-costume torso (uniforms, overalls, vests)
      const bw = (front ? 0.2 : 0.15) * H, top = P(T * 1.02, 0), bot = P(-0.06 * T, 0);
      c.beginPath(); c.ellipse((top[0] + bot[0]) / 2, (top[1] + bot[1]) / 2, bw / 2, Math.hypot(top[0] - bot[0], top[1] - bot[1]) / 2, Math.atan2(up[0], -up[1]), 0, 7);
      c.fillStyle = C.shirt || PAPER; c.fill(); c.stroke();
      if (C.vest) { c.save(); c.clip(); c.fillStyle = C.vest; c.fillRect(Math.min(top[0], bot[0]) - bw, top[1], 2 * bw + Math.abs(top[0] - bot[0]), bot[1] - top[1]);
        if (C.under) { c.fillStyle = C.under; c.beginPath(); c.moveTo(P(T * 1.05, -0.03 * H)[0], top[1]); c.lineTo(P(T * 0.55, 0)[0], P(T * 0.55, 0)[1]); c.lineTo(P(T * 1.05, 0.03 * H)[0], top[1]); c.fill(); }
        c.fillStyle = '#d9dde2'; for (const k of [0.62, 0.3]) { const q = P(T * k, 0); c.fillRect(q[0] - bw, q[1] - 0.012 * H, 2 * bw, 0.024 * H); }
        c.restore(); c.stroke(); }
      if (C.badge) { const q = P(T * 0.7, (front ? 0.05 : 0.03) * H * f); c.fillStyle = C.badge; c.beginPath(); c.arc(q[0], q[1], 0.018 * H, 0, 7); c.fill(); c.lineWidth = lw * 0.6; c.stroke(); c.lineWidth = lw; }
    } else { c.beginPath(); tp.forEach((q, i) => i ? c.lineTo(q[0], q[1]) : c.moveTo(q[0], q[1])); c.closePath(); c.fillStyle = C.shirt || PAPER; c.fill(); c.stroke(); }
    if (C.tie) { const a = P(T * 0.94, front ? 0 : f * 0.02 * H), b = P(T * 0.38, front ? 0 : f * 0.02 * H), w = 0.025 * H;
      c.beginPath(); c.moveTo(a[0] - w * 0.5, a[1]); c.lineTo(a[0] + w * 0.5, a[1]); c.lineTo(b[0] + w * 0.6, b[1]); c.lineTo(b[0], b[1] + w * 0.8); c.lineTo(b[0] - w * 0.6, b[1]); c.closePath();
      c.fillStyle = C.tie; c.fill(); c.lineWidth = lw * 0.6; c.stroke(); c.lineWidth = lw; }
    if (front) { armD(sF, A.F, false); armD(sN, A.N, false); } else armD(sN, A.N);
    line(c, P(T * 0.97, 0), [hc[0] - up[0] * r * 0.9, hc[1] - up[1] * r * 0.9]);                      // neck
    head(c, hc[0], hc[1], r, C, o.expr || 'neutral', front ? 0 : f, lw * 1.1, (p.lean || 0) * f * 0.4);
    c.restore(); return J;
  }
  // head(c, cx, cy, r, ch, expr, look (0 = front, +-1 = side), lw, tiltDeg)
  function head(c, cx, cy, r, ch, expr, look, lw, tilt = 0) {
    const C = typeof ch === 'object' ? ch : CHARS[ch], u = r; lw = lw || r * 0.08;
    c.save(); c.translate(cx, cy); c.rotate(tilt * Math.PI / 180); c.lineCap = 'round'; c.lineJoin = 'round'; c.strokeStyle = INK; c.lineWidth = lw;
    const bk = look || 1;
    if (C.hair === 'pony') { c.fillStyle = INK; c.beginPath(); c.moveTo(-bk * 0.6 * u, -0.78 * u);
      c.quadraticCurveTo(-bk * 1.5 * u, -0.9 * u, -bk * 1.42 * u, 0.1 * u); c.quadraticCurveTo(-bk * 1.2 * u, -0.3 * u, -bk * 0.86 * u, -0.42 * u); c.closePath(); c.fill();
      c.fillStyle = C.tieCol; c.beginPath(); c.arc(-bk * 0.95 * u, -0.68 * u, 0.1 * u, 0, 7); c.fill(); c.lineWidth = lw * 0.6; c.stroke(); c.lineWidth = lw; }
    c.fillStyle = PAPER; c.beginPath(); c.arc(0, 0, u, 0, 7); c.fill(); c.stroke();
    if (C.hair === 'curl') { const s = -look * 0.12 * u; c.beginPath(); c.moveTo(s - 0.05 * u, -u); c.bezierCurveTo(s - 0.1 * u, -1.35 * u, s + 0.3 * u, -1.45 * u, s + 0.32 * u, -1.22 * u); c.stroke();
      c.beginPath(); c.moveTo(s + 0.1 * u, -0.99 * u); c.bezierCurveTo(s + 0.12 * u, -1.25 * u, s + 0.42 * u, -1.28 * u, s + 0.44 * u, -1.1 * u); c.stroke(); }
    if (C.hair === 'tuft') for (const [a, l] of [[-104, 0.22], [-90, 0.28], [-76, 0.2]]) { const q = (a - look * 10) * Math.PI / 180; line(c, [Math.cos(q) * u, Math.sin(q) * u], [Math.cos(q) * u * (1 + l), Math.sin(q) * u * (1 + l)]); }
    face(c, u, expr, look, lw, C);
    if (C.mous) { const mx = look * 0.27 * u, my = 0.24 * u; c.fillStyle = INK; c.beginPath(); c.moveTo(mx, my - 0.06 * u);
      c.bezierCurveTo(mx - 0.16 * u, my - 0.12 * u, mx - 0.36 * u, my - 0.02 * u, mx - 0.34 * u, my + 0.1 * u); c.quadraticCurveTo(mx - 0.18 * u, my + 0.02 * u, mx, my + 0.04 * u);
      c.quadraticCurveTo(mx + 0.18 * u, my + 0.02 * u, mx + 0.34 * u, my + 0.1 * u); c.bezierCurveTo(mx + 0.36 * u, my - 0.02 * u, mx + 0.16 * u, my - 0.12 * u, mx, my - 0.06 * u); c.fill(); }
    if (C.hat) { c.fillStyle = C.hatCol || '#c0392b'; c.lineWidth = lw;
      c.beginPath(); c.arc(0, -0.05 * u, 1.0 * u, Math.PI * 1.13, Math.PI * 1.87); c.closePath(); c.fill(); c.stroke();     // crown
      if (C.hat === 'cap') { const d = look || 1; c.beginPath(); c.ellipse(d * 0.72 * u, -0.47 * u, 0.5 * u, 0.11 * u, d * 0.08, 0, 7); c.fill(); c.stroke();
        if (C.hatBadge) { c.fillStyle = C.hatBadge; c.beginPath(); c.arc(look * 0.25 * u, -0.72 * u, 0.14 * u, 0, 7); c.fill(); c.stroke(); } }
      else if (C.hat === 'hard') { c.beginPath(); c.ellipse(0, -0.47 * u, 1.18 * u, 0.12 * u, 0, 0, 7); c.fill(); c.stroke(); line(c, [0, -1.05 * u], [0, -0.6 * u]); } }
    c.restore();
  }
  function face(c, u, e, look, w, C) {
    const sx = look * 0.3 * u, sp = look ? 0.2 * u : 0.29 * u, ey = -0.02 * u, E = [[sx - sp, ey], [sx + sp, ey]];
    c.lineWidth = w; c.fillStyle = INK; const big = e === 'surprised' || e === 'scared';
    for (const [x, y] of E) {
      if (big) { c.fillStyle = PAPER; c.beginPath(); c.ellipse(x, y, 0.14 * u, 0.17 * u, 0, 0, 7); c.fill(); c.stroke(); c.fillStyle = INK; c.beginPath(); c.arc(x + look * 0.03 * u, y + 0.02 * u, 0.05 * u, 0, 7); c.fill(); }
      else if (e === 'tired' || e === 'relief') { c.beginPath(); c.arc(x + look * 0.02 * u, y - (e === 'relief' ? 0.02 : -0.03) * u, 0.08 * u, e === 'relief' ? Math.PI * 1.1 : 0.15, e === 'relief' ? Math.PI * 1.9 : Math.PI - 0.15); c.stroke(); }
      else { c.beginPath(); c.ellipse(x + look * 0.02 * u, y, 0.07 * u, 0.11 * u, 0, 0, 7); c.fill(); }
    }
    if (C.glasses) { c.save(); c.lineWidth = w * 1.1; for (const [x, y] of E) { c.beginPath(); c.arc(x, y, 0.2 * u, 0, 7); c.stroke(); }
      line(c, [E[0][0] + 0.2 * u, ey], [E[1][0] - 0.2 * u, ey]); if (look) line(c, [E[look > 0 ? 0 : 1][0] - look * 0.2 * u, ey], [-look * 0.72 * u, ey - 0.04 * u]); c.restore(); }
    // brows: [inner y, outer y] (y in head units, up is negative)
    const B = { neutral: [-0.3, -0.31], happy: [-0.34, -0.37], sad: [-0.43, -0.27], angry: [-0.2, -0.4], confused: 'c', scared: [-0.5, -0.38], surprised: [-0.5, -0.5], worried: [-0.48, -0.3], tired: [-0.34, -0.3], relief: [-0.42, -0.34] }[e] || [-0.3, -0.31];
    c.save(); c.lineWidth = w * 1.25; const gy = C.glasses ? -0.07 : 0;
    E.forEach(([x], i) => { const side = i ? 1 : -1, xin = x - side * 0.11 * u, xout = x + side * 0.13 * u;
      const a = B === 'c' ? (i ? [-0.46, -0.52] : [-0.27, -0.27]) : B;
      c.beginPath(); c.moveTo(xin, (a[0] + gy) * u); c.quadraticCurveTo((xin + xout) / 2, (Math.min(a[0], a[1]) + gy - 0.05) * u, xout, (a[1] + gy) * u); c.stroke(); });
    c.restore();
    const mx = sx * 0.9, my = 0.42 * u; c.beginPath();
    if (e === 'happy') { c.moveTo(mx - 0.24 * u, my - 0.05 * u); c.quadraticCurveTo(mx, my + 0.2 * u, mx + 0.24 * u, my - 0.05 * u); c.stroke(); }
    else if (e === 'worried') { c.moveTo(mx - 0.13 * u, my + 0.05 * u); c.quadraticCurveTo(mx, my - 0.04 * u, mx + 0.13 * u, my + 0.05 * u); c.stroke(); }
    else if (e === 'tired') { c.moveTo(mx - 0.1 * u, my + 0.02 * u); c.lineTo(mx + 0.1 * u, my + 0.02 * u); c.stroke(); }
    else if (e === 'relief') { c.moveTo(mx - 0.2 * u, my - 0.03 * u); c.quadraticCurveTo(mx, my + 0.14 * u, mx + 0.2 * u, my - 0.03 * u); c.stroke(); }
    else if (e === 'sad') { c.moveTo(mx - 0.17 * u, my + 0.07 * u); c.quadraticCurveTo(mx, my - 0.08 * u, mx + 0.17 * u, my + 0.07 * u); c.stroke(); }
    else if (e === 'angry') { c.moveTo(mx - 0.18 * u, my + 0.06 * u); c.quadraticCurveTo(mx, my - 0.1 * u, mx + 0.18 * u, my + 0.06 * u); c.closePath(); c.fillStyle = INK; c.fill(); }
    else if (e === 'confused') { c.moveTo(mx - 0.17 * u, my); c.bezierCurveTo(mx - 0.06 * u, my - 0.09 * u, mx + 0.05 * u, my + 0.09 * u, mx + 0.17 * u, my - 0.03 * u); c.stroke(); }
    else if (e === 'scared') { c.moveTo(mx - 0.17 * u, my + 0.03 * u); for (let k = 1; k <= 6; k++) c.lineTo(mx - 0.17 * u + k * 0.34 / 6 * u, my + (k % 2 ? -0.04 : 0.03) * u); c.stroke(); }
    else if (e === 'surprised') { c.ellipse(mx, my + 0.02 * u, 0.08 * u, 0.12 * u, 0, 0, 7); c.fillStyle = INK; c.fill(); }
    else { c.moveTo(mx - 0.12 * u, my); c.quadraticCurveTo(mx, my + 0.04 * u, mx + 0.12 * u, my); c.stroke(); }
    c.lineWidth = w;
    if (e === 'sad') { c.fillStyle = '#5aa9e6'; drop(c, E[0][0], 0.2 * u, 0.07 * u); }
    if (e === 'scared') { c.fillStyle = '#5aa9e6'; drop(c, -(look || 1) * 0.92 * u, -0.5 * u, 0.08 * u); }
    if (e === 'confused') { c.fillStyle = INK; c.font = `bold ${0.5 * u}px sans-serif`; c.textAlign = 'center'; c.fillText('?', (look || 1) * 1.2 * u, -0.75 * u); }
    if (e === 'surprised') for (const a of [-60, -90, -120]) { const q = a * Math.PI / 180; line(c, [Math.cos(q) * 1.18 * u, Math.sin(q) * 1.18 * u], [Math.cos(q) * 1.38 * u, Math.sin(q) * 1.38 * u]); }
  }
  function drop(c, x, y, s) { c.beginPath(); c.moveTo(x, y - s * 1.6); c.quadraticCurveTo(x + s, y - s * 0.2, x, y + s * 0.7); c.quadraticCurveTo(x - s, y - s * 0.2, x, y - s * 1.6); c.fill(); }
  window.StickFig = { CHARS, POSES, fig, head, face, line, INK, PAPER };
})();
