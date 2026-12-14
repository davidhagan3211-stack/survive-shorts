// STICKSCRIPT (Stickman Division, 2026-12-13; Stage 2 2026-12-14): a concise choreography language -> a finished episode,
// with no new code. Claude writes a small JSON story (cast, moves, props, shots, fx, sound: channel2/stickman/LIBRARY.md);
// this file compiles it deterministically onto the reusable library (stickmove.js + stickplus.js actors, stickkit.js
// sets, direction.js camera) and runs the AUTO-DIRECTOR: emotes from each character's reaction set after falls and bonks,
// impact frames, music hits on big falls, camera kicks on hard landings, a carry pose for held items and carried actors,
// portal rings, break-apart props. The writer's own fx/sound always win; "auto": false turns the pass off.
// Pure at compile time (no DOM): channel2/stickman/check.mjs runs compile() under node to validate a story.
import { clamp, lerp, ease } from './kit.js';
import { camAt, camMove, handheld, kick, emote, impactRings, debris, slowmo } from './direction.js';
import { impactFrame, focusLines } from './motion.js';
import { stick } from './stick.js';
import { actor, popBurst, follow, LOOK } from './stickmove.js';
import { CAST, extend, ride, joints, camProxy, drawCast, gaitFor } from './stickplus.js';
import { KIT_KINDS, kit, kitPost, GRAY_KINDS, SOLIDS, drawSolid, particles, portalRing } from './stickkit.js';
import { PALETTES, skyGrad, sun, clouds, skyline, haze, rimGlow, room, roof, trampoline, balloon, contactShadow } from './stickset.js';

export const FY = 1600, H0 = 480;
// the move whitelist: name -> [min args, max args] (an options object may follow as the last arg)
export const MOVES = { walk: [2, 3], run: [2, 3], sprint: [2, 3], sneak: [2, 3], shuffle: [2, 3], idle: [1, 2], pose: [2, 3], face: [1, 1],
  react: [2, 3], jump: [2, 3], leap: [2, 3], vault: [3, 4], wallKick: [3, 4], ledge: [2, 3], hop: [0, 2], fall: [2, 3], tumble: [3, 4],
  slide: [2, 3], slip: [0, 1], bonk: [0, 1], trip: [1, 2], getUp: [0, 1], climb: [2, 3], swing: [6, 7], hang: [3, 4], zip: [5, 6],
  squeeze: [1, 2], teleport: [2, 3], crawl: [2, 2], skydive: [1, 2], wait: [1, 1], until: [1, 1], mark: [1, 1],
  pickUp: [0, 1], lift: [0, 2], throw: [0, 1], push: [0, 1], highFive: [0, 1], signature: [0, 1], gravity: [1, 2], portal: [2, 3],
  grow: [1, 2], stretch: [0, 1], ride: [2, 2] };
const GAIT_MOVES = new Set(['walk', 'run', 'sprint', 'sneak', 'shuffle']);
export const SFX_OF = { takeoff: ['whoosh', 0.45], land: ['thump', 0.6], bonk: ['clonk', 0.9], trip: ['skid', 0.7], skid: ['skid', 0.7], thud: ['thump', 0.9], plant: ['thump', 0.5],
  grab: ['clink', 0.5], teleport: ['pop', 0.8], faceplant: ['stamp', 0.8], pick: ['pop', 0.5], lift: ['whoosh', 0.4], throw: ['whoosh', 0.8], push: ['thump', 0.7], clap: ['stamp', 0.7],
  portalIn: ['rewind', 0.6], portalOut: ['pop', 0.9], grow: ['harp', 0.7], boing: ['boing', 0.9] };
const BIG = new Set(['faceplant', 'thud', 'bonk']);             // falls the auto-director punctuates

