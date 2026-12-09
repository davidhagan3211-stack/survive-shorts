// Layered environments for the history engine: reusable scenery assets (Australian wheat belt first) drawn in the
// channel style, cached once into off-screen layers, then composited per frame with a depth (parallax) camera.
import { INK, PAL, LINE, stroke, fillStroke, rng } from './style.js';

export const mix = (a, b, k) => { const p = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)), A = p(a), B = p(b);
  return '#' + A.map((v, i) => Math.round(v + (B[i] - v) * k).toString(16).padStart(2, '0')).join(''); };

// ---------------------------------------------------------------- layer cache + camera
const CACHE = new Map();
export function cached(key, w, h, fn) { if (CACHE.has(key)) return CACHE.get(key);
  const cv = document.createElement('canvas'); cv.width = w; cv.height = h; fn(cv.getContext('2d')); CACHE.set(key, cv); return cv; }
// draw a layer (canvas) placed at world (x, y) seen by cam {x, y, z} with parallax depth d (0 = sky, 1 = action plane)
export function blit(c, layer, cam, d, x = 0, y = 0) {
  const z = 1 + (cam.z - 1) * d;
  c.save(); c.translate(540, 960); c.scale(z, z); c.translate(-540 - (cam.x || 0) * d, -960 - (cam.y || 0) * d);
  c.drawImage(layer, x, y); c.restore(); }
export function plane(c, cam, d, fn) {                  // draw live (animated) content on a depth plane
  const z = 1 + (cam.z - 1) * d; c.save(); c.translate(540, 960); c.scale(z, z); c.translate(-540 - (cam.x || 0) * d, -960 - (cam.y || 0) * d); fn(); c.restore(); }

