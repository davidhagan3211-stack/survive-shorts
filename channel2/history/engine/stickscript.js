// STICKSCRIPT (Stickman Division, 2026-12-13): a concise choreography language -> a finished episode, with no new code.
// Claude writes a small JSON story (cast, moves, props, shots, fx, sound: see channel2/stickman/LIBRARY.md); this file
// compiles it deterministically onto the reusable library (stickmove.js actors, stickset.js sets, direction.js camera).
// Pure at compile time (no DOM): channel2/stickman/check.mjs runs compile() under node to validate a story.
import { rng } from './style.js';
import { clamp, lerp, ease } from './kit.js';
import { camAt, camMove, handheld, kick, emote, impactRings, debris, slowmo } from './direction.js';
import { impactFrame, focusLines } from './motion.js';
import { stick } from './stick.js';
import { actor, drawActors, popBurst, follow, SL, LOOK } from './stickmove.js';
import { PALETTES, skyGrad, sun, clouds, skyline, haze, lightShaft, rimGlow, room, roof, trampoline, balloon, bunting, lightPool, contactShadow } from './stickset.js';

export const FY = 1600, H0 = 480;
// the move whitelist: name -> [min args, max args] (an options object may follow as the last arg)
export const MOVES = { walk: [2, 3], run: [2, 3], sprint: [2, 3], sneak: [2, 3], shuffle: [2, 3], idle: [1, 2], pose: [2, 3], face: [1, 1],
  react: [2, 3], jump: [2, 3], leap: [2, 3], vault: [3, 4], wallKick: [3, 4], ledge: [2, 3], hop: [0, 2], fall: [2, 3], tumble: [3, 4],
  slide: [2, 3], slip: [0, 1], bonk: [0, 1], trip: [1, 2], getUp: [0, 1], climb: [2, 3], swing: [6, 7], hang: [3, 4], zip: [5, 6],
  squeeze: [1, 2], teleport: [2, 3], crawl: [2, 2], skydive: [1, 2], wait: [1, 1], until: [1, 1], mark: [1, 1] };
export const SFX_OF = { takeoff: ['whoosh', 0.45], land: ['thump', 0.6], bonk: ['clonk', 0.9], trip: ['skid', 0.7], skid: ['skid', 0.7], thud: ['thump', 0.9], plant: ['thump', 0.5], grab: ['clink', 0.5], teleport: ['pop', 0.8] };

export function compile(S) {
  const L = {}, errs = [], H = S.h || H0;
  const time = v => { if (typeof v === 'number') return v; const m = String(v).match(/^([\w.]+)\s*([+-]\s*[\d.]+)?$/);
    if (!m || !(m[1] in L)) { errs.push('unknown time label: ' + v); return 0; } return L[m[1]] + (m[2] ? +m[2].replace(/\s/g, '') : 0); };
  const cast = {};
  for (const c of S.cast || []) {
    const a = actor({ h: c.h || H, x: c.x ?? 300, y: c.y ?? FY, face: c.face || 'r', t0: c.t0 != null ? time(c.t0) : 0, style: { ...LOOK[c.look || 'hero'], ...(c.style || {}) } });
    if (c.born != null) a.born = time(c.born); if (c.gone != null) a.gone = time(c.gone); a.id = c.id; cast[c.id] = a;
    for (const step of (S.moves || {})[c.id] || []) {
      const [name, ...args] = step, lim = MOVES[name];
      if (!lim) { errs.push(`${c.id}: unknown move ${name}`); continue; }
      const n = args.length - (args.length && typeof args[args.length - 1] === 'object' && !Array.isArray(args[args.length - 1]) ? 1 : 0);
      if (n < lim[0] || n > lim[1]) { errs.push(`${c.id}: ${name} takes ${lim[0]}-${lim[1]} args, got ${n}`); continue; }
      if (name === 'mark') { L[args[0]] = a.cur; continue; }
      if (name === 'until') { const t = time(args[0]); if (t > a.cur + 0.01) a.idle(t - a.cur); continue; }
      try { a[name](...args); } catch (e) { errs.push(`${c.id}: ${name} failed: ${e.message}`); }
    }
    const k = {}; for (const e of a.events) { k[e.kind] = (k[e.kind] || 0) + 1; L[`${c.id}.${e.kind}${k[e.kind]}`] = e.t; }
    L[c.id + '.end'] = a.cur;
  }
  const actors = Object.values(cast), end = S.end != null ? time(S.end) : Math.max(...actors.map(a => a.cur));
  L.end = end;
  return { S, L, time, cast, actors, end, errs, H };
}

