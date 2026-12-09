// "Mayhem folk": the channel's own reusable 2D character rig (style guide: ../STYLE_GUIDE.md).
// One parametric body + a face system + swappable costumes/headwear. Every value is a parameter, so a shot plan
// (JSON) animates it: pose angles, lean, head tilt, gaze and expression change per frame.
import { INK, PAL, LINE, stroke, fillStroke } from './style.js';

const shade = (hex, k) => {                       // darker/lighter version of a colour (k < 1 darker)
  const n = parseInt(hex.slice(1), 16), f = v => Math.max(0, Math.min(255, Math.round(v * k)));
  return '#' + [n >> 16, (n >> 8) & 255, n & 255].map(f).map(v => v.toString(16).padStart(2, '0')).join('');
};

// ---------------------------------------------------------------- expressions
// lid: top-eyelid cover 0..1; lidTilt: + = angry (inner corner down); brow: [height, tilt]; mouth: shape id.
export const EXPR = {
  neutral:   { lid: 0.05, lidTilt: 0, brow: [0, 0], mouth: 'smile' },
  smug:      { lid: 0.5, lidTilt: -0.1, brow: [0.05, -0.25], browR: [0.25, 0.3], mouth: 'smirk', blush: 1 },
  shocked:   { lid: 0, pupil: 0.45, brow: [0.35, -0.2], mouth: 'O' },
  furious:   { lid: 0.3, lidTilt: 0.45, brow: [-0.12, 0.55], mouth: 'shout', vein: 1 },
  panic:     { lid: 0, pupil: 0.35, brow: [0.3, -0.5], mouth: 'wobble', sweat: 1 },
  deadpan:   { lid: 0.55, lidTilt: 0, brow: [-0.05, 0], mouth: 'flat' },
  laughing:  { closed: 'happy', brow: [0.25, -0.2], mouth: 'laugh', tears: 'joy', blush: 1 },
  crying:    { closed: 'sad', brow: [0.2, -0.55], mouth: 'wail', tears: 'stream' },
  disgusted: { lid: 0.4, lidTilt: 0.2, squint: 1, brow: [-0.05, 0.35], mouth: 'yuck' },
  scheming:  { lid: 0.45, lidTilt: 0.35, brow: [-0.05, 0.45], mouth: 'grin', blush: 0 },
  gasp:      { lid: 0, pupil: 0.28, eyeK: 1.4, brow: [0.5, -0.1], mouth: 'O' },
  rage:      { lid: 0.25, lidTilt: 0.6, eyeK: 1.1, brow: [-0.15, 0.7], mouth: 'shout', vein: 1, steam: 1 },
  proud:     { closed: 'happy', brow: [0.15, 0.25], mouth: 'smirk', blush: 1 },
  sheepish:  { lid: 0.2, brow: [0.15, -0.45], mouth: 'wobble', sweat: 1, blush: 1 },
  calm:      { lid: 0.48, brow: [0.05, 0], mouth: 'smile' },
};

export function eye(c, u, x, y, r, e, side, gaze) {
  if (e.closed) {                                 // ^ ^ happy or ∩ sad closed eyes
    c.beginPath();
    if (e.closed === 'happy') c.arc(x, y + r * 0.35, r * 0.8, Math.PI * 1.15, Math.PI * 1.85);
    else c.arc(x, y - r * 0.6, r * 0.8, Math.PI * 0.15, Math.PI * 0.85);
    stroke(c, u, LINE.main * 0.9); return;
  }
  const ry = r * (e.squint && side > 0 ? 0.6 : 1.15);
  c.save(); c.beginPath(); c.ellipse(x, y, r, ry, 0, 0, 7); c.fillStyle = '#fffaf0'; c.fill();
  c.clip();
  const pr = r * 0.5 * (e.pupil || 1);
  c.beginPath(); c.arc(x + gaze[0] * r * 0.45, y + gaze[1] * r * 0.45, pr, 0, 7); c.fillStyle = INK; c.fill();
  c.beginPath(); c.arc(x + gaze[0] * r * 0.45 + pr * 0.35, y + gaze[1] * r * 0.45 - pr * 0.35, pr * 0.3, 0, 7); c.fillStyle = '#fff'; c.fill();
  if (e.lid > 0) {                                // eyelid in skin colour, tilted towards the nose when angry
    const t = (e.lidTilt || 0) * -side;
    c.beginPath(); c.save(); c.translate(x, y); c.rotate(t);
    c.rect(-r * 1.6, -ry * 1.6, r * 3.2, ry * 0.6 + ry * 2 * e.lid);
    c.restore(); c.fillStyle = e._skin; c.fill();
    c.beginPath(); c.save(); c.translate(x, y); c.rotate(t);
    c.moveTo(-r * 1.2, -ry + ry * 2 * e.lid); c.lineTo(r * 1.2, -ry + ry * 2 * e.lid); c.restore();
    stroke(c, u, LINE.main * 0.8);
  }
  c.restore();
  c.beginPath(); c.ellipse(x, y, r, ry, 0, 0, 7); stroke(c, u, LINE.inner);
}

export function brow(c, u, x, y, r, h, tilt, side) {
  c.save(); c.translate(x, y - r * 1.55 - h * r * 2); c.rotate(tilt * -side);
  c.beginPath(); c.moveTo(-r * 0.9, 0); c.quadraticCurveTo(0, -r * 0.35, r * 0.9, 0);
  c.lineWidth = r * 0.42; c.strokeStyle = INK; c.lineCap = 'round'; c.stroke(); c.restore();
}