// ---------------------------------------------------------------- scenery assets (x, y = base centre)
export function gumTree(c, x, y, h, seed = 1, haze = 0, sky = '#f6c48a') {
  const r = rng(seed), lw = Math.max(2, LINE.main * (h / 700)), col = k => mix(k, sky, haze);
  const trunk = () => { c.beginPath(); c.moveTo(x - h * 0.05, y); c.bezierCurveTo(x - h * 0.03, y - h * 0.3, x + h * 0.05, y - h * 0.45, x + h * 0.01, y - h * 0.62);
    c.lineTo(x + h * 0.04, y - h * 0.6); c.bezierCurveTo(x + h * 0.1, y - h * 0.4, x + h * 0.04, y - h * 0.25, x + h * 0.06, y); c.closePath(); };
  const br = []; for (let i = 0; i < 5; i++) { const a = -1.2 + i * 0.6 + (r() - 0.5) * 0.3, L = h * (0.25 + r() * 0.15), sy = y - h * (0.4 + r() * 0.2);
    br.push([x, sy, x + Math.sin(a) * L, sy - Math.cos(a) * L * 0.9]); }
  c.lineCap = 'round'; for (const [x0, y0, x1, y1] of br) { c.beginPath(); c.moveTo(x0, y0); c.quadraticCurveTo((x0 + x1) / 2, y1 + h * 0.05, x1, y1); c.lineWidth = h * 0.035 + lw * 2; c.strokeStyle = col(INK); c.stroke(); c.lineWidth = h * 0.035; c.strokeStyle = col('#e8dccb'); c.stroke(); }
  trunk(); c.fillStyle = col('#efe4d2'); c.fill(); c.lineWidth = lw; c.strokeStyle = col(INK); c.stroke();
  c.save(); trunk(); c.clip(); for (let i = 0; i < 6; i++) { c.beginPath(); c.ellipse(x + (r() - 0.3) * h * 0.08, y - r() * h * 0.6, h * 0.02, h * 0.06, 0, 0, 7); c.fillStyle = col('#c9b9a0'); c.fill(); } c.restore();
  for (const pass of [0, 1]) for (const [, , x1, y1] of br) for (let k = 0; k < 4; k++) {               // drooping leaf clumps
    const cx = x1 + (r() - 0.5) * h * 0.22, cy = y1 + (r() - 0.6) * h * 0.12, w = h * (0.12 + r() * 0.08);
    c.beginPath(); c.ellipse(cx, cy + (pass ? 0 : h * 0.02), w, w * 0.55, 0, 0, 7);
    if (pass === 0) { c.fillStyle = col(INK); c.fill(); } else { c.fillStyle = col(k % 2 ? '#7f9460' : '#6e8452'); c.fill();
      c.beginPath(); c.ellipse(cx - w * 0.2, cy - w * 0.15, w * 0.6, w * 0.28, 0, 0, 7); c.fillStyle = col('#9bb07a'); c.fill(); } }
}
export function homestead(c, x, y, s = 1) {            // weatherboard farmhouse, corrugated-iron roof, verandah, chimney
  c.save(); c.translate(x, y); c.scale(s, s); const u = 1 / s;
  c.beginPath(); c.rect(230, -330, 50, 120); fillStroke(c, u, '#a8553a');
  c.beginPath(); c.rect(-300, -220, 600, 220); fillStroke(c, u, '#efe2c4');
  for (let i = 1; i < 10; i++) { c.beginPath(); c.moveTo(-300, -220 + i * 22); c.lineTo(300, -220 + i * 22); stroke(c, u, 2.5, 'rgba(31,35,64,0.22)'); }
  c.beginPath(); c.moveTo(-340, -210); c.lineTo(-250, -360); c.lineTo(250, -360); c.lineTo(340, -210); c.closePath(); fillStroke(c, u, '#a9b0b5');
  for (let i = -320; i < 330; i += 18) { c.beginPath(); c.moveTo(i, -212); c.lineTo(i * 0.74, -358); stroke(c, u, 2.5, 'rgba(31,35,64,0.3)'); }
  c.beginPath(); c.moveTo(-360, -200); c.lineTo(360, -200); c.lineTo(400, -140); c.lineTo(-400, -140); c.closePath(); fillStroke(c, u, '#bcc3c7');
  for (const wx of [-200, 120]) { c.beginPath(); c.rect(wx, -120, 90, 80); fillStroke(c, u, '#3d4a63'); c.beginPath(); c.moveTo(wx + 45, -120); c.lineTo(wx + 45, -40); c.moveTo(wx, -80); c.lineTo(wx + 90, -80); stroke(c, u, 4, '#efe2c4'); }
  c.beginPath(); c.rect(-30, -140, 70, 140); fillStroke(c, u, '#7a4b2e');
  for (const px of [-380, -130, 160, 380]) { c.beginPath(); c.rect(px - 7, -140, 14, 140); fillStroke(c, u, '#d8c9a8', LINE.inner); }
  c.fillStyle = 'rgba(31,35,64,0.18)'; c.fillRect(-300, -140, 600, 30);
  c.restore(); }
export function windmill(c, x, y, h, t = 0) {
  c.save(); c.translate(x, y); const w = h * 0.22;
  for (const s of [-1, 1]) { c.beginPath(); c.moveTo(s * w, 0); c.lineTo(s * w * 0.12, -h); stroke(c, 1, 8); stroke(c, 1, 4, '#8a8f99'); }
  for (let i = 1; i < 6; i++) { const k = i / 6, yy = -h * k, ww = w * (1 - k * 0.88); c.beginPath(); c.moveTo(-ww, yy); c.lineTo(ww, yy * 0.98 - h / 6 * 0.6); c.moveTo(ww, yy); c.lineTo(-ww, yy * 0.98 - h / 6 * 0.6); stroke(c, 1, 3, '#5c626e'); }
  c.translate(0, -h); c.save(); c.rotate(t * 2.2);
  for (let i = 0; i < 12; i++) { c.rotate(Math.PI / 6); c.beginPath(); c.moveTo(h * 0.04, -h * 0.025); c.lineTo(h * 0.2, -h * 0.04); c.lineTo(h * 0.2, h * 0.03); c.lineTo(h * 0.04, h * 0.02); c.closePath(); fillStroke(c, 1, '#d8dde0', 3); }
  c.restore(); c.beginPath(); c.arc(0, 0, h * 0.035, 0, 7); fillStroke(c, 1, '#5c626e', 4);
  c.beginPath(); c.moveTo(-h * 0.02, 0); c.lineTo(-h * 0.22, -h * 0.02); c.lineTo(-h * 0.24, h * 0.06); c.closePath(); fillStroke(c, 1, PAL.coral, 4);
  c.restore(); }
