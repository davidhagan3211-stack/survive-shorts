// Prague 1618 set and props (Defenestration demo): council room, the castle wall (tall, for a vertical fall), the skyline,
// the moat slope, dung heap, angels, the Letter of Majesty scroll, coat of arms, flames. Original drawings, flat style.
import { INK, PAL, LINE, stroke, fillStroke, rng } from './style.js';
import { cached, mix, cloud } from './sets.js';

const STONE = '#c9bda4', STONE_D = '#a99c82', ROOF = '#b5452f', WOOD = '#6e4a2c';

export function windowFrame(c, u, x, y, w, h, open = 0, t = 0) {   // tall arched leaded window; casements swing open (0..1)
  c.save(); c.translate(x, y);
  c.beginPath(); c.moveTo(-w / 2 - 30, h); c.lineTo(-w / 2 - 30, 0); c.arc(0, 0, w / 2 + 30, Math.PI, 0); c.lineTo(w / 2 + 30, h); c.closePath(); fillStroke(c, u, STONE_D);
  c.beginPath(); c.moveTo(-w / 2, h); c.lineTo(-w / 2, 0); c.arc(0, 0, w / 2, Math.PI, 0); c.lineTo(w / 2, h); c.closePath();
  const g = c.createLinearGradient(0, -w / 2, 0, h); g.addColorStop(0, '#a8d4ea'); g.addColorStop(1, '#e8f2ee'); c.fillStyle = g; c.fill(); stroke(c, u);
  c.save(); c.clip(); cloud(c, -w * 0.1 + Math.sin(t * 0.3) * 20, h * 0.25, w * 0.7, '#ffffff'); c.restore();
  for (const sd of [-1, 1]) {                                         // two casements hinged at the sides
    const sw = Math.cos(open * 1.3), cw = w / 2 * sw;
    c.save(); c.translate(sd * w / 2, 0); c.scale(-sd, 1);
    c.beginPath(); c.rect(0, h * 0.02, cw, h * 0.96); c.fillStyle = `rgba(180,215,225,${0.55 * sw + 0.1})`; c.fill(); stroke(c, u, LINE.inner * 1.4);
    for (let i = 1; i < 6; i++) { c.beginPath(); c.moveTo(0, h * i / 6); c.lineTo(cw, h * i / 6 + cw * 0.3); c.moveTo(0, h * i / 6 + cw * 0.3); c.lineTo(cw, h * i / 6); stroke(c, u, 2.2, 'rgba(31,35,64,0.5)'); }
    c.restore();
  }
  c.beginPath(); c.rect(-w / 2 - 50, h, w + 100, 34); fillStroke(c, u, STONE); c.restore();
}