export function mouth(c, u, x, y, w, type) {
  c.beginPath();
  const open = (path, tongue = true) => {
    path(); c.fillStyle = '#5a1d2b'; c.fill(); c.save(); c.clip();
    if (tongue) { c.beginPath(); c.ellipse(x, y + w * 0.55, w * 0.45, w * 0.3, 0, 0, 7); c.fillStyle = PAL.coral; c.fill(); }
    c.restore(); path(); stroke(c, u, LINE.inner * 1.3);
  };
  switch (type) {
    case 'smile': c.arc(x, y - w * 0.3, w * 0.55, 0.25 * Math.PI, 0.75 * Math.PI); stroke(c, u, LINE.inner * 1.3); break;
    case 'smirk': c.moveTo(x - w * 0.45, y + w * 0.05); c.quadraticCurveTo(x + w * 0.1, y + w * 0.2, x + w * 0.55, y - w * 0.2); stroke(c, u, LINE.inner * 1.3); break;
    case 'flat': c.moveTo(x - w * 0.4, y); c.lineTo(x + w * 0.4, y); stroke(c, u, LINE.inner * 1.3); break;
    case 'O': open(() => { c.beginPath(); c.ellipse(x, y + w * 0.1, w * 0.3, w * 0.42, 0, 0, 7); }, false); break;
    case 'shout': open(() => { c.beginPath(); c.moveTo(x - w * 0.7, y - w * 0.2); c.lineTo(x + w * 0.7, y - w * 0.2); c.quadraticCurveTo(x + w * 0.6, y + w * 1.1, x, y + w * 1.0); c.quadraticCurveTo(x - w * 0.6, y + w * 1.1, x - w * 0.7, y - w * 0.2); c.closePath(); }); 
      c.beginPath(); c.rect(x - w * 0.55, y - w * 0.2, w * 1.1, w * 0.18); c.fillStyle = '#fffaf0'; c.fill(); break;
    case 'laugh': open(() => { c.beginPath(); c.moveTo(x - w * 0.75, y - w * 0.15); c.quadraticCurveTo(x, y - w * 0.05, x + w * 0.75, y - w * 0.15); c.quadraticCurveTo(x + w * 0.5, y + w * 1.0, x, y + w * 0.95); c.quadraticCurveTo(x - w * 0.5, y + w * 1.0, x - w * 0.75, y - w * 0.15); c.closePath(); }); break;
    case 'wail': open(() => { c.beginPath(); c.moveTo(x - w * 0.6, y + w * 0.5); c.quadraticCurveTo(x, y - w * 0.5, x + w * 0.6, y + w * 0.5); c.quadraticCurveTo(x, y + w * 0.9, x - w * 0.6, y + w * 0.5); c.closePath(); }); break;
    case 'wobble': open(() => { c.beginPath(); c.moveTo(x - w * 0.6, y); for (let i = 1; i <= 6; i++) c.lineTo(x - w * 0.6 + i * w * 0.2, y + (i % 2 ? -1 : 1) * w * 0.1); c.lineTo(x + w * 0.5, y + w * 0.45); c.lineTo(x - w * 0.5, y + w * 0.45); c.closePath(); }, false); break;
    case 'yuck': c.moveTo(x - w * 0.6, y + w * 0.1); for (let i = 1; i <= 6; i++) c.lineTo(x - w * 0.6 + i * w * 0.2, y + w * 0.1 + (i % 2 ? -1 : 1) * w * 0.12); stroke(c, u, LINE.inner * 1.3);
      c.beginPath(); c.ellipse(x + w * 0.2, y + w * 0.3, w * 0.18, w * 0.25, 0.3, 0, 7); fillStroke(c, u, PAL.coral, LINE.inner); break;
    case 'grin': c.moveTo(x - w * 0.7, y - w * 0.1); c.quadraticCurveTo(x, y + w * 0.55, x + w * 0.7, y - w * 0.1); c.closePath(); c.fillStyle = '#fffaf0'; c.fill(); stroke(c, u, LINE.inner * 1.3);
      for (let i = -2; i <= 2; i++) { c.beginPath(); c.moveTo(x + i * w * 0.22, y); c.lineTo(x + i * w * 0.2, y + w * 0.2); stroke(c, u, LINE.inner * 0.7); } break;
  }
}

