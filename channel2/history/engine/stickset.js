// Stickman Division set kit: simple, colourful, lit environments that keep the stickman the focus. Every function draws in
// world space and takes a palette, so episodes compose sets instead of drawing them. Index: engine/CAPABILITIES.md.
//   PALETTES (dusk, candy, mint, noir) - skyGrad, clouds, skyline (parallax city with lit windows), sun
//   room (one-point perspective box: walls, floor, skirting, window with a view, lamp pool, light shaft, rug, picture)
//   facade (brick front: windows, ledge, drainpipe), roof (top, parapet, vents, antenna), washLine, trampoline, balloon
//   lightShaft, contactShadow, rimGlow, haze, bunting
import { rng } from './style.js';
import { clamp, lerp, ease } from './kit.js';

const TAU = Math.PI * 2;
export const PALETTES = {
  dusk:  { sky: ['#2a1b4f', '#6b2f6e', '#d6507a', '#ff9b62', '#ffd27a'], cloud: '#ffc7c0', city: ['#3b2a62', '#55337a', '#7a3f84'], win: '#ffd986', sun: '#fff1b8',
           wall: '#2f7d86', wall2: '#246670', floor: '#e2875f', floor2: '#c86c48', trim: '#ffe3b0', rug: '#ef476f', lamp: '255,214,140', brick: '#c8643f', brick2: '#a94f31', roof: '#4b3a6b', roof2: '#3a2c58' },
  candy: { sky: ['#5ec8f2', '#a8e3f7', '#ffe6f2'], cloud: '#ffffff', city: ['#9db8e8', '#b9c9f0', '#d3d9f5'], win: '#fff4c2', sun: '#fff7d6',
           wall: '#ff8fab', wall2: '#e8708f', floor: '#ffd166', floor2: '#f0b84a', trim: '#ffffff', rug: '#06d6a0', lamp: '255,240,200', brick: '#ef7b6b', brick2: '#d4604f', roof: '#3d5a80', roof2: '#2d4566' },
};

export function skyGrad(c, x, y, w, h, cols) { const g = c.createLinearGradient(0, y, 0, y + h); cols.forEach((s, i) => g.addColorStop(i / (cols.length - 1), s)); c.fillStyle = g; c.fillRect(x, y, w, h); }
export function sun(c, x, y, r, col) { const g = c.createRadialGradient(x, y, 0, x, y, r * 4); g.addColorStop(0, 'rgba(255,240,190,0.75)'); g.addColorStop(1, 'rgba(255,200,120,0)'); c.fillStyle = g; c.fillRect(x - r * 4, y - r * 4, r * 8, r * 8);
  c.beginPath(); c.arc(x, y, r, 0, TAU); c.fillStyle = col; c.fill(); }
export function clouds(c, x0, x1, y, t, o = {}) { const r = rng(o.seed || 4); c.fillStyle = o.col || '#ffc7c0'; c.globalAlpha = o.a ?? 0.85;
  for (let i = 0; i < (o.n || 7); i++) { const w = 180 + r() * 260, cx = x0 + ((r() * (x1 - x0) + t * (o.speed ?? 12) * (0.5 + r())) % (x1 - x0)), cy = y + r() * (o.spread || 600);
    c.beginPath(); for (let k = 0; k < 4; k++) c.ellipse(cx + (k - 1.5) * w * 0.28, cy - Math.sin(k * 1.3 + i) * 22, w * 0.32, 42 + r() * 26, 0, 0, TAU); c.fill(); }
  c.globalAlpha = 1; }