export function councilRoom(key = 'council') { return cached(key, 1600, 1920, c => {     // wood-panelled, tapestry, green table
  c.fillStyle = '#d8c6a0'; c.fillRect(0, 0, 1600, 1920);
  for (let x = 0; x < 1600; x += 64) { c.fillStyle = x % 128 ? 'rgba(110,74,44,0.06)' : 'rgba(110,74,44,0.11)'; c.fillRect(x, 0, 32, 1250); }
  c.beginPath(); c.moveTo(0, 150); c.lineTo(1600, 150); stroke(c, 1, 26, '#5a3e2b');
  for (let i = 0; i < 26; i++) { c.beginPath(); c.rect(i * 64, 120, 30, 30); c.fillStyle = '#5a3e2b'; c.fill(); }      // ceiling beams' ends
  c.fillStyle = WOOD; c.fillRect(0, 980, 1600, 270); for (let x = 20; x < 1600; x += 160) { c.beginPath(); c.roundRect(x, 1005, 130, 220, 8); fillStroke(c, 1, '#7a5534', 4); }
  c.beginPath(); c.roundRect(980, 300, 420, 560, 6); fillStroke(c, 1, '#7b3f78');                                       // tapestry: a lion
  c.beginPath(); c.roundRect(1010, 330, 360, 500, 4); fillStroke(c, 1, '#a24d58', 4);
  c.save(); c.translate(1190, 580); c.beginPath(); c.ellipse(0, 0, 90, 120, 0, 0, 7); fillStroke(c, 1, '#f2c94c', 5); c.beginPath(); c.arc(0, -120, 55, 0, 7); fillStroke(c, 1, '#f2c94c', 5);
  for (let k = 0; k < 9; k++) { const a = k / 9 * 6.28; c.beginPath(); c.arc(Math.cos(a) * 60, -120 + Math.sin(a) * 60, 22, 0, 7); fillStroke(c, 1, '#e0a43a', 4); } c.beginPath(); c.arc(0, -120, 45, 0, 7); fillStroke(c, 1, '#f2c94c', 4); c.restore();
  for (let i = 0; i < 9; i++) { c.beginPath(); c.moveTo(980 + i * 52, 860); c.lineTo(990 + i * 52, 900); stroke(c, 1, 6, '#e8a33d'); }
  c.fillStyle = '#8a7a60'; c.fillRect(0, 1250, 1600, 670); for (let y = 1250; y < 1920; y += 80) for (let x = (y / 80 % 2) * 80; x < 1600; x += 160) { c.fillStyle = 'rgba(31,35,64,0.08)'; c.fillRect(x, y, 80, 80); }
  c.beginPath(); c.moveTo(0, 1250); c.lineTo(1600, 1250); stroke(c, 1, 12, '#4a3020'); }); }

export function regentsTable(c, u, x, y, w) {     // the long green-clothed table, papers, inkwell and quill
  c.beginPath(); c.roundRect(x - w / 2, y, w, 70, 8); fillStroke(c, u, '#2f6b4a'); c.beginPath(); c.rect(x - w / 2 + 10, y + 70, w - 20, 160); fillStroke(c, u, '#285c40');
  for (const dx of [-0.3, 0.05, 0.28]) { c.save(); c.translate(x + dx * w, y + 22); c.rotate(dx); c.beginPath(); c.rect(-60, -24, 120, 46); fillStroke(c, u, '#f1ead8', LINE.inner); c.restore(); }
  c.beginPath(); c.roundRect(x + w * 0.38, y - 30, 44, 40, 8); fillStroke(c, u, '#1f2340'); c.beginPath(); c.moveTo(x + w * 0.4, y - 20); c.quadraticCurveTo(x + w * 0.45, y - 120, x + w * 0.5, y - 140); stroke(c, u, LINE.inner * 1.6, '#f6f1e6');
}

export function castleWall(key = 'wall') { return cached(key, 1080, 3400, c => {   // sky, the wall with the window at y 620, the moat slope at the bottom
  const g = c.createLinearGradient(0, 0, 0, 500); g.addColorStop(0, '#7fb7d8'); g.addColorStop(1, '#d6e8ec'); c.fillStyle = g; c.fillRect(0, 0, 1080, 500);
  cloud(c, 160, 200, 260, '#ffffff'); cloud(c, 900, 120, 200, '#ffffff');
  c.beginPath(); c.moveTo(0, 430); c.lineTo(0, 300); c.lineTo(540, 120); c.lineTo(1080, 300); c.lineTo(1080, 430); c.closePath(); fillStroke(c, 1, ROOF);   // roof
  for (let i = 0; i < 12; i++) { c.beginPath(); c.moveTo(i * 100, 430); c.lineTo(540 + (i * 100 - 540) * 0.0, 120); stroke(c, 1, 3, 'rgba(31,35,64,0.18)'); }
  c.fillStyle = STONE; c.fillRect(0, 430, 1080, 2400); const r = rng(8);
  for (let y = 470; y < 2830; y += 70) for (let x = (y / 70 % 2) * 70 - 70; x < 1080; x += 140) { c.beginPath(); c.rect(x + r() * 10, y, 136, 66); c.fillStyle = r() < 0.5 ? STONE : mix(STONE, STONE_D, 0.5); c.fill(); stroke(c, 1, 2.5, 'rgba(31,35,64,0.25)'); }
  c.beginPath(); c.moveTo(0, 430); c.lineTo(1080, 430); stroke(c, 1, 16, '#5a3e2b');
  for (const x of [180, 900]) { c.beginPath(); c.rect(x - 70, 1500, 140, 200); fillStroke(c, 1, '#4a4252'); c.beginPath(); c.rect(x - 90, 1700, 180, 24); fillStroke(c, 1, STONE_D); }   // lower windows
  // the moat: a steep grassy slope falling away to the right, hedges
  c.beginPath(); c.moveTo(0, 2830); c.lineTo(1080, 2700); c.lineTo(1080, 3400); c.lineTo(0, 3400); c.closePath(); fillStroke(c, 1, '#6a8f3b');
  c.beginPath(); c.moveTo(0, 2830); c.quadraticCurveTo(500, 2950, 1080, 3200); c.lineTo(1080, 3400); c.lineTo(0, 3400); c.closePath(); c.fillStyle = '#5a7d32'; c.fill();
  for (let i = 0; i < 40; i++) { const x = r() * 1080, y = 2840 + r() * 520; c.beginPath(); c.moveTo(x, y); c.lineTo(x + 8, y - 22); stroke(c, 1, 3, '#3f5f25'); } }); }