// Head: an egg (narrow crown, full cheeks), ears, nose, face. Local origin = head centre, r = head radius.
export function head(c, u, r, skin, expr, gaze = [0, 0], opts = {}) {
  const e = { ...EXPR[expr] || EXPR.neutral, _skin: skin };
  const egg = () => { c.beginPath(); c.moveTo(0, -r * 1.02);
    c.bezierCurveTo(r * 0.75, -r * 1.02, r * 1.02, -r * 0.35, r * 1.0, r * 0.25);
    c.bezierCurveTo(r * 0.98, r * 0.85, r * 0.55, r * 1.0, 0, r * 1.0);
    c.bezierCurveTo(-r * 0.55, r * 1.0, -r * 0.98, r * 0.85, -r * 1.0, r * 0.25);
    c.bezierCurveTo(-r * 1.02, -r * 0.35, -r * 0.75, -r * 1.02, 0, -r * 1.02); c.closePath(); };
  const k = clamp01(opts.turn || 0);                 // 0 front, 0.5 three-quarter, 1 profile (facing +x; use flip for -x)
  for (const s of [-1, 1]) if (s < 0 ? k < 0.35 : k < 0.6) { c.beginPath(); c.ellipse(s * r * 0.98, r * 0.18, r * 0.2, r * 0.26, 0, 0, 7); fillStroke(c, u, skin, LINE.main * 0.8); }
  egg(); fillStroke(c, u, skin);
  if (k >= 0.35) { c.beginPath(); c.ellipse(-r * (0.98 - 0.85 * k * k), r * 0.18, r * 0.17, r * 0.24, 0, 0, 7); fillStroke(c, u, skin, LINE.main * 0.8);
    c.beginPath(); c.arc(-r * (0.98 - 0.85 * k * k), r * 0.18, r * 0.08, -1.2, 1.4); stroke(c, u, LINE.inner * 0.8, shade(skin, 0.7)); }
  c.save(); egg(); c.clip(); c.beginPath(); c.rect(-2 * r, -2 * r, 4 * r, 4 * r); c.ellipse(-r * 0.18, -r * 0.12, r * 1.08, r * 1.12, 0, 0, 7, true); c.fillStyle = 'rgba(31,35,64,0.13)'; c.fill('evenodd'); c.restore();
  if (e.blush) for (const s of [-1, 1]) { c.beginPath(); c.ellipse(s * r * 0.55, r * 0.42, r * 0.17, r * 0.1, 0, 0, 7); c.fillStyle = 'rgba(239,91,76,0.35)'; c.fill(); }
  c.save(); c.translate(k * r * 0.42, 0); c.scale(1 - 0.32 * k, 1);   // features slide toward the facing side and squeeze
  const er = r * 0.2 * (e.eyeK || 1), ey = r * 0.02, far = s => s < 0 && k > 0.8;
  for (const s of [-1, 1]) if (!far(s)) eye(c, u, s * r * 0.36 * (s < 0 ? 1 - 0.4 * k : 1), ey, er * (s < 0 ? 1 - 0.3 * k : 1), e, s, gaze);
  for (const s of [-1, 1]) if (!far(s)) { const b = s > 0 && e.browR ? e.browR : e.brow; brow(c, u, s * r * 0.36 * (s < 0 ? 1 - 0.4 * k : 1), ey, er, b[0], b[1], s); }
  c.beginPath(); c.ellipse(r * 0.02 + k * r * 0.9, r * 0.32, r * (0.13 + 0.07 * k), r * 0.1, 0, 0, 7); fillStroke(c, u, shade(skin, 0.88), LINE.inner);
  if (opts.beard) { c.beginPath(); c.moveTo(-r * 0.8, r * 0.35); c.quadraticCurveTo(-r * 0.7, r * 1.45, 0, r * 1.5); c.quadraticCurveTo(r * 0.7, r * 1.45, r * 0.8, r * 0.35); c.quadraticCurveTo(r * 0.4, r * 0.75, 0, r * 0.7); c.quadraticCurveTo(-r * 0.4, r * 0.75, -r * 0.8, r * 0.35); fillStroke(c, u, opts.beard, LINE.main * 0.8); }
  if (opts.sideburns) for (const sd of [-1, 1]) if (!(sd > 0 && k > 0.6)) { c.beginPath(); c.moveTo(sd * r * 0.95, -r * 0.2); c.quadraticCurveTo(sd * r * 1.35, r * 0.4, sd * r * 0.95, r * 0.95); c.quadraticCurveTo(sd * r * 0.45, r * 0.85, sd * r * 0.25, r * 0.5); c.quadraticCurveTo(sd * r * 0.75, r * 0.4, sd * r * 0.72, -r * 0.1); c.closePath(); fillStroke(c, u, opts.sideburns, LINE.main * 0.8); }
  if (opts.moustache) { c.beginPath(); c.ellipse(-r * 0.17, r * 0.5, r * 0.22, r * 0.09, 0.25, 0, 7); c.ellipse(r * 0.17, r * 0.5, r * 0.22, r * 0.09, -0.25, 0, 7); fillStroke(c, u, opts.moustache, LINE.inner); }
  mouth(c, u, k * r * 0.3, r * (opts.beard ? 0.7 : 0.62), r * 0.32 * (1 - 0.3 * k), e.mouth);
  c.restore();
  if (e.sweat) { c.beginPath(); c.moveTo(r * 0.95, -r * 0.55); c.quadraticCurveTo(r * 1.15, -r * 0.2, r * 1.0, -r * 0.12); c.quadraticCurveTo(r * 0.82, -r * 0.2, r * 0.95, -r * 0.55); fillStroke(c, u, PAL.sky, LINE.inner); }
  if (e.steam) for (const sd of [-1, 1]) for (let k = 0; k < 3; k++) { c.beginPath(); c.arc(sd * r * (1.1 + k * 0.22), -r * (0.7 + k * 0.28), r * (0.14 + k * 0.05), 0, 7); fillStroke(c, u, '#fffaf0', LINE.inner); }
  if (e.vein) { c.save(); c.translate(-r * 0.6, -r * 0.6); c.beginPath(); for (const a of [0, 1.57, 3.14, 4.71]) { c.moveTo(Math.cos(a) * r * 0.06, Math.sin(a) * r * 0.06); c.lineTo(Math.cos(a + 0.4) * r * 0.16, Math.sin(a + 0.4) * r * 0.16); } stroke(c, u, LINE.inner * 1.2, PAL.coral); c.restore(); }
  if (e.tears) for (const s of [-1, 1]) { c.beginPath(); const x = s * r * 0.36;
    if (e.tears === 'stream') { c.moveTo(x - r * 0.08, r * 0.15); c.quadraticCurveTo(x, r * 0.8, x + s * r * 0.05, r * 1.05); c.lineTo(x + r * 0.12, r * 1.05); c.quadraticCurveTo(x + r * 0.1, r * 0.6, x + r * 0.08, r * 0.15); }
    else { c.ellipse(x + s * r * 0.32, -r * 0.05, r * 0.07, r * 0.1, 0, 0, 7); }
    fillStroke(c, u, PAL.sky, LINE.inner); }
}

// ---------------------------------------------------------------- costumes (torso, sleeves, legs, headwear)
export const COSTUME = {
  roman:   { torso: '#f3efe6', sleeve: null, legs: null, shoes: '#8a5a33', sash: PAL.plum, skirt: true },
  knight:  { torso: '#f3efe6', sleeve: '#9aa3ad', legs: '#9aa3ad', shoes: '#4a4f5a', cross: PAL.coral, mail: true },
  noble:   { torso: PAL.navy, sleeve: PAL.navy, legs: '#f0e6cf', shoes: '#2a2530', buttons: PAL.mustard, cravat: true },
  soldier: { torso: '#a08a5a', sleeve: '#a08a5a', legs: '#8d7a4f', shoes: '#4b3423', belt: '#5d4525', pockets: true },
  redcoat: { torso: '#c8323a', sleeve: '#c8323a', legs: '#2b2f45', shoes: '#1e1e24', crossbelts: '#f4efe4', buttons: '#f2c94c' },
  bluecoat:{ torso: '#2c3d6b', sleeve: '#2c3d6b', legs: '#7d9cc4', shoes: '#1e1e24', buttons: '#d9b44a', belt: '#3a2a1e' },
  naval:   { torso: '#1d2a4a', sleeve: '#1d2a4a', legs: '#1d2a4a', shoes: '#111118', buttons: '#e2b84a', epaulettes: '#e2b84a', cravat: true },
  kaiser:  { torso: '#24315e', sleeve: '#24315e', legs: '#1e1e2a', shoes: '#111118', buttons: '#e2b84a', epaulettes: '#e2b84a', sash: '#e8a33d' },
  settler: { torso: '#b84a3a', sleeve: '#b84a3a', legs: '#6b5a45', shoes: '#4a3020', checks: true, braces: '#3a2a1e' },
  hbc:     { torso: '#5a3e2b', sleeve: '#5a3e2b', legs: '#8a7a60', shoes: '#2a1e14', waistcoat: '#c9a24a', cravat: true },
  doublet: { torso: '#1d1b24', sleeve: '#1d1b24', legs: '#1d1b24', shoes: '#111118', ruff: true, buttons: '#d9b44a', chain: '#e2b84a' },        // 1618 Catholic regent
  noble17: { torso: '#7a2a2a', sleeve: '#7a2a2a', legs: '#3a2a2a', shoes: '#2a1e14', ruff: true, buttons: '#d9b44a', sash: '#e8a33d' },       // 1618 Protestant noble
  clerk17: { torso: '#6b5a45', sleeve: '#6b5a45', legs: '#4a3e30', shoes: '#2a1e14', ruff: 'small', buttons: '#c9b48a' },                     // secretary
  emperor: { torso: '#8a1f2a', sleeve: '#8a1f2a', legs: '#2a1e2a', shoes: '#111118', ruff: true, ermine: true, chain: '#e2b84a' },
  governor:{ torso: '#1f1f2a', sleeve: '#1f1f2a', legs: '#2a2a33', shoes: '#111118', waistcoat: '#7a2030', cravat: true },
  farmer:  { torso: PAL.mustard, sleeve: PAL.mustard, legs: '#4e6fa8', shoes: '#5b3a29', overalls: '#4e6fa8' },
};