export function compile(S) {
  const L = {}, errs = [], H = S.h || H0, carries = [];
  const time = v => { if (typeof v === 'number') return v; const m = String(v).match(/^([\w.]+)\s*([+-]\s*[\d.]+)?$/);
    if (!m || !(m[1] in L)) { errs.push('unknown time label: ' + v); return 0; } return L[m[1]] + (m[2] ? +m[2].replace(/\s/g, '') : 0); };
  const cast = {};
  for (const c of S.cast || []) {
    const look = c.look || 'hero', pre = CAST[look] || CAST.pip;
    if (!CAST[look]) errs.push(`${c.id}: unknown look ${look} (use ${Object.keys(CAST).join(', ')})`);
    const a = extend(actor({ h: c.h || Math.round(H * pre.h), x: c.x ?? 300, y: c.y ?? FY, face: c.face || 'r', t0: c.t0 != null ? time(c.t0) : 0, style: { ...pre.style, ...(c.style || {}) } }));
    if (c.born != null) a.born = time(c.born); if (c.gone != null) a.gone = time(c.gone); a.id = c.id; a.look = look; a.pre = pre; a.sig = pre.sig; a.log = []; cast[c.id] = a;
    for (const step of (S.moves || {})[c.id] || []) {
      const [name, ...args] = step, lim = MOVES[name];
      if (!lim) { errs.push(`${c.id}: unknown move ${name}`); continue; }
      const hasOp = args.length && typeof args[args.length - 1] === 'object' && !Array.isArray(args[args.length - 1]), n = args.length - (hasOp ? 1 : 0);
      if (n < lim[0] || n > lim[1]) { errs.push(`${c.id}: ${name} takes ${lim[0]}-${lim[1]} args, got ${n}`); continue; }
      if (name === 'mark') { L[args[0]] = a.cur; continue; }
      if (name === 'until') { const t = time(args[0]); if (t > a.cur + 0.01) a.idle(t - a.cur); continue; }
      if (name === 'ride') { const car = cast[args[0]]; if (!car) { errs.push(`${c.id}: ride needs a carrier listed earlier in cast (${args[0]})`); continue; }
        carries.push({ who: args[0], t0: a.cur, t1: a.cur + args[1], mode: 'overhead' }); a.log.push(['ride', a.cur, a.cur + args[1]]); ride(a, car, args[1]); continue; }
      const tm = a.cur; try {
        if (GAIT_MOVES.has(name)) a[name](args[0], args[1], gaitFor(look, name, hasOp ? args[2] : {}));
        else a[name](...args);
        if (name === 'leap' && hasOp && args[args.length - 1].land === 'faceplant') { const e = [...a.events].reverse().find(q => q.kind === 'land'); if (e) a.events.push({ kind: 'faceplant', t: e.t + 0.05, x: e.x, y: e.y }); }
      } catch (e) { errs.push(`${c.id}: ${name} failed: ${e.message}`); }
      a.log.push([name, tm, a.cur]);
    }
    a.events.sort((p, q) => p.t - q.t);
    const k = {}; for (const e of a.events) { k[e.kind] = (k[e.kind] || 0) + 1; L[`${c.id}.${e.kind}${k[e.kind]}`] = e.t; }
    L[c.id + '.end'] = a.cur;
  }
  const actors = Object.values(cast), end = S.end != null ? time(S.end) : Math.max(...actors.map(a => a.cur));
  L.end = end;
  // held items -> carry intervals (arm up, item at hand height)
  for (const p of S.props || []) if (p.type === 'item') for (const [kind, who, from, to] of p.do || []) if (kind === 'hold' && cast[who]) carries.push({ who, t0: time(from), t1: to != null ? time(to) : 1e9, mode: p.carry || 'front' });
  for (const a of actors) { const mine = carries.filter(q => q.who === a.id); if (!mine.length) continue; const base = a.at;
    a.at = t => { const s = base(t); const q = mine.find(q => t >= q.t0 && t < q.t1); if (!s || !q || Math.abs(s.rot || 0) > 0.35) return s;
      const sc = s.scale || 1, h = a.h * sc, f = s.face === 'l' ? -1 : 1, J = stick(null, { ...a.style, ...s, h, t, dryRun: true }), [sx, sy] = J.sh;
      return q.mode === 'overhead' ? { ...s, reachR: [sx + f * 0.06 * h, sy - 0.34 * h], reachL: [sx - f * 0.02 * h, sy - 0.33 * h] } : { ...s, reachR: [sx + f * 0.27 * h, sy + 0.04 * h] }; }; }
  const P = { S, L, time, cast, actors, end, errs, H, carries };
  P.auto = S.auto === false ? { fx: [], kicks: [], impacts: [], music: [], sfx: [], rings: [] } : director(P);
  return P;
}

