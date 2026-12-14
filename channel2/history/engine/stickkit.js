// STICKMAN SET KITS (Stage 2, 2026-12-14): colourful, lit, side-on stages that replace the cheap wide-room look.
//   kit(c, kind, W, t)     the background of a world kind: kitchen rooftops park lab course dimension (+ room/city legacy)
//   SOLIDS / drawSolid     furniture an actor can stand on: top = floor - h (counter fridge table desk crate pillar
//                          machine bench hurdle stack); drawn per kind, with an optional break (destruction) at breakAt.
//   particles(c, kind, x, y, k, seed)   confetti sparks smoke splash: one burst, k = 0..1 of its life.
// The floor line is y = 1600 everywhere; the camera sees x = 0..W (W = world.w) and some margin around it.
import { rng } from './style.js';
import { clamp, lerp, ease } from './kit.js';
import { GRAY_KITS, GRAY_POST, GRAY_KINDS } from './stickgray.js';
import { skyGrad, sun, clouds, skyline, haze, lightPool, lightShaft, rimGlow, bunting } from './stickset.js';

const FY = 1600, TAU = Math.PI * 2, INK = '#1b1d2a';
const band = (c, x0, x1, y0, y1, col) => { c.fillStyle = col; c.fillRect(x0, y0, x1 - x0, y1 - y0); };
const grad = (c, x0, y0, x1, y1, cols) => { const g = c.createLinearGradient(0, y0, 0, y1); cols.forEach((s, i) => g.addColorStop(i / (cols.length - 1), s)); c.fillStyle = g; c.fillRect(x0, y0, x1 - x0, y1 - y0); };
const rr = (c, x, y, w, h, r) => { c.beginPath(); c.moveTo(x + r, y); c.arcTo(x + w, y, x + w, y + h, r); c.arcTo(x + w, y + h, x, y + h, r); c.arcTo(x, y + h, x, y, r); c.arcTo(x, y, x + w, y, r); c.closePath(); };
const fs = (c, col, lw = 6, ink = INK) => { c.fillStyle = col; c.fill(); c.lineWidth = lw; c.strokeStyle = ink; c.stroke(); };

