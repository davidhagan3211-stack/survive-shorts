// Character rig: viewing angles, full-body motion cycles, gesture performances, gaze and lip-sync.
// Builds on person() (character.js) without changing it: every helper returns a spec patch you spread into person().
//   person(c, 1, { ...HERO, ...view(0.5), ...perform(t, 3.2, GESTURES.doubleTake), x, y })
// Index and "when to use": engine/CAPABILITIES.md. Additions only.
import { EXPR } from './character.js';
import { clamp, lerp, ease } from './kit.js';

const TAU = Math.PI * 2;

// ------------------------------------------------------------------ viewing angles
// yaw: 0 front, 0.5 three-quarter, 1 profile, 1.5 three-quarter back, 2 back; negative = facing left.
export function view(yaw) {
  const a = Math.abs(yaw), left = yaw < 0;
  if (a >= 1.75) return { back: true, turn: 0, flip: left };
  if (a > 1) return { back: false, turn: 1, flip: left, hy: 1 };          // past profile: keep the profile read
  return { back: false, turn: a, flip: left };
}
// animated turn between two yaws over [at, at+dur] (heads lead: the turn eases out)
export const turnTo = (t, at, dur, from, to) => view(lerp(from, to, ease.out(clamp((t - at) / dur))));
// the eight-angle turnaround order used by model sheets
export const TURNAROUND = [0, 0.5, 1, 1.5, 2, -1.5, -1, -0.5];

// ------------------------------------------------------------------ gaze
// gaze vector from a person towards a point (or another person spec): feeds person({ gaze })
export function lookAt(p, target) {
  const tx = target.x ?? target[0], ty = (target.y ?? target[1]) - (target.h ? target.h * 0.62 : 0);
  const hx = p.x, hy = p.y - p.h * 0.62, dx = (tx - hx) * (p.flip ? -1 : 1), dy = ty - hy, d = Math.hypot(dx, dy) || 1;
  return [clamp(dx / d, -1, 1) * 0.8, clamp(dy / d, -1, 1) * 0.6];
}

// ------------------------------------------------------------------ motion cycles (full body, side or 3/4 view)
// each returns { pose, dx, dy } like act(); speed in cycles/s; k = amount 0..1
export function cycle(kind, t, speed = 1.6, k = 1, seed = 0) {
  const ph = (t * speed + seed * 0.37) * TAU, s = Math.sin(ph), c2 = Math.abs(Math.cos(ph));
  switch (kind) {
    case 'walk': return { pose: { lean: 0.04 * k, tilt: 0.02 * s, legL: [0.42 * s * k, -0.25 * Math.max(0, s) * k], legR: [-0.42 * s * k, -0.25 * Math.max(0, -s) * k], armL: [0.35 * s * k + 0.1, -0.2], armR: [-0.35 * s * k + 0.1, -0.2] }, dx: 0, dy: -10 * c2 * k };
    case 'run': return { pose: { lean: 0.22 * k, tilt: -0.05, legL: [0.85 * s * k, -0.9 * Math.max(0, s) * k], legR: [-0.85 * s * k, -0.9 * Math.max(0, -s) * k], armL: [0.9 * s * k + 0.2, 1.3], armR: [-0.9 * s * k + 0.2, 1.3] }, dx: 0, dy: -28 * c2 * k };
    case 'tiptoe': return { pose: { lean: 0.18, legL: [0.3 * s, -0.5], legR: [-0.3 * s, -0.5], armL: [1.4, 1.6], armR: [1.2, 1.8] }, dx: 0, dy: -14 - 6 * c2 };
    case 'march': return { pose: { lean: -0.02, legL: [0.6 * Math.max(0, s), -0.6 * Math.max(0, s)], legR: [0.6 * Math.max(0, -s), -0.6 * Math.max(0, -s)], armL: [0.5 * s + 0.1, 0], armR: [-0.5 * s + 0.1, 0] }, dx: 0, dy: -12 * c2 };
    case 'stagger': return { pose: { lean: 0.2 * Math.sin(ph * 0.5), tilt: 0.25 * Math.sin(ph * 0.7), legL: [0.35 * s, -0.3], legR: [-0.3 * s, -0.2], armL: [1.4 + 0.5 * s, 0.4], armR: [1.2 - 0.5 * s, 0.5] }, dx: 18 * Math.sin(ph * 0.5), dy: -8 * c2 };
    case 'pace': return { pose: { lean: 0.06, tilt: 0.08, legL: [0.3 * s, -0.2], legR: [-0.3 * s, -0.2], armL: [0.9, -1.8], armR: [0.9, -1.8] }, dx: 0, dy: -6 * c2 };
    case 'breathe': return { pose: { tilt: 0.015 * s, armL: [0.2 + 0.02 * s, -0.15], armR: [0.2 + 0.02 * s, -0.15] }, dx: 0, dy: -3 * s };
    default: return { pose: {}, dx: 0, dy: 0 };
  }
}
// static body poses the arm-only act() set cannot do (legs, ground contact)
export const BODY = {
  sit:    { pose: { legL: [1.45, -1.5], legR: [1.35, -1.45], armL: [0.6, -1.2], armR: [0.5, -1.0] }, dx: 0, dy: 95 },
  kneel:  { pose: { lean: 0.05, legL: [1.5, -1.6], legR: [0.1, -0.1], armL: [0.9, 1.2], armR: [0.9, 1.2] }, dx: 0, dy: 60 },
  crouch: { pose: { lean: 0.25, legL: [1.0, -1.9], legR: [0.7, -1.9], armL: [1.0, 1.0], armR: [0.8, 1.1] }, dx: 0, dy: 70 },
  bow:    { pose: { lean: 0.75, tilt: 0.2, armL: [0.1, 0], armR: [0.9, 1.4] }, dx: 0, dy: 10 },
  lunge:  { pose: { lean: 0.3, legL: [0.9, -0.2], legR: [-0.7, 0.2], armR: [1.6, 0], armL: [0.6, -0.8] }, dx: 0, dy: 30 },
  lie:    { pose: { lean: Math.PI / 2, legL: [0.05, 0], legR: [-0.05, 0], armL: [0.2, 0], armR: [0.2, 0] }, dx: 0, dy: -30 },
  sprawl: { pose: { lean: -Math.PI / 2, legL: [0.6, 0.4], legR: [-0.5, -0.3], armL: [2.4, 0.3], armR: [2.0, -0.3] }, dx: 0, dy: -40 },
};

