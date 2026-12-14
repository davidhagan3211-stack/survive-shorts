// STICKMAN STAGE 2 (2026-12-14): the recurring cast, the second move set and the drawing of transformed actors.
//   CAST       the original recurring characters (look, silhouette, gait, reaction set). Never copies another creator.
//   extend(A)  adds moves to a stickmove actor: pickUp lift throw push highFive gravity portal grow stretch signature
//              (+ ride, which needs the carrier: see stickscript.js). Size (grow/shrink) and gravity (upside down on
//              a ceiling) are actor timelines, so every later move keeps them.
//   joints(a, t)    world joints of an actor at t (scale + upside-down aware): props, items, cameras, checks.
//   drawCast(...)   drawActors() with scale, upside-down and portal fades.
// Pure at compile time (no DOM) so channel2/stickman/check.mjs can run it under node.
import { clamp, lerp, ease } from './kit.js';
import { POSES, SL, LOOK, GAIT_TABLE } from './stickmove.js';
import { stick } from './stick.js';

// ------------------------------------------------------------------ the recurring cast (cast bible, ROADMAP_STICKMAN.md)
// react = the character's reaction set (the auto-director's emotes); sig = its signature react; gait = multipliers/offsets
export const CAST = {
  pip:  { name: 'Pip', role: 'hero', h: 1, style: { ...LOOK.hero }, sig: 'idea',
          gait: {}, react: { fall: 'sweat', bonk: 'stars', win: 'hearts', lose: 'sweat', see: '!' } },
  vex:  { name: 'Vex', role: 'rival', h: 1.12, sig: 'proud',
          style: { solid: true, ink: '#1d1420', farInk: '#3d2b3c', headCol: '#fff4ee', scarf: false, tuft: 'spikes', hairCol: '#1d1420', hat: 'headband', hatCol: '#e63946', bulk: 0.86, hr: 0.92, knockout: '#fff6e8', koW: 0.022 },
          gait: { lean: 0.06, tilt: -0.12, arm: 0.7, bob: 0.6, lift: 1.25 }, react: { fall: 'anger', bonk: 'anger', win: '!', lose: 'anger', see: '?' } },
  bo:   { name: 'Bo', role: 'friend', h: 0.8, sig: 'laugh',
          style: { solid: true, ink: '#1b1d2a', farInk: '#33364c', headCol: '#fffaf0', scarf: false, hat: 'beanie', hatCol: '#2a9d58', pomCol: '#ffe08a', hr: 1.32, bulk: 1.22, knockout: '#fff6e8', koW: 0.022 },
          gait: { bob: 1.9, lift: 0.6, arm: 1.4, stride: 0.75, lean: -0.04, tilt: 0.06 }, react: { fall: '?', bonk: 'stars', win: 'hearts', lose: 'sweat', see: '!' }, late: 0.3 },
  hush: { name: 'Hush', role: 'mysterious', h: 1.05, sig: 'think',
          style: { solid: true, ink: '#120e1c', farInk: '#2a2140', headCol: '#2b2340', scarf: false, tuft: false, coat: '#3a2d5c', eyes: 'glow', eyeCol: '#7df9ff', bulk: 0.78, knockout: 'rgba(200,190,255,0.9)', koW: 0.02 },
          gait: { lift: 0.15, bob: 0, arm: 0.2, lean: 0.02, wind: 0.8 }, react: { fall: null, bonk: null, win: null, lose: null, see: null } },
  // ---- the APPROVED simple cast (owner, 2026-12-14; channel2/stickman/simple/cast_sheet_v2.jpg). Pip/Vex/Bo/Hush above are archived.
  sam:  { name: 'Sam', role: 'hero', h: 1, sig: 'idea', style: { skin: 'simple', shirt: '#e5762f', hair: 'curl' },
          gait: {}, react: { fall: 'sweat', bonk: 'stars', win: 'hearts', lose: 'sweat', see: '!' } },
  lou:  { name: 'Lou', role: 'rival', h: 1.16, sig: 'proud', style: { skin: 'simple', shirt: null, tie: '#2c3e70', hair: 'none', shr: 0.9 },
          gait: { lean: 0.04, tilt: -0.08, arm: 0.7, bob: 0.6, lift: 1.1 }, react: { fall: 'anger', bonk: 'anger', win: '!', lose: 'anger', see: '?' } },
  mia:  { name: 'Mia', role: 'friend', h: 0.9, sig: 'laugh', style: { skin: 'simple', shirt: '#3c9a6a', hair: 'pony', tieCol: '#e0b43a', shr: 1.04 },
          gait: { bob: 1.3, arm: 1.2, stride: 0.9 }, react: { fall: 'sweat', bonk: 'stars', win: 'hearts', lose: '?', see: '!' } },
  gus:  { name: 'Gus', role: 'friend', h: 0.96, sig: 'think', style: { skin: 'simple', shirt: '#3d6db3', hair: 'tuft', glasses: true, shr: 1.1 },
          gait: { bob: 0.8, lift: 0.7, arm: 0.8, stride: 0.85, lean: -0.02 }, react: { fall: '?', bonk: 'stars', win: '!', lose: 'sweat', see: '?' }, late: 0.25 },
  clone: { name: 'clone', role: 'extra', h: 1, style: { ...LOOK.clone }, sig: 'wave', gait: {}, react: { fall: 'sweat', bonk: 'stars', win: 'hearts', lose: 'sweat', see: '!' } },
};
CAST.hero = CAST.sam;   // the approved hero (Pip is archived)
// gait options for a character: the base gait with the character's offsets (lean, tilt) and multipliers (the rest)
export function gaitFor(look, name, op = {}) {
  const g = GAIT_TABLE[name], m = (CAST[look] || CAST.pip).gait, o = {};
  if (!g) return op;
  for (const [k, v] of Object.entries(m)) { if (k in op) continue; o[k] = k === 'lean' || k === 'tilt' ? (g[k] || 0) + v : k === 'wind' ? v : (g[k] ?? 1) * v; }
  return { ...o, ...op };
}

