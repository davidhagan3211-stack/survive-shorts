// Validate a STICKSCRIPT story without rendering: node channel2/stickman/check.mjs STORY.json [--hero ID] [--lenient]
// Errors (exit 1 = fix the story): JSON shape, known moves + arg counts, time labels, NaN-free motion, duration 20-40 s,
// shot coverage, the hero's head on screen in every shot (sampled every 0.1 s), <= 14 actors, support under every
// grounded actor (floor, solid prop tops, platforms, ceilings for upside-down actors).
// QUALITY LINT (Stage 2; also errors unless --lenient, the writer must clear them): >= 2 camera kinds, >= 3 music
// cues, a reaction after every fall, item times as labels, >= 1 side character, an opening shot that is not a plain
// wide, no overlay / CTA / on-screen text, a key object, the recurring hero (Sam), the approved cast + grayscale worlds (owner 2026-12-14).
import fs from 'fs';
import { compile, FY } from '../history/engine/stickscript.js';
import { joints, camProxy } from '../history/engine/stickplus.js';
import { SOLIDS } from '../history/engine/stickkit.js';

const file = process.argv[2], S = JSON.parse(fs.readFileSync(file, 'utf8')), P = compile(S), E = [...P.errs], W = [], Q = [], TINY = [];
const isHero = c => ['hero', 'sam', undefined].includes(c.look);
const heroId = process.argv.includes('--hero') ? process.argv[process.argv.indexOf('--hero') + 1] : (S.cast || []).find(isHero)?.id;
if (!heroId || !P.cast[heroId]) E.push('no hero in cast (look "sam")');
if (!(P.end >= 20 && P.end <= 40)) E.push(`duration ${P.end?.toFixed(1)} s: must be 20-40 s`);
if ((S.cast || []).length > 14) E.push('more than 14 actors: crowds become unreadable');
for (const a of P.actors) for (let t = a.seq[0]?.t0 ?? 0; t < P.end; t += 0.05) { const s = a.at(t); if (!s || [s.x, s.y, ...(s.air || [])].some(v => !Number.isFinite(v))) { E.push(`${a.id}: bad state at ${t.toFixed(2)} s`); break; } }
// support: a grounded actor above the floor must stand on a prop top; an upside-down one under a ceiling/platform
const surf = (S.props || []).flatMap(p => SOLIDS.includes(p.type) ? [[p.x - p.w / 2, p.x + p.w / 2, (p.y ?? FY) - p.h, p.breakAt != null ? P.time(p.breakAt) : 1e9]]
  : p.type === 'platform' || p.type === 'shelf' ? [[p.x - p.w / 2, p.x + p.w / 2, p.y, 1e9]] : p.type === 'roof' ? [[p.x0, p.x1, p.y, 1e9]] : []);
const ceil = (S.props || []).flatMap(p => p.type === 'ceiling' ? [[p.x0 ?? -1e9, p.x1 ?? 1e9, p.y]] : p.type === 'platform' || p.type === 'shelf' ? [[p.x - p.w / 2, p.x + p.w / 2, p.y + 24]] : []);
for (const a of P.actors) for (let t = a.seq[0]?.t0 ?? 0; t < P.end; t += 0.1) { const s = a.at(t); if (!s || s.air) continue;
  if (s.inv) { if (!ceil.some(([x0, x1, y]) => s.x >= x0 - 40 && s.x <= x1 + 40 && Math.abs(s.y - y) < 14)) { E.push(`${a.id}: upside down with no ceiling at ${t.toFixed(1)} s (y ${Math.round(s.y)}): add a {"type":"ceiling","y":${Math.round(s.y)}}`); break; } continue; }
  if (Math.abs(s.y - FY) < 6) continue;
  if (!surf.some(([x0, x1, y, tb]) => t < tb && s.x >= x0 - 40 && s.x <= x1 + 40 && Math.abs(s.y - y) < 14)) { E.push(`${a.id}: standing in mid-air at ${t.toFixed(1)} s (x ${Math.round(s.x)}, y ${Math.round(s.y)}): no prop top there`); break; } }
// shots: contiguous, cover the film, hero on screen
let a = 0; const shots = S.shots || [];
if (!shots.length) E.push('no shots');
const cams = []; let n = 0;
for (const s of shots) { const b = Math.min(P.end, P.time(s.to)); if (b <= a) { E.push(`shot ${n} ends at ${b.toFixed(2)} s, before it starts (${a.toFixed(2)} s)`); n++; continue; }
  if (b - a < 0.4) W.push(`shot ${n} is only ${(b - a).toFixed(2)} s`); if (b - a > 6) W.push(`shot ${n} is ${(b - a).toFixed(1)} s: vary the shots`); cams.push([a, b, s, n++]); a = b; }