// a band of city: blocks with lit windows; layer 0 = far (pale, small), 2 = near
export function skyline(c, x0, x1, base, t, o = {}) { const r = rng(o.seed || 9), col = o.col || '#55337a', win = o.win || '#ffd986', sc = o.scale || 1;
  for (let x = x0; x < x1;) { const w = (90 + r() * 140) * sc, h = (180 + r() * 420) * sc; c.fillStyle = col; c.fillRect(x, base - h, w + 1, h + 2000);
    if (r() < 0.3) { c.fillRect(x + w * 0.4, base - h - 60 * sc, 6 * sc, 60 * sc); }
    for (let wy = base - h + 24 * sc; wy < base - 20; wy += 46 * sc) for (let wx = x + 16 * sc; wx < x + w - 20 * sc; wx += 34 * sc) if (r() < 0.32) { c.globalAlpha = 0.55 + 0.45 * Math.sin(t * 0.7 + wx * 0.1 + wy) ** 2; c.fillStyle = win; c.fillRect(wx, wy, 14 * sc, 20 * sc); c.globalAlpha = 1; c.fillStyle = col; }
    x += w + (4 + r() * 30) * sc; }
}
export function haze(c, x, y, w, h, col = '255,180,160', a = 0.35) { const g = c.createLinearGradient(0, y, 0, y + h); g.addColorStop(0, `rgba(${col},0)`); g.addColorStop(1, `rgba(${col},${a})`); c.fillStyle = g; c.fillRect(x, y, w, h); }
export function lightPool(c, x, y, rx, ry, col = '255,214,140', a = 0.45) { c.save(); c.translate(x, y); c.scale(1, ry / rx); const g = c.createRadialGradient(0, 0, 0, 0, 0, rx); g.addColorStop(0, `rgba(${col},${a})`); g.addColorStop(1, `rgba(${col},0)`); c.fillStyle = g; c.beginPath(); c.arc(0, 0, rx, 0, TAU); c.fill(); c.restore(); }
// a shaft of light from a window quad [x,y]x4 to the floor quad: additive glow with dust motes
export function lightShaft(c, top, bot, t, col = '255,200,140', a = 0.22) { c.save(); c.globalCompositeOperation = 'lighter'; const g = c.createLinearGradient(top[0][0], top[0][1], bot[0][0], bot[0][1]); g.addColorStop(0, `rgba(${col},${a})`); g.addColorStop(1, `rgba(${col},${a * 0.35})`);
  c.beginPath(); c.moveTo(...top[0]); c.lineTo(...top[1]); c.lineTo(...bot[1]); c.lineTo(...bot[0]); c.closePath(); c.fillStyle = g; c.fill();
  const r = rng(31); for (let i = 0; i < 26; i++) { const q = (r() + t * 0.03 * (0.5 + r())) % 1, s = r(); const x = lerp(lerp(top[0][0], top[1][0], s), lerp(bot[0][0], bot[1][0], s), q), y = lerp(lerp(top[0][1], top[1][1], s), lerp(bot[0][1], bot[1][1], s), q);
    c.beginPath(); c.arc(x + Math.sin(t + i) * 8, y, 3 + r() * 3, 0, TAU); c.fillStyle = `rgba(${col},0.55)`; c.fill(); } c.restore(); }
export function contactShadow(c, x, y, w, a = 0.25) { c.beginPath(); c.ellipse(x, y, w, w * 0.14, 0, 0, TAU); c.fillStyle = `rgba(20,10,30,${a})`; c.fill(); }
export function rimGlow(c, x, y, r, col = '255,220,150', a = 0.35) { const g = c.createRadialGradient(x, y, 0, x, y, r); g.addColorStop(0, `rgba(${col},${a})`); g.addColorStop(1, `rgba(${col},0)`); c.fillStyle = g; c.fillRect(x - r, y - r, r * 2, r * 2); }

