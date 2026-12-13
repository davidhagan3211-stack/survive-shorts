// Operation Mincemeat (1943) sets, props and headgear: additions only (nothing in the other engine files is changed).
// Original drawings in the channel's flat style: dock basement, war-room, night sea, Spanish beach and office, Berlin room,
// cemetery; the briefcase, canister, submarine, telegraph strip, gravestone and small animals.
import { INK, PAL, LINE, stroke, fillStroke, rng } from './style.js';
import { person } from './character.js';
import { cached, cloud } from './sets.js';

export const rr = (c, x, y, w, h, r, fill, lw) => { c.beginPath(); c.roundRect(x, y, w, h, r); fillStroke(c, 1, fill, lw ?? LINE.inner); };
export const ell = (c, x, y, rx, ry, fill, lw, rot = 0) => { c.beginPath(); c.ellipse(x, y, rx, ry, rot, 0, 7); fillStroke(c, 1, fill, lw ?? LINE.inner); };
export const poly = (c, pts, fill, lw) => { c.beginPath(); pts.forEach(([x, y], i) => i ? c.lineTo(x, y) : c.moveTo(x, y)); c.closePath(); fillStroke(c, 1, fill, lw ?? LINE.inner); };
export const ln = (c, x1, y1, x2, y2, w = 4, col = INK) => { c.beginPath(); c.moveTo(x1, y1); c.lineTo(x2, y2); stroke(c, 1, w, col); };
export const txt = (c, s, x, y, px, col = INK, o = {}) => { c.save(); c.font = `900 ${px}px "Inter", "Arial Black", sans-serif`; c.textAlign = o.align || 'center'; c.textBaseline = 'middle';
  if (o.rot) { c.translate(x, y); c.rotate(o.rot); x = 0; y = 0; } if (o.out) { c.lineWidth = o.out; c.strokeStyle = INK; c.lineJoin = 'round'; c.strokeText(s, x, y); } c.fillStyle = col; c.fillText(s, x, y); c.restore(); };