// ------------------------------------------------------------------ performances (acting beats with timing)
// a performance = [[seconds, poseSpec, expr?], ...]; poseSpec is a BODY key, an act()-style object, or a function t->obj.
// perform(t, at, perf) blends between keys (ease in/out), so a beat reads as anticipation -> action -> settle.
const asObj = (q, t) => typeof q === 'function' ? q(t) : (typeof q === 'string' ? (BODY[q] || { pose: P_ARM[q] || {}, dx: 0, dy: 0 }) : q);
const blendPose = (a, b, k) => { const out = {}; for (const key of new Set([...Object.keys(a), ...Object.keys(b)])) {
  const x = a[key] ?? (Array.isArray(b[key]) ? [0.2, -0.15] : 0), y = b[key] ?? (Array.isArray(x) ? [0.2, -0.15] : 0);
  out[key] = Array.isArray(x) ? [lerp(x[0], y[0], k), lerp(x[1], y[1], k)] : lerp(x, y, k); } return out; };
const P_ARM = { // arm shapes used inside performances (angles as in direction.js act())
  rest: { armL: [0.2, -0.15], armR: [0.2, -0.15] }, handsHips: { armL: [0.7, -2.2], armR: [0.7, -2.2] }, armsCrossed: { armL: [1.2, 2.2], armR: [1.2, 2.2] },
  reach: { armR: [1.7, 0], armL: [1.2, 0.2], lean: 0.15 }, grab: { armL: [1.5, 0.9], armR: [1.5, 0.9], lean: 0.1 }, wave: { armR: [2.7, 0.6] },
  headScratch: { armR: [2.5, 2.4], tilt: 0.12 }, chinRub: { armR: [1.9, 2.0], tilt: 0.05 }, fist: { armR: [2.2, 1.9], armL: [0.5, -0.6] },
  stop: { armR: [1.6, -0.6], lean: -0.1 }, peek: { armL: [1.6, 1.8], armR: [1.4, 1.7], lean: 0.3, tilt: 0.25 }, stretch: { armL: [2.9, 0.1], armR: [2.9, 0.1], tilt: -0.1 },
};
export function perform(t, at, perf) {
  let tt = t - at, i = 0; if (tt <= 0) { const o = asObj(perf[0][1], 0); return { ...out(o), expr: perf[0][2] }; }
  while (i < perf.length - 1 && tt > perf[i][0]) { tt -= perf[i][0]; i++; }
  const A = asObj(perf[i][1], tt), B = i + 1 < perf.length ? asObj(perf[i + 1][1], tt) : A;
  const hold = 0.55, k = i + 1 < perf.length ? ease.io(clamp((tt / perf[i][0] - hold) / (1 - hold))) : 0;
  const pose = blendPose(A.pose || A, B.pose || B, k);
  return { pose, dx: lerp(A.dx || 0, B.dx || 0, k), dy: lerp(A.dy || 0, B.dy || 0, k), expr: (k > 0.5 && perf[i + 1] ? perf[i + 1][2] : perf[i][2]) || undefined };
  function out(o) { return { pose: o.pose || o, dx: o.dx || 0, dy: o.dy || 0 }; }
}
// ready-made beats (vary them: change durations, mix in your own keys)
export const GESTURES = {
  take:       [[0.25, 'rest', 'neutral'], [0.12, { pose: { armL: [0.5, 0.8], armR: [0.5, 0.8], lean: 0.08 }, dy: 18 }, 'neutral'], [0.6, { pose: { armL: [2.4, 0.4], armR: [2.4, 0.4], lean: -0.2, tilt: -0.15 }, dy: -40 }, 'gasp'], [0.4, 'rest', 'shocked']],
  doubleTake: [[0.5, { pose: { tilt: 0.05 } }, 'neutral'], [0.25, { pose: { tilt: -0.25 } }, 'neutral'], [0.25, { pose: { tilt: 0.1 } }, 'neutral'], [0.7, { pose: { armL: [2.2, 0.5], armR: [2.2, 0.5], lean: -0.22, tilt: -0.2 }, dy: -50 }, 'gasp'], [0.4, 'rest', 'shocked']],
  slowBurn:   [[0.8, 'rest', 'neutral'], [0.9, 'armsCrossed', 'deadpan'], [0.9, 'fist', 'furious'], [0.6, { pose: { armL: [2.6, 0.6], armR: [2.6, 0.6], lean: 0.1 }, dy: -20 }, 'rage']],
  eureka:     [[0.5, 'chinRub', 'calm'], [0.15, { pose: { armR: [1.9, 2.0] }, dy: 20 }, 'calm'], [0.6, { pose: { armR: [3.0, 0.05], armL: [0.6, -0.5], lean: -0.1 }, dy: -70 }, 'laughing'], [0.4, 'handsHips', 'proud']],
  faint:      [[0.4, 'rest', 'shocked'], [0.35, { pose: { tilt: -0.4, lean: -0.15, armL: [1.0, 0], armR: [1.0, 0] } }, 'panic'], [0.6, 'sprawl', 'deadpan']],
  triumph:    [[0.2, { pose: { armL: [0.6, 1.2], armR: [0.6, 1.2] }, dy: 25 }, 'scheming'], [0.6, { pose: { armL: [2.9, 0.1], armR: [2.9, 0.1], lean: -0.08 }, dy: -90 }, 'laughing'], [0.5, 'handsHips', 'proud']],
  sneakPeek:  [[0.6, 'crouch', 'scheming'], [0.6, { ...BODY.crouch, pose: { ...BODY.crouch.pose, ...P_ARM.peek } }, 'scheming'], [0.4, 'crouch', 'gasp']],
  stomp:      [[0.2, { pose: { legL: [0.9, -1.2], armL: [1.2, 1.5], armR: [1.2, 1.5] }, dy: -30 }, 'furious'], [0.15, { pose: { legL: [0.1, 0], armL: [0.6, -0.5], armR: [0.6, -0.5] }, dy: 6 }, 'rage'], [0.4, 'fist', 'rage']],
  bowDeep:    [[0.3, 'rest', 'calm'], [0.8, 'bow', 'calm'], [0.4, 'rest', 'smug']],
  shrugOff:   [[0.3, 'rest', 'deadpan'], [0.5, { pose: { armL: [0.9, -1.6], armR: [0.9, -1.6], tilt: 0.12 }, dy: -8 }, 'deadpan'], [0.4, 'rest', 'smug']],
  pratfall:   [[0.15, { pose: { lean: -0.3, legL: [1.2, 0], armL: [2.4, 0.3], armR: [2.2, 0.3] }, dy: -40 }, 'gasp'], [0.25, { pose: { lean: -1.2, legL: [1.4, 0], legR: [1.0, 0], armL: [2.8, 0], armR: [2.6, 0] }, dy: -80 }, 'panic'], [0.6, 'sprawl', 'deadpan']],
};

// ------------------------------------------------------------------ lip-sync from the narration words
// The narrator is off-screen, but a character can "say" a quoted line: words = the episode's word list, [a, b] = the
// line's time range. Returns an expression name with the mouth open on syllable peaks (~7 Hz), closed between words.
export function speak(expr, t, words, a, b) {
  if (t < a || t > b) return expr;
  const w = words.find(x => t >= x.s && t <= (x.e ?? x.s + 0.3)); if (!w) return expr;
  const open = Math.sin((t - w.s) * 7 * TAU) > -0.2, key = (expr || 'neutral') + '~talk';
  if (!EXPR[key]) EXPR[key] = { ...(EXPR[expr] || EXPR.neutral), mouth: 'O' };
  return open ? key : expr;
}
