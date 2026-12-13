// Living environments: procedural background activity (walkers, chatting pairs, workers, vendors, kids, dogs),
// market stalls and street dressing, so a frame never holds still behind the story (STYLE_GUIDE rules 15 + 20).
// Seeded: change `seed` for a different street. Background people are smaller, desaturated by depth (pass haze via
// motion.js layers) and never react unless told (`react` at a time = they turn and look). Index: CAPABILITIES.md.
import { INK, LINE, rng, fillStroke, stroke } from './style.js';
import { clamp, lerp } from './kit.js';
import { person } from './character.js';
import { cycle } from './rig.js';
import { act } from './direction.js';

const W = 1080, TAU = Math.PI * 2;
const COST = ['farmer', 'clerk17', 'doublet', 'hbc', 'farmer', 'clerk17'];
const TINT = [{}, { torso: '#6b4a3a', sleeve: '#6b4a3a' }, { torso: '#3e5a4a', sleeve: '#3e5a4a' }, { torso: '#8a7a60', sleeve: '#8a7a60' }, { torso: '#5a4a6a', sleeve: '#5a4a6a' }, { torso: '#9a5a3a', sleeve: '#9a5a3a' }];
const HATS = [null, 'tricorne', 'cap', null, 'bonnet', 'tophat', null];

// o = { y (ground), x0, x1, n, h, seed, kinds: ['walk','chat','sweep','carry','sell','kid','dog','idle','sit'],
//       spec(i) -> person spec override, react: { at, look: x } , era hats: o.hats }
export function bgLife(c, t, o = {}) {
  const r = rng(o.seed || 5), n = o.n || 8, kinds = o.kinds || ['walk', 'walk', 'chat', 'idle', 'carry', 'kid'], h0 = o.h || 330, y = o.y ?? 1350, x0 = o.x0 ?? -100, x1 = o.x1 ?? W + 100, span = x1 - x0;
  const people = [];
  for (let i = 0; i < n; i++) {
    const kind = kinds[Math.floor(r() * kinds.length)], h = h0 * (kind === 'kid' ? 0.62 : 0.9 + r() * 0.2), dir = r() < 0.5 ? 1 : -1, sp = 60 + r() * 50, home = x0 + r() * span, yy = y + (r() - 0.5) * (o.depth ?? 40);
    const base = { costume: COST[Math.floor(r() * COST.length)], tint: TINT[Math.floor(r() * TINT.length)], skin: Math.floor(r() * 4), hat: (o.hats || HATS)[Math.floor(r() * (o.hats || HATS).length)] || undefined, hairCol: Math.floor(r() * 4), h, expr: 'neutral', ...(o.spec ? o.spec(i) : {}) };
    const reacting = o.react && t >= o.react.at;
    if (kind === 'walk' || kind === 'kid') {
      const x = x0 + (((home - x0) + dir * t * sp * (kind === 'kid' ? 1.6 : 1)) % span + span) % span, cy = cycle(kind === 'kid' ? 'run' : 'walk', t, kind === 'kid' ? 2.4 : 1.5, 0.9, i);
      people.push({ ...base, turn: reacting ? 0.3 : 1, flip: reacting ? o.react.look < x : dir < 0, expr: reacting ? 'shocked' : base.expr, pose: reacting ? act('recoil', t).pose : cy.pose, x, y: yy + (reacting ? 0 : cy.dy) });
    } else if (kind === 'chat') {
      const talkA = Math.sin(t * 1.3 + i) > 0, gap = h * 0.42;
      people.push({ ...base, turn: 0.6, flip: false, x: home - gap / 2, y: yy, expr: talkA ? 'laughing' : 'neutral', pose: act(talkA ? 'present' : 'idle', t, i).pose });
      people.push({ ...base, costume: COST[(i + 2) % COST.length], tint: TINT[(i + 3) % TINT.length], skin: (base.skin + 1) % 4, turn: 0.6, flip: true, x: home + gap / 2, y: yy, expr: talkA ? 'neutral' : 'smug', pose: act(talkA ? 'idle' : 'shrug', t, i + 1).pose });
    } else if (kind === 'sweep') {
      const s = Math.sin(t * 4 + i); people.push({ ...base, turn: 0.8, flip: dir < 0, x: home, y: yy, pose: { lean: 0.2, armL: [0.9 + 0.3 * s, 0.4], armR: [0.7 + 0.3 * s, 0.6] }, _broom: s });
    } else if (kind === 'carry') {
      const x = x0 + (((home - x0) + dir * t * sp * 0.7) % span + span) % span, cy = cycle('walk', t, 1.2, 0.7, i);
      people.push({ ...base, turn: 1, flip: dir < 0, x, y: yy + cy.dy, pose: { ...cy.pose, armL: [2.6, 1.6], armR: [2.6, 1.6] }, _load: true });
    } else if (kind === 'dog') {
      const x = x0 + (((home - x0) + dir * t * sp * 2) % span + span) % span; people.push({ _dog: true, x, y: yy, dir, h });
    } else if (kind === 'sit') people.push({ ...base, turn: 0.4, flip: dir < 0, x: home, y: yy + 60 * (h / 600), pose: { legL: [1.45, -1.5], legR: [1.35, -1.45], armL: [0.6, -1.2], armR: [0.5, -1.0] } });
    else people.push({ ...base, turn: r() < 0.5 ? 0.5 : 0, flip: dir < 0, x: home, y: yy, expr: reacting ? 'gasp' : base.expr, pose: act(reacting ? 'recoil' : 'idle', t, i).pose });
  }
  people.sort((a, b) => a.y - b.y).forEach(p => {
    if (p._dog) return dog(c, t, p.x, p.y, p.h / 600, p.dir);
    person(c, 1, p);
    if (p._load) { c.beginPath(); c.rect(p.x - p.h * 0.12, p.y - p.h * 1.15, p.h * 0.24, p.h * 0.16); fillStroke(c, 1, '#b48c63', LINE.inner); }
    if (p._broom != null) { const bx = p.x + (p.flip ? -1 : 1) * p.h * 0.18; c.beginPath(); c.moveTo(bx, p.y - p.h * 0.5); c.lineTo(bx + p._broom * 40, p.y); stroke(c, 1, 6, '#8a6a4a'); c.beginPath(); c.ellipse(bx + p._broom * 40, p.y - 8, 30, 10, 0, 0, TAU); fillStroke(c, 1, '#c9a96a', LINE.inner); }
  });
}