// ------------------------------------------------------------------ people: person() plus headgear and glasses
export const CAST = {
  MONTAGU: { costume: 'noble', tint: { torso: '#3b404c', sleeve: '#3b404c', legs: '#2c2f3a', buttons: '#9aa0ad' }, skin: 0, bw: 0.78, hy: 1.1, hr: 0.95, moustache: '#2c2230', gear: ['bowler'] },
  CHOL: { costume: 'hbc', tint: { torso: '#6b4f3a', sleeve: '#6b4f3a', legs: '#4a4e3a', waistcoat: '#d9b44a' }, skin: 1, bw: 1.35, belly: 1.2, hr: 1.1, hat: 'flat', moustache: '#6b3a22' },
  CLERK: { costume: 'roman', tint: { torso: '#7a4a7a', sleeve: '#efe6d6', skirt: true }, skin: 0, hairColor: '#5b3a29', bw: 0.9, gear: ['bun', 'glasses'] },
  TYPIST: { costume: 'roman', tint: { torso: '#3f6b78', sleeve: '#efe6d6' }, skin: 1, hairColor: '#2c2230', bw: 0.9, gear: ['bun'] },
  CLERKM: { costume: 'clerk17', tint: { torso: '#7b7f8a', sleeve: '#7b7f8a', legs: '#4a4a55', ruff: null }, skin: 0, bw: 0.95, gear: ['glasses'], hat: null },
  SAILOR: { costume: 'naval', tint: { epaulettes: null }, skin: 1, bw: 1.0, gear: ['sou'] },
  FISHER: { costume: 'settler', tint: { torso: '#3f5f8a', sleeve: '#3f5f8a', legs: '#5a4a30', checks: false, braces: '#3a2a1e' }, skin: 2, bw: 1.1, belly: 1.1, moustache: '#2c2230', gear: ['beret'] },
  OFFICIAL: { costume: 'governor', skin: 1, bw: 1.0, moustache: '#2c2230', gear: ['bowler'] },
  GERMAN: { costume: 'kaiser', tint: { torso: '#5c6358', sleeve: '#5c6358', legs: '#3a3f38', epaulettes: '#c9c3bb', sash: null }, skin: 0, bw: 1.0, hr: 1.05, gear: ['peak', 'monocle'] },
  CHURCHILL: { costume: 'governor', tint: { torso: '#26304a', sleeve: '#26304a', waistcoat: '#d9d2c0' }, skin: 0, bw: 1.35, belly: 1.3, hr: 1.15, hairStyle: 'bald', gear: ['bowl', 'cigar'] },
  MARINE: { costume: 'bluecoat', tint: { torso: '#2c3d6b', sleeve: '#2c3d6b', legs: '#2c3d6b', buttons: '#d9b44a' }, skin: 0, bw: 0.9, gear: ['rm'] },
  SOLDIER: { costume: 'soldier', skin: 1, bw: 1.0, gear: ['tin'] },
};
const GEAR = {
  bowler(c, r, T) { ell(c, 0, -T * 0.52, r * 1.12, r * 0.15, '#25262e'); c.beginPath(); c.moveTo(-r * 0.78, -T * 0.52); c.quadraticCurveTo(-r * 0.8, -T * 1.42, 0, -T * 1.42); c.quadraticCurveTo(r * 0.8, -T * 1.42, r * 0.78, -T * 0.52); c.closePath(); fillStroke(c, 1, '#2c2d36', LINE.inner); rr(c, -r * 0.78, -T * 0.7, r * 1.56, r * 0.14, 2, '#7a2a2a', 2.5); },
  peak(c, r, T, k) { ell(c, 0, -T * 0.78, r * 0.98, r * 0.34, '#5c6358'); rr(c, -r * 0.95, -T * 0.78, r * 1.9, r * 0.22, 4, '#3f453c', 3); poly(c, [[r * 0.2, -T * 0.58], [r * (0.7 + 0.7 * k), -T * 0.5], [r * (0.7 + 0.7 * k), -T * 0.42], [r * 0.2, -T * 0.5]], '#25282a', 3); ell(c, 0, -T * 0.7, r * 0.1, r * 0.1, '#c9a24a', 2); },
  rm(c, r, T, k) { ell(c, 0, -T * 0.78, r * 0.98, r * 0.34, '#f1eee8'); rr(c, -r * 0.95, -T * 0.78, r * 1.9, r * 0.22, 4, '#2c3d6b', 3); poly(c, [[r * 0.2, -T * 0.58], [r * (0.7 + 0.7 * k), -T * 0.5], [r * (0.7 + 0.7 * k), -T * 0.42], [r * 0.2, -T * 0.5]], '#1e1e24', 3); ell(c, 0, -T * 0.7, r * 0.11, r * 0.11, '#d9b44a', 2); },
  sou(c, r, T) { c.beginPath(); c.moveTo(-r * 1.15, -T * 0.4); c.quadraticCurveTo(-r * 0.9, -T * 1.35, 0, -T * 1.3); c.quadraticCurveTo(r * 0.9, -T * 1.35, r * 0.95, -T * 0.55); c.lineTo(r * 0.3, -T * 0.6); c.lineTo(-r * 0.2, -T * 0.45); c.closePath(); fillStroke(c, 1, '#f2c230', LINE.inner); ln(c, -r * 0.7, -T * 0.5, -r * 0.6, T * 0.1, 3, '#b8901a'); },
  beret(c, r, T) { ell(c, r * 0.12, -T * 0.92, r * 1.05, r * 0.38, '#2a2f55', LINE.inner, -0.12); ell(c, r * 0.2, -T * 1.3, r * 0.07, r * 0.07, '#2a2f55', 2.5); },
  tin(c, r, T) { c.beginPath(); c.ellipse(0, -T * 0.7, r * 1.12, r * 0.62, 0, Math.PI, 0); c.closePath(); fillStroke(c, 1, '#6b7a4a', LINE.inner); ell(c, 0, -T * 0.7, r * 1.15, r * 0.12, '#58663a', 3); },
  bowl(c, r, T) { c.beginPath(); c.ellipse(0, -T * 0.8, r * 1.0, r * 0.46, 0, Math.PI, 0); c.closePath(); fillStroke(c, 1, '#2a2a30', LINE.inner); ell(c, 0, -T * 0.8, r * 1.1, r * 0.12, '#1e1e24', 3); },
  bun(c, r, T) { ell(c, -r * 0.55, -T * 0.88, r * 0.42, r * 0.42, '#5b3a29', LINE.inner); ell(c, -r * 0.55, -T * 0.88, r * 0.14, r * 0.14, '#7a523a', 2); },
  glasses(c, r, T, k) { const sx = k * r * 0.42, sc = 1 - 0.32 * k; for (const s of [-1, 1]) { if (s < 0 && k > 0.8) continue; const x = sx + s * r * 0.36 * sc * (s < 0 ? 1 - 0.4 * k : 1); c.beginPath(); c.ellipse(x, r * 0.02, r * 0.27 * sc, r * 0.27, 0, 0, 7); stroke(c, 1, 3.5, '#2a2a33'); } ln(c, sx - r * 0.1 * sc, r * 0.0, sx + r * 0.1 * sc, r * 0.0, 3, '#2a2a33'); },
  monocle(c, r, T, k) { const x = k * r * 0.42 + r * 0.36 * (1 - 0.3 * k) * (k > 0.8 ? 1 : 1); c.beginPath(); c.ellipse(x, r * 0.02, r * 0.3, r * 0.3, 0, 0, 7); stroke(c, 1, 3.5, '#c9a24a'); ln(c, x, r * 0.32, x + r * 0.2, r * 1.0, 2.5, '#c9a24a'); },
  cigar(c, r, T, k) { const x = k * r * 0.4 + r * 0.45; ln(c, x, r * 0.62, x + r * 0.7, r * 0.5, 9, '#7a4a2a'); ell(c, x + r * 0.75, r * 0.5, r * 0.07, r * 0.07, '#ef5b4c', 2); },
};
// person() + gear. p.rot rotates the whole person about the feet (lying down). p.gear: list of GEAR names.
export function who(c, p) {
  const gear = [...(p.gear || [])], h = p.h, r = h * 0.21 * (p.hr || 1), ps = p.pose || {}, lean = ps.lean || 0, tilt = ps.tilt || 0, flip = p.flip ? -1 : 1, hyS = p.hy || 1;
  const hy = -h * 0.5 - r * 0.92, k = Math.max(0, Math.min(1, p.turn || 0));
  c.save(); c.translate(p.x, p.y); c.rotate(p.rot || 0);
  person(c, 1, { ...p, x: 0, y: 0, gear: undefined });
  if (!p.back || true) { c.save(); c.translate(-hy * Math.sin(lean) * flip, hy * Math.cos(lean)); c.rotate(flip * (lean + tilt)); c.scale(flip, 1);
    for (const g of gear) if (GEAR[g] && !(p.back && ['glasses', 'monocle', 'cigar'].includes(g))) { c.save(); if (p.back) c.scale(1, 1); GEAR[g](c, r, r * hyS, k); c.restore(); }
    c.restore(); }
  c.restore();
}

