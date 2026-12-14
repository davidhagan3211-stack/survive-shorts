// stickfig.js: the SIMPLE traditional stickman renderer (owner's creative correction 2026-12-14).
// Round white head, thin black line limbs, dot eyes, simple brows + mouth, minimal hair, one colour accent at most.
// Plain browser script (canvas 2D): window.StickFig = { CHARS, fig, head, ... }. No effects, no shading.
(function () {
  const INK = '#151515', PAPER = '#ffffff';
  // four original characters (working names); h = height factor, hr = head factor
  const CHARS = {
    sam: { name: 'SAM', h: 1.00, hr: 1.00 },                                     // the everyman: nothing extra
    lou: { name: 'LOU', h: 1.12, hr: 0.94, hair: 'tuft', tie: '#d63a3a' },       // tall, spiky tuft, red tie
    mia: { name: 'MIA', h: 0.88, hr: 1.06, hair: 'pony', tieCol: '#2f7fd8' },    // small, ponytail, blue hair tie
    gus: { name: 'GUS', h: 0.96, hr: 1.08, body: 'bean', glasses: true },        // round body, round glasses
  };
  // hand-drawn feel: a tiny, deterministic bow in every line
  let seed = 7; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647) - 0.5;
  function line(c, a, b) {
    const dx = b[0] - a[0], dy = b[1] - a[1], L = Math.hypot(dx, dy) || 1, k = rnd() * 0.035 * L;
    c.beginPath(); c.moveTo(a[0], a[1]); c.quadraticCurveTo((a[0] + b[0]) / 2 - dy / L * k, (a[1] + b[1]) / 2 + dx / L * k, b[0], b[1]); c.stroke();
  }
  const seg = (p, ang, len, f) => [p[0] + Math.sin(ang * Math.PI / 180) * len * f, p[1] + Math.cos(ang * Math.PI / 180) * len];
  function ik(s, t, l1, l2) {                      // two-bone reach; picks the lower elbow
    let dx = t[0] - s[0], dy = t[1] - s[1], d = Math.min(Math.hypot(dx, dy), l1 + l2 - 0.01);
    const base = Math.atan2(dy, dx), a = Math.acos(Math.max(-1, Math.min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))));
    const e1 = [s[0] + Math.cos(base + a) * l1, s[1] + Math.sin(base + a) * l1], e2 = [s[0] + Math.cos(base - a) * l1, s[1] + Math.sin(base - a) * l1];
    const e = e1[1] > e2[1] ? e1 : e2, h = [s[0] + Math.cos(base) * d, s[1] + Math.sin(base) * d];
    return [e, h];
  }
  // POSES (side view; angles in degrees from straight down, + = toward the facing side)
  const POSES = {
    stand:  { lean: 0,  armN: [10, 6],   armF: [-8, -4],   legN: [7, 2],     legF: [-7, -2] },
    front:  { lean: 0,  armN: [20, 10],  armF: [-20, -10], legN: [9, 3],     legF: [-9, -3] },
    walk:   { lean: 4,  armN: [-28, -12], armF: [30, 55],  legN: [26, 6],    legF: [-22, -42] },
    run:    { lean: 16, armN: [62, 150], armF: [-55, -15], legN: [72, 8],    legF: [-38, -100] },
    sit:    { lean: -3, armN: [30, 82],  armF: [24, 76],   legN: [90, 4],    legF: [86, 0] },
    jump:   { lean: -4, armN: [150, 168], armF: [-150, -165], legN: [55, -20], legF: [-35, -95], air: 0.3 },
  };
  // fig(c, {x, y (ground), H, ch, pose, expr, face: 1|-1, view: 'front'|'side'}) -> joints; c = null only measures
  function fig(c, o) {
    const C = CHARS[o.ch], H = o.H * C.h, f = o.face || 1, p = typeof o.pose === 'string' ? POSES[o.pose] : o.pose;
    const T = 0.30 * H, U = 0.19 * H, F = 0.18 * H, TH = 0.235 * H, SH = 0.235 * H, r = 0.105 * o.H * C.hr, lw = 0.024 * o.H;
    const leg = (q) => { const k = seg([0, 0], q[0], TH, f); return [k, seg(k, q[1], SH, f)]; };
    const lN = leg(p.legN), lF = leg(p.legF);
    const hy = p.hip != null ? o.y - p.hip * H : o.y - Math.max(lN[1][1], lF[1][1]) - (p.air || 0) * H, hip = [o.x, hy];
    const mv = (q) => [q[0] + o.x, q[1] + hy];
    const L = { N: [mv(lN[0]), mv(lN[1])], F: [mv(lF[0]), mv(lF[1])] };
    const le = (p.lean || 0) * Math.PI / 180, up = [Math.sin(le) * f, -Math.cos(le)];
    const neck = [hip[0] + up[0] * T, hip[1] + up[1] * T], sh = [hip[0] + up[0] * T * 0.86, hip[1] + up[1] * T * 0.86];
    const hc = [neck[0] + up[0] * (r + 0.015 * H), neck[1] + up[1] * (r + 0.015 * H)];
    const shF = (C.body === 'bean' && o.view === 'front') ? 0.13 * H : 0;
    const arm = (q, side) => q.to ? ik([sh[0] + side * shF, sh[1] + shF * 0.4], q.to, U, F) : (() => { const s0 = [sh[0] + side * shF, sh[1] + shF * 0.4], e = seg(s0, q[0], U, f); return [e, seg(e, q[1], F, f)]; })();
    const A = { N: arm(p.armN, 1), F: arm(p.armF, -1) }, shN = [sh[0] + shF, sh[1] + shF * 0.4], shFp = [sh[0] - shF, sh[1] + shF * 0.4];
    const J = { hip, neck, sh, head: hc, r, handN: A.N[1], handF: A.F[1], footN: L.N[1], footF: L.F[1], H };
    if (!c) return J;
    c.save(); c.lineCap = 'round'; c.lineJoin = 'round'; c.strokeStyle = INK; c.lineWidth = lw;
    if (p.air) { c.fillStyle = 'rgba(0,0,0,0.08)'; c.beginPath(); c.ellipse(o.x, o.y, 0.16 * H, 0.025 * H, 0, 0, 7); c.fill(); }
    const limb = (s, j) => { line(c, s, j[0]); line(c, j[0], j[1]); };
    limb(shFp, A.F); limb(hip, L.F);
    if (C.body === 'bean') {
      const m = [(hip[0] + neck[0]) / 2, (hip[1] + neck[1]) / 2];
      c.save(); c.translate(m[0], m[1]); c.rotate(le * f); c.beginPath(); c.ellipse(0, 0, 0.15 * H, 0.56 * T, 0, 0, 7); c.fillStyle = PAPER; c.fill(); c.stroke(); c.restore();
    } else line(c, hip, neck);
    if (C.tie) {                                                     // the one accent: a thin red tie
      const a = [neck[0] + up[0] * -0.06 * T + f * 0.012 * H, neck[1] - up[1] * 0.06 * T], b = [neck[0] - up[0] * 0.48 * T + f * 0.012 * H, neck[1] - up[1] * 0.48 * T];
      const w = 0.035 * H; c.beginPath(); c.moveTo(a[0] - w * 0.6, a[1]); c.lineTo(a[0] + w * 0.6, a[1]); c.lineTo(b[0] + w, b[1] - w * 0.6); c.lineTo(b[0], b[1] + w * 0.4); c.lineTo(b[0] - w, b[1] - w * 0.6); c.closePath();
      c.fillStyle = C.tie; c.fill(); c.lineWidth = lw * 0.45; c.stroke(); c.lineWidth = lw;
    }
    limb(hip, L.N); limb(shN, A.N);
    head(c, hc[0], hc[1], r, o.ch, o.expr || 'neutral', o.view === 'front' ? 0 : f, lw, (p.lean || 0) * f * 0.5);
    c.restore(); return J;
  }
  // head(c, cx, cy, r, ch, expr, look (0 = front, +-1 = side), lw, tiltDeg)
  function head(c, cx, cy, r, ch, expr, look, lw, tilt = 0) {
    const C = CHARS[ch], u = r; lw = lw || r * 0.22;
    c.save(); c.translate(cx, cy); c.rotate(tilt * Math.PI / 180); c.lineCap = 'round'; c.lineJoin = 'round'; c.strokeStyle = INK; c.lineWidth = lw;
    const bk = look || 1;                                            // the back of the head (for the ponytail)
    if (C.hair === 'pony') {
      c.fillStyle = INK; c.beginPath(); c.moveTo(-bk * 0.62 * u, -0.72 * u);
      c.quadraticCurveTo(-bk * 1.55 * u, -0.85 * u, -bk * 1.5 * u, 0.15 * u); c.quadraticCurveTo(-bk * 1.25 * u, -0.25 * u, -bk * 0.85 * u, -0.35 * u); c.closePath(); c.fill();
      c.fillStyle = C.tieCol; c.beginPath(); c.arc(-bk * 0.98 * u, -0.62 * u, 0.13 * u, 0, 7); c.fill(); c.lineWidth = lw * 0.5; c.stroke(); c.lineWidth = lw;
    }
    c.fillStyle = PAPER; c.beginPath(); c.arc(0, 0, u, 0, 7); c.fill(); c.stroke();
    if (C.hair === 'tuft') { const s = -look * 0.15; for (const [a, l] of [[-112, 0.36], [-92, 0.44], [-72, 0.34]]) { const q = (a + s * 40) * Math.PI / 180; line(c, [Math.cos(q) * u, Math.sin(q) * u], [Math.cos(q) * u * (1 + l), Math.sin(q) * u * (1 + l)]); } }
    face(c, u, expr, look, lw * 0.62, C);
    c.restore();
  }
  function face(c, u, e, look, w, C) {
    const sx = look * 0.3 * u, sp = look ? 0.21 * u : 0.33 * u, ey = -0.04 * u;
    const E = [[sx - sp, ey], [sx + sp, ey]];
    c.lineWidth = w; c.fillStyle = INK;
    const big = e === 'surprised' || e === 'scared';
    for (const [x, y] of E) {
      if (big) { c.fillStyle = PAPER; c.beginPath(); c.arc(x, y, 0.15 * u, 0, 7); c.fill(); c.stroke(); c.fillStyle = INK; c.beginPath(); c.arc(x, y + 0.02 * u, 0.065 * u, 0, 7); c.fill(); }
      else if (e === 'happy') { c.beginPath(); c.arc(x, y + 0.05 * u, 0.1 * u, Math.PI * 1.1, Math.PI * 1.9); c.stroke(); }   // smiling eyes
      else { c.beginPath(); c.arc(x, y, 0.085 * u, 0, 7); c.fill(); }
    }
    if (C.glasses) { c.save(); c.lineWidth = w * 0.8; for (const [x, y] of E) { c.beginPath(); c.arc(x, y, 0.22 * u, 0, 7); c.stroke(); }
      line(c, [E[0][0] + 0.22 * u, ey], [E[1][0] - 0.22 * u, ey]); if (look) line(c, [E[look > 0 ? 0 : 1][0] - look * 0.22 * u, ey], [-look * 0.75 * u, ey - 0.05 * u]); c.restore(); }
    // brows: [inner dy, outer dy] for each eye (inner = toward the nose)
    const B = { neutral: null, happy: null, sad: [-0.5, -0.3], angry: [-0.24, -0.44], confused: 'c', scared: [-0.56, -0.4], surprised: [-0.56, -0.56] }[e];
    if (B) E.forEach(([x], i) => {
      const side = i ? 1 : -1, xin = x - side * 0.13 * u, xout = x + side * 0.13 * u;
      let a = B, gy = C.glasses ? -0.08 : 0;
      if (B === 'c') a = i ? [-0.52, -0.6] : [-0.32, -0.3];
      line(c, [xin, (a[0] + gy) * u], [xout, (a[1] + gy) * u]);
    });
    const mx = sx, my = 0.4 * u;
    c.beginPath();
    if (e === 'happy') { c.arc(mx, my - 0.16 * u, 0.26 * u, Math.PI * 0.15, Math.PI * 0.85); c.stroke(); }
    else if (e === 'sad') { c.arc(mx, my + 0.2 * u, 0.2 * u, Math.PI * 1.2, Math.PI * 1.8); c.stroke(); }
    else if (e === 'angry') { c.moveTo(mx - 0.2 * u, my + 0.06 * u); c.lineTo(mx - 0.07 * u, my - 0.02 * u); c.lineTo(mx + 0.07 * u, my - 0.02 * u); c.lineTo(mx + 0.2 * u, my + 0.06 * u); c.stroke(); }
    else if (e === 'confused') { c.moveTo(mx - 0.2 * u, my); c.bezierCurveTo(mx - 0.08 * u, my - 0.1 * u, mx + 0.05 * u, my + 0.1 * u, mx + 0.2 * u, my - 0.04 * u); c.stroke(); }
    else if (e === 'scared') { c.moveTo(mx - 0.2 * u, my + 0.04 * u); for (let k = 1; k <= 6; k++) c.lineTo(mx - 0.2 * u + k * 0.4 / 6 * u, my + (k % 2 ? -0.05 : 0.04) * u); c.stroke(); }
    else if (e === 'surprised') { c.ellipse(mx, my + 0.02 * u, 0.1 * u, 0.14 * u, 0, 0, 7); c.fillStyle = INK; c.fill(); }
    else { c.moveTo(mx - 0.13 * u, my); c.lineTo(mx + 0.13 * u, my); c.stroke(); }
    // tiny extras, one colour at most
    c.lineWidth = w;
    if (e === 'sad') { c.fillStyle = '#5aa9e6'; drop(c, E[0][0] - 0.02 * u, 0.2 * u, 0.09 * u); }
    if (e === 'scared') { c.fillStyle = '#5aa9e6'; drop(c, -(look || 1) * 0.95 * u, -0.55 * u, 0.1 * u); }
    if (e === 'angry') { c.strokeStyle = '#d63a3a'; const x = (look || 1) * 0.72 * u, y = -0.95 * u, s = 0.12 * u;
      for (const [a, b] of [[[-s, -s * 0.3], [-s * 0.3, -s * 0.3]], [[-s * 0.3, -s], [-s * 0.3, -s * 0.3]], [[s, s * 0.3], [s * 0.3, s * 0.3]], [[s * 0.3, s], [s * 0.3, s * 0.3]]]) line(c, [x + a[0], y + a[1]], [x + b[0], y + b[1]]); c.strokeStyle = INK; }
    if (e === 'confused') { c.fillStyle = INK; c.font = `bold ${0.6 * u}px sans-serif`; c.textAlign = 'center'; c.fillText('?', (look || 1) * 1.15 * u, -0.7 * u); }
    if (e === 'surprised') { for (const a of [-60, -90, -120]) { const q = a * Math.PI / 180; line(c, [Math.cos(q) * 1.2 * u, Math.sin(q) * 1.2 * u], [Math.cos(q) * 1.45 * u, Math.sin(q) * 1.45 * u]); } }
  }
  function drop(c, x, y, s) { c.beginPath(); c.moveTo(x, y - s * 1.6); c.quadraticCurveTo(x + s, y - s * 0.2, x, y + s * 0.7); c.quadraticCurveTo(x - s, y - s * 0.2, x, y - s * 1.6); c.fill(); }
  window.StickFig = { CHARS, POSES, fig, head, line, INK, PAPER };
})();
