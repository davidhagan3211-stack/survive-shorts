// Stickman choreography library (Stickman Division): an actor is a list of MOVES; at(t) returns the stick() props for
// that moment, so an episode is choreography data, not drawing code. Grows with every production. Index:
// engine/CAPABILITIES.md. Conventions: x = world x of the body, y = the ground line under it (pixels); facing 'r'|'l'.
// Moves (all chainable, each starts where the previous ended; durations in s):
//   idle(d,{expr})  pose(d, name|obj, {expr})  react(name, d)            full-body acting (REACT list below)
//   walk(toX, d)  run(toX, d, {stop:'skid'})  sneak(toX, d)  crawl(toX, d)  planted-feet locomotion (no foot sliding)
//   jump(toX, toY, {h, d, flip, tuck})  hop(d)  fall(toY, d, {tumble, land:'feet'|'flat'})  tumble(vx, vy, d)
//   slide(toX, d)  slip(d)  climb(toY, d)  swing(px, py, len, a0, a1, d)  hang(px, py, d)  squeeze(d)  teleport(toX, toY, d)
//   act(d, fn(lt, s0) -> state)   escape hatch for one-off physics; still returns standard state.
// Every jump/hop/landing reports its take-off and landing times in A.events (for SFX, clones, dust, shakes).
import { clamp, lerp, ease } from './kit.js';