export function hat(c, u, r, kind, hairCol) {
  const H = (f) => { c.beginPath(); f(); };
  switch (kind) {
    case 'laurel': H(() => c.arc(0, -r * 0.55, r * 0.75, Math.PI, 0)); c.lineWidth = r * 0.5; c.strokeStyle = hairCol; c.stroke(); // curls
      for (let i = 0; i < 7; i++) { const a = Math.PI + (i + 0.5) * Math.PI / 7; H(() => c.arc(Math.cos(a) * r * 0.82, -r * 0.45 + Math.sin(a) * r * 0.62, r * 0.2, 0, 7)); fillStroke(c, u, hairCol, LINE.inner); }
      for (let i = 0; i < 9; i++) { const a = Math.PI * 1.05 + i * Math.PI * 0.1; H(() => c.ellipse(Math.cos(a) * r * 0.98, -r * 0.2 + Math.sin(a) * r * 0.75, r * 0.15, r * 0.07, a + 1.2, 0, 7)); fillStroke(c, u, PAL.moss, LINE.inner); } break;
    case 'helm': H(() => { c.moveTo(-r * 0.95, -r * 0.2); c.quadraticCurveTo(-r * 0.9, -r * 1.3, 0, -r * 1.45); c.quadraticCurveTo(r * 0.9, -r * 1.3, r * 0.95, -r * 0.2); c.closePath(); }); fillStroke(c, u, '#b9c1c9');
      H(() => c.rect(-r * 0.08, -r * 0.3, r * 0.16, r * 0.62)); fillStroke(c, u, '#b9c1c9', LINE.inner);
      H(() => { c.moveTo(-r * 0.4, -r * 1.0); c.quadraticCurveTo(-r * 0.2, -r * 1.3, r * 0.05, -r * 1.38); }); stroke(c, u, LINE.inner * 1.4, 'rgba(255,255,255,0.7)'); break;
    case 'wig': for (const s of [-1, 1]) for (let k = 0; k < 3; k++) { H(() => c.ellipse(s * r * 1.05, -r * 0.1 + k * r * 0.32, r * 0.25, r * 0.16, 0, 0, 7)); fillStroke(c, u, '#f1eee8', LINE.inner * 1.2); }
      H(() => { c.ellipse(0, -r * 0.72, r * 0.95, r * 0.5, 0, Math.PI, 0); }); fillStroke(c, u, '#f1eee8'); break;
    case 'slouch': H(() => c.ellipse(0, -r * 0.6, r * 1.55, r * 0.28, -0.08, 0, 7)); fillStroke(c, u, '#8d7a4f');
      H(() => { c.moveTo(-r * 0.75, -r * 0.65); c.quadraticCurveTo(-r * 0.7, -r * 1.45, 0, -r * 1.45); c.quadraticCurveTo(r * 0.7, -r * 1.45, r * 0.75, -r * 0.65); c.closePath(); }); fillStroke(c, u, '#9c8656');
      H(() => c.rect(-r * 0.75, -r * 0.85, r * 1.5, r * 0.18)); fillStroke(c, u, '#5d4525', LINE.inner);
      H(() => { c.moveTo(-r * 1.5, -r * 0.62); c.quadraticCurveTo(-r * 1.4, -r * 1.25, -r * 0.7, -r * 1.2); c.lineTo(-r * 0.72, -r * 0.7); c.closePath(); }); fillStroke(c, u, '#a8925f'); H(() => c.arc(-r * 1.0, -r * 0.95, r * 0.13, 0, 7)); fillStroke(c, u, PAL.mustard, LINE.inner * 0.8); break;
    case 'straw': H(() => c.ellipse(0, -r * 0.62, r * 1.7, r * 0.3, 0, 0, 7)); fillStroke(c, u, PAL.sand);
      H(() => { c.moveTo(-r * 0.8, -r * 0.65); c.lineTo(-r * 0.65, -r * 1.35); c.lineTo(r * 0.65, -r * 1.35); c.lineTo(r * 0.8, -r * 0.65); c.closePath(); }); fillStroke(c, u, PAL.sand);
      H(() => c.rect(-r * 0.78, -r * 0.85, r * 1.56, r * 0.16)); fillStroke(c, u, PAL.coral, LINE.inner);
      for (let i = -3; i <= 3; i++) { H(() => { c.moveTo(i * r * 0.2, -r * 1.3); c.lineTo(i * r * 0.23, -r * 0.88); }); stroke(c, u, LINE.inner * 0.6, 'rgba(31,35,64,0.35)'); } break;
    case 'kepi': H(() => { c.moveTo(-r * 0.85, -r * 0.55); c.lineTo(-r * 0.7, -r * 1.35); c.quadraticCurveTo(r * 0.1, -r * 1.55, r * 0.75, -r * 1.2); c.lineTo(r * 0.85, -r * 0.55); c.closePath(); }); fillStroke(c, u, '#2c3d6b');
      H(() => c.rect(-r * 0.86, -r * 0.72, r * 1.72, r * 0.18)); fillStroke(c, u, '#1d2a4a', LINE.inner); H(() => c.ellipse(r * 0.55, -r * 0.52, r * 0.5, r * 0.12, 0.15, 0, 7)); fillStroke(c, u, '#16161c', LINE.inner);
      H(() => c.arc(0, -r * 0.95, r * 0.12, 0, 7)); fillStroke(c, u, PAL.mustard, LINE.inner * 0.8); break;
    case 'shako': H(() => { c.moveTo(-r * 0.75, -r * 0.6); c.lineTo(-r * 0.68, -r * 1.75); c.lineTo(r * 0.68, -r * 1.75); c.lineTo(r * 0.75, -r * 0.6); c.closePath(); }); fillStroke(c, u, '#1b1d2b');
      H(() => c.ellipse(0, -r * 1.75, r * 0.68, r * 0.1, 0, 0, 7)); fillStroke(c, u, '#1b1d2b', LINE.inner); H(() => c.arc(0, -r * 1.15, r * 0.22, 0, 7)); fillStroke(c, u, PAL.mustard, LINE.inner);
      H(() => c.arc(0, -r * 1.9, r * 0.13, 0, 7)); fillStroke(c, u, '#f4efe4', LINE.inner); H(() => c.ellipse(r * 0.4, -r * 0.55, r * 0.5, r * 0.1, 0.1, 0, 7)); fillStroke(c, u, '#16161c', LINE.inner); break;
    case 'bicorne': H(() => { c.moveTo(-r * 1.6, -r * 0.6); c.quadraticCurveTo(0, -r * 2.0, r * 1.6, -r * 0.6); c.quadraticCurveTo(0, -r * 0.95, -r * 1.6, -r * 0.6); c.closePath(); }); fillStroke(c, u, '#16161c');
      H(() => { c.moveTo(-r * 1.5, -r * 0.65); c.quadraticCurveTo(0, -r * 1.88, r * 1.5, -r * 0.65); }); stroke(c, u, LINE.inner * 1.4, '#e2b84a'); H(() => c.arc(r * 0.15, -r * 1.15, r * 0.14, 0, 7)); fillStroke(c, u, '#e2b84a', LINE.inner); break;
    case 'tophat': H(() => c.ellipse(0, -r * 0.65, r * 1.25, r * 0.22, 0, 0, 7)); fillStroke(c, u, '#1d1b22'); H(() => c.rect(-r * 0.72, -r * 2.05, r * 1.44, r * 1.4)); fillStroke(c, u, '#1d1b22');
      H(() => c.rect(-r * 0.72, -r * 0.95, r * 1.44, r * 0.2)); fillStroke(c, u, '#7a2030', LINE.inner); break;
    case 'pickel': H(() => { c.moveTo(-r * 0.95, -r * 0.45); c.quadraticCurveTo(-r * 1.0, -r * 1.45, 0, -r * 1.5); c.quadraticCurveTo(r * 1.0, -r * 1.45, r * 0.95, -r * 0.45); c.closePath(); }); fillStroke(c, u, '#1b1d24');
      H(() => { c.moveTo(-r * 0.12, -r * 1.48); c.lineTo(0, -r * 2.15); c.lineTo(r * 0.12, -r * 1.48); c.closePath(); }); fillStroke(c, u, '#e2b84a', LINE.inner); H(() => c.arc(0, -r * 1.0, r * 0.25, 0, 7)); fillStroke(c, u, '#e2b84a', LINE.inner); break;
    case 'plumed': H(() => { c.moveTo(r * 0.2, -r * 1.25); c.bezierCurveTo(r * 0.9, -r * 2.2, r * 1.9, -r * 1.7, r * 1.8, -r * 0.9); c.bezierCurveTo(r * 1.5, -r * 1.4, r * 1.0, -r * 1.5, r * 0.4, -r * 1.05); c.closePath(); }); fillStroke(c, u, hairCol === '#fff' ? '#fff' : '#f2efe6', LINE.inner);
      H(() => c.ellipse(0, -r * 0.62, r * 1.65, r * 0.3, -0.1, 0, 7)); fillStroke(c, u, '#24202a');
      H(() => { c.moveTo(-r * 0.7, -r * 0.68); c.quadraticCurveTo(-r * 0.6, -r * 1.5, 0, -r * 1.5); c.quadraticCurveTo(r * 0.6, -r * 1.5, r * 0.7, -r * 0.68); c.closePath(); }); fillStroke(c, u, '#2e2934');
      H(() => c.rect(-r * 0.7, -r * 0.9, r * 1.4, r * 0.16)); fillStroke(c, u, '#c9a24a', LINE.inner); break;
    case 'crown': H(() => { c.moveTo(-r * 0.75, -r * 0.7); c.lineTo(-r * 0.8, -r * 1.45); c.lineTo(-r * 0.4, -r * 1.1); c.lineTo(0, -r * 1.6); c.lineTo(r * 0.4, -r * 1.1); c.lineTo(r * 0.8, -r * 1.45); c.lineTo(r * 0.75, -r * 0.7); c.closePath(); }); fillStroke(c, u, '#e8b83a');
      for (const x of [-0.8, 0, 0.8]) { H(() => c.arc(x * r, -r * (x ? 1.48 : 1.63), r * 0.1, 0, 7)); fillStroke(c, u, '#c8323a', LINE.inner); } break;
    case 'coif': H(() => { c.ellipse(0, -r * 0.5, r * 1.0, r * 0.6, 0, Math.PI, 0); c.closePath(); }); fillStroke(c, u, '#2a2530'); break;
    case 'hair': H(() => { c.ellipse(0, -r * 0.55, r * 0.98, r * 0.55, 0, Math.PI, 0); c.lineTo(r * 0.95, -r * 0.2); c.quadraticCurveTo(0, -r * 0.65, -r * 0.95, -r * 0.2); c.closePath(); }); fillStroke(c, u, hairCol); break;
  }
}