// ------------------------------------------------------------------ props
export function briefcase(c, x, y, s = 1, rot = 0, chain = 0) {   // x, y = centre; chain 0..1 draws a chain trailing to the lower left
  c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s);
  if (chain > 0) { c.beginPath(); c.moveTo(-60, 20); c.bezierCurveTo(-140, 90, -170, 40, -230 * chain, 120); c.lineWidth = 9; c.strokeStyle = INK; c.setLineDash([14, 6]); c.stroke(); c.lineWidth = 5; c.strokeStyle = '#c9ced6'; c.stroke(); c.setLineDash([]); }
  rr(c, -85, -50, 170, 110, 14, '#8a5a30', 6); rr(c, -26, -72, 52, 28, 10, 'rgba(0,0,0,0)', 7); rr(c, -85, -8, 170, 10, 0, '#6a431f', 3);
  rr(c, -70, -32, 18, 14, 3, '#d9b44a', 2.5); rr(c, 52, -32, 18, 14, 3, '#d9b44a', 2.5); ell(c, 0, 4, 11, 9, '#d9b44a', 3); c.restore();
}
export function canister(c, x, y, s = 1, lid = 0, label = '') {    // horizontal steel canister, open end faces left. x, y = centre. lid 0 (off) .. 1 (clamped)
  c.save(); c.translate(x, y); c.scale(s, s);
  rr(c, -220, -92, 460, 184, 70, '#aeb7bd', 7); for (const bx of [-130, 40, 170]) rr(c, bx, -92, 22, 184, 4, '#8f99a1', 3.5);
  rr(c, -190, -66, 110, 40, 10, 'rgba(255,255,255,0.35)', 0); txt(c, '1943', 90, -2, 54, '#f6f1e6', { out: 10 }); txt(c, 'OPTICAL INSTRUMENTS', 20, 58, 26, '#2c3d6b', { align: 'center' });
  ell(c, -220, 0, 34, 92, '#2c3036', 7); ell(c, -228, 0, 18, 66, '#14161a', 3);
  if (lid > 0) { c.save(); c.translate(-220, 0); c.scale(Math.max(0.05, lid), 1); ell(c, 0, 0, 36, 94, '#c9d0d6', 7); c.restore(); }
  c.restore();
}
export function lidDisc(c, x, y, s = 1, rot = 0) { c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s); ell(c, 0, 0, 40, 100, '#c9d0d6', 7); ell(c, 0, 0, 24, 66, 'rgba(0,0,0,0)', 3); ln(c, -8, -70, -8, 70, 3, '#8f99a1'); c.restore(); }
export function stretcher(c, x, y, L = 520, s = 1, rot = 0) {    // x, y = centre of the canvas; with a blanket-wrapped Major lying on it (head cap to the right)
  c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s);
  ln(c, -L / 2 - 50, 26, L / 2 + 50, 26, 12, '#7a5534'); ln(c, -L / 2 - 50, 26, L / 2 + 50, 26, 6, '#a87a4a');
  rr(c, -L / 2, -14, L, 46, 8, '#c9b48a', 4.5);
  // the Major: blanket bundle, boots at left, head with a marine cap at right
  rr(c, -L / 2 + 20, -62, L * 0.7, 80, 36, '#7a8a5a', 6); for (const bx of [-0.3, -0.05, 0.2]) ln(c, -L / 2 + 20 + L * (0.35 + bx), -58, -L / 2 + 20 + L * (0.35 + bx), 14, 3, '#5a6a3c');
  poly(c, [[-L / 2 + 6, -20], [-L / 2 - 36, -34], [-L / 2 - 40, -4], [-L / 2 + 6, 4]], '#1e1e24', 5);
  ell(c, L / 2 - 52, -40, 52, 48, '#f6d2b8', 6); ln(c, L / 2 - 66, -44, L / 2 - 50, -50, 4); ln(c, L / 2 - 38, -46, L / 2 - 22, -42, 4); c.beginPath(); c.arc(L / 2 - 46, -22, 7, 0.1, 3.0); stroke(c, 1, 3.5);
  c.beginPath(); c.ellipse(L / 2 - 52, -80, 56, 22, 0, Math.PI, 0); c.closePath(); fillStroke(c, 1, '#f1eee8', 5); rr(c, L / 2 - 108, -86, 112, 16, 3, '#2c3d6b', 3); ell(c, L / 2 - 52, -78, 8, 8, '#d9b44a', 2);
  c.restore();
}
export function submarine(c, x, y, s = 1, t = 0, hatch = 0) {   // surfaced, nose left; x, y = waterline centre
  c.save(); c.translate(x, y + Math.sin(t * 1.6) * 6); c.scale(s, s);
  c.beginPath(); c.moveTo(-420, 0); c.quadraticCurveTo(-400, -70, -240, -76); c.lineTo(360, -70); c.quadraticCurveTo(470, -60, 480, 0); c.quadraticCurveTo(420, 56, 200, 60); c.lineTo(-240, 60); c.quadraticCurveTo(-400, 56, -420, 0); c.closePath(); fillStroke(c, 1, '#2c3544', 7);
  ln(c, -380, -16, 440, -16, 3, 'rgba(255,255,255,0.12)'); rr(c, -60, -170, 190, 110, 22, '#38435a', 7); rr(c, 20, -230, 70, 70, 10, '#38435a', 6); ln(c, 56, -230, 56, -262, 6); ln(c, 56, -262, 100, -262, 6);
  for (let i = 0; i < 3; i++) ell(c, -20 + i * 55, -118, 14, 14, '#f2d27a', 3);
  rr(c, -50, -178, 170, 16, 4, '#26303f', 4);
  if (hatch > 0) { ell(c, 250, -72, 36, 12, '#14161a', 4); }
  ell(c, -330, -12, 14, 14, '#f2d27a', 3.5); txt(c, 'P-219', 190, -24, 28, '#8e9bb0', {});
  c.restore();
}
export function gull(c, x, y, s = 1, t = 0, rot = 0) { c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s); const w = Math.sin(t * 9) * 26;
  c.beginPath(); c.moveTo(-70, -10 - w); c.quadraticCurveTo(-30, -40 - w, 0, 0); c.quadraticCurveTo(30, -40 - w, 70, -10 - w); c.quadraticCurveTo(30, -12, 0, 12); c.quadraticCurveTo(-30, -12, -70, -10 - w); c.closePath(); fillStroke(c, 1, '#f6f1e6', 5);
  ell(c, 0, 4, 22, 14, '#f6f1e6', 4); ell(c, 24, -2, 10, 9, '#f6f1e6', 3.5); poly(c, [[32, -2], [48, 2], [32, 4]], '#f2b33d', 3); ell(c, 27, -5, 2.5, 2.5, INK, 0); c.restore(); }
export function crab(c, x, y, s = 1, t = 0, pose = 0) { c.save(); c.translate(x, y); c.scale(s, s); const w = Math.sin(t * 8) * 4 + pose * 14;
  for (const sd of [-1, 1]) { for (let i = 0; i < 3; i++) ln(c, sd * 20, -4, sd * (44 + i * 6), 10 + i * 4, 4, '#c8453a'); ln(c, sd * 32, -22, sd * 52, -48 - w, 6, '#c8453a'); ell(c, sd * 56, -56 - w, 13, 11, '#d9533f', 3.5); }
  ell(c, 0, -6, 34, 22, '#d9533f', 4.5); ln(c, -10, -26, -10, -38, 3); ln(c, 10, -26, 10, -38, 3); ell(c, -10, -40, 5, 5, '#fff', 2.5); ell(c, 10, -40, 5, 5, '#fff', 2.5); ell(c, -10, -40, 2, 2, INK, 0); ell(c, 10, -40, 2, 2, INK, 0); c.restore(); }
export function fish(c, x, y, s = 1, rot = 0, flop = 0, col = '#6aa6c8') { c.save(); c.translate(x, y); c.rotate(rot + Math.sin(flop) * 0.25); c.scale(s, s);
  poly(c, [[-62, 0], [-92, -26], [-92, 26]], col, 4); c.beginPath(); c.ellipse(0, 0, 66, 30, 0, 0, 7); fillStroke(c, 1, col, 5); poly(c, [[-10, -26], [14, -50], [30, -24]], col, 4); ell(c, 36, -6, 7, 7, '#fff', 2.5); ell(c, 38, -6, 3, 3, INK, 0);
  c.beginPath(); c.arc(50, 10, 8, 0.2, 2.4); stroke(c, 1, 3); for (let i = 0; i < 4; i++) { c.beginPath(); c.arc(-10 + i * 14, 4, 8, 0.3, 2.8); stroke(c, 1, 2, 'rgba(31,35,64,0.35)'); } c.restore(); }