// ------------------------------------------------------------------ backgrounds
const KITS = {
  kitchen(c, W, t) {
    const X0 = -900, X1 = W + 900;
    grad(c, X0, -1400, X1, FY, ['#ffd9a8', '#ffc07a']);                                     // warm wall
    for (let x = X0; x < X1; x += 90) for (let y = 1080; y < FY - 380; y += 90) { c.fillStyle = ((x / 90 + y / 90) & 1) ? '#bfe6e0' : '#d8f1ec'; c.fillRect(x, y, 88, 88); } // backsplash tiles
    for (let x = 60; x < W - 100; x += 420) { rr(c, x, 420, 360, 420, 14); fs(c, '#4f9d8f'); rr(c, x + 24, 446, 150, 368, 8); fs(c, '#62b3a4', 4); rr(c, x + 186, 446, 150, 368, 8); fs(c, '#62b3a4', 4);
      c.beginPath(); c.arc(x + 160, 640, 10, 0, TAU); c.arc(x + 200, 640, 10, 0, TAU); c.fillStyle = '#ffd166'; c.fill(); }          // upper cabinets
    const wx = W * 0.5 - 200; rr(c, wx, 900, 400, 300, 16); fs(c, '#fffaf0', 10); skyGrad(c, wx + 14, 914, 372, 272, ['#8ed8ff', '#d4f4ff']); clouds(c, wx, wx + 400, 980, t, { col: '#fff', a: 0.9, seed: 3 });
    c.fillStyle = '#fffaf0'; c.fillRect(wx + 193, 914, 14, 272); lightShaft(c, [[wx + 20, 920], [wx + 380, 920]], [[wx - 120, FY], [wx + 260, FY]], t, '255,236,180', 0.16);
    for (let i = 0; i < 3; i++) { const px = W * 0.2 + i * 110; c.strokeStyle = INK; c.lineWidth = 4; c.beginPath(); c.moveTo(px, 860); c.lineTo(px, 930); c.stroke(); c.beginPath(); c.arc(px, 975, 42 - i * 6, 0, TAU); fs(c, ['#ef476f', '#ffd166', '#118ab2'][i], 6); }
    lightPool(c, W * 0.5, FY - 40, 700, 120, '255,220,150', 0.35);
    for (let x = X0; x < X1; x += 120) { c.fillStyle = ((x / 120) & 1) ? '#f2f2f2' : '#e24b5b'; c.fillRect(x, FY, 120, 60); c.fillStyle = ((x / 120) & 1) ? '#e24b5b' : '#f2f2f2'; c.fillRect(x, FY + 60, 120, 60); }
    grad(c, X0, FY + 120, X1, FY + 1400, ['#c43c4d', '#8a2a39']);
  },
  rooftops(c, W, t) {
    const X0 = -1500, X1 = W + 1500;
    skyGrad(c, X0, -2200, X1 - X0, FY + 2400, ['#2b1f5c', '#7a3f8f', '#ff7a59', '#ffc46b']); sun(c, W * 0.72, 760, 90, '#ffe3a1');
    clouds(c, X0, X1, 420, t, { col: '#ffb3a1', seed: 7 }); clouds(c, X0, X1, 760, t * 0.6, { col: '#ffd0b5', a: 0.7, seed: 2 });
    skyline(c, X0, X1, FY + 300, t, { col: '#5a3a7a', scale: 1.2, seed: 5 }); skyline(c, X0, X1, FY + 500, t, { col: '#3d2a5c', scale: 0.9, seed: 8 });
    haze(c, X0, FY - 300, X1 - X0, 900, '255,150,120', 0.4);
    for (const [x, y] of [[W * 0.15, FY - 520], [W * 0.85, FY - 600]]) { c.fillStyle = '#2a1d40'; c.fillRect(x - 6, y, 12, 260); c.beginPath(); c.moveTo(x - 60, y + 40); c.lineTo(x + 60, y + 40); c.lineWidth = 6; c.strokeStyle = '#2a1d40'; c.stroke();
      c.beginPath(); c.arc(x, y, 10, 0, TAU); c.fillStyle = Math.sin(t * 4) > 0 ? '#ff4d4d' : '#7a1d1d'; c.fill(); }
    grad(c, X0, FY + 600, X1, FY + 2400, ['#2a1d40', '#140d22']);
  },
  park(c, W, t) {
    const X0 = -1500, X1 = W + 1500, r = rng(11);
    skyGrad(c, X0, -2200, X1 - X0, FY + 2200, ['#5ab8ff', '#a9e2ff', '#e8f8ff']); sun(c, W * 0.8, 520, 80, '#fff2b0'); clouds(c, X0, X1, 520, t, { col: '#ffffff', a: 0.95, seed: 5 });
    for (const [col, y, amp, seed] of [['#8fd18a', FY - 420, 90, 3], ['#5fb86a', FY - 260, 70, 6]]) { c.beginPath(); c.moveTo(X0, FY + 10); for (let x = X0; x <= X1; x += 60) c.lineTo(x, y + Math.sin(x / 300 + seed) * amp + Math.sin(x / 130 + seed * 2) * amp * 0.3); c.lineTo(X1, FY + 10); c.fillStyle = col; c.fill(); }
    for (let i = 0; i < 7; i++) { const x = lerp(X0 + 300, X1 - 300, i / 6) + (r() - 0.5) * 200, s = 0.7 + r() * 0.5, sw = Math.sin(t * 1.3 + i) * 6;
      c.fillStyle = '#7a4e2d'; c.fillRect(x - 18 * s, FY - 380 * s, 36 * s, 380 * s);
      for (const [dx, dy, rad] of [[0, -470, 150], [-100, -400, 110], [100, -400, 110], [0, -330, 120]]) { c.beginPath(); c.arc(x + dx * s + sw, FY + dy * s, rad * s, 0, TAU); c.fillStyle = i % 2 ? '#3f9a4f' : '#4caf5a'; c.fill(); } }
    for (let x = X0; x < X1; x += 70) { c.fillStyle = '#fffaf0'; c.fillRect(x, FY - 120, 18, 120); } c.fillRect(X0, FY - 100, X1 - X0, 14); c.fillRect(X0, FY - 50, X1 - X0, 14);
    for (let i = 0; i < 9; i++) { const x = X0 + 200 + i * 430, y = FY - 8; for (const k of [0, 1, 2]) { c.beginPath(); c.arc(x + k * 26, y - 10, 9, 0, TAU); c.fillStyle = ['#ff7bac', '#ffd166', '#fff'][(i + k) % 3]; c.fill(); } }
    grad(c, X0, FY, X1, FY + 1400, ['#57b65f', '#2f7d3c']); c.fillStyle = 'rgba(255,255,255,0.12)'; for (let x = X0; x < X1; x += 80) c.fillRect(x, FY + 6, 40, 8);
  },
  lab(c, W, t) {
    const X0 = -1200, X1 = W + 1200;
    grad(c, X0, -1400, X1, FY, ['#123a4a', '#1f5f73']);
    for (let x = X0; x < X1; x += 260) { rr(c, x + 20, 520, 220, 980, 10); fs(c, '#2a7286', 5, '#0b2530'); for (let k = 0; k < 4; k++) { c.beginPath(); c.arc(x + 70 + k * 40, 600, 10, 0, TAU); c.fillStyle = Math.sin(t * 5 + x * 0.01 + k * 2) > 0.2 ? ['#7df9ff', '#ffd166', '#ff5d8f', '#8aff80'][k] : '#0b2530'; c.fill(); } }
    for (const y of [380, 450]) { c.fillStyle = '#9fb8c4'; c.fillRect(X0, y, X1 - X0, 26); c.fillStyle = 'rgba(0,0,0,0.25)'; c.fillRect(X0, y + 18, X1 - X0, 8); }
    for (let i = 0; i < 3; i++) { const x = W * (0.2 + i * 0.3); rr(c, x - 120, 760, 240, 170, 12); fs(c, '#0b2530', 8, '#9fb8c4');
      c.strokeStyle = '#8aff80'; c.lineWidth = 5; c.beginPath(); for (let k = 0; k <= 40; k++) c.lineTo(x - 100 + k * 5, 845 + Math.sin(k * 0.6 + t * 6 + i) * (20 + i * 10) * Math.sin(k * 0.1)); c.stroke(); }
    rimGlow(c, W * 0.5, 900, 900, '125,249,255', 0.18);
    grad(c, X0, FY, X1, FY + 1400, ['#5d7480', '#2c3a42']); c.strokeStyle = 'rgba(0,0,0,0.25)'; c.lineWidth = 4; for (let x = X0; x < X1; x += 60) { c.beginPath(); c.moveTo(x, FY); c.lineTo(x, FY + 120); c.stroke(); }
    c.fillStyle = '#ffd166'; for (let x = X0; x < X1; x += 120) { c.beginPath(); c.moveTo(x, FY); c.lineTo(x + 60, FY); c.lineTo(x + 30, FY + 24); c.closePath(); c.fill(); }
  },
  course(c, W, t) {
    const X0 = -1500, X1 = W + 1500, r = rng(21);
    skyGrad(c, X0, -2200, X1 - X0, FY + 3400, ['#3d7bff', '#7fb4ff', '#d8e9ff']); clouds(c, X0, X1, 380, t, { col: '#fff', a: 0.9, seed: 9 });
    rr(c, X0, 820, X1 - X0, 700, 0); fs(c, '#3a3f6b', 0); for (let row = 0; row < 6; row++) for (let x = X0 + (row % 2) * 30; x < X1; x += 62) {           // the crowd stand
      const y = 880 + row * 105, b = Math.abs(Math.sin(t * 6 + x * 0.05 + row)) * 10; c.beginPath(); c.arc(x, y - b, 22, 0, TAU); c.fillStyle = ['#ff8fab', '#ffd166', '#7df9ff', '#b8f2a0', '#fff'][Math.floor(r() * 5)]; c.fill(); c.fillRect(x - 20, y - b + 18, 40, 50); }
    bunting(c, X0, X1, 800, t); for (let x = X0; x < X1; x += 600) { c.fillStyle = ['#ef476f', '#06d6a0', '#ffd166'][((x - X0) / 600) % 3]; c.fillRect(x, 1360, 420, 110); c.fillStyle = 'rgba(255,255,255,0.85)'; c.fillRect(x + 30, 1395, 360, 14); c.fillRect(x + 30, 1425, 240, 14); }
    c.fillStyle = '#e8edf5'; c.fillRect(X0, 1470, X1 - X0, 130);
    grad(c, X0, FY, X1, FY + 1400, ['#e0614f', '#a63a2e']); c.fillStyle = 'rgba(255,255,255,0.8)'; c.fillRect(X0, FY + 70, X1 - X0, 8); c.fillRect(X0, FY + 170, X1 - X0, 8);
  },
  dimension(c, W, t) {
    const X0 = -1500, X1 = W + 1500, cx = W / 2, cy = 900, r = rng(31);
    grad(c, X0, -2200, X1, FY + 1500, ['#12002e', '#3b0a6b', '#7a1fa2']);
    c.save(); c.translate(cx, cy); for (let i = 0; i < 14; i++) { c.rotate(TAU / 14); c.beginPath(); c.moveTo(0, 0); c.arc(0, 0, 2600, t * 0.15, t * 0.15 + 0.12); c.closePath(); c.fillStyle = i % 2 ? 'rgba(255,90,200,0.10)' : 'rgba(125,249,255,0.08)'; c.fill(); } c.restore();
    for (let i = 0; i < 60; i++) { const x = X0 + r() * (X1 - X0), y = -800 + r() * 2300, s = 2 + r() * 5; c.globalAlpha = 0.4 + 0.6 * Math.abs(Math.sin(t * 2 + i)); c.fillStyle = '#fff'; c.fillRect(x, y, s, s); } c.globalAlpha = 1;
    for (let i = 0; i < 8; i++) { const x = X0 + 300 + r() * (X1 - X0 - 600), y = 300 + r() * 900 + Math.sin(t + i) * 30, s = 50 + r() * 90; c.save(); c.translate(x, y); c.rotate(t * (r() - 0.5) + i);
      c.beginPath(); for (let k = 0; k < 3 + (i % 3); k++) { const a = k / (3 + (i % 3)) * TAU; c.lineTo(Math.cos(a) * s, Math.sin(a) * s); } c.closePath(); fs(c, ['#ff5ac8', '#7df9ff', '#ffd166', '#8aff80'][i % 4], 6, '#12002e'); c.restore(); }
    grad(c, X0, FY, X1, FY + 1400, ['#2a0a4a', '#0d0020']); c.strokeStyle = 'rgba(255,90,200,0.7)'; c.lineWidth = 4;
    for (let x = X0; x < X1; x += 120) { c.beginPath(); c.moveTo(x, FY); c.lineTo(cx + (x - cx) * 2.4, FY + 900); c.stroke(); }
    for (let k = 0; k < 6; k++) { const y = FY + (k * k) * 26 + ((t * 40) % 26) * k / 3; c.beginPath(); c.moveTo(X0, y); c.lineTo(X1, y); c.stroke(); }
    c.fillStyle = '#ff5ac8'; c.fillRect(X0, FY - 4, X1 - X0, 8);
  },
};
Object.assign(KITS, GRAY_KITS);                                 // the approved grayscale worlds (stickgray.js)
export const KIT_KINDS = Object.keys(KITS);
export { GRAY_KINDS };
export function kit(c, kind, W, t, w) { (KITS[kind] || KITS.kitchen)(c, W, t, w); }
export function kitPost(c, kind, W, t, w) { if (GRAY_POST[kind]) GRAY_POST[kind](c, W, t, w || {}); }