// Limb: a two-bone capsule chain with a mitten hand (thumb) or a shoe. Angles in radians, 0 = straight down.
function limb(c, u, x, y, len, a1, a2, w, col, end, endCol, flip) {
  const k = x + Math.sin(a1) * len, ky = y + Math.cos(a1) * len, ex = k + Math.sin(a1 + a2) * len, ey = ky + Math.cos(a1 + a2) * len;
  c.beginPath(); c.moveTo(x, y); c.lineTo(k, ky); c.lineTo(ex, ey);
  c.lineWidth = w + LINE.main * 2 * u; c.strokeStyle = INK; c.lineCap = 'round'; c.lineJoin = 'round'; c.stroke();
  c.lineWidth = w; c.strokeStyle = col; c.stroke();
  if (end === 'hand') { c.beginPath(); c.arc(ex, ey, w * 0.85, 0, 7); fillStroke(c, u, endCol, LINE.main * 0.8);
    c.beginPath(); c.ellipse(ex + w * 0.6 * flip, ey - w * 0.35, w * 0.32, w * 0.5, 0.6 * flip, 0, 7); fillStroke(c, u, endCol, LINE.inner); }
  else { c.beginPath(); c.ellipse(ex + w * 0.45 * flip, ey + w * 0.15, w * 1.05, w * 0.55, 0, 0, 7); fillStroke(c, u, endCol, LINE.main * 0.8); }
}