// ROOM in one-point perspective. o: { P palette, back: [x0, y0, x1, y1] back wall, front: [x0, y0, x1, y1] picture-plane box,
// win: [x0, y0, x1, y1] window on the back wall (view drawn by o.view(c, rect)), lamp: [x, y], t, bulge: 0..1 (walls push out) }
export function room(c, o) {
  const P = o.P, [bx0, by0, bx1, by1] = o.back, [fx0, fy0, fx1, fy1] = o.front, bg = o.bulge || 0, t = o.t || 0;
  const quad = (pts, fill) => { c.beginPath(); c.moveTo(...pts[0]); for (const p of pts.slice(1)) c.lineTo(...p); c.closePath(); c.fillStyle = fill; c.fill(); };
  const bl = [bx0 - bg * 40, by0 - bg * 30], br = [bx1 + bg * 40, by0 - bg * 30], bL = [bx0 - bg * 40, by1 + bg * 20], bR = [bx1 + bg * 40, by1 + bg * 20];
  quad([[fx0, fy0], bl, br, [fx1, fy0]], P.wall2);                               // ceiling (dark)
  quad([[fx0, fy0], bl, bL, [fx0, fy1]], P.wall2); quad([[fx1, fy0], br, bR, [fx1, fy1]], P.wall2);   // side walls
  quad([bl, br, bR, bL], P.wall);                                                 // back wall
  // wallpaper stripes on the back wall
  c.save(); c.beginPath(); c.rect(bl[0], bl[1], bR[0] - bl[0], bR[1] - bl[1]); c.clip(); c.globalAlpha = 0.12; c.fillStyle = P.trim; for (let x = bl[0]; x < bR[0]; x += 70) c.fillRect(x, bl[1], 26, bR[1] - bl[1]); c.restore();
  const fg = c.createLinearGradient(0, by1, 0, fy1); fg.addColorStop(0, P.floor2); fg.addColorStop(1, P.floor); quad([bL, bR, [fx1, fy1], [fx0, fy1]], fg);   // floor
  c.strokeStyle = 'rgba(0,0,0,0.08)'; c.lineWidth = 3; for (let i = 1; i < 9; i++) { const q = i / 9; c.beginPath(); c.moveTo(lerp(bL[0], bR[0], q), bL[1]); c.lineTo(lerp(fx0, fx1, q), fy1); c.stroke(); }
  c.fillStyle = P.trim; c.fillRect(bL[0], bL[1] - 22, bR[0] - bL[0], 22);         // skirting
  if (o.win) { const [wx0, wy0, wx1, wy1] = o.win; c.save(); c.beginPath(); c.rect(wx0, wy0, wx1 - wx0, wy1 - wy0); c.clip(); o.view?.(c, o.win); c.restore();
    c.lineWidth = 18; c.strokeStyle = P.trim; c.strokeRect(wx0, wy0, wx1 - wx0, wy1 - wy0); c.lineWidth = 10; c.beginPath(); c.moveTo((wx0 + wx1) / 2, wy0); c.lineTo((wx0 + wx1) / 2, wy1); c.moveTo(wx0, (wy0 + wy1) / 2); c.lineTo(wx1, (wy0 + wy1) / 2); c.stroke();
    c.fillStyle = P.trim; c.fillRect(wx0 - 30, wy1, wx1 - wx0 + 60, 20); }
  if (o.picture) { const [px, py] = o.picture; c.fillStyle = P.trim; c.fillRect(px - 70, py - 55, 140, 110); c.fillStyle = '#ffd166'; c.fillRect(px - 56, py - 41, 112, 82); c.beginPath(); c.arc(px + 15, py - 5, 22, 0, TAU); c.fillStyle = '#ef476f'; c.fill(); }
  if (o.lamp) { const [lx, ly] = o.lamp; c.strokeStyle = '#1b1d2a'; c.lineWidth = 5; c.beginPath(); c.moveTo(lx, fy0 + (by0 - fy0) * 0.6); c.lineTo(lx, ly - 60); c.stroke();
    c.beginPath(); c.moveTo(lx - 70, ly); c.lineTo(lx - 30, ly - 60); c.lineTo(lx + 30, ly - 60); c.lineTo(lx + 70, ly); c.closePath(); c.fillStyle = '#ffd166'; c.fill(); lightPool(c, lx, ly + 40, 520, 520, P.lamp, 0.28); }
  if (o.rug) { const [rx, ry, rw] = o.rug; c.beginPath(); c.ellipse(rx, ry, rw, rw * 0.2, 0, 0, TAU); c.fillStyle = P.rug; c.fill(); c.lineWidth = 10; c.strokeStyle = 'rgba(255,255,255,0.35)'; c.beginPath(); c.ellipse(rx, ry, rw * 0.8, rw * 0.15, 0, 0, TAU); c.stroke(); }
}
// FACADE: brick front from x0..x1 down from y0; windows [{x, y, w, h, lit, open}], ledge at ledgeY, drainpipe at pipeX
export function facade(c, x0, x1, y0, y1, o = {}) { const P = o.P, r = rng(o.seed || 3);
  c.fillStyle = P.brick; c.fillRect(x0, y0, x1 - x0, y1 - y0);
  c.fillStyle = P.brick2; for (let y = y0 + 20; y < y1; y += 44) for (let x = x0 + ((y / 44) % 2 ? 0 : 40); x < x1; x += 80) if (r() < 0.35) c.fillRect(x, y, 70, 30);
  for (const w of o.windows || []) { c.fillStyle = w.lit ? P.win : '#2b2148'; c.fillRect(w.x, w.y, w.w, w.h); if (w.lit) lightPool(c, w.x + w.w / 2, w.y + w.h / 2, w.w, w.w, '255,220,150', 0.25);
    c.lineWidth = 14; c.strokeStyle = P.trim; c.strokeRect(w.x, w.y, w.w, w.h); c.fillStyle = P.trim; c.fillRect(w.x - 24, w.y + w.h, w.w + 48, 18); }
  if (o.ledgeY) { c.fillStyle = P.trim; c.fillRect(x0, o.ledgeY, x1 - x0, 26); c.fillStyle = 'rgba(0,0,0,0.18)'; c.fillRect(x0, o.ledgeY + 26, x1 - x0, 18); }
  if (o.pipeX) { c.fillStyle = '#6c7a89'; c.fillRect(o.pipeX - 14, y0, 28, y1 - y0); c.fillStyle = '#4e5a68'; for (let y = y0 + 60; y < y1; y += 220) c.fillRect(o.pipeX - 22, y, 44, 16); }
  // sunset rim along the right edge
  const g = c.createLinearGradient(x1 - 160, 0, x1, 0); g.addColorStop(0, 'rgba(255,170,110,0)'); g.addColorStop(1, 'rgba(255,170,110,0.35)'); c.fillStyle = g; c.fillRect(x1 - 160, y0, 160, y1 - y0);
}
export function roof(c, x0, x1, y, o = {}) { const P = o.P; c.fillStyle = P.roof; c.fillRect(x0, y, x1 - x0, o.depth ?? 70); c.fillStyle = P.roof2; c.fillRect(x0, y, x1 - x0, 26);
  c.fillStyle = P.trim; c.fillRect(x0 - 10, y - 14, x1 - x0 + 20, 16);
  for (const v of o.vents || []) { c.fillStyle = '#8d99ae'; c.fillRect(v - 40, y - 90, 80, 90); c.fillStyle = '#6c7a89'; c.fillRect(v - 50, y - 104, 100, 18); }
  if (o.antenna) { const ax = o.antenna; c.strokeStyle = '#1b1d2a'; c.lineWidth = 7; c.beginPath(); c.moveTo(ax, y); c.lineTo(ax, y - 260); for (let i = 0; i < 3; i++) { c.moveTo(ax - 60 + i * 10, y - 200 + i * 40); c.lineTo(ax + 60 - i * 10, y - 200 + i * 40); } c.stroke(); }
}
export function washLine(c, x1, y1, x2, y2, t, o = {}) { const sag = o.sag ?? 60; c.strokeStyle = '#f4efe4'; c.lineWidth = 5; c.beginPath(); c.moveTo(x1, y1); c.quadraticCurveTo((x1 + x2) / 2, (y1 + y2) / 2 + sag * 2, x2, y2); c.stroke();
  const cols = o.cols || ['#ef476f', '#ffd166', '#06d6a0', '#118ab2', '#fff']; for (let i = 1; i < (o.n || 7); i++) { const q = i / (o.n || 7); if (o.skip && Math.abs(q - o.skip) < 0.08) continue;
    const x = lerp(x1, x2, q), y = lerp(y1, y2, q) + sag * 4 * q * (1 - q) * 1, sw = Math.sin(t * 3 + i) * 6; c.fillStyle = cols[i % cols.length]; c.beginPath(); c.moveTo(x - 30, y); c.lineTo(x + 30, y); c.lineTo(x + 26 + sw, y + 70); c.lineTo(x - 26 + sw, y + 70); c.closePath(); c.fill(); } }