export function donkey(c, x, y, s = 1, t = 0, react = 0, flip = 1) { c.save(); c.translate(x, y); c.scale(s * flip, s);   // x, y = ground under the middle, facing right
  const bob = Math.sin(t * 3) * 3, lift = react * 26;
  for (const lx of [-70, -44, 44, 70]) rr(c, lx - 11, -96, 22, 96, 8, '#8d8a85', 4.5);
  rr(c, -100, -190 - lift * 0.2, 220, 120, 50, '#9b9890', 6); rr(c, -62, -186, 130, 70, 26, '#c9a24a', 4.5); ln(c, -40, -186, -40, -118, 3.5, '#8a6a2a'); ln(c, 0, -186, 0, -118, 3.5, '#8a6a2a'); ln(c, 40, -186, 40, -118, 3.5, '#8a6a2a');
  c.save(); c.translate(100, -150 + bob); c.rotate(-0.3 - react * 0.25); rr(c, -4, -58 - lift, 60, 130, 28, '#9b9890', 6); c.restore();
  c.save(); c.translate(140, -240 + bob - lift); ell(c, 14, 22, 40, 30, '#9b9890', 6, 0.3); ell(c, 36, 36, 26, 20, '#d9d2c0', 4, 0.2); poly(c, [[-14, -4], [-24, -74 - react * 22], [4, -66 - react * 22], [12, -2]], '#9b9890', 5); poly(c, [[10, -4], [20, -72 - react * 26], [38, -60 - react * 26], [30, -2]], '#9b9890', 5);
  ell(c, 18, 14, 8 + react * 5, 8 + react * 5, '#fff', 3); ell(c, 20, 14, 3, 3, INK, 0); c.restore();
  ln(c, -98, -150, -130, -96 + Math.sin(t * 6) * 10, 6, '#7a776e'); c.restore(); }
export function rat(c, x, y, s = 1, t = 0, flip = 1) { c.save(); c.translate(x, y); c.scale(s * flip, s); const w = Math.sin(t * 22) * 4;
  c.beginPath(); c.moveTo(-34, -12); c.quadraticCurveTo(-70, 0 + w, -90, -26 - w); stroke(c, 1, 4, '#c98b8b'); ell(c, 0, -16, 38, 20, '#8a8590', 4.5); ell(c, 38, -14, 18, 12, '#8a8590', 4); ell(c, 34, -30, 8, 8, '#c98b8b', 3); ell(c, 44, -18, 3, 3, INK, 0); ell(c, 56, -12, 3, 3, '#1e1e24', 0);
  ln(c, -16, -2 + w, -22, 8, 3.5); ln(c, 16, -2 - w, 22, 8, 3.5); c.restore(); }
export function tankToy(c, x, y, s = 1, rot = 0, col = '#6b7a4a') { c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s); rr(c, -62, -22, 124, 34, 16, '#4a4f3a', 5); rr(c, -48, -52, 70, 36, 8, col, 5); rr(c, 14, -42, 58, 10, 3, '#3a3f30', 4);
  for (let i = 0; i < 4; i++) ell(c, -44 + i * 29, -4, 9, 9, '#8a9068', 2.5); c.restore(); }
export function bulb(c, x, y, len, ang, glow = 1) { c.save(); c.translate(x, y); c.rotate(ang); ln(c, 0, 0, 0, len, 4); rr(c, -14, len, 28, 20, 5, '#4a4f58', 4); c.beginPath(); c.arc(0, len + 34, 17, 0, 7); fillStroke(c, 1, '#fff2a8', 4);
  if (glow > 0) { const g = c.createRadialGradient(0, len + 34, 10, 0, len + 34, 420); g.addColorStop(0, `rgba(255,236,150,${0.5 * glow})`); g.addColorStop(1, 'rgba(255,236,150,0)'); c.fillStyle = g; c.fillRect(-440, len - 400, 880, 900); } c.restore(); }
export function typewriter(c, x, y, s = 1, t = 0, hit = 0) { c.save(); c.translate(x, y); c.scale(s, s); rr(c, -60, -34, 120, 40, 8, '#3a3f4a', 5); rr(c, -38, -70, 76, 12, 3, '#e6dcc4', 3.5); poly(c, [[-26, -64], [26, -64], [24, -92 - hit * 8], [-24, -92 - hit * 8]], '#fffaf0', 3.5);
  for (let i = 0; i < 6; i++) ell(c, -42 + i * 17, -20, 5, 4, '#c9ced6', 2); c.restore(); }
export function teaTrolley(c, x, y, s = 1, ph = 0) { c.save(); c.translate(x, y); c.scale(s, s); rr(c, -120, -150, 240, 16, 5, '#a87a4a', 5); rr(c, -120, -70, 240, 14, 5, '#a87a4a', 5); ln(c, -110, -150, -110, 0, 6); ln(c, 110, -150, 110, 0, 6); ln(c, 110, -150, 150, -190, 6);
  for (const sd of [-70, 70]) { c.save(); c.translate(sd, -4); c.rotate(ph * 6.28); ell(c, 0, 0, 24, 24, '#6a431f', 5); ln(c, -24, 0, 24, 0, 3); ln(c, 0, -24, 0, 24, 3); c.restore(); }
  rr(c, -90, -200, 80, 50, 6, '#fffaf0', 4.5); poly(c, [[-86, -200], [-94, -224], [-14, -224], [-6, -200]], '#efe6d6', 3); ell(c, 40, -166, 30, 14, '#fffaf0', 3); rr(c, 20, -196, 48, 32, 8, '#e6a23a', 3.5); rr(c, -90, -86, 70, 16, 4, '#fffaf0', 3); rr(c, 20, -112, 60, 42, 6, '#d9b44a', 3.5); c.restore(); }
export function teacup(c, x, y, s = 1, steam = 0, t = 0) { c.save(); c.translate(x, y); c.scale(s, s); ell(c, 0, 0, 52, 14, '#fffaf0', 4); c.beginPath(); c.moveTo(-36, -44); c.lineTo(36, -44); c.quadraticCurveTo(30, 0, 0, 2); c.quadraticCurveTo(-30, 0, -36, -44); c.closePath(); fillStroke(c, 1, '#fffaf0', 5); ell(c, 0, -44, 36, 8, '#8a5a30', 3);
  c.beginPath(); c.arc(40, -26, 14, -1.5, 1.5); stroke(c, 1, 4.5); for (let i = 0; i < 3 && steam; i++) { const k = ((t * 0.7 + i / 3) % 1); c.beginPath(); c.arc(Math.sin(k * 9 + i) * 8 - 10 + i * 10, -60 - k * 80, 8 + k * 8, 0, 7); c.fillStyle = `rgba(255,255,255,${0.7 * (1 - k)})`; c.fill(); } c.restore(); }