if (a < P.end - 0.05) E.push(`shots end at ${a.toFixed(2)} s; the film ends at ${P.end.toFixed(2)} s`);
const camAt = (x, y, z = 1, o = {}) => ({ x, y, z, ay: o.ay ?? 0.45 });
if (heroId && P.cast[heroId]) {
  const hero = P.cast[heroId];
  for (const [a, b, s, i] of cams) {
    const [kind, ...r] = s.cam || []; let off = 0, tot = 0, small = 0;
    for (let t = a; t < b; t += 0.1) {
      let cam; if (kind === 'fix') cam = camAt(r[0], r[1], r[2] ?? 1, r[3] || {});
      else if (kind === 'move') { const k = (t - a) / (b - a), q = k < 0.5 ? 2 * k * k : 1 - 2 * (1 - k) ** 2; cam = camAt(r[0][0] + (r[1][0] - r[0][0]) * q, r[0][1] + (r[1][1] - r[0][1]) * q, Math.exp(Math.log(r[0][2] ?? 1) + (Math.log(r[1][2] ?? 1) - Math.log(r[0][2] ?? 1)) * q)); }
      else if (kind === 'follow') { const w = P.cast[r[0]]; if (!w) { E.push(`shot ${i}: follow unknown actor ${r[0]}`); break; } const st = camProxy(w).at(t), o = r[2] || {}; cam = camAt((st.air ? st.air[0] : st.x) + (o.dx || 0), (st.air ? st.air[1] : st.y - w.h * 0.55) + (o.dy || 0), r[1] ?? 1, o); }
      else { E.push(`shot ${i}: unknown camera ${kind}`); break; }
      if ((hero.born ?? -1) > t || (hero.hidden || []).some(([x, y]) => t >= x && t < y)) continue; const j = joints(hero, t);
      const px = x => (x - cam.x) * cam.z + 540, py = y => (y - cam.y) * cam.z + cam.ay * 1920, hx = px(j.head.x), hy = py(j.head.y);
      tot++; if (hx < 40 || hx > 1040 || hy < 120 || hy > 1880) off++;
      if (cam.z * hero.h * (hero.at(t).scale || 1) < 140) W.push(`shot ${i} at ${t.toFixed(1)} s: hero only ${Math.round(cam.z * hero.h)} px tall`);
      const tall = (Math.max(j.footL[1], j.footR[1], j.hip[1]) - Math.min(j.head.y - j.head.r, j.footL[1], j.footR[1])) * cam.z; // drawn height on screen, from the joints
      if (Math.abs(tall) < 320) small++;
    }
    if (tot && off / tot > 0.25) E.push(`shot ${i} (${a.toFixed(1)}-${b.toFixed(1)} s): hero's head off screen ${Math.round(100 * off / tot)}% of the shot`);
    if (tot && small / tot > 0.5) TINY.push([i, a, b]);
  }
}
// spacing (gate finding 2026-12-14: characters piled on top of each other): grounded pairs closer than 110 px for > 1.5 s
{ const vis = (a, t) => (a.born ?? -1e9) <= t && (a.gone ?? 1e9) > t && !(a.hidden || []).some(([x, y]) => t >= x && t < y);
  const acts = Object.values(P.cast).filter(a => a.at), close = {};
  for (let t = 0; t < P.end; t += 0.2) for (let i = 0; i < acts.length; i++) for (let j = i + 1; j < acts.length; j++) {
    const A = acts[i], B = acts[j]; if (!vis(A, t) || !vis(B, t)) continue; const s1 = A.at(t), s2 = B.at(t); if (!s1 || !s2 || s1.air || s2.air) continue;
    if (Math.abs(s1.x - s2.x) < 110 && Math.abs(s1.y - s2.y) < 40) { const k = (A.id || i) + '/' + (B.id || j); close[k] = (close[k] || 0) + 0.2; } }
  for (const [k, d] of Object.entries(close)) if (d > 1.5) Q.push(`${k} stand closer than 110 px for ${d.toFixed(1)} s: spread them out (>= 150 px apart) unless they touch on purpose`); }