// ------------------------------------------------------------------ the auto-director (deterministic)
function director(P) {
  const { S, actors, time, end } = P, A = { fx: [], kicks: [], impacts: [], music: [], sfx: [], rings: [] };
  const userFx = (S.fx || []).map(f => [f[0], P.time(f[1]), f[2]]);
  const busy = (who, t, w = 1.4) => userFx.some(([k, ft, fw]) => fw === who && ft >= t - 0.3 && ft <= t + w);
  const big = [];
  for (const a of actors) for (const e of a.events) { if (e.t >= end) continue;
    const react = a.pre.react || {}, late = a.pre.late || 0;
    if (e.kind === 'bonk') { if (react.bonk && !busy(a.id, e.t)) A.fx.push(['stars', e.t + 0.08, a.id, null, 1.1]); big.push([e.t, 2, a]); }
    if (e.kind === 'faceplant' || e.kind === 'thud') { if (react.fall && !busy(a.id, e.t, 2)) A.fx.push(['emote', e.t + 0.45 + late, a.id, react.fall, 0.9]); A.fx.push(['dust', e.t, a.id]); big.push([e.t, 3, a]); }
    if (e.kind === 'land' && (e.v || 0) > 1700) { A.kicks.push([e.t, 18 + clamp((e.v - 1700) / 60, 0, 22)]); A.fx.push(['dust', e.t, a.id]); if ((e.v || 0) >= 2200) big.push([e.t, 1, a]); }
    if (e.kind === 'portalIn' || e.kind === 'portalOut') A.rings.push([e.t, e.x, e.y, e.kind === 'portalIn' ? '#7df9ff' : '#ff5ac8']);
    if (e.kind === 'grow') A.fx.push(['sparks', e.t, a.id]);
    if (e.kind === 'clap') A.fx.push(['sparks', e.t, [e.x, e.y - a.h * 1.05]]);
  }
  for (const p of S.props || []) if (p.breakAt != null) { const t = time(p.breakAt); A.kicks.push([t, 34]); A.sfx.push([t, 'bang', 1]); big.push([t, 3, null]); }
  for (const [t] of big) if (!A.kicks.some(([k]) => Math.abs(k - t) < 0.1)) A.kicks.push([t, 22]);
  // impact frames: the biggest moments, at most 3 in the film including the writer's own
  const own = (S.shots || []).filter(s => s.impact != null).length;
  big.sort((p, q) => q[1] - p[1] || p[0] - q[0]); for (const [t] of big) { if (A.impacts.length + own >= 3 || GRAY_KINDS.includes(S.world?.kind)) break;   /* approved simple style: no impact frames */ if (A.impacts.every(x => Math.abs(x - t) > 2)) A.impacts.push(t); }
  // music hit on the big falls (at most one per 4 s), then the previous mood resumes
  const cues = (S.sound?.music || [[0, 'playful']]).map(([t, m]) => [time(t), m]).sort((p, q) => p[0] - q[0]), moodAt = t => (cues.filter(c => c[0] <= t).pop() || [0, 'playful'])[1];
  let lastHit = -9; for (const [t, w] of [...big].sort((p, q) => p[0] - q[0])) { if (w < 2 || t - lastHit < 4 || t > end - 0.5 || cues.some(c => Math.abs(c[0] - t) < 0.6)) continue;
    const m = moodAt(t); if (m === 'stop') continue; A.music.push([t, 'hit'], [Math.min(end, t + 1.3), m]); lastHit = t; }
  return A;
}