// ------------------------------------------------------------------ extension moves
const ground = (s0, base, extra = {}) => { const P = POSES[base] || base; return { x: s0.x, y: s0.y, face: s0.face, feet: P.feet, hipH: P.hipH, lift: [0, 0], ...extra, pose: { ...P.pose, ...(extra.pose || {}) } }; };
const sgn = s => s.face === 'l' ? -1 : 1, opp = f => f === 'l' ? 'r' : 'l';
const blendPose = (a, b, k) => { const o = {}; for (const key of new Set([...Object.keys(a), ...Object.keys(b)])) { const x = a[key], y = b[key];
  o[key] = Array.isArray(x) && Array.isArray(y) ? x.map((v, i) => lerp(v, y[i], k)) : typeof x === 'number' && typeof y === 'number' ? lerp(x, y, k) : (k < 0.5 ? x ?? y : y ?? x); } return o; };
// keyed pose curve: keys [[k, base, pose, expr]], k in 0..1 of the move
const keyed = (keys, k) => { let i = 0; while (i < keys.length - 2 && k > keys[i + 1][0]) i++; const [k0, b0, p0, e0] = keys[i], [k1, b1, p1, e1] = keys[Math.min(i + 1, keys.length - 1)];
  const q = k1 > k0 ? ease.io(clamp((k - k0) / (k1 - k0))) : 1, P0 = POSES[b0], P1 = POSES[b1];
  return { hipH: lerp(P0.hipH, P1.hipH, q), feet: P0.feet.map((v, j) => lerp(v, P1.feet[j], q)), pose: blendPose({ ...P0.pose, ...p0 }, { ...P1.pose, ...p1 }, q), expr: q < 0.5 ? e0 : e1 }; };
const keyedMove = (A, d, keys, ev = [], op = {}) => { const t0 = A.cur; for (const [k, kind] of ev) A.events.push({ kind, t: t0 + d * k, x: A._last().x, y: A._last().y });
  const dxF = op.dx || 0;
  return A.act(d, (lt, s) => { const k = clamp(lt / d), r = keyed(keys, k); return { ...ground(s, 'stand'), x: s.x + sgn(s) * dxF * ease.io(clamp((k - (op.dxFrom ?? 0.3)) / 0.4)), ...r, wind: op.wind ?? 0.4 }; },
    s => ({ ...ground(s, keys[keys.length - 1][1]), x: s.x + sgn(s) * dxF, expr: keys[keys.length - 1][3] || s.expr })); };