const TAU = Math.PI * 2;
export const SL = h => h * 0.24;                                   // leg segment (matches stick.js)
const mix = (a, b, k) => Array.isArray(a) ? a.map((v, i) => lerp(v, b?.[i] ?? v, k)) : typeof a === 'number' ? lerp(a, b ?? a, k) : (k < 0.5 ? a : b);
export function blendState(a, b, k) {
  if (!a || k >= 1) return b; if (k <= 0) return a; if (!!a.air !== !!b.air) return k < 0.5 ? a : b;
  const o = { ...b }; for (const key of ['x', 'y', 'hipH', 'feet', 'lift', 'rot', 'sq', 'air', 'wind']) if (key in a && key in b) o[key] = mix(a[key], b[key], k);
  o.pose = {}; for (const key of new Set([...Object.keys(a.pose || {}), ...Object.keys(b.pose || {})])) o.pose[key] = key in (a.pose || {}) && key in (b.pose || {}) ? mix(a.pose[key], b.pose[key], k) : (b.pose || {})[key] ?? a.pose[key];
  return o;
}
// static grounded poses (planted-feet form: feet = [back, front] x offsets, hipH in leg-segment units)
export const POSES = {
  stand:   { feet: [-55, 50], hipH: 1.88, pose: { lean: 0.03, tilt: 0, armL: [0.25, -0.2], armR: [0.15, -0.25] } },
  crouch:  { feet: [-95, 85], hipH: 1.3, pose: { lean: 0.45, tilt: -0.1, armL: [0.9, 0.6], armR: [1.0, 0.6] } },
  squat:   { feet: [-80, 80], hipH: 1.05, pose: { lean: 0.55, tilt: -0.2, armL: [1.3, 0.4], armR: [1.3, 0.4] } },
  wide:    { feet: [-120, 110], hipH: 1.6, pose: { lean: 0.0, tilt: 0, armL: [1.6, 0.2], armR: [1.6, 0.2] } },
  star:    { feet: [-130, 130], hipH: 1.7, pose: { lean: 0, tilt: -0.1, armL: [-2.5, 0], armR: [2.5, 0] } },
  cheer:   { feet: [-60, 55], hipH: 1.88, pose: { lean: -0.05, tilt: -0.15, armL: [-2.8, 0.2], armR: [2.8, -0.2] } },
  point:   { feet: [-60, 60], hipH: 1.85, pose: { lean: 0.08, tilt: 0, armL: [0.2, -0.2], armR: [1.65, 0] } },
  shrug:   { feet: [-55, 50], hipH: 1.86, pose: { lean: -0.04, tilt: 0.15, armL: [-0.9, 1.9], armR: [0.9, -1.9] } },
  handsHips: { feet: [-60, 55], hipH: 1.86, pose: { lean: -0.04, tilt: 0.05, armL: [-0.6, 2.2], armR: [0.6, -2.2] } },
  tiptoe:  { feet: [-40, 40], hipH: 2.0, pose: { lean: 0.1, tilt: 0.05, armL: [1.2, 1.4], armR: [1.4, 1.5] } },
  salute:  { feet: [-30, 30], hipH: 1.92, pose: { lean: -0.05, tilt: -0.1, armL: [0.05, 0], armR: [2.75, 2.2] } },
  sit:     { feet: [-70, 90], hipH: 0.55, pose: { lean: 0.1, tilt: 0.05, armL: [0.5, 0.6], armR: [0.6, 0.6] } },
  brace:   { feet: [-110, 95], hipH: 1.45, pose: { lean: -0.25, tilt: -0.2, armL: [2.0, 0.6], armR: [2.2, 0.4] } },
};
// full-body reactions: a short performance over d seconds -> pose + expression + root motion (anticipation, hold, settle)
export const REACT = {
  shock:     (k, h) => ({ base: 'brace', dx: -40 * ease.out(clamp(k * 4)), dy: 60 * Math.sin(clamp(k * 3) * Math.PI), expr: 'shock', pose: { armL: [2.6, 0.4], armR: [2.7, 0.3], lean: -0.3, tilt: -0.25 } }),
  doubleTake:(k) => ({ base: 'stand', expr: k < 0.45 ? 'neutral' : 'shock', pose: { tilt: k < 0.2 ? 0 : k < 0.35 ? 0.25 : k < 0.45 ? -0.05 : -0.25, lean: k < 0.45 ? 0 : -0.2, armL: k < 0.45 ? [0.2, -0.2] : [2.2, 0.5], armR: k < 0.45 ? [0.2, -0.2] : [2.3, 0.4] }, gaze: k < 0.3 ? [0.8, 0] : [-0.8, 0], dy: k > 0.45 ? 40 * Math.sin(clamp((k - 0.45) * 4) * Math.PI) : 0 }),
  laugh:     (k, h, t) => ({ base: 'stand', expr: 'happy', pose: { lean: 0.25 + 0.08 * Math.sin(t * 30), tilt: 0.2, armL: [1.0, 1.6], armR: [1.1, 1.5] }, dy: -6 * Math.abs(Math.sin(t * 15)) }),
  cheer:     (k, h, t) => ({ base: 'cheer', expr: 'happy', dy: 70 * Math.abs(Math.sin(t * 9)), pose: { armL: [-2.8 + 0.3 * Math.sin(t * 18), 0.2], armR: [2.8 - 0.3 * Math.sin(t * 18), -0.2] } }),
  panic:     (k, h, t) => ({ base: 'wide', expr: 'scared', pose: { lean: 0.05 * Math.sin(t * 20), tilt: 0.15 * Math.sin(t * 13), armL: [2.4 + 0.6 * Math.sin(t * 25), 0.6], armR: [2.4 + 0.6 * Math.cos(t * 23), 0.6] }, dx: 12 * Math.sin(t * 17) }),
  facepalm:  (k) => ({ base: 'stand', expr: k < 0.3 ? 'deadpan' : 'pain', pose: { lean: 0.15, tilt: 0.3, armR: k < 0.3 ? [lerp(0.2, 2.4, k / 0.3), lerp(0, 1.8, k / 0.3)] : [2.4, 1.8], armL: [0.1, -0.1] } }),
  think:     (k, h, t) => ({ base: 'stand', expr: 'squint', pose: { tilt: 0.2, armR: [1.9, 2.0], armL: [0.7, 1.8] }, gaze: [0.4, -0.8] }),
  idea:      (k) => ({ base: 'stand', expr: k < 0.4 ? 'squint' : 'happy', pose: { tilt: k < 0.4 ? 0.2 : -0.1, armR: k < 0.4 ? [1.9, 2.0] : [2.9, 0.1], armL: [0.2, -0.2] }, dy: k > 0.4 ? 30 * Math.sin(clamp((k - 0.4) * 5) * Math.PI) : 0 }),
  gulp:      (k, h, t) => ({ base: 'stand', expr: 'scared', pose: { lean: -0.05, tilt: -0.05, armL: [0.3, -0.3], armR: [0.3, -0.3] }, sq: [1 - 0.04 * Math.sin(k * Math.PI), 1 + 0.06 * Math.sin(k * Math.PI)] }),
  freeze:    (k, h, t) => ({ base: 'tiptoe', expr: 'scared', pose: { lean: 0.0, tilt: 0.02 * Math.sin(t * 40) }, dx: 2 * Math.sin(t * 60) }),
  sneeze:    (k) => ({ base: 'stand', expr: k < 0.6 ? 'squint' : 'pain', pose: { lean: k < 0.6 ? -0.25 * k / 0.6 : 0.5, tilt: k < 0.6 ? -0.3 * k / 0.6 : 0.35, armL: [0.3, -0.3], armR: [0.3, -0.3] } }),
  proud:     (k) => ({ base: 'handsHips', expr: 'smug', pose: { lean: -0.1, tilt: -0.15 } }),
  wave:      (k, h, t) => ({ base: 'stand', expr: 'happy', pose: { armR: [2.7, 0.4 * Math.sin(t * 14)], tilt: -0.05 } }),
  sigh:      (k) => ({ base: 'stand', expr: 'deadpan', pose: { lean: 0.12 * Math.sin(k * Math.PI), tilt: 0.25 * Math.sin(k * Math.PI), armL: [0.05, 0], armR: [0.05, 0] }, dy: -18 * Math.sin(k * Math.PI) }),
  windmill:  (k, h, t) => ({ base: 'tiptoe', expr: 'scared', pose: { lean: 0.35 + 0.1 * Math.sin(t * 9), tilt: 0.1, armL: [t * 22, 0], armR: [t * 22 + Math.PI, 0] } }),
};