// A whole person. x, y = between the feet; h = height in px at u = 1 (head is ~42 % of it: big-head proportions).
const clamp01 = v => Math.max(0, Math.min(1, v));
export function person(c, u, p) {
  const h = p.h * u, r = h * 0.21 * (p.hr || 1), costume = { ...(COSTUME[p.costume] || COSTUME.farmer), ...(p.tint || {}) }, skin = PAL.skins[p.skin ?? 1];
  const pose = { lean: 0, tilt: 0, armL: [0.2, -0.15], armR: [0.2, -0.15], legL: [0.12, 0], legR: [-0.12, 0], ...p.pose };
  const flip = p.flip ? -1 : 1;
  c.beginPath(); c.ellipse(p.x, p.y + h * 0.015, h * 0.22, h * 0.035, 0, 0, 7); c.fillStyle = 'rgba(31,35,64,0.22)'; c.fill();
  c.save(); c.translate(p.x, p.y); c.scale(flip, 1); c.rotate(pose.lean);
  const tk = clamp01(p.turn || 0), hip = -h * 0.24, sh = -h * 0.5, tw = h * 0.3 * (p.bw || 1) * (1 - 0.28 * tk), legW = h * 0.075, armW = h * 0.06;
  const sleeve = costume.sleeve || skin;
  limb(c, u, tw * 0.32, sh + armW * 0.4, h * 0.13, pose.armR[0], pose.armR[1], armW, sleeve, 'hand', skin, 1);     // back arm
  for (const [s, L] of [[-1, pose.legL], [1, pose.legR]]) limb(c, u, s * tw * 0.2 * (1 - 0.6 * tk), hip, h * 0.115, L[0], L[1], legW, costume.legs || skin, 'shoe', costume.shoes, s);
  const sk = costume.skirt ? 0.62 : 0.5, sy = hip + (costume.skirt ? h * 0.1 : 0);
  const torsoClip = () => { c.beginPath(); c.moveTo(-tw * 0.42, sh); c.quadraticCurveTo(-tw * 0.55, hip * 0.6, -tw * sk, sy);
    c.lineTo(tw * sk, sy); c.quadraticCurveTo(tw * 0.55, hip * 0.6, tw * 0.42, sh); c.closePath(); };
  torsoClip(); c.fillStyle = costume.torso; c.fill();
  c.save(); torsoClip(); c.clip();
  if (costume.sash) { c.beginPath(); c.moveTo(-tw * 0.5, sh); c.lineTo(-tw * 0.2, sh); c.lineTo(tw * 0.6, hip); c.lineTo(tw * 0.3, hip + h * 0.05); c.closePath(); fillStroke(c, u, costume.sash, LINE.inner); }
  if (costume.cross) { c.fillStyle = costume.cross; c.fillRect(-tw * 0.07, sh + h * 0.04, tw * 0.14, h * 0.2); c.fillRect(-tw * 0.25, sh + h * 0.09, tw * 0.5, h * 0.05); }
  if (costume.overalls) { c.fillStyle = costume.overalls; c.fillRect(-tw * 0.32, sh + h * 0.09, tw * 0.64, h * 0.3); c.fillRect(-tw * 0.32, sh, tw * 0.1, h * 0.1); c.fillRect(tw * 0.22, sh, tw * 0.1, h * 0.1); }
  if (costume.checks) { for (let i = -6; i <= 6; i++) { c.fillStyle = 'rgba(31,35,64,0.18)'; c.fillRect(i * h * 0.03, sh, h * 0.012, h); c.fillRect(-tw, sh + (i + 6) * h * 0.03, tw * 2, h * 0.012); } }
  if (costume.waistcoat) { c.beginPath(); c.moveTo(-tw * 0.3, sh); c.lineTo(0, sh + h * 0.12); c.lineTo(tw * 0.3, sh); c.lineTo(tw * 0.32, hip); c.lineTo(-tw * 0.32, hip); c.closePath(); fillStroke(c, u, costume.waistcoat, LINE.inner); }
  if (costume.braces) for (const sd of [-1, 1]) { c.fillStyle = costume.braces; c.fillRect(sd * tw * 0.25 - h * 0.012, sh, h * 0.024, hip - sh); }
  if (costume.crossbelts && !p.back) for (const sd of [-1, 1]) { c.beginPath(); c.moveTo(sd * tw * 0.45, sh); c.lineTo(-sd * tw * 0.45, hip); c.lineWidth = h * 0.035; c.strokeStyle = costume.crossbelts; c.stroke(); }
  if (costume.belt) { c.fillStyle = costume.belt; c.fillRect(-tw, hip - h * 0.06, tw * 2, h * 0.04); }
  if (costume.buttons) for (let i = 0; i < 4; i++) { c.beginPath(); c.arc(tw * (0.08 + 0.3 * tk), sh + h * (0.06 + i * 0.05), h * 0.012, 0, 7); fillStroke(c, u, costume.buttons, LINE.inner * 0.6); }
  if (costume.pockets && !p.back) for (const sd of [-1, 1]) { c.beginPath(); c.roundRect(sd * tw * 0.2 - tw * 0.11, sh + h * 0.06, tw * 0.22, h * 0.08, h * 0.01); fillStroke(c, u, shade(costume.torso, 0.93), LINE.inner * 0.8);
    c.beginPath(); c.moveTo(sd * tw * 0.2 - tw * 0.12, sh + h * 0.06); c.lineTo(sd * tw * 0.2 + tw * 0.12, sh + h * 0.06); c.lineTo(sd * tw * 0.2, sh + h * 0.085); c.closePath(); fillStroke(c, u, shade(costume.torso, 0.85), LINE.inner * 0.8);
    c.beginPath(); c.arc(sd * tw * 0.2, sh + h * 0.078, h * 0.007, 0, 7); c.fillStyle = PAL.mustard; c.fill(); }
  c.fillStyle = 'rgba(31,35,64,0.12)'; c.fillRect(tw * 0.22, sh, tw, h); c.restore();
  torsoClip(); stroke(c, u);
  if (p.belly) { c.beginPath(); c.ellipse(tw * 0.05, hip - h * 0.08, tw * 0.5 * p.belly, h * 0.13 * p.belly, 0, 0, 7); fillStroke(c, u, costume.waistcoat || costume.torso); if (costume.buttons) for (let i = 0; i < 3; i++) { c.beginPath(); c.arc(tw * 0.05, hip - h * (0.16 - i * 0.07), h * 0.01, 0, 7); c.fillStyle = costume.buttons; c.fill(); } }
  if (costume.epaulettes) for (const sd of [-1, 1]) { c.beginPath(); c.ellipse(sd * tw * 0.42, sh + h * 0.01, tw * 0.2, h * 0.03, 0, 0, 7); fillStroke(c, u, costume.epaulettes, LINE.inner); for (let k = -2; k <= 2; k++) { c.beginPath(); c.moveTo(sd * tw * 0.42 + k * tw * 0.07, sh + h * 0.03); c.lineTo(sd * tw * 0.42 + k * tw * 0.08, sh + h * 0.06); stroke(c, u, LINE.inner, costume.epaulettes); } }
  if (costume.pockets && !p.back) { c.beginPath(); c.moveTo(-tw * 0.22, sh - h * 0.005); c.lineTo(0, sh + h * 0.05); c.lineTo(tw * 0.22, sh - h * 0.005); stroke(c, u, LINE.inner, shade(costume.torso, 0.7)); }
  if (costume.cravat) { c.beginPath(); c.moveTo(-h * 0.04, sh); c.lineTo(h * 0.04, sh); c.lineTo(h * 0.05, sh + h * 0.07); c.lineTo(0, sh + h * 0.09); c.lineTo(-h * 0.05, sh + h * 0.07); c.closePath(); fillStroke(c, u, '#fffaf0', LINE.inner); }
  if (costume.mail) { c.beginPath(); c.ellipse(0, sh, tw * 0.45, h * 0.05, 0, 0, 7); fillStroke(c, u, '#9aa3ad', LINE.inner); }
  if (costume.chain && !p.back) { c.beginPath(); c.moveTo(-tw * 0.32, sh + h * 0.01); c.quadraticCurveTo(0, sh + h * 0.2, tw * 0.32, sh + h * 0.01); c.lineWidth = h * 0.014; c.strokeStyle = costume.chain; c.setLineDash([h * 0.012, h * 0.008]); c.stroke(); c.setLineDash([]); c.beginPath(); c.arc(0, sh + h * 0.115, h * 0.025, 0, 7); fillStroke(c, u, costume.chain, LINE.inner); }
  if (costume.ermine) { for (const sd of [-1, 1]) { c.beginPath(); c.rect(sd * tw * 0.42 - tw * 0.1, sh, tw * 0.2, hip - sh + h * 0.05); fillStroke(c, u, '#f6f1e6', LINE.inner); for (let k = 0; k < 4; k++) { c.fillStyle = INK; c.fillRect(sd * tw * 0.42 - h * 0.004, sh + h * (0.04 + k * 0.06), h * 0.008, h * 0.02); } } }
  if (costume.ruff) { const rw = costume.ruff === 'small' ? 0.85 : 1.25, n = 16; c.beginPath(); c.ellipse(0, sh - h * 0.005, r * rw, r * 0.32 * rw, 0, 0, 7); fillStroke(c, u, '#fbf8f0');
    for (let k = 0; k < n; k++) { const a = k / n * Math.PI * 2; c.beginPath(); c.moveTo(Math.cos(a) * r * rw * 0.35, sh + Math.sin(a) * r * 0.1); c.lineTo(Math.cos(a) * r * rw * 0.97, sh - h * 0.005 + Math.sin(a) * r * 0.3 * rw); stroke(c, u, LINE.inner * 0.6, 'rgba(31,35,64,0.35)'); } }
  c.save(); c.translate(0, sh - r * 0.92); c.rotate(pose.tilt);
  if (costume.mail) { c.beginPath(); c.ellipse(0, 0, r * 1.18, r * 1.15, 0, 0, 7); fillStroke(c, u, '#9aa3ad'); }
  if (p.hat === 'wig' || p.hat === 'hair') hat(c, u, r, 'wig-back', PAL.hair[p.hairCol ?? 1]);
  const hc = p.hairColor || PAL.hair[p.hairCol ?? 1];
  if (p.hairStyle === 'ringlets') for (const sd of [-1, 1]) for (let k = 0; k < 4; k++) { c.beginPath(); c.ellipse(sd * r * (0.95 + k * 0.08), r * (-0.1 + k * 0.32), r * 0.24, r * 0.2, 0, 0, 7); fillStroke(c, u, hc, LINE.inner); c.beginPath(); c.arc(sd * r * (0.95 + k * 0.08), r * (-0.1 + k * 0.32), r * 0.09, 0.5, 5); stroke(c, u, LINE.inner * 0.7); }
  if (p.hy) c.scale(1, p.hy);
  if (p.back) { c.beginPath(); c.ellipse(0, 0, r, r * 1.02, 0, 0, 7); fillStroke(c, u, skin); for (const sd of [-1, 1]) { c.beginPath(); c.ellipse(sd * r * 0.98, r * 0.18, r * 0.2, r * 0.26, 0, 0, 7); fillStroke(c, u, skin, LINE.main * 0.8); }
    c.beginPath(); c.ellipse(0, r * 0.1, r * 0.95, r * 0.8, 0, Math.PI * 1.02, Math.PI * 1.98); c.lineTo(r * 0.9, r * 0.3); c.quadraticCurveTo(0, r * 0.55, -r * 0.9, r * 0.3); c.closePath(); fillStroke(c, u, PAL.hair[p.hairCol ?? 1], LINE.inner); }
  else head(c, u, r, skin, p.expr, p.gaze, { beard: p.beard, moustache: p.moustache, sideburns: p.sideburns, turn: p.turn });
  if (p.hairStyle === 'wild' && !p.hat) { c.beginPath(); const N = 13; for (let k = 0; k <= N; k++) { const a = Math.PI * (1.0 + k / N), rr = k % 2 ? 1.32 : 0.98; c.lineTo(Math.cos(a) * r * rr * 1.02, Math.sin(a) * r * rr * 1.05 - r * 0.12); }
    c.quadraticCurveTo(r * 0.5, -r * 0.35, 0, -r * 0.55); c.quadraticCurveTo(-r * 0.5, -r * 0.3, -r * 1.0, -r * 0.12); c.closePath(); fillStroke(c, u, hc, LINE.inner * 1.2); }
  if (p.hairStyle === 'bald') { c.beginPath(); c.ellipse(-r * 0.3, -r * 0.7, r * 0.2, r * 0.08, -0.4, 0, 7); c.fillStyle = 'rgba(255,255,255,0.45)'; c.fill(); }
  if (p.hat) hat(c, u, r, p.hat, hc);
  c.restore();
  limb(c, u, -tw * 0.32, sh + armW * 0.4, h * 0.13, -pose.armL[0], -pose.armL[1], armW, sleeve, 'hand', skin, -1);    // front arm
  c.restore();
}

