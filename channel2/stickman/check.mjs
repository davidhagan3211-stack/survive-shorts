// Validate a STICKSCRIPT story without rendering: node channel2/stickman/check.mjs STORY.json [--hero ID]
// Checks: JSON shape, known moves + arg counts, time labels, NaN-free motion, duration 20-40 s, shot coverage,
// the hero on screen in every shot (sampled every 0.1 s), <= 14 actors, a key item, music cues. Exit 1 = fix the story.
import fs from 'fs';
import { compile, FY } from '../history/engine/stickscript.js';
import { stick } from '../history/engine/stick.js';

const file = process.argv[2], S = JSON.parse(fs.readFileSync(file, 'utf8')), P = compile(S), E = [...P.errs], W = [];
const heroId = process.argv.includes('--hero') ? process.argv[process.argv.indexOf('--hero') + 1] : (S.cast || []).find(c => (c.look || 'hero') === 'hero')?.id;
if (!heroId || !P.cast[heroId]) E.push('no hero in cast (look "hero")');
if (!(P.end >= 20 && P.end <= 40)) E.push(`duration ${P.end?.toFixed(1)} s: must be 20-40 s`);
if ((S.cast || []).length > 14) E.push('more than 14 actors: crowds become unreadable');
if (!(S.props || []).some(p => p.type === 'item' || p.type === 'balloon')) W.push('no key object (an item or balloon prop): every story needs one');
if (!(S.sound?.music || []).length) W.push('no music cues');
for (const a of P.actors) for (let t = a.seq[0]?.t0 ?? 0; t < P.end; t += 0.05) { const s = a.at(t); if (!s || [s.x, s.y, ...(s.air || [])].some(v => !Number.isFinite(v))) { E.push(`${a.id}: bad state at ${t.toFixed(2)} s`); break; } }
// support: a grounded actor above the floor must stand on a prop top (box/wall top = y - h; platform/shelf/roof = y)
const surf = (S.props || []).flatMap(p => p.type === 'box' || p.type === 'wall' ? [[p.x - p.w / 2, p.x + p.w / 2, (p.y ?? FY) - p.h]] : p.type === 'platform' || p.type === 'shelf' ? [[p.x - p.w / 2, p.x + p.w / 2, p.y]] : p.type === 'roof' ? [[p.x0, p.x1, p.y]] : []);
for (const a of P.actors) for (let t = a.seq[0]?.t0 ?? 0; t < P.end; t += 0.1) { const s = a.at(t); if (!s || s.air || Math.abs(s.y - FY) < 6) continue;
  if (!surf.some(([x0, x1, y]) => s.x >= x0 - 40 && s.x <= x1 + 40 && Math.abs(s.y - y) < 14)) { E.push(`${a.id}: standing in mid-air at ${t.toFixed(1)} s (x ${Math.round(s.x)}, y ${Math.round(s.y)}): no prop top there`); break; } }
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
    const [kind, ...r] = s.cam || []; let off = 0, tot = 0;
    for (let t = a; t < b; t += 0.1) {
      let cam; if (kind === 'fix') cam = camAt(r[0], r[1], r[2] ?? 1, r[3] || {});
      else if (kind === 'move') { const k = (t - a) / (b - a), q = k < 0.5 ? 2 * k * k : 1 - 2 * (1 - k) ** 2; cam = camAt(r[0][0] + (r[1][0] - r[0][0]) * q, r[0][1] + (r[1][1] - r[0][1]) * q, Math.exp(Math.log(r[0][2] ?? 1) + (Math.log(r[1][2] ?? 1) - Math.log(r[0][2] ?? 1)) * q)); }
      else if (kind === 'follow') { const w = P.cast[r[0]]; if (!w) { E.push(`shot ${i}: follow unknown actor ${r[0]}`); break; } const st = w.at(t), o = r[2] || {}; cam = camAt((st.air ? st.air[0] : st.x) + (o.dx || 0), (st.air ? st.air[1] : st.y - w.h * 0.55) + (o.dy || 0), r[1] ?? 1, o); }
      else { E.push(`shot ${i}: unknown camera ${kind}`); break; }
      const st = hero.at(t); if ((hero.born ?? -1) > t) continue; const j = stick(null, { ...st, h: hero.h, t, dryRun: true });
      const px = x => (x - cam.x) * cam.z + 540, py = y => (y - cam.y) * cam.z + cam.ay * 1920, hx = px(j.head.x), hy = py(j.head.y);
      tot++; if (hx < 40 || hx > 1040 || hy < 120 || hy > 1880) off++;
      if (cam.z * hero.h < 140) W.push(`shot ${i} at ${t.toFixed(1)} s: hero only ${Math.round(cam.z * hero.h)} px tall`);
    }
    if (tot && off / tot > 0.25) E.push(`shot ${i} (${a.toFixed(1)}-${b.toFixed(1)} s): hero's head off screen ${Math.round(100 * off / tot)}% of the shot`);
  }
}
const uniqW = [...new Set(W)].slice(0, 12);
const moves = Object.values(S.moves || {}).flat(), used = [...new Set(moves.map(m => m[0]))];
console.log(JSON.stringify({ ok: !E.length, duration: +P.end.toFixed(2), frames: Math.ceil(P.end * 30), actors: P.actors.length, shots: cams.length, moves: moves.length, move_kinds: used,
  labels: Object.fromEntries(Object.entries(P.L).map(([k, v]) => [k, +v.toFixed(2)])), est_render_s: Math.round(P.end * 30 * 0.09 + 25), errors: E, warnings: uniqW }, null, 1));
process.exit(E.length ? 1 : 0);