export function paper(c, x, y, w, h, rot = 0, lines = 4, col = '#f6f1e6') { c.save(); c.translate(x, y); c.rotate(rot); rr(c, -w / 2, -h / 2, w, h, 3, col, 3.5); for (let i = 0; i < lines; i++) ln(c, -w * 0.36, -h * 0.28 + i * h * 0.17, w * (0.36 - (i % 2) * 0.14), -h * 0.28 + i * h * 0.17, 2.5, 'rgba(31,35,64,0.5)'); c.restore(); }
export function stampMark(c, x, y, text, k, col = '#c8323a', rot = -0.2, px = 64) { if (k <= 0) return; c.save(); c.translate(x, y); c.rotate(rot); const s = 1 + (1 - Math.min(1, k * 3)) * 1.2; c.scale(s, s); c.globalAlpha = Math.min(1, k * 4); c.font = `900 ${px}px "Inter", sans-serif`; const w = c.measureText(text).width + 36;
  c.lineWidth = 7; c.strokeStyle = col; c.beginPath(); c.roundRect(-w / 2, -px * 0.7, w, px * 1.4, 8); c.stroke(); c.fillStyle = col; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(text, 0, 3); c.restore(); }
export function stampTool(c, x, y, s = 1, down = 0) { c.save(); c.translate(x, y - (1 - down) * 70); c.scale(s, s); rr(c, -34, -50, 68, 46, 10, '#7a2a2a', 5); rr(c, -14, -112, 28, 66, 10, '#a85a3a', 5); rr(c, -40, -8, 80, 12, 3, '#14161a', 4); c.restore(); }
export function blackboard(c, x, y, w, h, chalk) { rr(c, x - w / 2 - 14, y - h / 2 - 14, w + 28, h + 28, 10, '#8a6a46', 7); rr(c, x - w / 2, y - h / 2, w, h, 4, '#2f4a3f', 5); ln(c, x - w / 2 - 14, y + h / 2 + 14, x + w / 2 + 14, y + h / 2 + 14, 8, '#6a4a2c'); c.save(); c.beginPath(); c.rect(x - w / 2 + 4, y - h / 2 + 4, w - 8, h - 8); c.clip(); chalk && chalk(c); c.restore(); }
export function chalkStick(c, col = 'rgba(246,241,230,0.92)', w = 6) { c.strokeStyle = col; c.lineWidth = w; c.lineCap = 'round'; c.lineJoin = 'round'; }
export function gravestone(c, x, y, s = 1, line1 = 'MAJOR WILLIAM MARTIN', line2 = '', k2 = 0, dust = 0) { c.save(); c.translate(x, y); c.scale(s, s);
  c.beginPath(); c.moveTo(-190, 0); c.lineTo(-190, -430); c.arc(0, -430, 190, Math.PI, 0); c.lineTo(190, 0); c.closePath(); fillStroke(c, 1, '#e6e1d6', 8); ln(c, -150, -420, -150, -20, 3, 'rgba(31,35,64,0.12)');
  ln(c, 0, -560, 0, -490, 7, '#8f8a80'); ln(c, -34, -530, 34, -530, 7, '#8f8a80');
  if (line1 !== null) { txt(c, 'MAJOR', 0, -400, 52, '#4a4a55', {}); txt(c, 'WILLIAM', 0, -338, 56, '#4a4a55', {}); txt(c, 'MARTIN', 0, -272, 56, '#4a4a55', {}); txt(c, 'R.M.', 0, -208, 40, '#6a6a75', {}); }
  if (line2 && k2 > 0) { c.save(); c.beginPath(); c.rect(-190, -178, 380 * k2, 120); c.clip(); txt(c, 'GLYNDWR', 0, -146, 50, '#2c3d6b', {}); txt(c, 'MICHAEL', 0, -92, 50, '#2c3d6b', {}); c.restore(); }
  rr(c, -230, -22, 460, 30, 8, '#a89f8e', 6); c.restore(); }
export function ghost(c, x, y, s = 1, t = 0, flip = 1) { c.save(); c.translate(x, y + Math.sin(t * 2.4) * 10); c.scale(s * flip, s); c.globalAlpha = 0.8; c.beginPath(); c.moveTo(-60, 0); c.quadraticCurveTo(-70, -150, 0, -150); c.quadraticCurveTo(70, -150, 60, 0);
  for (let i = 3; i >= 0; i--) c.quadraticCurveTo(48 - i * 30, 30 + (i % 2 ? 0 : 14), 36 - i * 30 - 30 + 30, 0); c.closePath(); fillStroke(c, 1, '#f4f7fb', 5); ell(c, -20, -96, 8, 12, INK, 0); ell(c, 14, -96, 8, 12, INK, 0); ell(c, -6, -66, 8, 11, INK, 0); rr(c, -60, -176, 120, 26, 5, '#f1eee8', 4); c.restore(); }
export function doorGermany(c, x, y, s = 1, slide = 0) { c.save(); c.translate(x, y); c.scale(s, s); rr(c, -120, -420, 240, 420, 8, '#5a3e2b', 7); rr(c, -90, -390, 180, 150, 6, '#7a5534', 4); rr(c, -90, -220, 180, 190, 6, '#7a5534', 4); rr(c, -80, -330, 160, 60, 5, '#d9b44a', 4); txt(c, 'GERMANY', 0, -299, 34, '#3a2a1e', {}); ell(c, 80, -190, 11, 11, '#d9b44a', 3); c.restore(); }
export function magnifier(c, x, y, s = 1, rot = 0) { c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s); ln(c, 0, 0, 0, 160, 18, '#6a431f'); ell(c, 0, -80, 96, 96, 'rgba(190,225,240,0.55)', 12); c.beginPath(); c.arc(-30, -110, 38, 3.4, 4.7); stroke(c, 1, 8, 'rgba(255,255,255,0.7)'); c.restore(); }
export function camera(c, x, y, s = 1, flash = 0) { c.save(); c.translate(x, y); c.scale(s, s); ln(c, -60, 0, -100, 140, 10); ln(c, 60, 0, 100, 140, 10); ln(c, 0, 0, 0, 150, 10); rr(c, -110, -150, 220, 150, 12, '#2c3036', 7); rr(c, -90, -130, 90, 70, 6, '#6a6f78', 4); ell(c, 80, -76, 52, 52, '#14161a', 6); ell(c, 80, -76, 26, 26, '#4a6a8a', 4); rr(c, -30, -176, 60, 26, 6, '#9aa0ad', 4);
  if (flash > 0) { c.fillStyle = `rgba(255,255,255,${flash})`; c.beginPath(); c.arc(130, -76, 220 * flash + 40, 0, 7); c.fill(); } c.restore(); }