// The 1932 antagonist: an emu with a face (same eye/brow system), shaggy body, long legs.
export function emu(c, u, p) {
  const h = p.h * u, flip = p.flip ? -1 : 1, e = { ...EXPR[p.expr || 'smug'], _skin: '#7f8aa8' };
  c.beginPath(); c.ellipse(p.x, p.y + h * 0.01, h * 0.16, h * 0.025, 0, 0, 7); c.fillStyle = 'rgba(31,35,64,0.22)'; c.fill();
  c.save(); c.translate(p.x, p.y); c.scale(flip, 1); c.rotate(p.lean || 0);
  for (const [s, a] of [[-1, (p.legs || [0.15, -0.1])[0]], [1, (p.legs || [0.15, -0.1])[1]]]) {
    c.save(); c.translate(s * h * 0.06, -h * 0.42); c.rotate(a);
    c.beginPath(); c.moveTo(0, 0); c.lineTo(0, h * 0.42); c.lineWidth = h * 0.03 + LINE.main * 2 * u; c.strokeStyle = INK; c.stroke(); c.lineWidth = h * 0.03; c.strokeStyle = '#8f8a80'; c.stroke();
    c.beginPath(); for (const t of [-0.5, 0, 0.5]) { c.moveTo(0, h * 0.42); c.lineTo(Math.sin(t) * h * 0.08 + h * 0.03, h * 0.42 + Math.cos(t) * h * 0.02); } stroke(c, u, LINE.main * 0.8); c.restore();
  }
  c.beginPath(); const N = 26;
  for (let i = 0; i <= N; i++) { const a = i / N * Math.PI * 2, rr = 1 + (i % 2 ? 0.09 : -0.04);
    const x = Math.cos(a) * h * 0.24 * rr - h * 0.04, y = -h * 0.55 + Math.sin(a) * h * 0.16 * rr; i ? c.lineTo(x, y) : c.moveTo(x, y); }
  c.closePath(); fillStroke(c, u, '#5e4e42');
  for (let i = 0; i < 9; i++) { c.beginPath(); const x = -h * 0.2 + i * h * 0.045; c.moveTo(x, -h * 0.62 + (i % 3) * h * 0.03); c.quadraticCurveTo(x + h * 0.02, -h * 0.55, x - h * 0.01, -h * 0.48); stroke(c, u, LINE.inner * 0.8, 'rgba(31,35,64,0.45)'); }
  c.beginPath(); c.moveTo(h * 0.14, -h * 0.62); c.quadraticCurveTo(h * 0.3, -h * 0.75, h * 0.2, -h * 0.92); c.lineWidth = h * 0.07 + LINE.main * 2 * u; c.strokeStyle = INK; c.stroke(); c.lineWidth = h * 0.07; c.strokeStyle = '#7f8aa8'; c.stroke();
  c.save(); c.translate(h * 0.21, -h * 0.97); c.rotate(p.tilt || 0); const r = h * 0.075;
  c.beginPath(); c.ellipse(0, 0, r * 1.1, r, 0, 0, 7); fillStroke(c, u, '#7f8aa8');
  c.beginPath(); c.moveTo(r * 0.8, -r * 0.1); c.quadraticCurveTo(r * 2.0, r * 0.05, r * 0.85, r * 0.45); c.closePath(); fillStroke(c, u, '#3b3530', LINE.inner);
  eye(c, u, r * 0.15, -r * 0.15, r * 0.5, e, 1, p.gaze || [0.5, 0]);
  brow(c, u, r * 0.15, -r * 0.15, r * 0.5, e.brow[0], e.brow[1], 1);
  if (p.hat) { c.save(); c.translate(-r * 0.1, r * 0.15); hat(c, u, r * 0.95, p.hat, PAL.hair[1]); c.restore(); } else {
  c.beginPath(); c.moveTo(-r * 0.6, -r * 0.9); c.lineTo(-r * 0.4, -r * 1.4); c.lineTo(-r * 0.15, -r * 0.95); c.lineTo(r * 0.05, -r * 1.35); c.lineTo(r * 0.2, -r * 0.9); fillStroke(c, u, '#4a3d33', LINE.inner); }
  c.restore(); c.restore();
}