export function tank(c, x, y, h) { c.beginPath(); c.rect(x - h * 0.45, y - h, h * 0.9, h); fillStroke(c, 1, '#b8bfc4');
  for (let i = 1; i < 8; i++) { c.beginPath(); c.moveTo(x - h * 0.45, y - h * i / 8); c.lineTo(x + h * 0.45, y - h * i / 8); stroke(c, 1, 2.5, 'rgba(31,35,64,0.3)'); }
  c.beginPath(); c.moveTo(x - h * 0.5, y - h); c.lineTo(x, y - h * 1.2); c.lineTo(x + h * 0.5, y - h); c.closePath(); fillStroke(c, 1, '#a1a8ad');
  c.fillStyle = 'rgba(31,35,64,0.15)'; c.fillRect(x + h * 0.15, y - h, h * 0.3, h); }
export function shed(c, x, y, s = 1) { c.save(); c.translate(x, y); c.scale(s, s); const u = 1 / s;
  c.beginPath(); c.rect(-220, -200, 440, 200); fillStroke(c, u, '#b7bcc0'); for (let i = -200; i < 220; i += 20) { c.beginPath(); c.moveTo(i, -200); c.lineTo(i, 0); stroke(c, u, 2.5, 'rgba(31,35,64,0.28)'); }
  c.beginPath(); c.moveTo(-250, -190); c.lineTo(250, -250); c.lineTo(250, -215); c.lineTo(-250, -160); c.closePath(); fillStroke(c, u, '#9ea5aa');
  c.beginPath(); c.rect(-80, -150, 160, 150); fillStroke(c, u, '#3b3530'); c.restore(); }
export function stook(c, x, y, h, col = '#e2b04c') { c.beginPath(); c.moveTo(x - h * 0.35, y); c.lineTo(x - h * 0.12, y - h); c.lineTo(x + h * 0.12, y - h); c.lineTo(x + h * 0.35, y); c.closePath(); fillStroke(c, 1, col, Math.max(2, h / 40));
  for (let i = -3; i <= 3; i++) { c.beginPath(); c.moveTo(x + i * h * 0.04, y - h); c.lineTo(x + i * h * 0.09, y); stroke(c, 1, Math.max(1.5, h / 80), 'rgba(140,90,20,0.5)'); }
  c.beginPath(); c.rect(x - h * 0.18, y - h * 0.62, h * 0.36, h * 0.07); fillStroke(c, 1, '#b5562e', Math.max(1.5, h / 80)); }
export function rock(c, x, y, w, seed = 1, col = '#b9a48a') { const r = rng(seed); c.beginPath(); c.moveTo(x - w / 2, y);
  for (let i = 0; i <= 6; i++) { const a = Math.PI + i * Math.PI / 6; c.lineTo(x + Math.cos(a) * w / 2 * (0.8 + r() * 0.3), y + Math.sin(a) * w * 0.38 * (0.8 + r() * 0.4)); }
  c.closePath(); fillStroke(c, 1, col, Math.max(2, w / 30)); c.beginPath(); c.ellipse(x - w * 0.1, y - w * 0.18, w * 0.18, w * 0.07, -0.2, 0, 7); c.fillStyle = 'rgba(255,255,255,0.25)'; c.fill(); }
export function tuft(c, x, y, h, col = '#8a9a52', seed = 1) { const r = rng(seed); for (let i = 0; i < 7; i++) { const a = -0.9 + i * 0.3 + (r() - 0.5) * 0.2;
  c.beginPath(); c.moveTo(x, y); c.quadraticCurveTo(x + Math.sin(a) * h * 0.3, y - h * 0.6, x + Math.sin(a) * h * 0.7, y - h * Math.cos(a) * (0.8 + r() * 0.3)); stroke(c, 1, Math.max(2, h / 14), col); } }