export function skyline(key = 'prague') { return cached(key, 1600, 1920, c => {   // Prague: castle and cathedral on the hill, roofs, river
  const g = c.createLinearGradient(0, 0, 0, 1100); g.addColorStop(0, '#86bcd9'); g.addColorStop(1, '#f1e6cf'); c.fillStyle = g; c.fillRect(0, 0, 1600, 1920);
  cloud(c, 300, 260, 300, '#ffffff'); cloud(c, 1200, 200, 260, '#ffffff');
  c.beginPath(); c.moveTo(0, 1000); c.quadraticCurveTo(500, 640, 1000, 760); c.quadraticCurveTo(1300, 820, 1600, 900); c.lineTo(1600, 1920); c.lineTo(0, 1920); c.closePath(); fillStroke(c, 1, '#7d9a4a');
  c.beginPath(); c.rect(250, 600, 760, 150); fillStroke(c, 1, '#efe4cc'); for (let i = 0; i < 18; i++) { c.beginPath(); c.rect(275 + i * 41, 640, 20, 34); fillStroke(c, 1, '#4a4252', 3); }   // the castle palace front
  c.beginPath(); c.moveTo(240, 600); c.lineTo(1020, 600); c.lineTo(960, 540); c.lineTo(300, 540); c.closePath(); fillStroke(c, 1, ROOF);
  // the cathedral: two spires and a big tower
  for (const [x, hh] of [[560, 420], [640, 420]]) { c.beginPath(); c.rect(x - 28, 600 - hh * 0.55, 56, hh * 0.55); fillStroke(c, 1, '#8f8a7c'); c.beginPath(); c.moveTo(x - 32, 600 - hh * 0.55); c.lineTo(x, 600 - hh); c.lineTo(x + 32, 600 - hh * 0.55); c.closePath(); fillStroke(c, 1, '#4f6a6a'); }
  c.beginPath(); c.rect(720, 330, 110, 270); fillStroke(c, 1, '#8f8a7c'); c.beginPath(); c.moveTo(712, 330); c.quadraticCurveTo(775, 200, 838, 330); c.closePath(); fillStroke(c, 1, '#4f8a7a'); c.beginPath(); c.arc(775, 420, 26, 0, 7); fillStroke(c, 1, '#e2b84a', 4);
  // the town below: red roofs, the river and the bridge
  const r = rng(4); for (let i = 0; i < 60; i++) { const x = r() * 1650 - 30, y = 1060 + r() * 260, w = 70 + r() * 60; c.beginPath(); c.rect(x, y, w, 90); fillStroke(c, 1, ['#efe4cc', '#e6d6b4', '#f3dcc0'][i % 3], 4); c.beginPath(); c.moveTo(x - 6, y); c.lineTo(x + w / 2, y - 50); c.lineTo(x + w + 6, y); c.closePath(); fillStroke(c, 1, ['#b5452f', '#c4573a', '#a43e2a'][i % 3], 4); }
  c.fillStyle = '#5f9cc0'; c.fillRect(0, 1380, 1600, 200); c.beginPath(); c.moveTo(0, 1380); c.lineTo(1600, 1380); stroke(c, 1, 6);
  for (let i = 0; i < 9; i++) { c.beginPath(); c.moveTo(i * 190 - 20, 1470); c.quadraticCurveTo(i * 190 + 75, 1380, i * 190 + 170, 1470); stroke(c, 1, 22, '#b8a88a'); } c.beginPath(); c.rect(0, 1366, 1600, 30); fillStroke(c, 1, '#b8a88a', 5);
  c.fillStyle = '#7d9a4a'; c.fillRect(0, 1580, 1600, 340); }); }