export function extend(A) {
  if (A._ext) return A; A._ext = true;
  const L = SL(A.h);
  A.scales = []; A.invs = [];                       // [t0, d, from, to] size keys; [t, inverted] gravity keys
  A.scaleAt = t => { let s = 1; for (const [t0, d, a, b] of A.scales) { if (t < t0) break; const k = clamp((t - t0) / d); s = k >= 1 ? b : lerp(a, b, ease.back ? ease.back(k) : ease.out(k)); } return s; };
  A.invAt = t => { let v = false; for (const [t0, x] of A.invs) { if (t < t0) break; v = x; } return v; };
  A.hidden = [];                                    // [t0, t1] portal transit: not drawn
  A._last = () => A.last();
  const baseAt = A.at;
  A.at = t => { const s = baseAt(t); if (!s) return s; const sc = A.scaleAt(t), inv = A.invAt(t); return sc !== 1 || inv ? { ...s, scale: sc, inv } : s; };

  // PICK UP: squat, reach to the floor, stand with the hand up (event 'pick' at the touch)
  A.pickUp = (d = 0.8) => keyedMove(A, d, [[0, 'stand', {}, 'curious'], [0.4, 'squat', { armR: [1.2, 0.1], lean: 0.8 }, 'curious'], [0.55, 'squat', { armR: [1.1, 0.1], lean: 0.75 }, 'happy'], [1, 'stand', { armR: [1.3, -0.9] }, 'happy']], [[0.45, 'pick']]);
  // LIFT something heavy overhead: squat, strain (shaking), press up; op.heavy wobbles the legs
  A.lift = (d = 1.2, op = {}) => { const t0 = A.cur; keyedMove(A, d, [[0, 'stand', {}, 'determined'], [0.25, 'squat', { armL: [1.2, 0.3], armR: [1.2, 0.3] }, 'determined'], [0.6, 'wide', { armL: [2.5, 0.6], armR: [2.5, 0.6], lean: 0 }, 'furious'], [1, 'wide', { armL: [3.0, 0.1], armR: [3.0, 0.1], lean: -0.05 }, op.heavy ? 'pain' : 'happy']], [[0.6, 'lift']]);
    if (op.heavy) { const c = A.seq[A.seq.length - 1], f = c.fn; c.fn = (lt, s) => { const r = f(lt, s); return { ...r, dy: Math.sin(lt * 40) * 6 * clamp((lt - d * 0.5) * 4), sq: [1, 1 - 0.03 * Math.abs(Math.sin(lt * 20))] }; }; }
    return A; };
  // THROW: wind-up (arm back, lean back), release (event 'throw' at 55 %), follow-through
  A.throw = (d = 0.7) => keyedMove(A, d, [[0, 'stand', {}, 'determined'], [0.45, 'brace', { armR: [-2.4, -0.6], armL: [1.2, 0.2], lean: -0.3, tilt: -0.1 }, 'determined'], [0.6, 'point', { armR: [2.0, 0.0], armL: [-0.6, 0.2], lean: 0.45 }, 'furious'], [1, 'point', { armR: [1.2, -0.2], lean: 0.2 }, 'smug']], [[0.55, 'throw']]);
  // PUSH: lunge forward with both palms (event 'push' at 40 %), moves 70 px
  A.push = (d = 0.8) => keyedMove(A, d, [[0, 'stand', {}, 'angry'], [0.25, 'brace', { armL: [0.6, 1.2], armR: [0.6, 1.2], lean: -0.2 }, 'angry'], [0.45, 'brace', { armL: [1.55, 0], armR: [1.6, 0], lean: 0.5 }, 'furious'], [1, 'stand', { armL: [1.2, 0.2], armR: [1.2, 0.2], lean: 0.2 }, 'smug']], [[0.4, 'push']], { dx: 70 });
  // HIGH FIVE: wind-up, slap high (event 'clap' at 45 %), proud bounce
  A.highFive = (d = 0.8) => keyedMove(A, d, [[0, 'stand', {}, 'happy'], [0.3, 'crouch', { armR: [2.6, 0.4] }, 'happy'], [0.45, 'tiptoe', { armR: [2.5, -0.1], armL: [0.3, 0] }, 'happy'], [1, 'cheer', {}, 'happy']], [[0.45, 'clap']], { dx: 30 });
  // SIGNATURE: the character's own reaction (CAST[look].sig)
  A.signature = (d = 1.0) => A.react(A.sig || 'idea', d);
  // GRAVITY FLIP: falls UP to a ceiling at toY (stands on it upside down), or, when already upside down, back down to
  // the floor at toY. A forward flip in the air; afterwards he faces the other way (he turned over). Events takeoff, land.
  A.gravity = (toY, d = 0.9) => {
    const s0 = A._last(), t0 = A.cur, up = !A.invAt(t0 + 1e-3), dir = sgn(s0), face = up ? s0.face : opp(s0.face);
    const y0 = up ? s0.y - L * 1.85 : s0.y + L * 1.85, y1 = up ? toY + L * 1.85 : toY - L * 1.85, r0 = up ? 0 : Math.PI;
    A.events.push({ kind: 'takeoff', t: t0 + 0.05, x: s0.x, y: s0.y }, { kind: 'land', t: t0 + d, x: s0.x, y: toY, v: 2200 });
    A.invs.push([t0, false], [t0 + d, up]);
    return A.act(d, (lt, s) => { const k = clamp(lt / d), q = ease.in(k) * 0.7 + k * 0.3;
      return { x: s.x, y: up ? s.y : toY, face, air: [s.x, lerp(y0, y1, q)], rot: r0 + Math.PI * ease.io(clamp((k - 0.1) / 0.8)), expr: k < 0.3 ? 'shock' : 'scared', wind: 1.3, sq: [0.9, 1.12],
        pose: { lean: 0.1, tilt: -0.2, armL: [2.4 + 0.4 * Math.sin(lt * 21), 0.5], armR: [2.5 + 0.4 * Math.cos(lt * 19), 0.4], legL: [0.5, -0.6], legR: [-0.2, -0.5] } }; },
      s => ({ ...ground({ ...s, y: toY, face: up ? opp(face) : face }, 'crouch'), expr: 'dizzy' }));
  };
  // PORTAL: dive into a portal ring here and pop out of one at (toX, toY): stretch in, transit, squash out. Events
  // portalIn, portalOut (the rings are drawn automatically at both ends).
  A.portal = (toX, toY, d = 0.9) => {
    const s0 = A._last(), t0 = A.cur, k1 = 0.38, k2 = 0.55;
    A.events.push({ kind: 'portalIn', t: t0 + d * k1, x: s0.x + sgn(s0) * 90, y: s0.y - L * 1.6 }, { kind: 'portalOut', t: t0 + d * k2, x: toX, y: toY - L * 1.6 });
    A.hidden.push([t0 + d * k1, t0 + d * k2]);
    return A.act(d, (lt, s) => { const k = clamp(lt / d);
      if (k < k1) { const q = ease.in(k / k1); return { ...ground(s, 'crouch'), x: s.x + sgn(s) * 90 * q, sq: [1 - 0.75 * q, 1 + 0.5 * q], expr: 'shock', pose: { ...POSES.crouch.pose, armL: [2.0, 0], armR: [2.1, 0], lean: 0.6 }, wind: 1 }; }
      const q = clamp((k - k2) / (1 - k2)), w = ease.back ? ease.back(q) : ease.out(q);
      return { ...ground({ ...s, x: toX, y: toY }, q < 0.5 ? 'star' : 'stand'), sq: [0.3 + 0.7 * w, 1.4 - 0.4 * w], expr: q < 0.6 ? 'dazed' : 'curious', wind: 1 - q }; },
      s => ({ ...ground({ ...s, x: toX, y: toY }, 'stand'), expr: 'curious' }));
  };
  // GROW / SHRINK: to `factor` times the normal height over d (overshoot + settle); stays until the next grow
  A.grow = (factor, d = 0.7) => { const t0 = A.cur, from = A.scaleAt(t0 + 1e-3); A.scales.push([t0 + d * 0.15, d * 0.7, from, factor]);
    A.events.push({ kind: 'grow', t: t0 + d * 0.15, x: A._last().x, y: A._last().y });
    return A.act(d, (lt, s) => { const k = clamp(lt / d); return { ...ground(s, factor > from ? 'star' : 'crouch'), expr: k < 0.6 ? 'shock' : (factor > from ? 'happy' : 'scared'), wind: 0.8,
      pose: { ...POSES[factor > from ? 'star' : 'crouch'].pose, tilt: 0.1 * Math.sin(lt * 18) } }; }, s => ({ ...ground(s, 'stand'), expr: factor > from ? 'happy' : 'scared' })); };
  // STRETCH: rubber-band body: tall, squashed, wobbling back (event 'boing')
  A.stretch = (d = 0.9) => { A.events.push({ kind: 'boing', t: A.cur + 0.05, x: A._last().x, y: A._last().y });
    return A.act(d, (lt, s) => { const w = Math.exp(-lt * 4.5) * Math.cos(lt * 16); return { ...ground(s, 'stand'), sq: [1 - 0.38 * w, 1 + 0.7 * w], expr: lt < 0.3 ? 'shock' : 'dazed', pose: { ...POSES.stand.pose, armL: [0.3 + w, 0], armR: [0.3 + w, 0] } }; },
      s => ({ ...ground(s, 'stand'), expr: 'dazed' })); };
  return A;
}