// ------------------------------------------------------------------ solid furniture (stand on top: y = floor - h)
export const SOLIDS = ['box', 'wall', 'crate', 'counter', 'fridge', 'table', 'desk', 'pillar', 'machine', 'bench', 'hurdle', 'stack'];
const DRAW = {
  counter(c, x, top, w, h) { rr(c, x - w / 2, top + 30, w, h - 30, 6); fs(c, '#4f9d8f'); for (let k = 0; k < Math.floor(w / 130); k++) { const dx = x - w / 2 + 20 + k * 130; rr(c, dx, top + 60, 110, h - 90, 6); fs(c, '#62b3a4', 4); c.fillStyle = '#ffd166'; c.fillRect(dx + 40, top + 80, 30, 10); }
    rr(c, x - w / 2 - 20, top, w + 40, 34, 6); fs(c, '#fffaf0'); },
  fridge(c, x, top, w, h) { rr(c, x - w / 2, top, w, h, 26); fs(c, '#e9f4ff'); c.beginPath(); c.moveTo(x - w / 2, top + h * 0.36); c.lineTo(x + w / 2, top + h * 0.36); c.lineWidth = 6; c.stroke();
    for (const y of [top + h * 0.12, top + h * 0.5]) { rr(c, x + w / 2 - 40, y, 14, h * 0.18, 6); fs(c, '#9fb8c4', 4); }
    for (const [dx, dy, col] of [[-40, 0.55, '#ef476f'], [10, 0.62, '#ffd166'], [-20, 0.72, '#06d6a0']]) { c.beginPath(); c.arc(x + dx, top + h * dy, 18, 0, TAU); fs(c, col, 4); } },
  table(c, x, top, w, h) { rr(c, x - w / 2, top, w, 30, 8); fs(c, '#c46b3b'); for (const s of [-1, 1]) { c.fillStyle = '#8a4a2a'; c.fillRect(x + s * (w / 2 - 36) - 12, top + 30, 24, h - 30); } },
  desk(c, x, top, w, h) { DRAW.table(c, x, top, w, h); rr(c, x - w / 2 + 20, top + 30, w * 0.38, h - 40, 6); fs(c, '#a65a32'); },
  pillar(c, x, top, w, h) { rr(c, x - w / 2, top, w, h, 4); fs(c, '#d9d2e9'); c.fillStyle = 'rgba(0,0,0,0.1)'; for (let k = 1; k < 4; k++) c.fillRect(x - w / 2 + k * w / 4 - 4, top + 20, 8, h - 40); rr(c, x - w / 2 - 14, top, w + 28, 26, 4); fs(c, '#efeaff'); },
  machine(c, x, top, w, h, t) { rr(c, x - w / 2, top, w, h, 18); fs(c, '#ff8a3d'); rr(c, x - w / 2 + 24, top + 30, w - 48, h * 0.35, 10); fs(c, '#0b2530', 5);
    for (let k = 0; k < 3; k++) { c.beginPath(); c.arc(x - w / 4 + k * w / 4, top + h * 0.65, 16, 0, TAU); fs(c, Math.sin(t * 6 + k * 2) > 0 ? ['#7df9ff', '#ffd166', '#ff5d8f'][k] : '#552b14', 4); }
    c.strokeStyle = '#8aff80'; c.lineWidth = 4; c.beginPath(); for (let k = 0; k <= 20; k++) c.lineTo(x - w / 2 + 34 + k * (w - 68) / 20, top + 30 + h * 0.175 + Math.sin(k + t * 9) * h * 0.08); c.stroke(); },
  bench(c, x, top, w, h) { rr(c, x - w / 2, top, w, 26, 8); fs(c, '#d98b3a'); rr(c, x - w / 2, top - 70, w, 22, 8); fs(c, '#d98b3a'); for (const s of [-1, 1]) { c.fillStyle = INK; c.fillRect(x + s * (w / 2 - 30) - 8, top - 70, 16, h + 70); } },
  hurdle(c, x, top, w, h) { for (const s of [-1, 1]) { c.fillStyle = '#fffaf0'; c.fillRect(x + s * (w / 2 - 10) - 8, top, 16, h); } for (let k = 0; k < Math.ceil(w / 40); k++) { c.fillStyle = k % 2 ? '#fffaf0' : '#ef476f'; c.fillRect(x - w / 2 + k * 40, top, Math.min(40, w - k * 40), 30); } },
  stack(c, x, top, w, h) { const n = Math.max(1, Math.round(h / 90)), bh = h / n; for (let k = 0; k < n; k++) { const dx = (k % 2 ? 1 : -1) * 6; rr(c, x - w / 2 + dx, top + k * bh, w, bh - 4, 6); fs(c, ['#ffd166', '#06d6a0', '#ef476f', '#118ab2'][k % 4], 5); } },
  crate(c, x, top, w, h) { rr(c, x - w / 2, top, w, h, 6); fs(c, '#d9a066'); c.strokeStyle = 'rgba(90,50,20,0.55)'; c.lineWidth = 8; c.beginPath(); c.moveTo(x - w / 2 + 12, top + 12); c.lineTo(x + w / 2 - 12, top + h - 12); c.moveTo(x + w / 2 - 12, top + 12); c.lineTo(x - w / 2 + 12, top + h - 12); c.stroke();
    c.lineWidth = 6; c.strokeStyle = INK; c.strokeRect(x - w / 2 + 12, top + 12, w - 24, h - 24); },
};
DRAW.box = DRAW.crate;
DRAW.wall = (c, x, top, w, h) => { rr(c, x - w / 2, top, w, h, 4); fs(c, '#c8553d'); c.strokeStyle = 'rgba(255,240,220,0.5)'; c.lineWidth = 4;
  for (let y = top + 40, r = 0; y < top + h; y += 40, r++) { c.beginPath(); c.moveTo(x - w / 2, y); c.lineTo(x + w / 2, y); c.stroke(); for (let bx = x - w / 2 + (r % 2 ? 30 : 60); bx < x + w / 2; bx += 60) { c.beginPath(); c.moveTo(bx, y - 40); c.lineTo(bx, y); c.stroke(); } } };