export function armchair(c, x, y, s = 1) { c.save(); c.translate(x, y); c.scale(s, s); rr(c, -170, -330, 340, 330, 60, '#7a2a30', 7); rr(c, -200, -170, 90, 170, 30, '#8f3a40', 6); rr(c, 110, -170, 90, 170, 30, '#8f3a40', 6); rr(c, -120, -120, 240, 120, 24, '#a84a50', 6); for (const sd of [-1, 1]) rr(c, sd * 140 - 14, 0, 28, 30, 4, '#3a2a1e', 4); c.restore(); }
export function fishHook(c, x, y, s = 1, t = 0) { c.save(); c.translate(x, y); c.scale(s, s); ln(c, 0, -400, 0, -20, 5, '#14161a'); c.beginPath(); c.arc(0, 0, 20, -1.57, 2.2); stroke(c, 1, 7); fish(c, 0, 90, 1.1, 0.0 + Math.sin(t * 6) * 0.3 - 1.57, t * 7, '#6aa6c8'); c.restore(); }
export function telegraph(c, x, y, s = 1, t = 0) { c.save(); c.translate(x, y); c.scale(s, s); rr(c, -150, -80, 300, 80, 12, '#2c3036', 7); rr(c, -120, -150, 240, 70, 8, '#6a431f', 6); ln(c, 0, -80, 0, -110, 10); ell(c, 0, -118, 30, 12, '#d9b44a', 4); ln(c, -130, -4, 130, -4, 4, '#d9b44a'); c.restore(); }
export function swallowStrip(c, x, y, w, k, text) { if (k <= 0) return; c.save(); c.beginPath(); c.rect(x - w / 2, y - 120, w * k, 240); c.clip(); c.beginPath(); c.roundRect(x - w / 2, y - 48, w, 96, 6); fillStroke(c, 1, '#fff6d8', 5); txt(c, text, x, y + 2, 46, '#7a2a2a', {}); c.restore(); }

// ------------------------------------------------------------------ sets (cached backgrounds, 1080 x 1920)
const brick = (c, x0, y0, x1, y1, col, mortar, bh = 46, bw = 110) => { c.fillStyle = col; c.fillRect(x0, y0, x1 - x0, y1 - y0); c.strokeStyle = mortar; c.lineWidth = 3; const r = rng(4);
  for (let y = y0, j = 0; y < y1; y += bh, j++) { ln(c, x0, y, x1, y, 3, mortar); for (let x = x0 + (j % 2) * bw / 2; x < x1; x += bw) { ln(c, x, y, x, Math.min(y + bh, y1), 3, mortar); if (r() < 0.12) { c.fillStyle = 'rgba(0,0,0,0.08)'; c.fillRect(x + 4, y + 4, bw - 8, bh - 8); } } } };
export function basement(key = 'mm_basement') { return cached(key, 1080, 1920, c => {
  brick(c, 0, 0, 1080, 1040, '#56606a', '#3c4650'); const g = c.createLinearGradient(0, 0, 0, 1040); g.addColorStop(0, 'rgba(10,14,24,0.55)'); g.addColorStop(1, 'rgba(10,14,24,0)'); c.fillStyle = g; c.fillRect(0, 0, 1080, 1040);
  for (const [px, pw] of [[110, 40], [760, 40]]) { c.fillStyle = '#4a4f58'; c.fillRect(px, 0, pw, 1040); ln(c, px, 0, px, 1040, 5); ln(c, px + pw, 0, px + pw, 1040, 5); }
  for (const [y, col] of [[190, '#8a7a52'], [270, '#7a6a48']]) { rr(c, -10, y, 1100, 34, 8, col, 6); for (let x = 60; x < 1080; x += 220) rr(c, x, y - 6, 20, 46, 4, '#5a4c30', 4); }
  rr(c, 560, 360, 260, 250, 10, '#2a3340', 8); for (let i = 0; i < 4; i++) ln(c, 595 + i * 60, 362, 595 + i * 60, 608, 8, '#14161a'); ell(c, 690, 470, 70, 70, '#f6e8b0', 3); ell(c, 720, 450, 60, 60, '#2a3340', 0);
  rr(c, 60, 480, 330, 24, 4, '#7a5534', 6); for (let i = 0; i < 5; i++) rr(c, 90 + i * 60, 430, 40, 50, 6, ['#c9a24a', '#8aa86a', '#d9c9a0', '#a8c2d9', '#c98b62'][i], 3.5);
  rr(c, 850, 520, 200, 330, 8, '#6a431f', 6); for (let i = 0; i < 3; i++) ln(c, 850, 580 + i * 90, 1050, 580 + i * 90, 5);
  c.fillStyle = '#5c4630'; c.fillRect(0, 1040, 1080, 880); for (let y = 1040, i = 0; y < 1920; y += 70 + i * 14, i++) ln(c, 0, y, 1080, y, 5, '#3a2a1e'); for (let x = -200; x < 1300; x += 180) ln(c, x, 1040, x + (x - 540) * 1.6, 1920, 4, '#3a2a1e');
  rr(c, -10, 1030, 1100, 22, 4, '#2a2018', 5); const w = c.createLinearGradient(0, 1000, 0, 1060); w.addColorStop(0, 'rgba(255,255,255,0)'); w.addColorStop(1, 'rgba(255,255,255,0.12)'); c.fillStyle = w; c.fillRect(0, 1000, 1080, 60); }); }