// ------------------------------------------------------------------ drawing
const ITEMS = {
  cookie: (c, s) => { c.beginPath(); c.arc(0, 0, 34 * s, 0, 6.283); c.fillStyle = '#d49a5a'; c.fill(); c.lineWidth = 6; c.strokeStyle = '#8a5a2b'; c.stroke(); c.fillStyle = '#4a2c17'; for (const [x, y] of [[-12, -8], [10, -14], [4, 10], [-14, 12], [16, 6]]) { c.beginPath(); c.arc(x * s, y * s, 5 * s, 0, 6.283); c.fill(); } },
  jar: (c, s) => { c.fillStyle = 'rgba(220,240,255,0.75)'; c.fillRect(-40 * s, -70 * s, 80 * s, 100 * s); c.fillStyle = '#ef476f'; c.fillRect(-46 * s, -84 * s, 92 * s, 18 * s); c.strokeStyle = '#1b1d2a'; c.lineWidth = 5; c.strokeRect(-40 * s, -70 * s, 80 * s, 100 * s); },
  trophy: (c, s) => { c.fillStyle = '#ffd166'; c.beginPath(); c.moveTo(-36 * s, -60 * s); c.lineTo(36 * s, -60 * s); c.quadraticCurveTo(30 * s, 0, 0, 6 * s); c.quadraticCurveTo(-30 * s, 0, -36 * s, -60 * s); c.fill(); c.fillRect(-8 * s, 0, 16 * s, 26 * s); c.fillRect(-26 * s, 26 * s, 52 * s, 12 * s); },
  star: (c, s) => { c.beginPath(); for (let i = 0; i < 10; i++) { const r = (i % 2 ? 18 : 42) * s, a = i * Math.PI / 5 - Math.PI / 2; c.lineTo(Math.cos(a) * r, Math.sin(a) * r); } c.fillStyle = '#ffd23f'; c.fill(); },
  ball: (c, s) => { c.beginPath(); c.arc(0, 0, 36 * s, 0, 6.283); c.fillStyle = '#ef476f'; c.fill(); c.fillStyle = 'rgba(255,255,255,0.5)'; c.beginPath(); c.arc(-10 * s, -12 * s, 10 * s, 0, 6.283); c.fill(); },
  donut: (c, s) => { c.beginPath(); c.arc(0, 0, 38 * s, 0, 6.283); c.fillStyle = '#ff8fab'; c.fill(); c.beginPath(); c.arc(0, 0, 13 * s, 0, 6.283); c.fillStyle = '#fff6e8'; c.fill(); },
};
// where an item is at t: rests at (x, y); 'hold' = in an actor's hand; 'toss' = an arc to (x, y) in d s; 'drop' = falls to y
function itemAt(P, it, t, J) {
  let x = it.x, y = it.y, rot = 0;
  for (const [kind, ...a] of it.do || []) {
    if (kind === 'hold') { const [who, from, to] = a, t0 = P.time(from), t1 = to != null ? P.time(to) : 1e9; if (t < t0) break;
      const act = P.cast[who], tt = Math.min(t, t1), j = stick(null, { ...act.at(tt), h: act.h, t: tt, dryRun: true }); [x, y] = j.handR; if (t < t1) break; }
    else if (kind === 'toss' || kind === 'drop') { const t0 = P.time(a[0]); if (t < t0) break; const d = a[3] ?? (kind === 'drop' ? 0.5 : 0.6), k = clamp((t - t0) / d);
      const tx = kind === 'drop' ? x : a[1], ty = kind === 'drop' ? a[1] : a[2], h = kind === 'toss' ? (a[4] ?? 260) : 0;
      if (k < 1) { const ox = x, oy = y; x = lerp(ox, tx, k); y = kind === 'drop' ? lerp(oy, ty, k * k) : lerp(oy, ty, k) - h * Math.sin(k * Math.PI); rot = k * 6; break; } x = tx; y = ty; }
  }
  return [x, y, rot];
}
function drawProp(c, P, p, t, J) {
  const pal = P.pal;
  if (p.type === 'box' || p.type === 'wall') { const y = p.y ?? FY, top = y - p.h; c.fillStyle = p.col || (p.type === 'wall' ? pal.brick : '#c98b4f'); c.fillRect(p.x - p.w / 2, top, p.w, p.h);
    c.fillStyle = 'rgba(0,0,0,0.18)'; c.fillRect(p.x - p.w / 2, top + p.h - 14, p.w, 14); c.fillStyle = 'rgba(255,255,255,0.25)'; c.fillRect(p.x - p.w / 2, top, p.w, 10);
    if (p.type === 'box') { c.strokeStyle = 'rgba(60,30,10,0.45)'; c.lineWidth = 6; c.beginPath(); c.moveTo(p.x - p.w / 2 + 10, top + 10); c.lineTo(p.x + p.w / 2 - 10, top + p.h - 10); c.moveTo(p.x + p.w / 2 - 10, top + 10); c.lineTo(p.x - p.w / 2 + 10, top + p.h - 10); c.stroke(); } }
  else if (p.type === 'platform' || p.type === 'shelf') { c.fillStyle = p.col || pal.trim; c.fillRect(p.x - p.w / 2, p.y, p.w, 24); c.fillStyle = 'rgba(0,0,0,0.2)'; c.fillRect(p.x - p.w / 2, p.y + 18, p.w, 6);
    if (p.type === 'shelf') { c.fillStyle = '#1b1d2a'; for (const s of [-0.35, 0.35]) { c.beginPath(); c.moveTo(p.x + s * p.w, p.y + 24); c.lineTo(p.x + s * p.w, p.y + 80); c.lineTo(p.x + s * p.w + (s > 0 ? -50 : 50), p.y + 24); c.fill(); } } }
  else if (p.type === 'trampoline') { let sink = 0; for (const a of P.actors) for (const e of a.events) if (e.kind === 'land' && Math.abs(e.x - p.x) < p.w / 2 && t >= e.t) sink = Math.max(sink, 60 * Math.exp(-(t - e.t) * 6) * Math.cos((t - e.t) * 18));
    trampoline(c, p.x, (p.y ?? FY) - 150, p.w, sink); }
  else if (p.type === 'roof') { roof(c, p.x0, p.x1, p.y, { P: pal, depth: p.depth ?? 2400 }); }
  else if (p.type === 'balloon') { const hand = p.who ? stick(null, { ...P.cast[p.who].at(t), h: P.cast[p.who].h, t, dryRun: true }).handR : [p.x, p.y]; balloon(c, hand[0] + Math.sin(t * 1.7) * 6, hand[1] - 180, hand[0], hand[1], t, p.col); }
  else if (p.type === 'item') { const [x, y, rot] = itemAt(P, p, t, J); c.save(); c.translate(x, y); c.rotate(rot); (ITEMS[p.kind] || ITEMS.star)(c, p.size || 1); c.restore();
    if (p.glow) rimGlow(c, x, y, 160, '255,220,150', 0.4); }
}
function world(c, P, t) {
  const S = P.S, pal = P.pal, W = S.world?.w || 1080;
  if ((S.world?.kind || 'room') === 'room') {
    room(c, { P: pal, back: [W * 0.18, 520, W * 0.82, FY - 240], front: [-500, 40, W + 500, 2900], win: S.world?.window === false ? null : [W * 0.55, 700, W * 0.72, 980],
      view: (c, r) => { skyGrad(c, r[0], r[1], r[2] - r[0], r[3] - r[1], pal.sky.slice(1)); skyline(c, r[0] - 40, r[2] + 40, r[3] + 20, t, { col: pal.city[1], scale: 0.4, seed: 4 }); },
      lamp: [W * 0.3, 860], rug: [W * 0.5, FY + 80, 420], picture: [W * 0.36, 860], t });
  } else {
    skyGrad(c, -2000, -1500, W + 4000, FY + 1500, pal.sky); sun(c, W * 0.7, 500, 60, pal.sun); clouds(c, -800, W + 800, 300, t, { col: pal.cloud });
    skyline(c, -1000, W + 1000, FY + 200, t, { col: pal.city[0], scale: 0.8, seed: 2 }); haze(c, -2000, FY - 500, W + 4000, 700);
  }
  for (const p of S.props || []) if (p.type !== 'item' && p.type !== 'balloon') drawProp(c, P, p, t);
  for (const a of P.actors) { const s = a.at(t); if (s && (a.born ?? -1e9) <= t && (a.gone ?? 1e9) > t) contactShadow(c, s.x, s.y + 4, a.h * 0.2, s.air ? 0.12 : 0.25); }
  const J = drawActors(c, stick, t, P.actors);
  for (const p of S.props || []) if (p.type === 'item' || p.type === 'balloon') drawProp(c, P, p, t, J);
  for (const a of P.actors) if (a.born != null) { const k = clamp((t - a.born) / 0.3), s = a.at(a.born); if (k > 0 && k < 1) popBurst(c, s.x, s.y - a.h * 0.5, k); }
  for (const f of S.fx || []) fx(c, P, f, t, J);
  return J;
}
function headOf(P, who, t) { const a = P.cast[who]; if (!a) return [540, 900]; const j = stick(null, { ...a.at(t), h: a.h, t, dryRun: true }); return [j.head.x, j.head.y]; }
function fx(c, P, [kind, at, who, what, dur], t) {
  const t0 = P.time(at), lt = t - t0; if (lt < 0 || lt > (dur ?? 1.2) + 0.3) return;
  const [hx, hy] = Array.isArray(who) ? who : headOf(P, who, t), a = P.cast[who];
  if (kind === 'emote') emote(c, hx + 80, hy - 110, what || '!', clamp(lt / 0.15) * (lt < (dur ?? 1.0) ? 1 : 0));
  else if (kind === 'rings') impactRings(c, hx, Array.isArray(who) ? hy : (a.at(t0).y - 10), lt / 0.6, '#fff');
  else if (kind === 'dust') debris(c, hx, Array.isArray(who) ? hy : a.at(t0).y, lt / 0.8, { cols: ['#e9d8b8', '#cdb48c', '#fff'] });
}