// draw a solid prop; with p.breakAt it bursts into tumbling chunks + dust at that time (P.time resolves the label)
export function drawSolid(c, p, t, tBreak) {
  const y = p.y ?? FY, top = y - p.h, f = DRAW[p.type] || DRAW.crate;
  if (tBreak == null || t < tBreak) { c.save(); f(c, p.x, top, p.w, p.h, t); c.restore(); return; }
  const lt = t - tBreak, r = rng(p.x | 0), n = 10, cols = ['#d9a066', '#c8553d', '#fffaf0', '#ffd166'];
  for (let i = 0; i < n; i++) { const vx = (r() - 0.5) * 1400, vy = -400 - r() * 1200, s = 30 + r() * Math.min(70, p.w / 4), gx = p.x + (r() - 0.5) * p.w * 0.6, gy = top + r() * p.h;
    let px = gx + vx * lt, py = gy + vy * lt + 1800 * lt * lt; const ground = y - s * 0.4; let rot = lt * (r() - 0.5) * 14;
    if (py > ground) { const tl = (-vy - Math.sqrt(Math.max(0, vy * vy + 4 * 1800 * (ground - gy)))) / (-2 * 1800); px = gx + vx * Math.max(0, tl) + vx * 0.15 * clamp(lt - tl, 0, 0.4); py = ground; rot = (r() - 0.5) * 3; }
    c.save(); c.translate(px, py); c.rotate(rot); c.globalAlpha = clamp(3 - lt * 0.6); c.beginPath(); c.moveTo(-s, -s * 0.5); c.lineTo(s * 0.8, -s * 0.7); c.lineTo(s, s * 0.5); c.lineTo(-s * 0.6, s * 0.6); c.closePath(); fs(c, cols[i % 4], 5); c.restore(); }
  particles(c, 'smoke', p.x, y - p.h * 0.4, clamp(lt / 1.2), 3);
}
export const topOf = p => SOLIDS.includes(p.type) ? (p.y ?? FY) - p.h : null;