export function dog(c, t, x, y, s = 0.5, dir = 1) {
  const ph = Math.sin(t * 14), tail = Math.sin(t * 20) * 0.5;
  c.save(); c.translate(x, y); c.scale(dir * s * 2, s * 2);
  for (const lx of [-40, -25, 25, 40]) { c.beginPath(); c.moveTo(lx, -40); c.lineTo(lx + ph * (lx > 0 ? 10 : -10), 0); stroke(c, 1, 7, INK); }
  c.beginPath(); c.ellipse(0, -50, 55, 22, 0, 0, TAU); fillStroke(c, 1, '#a8825a', LINE.inner);
  c.beginPath(); c.ellipse(60, -72, 22, 18, 0.2, 0, TAU); fillStroke(c, 1, '#a8825a', LINE.inner);
  c.beginPath(); c.ellipse(52, -88, 8, 14, -0.4, 0, TAU); fillStroke(c, 1, '#6b4e33', LINE.inner * 0.7);
  c.beginPath(); c.moveTo(-55, -55); c.quadraticCurveTo(-80, -70 + tail * 20, -85, -85 + tail * 30); stroke(c, 1, 6, INK);
  c.beginPath(); c.arc(68, -76, 3, 0, TAU); c.fillStyle = INK; c.fill(); c.restore();
}

// market stall with an awning and goods. goods: 'fruit','fish','cloth','pots','bread','spice'
const GOODS = { fruit: ['#e8452c', '#f7962f', '#8aa64a', '#ffd65a'], fish: ['#8fb0c8', '#6a8aa6', '#b7c9d6'], cloth: ['#3e5aa8', '#b4473a', '#e3b23c', '#4a7a5a'], pots: ['#b0643c', '#8a4a2c', '#c9844a'], bread: ['#d9a35a', '#c48a3e', '#e8c07a'], spice: ['#c9542c', '#e3b23c', '#7a4a2c', '#5a7a2c'] };
export function stall(c, t, x, y, o = {}) {
  const w = o.w || 360, h = o.h || 300, col = o.col || ['#b4473a', '#f4ecd6'], r = rng(o.seed || x | 0), g = GOODS[o.goods || 'fruit'], flap = Math.sin(t * 2 + x) * 6;
  for (const px of [-w / 2 + 12, w / 2 - 12]) { c.beginPath(); c.rect(x + px - 8, y - h - 40, 16, h + 40); fillStroke(c, 1, '#6b4e33', LINE.inner); }
  c.beginPath(); c.rect(x - w / 2, y - h * 0.42, w, h * 0.42); fillStroke(c, 1, '#8a6a4a', LINE.inner);
  for (let i = 0; i < 16; i++) { const gx = x - w / 2 + 25 + (i % 8) * (w - 50) / 7, gy = y - h * 0.42 - 12 - Math.floor(i / 8) * 20; c.beginPath();
    if (o.goods === 'fish') c.ellipse(gx, gy, 22, 9, 0.2, 0, TAU); else if (o.goods === 'cloth') c.rect(gx - 18, gy - 12, 36, 24); else c.arc(gx, gy, 13, 0, TAU);
    fillStroke(c, 1, g[Math.floor(r() * g.length)], LINE.inner * 0.7); }
  const stripes = 6; for (let i = 0; i < stripes; i++) { c.beginPath(); const ax = x - w / 2 - 20 + i * (w + 40) / stripes, aw = (w + 40) / stripes;
    c.moveTo(ax, y - h - 40); c.lineTo(ax + aw, y - h - 40); c.lineTo(ax + aw, y - h + 30 + flap); c.quadraticCurveTo(ax + aw / 2, y - h + 55 + flap, ax, y - h + 30 + flap); c.closePath(); fillStroke(c, 1, col[i % 2], LINE.inner); }
}
// street dressing: bunting / washing line between two points, flapping
export function bunting(c, t, a, b, o = {}) { const cols = o.cols || ['#b4473a', '#e3b23c', '#3e5aa8', '#f4ecd6'], n = o.n || 12, sag = o.sag ?? 60;
  const P = k => [lerp(a[0], b[0], k), lerp(a[1], b[1], k) + Math.sin(k * Math.PI) * sag];
  c.beginPath(); for (let i = 0; i <= 20; i++) { const [x, y] = P(i / 20); i ? c.lineTo(x, y) : c.moveTo(x, y); } stroke(c, 1, 3, INK);
  for (let i = 0; i < n; i++) { const [x, y] = P((i + 0.5) / n), f = Math.sin(t * 5 + i) * 6; c.beginPath(); c.moveTo(x - 18, y); c.lineTo(x + 18, y); c.lineTo(x + f, y + 44); c.closePath(); fillStroke(c, 1, cols[i % cols.length], LINE.inner * 0.7); }
}