// TRAMPOLINE (fairground): bed dips by sink (px) under a landing; frame + springs
export function trampoline(c, x, y, w, sink = 0, o = {}) { c.fillStyle = '#1b1d2a'; for (const s of [-1, 1]) { c.fillRect(x + s * w * 0.42 - 10, y, 20, 150); }
  c.beginPath(); c.ellipse(x, y + 6, w * 0.5, 40, 0, 0, TAU); c.fillStyle = o.frame || '#118ab2'; c.fill();
  c.beginPath(); c.moveTo(x - w * 0.44, y); c.quadraticCurveTo(x, y + sink * 2, x + w * 0.44, y); c.quadraticCurveTo(x, y + 20 + sink * 2, x - w * 0.44, y); c.fillStyle = '#1b1d2a'; c.fill();
  c.strokeStyle = o.rim || '#ffd166'; c.lineWidth = 16; c.beginPath(); c.ellipse(x, y, w * 0.5, 34, 0, Math.PI, TAU); c.stroke(); }
export function balloon(c, x, y, sx, sy, t, col = '#ef476f') { c.strokeStyle = '#f4efe4'; c.lineWidth = 3; c.beginPath(); c.moveTo(sx, sy); c.quadraticCurveTo((x + sx) / 2 + Math.sin(t * 3) * 20, (y + sy) / 2, x, y + 70); c.stroke();
  c.beginPath(); c.ellipse(x, y, 55, 68, Math.sin(t * 2) * 0.1, 0, TAU); c.fillStyle = col; c.fill(); c.beginPath(); c.ellipse(x - 18, y - 24, 12, 20, -0.4, 0, TAU); c.fillStyle = 'rgba(255,255,255,0.5)'; c.fill();
  c.beginPath(); c.moveTo(x - 8, y + 66); c.lineTo(x + 8, y + 66); c.lineTo(x, y + 76); c.fillStyle = col; c.fill(); }
export function bunting(c, x1, x2, y, t, cols = ['#ef476f', '#ffd166', '#06d6a0', '#118ab2']) { c.strokeStyle = '#1b1d2a'; c.lineWidth = 3; c.beginPath(); c.moveTo(x1, y); c.quadraticCurveTo((x1 + x2) / 2, y + 60, x2, y); c.stroke();
  for (let i = 0, n = Math.floor((x2 - x1) / 60); i < n; i++) { const q = (i + 0.5) / n, x = lerp(x1, x2, q), yy = y + 60 * 4 * q * (1 - q) * 0.5 * 2 / 2; c.beginPath(); c.moveTo(x - 20, yy); c.lineTo(x + 20, yy); c.lineTo(x + Math.sin(t * 4 + i) * 4, yy + 44); c.closePath(); c.fillStyle = cols[i % cols.length]; c.fill(); } }