const resolve = (s, h) => s.air ? s : { ...s, hipH: (s.hipH ?? 1.88) * SL(h) };   // hipH is kept in leg units inside moves; px only for drawing

export function actor(o = {}) {
  const A = { h: o.h || 520, seq: [], events: [], cur: o.t0 || 0, style: o.style || {} };
  const L = SL(A.h);
  let last = { x: o.x ?? 540, y: o.y ?? 1600, face: o.face || 'r', ...POSES.stand, expr: o.expr || 'neutral' };
  const st = (s) => ({ ...s });
  const add = (d, fn, endFn) => { const t0 = A.cur, s0 = last; const clip = { t0, d, s0, fn }; A.seq.push(clip); last = endFn ? endFn(s0) : fn(d, s0); A.cur += d; return A; };
  const ground = (s0, base, extra = {}) => { const P = POSES[base] || base; return { x: s0.x, y: s0.y, face: s0.face, feet: P.feet, hipH: P.hipH, lift: [0, 0], ...extra, pose: { ...P.pose, ...(extra.pose || {}) } }; };
  const sgn = s => s.face === 'l' ? -1 : 1;
  // locomotion with planted feet: duty = share of the cycle a foot is on the ground; stride = px per foot cycle
  const gait = (s0, toX, d, g) => (lt) => {
    const dist = toX - s0.x, dir = Math.sign(dist) || 1, k = g.accel ? ease.io(clamp(lt / d)) : clamp(lt / d), bx = s0.x + dist * k, by = lerp(s0.y, g.toY ?? s0.y, k), trav = Math.hypot(dist, (g.toY ?? s0.y) - s0.y) * k;
    const ph = trav / g.stride, feet = [], lift = [];
    for (const off of [0, 0.5]) { const q = ph + off, n = Math.floor(q), fr = q - n, sw = fr > g.duty ? ease.io((fr - g.duty) / (1 - g.duty)) : 0;
      const fx = s0.x + dir * ((n + sw) * g.stride - off * g.stride - g.stride * 0.15); feet.push((fx - bx) * dir); lift.push(fr > g.duty ? Math.sin((fr - g.duty) / (1 - g.duty) * Math.PI) * g.lift : 0); }
    const sw = Math.sin(ph * TAU), bob = Math.abs(Math.cos(ph * TAU)), moving = Math.abs(dist) > 1 && lt < d;
    const fc = g.facing || (Math.abs(dist) < 1 ? s0.face : dir > 0 ? 'r' : 'l'), back = (fc === 'r' ? 1 : -1) !== dir;
    return { x: bx, y: by, face: fc, feet: back ? feet.map(v => -v) : feet, lift: moving ? lift : [0, 0], hipH: g.hip + g.bob * bob,
      pose: { lean: g.lean, tilt: g.tilt || 0, armL: [g.arm * sw + g.armBase, g.elbow], armR: [-g.arm * sw + g.armBase, g.elbow] }, expr: g.expr ?? s0.expr, wind: g.wind ?? 0.3 };
  };
  const GAITS = {
    walk: { stride: 150, duty: 0.6, lift: 40, hip: 1.84, bob: 0.06, lean: 0.06, arm: 0.45, armBase: 0.1, elbow: -0.3 },
    run: { stride: 300, duty: 0.38, lift: 90, hip: 1.72, bob: 0.12, lean: 0.32, arm: 1.0, armBase: 0.3, elbow: 1.4, wind: 0.9, accel: true },
    sprint: { stride: 380, duty: 0.32, lift: 120, hip: 1.66, bob: 0.14, lean: 0.48, arm: 1.2, armBase: 0.35, elbow: 1.6, wind: 1.2, accel: true },
    sneak: { stride: 110, duty: 0.7, lift: 55, hip: 1.45, bob: 0.05, lean: 0.35, arm: 0.2, armBase: 1.2, elbow: 1.4, wind: 0.1 },
    shuffle: { stride: 70, duty: 0.75, lift: 12, hip: 1.86, bob: 0.02, lean: -0.05, arm: 0.1, armBase: -1.4, elbow: 0, wind: 0.2 },
  };
  for (const [name, g] of Object.entries(GAITS)) A[name] = (toX, d, op = {}) => {
    const s0 = last; const f = gait(s0, toX, d, { ...g, ...op });
    add(d, (lt, s) => { const st0 = f(lt); return lt < 0.12 ? blendState(s, st0, lt / 0.12) : st0; }, s => ({ ...f(d), hipH: g.hip, feet: [-55, 50], lift: [0, 0], pose: POSES.stand.pose }));
    if (op.stop === 'skid') { const dir = Math.sign(toX - s0.x) || 1; A.events.push({ kind: 'skid', t: A.cur, x: toX });
      add(0.45, (lt, s) => ({ ...ground(s, 'brace'), x: s.x + dir * 60 * ease.out(clamp(lt / 0.3)), face: s.face, pose: { ...POSES.brace.pose, lean: -0.35 + 0.35 * ease.out(clamp((lt - 0.2) / 0.25)), armL: [1.8 + Math.sin(lt * 30) * 0.4, 0.4], armR: [2.0 - Math.sin(lt * 30) * 0.4, 0.4] }, expr: 'scared', wind: 1 - lt }), s => ({ ...ground(s, 'stand'), x: s.x + dir * 60 })); }
    return A;
  };
  A.idle = (d, op = {}) => add(d, (lt, s) => ({ ...ground(s, op.base || 'stand'), expr: op.expr || s.expr, gaze: op.gaze, pose: { ...(POSES[op.base || 'stand'].pose), tilt: 0.02 * Math.sin(lt * 2.4) }, hipH: (POSES[op.base || 'stand'].hipH) + 0.015 * Math.sin(lt * 2.4) }), s => ({ ...ground(s, op.base || 'stand'), expr: op.expr || s.expr }));
  A.pose = (d, name, op = {}) => add(d, (lt, s) => { const tgt = { ...ground(s, POSES[name] || name), expr: op.expr || s.expr, gaze: op.gaze, face: op.face || s.face }; return blendState(s, tgt, ease.out(clamp(lt / (op.blend ?? 0.15)))); }, s => ({ ...ground(s, POSES[name] || name), expr: op.expr || s.expr, face: op.face || s.face }));
  A.face = (dir) => { last = { ...last, face: dir }; return A; };
  A.react = (name, d, op = {}) => add(d, (lt, s) => { const r = REACT[name](lt / d, A.h, lt + (op.seed || 0)); const P = POSES[r.base];
      const tgt = { ...ground(s, r.base), x: s.x + (r.dx || 0) * sgn(s), hipH: P.hipH, dy: r.dy || 0, expr: r.expr, gaze: r.gaze, sq: r.sq, pose: { ...P.pose, ...(r.pose || {}) }, wind: 0.4 };
      return blendState(s, tgt, ease.out(clamp(lt / 0.12))); }, s => ({ ...ground(s, REACT[name](1, A.h, d).base), expr: REACT[name](1, A.h, d).expr }));
  // JUMP: anticipation crouch -> stretch take-off -> air (tuck or flip) -> squash landing with overshoot
  A.jump = (toX, toY, op = {}) => {
    const s0 = last, d = op.d || 0.9, ant = op.ant ?? 0.14, land = op.land ?? 0.2, air = d - ant - land, hj = op.h ?? 260, flips = op.flip || 0, dir = Math.sign(toX - s0.x) || (s0.face === 'l' ? -1 : 1);
    if (!op.noEvent) A.events.push({ kind: 'takeoff', t: A.cur + ant, x: s0.x, y: s0.y }, { kind: 'land', t: A.cur + ant + air, x: toX, y: toY });
    return add(d, (lt, s) => {
      if (lt < ant) { const k = ease.out(lt / ant); return blendState(s, { ...ground(s, 'crouch'), sq: [1 + 0.1 * k, 1 - 0.12 * k], expr: op.expr || 'determined' }, k); }
      if (lt < ant + air) { const k = (lt - ant) / air, x = lerp(s.x, toX, k), gy = lerp(s.y, toY, k), hy = gy - L * 1.85 - 4 * hj * k * (1 - k) - (lerp(s.y, toY, k) - gy);
        const st = k < 0.15 ? [0.85, 1.22] : [1, 1], tuck = op.tuck !== false ? Math.sin(k * Math.PI) : 0;
        return { x, y: Math.max(s.y, toY), air: [x, hy], rot: flips * TAU * ease.io(k), sq: st, face: dir > 0 ? 'r' : 'l', expr: op.expr || (flips ? 'happy' : 'determined'), wind: 1.2,
          pose: { lean: 0.15, tilt: -0.1, armL: [lerp(2.6, 1.4, tuck), 0.3], armR: [lerp(2.8, 1.6, tuck), 0.2], legL: [lerp(0.3, 1.5, tuck), lerp(-0.2, -2.0, tuck)], legR: [lerp(-0.2, 1.1, tuck), lerp(-0.1, -1.8, tuck)] } }; }
      const k = (lt - ant - air) / land, sq = Math.sin(k * Math.PI);
      return { ...ground({ ...s, x: toX, y: toY, face: dir > 0 ? 'r' : 'l' }, 'crouch'), hipH: lerp(1.25, 1.88, ease.out(k)), sq: [1 + 0.18 * sq, 1 - 0.2 * sq], expr: op.landExpr || 'determined', pose: { lean: lerp(0.5, 0.05, k), tilt: 0, armL: [lerp(1.6, 0.25, k), 0.3], armR: [lerp(1.8, 0.15, k), 0.3] } };
    }, s => ({ ...ground({ ...s, x: toX, y: toY, face: dir > 0 ? 'r' : 'l' }, 'stand'), expr: op.landExpr || 'determined' }));
  };
  A.hop = (d = 0.45, op = {}) => A.jump(last.x + (op.dx || 0), last.y, { d, h: op.h ?? 110, ant: 0.08, land: 0.12, ...op });
  // FALL from the current height (or a given start) to the ground at toY: flailing, scarf streaming; land on feet or flat
  A.fall = (toY, d, op = {}) => { const s0 = last, x1 = op.toX ?? s0.x, y0 = op.fromY ?? (s0.air ? s0.air[1] : s0.y - L * 1.85);
    A.events.push({ kind: op.land === 'flat' ? 'thud' : 'land', t: A.cur + d, x: x1, y: toY });
    add(d, (lt, s) => { const k = clamp(lt / d), x = lerp(s.x, x1, k), hy = lerp(y0, toY - (op.land === 'flat' ? 30 : L * 1.3), k * k), sp = op.tumble ? (op.spin ?? 6) * lt : 0.3 * Math.sin(lt * 8);
      return { x, y: toY, air: [x, hy], rot: sp, face: s.face, expr: op.expr || 'scared', wind: 1.5, sq: [0.92, 1.1], pose: { lean: 0, tilt: -0.3, armL: [2.6 + 0.5 * Math.sin(lt * 23), 0.5], armR: [2.6 + 0.5 * Math.cos(lt * 21), 0.4], legL: [0.4 + 0.3 * Math.sin(lt * 17), -0.4], legR: [-0.3 + 0.3 * Math.cos(lt * 19), -0.5] } }; },
      s => op.land === 'flat' ? { x: x1, y: toY, face: s.face, air: [x1, toY - 30], rot: Math.PI / 2 * sgn(s), pose: { lean: 0, tilt: 0, armL: [2.6, 0.2], armR: [2.4, 0.2], legL: [0.2, 0.1], legR: [-0.1, 0.2] }, expr: 'pain' } : { ...ground({ ...s, x: x1, y: toY }, 'crouch'), expr: 'pain' });
    return A; };
  // TUMBLE: ballistic flight with spin and bounces (knocked back, thrown)
  A.tumble = (vx, vy, d, op = {}) => { const s0 = last, g = 3200, floor = op.floor ?? s0.y;
    return add(d, (lt, s) => { let x = s.x + vx * lt, hy = (s.air ? s.air[1] : s.y - L * 1.6) + vy * lt + 0.5 * g * lt * lt; const lim = floor - 40, hit = hy > lim; if (hit) hy = lim;
      return { x, y: floor, air: [x, hy], rot: (op.spin ?? 9) * lt, face: s.face, expr: 'dizzy', wind: 1.4, pose: { lean: 0, tilt: 0.3, armL: [2.4, 0.8], armR: [-2.2, -0.6], legL: [1.0, -0.8], legR: [-0.8, 0.6] } }; },
      s => ({ x: s.x + vx * d, y: floor, face: s.face, air: [s.x + vx * d, floor - 40], rot: Math.PI / 2, pose: { lean: 0, tilt: 0, armL: [2.4, 0.3], armR: [2.2, 0.2], legL: [0.3, 0.2], legR: [-0.2, 0.3] }, expr: 'dizzy' })); };
  // SLIDE (feet first, on his back) and SLIP (banana-peel: feet up, lands on his back)
  A.slide = (toX, d, op = {}) => add(d, (lt, s) => { const k = ease.out(clamp(lt / d)), x = lerp(s.x, toX, k), dir = Math.sign(toX - s.x) || 1;
      return { x, y: s.y, face: dir > 0 ? 'r' : 'l', air: [x, s.y - 55], rot: -1.25 * dir * (dir > 0 ? 1 : -1), expr: op.expr || 'happy', wind: 1 - k, pose: { lean: 0, tilt: 0.6, armL: [2.2, 0.4], armR: [2.6, 0.2], legL: [0.2, -0.1], legR: [0.05, 0] } }; },
    s => ({ ...ground({ ...s, x: toX }, 'crouch') }));
  A.slip = (d = 0.6) => { A.events.push({ kind: 'thud', t: A.cur + d * 0.8, x: last.x, y: last.y });
    return add(d, (lt, s) => { const k = clamp(lt / (d * 0.8)), up = Math.sin(k * Math.PI) * 120;
      return { x: s.x + sgn(s) * 60 * k, y: s.y, face: s.face, air: [s.x + sgn(s) * 60 * k, s.y - L * 1.6 * (1 - k) - 40 * k - up], rot: -Math.PI / 2 * k * k * sgn(s), expr: 'shock', wind: 1, pose: { lean: 0, tilt: -0.2, armL: [2.6, 0.4], armR: [2.8, 0.3], legL: [1.2 * k, 0], legR: [1.0 * k, -0.2] } }; },
      s => ({ x: s.x + sgn(s) * 60, y: s.y, face: s.face, air: [s.x + sgn(s) * 60, s.y - 40], rot: -Math.PI / 2 * sgn(s), pose: { lean: 0, tilt: 0, armL: [2.6, 0.2], armR: [2.4, 0.2], legL: [0.2, 0.1], legR: [-0.1, 0.2] }, expr: 'pain' })); };
  // CLIMB a vertical (pipe, ladder, wall): alternating hand-over-hand reach with the opposite leg; side view
  A.climb = (toY, d, op = {}) => add(d, (lt, s) => { const k = clamp(lt / d), ph = k * (op.steps || 6) * Math.PI, wx = op.wallX ?? s.x + sgn(s) * 60, hy = lerp(s.air ? s.air[1] : s.y - L * 1.85, toY, k);
      const a = Math.sin(ph); return { x: wx - sgn(s) * 60, y: op.groundY ?? s.y, face: s.face, air: [wx - sgn(s) * 60, hy], rot: 0, expr: op.expr || 'determined', reachR: [wx, hy - L * 2.2 - a * 60], reachL: [wx, hy - L * 2.2 + a * 60], elbow: 1,
        pose: { lean: 0.15, tilt: -0.2, armL: [2.6, 0], armR: [2.6, 0], legL: [0.9 + 0.5 * a, -1.4], legR: [0.9 - 0.5 * a, -1.4] }, shadow: false }; }, s => ({ ...s, air: [s.air ? s.air[0] : s.x, toY] }));
  // SWING hanging from (px, py): pendulum from angle a0 to a1 (radians from straight down), hands on the pivot
  A.swing = (px, py, len, a0, a1, d, op = {}) => add(d, (lt, s) => { const k = ease.io(clamp(lt / d)), a = lerp(a0, a1, k) + (op.wobble ?? 0.08) * Math.sin(lt * 7), hx = px + Math.sin(a) * len, hy = py + Math.cos(a) * len;
      return { x: hx, y: op.groundY ?? s.y, face: a1 > a0 ? 'r' : 'l', air: [hx, hy], rot: -a * (a1 > a0 ? 1 : -1) * 0.8, reachR: [px, py], reachL: [px - 10, py], elbow: 1, expr: op.expr || 'scared', wind: Math.abs(Math.cos(a)) * 1.2,
        pose: { lean: 0, tilt: -0.2, armL: [3, 0], armR: [3, 0], legL: [0.5 + 0.3 * Math.sin(lt * 9), -0.6], legR: [0.2 - 0.3 * Math.sin(lt * 9), -0.4] }, shadow: false }; },
    s => s);
  A.squeeze = (d, op = {}) => add(d, (lt, s) => ({ ...ground(s, 'stand'), sq: [op.sx ?? 0.7, op.sy ?? 1.12], expr: op.expr || 'pain', pose: { lean: 0, tilt: 0.05 * Math.sin(lt * 30), armL: [0.05, 0], armR: [0.05, 0] }, dx: 3 * Math.sin(lt * 50) }), s => ground(s, 'stand'));
  A.teleport = (toX, toY, d = 0.5) => { A.events.push({ kind: 'teleport', t: A.cur + d / 2, x: toX, y: toY });
    return add(d, (lt, s) => { const k = lt / d, out = k < 0.5, q = out ? 1 - k * 2 : (k - 0.5) * 2; return { ...ground(out ? s : { ...s, x: toX, y: toY }, 'stand'), sq: [q * 0.4 + 0.05, 1 + (1 - q) * 1.5], expr: 'shock' }; },
      s => ground({ ...s, x: toX, y: toY }, 'stand')); };
  A.crawl = (toX, d) => add(d, (lt, s) => { const k = clamp(lt / d), x = lerp(s.x, toX, k), ph = Math.sin(k * (Math.abs(toX - s.x) / 60) * Math.PI), dir = Math.sign(toX - s.x) || 1;
      return { x, y: s.y, face: dir > 0 ? 'r' : 'l', air: [x, s.y - L * 0.95], rot: 1.35 * dir * (dir > 0 ? 1 : -1), expr: 'determined', reachR: [x + dir * (L * 1.6 + ph * 40), s.y], reachL: [x + dir * (L * 1.6 - ph * 40), s.y], elbow: 1,
        pose: { lean: 0, tilt: -1.0, armL: [1.6, 0], armR: [1.6, 0], legL: [0.0 + ph * 0.3, -1.6], legR: [0.0 - ph * 0.3, -1.6] } }; }, s => ground({ ...s, x: toX }, 'crouch'));
  A.hang = (px, py, d, op = {}) => A.swing(px, py, SL(A.h) * 2.9, 0, 0, d, { wobble: 0.04, ...op });
  // ZIP along a line (coat hanger on a washing line / cable): hands on the line, body trails, legs cycle
  A.zip = (x1, y1, x2, y2, d, op = {}) => add(d, (lt, s) => { const k = op.ease === false ? clamp(lt / d) : ease.in(clamp(lt / d)) * 0.4 + clamp(lt / d) * 0.6, px = lerp(x1, x2, k), py = lerp(y1, y2, k), dir = Math.sign(x2 - x1) || 1;
      return { x: px, y: op.groundY ?? s.y, face: dir > 0 ? 'r' : 'l', air: [px - dir * 20, py + L * 2.95], rot: -0.25 * k, reachR: [px, py], reachL: [px - dir * 14, py], elbow: 1, expr: op.expr || 'scared', wind: 0.6 + k,
        pose: { lean: -0.1, tilt: -0.3, armL: [3, 0], armR: [3, 0], legL: [0.6 + 0.6 * Math.sin(lt * 16), -0.9], legR: [0.3 - 0.6 * Math.sin(lt * 16), -0.7] }, shadow: false }; },
    s => ({ ...s, x: x2, air: [x2 - (Math.sign(x2 - x1) || 1) * 20, y2 + L * 2.95] }));
  // SKYDIVE: free fall seen by a camera falling with him (position drifts, limbs flail, spin), for falling-with-camera shots
  A.skydive = (d, op = {}) => add(d, (lt, s) => { const [vx, vy] = op.drift || [0, 0], x = s.x + vx * lt, hy = (s.air ? s.air[1] : s.y - L * 1.85) + vy * lt, ph = lt + (op.seed || 0);
      return { x, y: s.y, face: s.face, air: [x, hy], rot: (op.rot0 || 0) + (op.spin ?? 0.6) * lt + 0.25 * Math.sin(ph * 2.1), expr: op.expr || 'scared', wind: 1.6, shadow: false, gaze: op.gaze,
        pose: { lean: 0, tilt: -0.3 + 0.1 * Math.sin(ph * 5), armL: [2.3 + 0.5 * Math.sin(ph * 13), 0.6], armR: [2.4 + 0.5 * Math.cos(ph * 11), 0.5], legL: [0.5 + 0.35 * Math.sin(ph * 9), -0.6], legR: [-0.3 + 0.35 * Math.cos(ph * 10), -0.7] } }; },
    s => ({ ...s, x: s.x + (op.drift?.[0] || 0) * d, air: [s.x + (op.drift?.[0] || 0) * d, (s.air ? s.air[1] : s.y - L * 1.85) + (op.drift?.[1] || 0) * d] }));
  A.act = (d, fn, endFn) => add(d, fn, endFn);
  A.wait = d => A.idle(d);
  A.at = t => { let c = A.seq.find(q => t >= q.t0 && t < q.t0 + q.d); if (!c) c = t < (A.seq[0]?.t0 ?? 0) ? A.seq[0] : A.seq[A.seq.length - 1]; if (!c) return null;
    const lt = clamp(t - c.t0, 0, c.d); const s = c.fn(lt, c.s0); return resolve({ ...s, flip: (s.face || 'r') === 'l' }, A.h); };
  A.end = () => A.cur;
  return A;
}