// ------------------------------------------------------------------ particles (k = 0..1 of the burst's life)
export function particles(c, kind, x, y, k, seed = 1) {
  if (k <= 0 || k >= 1) return; const r = rng(seed * 13 + 7); c.save();
  if (kind === 'confetti') for (let i = 0; i < 46; i++) { const a = -Math.PI / 2 + (r() - 0.5) * 2.2, v = 700 + r() * 900, tt = k * 1.8, px = x + Math.cos(a) * v * tt * 0.6 + Math.sin(tt * 6 + i) * 30, py = y + Math.sin(a) * v * tt + 900 * tt * tt;
    c.save(); c.translate(px, py); c.rotate(tt * 8 + i); c.globalAlpha = 1 - k * k; c.fillStyle = ['#ef476f', '#ffd166', '#06d6a0', '#118ab2', '#ff8fab', '#fff'][i % 6]; c.fillRect(-12, -6, 24, 12 * Math.abs(Math.cos(tt * 9 + i))); c.restore(); }
  else if (kind === 'sparks') { c.globalCompositeOperation = 'lighter'; for (let i = 0; i < 26; i++) { const a = r() * TAU, v = 500 + r() * 900, d = v * k * 0.5, px = x + Math.cos(a) * d, py = y + Math.sin(a) * d + 500 * k * k;
    c.beginPath(); c.moveTo(px, py); c.lineTo(px - Math.cos(a) * 40 * (1 - k), py - Math.sin(a) * 40 * (1 - k)); c.lineWidth = 6 * (1 - k); c.strokeStyle = i % 3 ? '#ffd166' : '#fff'; c.stroke(); } }
  else if (kind === 'smoke') for (let i = 0; i < 12; i++) { const a = r() * TAU, d = (80 + r() * 200) * ease.out(k), rad = (40 + r() * 60) * (0.6 + k);
    c.beginPath(); c.arc(x + Math.cos(a) * d, y + Math.sin(a) * d * 0.5 - k * 120, rad, 0, TAU); c.fillStyle = `rgba(240,235,230,${0.55 * (1 - k)})`; c.fill(); }
  else if (kind === 'splash') for (let i = 0; i < 22; i++) { const a = -Math.PI / 2 + (r() - 0.5) * 2.6, v = 500 + r() * 700, tt = k * 1.1, px = x + Math.cos(a) * v * tt, py = y + Math.sin(a) * v * tt + 1600 * tt * tt;
    c.beginPath(); c.ellipse(px, py, 10, 16, a, 0, TAU); c.fillStyle = `rgba(120,200,255,${1 - k})`; c.fill(); }
  c.restore();
}
// a portal ring: opens (k 0..0.2), spins, closes (0.8..1); col = '#ff5ac8' | '#7df9ff'
export function portalRing(c, x, y, k, t, col = '#7df9ff', r = 170) {
  if (k <= 0 || k >= 1) return; const open = k < 0.2 ? ease.out(k / 0.2) : k > 0.8 ? 1 - ease.in((k - 0.8) / 0.2) : 1;
  c.save(); c.translate(x, y); c.scale(open * 0.55, open);
  const g = c.createRadialGradient(0, 0, 0, 0, 0, r); g.addColorStop(0, '#12002e'); g.addColorStop(0.7, '#3b0a6b'); g.addColorStop(1, col); c.beginPath(); c.arc(0, 0, r, 0, TAU); c.fillStyle = g; c.fill();
  c.lineWidth = 18; c.strokeStyle = col; c.stroke(); c.lineWidth = 6; c.strokeStyle = '#fff';
  for (let i = 0; i < 3; i++) { c.beginPath(); c.arc(0, 0, r * (0.35 + i * 0.2), t * (3 + i) + i, t * (3 + i) + i + 2.2); c.stroke(); }
  c.restore(); rimGlow(c, x, y, r * 1.6, col === '#ff5ac8' ? '255,90,200' : '125,249,255', 0.35 * open);
}
