// Procedural maps in the channel style from Natural Earth (public domain, npm world-atlas): parchment land,
// teal sea with wave marks, thick navy coastlines, highlighted regions, dashed routes, pins and stamp labels.
import { INK, PAL, LINE, stroke, fillStroke, halftone } from './style.js';

export function projector(bbox, x, y, w, h) {          // Mercator fitted into a box; bbox = [lon0, lat0, lon1, lat1]
  const my = lat => Math.log(Math.tan(Math.PI / 4 + lat * Math.PI / 360));
  const [a, b, cc, d] = bbox, sx = w / (cc - a), y0 = my(d), y1 = my(b), sy = h / (y0 - y1), s = Math.min(sx, sy * (Math.PI / 180) * 1);
  const k = Math.min(w / ((cc - a) * Math.PI / 180), h / (y0 - y1));
  const ox = x + (w - k * (cc - a) * Math.PI / 180) / 2, oy = y + (h - k * (y0 - y1)) / 2;
  return ([lon, lat]) => [ox + k * (lon - a) * Math.PI / 180, oy + k * (y0 - my(lat))];
}

export function pathOf(geom, P) {                       // GeoJSON (Multi)Polygon -> Path2D
  const path = new Path2D(), polys = geom.type === 'Polygon' ? [geom.coordinates] : geom.coordinates;
  for (const poly of polys) for (const ring of poly) ring.forEach((pt, i) => { const [x, y] = P(pt); i ? path.lineTo(x, y) : path.moveTo(x, y); });
  return path;
}

export function sea(c, u, x, y, w, h, t = 0) {
  c.fillStyle = '#5fa8b8'; c.fillRect(x, y, w, h);
  c.strokeStyle = 'rgba(255,255,255,0.35)'; c.lineWidth = 4 * u; c.lineCap = 'round';
  for (let j = 0; j < 14; j++) for (let i = 0; i < 6; i++) {
    const wx = x + ((i * 190 + j * 70 + t * 20) % w), wy = y + j * h / 14 + 20 * u;
    c.beginPath(); c.moveTo(wx, wy); c.quadraticCurveTo(wx + 15 * u, wy - 10 * u, wx + 30 * u, wy); c.quadraticCurveTo(wx + 45 * u, wy + 10 * u, wx + 60 * u, wy); c.stroke();
  }
}

export function land(c, u, path, fill = PAL.paper) {
  c.save(); c.shadowColor = 'rgba(31,35,64,0.35)'; c.shadowOffsetY = 10 * u; c.shadowBlur = 0; c.fillStyle = fill; c.fill(path); c.restore();
  halftone(c, path, 'rgba(31,35,64,0.07)', 14 * u, 2.2 * u);
}

export function coast(c, u, path) { c.lineWidth = LINE.map * u * 1.4; c.strokeStyle = INK; c.lineJoin = 'round'; c.stroke(path); }

export function route(c, u, pts, progress = 1) {      // dashed coral route with an arrow head, drawn up to `progress`
  const n = Math.max(2, Math.round(pts.length * progress));
  c.save(); c.setLineDash([22 * u, 16 * u]); c.beginPath(); pts.slice(0, n).forEach(([x, y], i) => i ? c.lineTo(x, y) : c.moveTo(x, y));
  c.lineWidth = 16 * u; c.strokeStyle = INK; c.lineCap = 'round'; c.stroke(); c.lineWidth = 9 * u; c.strokeStyle = PAL.coral; c.stroke(); c.restore();
  const [x1, y1] = pts[n - 1], [x0, y0] = pts[n - 2], a = Math.atan2(y1 - y0, x1 - x0);
  c.save(); c.translate(x1, y1); c.rotate(a); c.beginPath(); c.moveTo(18 * u, 0); c.lineTo(-14 * u, -16 * u); c.lineTo(-14 * u, 16 * u); c.closePath(); fillStroke(c, u, PAL.coral, LINE.inner * 1.4); c.restore();
}

export function pin(c, u, x, y, col = PAL.coral) {
  c.beginPath(); c.moveTo(x, y); c.bezierCurveTo(x - 34 * u, y - 40 * u, x - 26 * u, y - 80 * u, x, y - 80 * u); c.bezierCurveTo(x + 26 * u, y - 80 * u, x + 34 * u, y - 40 * u, x, y);
  fillStroke(c, u, col); c.beginPath(); c.arc(x, y - 56 * u, 10 * u, 0, 7); fillStroke(c, u, PAL.paper, LINE.inner);
}

export function stamp(c, u, x, y, text, sub) {         // label as a rubber stamp on a paper tag
  c.save(); c.translate(x, y); c.rotate(-0.05); c.font = `900 ${40 * u}px "Inter", "Arial Black", sans-serif`; const w = c.measureText(text).width + 50 * u;
  c.beginPath(); c.roundRect(-w / 2, -38 * u, w, sub ? 106 * u : 76 * u, 14 * u); fillStroke(c, u, PAL.paper);
  c.fillStyle = INK; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(text, 0, 0);
  if (sub) { c.font = `700 ${28 * u}px "Inter", Arial, sans-serif`; c.fillStyle = PAL.rust; c.fillText(sub, 0, 40 * u); }
  c.restore();
}