export function warRoom(key = 'mm_war') { return cached(key, 1080, 1920, c => {
  c.fillStyle = '#d9d6b4'; c.fillRect(0, 0, 1080, 1920); c.fillStyle = '#6e7a58'; c.fillRect(0, 880, 1080, 300); ln(c, 0, 880, 1080, 880, 8); for (let x = 0; x < 1080; x += 90) ln(c, x, 880, x, 1180, 3, 'rgba(31,35,64,0.2)');
  c.fillStyle = '#7a8a8a'; c.fillRect(0, 1180, 1080, 740); for (let y = 1180, j = 0; y < 1920; y += 90, j++) for (let x = (j % 2) * 90 - 90; x < 1080; x += 180) { c.fillStyle = 'rgba(31,35,64,0.1)'; c.fillRect(x, y, 90, 90); } ln(c, 0, 1180, 1080, 1180, 8);
  rr(c, 80, 140, 250, 520, 10, '#2c3036', 8); for (const [x, y, w, h] of [[80, 140, 250, 520]]) { ln(c, x + 125, y, x + 125, y + h, 6, '#d9c9a0'); ln(c, x, y + 260, x + w, y + 260, 6, '#d9c9a0'); ln(c, x, y, x + w, y + h, 12, 'rgba(217,201,160,0.8)'); ln(c, x + w, y, x, y + h, 12, 'rgba(217,201,160,0.8)'); }
  rr(c, 700, 130, 320, 400, 8, '#e6dcc4', 7); c.save(); c.beginPath(); c.rect(706, 136, 308, 388); c.clip(); c.fillStyle = '#9fc7d9'; c.fillRect(706, 136, 308, 388); poly(c, [[740, 190], [820, 160], [900, 230], [990, 210], [980, 330], [900, 380], [860, 470], [800, 400], [760, 300]], '#e6d6a0', 4); poly(c, [[880, 400], [940, 380], [970, 470], [900, 500]], '#e6d6a0', 4); c.restore();
  for (const [x, y] of [[800, 260], [900, 300], [850, 420]]) { ell(c, x, y, 12, 12, '#c8323a', 3); }
  for (const x of [250, 540, 830]) { ln(c, x, 0, x, 70, 5); c.beginPath(); c.moveTo(x - 70, 120); c.lineTo(x - 28, 70); c.lineTo(x + 28, 70); c.lineTo(x + 70, 120); c.closePath(); fillStroke(c, 1, '#3f6b4a', 5); const g = c.createRadialGradient(x, 125, 10, x, 300, 400); g.addColorStop(0, 'rgba(255,240,170,0.35)'); g.addColorStop(1, 'rgba(255,240,170,0)'); c.fillStyle = g; c.fillRect(x - 400, 100, 800, 800); }
  rr(c, 360, 530, 280, 330, 6, '#7a8a8a', 7); for (let i = 0; i < 3; i++) { ln(c, 360, 530 + 110 * (i + 1), 640, 530 + 110 * (i + 1), 6); rr(c, 470, 575 + i * 110 - 40, 60, 22, 5, '#d9b44a', 3.5); rr(c, 370, 540 + i * 110, 90, 60, 4, '#f6f1e6', 3); txt(c, 'SECRET', 415, 570 + i * 110, 16, '#c8323a', {}); }
  ell(c, 540, 330, 66, 66, '#fffaf0', 7); ln(c, 540, 330, 540, 280, 5); ln(c, 540, 330, 580, 340, 5); for (let i = 0; i < 12; i++) { const a = i * Math.PI / 6; ln(c, 540 + Math.sin(a) * 54, 330 - Math.cos(a) * 54, 540 + Math.sin(a) * 60, 330 - Math.cos(a) * 60, 3); }
  }); }
export function nightSea(key = 'mm_night') { return cached(key, 1080, 1920, c => {
  const g = c.createLinearGradient(0, 0, 0, 1000); g.addColorStop(0, '#0f1a3a'); g.addColorStop(1, '#2c4a7a'); c.fillStyle = g; c.fillRect(0, 0, 1080, 1000); const r = rng(8); for (let i = 0; i < 70; i++) { c.fillStyle = `rgba(255,250,220,${0.4 + r() * 0.6})`; c.beginPath(); c.arc(r() * 1080, r() * 760, 1.5 + r() * 3, 0, 7); c.fill(); }
  const m = c.createRadialGradient(780, 260, 20, 780, 260, 380); m.addColorStop(0, 'rgba(255,248,210,0.55)'); m.addColorStop(1, 'rgba(255,248,210,0)'); c.fillStyle = m; c.fillRect(300, 0, 780, 700); ell(c, 780, 260, 96, 96, '#fff6d8', 7); ell(c, 810, 240, 80, 80, '#0f1a3a', 0);
  cloud(c, 240, 330, 380, 'rgba(46,70,120,0.7)'); cloud(c, 900, 520, 320, 'rgba(46,70,120,0.7)');
  const s = c.createLinearGradient(0, 840, 0, 1920); s.addColorStop(0, '#1d3e66'); s.addColorStop(1, '#0c1d38'); c.fillStyle = s; c.fillRect(0, 840, 1080, 1080); ln(c, 0, 840, 1080, 840, 6);
  const m2 = c.createLinearGradient(0, 840, 0, 1500); m2.addColorStop(0, 'rgba(255,248,210,0.5)'); m2.addColorStop(1, 'rgba(255,248,210,0)'); c.fillStyle = m2; c.beginPath(); c.moveTo(740, 840); c.lineTo(830, 840); c.lineTo(1000, 1500); c.lineTo(500, 1500); c.fill(); }); }
export function beachDawn(key = 'mm_beach') { return cached(key, 1080, 1920, c => {
  const g = c.createLinearGradient(0, 0, 0, 900); g.addColorStop(0, '#f2a46a'); g.addColorStop(0.55, '#f8d58a'); g.addColorStop(1, '#fbeab8'); c.fillStyle = g; c.fillRect(0, 0, 1080, 900); ell(c, 230, 760, 120, 120, '#fff0b8', 6); cloud(c, 700, 250, 420, '#fde0b8'); cloud(c, 200, 400, 300, '#fde0b8');
  c.fillStyle = '#9fc7d9'; c.fillRect(0, 700, 1080, 220); for (let i = 0; i < 6; i++) ln(c, 80 + i * 180, 740 + (i % 3) * 40, 200 + i * 180, 740 + (i % 3) * 40, 4, 'rgba(255,255,255,0.7)'); ln(c, 0, 700, 1080, 700, 6);
  c.beginPath(); c.moveTo(560, 700); c.quadraticCurveTo(760, 520, 1080, 560); c.lineTo(1080, 700); c.closePath(); fillStroke(c, 1, '#b9a67a', 6); for (const [x, y, w, h] of [[690, 560, 80, 60], [780, 548, 70, 54], [870, 556, 90, 62], [960, 560, 76, 56]]) { rr(c, x, y, w, h, 3, '#fffaf0', 4); poly(c, [[x - 6, y], [x + w / 2, y - 26], [x + w + 6, y]], '#c8453a', 4); }
  c.fillStyle = '#ecd29a'; c.beginPath(); c.moveTo(0, 900); c.quadraticCurveTo(540, 840, 1080, 900); c.lineTo(1080, 1920); c.lineTo(0, 1920); c.closePath(); c.fill(); ln(c, 0, 900, 1080, 900, 6);
  c.beginPath(); c.moveTo(0, 900); c.quadraticCurveTo(540, 840, 1080, 900); stroke(c, 1, 6); for (let i = 0; i < 5; i++) { c.beginPath(); c.moveTo(0, 900 + i * 22); c.quadraticCurveTo(540, 860 + i * 22, 1080, 900 + i * 22); stroke(c, 1, 3, 'rgba(255,255,255,0.65)'); }
  const r = rng(5); for (let i = 0; i < 40; i++) ell(c, r() * 1080, 1000 + r() * 800, 4 + r() * 6, 2 + r() * 3, '#d9bb80', 0);
  rr(c, 60, 1130, 300, 56, 26, '#7a5534', 6); ln(c, 200, 1130, 200, 1020, 6); poly(c, [[200, 1030], [200, 1120], [300, 1120]], '#f6f1e6', 4); }); }