export function dungHeap(c, u, x, y, w, t = 0) {   // a steaming, fly-buzzed heap
  c.beginPath(); c.moveTo(x - w / 2, y); c.quadraticCurveTo(x - w * 0.35, y - w * 0.32, x - w * 0.1, y - w * 0.4); c.quadraticCurveTo(x + w * 0.05, y - w * 0.5, x + w * 0.2, y - w * 0.36); c.quadraticCurveTo(x + w * 0.42, y - w * 0.25, x + w / 2, y); c.closePath(); fillStroke(c, u, '#7a5a2e');
  for (const [dx, dy] of [[-0.2, -0.22], [0.08, -0.3], [0.25, -0.15]]) { c.beginPath(); c.ellipse(x + dx * w, y + dy * w, w * 0.08, w * 0.03, 0.2, 0, 7); c.fillStyle = '#5c4220'; c.fill(); }
  for (let k = 0; k < 3; k++) { const ph = (t * 0.6 + k / 3) % 1; c.beginPath(); c.moveTo(x + (k - 1) * w * 0.15, y - w * 0.4 - ph * 120); c.quadraticCurveTo(x + (k - 1) * w * 0.15 + 25 * Math.sin(ph * 9), y - w * 0.4 - ph * 120 - 30, x + (k - 1) * w * 0.15, y - w * 0.4 - ph * 120 - 60); c.globalAlpha = 1 - ph; stroke(c, u, 6, '#a2b25a'); c.globalAlpha = 1; }
  for (let k = 0; k < 5; k++) { const a = t * (5 + k) + k * 2; c.beginPath(); c.arc(x + Math.cos(a) * w * 0.35, y - w * 0.45 + Math.sin(a * 1.3) * w * 0.12, 5, 0, 7); c.fillStyle = INK; c.fill(); }
}

export function angel(c, u, x, y, s, t = 0, flip = false) {   // little cherub, flapping
  c.save(); c.translate(x, y); c.scale(flip ? -s : s, s); const uu = u / s;
  for (const k of [0, 1]) { c.save(); c.translate(-10, -40); c.rotate(-0.6 - Math.sin(t * 18 + k) * 0.5 - k * 0.35); c.beginPath(); c.ellipse(-50, 0, 55, 24, 0.3, 0, 7); fillStroke(c, uu, '#ffffff'); c.restore(); }
  c.beginPath(); c.ellipse(0, 0, 38, 46, 0, 0, 7); fillStroke(c, uu, '#f6f1e6'); c.beginPath(); c.arc(0, -70, 34, 0, 7); fillStroke(c, uu, PAL.skins[0]);
  for (const sd of [-1, 1]) { c.beginPath(); c.arc(sd * 12, -72, 4, 0, 7); c.fillStyle = INK; c.fill(); } c.beginPath(); c.arc(0, -60, 9, 0.2, 2.9); stroke(c, uu, 3);
  c.beginPath(); c.ellipse(0, -114, 26, 7, 0, 0, 7); c.lineWidth = 7 * uu; c.strokeStyle = '#f6d365'; c.stroke(); c.restore();
}

