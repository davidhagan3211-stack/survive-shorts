// GRAYSCALE WORLD KITS (owner-approved art direction 2026-12-14; compositions channel2/stickman/simple/env_sheet_v1.jpg).
// Illustrated grayscale worlds with ink outlines, layered depth and simple shadows; colour is left to the characters'
// clothes, key items and lights (selective colour). World space like every kit: the floor line is y = 1600, the camera
// sees x = 0..W plus margins. GRAY_POST draws the emotional lighting OVER the actors (night darkness, light pools).
//   forest    trail through a grayscale forest, mountains behind (world.night: true = moonlit)
//   river     a riverbank: snowy mountains, valley mist, the river behind the walking line (world.night ok)
//   house     a calm daytime interior: wall, window with daylight, picture, door, floor boards
//   nightroom a night interior: moonlit window, curtains, shelf; one warm light at world.light [x, y] (a candle/lamp)
//   street    a city street at night: buildings with a few warm windows, pavement, road, street lamps with light pools
const FY = 1600, INK = '#1d1d1d', g = (v) => `rgb(${v},${v},${v})`;
let seed = 1; const R = () => ((seed = (seed * 16807) % 2147483647) / 2147483647), reseed = (s) => { seed = s; };
function poly(c, pts, fill, lw = 4, stroke = INK) { c.beginPath(); pts.forEach((p, i) => i ? c.lineTo(p[0], p[1]) : c.moveTo(p[0], p[1])); c.closePath();
  if (fill) { c.fillStyle = fill; c.fill(); } if (lw) { c.lineWidth = lw; c.strokeStyle = stroke; c.lineJoin = 'round'; c.stroke(); } }
function vgrad(c, x0, y0, x1, y1, stops) { const gr = c.createLinearGradient(0, y0, 0, y1); stops.forEach(([k, col]) => gr.addColorStop(k, col)); c.fillStyle = gr; c.fillRect(x0, y0, x1 - x0, y1 - y0); }
function glow(c, x, y, r, col) { const gr = c.createRadialGradient(x, y, 0, x, y, r); gr.addColorStop(0, col); gr.addColorStop(1, 'rgba(0,0,0,0)');
  c.save(); c.globalCompositeOperation = 'lighter'; c.fillStyle = gr; c.fillRect(x - r, y - r, 2 * r, 2 * r); c.restore(); }
function blobs(c, cs, fill, lw) { c.save(); c.lineWidth = lw * 2; c.strokeStyle = INK; for (const [x, y, r] of cs) { c.beginPath(); c.arc(x, y, r, 0, 7); c.stroke(); }
  c.fillStyle = fill; for (const [x, y, r] of cs) { c.beginPath(); c.arc(x, y, r, 0, 7); c.fill(); } c.restore(); }