export function saltbush(c, x, y, w, col = '#94a27a') { for (const [dx, dy, k] of [[-0.3, 0, 0.5], [0.25, 0, 0.55], [0, -0.25, 0.6]]) { c.beginPath(); c.ellipse(x + dx * w, y + dy * w * 0.6, w * k * 0.6, w * k * 0.42, 0, Math.PI, 0); c.closePath(); fillStroke(c, 1, col, Math.max(2, w / 40)); } }
export function cloud(c, x, y, w, col = '#fff6e4') { c.fillStyle = col; for (const [dx, dy, r] of [[-0.3, 0.05, 0.22], [0, -0.08, 0.3], [0.3, 0.03, 0.22], [0.12, 0.1, 0.2], [-0.12, 0.1, 0.2]]) { c.beginPath(); c.arc(x + dx * w, y + dy * w, r * w, 0, 7); c.fill(); }
  c.fillStyle = 'rgba(214,150,110,0.25)'; c.fillRect(x - w * 0.5, y + w * 0.12, w, w * 0.08); }
export function ridge(c, x0, x1, y, amp, col, seed = 1, step = 90) { const r = rng(seed); c.beginPath(); c.moveTo(x0, 4000); c.lineTo(x0, y);
  for (let x = x0; x <= x1; x += step) c.lineTo(x, y - amp * (0.3 + r() * 0.7) * (0.6 + 0.4 * Math.sin(x * 0.004 + seed)));
  c.lineTo(x1, 4000); c.closePath(); c.fillStyle = col; c.fill(); }
export function bellTent(c, x, y, h) { c.beginPath(); c.moveTo(x - h * 0.6, y); c.quadraticCurveTo(x - h * 0.25, y - h * 0.6, x, y - h); c.quadraticCurveTo(x + h * 0.25, y - h * 0.6, x + h * 0.6, y); c.closePath(); fillStroke(c, 1, '#d9cfae', Math.max(2, h / 60));
  c.beginPath(); c.moveTo(x, y - h * 0.55); c.lineTo(x - h * 0.13, y); c.lineTo(x + h * 0.13, y); c.closePath(); fillStroke(c, 1, '#5b4a35', Math.max(2, h / 80)); }
export function postsAndWire(c, x0, x1, y, h, gap = 200, broken = -1) {
  for (let x = x0, i = 0; x <= x1; x += gap, i++) { c.save(); c.translate(x, y); if (i === broken) c.rotate(0.6); c.beginPath(); c.rect(-h * 0.05, -h, h * 0.1, h); fillStroke(c, 1, '#8a6a46', Math.max(2, h / 40)); c.restore(); }
  for (const k of [0.75, 0.45]) { c.beginPath(); c.moveTo(x0, y - h * k); c.lineTo(x1, y - h * k); stroke(c, 1, Math.max(1.5, h / 70), 'rgba(31,35,64,0.6)'); } }