// cameras: ["follow", who, z, {dx, dy, ay, lag, lead, shake}] | ["fix", x, y, z, {ay}] | ["move", [x,y,z], [x,y,z]] (eased over the shot)
function camOf(P, spec, a, b) {
  const [kind, ...r] = spec;
  if (kind === 'follow') { const f = follow(P.cast[r[0]], { z: r[1] ?? 1, ...(r[2] || {}) }); return (lt, t) => f(t); }
  if (kind === 'fix') return () => camAt(r[0], r[1], r[2] ?? 1, r[3] || {});
  if (kind === 'move') return (lt, t) => camMove(camAt(r[0][0], r[0][1], r[0][2] ?? 1), camAt(r[1][0], r[1][1], r[1][2] ?? 1), (t - a) / Math.max(0.01, b - a), r[2] === 'in' ? ease.in : r[2] === 'out' ? ease.out : ease.io);
  return () => camAt(540, 1200, 1);
}
export function stickEpisode(story) {
  const P = compile(story); P.pal = PALETTES[story.palette] || PALETTES.dusk;
  if (P.errs.length) console.error('stickscript:', P.errs.join('; '));
  const build = ({ shot, sfx, music }) => {
    let a = 0;
    for (const s of story.shots || []) {
      const b = Math.min(P.end, P.time(s.to)); if (b <= a) continue; const cam0 = camOf(P, s.cam || [], a, b), A = a;
      const cam = (lt, t) => { let k = cam0(lt, t); if (s.handheld) k = handheld(k, t, s.handheld); if (s.kick) k = kick(k, t, P.time(s.kick), 30); return k; };
      shot(a, b, (c, t) => world(c, P, t), { noCaption: true, push: 0, vignette: 0.2, cam, in: s.in ? [s.in, 0.15] : undefined, time: s.slowmo ? slowmo(P.time(s.slowmo[0]) - A, s.slowmo[1] ?? 0.3, s.slowmo[2] ?? 0.6) : undefined,
        over: (c, t) => { if (s.impact) impactFrame(c, t, P.time(s.impact), 540, 1000, 0.06); if (s.focus) focusLines(c, 540, 960, clamp((t - A) / 0.2) * 0.6); } });
      a = b;
    }
    if (a < P.end - 0.01) shot(a, P.end, (c, t) => world(c, P, t), { noCaption: true, push: 0, cam: () => camAt(540, 1200, 0.9) });
    for (const act of P.actors) for (const e of act.events) { const m = SFX_OF[e.kind]; if (m && e.t < P.end) sfx(e.t, m[0], m[1] * (act.style.scarf === LOOK.hero.scarf ? 1 : 0.6)); }
    for (const act of P.actors) if (act.born != null) sfx(act.born, 'pop', 0.7);
    for (const [t, m] of story.sound?.music || [[0, 'playful']]) music(P.time(t), m);
    for (const [t, n, g] of story.sound?.sfx || []) sfx(P.time(t), n, g ?? 0.9);
    return P.end;
  };
  return { P, build };
}