// ride: actor A is carried overhead by `carrier` for d (lying across the raised hands, flailing)
export function ride(A, carrier, d) {
  const t0 = A.cur, L = SL(A.h);
  return A.act(d, (lt, s) => { const J = joints(carrier, t0 + lt), dir = carrier.at(t0 + lt).face === 'l' ? -1 : 1;
    return { x: J.head.x, y: carrier.at(t0 + lt).y, face: carrier.at(t0 + lt).face, air: [J.head.x, J.head.y - J.head.r - L * 0.55], rot: Math.PI / 2 * dir * 0.92, expr: 'scared', wind: 1,
      pose: { lean: 0, tilt: -0.3, armL: [2.3 + 0.5 * Math.sin(lt * 20), 0.4], armR: [2.6 + 0.5 * Math.cos(lt * 18), 0.3], legL: [0.6 + 0.4 * Math.sin(lt * 16), -0.4], legR: [-0.3 + 0.4 * Math.cos(lt * 17), -0.5] } }; });
}

// ------------------------------------------------------------------ geometry + drawing
export function joints(a, t) {
  const s = a.at(t); if (!s) return null; const sc = s.scale || 1;
  const J = stick(null, { ...a.style, ...s, h: a.h * sc, t, dryRun: true });
  if (!s.inv) return J; const fy = y => 2 * s.y - y, P = ([x, y]) => [x, fy(y)];
  return { hip: P(J.hip), sh: P(J.sh), head: { ...J.head, y: fy(J.head.y) }, handR: P(J.handR), handL: P(J.handL), footL: P(J.footL), footR: P(J.footR) };
}
// a follow() target proxy: the camera frames the body (upside-down or scaled actors included)
export function camProxy(a) {
  return { h: a.h, events: a.events, at: t => { const s = a.at(t); if (!s) return s; const sc = s.scale || 1;
    if (s.air) return s; if (s.inv) return { ...s, y: s.y + a.h * sc * 1.1 }; return sc !== 1 ? { ...s, y: s.y - a.h * 0.55 * (sc - 1) } : s; } };
}
export function drawCast(c, t, list, o = {}) {
  const states = list.map((a, i) => ({ a, i, s: a.at(t) })).filter(q => q.s && (q.a.born ?? -1e9) <= t && (q.a.gone ?? 1e9) > t && !(q.a.hidden || []).some(([x, y]) => t >= x && t < y));
  states.sort((p, q) => p.s.y - q.s.y || (p.a.z || 0) - (q.a.z || 0));
  const J = [];
  for (const { a, i, s } of states) { const born = a.born ?? -1, k = clamp((t - born) / 0.18), pop = 0.3 + 0.7 * (ease.back ? ease.back(k) : k), sc = s.scale || 1;
    const p = { h: a.h * sc, t: t + i * 0.37, ...a.style, ...s, sq: s.sq ? [s.sq[0] * pop, s.sq[1] * pop] : [pop, pop] };
    if (s.inv) { c.save(); c.translate(0, 2 * s.y); c.scale(1, -1); stick(c, { ...p, shadow: false }); c.restore(); }
    else stick(c, p);
    J[i] = joints(a, t); }
  return J;
}