// ---------------------------------------------------------------- whole backdrops (cached layers)
// Wheat-belt panorama: sky + clouds (d 0.1), far ridges with haze (d 0.25), homestead/windmill/gums (d 0.55), field (d 1).
export function wheatbelt(key, opts = {}) {
  const Wd = opts.w || 2600, sky0 = opts.sky0 || '#f2a564', sky1 = opts.sky1 || '#fde7bd', horizon = opts.horizon || 980;
  const sky = cached(key + 'sky', Wd, 1920, c => { const g = c.createLinearGradient(0, 0, 0, horizon); g.addColorStop(0, sky0); g.addColorStop(1, sky1); c.fillStyle = g; c.fillRect(0, 0, Wd, 1920);
    c.beginPath(); c.arc(Wd * 0.62, horizon - 330, 110, 0, 7); c.fillStyle = '#fff4d6'; c.fill(); c.beginPath(); c.arc(Wd * 0.62, horizon - 330, 170, 0, 7); c.fillStyle = 'rgba(255,244,214,0.3)'; c.fill();
    const r = rng(4); for (let i = 0; i < 7; i++) cloud(c, r() * Wd, 180 + r() * 380, 180 + r() * 160); });
  const far = cached(key + 'far', Wd, 1920, c => { ridge(c, 0, Wd, horizon + 5, 300, mix('#9a6f6a', sky1, 0.45), 3, 70); ridge(c, 0, Wd, horizon + 10, 100, mix('#b07f55', sky1, 0.3), 5, 60);
    const r = rng(8); for (let i = 0; i < 22; i++) gumTree(c, r() * Wd, horizon + 10 + r() * 20, 120 + r() * 60, i + 3, 0.45, sky1); });
  const mid = cached(key + 'mid', Wd, 1920, c => { c.fillStyle = opts.ground || '#e0ad55'; c.fillRect(0, horizon, Wd, 1920);
    for (let i = 0; i < 12; i++) { c.beginPath(); c.moveTo(0, horizon + 20 + i * i * 7); c.lineTo(Wd, horizon + 30 + i * i * 7); stroke(c, 1, 3, 'rgba(150,100,40,0.25)'); }
    if (opts.farm !== false) { homestead(c, Wd * 0.3, horizon + 140, 0.55); tank(c, Wd * 0.3 + 230, horizon + 140, 110); shed(c, Wd * 0.47, horizon + 135, 0.45); }
    const r = rng(12); for (let i = 0; i < 9; i++) gumTree(c, (i * 0.11 + r() * 0.05) * Wd, horizon + 150 + r() * 40, 330 + r() * 120, 40 + i, 0.15, sky1);
    if (opts.stooks !== false) for (let i = 0; i < 18; i++) stook(c, r() * Wd, horizon + 200 + r() * 90, 60 + r() * 20);
    else for (let i = 0; i < 26; i++) saltbush(c, r() * Wd, horizon + 120 + r() * 200, 50 + r() * 50);
    postsAndWire(c, 0, Wd, horizon + 300, 90, 170); });
  return { sky, far, mid, horizon, w: Wd };
}
export function drawWheatbelt(c, B, cam, t = 0, windmillAt = null) {
  blit(c, B.sky, cam, 0.08, -300); blit(c, B.far, cam, 0.25, -300); blit(c, B.mid, cam, 0.55, -300);
  if (windmillAt) plane(c, cam, 0.55, () => windmill(c, windmillAt[0], windmillAt[1], windmillAt[2], t));
}
// Live wheat band with wind (front plane). eaten = fraction of stalks gone.
export function wheatBand(c, x0, x1, y, h, t, eaten = 0, seed = 3, step = 11) { const r = rng(seed);
  for (let x = x0; x < x1; x += step) { const k = r(), lean = Math.sin(t * 1.4 + x * 0.013) * h * 0.06;
    if (k < eaten) { c.beginPath(); c.moveTo(x, y); c.lineTo(x + 3, y - h * 0.18); stroke(c, 1, 4, '#9a6e28'); continue; }
    const hh = h * (0.75 + k * 0.35); c.beginPath(); c.moveTo(x, y); c.quadraticCurveTo(x + lean * 0.3, y - hh * 0.5, x + lean, y - hh); stroke(c, 1, Math.max(2.5, h / 55), k > 0.5 ? '#c88d22' : '#b07a1c');
    c.beginPath(); c.ellipse(x + lean, y - hh - h * 0.06, h * 0.025, h * 0.08, lean * 0.004, 0, 7); c.fillStyle = k > 0.5 ? '#f0bf4f' : '#e3a83c'; c.fill(); }
}
export function haze(c, y0, y1, col, a = 0.35) { const g = c.createLinearGradient(0, y0, 0, y1); g.addColorStop(0, col.replace(')', `,${a})`).replace('rgb', 'rgba')); g.addColorStop(1, col.replace(')', ',0)').replace('rgb', 'rgba')); c.fillStyle = g; c.fillRect(0, y0, 1080, y1 - y0); }
export function motes(c, t, n = 30, col = 'rgba(255,240,200,0.55)') { const r = rng(91); c.fillStyle = col; for (let i = 0; i < n; i++) { const x = (r() * 1080 + t * (20 + r() * 30)) % 1080, y = (r() * 1700 + Math.sin(t + i) * 20); c.beginPath(); c.arc(x, y, 2 + r() * 3, 0, 7); c.fill(); } }