function tree(c, x, gy, h, shade, lw = 4, sway = 0) {
  poly(c, [[x - h * 0.035, gy], [x - h * 0.025, gy - h * 0.55], [x + h * 0.025, gy - h * 0.55], [x + h * 0.04, gy]], g(Math.max(0, shade - 45)), lw);
  const cs = []; for (let i = 0; i < 7; i++) cs.push([x + (R() - 0.5) * h * 0.42 + sway, gy - h * (0.62 + R() * 0.3), h * (0.13 + R() * 0.1)]);
  blobs(c, cs, g(shade), lw);
  c.save(); c.strokeStyle = g(Math.max(0, shade - 35)); c.lineWidth = lw * 0.6; c.lineCap = 'round';
  for (let i = 0; i < 6; i++) { const [cx, cy, r] = cs[i % cs.length]; c.beginPath(); c.arc(cx + (R() - 0.5) * r, cy + (R() - 0.3) * r, r * 0.35, 0.2, 2.2); c.stroke(); } c.restore();
}
function pine(c, x, gy, h, shade, lw = 3) {
  poly(c, [[x - h * 0.03, gy], [x - h * 0.03, gy - h * 0.2], [x + h * 0.03, gy - h * 0.2], [x + h * 0.03, gy]], g(Math.max(0, shade - 40)), lw);
  const T = [[0.15, 0.55, 0.34], [0.38, 0.75, 0.27], [0.6, 1, 0.19]].map(([b, t, w]) => [[x - h * w, gy - h * b], [x, gy - h * t], [x + h * w, gy - h * b]]);
  c.save(); c.lineWidth = lw * 2; c.strokeStyle = INK; c.lineJoin = 'round'; for (const t of T) { poly(c, t, null, 0); c.stroke(); }
  c.fillStyle = g(shade); for (const t of T) { poly(c, t, null, 0); c.fill(); } c.restore();
}
function mountains(c, base, peaks, shade, lw, snow) {
  for (const [x, h, w] of peaks) { const P = [x, base - h];
    poly(c, [[x - w, base], P, [x + w * 0.15, base]], g(shade), 0); poly(c, [P, [x + w, base], [x + w * 0.15, base]], g(shade - 22), 0);
    c.save(); c.strokeStyle = g(shade - 40); c.lineWidth = lw * 0.6; for (let k = 1; k < 4; k++) { c.beginPath(); c.moveTo(P[0] + w * 0.08 * k, P[1] + h * 0.18 * k); c.lineTo(P[0] + w * 0.22 * k, P[1] + h * 0.26 * k); c.stroke(); } c.restore();
    if (snow) poly(c, [P, [x - w * 0.2, base - h * 0.78], [x - w * 0.08, base - h * 0.83], [x + w * 0.02, base - h * 0.76], [x + w * 0.12, base - h * 0.84], [x + w * 0.2, base - h * 0.8]], g(242), lw * 0.7, g(shade - 50));
    poly(c, [[x - w, base], P, [x + w, base]], null, lw, g(shade - 70)); }
}
function grass(c, x0, x1, y0, y1, n, shade) { c.save(); c.strokeStyle = g(shade); c.lineWidth = 3; c.lineCap = 'round';
  for (let i = 0; i < n; i++) { const x = x0 + R() * (x1 - x0), y = y0 + R() * (y1 - y0), s = 10 + (y - y0) / (y1 - y0 + 1) * 16;
    c.beginPath(); c.moveTo(x - s * 0.5, y - s); c.lineTo(x, y); c.lineTo(x + s * 0.4, y - s * 1.1); c.moveTo(x, y); c.lineTo(x + s * 0.05, y - s * 1.3); c.stroke(); } c.restore(); }
function ground(c, X0, X1, top, col, edge) { poly(c, [[X0, top], [X1, top], [X1, FY + 1500], [X0, FY + 1500]], col, 0); if (edge) { c.strokeStyle = edge; c.lineWidth = 4; c.beginPath(); c.moveTo(X0, top); c.lineTo(X1, top); c.stroke(); } }
function moonSky(c, X0, X1, x, y) { vgrad(c, X0, -2400, X1, FY, [[0, '#141a26'], [0.7, '#2a3346'], [1, '#3a4256']]);
  for (let i = 0; i < 60; i++) { c.fillStyle = 'rgba(230,235,245,0.8)'; c.fillRect(X0 + R() * (X1 - X0), -2200 + R() * 2600, 3, 3); }
  glow(c, x, y, 320, 'rgba(200,210,235,0.45)'); c.fillStyle = '#e9ecf2'; c.beginPath(); c.arc(x, y, 80, 0, 7); c.fill(); }