export function scroll(c, u, x, y, w, open = 1, title = '', rot = 0) {   // the Letter of Majesty: unrolls downward, wax seal
  const h = w * 1.25 * open; c.save(); c.translate(x, y); c.rotate(rot);
  c.beginPath(); c.rect(-w / 2, 0, w, h); fillStroke(c, u, '#f3e7c6');
  if (open > 0.4) { c.globalAlpha = Math.min(1, (open - 0.4) * 3); c.font = `900 ${w * 0.085}px "Inter", sans-serif`; c.fillStyle = INK; c.textAlign = 'center'; title.split('\n').forEach((l, i) => c.fillText(l, 0, w * 0.17 + i * w * 0.1));
    for (let i = 0; i < 6; i++) { c.beginPath(); c.moveTo(-w * 0.35, w * 0.42 + i * w * 0.09); c.lineTo(w * (0.35 - (i % 3) * 0.08), w * 0.42 + i * w * 0.09); stroke(c, u, 4, 'rgba(31,35,64,0.35)'); }
    c.beginPath(); c.arc(w * 0.22, h - w * 0.16, w * 0.09, 0, 7); fillStroke(c, u, '#b8323a', LINE.inner); c.globalAlpha = 1; }
  for (const yy of [0, h]) { c.beginPath(); c.roundRect(-w / 2 - 16, yy - 18, w + 32, 36, 18); fillStroke(c, u, '#e2d3a8'); }
  c.restore();
}

export function coatOfArms(c, u, x, y, s, k = 1) {   // the Hohenfall joke: a shield with a little falling man and a window
  if (k <= 0) return; c.save(); c.translate(x, y); c.scale(s * k, s * k); const uu = u / s;
  c.beginPath(); c.moveTo(-120, -150); c.lineTo(120, -150); c.lineTo(120, 20); c.quadraticCurveTo(110, 130, 0, 170); c.quadraticCurveTo(-110, 130, -120, 20); c.closePath(); fillStroke(c, uu, '#2c3d6b');
  c.beginPath(); c.moveTo(0, -150); c.lineTo(0, 165); stroke(c, uu, 4, 'rgba(255,255,255,0.25)');
  c.beginPath(); c.rect(-80, -120, 56, 80); fillStroke(c, uu, '#a8d4ea', 5);                     // the window
  c.save(); c.translate(20, 30); c.rotate(0.6); c.beginPath(); c.arc(0, -40, 16, 0, 7); fillStroke(c, uu, '#f2c94c', 5);   // a gold falling man
  c.beginPath(); c.moveTo(0, -24); c.lineTo(0, 20); c.moveTo(-26, -14); c.lineTo(0, -6); c.lineTo(28, -22); c.moveTo(0, 20); c.lineTo(-18, 52); c.moveTo(0, 20); c.lineTo(22, 48); stroke(c, uu, 9, '#f2c94c'); c.restore();
  for (let i = 0; i < 3; i++) { c.beginPath(); c.moveTo(-60 + i * 30, -20 + i * 30); c.lineTo(-40 + i * 30, 0 + i * 30); stroke(c, uu, 5, 'rgba(255,255,255,0.6)'); }   // motion lines
  c.restore();
}

export function flame(c, u, x, y, s, t = 0, seed = 1) {   // a cartoon flame for the map
  const f = 1 + Math.sin(t * 14 + seed) * 0.12; c.save(); c.translate(x, y); c.scale(s, s * f);
  c.beginPath(); c.moveTo(0, 0); c.bezierCurveTo(-28, -6, -30, -40, -6, -70); c.bezierCurveTo(-4, -50, 10, -48, 8, -64); c.bezierCurveTo(30, -40, 30, -6, 0, 0); fillStroke(c, u / s, '#ef5b4c', 4);
  c.beginPath(); c.moveTo(0, -4); c.bezierCurveTo(-14, -8, -14, -26, -2, -40); c.bezierCurveTo(12, -26, 14, -8, 0, -4); c.fillStyle = '#f2c94c'; c.fill(); c.restore();
}