// ------------------------------------------------------------------ drawing
const ITEMS = {
  candle: (c, s) => { c.fillStyle = '#efe6cf'; c.fillRect(-14 * s, -10 * s, 28 * s, 70 * s); c.lineWidth = 5; c.strokeStyle = '#161616'; c.strokeRect(-14 * s, -10 * s, 28 * s, 70 * s);
    c.fillStyle = '#ffb347'; c.beginPath(); c.moveTo(0, -62 * s); c.quadraticCurveTo(14 * s, -36 * s, 0, -14 * s); c.quadraticCurveTo(-14 * s, -36 * s, 0, -62 * s); c.fill(); c.fillStyle = '#fff3c2'; c.beginPath(); c.ellipse(0, -28 * s, 5 * s, 10 * s, 0, 0, 6.283); c.fill(); },
  map: (c, s) => { c.fillStyle = '#efe3c4'; c.fillRect(-60 * s, -44 * s, 120 * s, 88 * s); c.lineWidth = 5; c.strokeStyle = '#161616'; c.strokeRect(-60 * s, -44 * s, 120 * s, 88 * s);
    c.strokeStyle = '#b55b3a'; c.setLineDash([9, 7]); c.beginPath(); c.moveTo(-40 * s, 24 * s); c.quadraticCurveTo(0, -36 * s, 38 * s, 8 * s); c.stroke(); c.setLineDash([]); c.fillStyle = '#d3483a'; c.font = `bold ${30 * s}px sans-serif`; c.fillText('x', 30 * s, 18 * s); },
  letter: (c, s) => { c.fillStyle = '#ffffff'; c.fillRect(-50 * s, -32 * s, 100 * s, 64 * s); c.lineWidth = 5; c.strokeStyle = '#161616'; c.strokeRect(-50 * s, -32 * s, 100 * s, 64 * s);
    c.beginPath(); c.moveTo(-50 * s, -32 * s); c.lineTo(0, 6 * s); c.lineTo(50 * s, -32 * s); c.stroke(); c.fillStyle = '#d3483a'; c.beginPath(); c.arc(0, 6 * s, 9 * s, 0, 6.283); c.fill(); },
  gift: (c, s) => { c.fillStyle = '#d63a3a'; c.fillRect(-36 * s, -36 * s, 72 * s, 72 * s); c.lineWidth = 5; c.strokeStyle = '#161616'; c.strokeRect(-36 * s, -36 * s, 72 * s, 72 * s);
    c.fillStyle = '#ffd166'; c.fillRect(-6 * s, -36 * s, 12 * s, 72 * s); c.fillRect(-36 * s, -6 * s, 72 * s, 12 * s); },
  cookie: (c, s) => { c.beginPath(); c.arc(0, 0, 34 * s, 0, 6.283); c.fillStyle = '#d49a5a'; c.fill(); c.lineWidth = 6; c.strokeStyle = '#8a5a2b'; c.stroke(); c.fillStyle = '#4a2c17'; for (const [x, y] of [[-12, -8], [10, -14], [4, 10], [-14, 12], [16, 6]]) { c.beginPath(); c.arc(x * s, y * s, 5 * s, 0, 6.283); c.fill(); } },
  jar: (c, s) => { c.fillStyle = 'rgba(220,240,255,0.75)'; c.fillRect(-40 * s, -70 * s, 80 * s, 100 * s); c.fillStyle = '#ef476f'; c.fillRect(-46 * s, -84 * s, 92 * s, 18 * s); c.strokeStyle = '#1b1d2a'; c.lineWidth = 5; c.strokeRect(-40 * s, -70 * s, 80 * s, 100 * s); },
  trophy: (c, s) => { c.fillStyle = '#ffd166'; c.beginPath(); c.moveTo(-36 * s, -60 * s); c.lineTo(36 * s, -60 * s); c.quadraticCurveTo(30 * s, 0, 0, 6 * s); c.quadraticCurveTo(-30 * s, 0, -36 * s, -60 * s); c.fill(); c.fillRect(-8 * s, 0, 16 * s, 26 * s); c.fillRect(-26 * s, 26 * s, 52 * s, 12 * s); },
  star: (c, s) => { c.beginPath(); for (let i = 0; i < 10; i++) { const r = (i % 2 ? 18 : 42) * s, a = i * Math.PI / 5 - Math.PI / 2; c.lineTo(Math.cos(a) * r, Math.sin(a) * r); } c.fillStyle = '#ffd23f'; c.fill(); },
  ball: (c, s) => { c.beginPath(); c.arc(0, 0, 36 * s, 0, 6.283); c.fillStyle = '#ef476f'; c.fill(); c.fillStyle = 'rgba(255,255,255,0.5)'; c.beginPath(); c.arc(-10 * s, -12 * s, 10 * s, 0, 6.283); c.fill(); },
  donut: (c, s) => { c.beginPath(); c.arc(0, 0, 38 * s, 0, 6.283); c.fillStyle = '#ff8fab'; c.fill(); c.beginPath(); c.arc(0, 0, 13 * s, 0, 6.283); c.fillStyle = '#fff6e8'; c.fill(); },
  gem: (c, s) => { c.beginPath(); c.moveTo(-34 * s, -12 * s); c.lineTo(-18 * s, -34 * s); c.lineTo(18 * s, -34 * s); c.lineTo(34 * s, -12 * s); c.lineTo(0, 38 * s); c.closePath(); c.fillStyle = '#5ce1e6'; c.fill(); c.lineWidth = 5; c.strokeStyle = '#1b1d2a'; c.stroke(); c.fillStyle = 'rgba(255,255,255,0.6)'; c.fillRect(-14 * s, -28 * s, 10 * s, 18 * s); },
  potion: (c, s) => { c.beginPath(); c.arc(0, 8 * s, 32 * s, 0, 6.283); c.fillStyle = '#b06bff'; c.fill(); c.lineWidth = 5; c.strokeStyle = '#1b1d2a'; c.stroke(); c.fillStyle = '#e9e4ff'; c.fillRect(-10 * s, -44 * s, 20 * s, 26 * s); c.strokeRect(-10 * s, -44 * s, 20 * s, 26 * s); c.fillStyle = '#c98b4f'; c.fillRect(-12 * s, -54 * s, 24 * s, 12 * s); },
  key: (c, s) => { c.lineWidth = 12 * s; c.strokeStyle = '#ffd166'; c.beginPath(); c.arc(-22 * s, 0, 18 * s, 0, 6.283); c.stroke(); c.beginPath(); c.moveTo(-4 * s, 0); c.lineTo(40 * s, 0); c.moveTo(28 * s, 0); c.lineTo(28 * s, 14 * s); c.moveTo(40 * s, 0); c.lineTo(40 * s, 16 * s); c.stroke(); },
  crown: (c, s) => { c.beginPath(); c.moveTo(-40 * s, 22 * s); c.lineTo(-40 * s, -20 * s); c.lineTo(-20 * s, 0); c.lineTo(0, -32 * s); c.lineTo(20 * s, 0); c.lineTo(40 * s, -20 * s); c.lineTo(40 * s, 22 * s); c.closePath(); c.fillStyle = '#ffd166'; c.fill(); c.lineWidth = 5; c.strokeStyle = '#1b1d2a'; c.stroke(); c.beginPath(); c.arc(0, 8 * s, 8 * s, 0, 6.283); c.fillStyle = '#ef476f'; c.fill(); },
  remote: (c, s) => { c.fillStyle = '#2c2f45'; c.fillRect(-16 * s, -42 * s, 32 * s, 84 * s); c.fillStyle = '#ef476f'; c.beginPath(); c.arc(0, -24 * s, 9 * s, 0, 6.283); c.fill(); c.fillStyle = '#7df9ff'; for (let i = 0; i < 4; i++) c.fillRect((i % 2 ? 2 : -12) * s, (-4 + Math.floor(i / 2) * 16) * s, 10 * s, 10 * s); },
};
export const ITEM_KINDS = Object.keys(ITEMS);
// where an item is at t: rests at (x, y); 'hold' = in an actor's hand; 'toss' = an arc to (x, y) in d s; 'drop' = falls to y
function itemAt(P, it, t) {
  let x = it.x, y = it.y, rot = 0;
  for (const [kind, ...a] of it.do || []) {
    if (kind === 'hold') { const [who, from, to] = a, t0 = P.time(from), t1 = to != null ? P.time(to) : 1e9; if (t < t0) break;
      const act = P.cast[who], tt = Math.min(t, t1), j = joints(act, tt); [x, y] = j.handR; if (t < t1) break; }
    else if (kind === 'hide') { if (t >= P.time(a[0])) return null; }
    else if (kind === 'toss' || kind === 'drop') { const t0 = P.time(a[0]); if (t < t0) break; const d = a[3] ?? (kind === 'drop' ? 0.5 : 0.6), k = clamp((t - t0) / d);
      const tx = kind === 'drop' ? x : a[1], ty = kind === 'drop' ? a[1] : a[2], h = kind === 'toss' ? (a[4] ?? 260) : 0;
      if (k < 1) { const ox = x, oy = y; x = lerp(ox, tx, k); y = kind === 'drop' ? lerp(oy, ty, k * k) : lerp(oy, ty, k) - h * Math.sin(k * Math.PI); rot = k * 6; break; } x = tx; y = ty; }
  }
  return [x, y, rot];
}
function drawProp(c, P, p, t) {
  const pal = P.pal;
  if (SOLIDS.includes(p.type)) drawSolid(c, p, t, p.breakAt != null ? P.time(p.breakAt) : null);
  else if (p.type === 'platform' || p.type === 'shelf') { c.fillStyle = p.col || pal.trim; c.fillRect(p.x - p.w / 2, p.y, p.w, 24); c.fillStyle = 'rgba(0,0,0,0.2)'; c.fillRect(p.x - p.w / 2, p.y + 18, p.w, 6);
    c.lineWidth = 5; c.strokeStyle = '#1b1d2a'; c.strokeRect(p.x - p.w / 2, p.y, p.w, 24);
    if (p.type === 'shelf') { c.fillStyle = '#1b1d2a'; for (const s of [-0.35, 0.35]) { c.beginPath(); c.moveTo(p.x + s * p.w, p.y + 24); c.lineTo(p.x + s * p.w, p.y + 80); c.lineTo(p.x + s * p.w + (s > 0 ? -50 : 50), p.y + 24); c.fill(); } } }
  else if (p.type === 'ceiling') { const x0 = p.x0 ?? -1500, x1 = p.x1 ?? (P.S.world?.w || 1080) + 1500; c.fillStyle = p.col || '#3d2a5c'; c.fillRect(x0, p.y - 900, x1 - x0, 900); c.fillStyle = 'rgba(255,255,255,0.25)'; c.fillRect(x0, p.y - 18, x1 - x0, 18);
    c.fillStyle = '#1b1d2a'; c.fillRect(x0, p.y - 4, x1 - x0, 8); }
  else if (p.type === 'trampoline') { let sink = 0; for (const a of P.actors) for (const e of a.events) if (e.kind === 'land' && Math.abs(e.x - p.x) < p.w / 2 && t >= e.t) sink = Math.max(sink, 60 * Math.exp(-(t - e.t) * 6) * Math.cos((t - e.t) * 18));
    trampoline(c, p.x, (p.y ?? FY) - 150, p.w, sink); }
  else if (p.type === 'roof') { roof(c, p.x0, p.x1, p.y, { P: pal, depth: p.depth ?? 2400 }); }
  else if (p.type === 'portal') { const t0 = p.from != null ? P.time(p.from) : -1, t1 = p.to != null ? P.time(p.to) : 1e9; if (t >= t0 && t < t1) portalRing(c, p.x, p.y, clamp(0.25 + 0.5 * clamp((t - t0) / 0.5) + (t > t1 - 0.4 ? 0.5 * (1 - (t1 - t) / 0.4) : 0), 0.01, 0.99), t, p.col || '#7df9ff', p.r || 170); }
  else if (p.type === 'balloon') { const hand = p.who ? joints(P.cast[p.who], t).handR : [p.x, p.y]; balloon(c, hand[0] + Math.sin(t * 1.7) * 6, hand[1] - 180, hand[0], hand[1], t, p.col); }
  else if (p.type === 'item') { const at = itemAt(P, p, t); if (!at) return; const [x, y, rot] = at; c.save(); c.translate(x, y); c.rotate(rot); (ITEMS[p.kind] || ITEMS.star)(c, p.size || 1); c.restore();
    if (p.glow) rimGlow(c, x, y, 160, '255,220,150', 0.4 + 0.12 * Math.sin(t * 5)); }
}
function world(c, P, t) {
  const S = P.S, pal = P.pal, W = S.world?.w || 1080, kind = S.world?.kind || 'room';
  if (KIT_KINDS.includes(kind)) kit(c, kind, W, t, S.world);
  else if (kind === 'room') {
    room(c, { P: pal, back: [W * 0.18, 520, W * 0.82, FY - 240], front: [-500, 40, W + 500, 2900], win: S.world?.window === false ? null : [W * 0.55, 700, W * 0.72, 980],
      view: (c, r) => { skyGrad(c, r[0], r[1], r[2] - r[0], r[3] - r[1], pal.sky.slice(1)); skyline(c, r[0] - 40, r[2] + 40, r[3] + 20, t, { col: pal.city[1], scale: 0.4, seed: 4 }); },
      lamp: [W * 0.3, 860], rug: [W * 0.5, FY + 80, 420], picture: [W * 0.36, 860], t });
  } else {
    skyGrad(c, -2000, -1500, W + 4000, FY + 1500, pal.sky); sun(c, W * 0.7, 500, 60, pal.sun); clouds(c, -800, W + 800, 300, t, { col: pal.cloud });
    skyline(c, -1000, W + 1000, FY + 200, t, { col: pal.city[0], scale: 0.8, seed: 2 }); haze(c, -2000, FY - 500, W + 4000, 700);
  }
  const gray = GRAY_KINDS.includes(kind); if (gray) c.filter = 'grayscale(1)';             // furniture in grayscale: colour stays on the cast + key items
  for (const p of S.props || []) if (p.type !== 'item' && p.type !== 'balloon') drawProp(c, P, p, t);
  if (gray) c.filter = 'none';
  for (const [t0, x, y, col] of P.auto.rings) portalRing(c, x, y, (t - t0 + 0.45) / 1.05, t, col);
  for (const a of P.actors) { const s = a.at(t); if (s && !s.inv && (a.born ?? -1e9) <= t && (a.gone ?? 1e9) > t && !(a.hidden || []).some(([x, y]) => t >= x && t < y)) contactShadow(c, s.x, s.y + 4, a.h * (s.scale || 1) * 0.2, s.air ? 0.12 : 0.25); }
  const J = drawCast(c, t, P.actors);
  for (const p of S.props || []) if (p.type === 'item' || p.type === 'balloon') drawProp(c, P, p, t);
  for (const a of P.actors) if (a.born != null) { const k = clamp((t - a.born) / 0.3), s = a.at(a.born); if (k > 0 && k < 1) popBurst(c, s.x, s.y - a.h * 0.5, k); }
  for (const f of [...P.auto.fx, ...(S.fx || [])]) fx(c, P, f, t);
  if (gray) kitPost(c, kind, W, t, S.world);                                               // emotional lighting over everything
  return J;
}
function headOf(P, who, t) { const a = P.cast[who]; if (!a) return [540, 900]; const j = joints(a, t); return [j.head.x, j.head.y - (a.at(t).inv ? -2 * j.head.r : 0)]; }
function fx(c, P, [kind, at, who, what, dur], t) {
  const t0 = P.time(at), lt = t - t0; if (lt < 0 || lt > (dur ?? 1.2) + 0.3) return;
  const pt = Array.isArray(who), [hx, hy] = pt ? who : headOf(P, who, t), a = P.cast[who], foot = pt ? hy : a ? a.at(t0).y : hy;
  if (kind === 'emote') emote(c, hx + 80, hy - 110, what || '!', clamp(lt / 0.15) * (lt < (dur ?? 1.0) ? 1 : 0));
  else if (kind === 'rings') impactRings(c, hx, pt ? hy : foot - 10, lt / 0.6, '#fff');
  else if (kind === 'dust') debris(c, hx, foot, lt / 0.8, { cols: ['#e9d8b8', '#cdb48c', '#fff'] });
  else if (kind === 'stars') { const k = clamp(lt / (dur ?? 1.1)); if (k >= 1) return; for (let i = 0; i < 4; i++) { const ang = lt * 7 + i * Math.PI / 2, x = hx + Math.cos(ang) * 90, y = hy - 70 + Math.sin(ang) * 26;
      c.save(); c.translate(x, y); c.rotate(lt * 4); c.globalAlpha = 1 - k * k; c.beginPath(); for (let j = 0; j < 10; j++) { const r = j % 2 ? 9 : 22, q = j * Math.PI / 5; c.lineTo(Math.cos(q) * r, Math.sin(q) * r); } c.fillStyle = '#ffd23f'; c.fill(); c.lineWidth = 3; c.strokeStyle = '#1b1d2a'; c.stroke(); c.restore(); } }
  else if (kind === 'confetti' || kind === 'sparks' || kind === 'smoke' || kind === 'splash') particles(c, kind, hx, pt ? hy : hy - 40, lt / (kind === 'confetti' ? 2.2 : 1.0), Math.round(t0 * 10));
}