// draw a list of actors depth-sorted by ground y (further = drawn first); o.style(i) can tint clones
// o.persp(y) -> height scale for floors seen in perspective; o.only(a) filters (e.g. per room / per set)
export function drawActors(c, stick, t, list, o = {}) {
  const states = list.map((a, i) => ({ a, i, s: a.at(t) })).filter(q => q.s && (q.a.born ?? -1e9) <= t && (q.a.gone ?? 1e9) > t && (!o.only || o.only(q.a)));
  states.sort((p, q) => p.s.y - q.s.y || (p.a.z || 0) - (q.a.z || 0));
  const J = [];
  for (const { a, i, s } of states) { const born = a.born ?? -1, k = clamp((t - born) / 0.18);
    J[i] = stick(c, { h: a.h * (o.persp ? o.persp(s.y) : 1), t: t + i * 0.37, ...a.style, ...s, sq: s.sq ? [s.sq[0] * (0.3 + 0.7 * ease.back(k)), s.sq[1] * (0.3 + 0.7 * ease.back(k))] : [0.3 + 0.7 * ease.back(k), 0.3 + 0.7 * ease.back(k)] }); }
  return J;
}
// the clone "pop": a ring burst + sparkles at (x, y), k 0..1
export function popBurst(c, x, y, k, col = '#ffd23f', s = 1) { if (k <= 0 || k >= 1) return; c.save(); c.translate(x, y); c.scale(s, s);
  c.globalAlpha = 1 - k; c.beginPath(); c.arc(0, 0, 40 + k * 160, 0, TAU); c.lineWidth = 16 * (1 - k); c.strokeStyle = col; c.stroke();
  for (let i = 0; i < 8; i++) { const a = i / 8 * TAU, r = 60 + k * 200; c.beginPath(); c.moveTo(Math.cos(a) * r * 0.7, Math.sin(a) * r * 0.7); c.lineTo(Math.cos(a) * r, Math.sin(a) * r); c.lineWidth = 10 * (1 - k); c.strokeStyle = '#fff'; c.stroke(); }
  c.restore(); }

// CLONE CASCADE (any "every time X, Y appears" premise): every 'takeoff' event of any actor before o.until spawns a new actor
// at that spot, earliest first, up to o.cap; behave(clone, n, rand, parent, ev) gives the newcomer its moves (it may jump
// too, which spawns more). Returns the full cast. Deterministic (seeded).
export function cloneCascade(roots, behave, o = {}) {
  const all = [...roots], rand = o.rand || (() => 0.5), until = o.until ?? 1e9, cap = o.cap ?? 40;
  for (;;) { let best = null, owner = null;
    for (const a of all) for (const ev of a.events) if (ev.kind === (o.on || 'takeoff') && !ev.done && ev.t < until && (!best || ev.t < best.t)) { best = ev; owner = a; }
    if (!best || all.length >= cap) break; best.done = true;
    const b = actor({ h: owner.h, x: best.x, y: best.y, t0: best.t, face: owner.at(best.t)?.face || 'r', style: o.style || owner.style });
    b.born = best.t; b.gen = (owner.gen || 0) + 1; b.parent = owner; b.tag = o.tag || owner.tag; behave(b, all.length, rand, owner, best); all.push(b); }
  return all;
}