const K = {
  forest(c, W, t, w = {}) { const X0 = -1500, X1 = W + 1500; reseed(21);
    if (w.night) moonSky(c, X0, X1, W * 0.7, 200); else vgrad(c, X0, -2400, X1, FY, [[0, g(236)], [0.7, g(214)], [1, g(198)]]);
    mountains(c, FY - 420, [[X0 + 500, 520, 460], [W * 0.3, 700, 520], [W * 0.85, 560, 480], [X1 - 400, 640, 500]], 206, 3, true);
    for (let x = X0; x < X1; x += 85) pine(c, x + R() * 30, FY - 300 + R() * 20, 330 + R() * 140, 184, 2.5);
    ground(c, X0, X1, FY - 320, g(178));
    for (let x = X0 + 100; x < X1; x += 240 + R() * 80) tree(c, x, FY - 170 + R() * 40, 700 + R() * 200, 150, 3.5, Math.sin(t * 0.8 + x) * 4);
    poly(c, [[X0, FY - 60], [X1, FY - 60], [X1, FY + 150], [X0, FY + 150]], g(208), 3, g(150));                            // the trail
    grass(c, X0, X1, FY - 150, FY - 70, 260, 128); grass(c, X0, X1, FY + 170, FY + 900, 320, 118);
    for (let i = 0; i < 30; i++) blobs(c, [[X0 + R() * (X1 - X0), FY + 200 + R() * 600, 14 + R() * 20]], g(186), 3);
  },
  river(c, W, t, w = {}) { const X0 = -1500, X1 = W + 1500; reseed(33);
    if (w.night) moonSky(c, X0, X1, W * 0.3, 260); else vgrad(c, X0, -2400, X1, FY, [[0, g(226)], [0.6, g(210)], [1, g(196)]]);
    mountains(c, FY - 380, [[X0 + 300, 820, 560], [W * 0.25, 1050, 640], [W * 0.75, 880, 560], [X1 - 300, 980, 600]], 198, 3, true);
    vgrad(c, X0, FY - 640, X1, FY - 360, [[0, 'rgba(240,240,240,0)'], [1, 'rgba(240,240,240,0.85)']]);
    for (let x = X0; x < X1; x += 210 + R() * 60) tree(c, x, FY - 330, 420 + R() * 140, 126, 3);
    poly(c, [[X0, FY - 350], [X1, FY - 350], [X1, FY - 40], [X0, FY - 40]], g(194), 0);                                   // the river
    c.save(); c.strokeStyle = g(232); c.lineWidth = 4; c.lineCap = 'round'; for (let i = 0; i < 90; i++) { const x = X0 + R() * (X1 - X0), y = FY - 330 + R() * 280, l = 20 + (y - FY + 330) * 0.2, d = Math.sin(t * 1.4 + i) * 12;
      c.beginPath(); c.moveTo(x - l + d, y); c.quadraticCurveTo(x + d, y - 6, x + l + d, y); c.stroke(); } c.restore();
    ground(c, X0, X1, FY - 40, g(168), g(120)); grass(c, X0, X1, FY + 30, FY + 900, 300, 118);
    for (let i = 0; i < 26; i++) blobs(c, [[X0 + R() * (X1 - X0), FY + 120 + R() * 700, 16 + R() * 24]], g(184), 3);
  },
  house(c, W, t) { const X0 = -1500, X1 = W + 1500; reseed(4);
    poly(c, [[X0, -2400], [X1, -2400], [X1, FY], [X0, FY]], g(226), 0);
    poly(c, [[X0, FY - 420], [X1, FY - 420], [X1, FY], [X0, FY]], g(204), 4, g(150));                                         // wainscot
    for (let x = X0; x < X1; x += 120) { c.strokeStyle = g(185); c.lineWidth = 3; c.beginPath(); c.moveTo(x, FY - 410); c.lineTo(x, FY - 10); c.stroke(); }
    for (const wx of [W * 0.2, W * 0.85, W * 1.6]) { poly(c, [[wx - 190, 420], [wx + 190, 420], [wx + 190, 980], [wx - 190, 980]], g(236), 8, g(70));
      vgrad(c, wx - 186, 424, wx + 186, 976, [[0, g(250)], [1, g(222)]]); tree(c, wx + 60, 990, 380, 170, 2.5); poly(c, [[wx - 190, 420], [wx + 190, 420], [wx + 190, 980], [wx - 190, 980]], null, 8, g(70));
      c.strokeStyle = g(70); c.lineWidth = 8; c.beginPath(); c.moveTo(wx, 420); c.lineTo(wx, 980); c.moveTo(wx - 190, 700); c.lineTo(wx + 190, 700); c.stroke();
      c.save(); c.globalCompositeOperation = 'lighter'; c.fillStyle = 'rgba(255,255,245,0.07)'; poly(c, [[wx - 190, 980], [wx + 190, 980], [wx + 520, FY + 200], [wx + 40, FY + 200]], c.fillStyle, 0); c.restore(); }
    for (const px of [W * 0.52, W * 1.25]) { poly(c, [[px - 110, 560], [px + 110, 560], [px + 110, 720], [px - 110, 720]], g(150), 6); poly(c, [[px - 80, 590], [px + 80, 590], [px + 80, 690], [px - 80, 690]], g(205), 3); }
    poly(c, [[X0 + 700, 880], [X0 + 1060, 880], [X0 + 1060, FY], [X0 + 700, FY]], g(160), 6); c.fillStyle = INK; c.beginPath(); c.arc(X0 + 1010, 1260, 12, 0, 7); c.fill();   // a door
    ground(c, X0, X1, FY, g(186), g(110)); for (let k = 1; k < 10; k++) { c.strokeStyle = g(166); c.lineWidth = 3; c.beginPath(); c.moveTo(X0, FY + k * k * 12); c.lineTo(X1, FY + k * k * 12); c.stroke(); }
  },
  nightroom(c, W, t, w = {}) { const X0 = -1500, X1 = W + 1500; reseed(5);
    poly(c, [[X0, -2400], [X1, -2400], [X1, FY], [X0, FY]], g(96), 0);
    for (let y = -2400; y < FY; y += 110) { c.strokeStyle = g(86); c.lineWidth = 3; c.beginPath(); c.moveTo(X0, y); c.lineTo(X1, y); c.stroke(); }
    const wx = w.window ?? W * 0.62; poly(c, [[wx - 220, 360], [wx + 220, 360], [wx + 220, 1060], [wx - 220, 1060]], '#28324a', 10, g(40));
    glow(c, wx + 70, 520, 200, 'rgba(200,210,235,0.5)'); c.fillStyle = '#e9ecf2'; c.beginPath(); c.arc(wx + 70, 520, 56, 0, 7); c.fill();
    for (let i = 0; i < 14; i++) { c.fillStyle = 'rgba(230,235,245,0.8)'; c.fillRect(wx - 200 + R() * 400, 380 + R() * 320, 3, 3); }
    for (let i = 0; i < 6; i++) tree(c, wx - 190 + i * 76, 1060, 220 + R() * 100, 42, 2);
    c.strokeStyle = g(40); c.lineWidth = 10; c.beginPath(); c.moveTo(wx, 360); c.lineTo(wx, 1060); c.moveTo(wx - 220, 710); c.lineTo(wx + 220, 710); c.stroke(); poly(c, [[wx - 220, 360], [wx + 220, 360], [wx + 220, 1060], [wx - 220, 1060]], null, 10, g(40));
    for (const [x0, d] of [[wx - 300, 1], [wx + 300, -1]]) { poly(c, [[x0, 300], [x0 + d * 140, 300], [x0 + d * 110, 1160], [x0 - d * 20, 1160]], g(78), 4);
      c.strokeStyle = g(62); c.lineWidth = 3; for (let k = 1; k < 4; k++) { c.beginPath(); c.moveTo(x0 + d * 34 * k, 310); c.lineTo(x0 + d * 28 * k, 1150); c.stroke(); } }
    poly(c, [[W * 0.1, 720], [W * 0.1 + 300, 720], [W * 0.1 + 300, 742], [W * 0.1, 742]], g(60), 4); poly(c, [[W * 0.1 + 30, 580], [W * 0.1 + 130, 580], [W * 0.1 + 130, 720], [W * 0.1 + 30, 720]], g(110), 4);
    ground(c, X0, X1, FY, g(70), g(50)); for (let x = X0; x < X1; x += 160) { c.strokeStyle = g(58); c.lineWidth = 3; c.beginPath(); c.moveTo(x, FY); c.lineTo(x + (x - W / 2) * 0.6, FY + 1400); c.stroke(); }
  },
  street(c, W, t) { const X0 = -1500, X1 = W + 1500; reseed(9);
    vgrad(c, X0, -2400, X1, FY, [[0, g(30)], [0.7, g(58)], [1, g(74)]]);
    for (let x = X0; x < X1;) { const w = 260 + R() * 220, top = 150 + R() * 700, s = 70 + Math.round(R() * 30);
      poly(c, [[x, top], [x + w, top], [x + w, FY - 120], [x, FY - 120]], g(s), 5);
      for (let wy = top + 50; wy < FY - 220; wy += 120) for (let wx = x + 30; wx < x + w - 50; wx += 80) { const lit = R() < 0.22;
        poly(c, [[wx, wy], [wx + 44, wy], [wx + 44, wy + 66], [wx, wy + 66]], lit ? '#f4c25b' : g(s - 34), 3); if (lit) glow(c, wx + 22, wy + 33, 90, 'rgba(255,190,90,0.25)'); }
      x += w + 10; }
    poly(c, [[X0, FY - 120], [X1, FY - 120], [X1, FY + 40], [X0, FY + 40]], g(122), 4);                                        // pavement (actors stand at FY)
    ground(c, X0, X1, FY + 40, g(52)); c.strokeStyle = g(150); c.lineWidth = 10; c.setLineDash([70, 60]); c.beginPath(); c.moveTo(X0, FY + 320); c.lineTo(X1, FY + 320); c.stroke(); c.setLineDash([]);
    for (const lx of lamps(W)) { poly(c, [[lx - 8, 600], [lx + 8, 600], [lx + 8, FY - 60], [lx - 8, FY - 60]], g(30), 3); poly(c, [[lx, 600], [lx + 140, 600], [lx + 140, 616], [lx, 616]], g(30), 3); poly(c, [[lx + 102, 616], [lx + 178, 616], [lx + 164, 648], [lx + 116, 648]], g(30), 3); }
  },
};
const lamps = (W) => { const out = []; for (let x = -1200; x < W + 1500; x += 1100) out.push(x + 300); return out; };
// emotional lighting, drawn OVER the actors
const POST = {
  forest(c, W, t, w = {}) { if (w.night) night(c, W, 0.5); },
  river(c, W, t, w = {}) { if (w.night) night(c, W, 0.5); },
  nightroom(c, W, t, w = {}) { const [lx, ly] = w.light || [W * 0.5, FY - 330], f = 1 + Math.sin(t * 9) * 0.02 + Math.sin(t * 23) * 0.015;
    const gr = c.createRadialGradient(lx, ly, 140, lx, ly, 1250 * f); gr.addColorStop(0, 'rgba(8,8,14,0)'); gr.addColorStop(1, 'rgba(8,8,14,0.72)'); c.fillStyle = gr; c.fillRect(-1500, -2400, W + 3000, 5600);
    glow(c, lx, ly, 820 * f, 'rgba(255,150,60,0.36)'); glow(c, lx, ly, 170 * f, 'rgba(255,210,120,0.55)'); },
  street(c, W, t) { night(c, W, 0.32); for (const lx of lamps(W)) { const x = lx + 140;
    c.save(); c.globalCompositeOperation = 'lighter'; const gr = c.createLinearGradient(0, 648, 0, FY + 60); gr.addColorStop(0, 'rgba(255,200,110,0.32)'); gr.addColorStop(1, 'rgba(255,200,110,0.05)');
    c.fillStyle = gr; poly(c, [[x - 24, 648], [x + 24, 648], [x + 420, FY + 60], [x - 420, FY + 60]], gr, 0); c.restore();
    glow(c, x, 650, 130, 'rgba(255,220,150,0.8)'); glow(c, x, FY - 40, 460, 'rgba(255,190,100,0.28)'); } },
};
function night(c, W, a) { c.fillStyle = `rgba(10,12,22,${a})`; c.fillRect(-1500, -2400, W + 3000, 5600); }
export const GRAY_KITS = K;
export const GRAY_POST = POST;
// the bed of a solid (furniture) in a grayscale kit: drawn through a grayscale filter so colour stays on characters + key items
export const GRAY_KINDS = Object.keys(K);