// cameras: ["follow", who, z, {dx, dy, ay, lag, lead, shake}] | ["fix", x, y, z, {ay}] | ["move", [x,y,z], [x,y,z]] (eased over the shot)
function camOf(P, spec, a, b) {
  const [kind, ...r] = spec;
  if (kind === 'follow') { const f = follow(camProxy(P.cast[r[0]]), { z: r[1] ?? 1, ...(r[2] || {}) }); return (lt, t) => f(t); }
  if (kind === 'fix') return () => camAt(r[0], r[1], r[2] ?? 1, r[3] || {});
  if (kind === 'move') return (lt, t) => camMove(camAt(r[0][0], r[0][1], r[0][2] ?? 1), camAt(r[1][0], r[1][1], r[1][2] ?? 1), (t - a) / Math.max(0.01, b - a), r[2] === 'in' ? ease.in : r[2] === 'out' ? ease.out : ease.io);
  return () => camAt(540, 1200, 1);
}
export function stickEpisode(story) {
  const P = compile(story); P.pal = PALETTES[story.palette] || PALETTES.dusk;
  if (P.errs.length) console.error('stickscript:', P.errs.join('; '));
  const build = ({ shot, sfx, music }) => {
    let a = 0;
    const over = (s, A) => (c, t) => { if (s.impact && !GRAY_KINDS.includes(P.S.world?.kind)) impactFrame(c, t, P.time(s.impact), 540, 1000, 0.06); for (const ti of P.auto.impacts) impactFrame(c, t, ti, 540, 1000, 0.05);
      if (s.focus && !GRAY_KINDS.includes(P.S.world?.kind)) focusLines(c, 540, 960, clamp((t - A) / 0.2) * 0.6); };
    for (const s of story.shots || []) {
      const b = Math.min(P.end, P.time(s.to)); if (b <= a) continue; const cam0 = camOf(P, s.cam || [], a, b), A = a;
      const cam = (lt, t) => { let k = cam0(lt, t); if (s.handheld) k = handheld(k, t, s.handheld); if (s.kick) k = kick(k, t, P.time(s.kick), 30); for (const [tk, amp] of P.auto.kicks) k = kick(k, t, tk, amp); return k; };
      shot(a, b, (c, t) => world(c, P, t), { noCaption: true, push: 0, vignette: 0.2, cam, in: s.in && !GRAY_KINDS.includes(P.S.world?.kind) ? [s.in, 0.15] : undefined, time: s.slowmo ? slowmo(P.time(s.slowmo[0]) - A, s.slowmo[1] ?? 0.3, s.slowmo[2] ?? 0.6) : undefined, over: over(s, A) });
      a = b;
    }
    if (a < P.end - 0.01) shot(a, P.end, (c, t) => world(c, P, t), { noCaption: true, push: 0, cam: () => camAt(540, 1200, 0.9) });
    const main = P.actors.find(x => x.pre.role === 'hero') || P.actors[0];
    for (const act of P.actors) for (const e of act.events) { const m = SFX_OF[e.kind]; if (m && e.t < P.end) sfx(e.t, m[0], m[1] * (act === main ? 1 : 0.6)); }
    for (const act of P.actors) if (act.born != null) sfx(act.born, 'pop', 0.7);
    const cues = [...(story.sound?.music || [[0, 'playful']]).map(([t, m]) => [P.time(t), m]), ...P.auto.music].sort((p, q) => p[0] - q[0]);
    for (const [t, m] of cues) music(t, m);
    for (const [t, n, g] of [...(story.sound?.sfx || []), ...P.auto.sfx]) sfx(P.time(t), n, g ?? 0.9);
    return P.end;
  };
  return { P, build };
}