export function spanishOffice(key = 'mm_office') { return cached(key, 1080, 1920, c => {
  c.fillStyle = '#e6d6b4'; c.fillRect(0, 0, 1080, 1250); c.fillStyle = '#b5452f'; c.fillRect(0, 0, 1080, 60);
  for (const x of [120, 540, 960]) { c.beginPath(); c.moveTo(x - 110, 700); c.lineTo(x - 110, 300); c.arc(x, 300, 110, Math.PI, 0); c.lineTo(x + 110, 700); c.closePath(); fillStroke(c, 1, '#9fc7d9', 7); ln(c, x, 190, x, 700, 5); }
  c.fillStyle = '#c8323a'; c.fillRect(0, 760, 1080, 90); c.fillStyle = '#f2b33d'; c.fillRect(0, 850, 1080, 120); c.fillStyle = '#c8323a'; c.fillRect(0, 970, 1080, 90); ln(c, 0, 760, 1080, 760, 6); ln(c, 0, 1060, 1080, 1060, 6);
  c.fillStyle = '#b5452f'; c.fillRect(0, 1250, 1080, 670); for (let y = 1250, j = 0; y < 1920; y += 100, j++) for (let x = (j % 2) * 100 - 100; x < 1080; x += 200) { c.fillStyle = 'rgba(255,240,200,0.18)'; c.fillRect(x, y, 100, 100); } ln(c, 0, 1250, 1080, 1250, 8);
  for (const x of [320, 760]) { ln(c, x, 60, x, 130, 5); ell(c, x, 170, 60, 20, '#d9b44a', 5); } }); }
export function berlinRoom(key = 'mm_berlin') { return cached(key, 1080, 1920, c => {
  c.fillStyle = '#6b6f7a'; c.fillRect(0, 0, 1080, 1920); for (let x = 0; x < 1080; x += 90) { c.fillStyle = 'rgba(0,0,0,0.08)'; c.fillRect(x, 0, 45, 1300); }
  c.fillStyle = '#8a2a30'; for (const x of [0, 960]) { c.beginPath(); c.moveTo(x, 0); c.lineTo(x + 120, 0); c.quadraticCurveTo(x + 150, 400, x + 100, 1000); c.lineTo(x, 1000); c.fill(); }
  rr(c, 200, 140, 680, 640, 10, '#e6dcc4', 8); c.save(); c.beginPath(); c.rect(208, 148, 664, 624); c.clip(); c.fillStyle = '#9fc7d9'; c.fillRect(208, 148, 664, 624);
  poly(c, [[230, 190], [520, 170], [640, 250], [620, 330], [500, 330], [420, 400], [300, 360], [240, 280]], '#d9cfa0', 4); poly(c, [[560, 420], [640, 400], [700, 470], [650, 560], [600, 640], [580, 560]], '#d9cfa0', 4); poly(c, [[760, 330], [850, 360], [840, 430], [770, 420]], '#d9cfa0', 4); c.restore();
  c.fillStyle = '#3a3a44'; c.fillRect(0, 1300, 1080, 620); for (let y = 1300, j = 0; y < 1920; y += 100, j++) for (let x = (j % 2) * 100 - 100; x < 1080; x += 200) { c.fillStyle = 'rgba(255,255,255,0.06)'; c.fillRect(x, y, 100, 100); } ln(c, 0, 1300, 1080, 1300, 8); }); }
export function cemetery(key = 'mm_cem') { return cached(key, 1080, 1920, c => {
  const g = c.createLinearGradient(0, 0, 0, 1000); g.addColorStop(0, '#4a3a7a'); g.addColorStop(0.55, '#e0826a'); g.addColorStop(1, '#f6c98a'); c.fillStyle = g; c.fillRect(0, 0, 1080, 1000); cloud(c, 300, 330, 420, 'rgba(255,200,170,0.55)'); cloud(c, 850, 240, 300, 'rgba(120,90,150,0.5)');
  c.fillStyle = '#fffaf0'; c.fillRect(0, 760, 1080, 220); ln(c, 0, 760, 1080, 760, 7); for (let x = 30; x < 1080; x += 150) { rr(c, x, 800, 110, 60, 4, '#efe6d6', 4); rr(c, x, 880, 110, 60, 4, '#efe6d6', 4); }
  for (const [x, h] of [[90, 560], [980, 620], [230, 420]]) { c.beginPath(); c.moveTo(x - 50, 800); c.quadraticCurveTo(x - 60, 800 - h * 0.6, x, 800 - h); c.quadraticCurveTo(x + 60, 800 - h * 0.6, x + 50, 800); c.closePath(); fillStroke(c, 1, '#2f4a3a', 6); }
  c.fillStyle = '#5a7a46'; c.fillRect(0, 980, 1080, 940); ln(c, 0, 980, 1080, 980, 7); const r = rng(9); for (let i = 0; i < 90; i++) { const x = r() * 1080, y = 1000 + r() * 900; ln(c, x, y, x + 6, y - 22, 3, '#3f5f32'); }
  for (const [x, y, s] of [[160, 1080, 0.35], [920, 1070, 0.33], [360, 1130, 0.4], [760, 1140, 0.4], [540, 1100, 0.3]]) gravestone(c, x, y, s, null);
  for (let x = -20; x < 1100; x += 80) { ln(c, x, 960, x, 1030, 5); poly(c, [[x - 8, 960], [x, 940], [x + 8, 960]], INK, 2); } ln(c, 0, 985, 1080, 985, 5); }); }
