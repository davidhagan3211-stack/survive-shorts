// Minute Mayhem history style: palette, line weights, textures, captions (style guide: ../STYLE_GUIDE.md).
// Every drawing function takes a Canvas 2D context and a unit `u` (1 = 1080 px wide frame), so the same code
// draws thumbnails, contact sheets and full 1080x1920 frames.
export const INK = '#1f2340';            // outline: deep navy, never pure black
export const PAL = {
  ink: INK, paper: '#f4e9d2', paperDark: '#e3d3b0',
  coral: '#ef5b4c', mustard: '#f2b33d', teal: '#2a9d8f', sky: '#8ecae6', navy: '#26357a',
  plum: '#7b3f78', moss: '#6a8f3b', rust: '#b5562e', sand: '#e9c98b', stone: '#a9a39a',
  skins: ['#f6d2b8', '#eab48f', '#c98b62', '#9a6340', '#6b4128'],
  hair: ['#2c2230', '#5b3a29', '#a0612f', '#d9a441', '#c9c3bb', '#f1eee8'],
  shade: 'rgba(31,35,64,0.18)', light: 'rgba(255,255,255,0.35)',
};
export const LINE = { main: 7, inner: 3.5, map: 5 };   // px at u = 1 (1080 wide)

export function rng(seed) { let s = seed >>> 0 || 1; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); }

export function stroke(c, u, w = LINE.main, col = INK) { c.lineWidth = w * u; c.strokeStyle = col; c.lineJoin = 'round'; c.lineCap = 'round'; c.stroke(); }
export function fillStroke(c, u, fill, w = LINE.main) { c.fillStyle = fill; c.fill(); stroke(c, u, w); }

export function grain(c, x, y, w, h, amount = 18, seed = 7) {      // printed-paper grain over a region
  const r = rng(seed), img = c.getImageData(x, y, w, h), d = img.data;
  for (let i = 0; i < d.length; i += 4) { const n = (r() - 0.5) * amount; d[i] += n; d[i + 1] += n; d[i + 2] += n; }
  c.putImageData(img, x, y);
}

export function halftone(c, path, col, step, rad) {           // dot pattern inside a path (neutral map land, skies)
  c.save(); c.clip(path); c.fillStyle = col; const b = c.canvas;
  for (let y = 0; y < b.height; y += step) for (let x = (y / step) % 2 ? step / 2 : 0; x < b.width; x += step) {
    c.beginPath(); c.arc(x, y, rad, 0, 7); c.fill(); }
  c.restore();
}

// Captions: 1-4 words, cream capitals, thick navy outline, the key word in coral, a small pop-in scale.
// composition audit (render_video.mjs --audit): text elements report their on-screen box; no effect on the picture
export function noteBox(c, kind, x0, y0, x1, y1) { const L = globalThis.__LBL; if (!L) return; const m = c.getTransform();
  const P = [[x0, y0], [x1, y0], [x0, y1], [x1, y1]].map(([x, y]) => [m.a * x + m.c * y + m.e, m.b * x + m.d * y + m.f]);
  L.push({ kind, x0: Math.min(...P.map(p => p[0])), y0: Math.min(...P.map(p => p[1])), x1: Math.max(...P.map(p => p[0])), y1: Math.max(...P.map(p => p[1])) }); }
export function caption(c, u, cx, cy, words, key = [], pop = 1) {
  c.save(); c.translate(cx, cy); c.scale(pop, pop); c.rotate(-0.025);
  c.font = `900 ${78 * u}px "Inter", "Arial Black", sans-serif`; c.textBaseline = 'middle'; c.textAlign = 'left';
  const gap = 26 * u, parts = words.split(' '), ws = parts.map(p => c.measureText(p).width + gap), tot = ws.reduce((a, b) => a + b, 0);
  const fit = Math.min(1, 960 * u / (tot - gap)); c.scale(fit, fit);
  let x = -(tot - gap) / 2;
  noteBox(c, 'caption', x, -48 * u, x + tot - gap, 48 * u);
  parts.forEach((p, i) => {
    c.lineWidth = 16 * u; c.strokeStyle = INK; c.lineJoin = 'round'; c.strokeText(p, x, 0);
    c.fillStyle = key.includes(i) ? PAL.coral : '#fff6df'; c.fillText(p, x, 0); x += ws[i];
  });
  c.restore();
}

// The channel's own recurring gag device: the MAYHEM METER (a dial that climbs as the story escalates).
export function mayhemMeter(c, u, x, y, level) {
  c.save(); c.translate(x, y); noteBox(c, 'meter', -150 * u, -40 * u, 150 * u, 70 * u);
  c.beginPath(); c.roundRect(-150 * u, -40 * u, 300 * u, 110 * u, 26 * u); fillStroke(c, u, PAL.paper);
  const segs = 8;
  for (let i = 0; i < segs; i++) {
    c.beginPath(); c.roundRect((-128 + i * 32) * u, -18 * u, 26 * u, 44 * u, 6 * u);
    fillStroke(c, u, i < level ? [PAL.teal, PAL.teal, PAL.mustard, PAL.mustard, PAL.coral, PAL.coral, PAL.coral, PAL.coral][i] : '#d9ccb0', LINE.inner);
  }
  c.font = `900 ${24 * u}px "Inter", "Arial Black", sans-serif`; c.fillStyle = INK; c.textAlign = 'center';
  c.fillText('MAYHEM', 0, 52 * u); c.restore();
}