// ---------------------------------------------------------------- quality lint
// readability (gate finding 2026-12-14: tiny wide shots fail): the hero must be >= 320 px tall on screen (measured from the joints) in most shots
const tinyS = TINY.reduce((n, [, a, b]) => n + b - a, 0);
for (const [i, a, b] of TINY) if (b - a > 2 || tinyS > 4) Q.push(`shot ${i} (${a.toFixed(1)}-${b.toFixed(1)} s) is too wide: Sam is under 320 px tall on screen (measured from his joints; raise the zoom to >= 1.2, or follow him); wide shots only for a quick establishing beat (< 2 s, < 4 s in total)`);
const kinds = new Set(shots.map(s => (s.cam || [])[0]).filter(Boolean));
if (kinds.size < 2) Q.push(`only ${kinds.size} camera kind (${[...kinds]}): use at least 2 of follow / fix / move`);
if ((S.sound?.music || []).length < 3) Q.push(`${(S.sound?.music || []).length} music cues: at least 3 (the score must follow the story: playful / tense / mystery / hit / stop)`);
if ((S.cast || []).length < 2) Q.push('no side character: add at least one of vex (rival), bo (best friend), hush (mysterious)');
if (!(S.props || []).some(p => p.type === 'item' || p.type === 'balloon')) Q.push('no key object (an item or balloon prop): every story needs one');
const s0 = shots[0]; if (s0 && s0.cam?.[0] === 'fix' && (s0.cam[3] ?? 1) < 1.0 && !s0.in && !s0.focus && !s0.handheld) Q.push('the opening shot is a plain wide: open on the hero mid-action or the key object (follow / move / zoom >= 1)');
for (const p of S.props || []) for (const st of p.do || []) { const ts = st[0] === 'hold' ? [st[2], st[3]].filter(v => v != null) : [st[1]]; for (const v of ts) if (typeof v === 'number') { Q.push(`item ${p.kind}: "${st[0]}" uses a number time (${v}): use a label (an event label or a mark) so the item stays in sync`); break; } }
const REACTS = new Set(['react', 'signature', 'pose', 'idle']);
for (const a of P.actors) for (const e of a.events) if (['faceplant', 'thud', 'bonk'].includes(e.kind) && e.t < P.end - 0.5) {
  const ok = a.log.some(([m, t0]) => (m === 'react' || m === 'signature') && t0 >= e.t - 0.1 && t0 <= e.t + 2.6) || (S.fx || []).some(f => f[2] === a.id && P.time(f[1]) >= e.t && P.time(f[1]) <= e.t + 2);
  if (!ok) Q.push(`${a.id}: ${e.kind} at ${e.t.toFixed(1)} s has no reaction after it (react / signature within 2.5 s)`); }
const txt = JSON.stringify(S);
if (/"(overlay|cta|caption|text|subtitle)"\s*:/i.test(txt) || /subscribe|like and|follow for|link in bio/i.test(txt)) Q.push('overlay / call to action / on-screen text found: stickman videos are wordless, with no overlay and no CTA');
if (heroId && P.cast[heroId] && !['sam', 'hero'].includes(P.cast[heroId].look)) Q.push('the hero must be Sam (look "sam")');
for (const c of S.cast || []) if (!['sam', 'lou', 'mia', 'gus', 'clone', 'hero'].includes(c.look)) Q.push(`${c.id}: look "${c.look}" is not in the approved cast (sam lou mia gus; clone for extras)`);
if (!['forest', 'river', 'house', 'nightroom', 'street'].includes(S.world?.kind)) Q.push(`world.kind "${S.world?.kind}": use an approved grayscale world (forest river house nightroom street)`);
for (const s of S.shots || []) if (s.focus) Q.push('no focus/speed lines in the approved simple style: remove the shot "focus" key');
for (const s of S.shots || []) if (s.impact != null) Q.push('no impact frames in the approved simple style: remove the shot "impact" key');
if (!process.argv.includes('--lenient')) E.push(...Q.map(q => 'lint: ' + q));

const uniqW = [...new Set(W)].slice(0, 12);
const moves = Object.values(S.moves || {}).flat(), used = [...new Set(moves.map(m => m[0]))];
console.log(JSON.stringify({ ok: !E.length, duration: +P.end.toFixed(2), frames: Math.ceil(P.end * 30), actors: P.actors.length, shots: cams.length, moves: moves.length, move_kinds: used,
  labels: Object.fromEntries(Object.entries(P.L).map(([k, v]) => [k, +v.toFixed(2)])), auto: { emotes: P.auto.fx.filter(f => f[0] !== 'dust').length, kicks: P.auto.kicks.length, impacts: P.auto.impacts.map(t => +t.toFixed(2)), music_hits: P.auto.music.filter(m => m[1] === 'hit').length },
  est_render_s: Math.round(P.end * 30 * 0.09 + 25), errors: E, lint: Q, warnings: uniqW }, null, 1));
process.exit(E.length ? 1 : 0);
