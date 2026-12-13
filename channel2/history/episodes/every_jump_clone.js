// STICKMAN DIVISION proof of concept 2 (private, 2026-12-13): "Every Time He Jumps, He Creates a Clone". Wordless, ~32 s,
// loops (last frame = first). Built from the choreography library (engine/stickmove.js: actor moves, reactions, clone
// cascade) and the set kit (engine/stickset.js): this file is the choreography DATA, the sets it places and the shot list.
// Three worlds: SKY (the hook, also the loop's end), ROOM (the jumps), OUTSIDE (the escape, the roof, the trampoline).
import { rng } from '../engine/style.js';
import { clamp, lerp, ease } from '../engine/kit.js';
import { episode } from '../engine/episode.js';
import { camAt, camMove, handheld, kick, emote, debris, slowmo, impactRings } from '../engine/direction.js';
import { impactFrame, focusLines } from '../engine/motion.js';
import { stick, speedLines, smear } from '../engine/stick.js';
import { actor, drawActors, popBurst, cloneCascade, SL } from '../engine/stickmove.js';
import { PALETTES, skyGrad, sun, clouds, skyline, haze, lightShaft, rimGlow, room, facade, roof, washLine, trampoline, balloon, bunting, lightPool } from '../engine/stickset.js';

const P = PALETTES.dusk, H0 = 520, HX = 440, FY = 1700, TR = [3700, 3300];
const CLONE = { ink: '#454964', farInk: '#62678a', scarf: '#e0784c', headCol: '#f1ede6' };     // clones: softer ink + paler scarf
const persp = y => 1 + (y - FY) / 560;
const sg = (t, a, b) => clamp((t - a) / (b - a));

// ------------------------------------------------------------------ ROOM: Pip's choreography (the times drive the shots)
const pip = actor({ h: H0, x: -170, y: FY, t0: 3.6 });
pip.walk(330, 1.35).idle(0.45, { expr: 'curious', gaze: [0.3, -1] });
const tJump = pip.cur;
pip.jump(450, FY, { d: 0.95, h: 380, tuck: false, landExpr: 'happy' });
const tGrab = tJump + 0.14 + 0.305, tLand1 = pip.cur;
pip.face('l').react('doubleTake', 0.9);
const tRelease = tLand1 + 0.42, tPlay = pip.cur;
pip.idle(0.3, { expr: 'sly' }).hop(0.45, { h: 120 }).face('r').react('laugh', 0.6).hop(0.42, { h: 140, expr: 'happy' }).hop(0.42, { h: 160, expr: 'happy', flip: 1 }).react('proud', 1.0);
const tFill = pip.cur;
pip.idle(1.1, { expr: 'happy', gaze: [-0.6, -0.2] }).react('gulp', 0.8);
const tFreeze = pip.cur;
pip.react('freeze', 1.3).react('sneeze', 0.72);
const tSneeze = pip.cur;
pip.hop(0.4, { h: 90, expr: 'pain', landExpr: 'shock' }).react('shock', 0.55);
const tMass = pip.cur;
pip.react('panic', 0.6);
const tCrawl = pip.cur;
pip.crawl(860, 1.0).pose(0.2, 'crouch', { expr: 'determined' });
const tOut = pip.cur;                                                // ~18.3: he is out of the window

const rr = rng(7);
function roomClone(b, n, r, par, ev) {   // every clone: pops in, double-takes, finds a spot, then (before the pause) jumps for fun
  b.style = CLONE; const tx = clamp(ev.x + (r() - 0.5) * 620, 100, 990), far = Math.abs(tx - 450) > 330, ty = far ? 1450 + r() * 360 : 1440 + r() * 220;   // keep the lane in front of Pip clear
  if (b.born > tMass - 0.05) { b.react('shock', 0.3).walk(tx, 0.45, { toY: ty }).react('panic', Math.max(0.1, tOut - b.cur), { seed: n }); return; }
  b.react(n < 3 ? 'doubleTake' : 'shock', 0.45).walk(tx, 0.55, { toY: ty });
  while (b.cur < tFreeze - 0.6) { b.idle(0.2 + r() * (b.born < 9 ? 0.9 : 0.45), { expr: 'happy' }); if (b.cur + 0.5 > tFreeze - 0.2) break; b.hop(0.42 + r() * 0.1, { h: 70 + r() * 90, expr: 'happy' }); }
  if (b.cur < tFreeze + 0.2) b.idle(tFreeze + 0.2 - b.cur, { expr: 'happy' });
  b.idle(tSneeze + 0.15 - b.cur, { expr: 'curious', gaze: [b.at(tFreeze).x > 450 ? -0.8 : 0.8, 0] }).idle(tMass - tSneeze - 0.15 + r() * 0.15, { expr: 'shock' });
  b.hop(0.45, { h: 110 + r() * 60, expr: 'happy' }).react(r() < 0.5 ? 'cheer' : 'panic', Math.max(0.1, tOut - b.cur), { seed: n });
}
let ROOM = cloneCascade([pip], roomClone, { until: tFreeze - 0.2, cap: 30, rand: rr });
for (const a of ROOM) for (const e of a.events) if (e.t < tFreeze) e.done = true;
ROOM = cloneCascade(ROOM, roomClone, { until: tMass + 0.6, cap: 64, rand: rr });
const births = ROOM.slice(1).map(a => a.born);
const alive = t => 1 + births.filter(b => b <= t).length;

// balloon: hangs under the ceiling where his hand will be at the top of the jump; then follows his hand; let go -> ceiling
const APEX = stick(null, { ...pip.at(tGrab), h: H0, dryRun: true }).handR;
function drawBalloon(c, t, J) {
  let sx = APEX[0], sy = APEX[1] + 20;
  if (t >= tGrab && t < tRelease && J) [sx, sy] = J.handR;
  else if (t >= tRelease) { const k = ease.out(sg(t, tRelease, tRelease + 1.0)), h = pip.at(tRelease); const j = stick(null, { ...h, h: H0, dryRun: true }).handR; sx = lerp(j[0], j[0] + 60, k); sy = lerp(j[1], 640, k); }
  balloon(c, sx + Math.sin(t * 1.7) * 6, sy - 160, sx, sy, t);
}
const windowView = (c, [x0, y0, x1, y1], t) => { skyGrad(c, x0, y0, x1 - x0, y1 - y0, P.sky.slice(1)); sun(c, x0 + 170, y1 - 90, 46, P.sun); skyline(c, x0 - 40, x1 + 40, y1 + 20, t, { col: P.city[1], scale: 0.45, seed: 4 }); };
function roomWorld(c, t, o = {}) {
  const n = alive(t), bulge = t > tMass ? clamp((n - 40) / 20) * (0.6 + 0.4 * Math.abs(Math.sin((t - tMass) * 18)) * Math.exp(-(t - tMass) * 2)) : 0;
  room(c, { P, back: [210, 700, 870, 1380], front: [-420, 80, 1500, 2800], win: [560, 830, 820, 1170], view: (c, r) => windowView(c, r, t), lamp: [300, 1010], rug: [540, 1690, 430], picture: [360, 950], t, bulge });
  lightShaft(c, [[560, 830], [820, 830]], [[180, 1960], [700, 1960]], t, P.lamp, 0.13);
  rimGlow(c, pip.at(t).x, FY - H0 * 0.55, 420, '255,220,150', 0.22);
  const J = drawActors(c, stick, t, ROOM, { persp })[0];
  if (t > tJump - 1 && t < tOut) drawBalloon(c, t, J);
  for (const b of births) { const k = sg(t, b, b + 0.3); if (k > 0 && k < 1) { const a = ROOM.find(q => q.born === b), s = a.at(b); popBurst(c, s.x, s.y - H0 * 0.5 * persp(s.y), k, '#ffd166', persp(s.y) * 0.8); } }
  if (o.emotes) o.emotes(c, t, J);
  return J;
}

// ------------------------------------------------------------------ OUTSIDE: escape, roofs, the gap, the street fair
const ROOF1 = 260, ROOF2 = 600, LX = SL(HX);
const pip2 = actor({ h: HX, x: 300, y: 1200, t0: tOut });
pip2.pose(0.25, 'crouch', { expr: 'determined' }).sneak(1120, 1.3);
const tClimb = pip2.cur;
pip2.climb(ROOF1 - LX * 1.85 + 6, 1.25, { wallX: 1180, groundY: ROOF1 }).jump(1260, ROOF1, { noEvent: true, d: 0.42, ant: 0, h: 60 });
const tRun = pip2.cur;
pip2.run(1720, 0.8, { stop: 'skid' });
const tEdge = pip2.cur;
pip2.react('gulp', 0.4).react('idea', 0.4);
const tZip = pip2.cur, ZIP = [1810, -150, 2400, 120];
pip2.zip(...ZIP, 1.0).fall(ROOF2, 0.25, { toX: 2460, expr: 'determined' }).pose(0.12, 'crouch').react('proud', 0.5);
const tTurn = pip2.cur;
pip2.face('l').react('doubleTake', 0.6).shuffle(3230, 1.0, { facing: 'l' }).react('sigh', 0.45).pose(0.35, 'salute', { expr: 'determined', face: 'l' });
const tLeap = pip2.cur;
pip2.face('r').jump(TR[0], TR[1], { d: 1.6, h: 160, flip: 1, expr: 'shock', landExpr: 'pain' });
const tBoing = pip2.cur - 0.2;
pip2.jump(TR[0], TR[1], { d: 1.35, h: 1300, ant: 0.04, land: 0.25, flip: 2, expr: 'happy', landExpr: 'shock' });
const tTag = pip2.cur;
pip2.pose(0.3, 'squat', { expr: 'deadpan' });
for (let i = 0; i < 2; i++) pip2.hop(0.36, { h: 26, expr: 'deadpan', landExpr: 'deadpan' }).pose(0.3, 'squat', { expr: 'deadpan', gaze: [-0.2, 0.15] });
const END = pip2.cur + 0.15;

const rx = rng(11), FALL = [];
for (let i = 0; i < 18; i++) { const a = actor({ h: HX * 0.95, x: 280 + (rx() - 0.5) * 120, y: 1200, t0: tOut + 0.15 + i * 0.1, face: 'r', style: CLONE });   // the window waterfall
  a.born = a.t0 = tOut + 0.15 + i * 0.1; a.cur = a.born; a.tumble(120 + rx() * 420, -520 + rx() * 360, 2.4, { floor: 3600, spin: 6 + rx() * 7 }); FALL.push(a); }
function outClone(b, n, r, par, ev) {   // born wherever a clone jumped: roof 1 edge, roof 2 edge, or the trampoline
  b.style = CLONE;
  if (ev.y >= TR[1] - 5) { b.react('shock', 0.2).jump(TR[0] + (r() - 0.5) * 300, TR[1], { d: 1.3, h: 900 + r() * 500, ant: 0.04, flip: r() < 0.5 ? 1 : 0, expr: 'happy' }); b.gone = b.cur - 0.75; return; }   // up and away: they become the sky
  if (ev.y < ROOF2 - 5) b.react('shock', 0.3).jump(2420 + r() * 300, ROOF2, { d: 0.9, h: 220, expr: 'determined' });
  else b.react('shock', 0.3);
  b.run(2700 + r() * 380, 0.9 + r() * 0.5, { toY: ROOF2 });
  if (b.cur < tLeap + 0.3) b.idle(tLeap + 0.3 + r() * 0.8 - b.cur, { expr: 'happy' });
  b.run(3240, 0.4 + r() * 0.3).jump(TR[0] + (r() - 0.5) * 380, TR[1], { d: 1.45, h: 150, flip: r() < 0.4 ? 1 : 0, expr: 'happy' })
   .jump(TR[0] + (r() - 0.5) * 300, TR[1], { d: 1.3, h: 1000 + r() * 500, ant: 0.04, flip: r() < 0.5 ? 1 : 0, expr: 'happy' });
  b.gone = b.cur - 0.75;
}
const CLIMB = [0, 1, 2].map(i => { const a = actor({ h: HX * 0.95, x: 1120, y: 1200, t0: tClimb + 0.55 + i * 0.4, style: CLONE }); a.born = a.cur;
  a.climb(ROOF1 - LX * 1.85 + 6, 1.4, { wallX: 1180, groundY: ROOF1 }).jump(1260 + i * 30, ROOF1, { noEvent: true, d: 0.4, ant: 0, h: 50 }).run(1720 - i * 40, 0.75).jump(2450 + i * 90, ROOF2, { d: 0.9, h: 220 });
  outClone(a, 0, rx, null, { y: ROOF2 }); return a; });
const OUT = cloneCascade([pip2, ...CLIMB], outClone, { until: tBoing + 1.0, cap: 46, rand: rx });
for (const e of pip2.events) e.done = e.done || e.t < tTag;                                  // the tag: every tiny bounce still pops one
OUT.push(...cloneCascade([pip2], outClone, { cap: 9, rand: rx }).slice(1));
const outBirths = OUT.filter(a => a.born > tOut).map(a => a.born);

function outsideBg(c, cam, t) {   // screen space: sky, sun, clouds, far city with parallax against the camera
  skyGrad(c, 0, 0, 1080, 1920, P.sky); const px = -(cam.x - 1500) * 0.08, py = -(cam.y - 1200) * 0.06;
  sun(c, 760 + px, 1150 + py, 90, P.sun); clouds(c, -300, 1400, 150 + py, t, { col: P.cloud, seed: 6, n: 6, a: 0.6 });
  skyline(c, -400 + px * 2, 1500, 1700 + py * 2, t, { col: P.city[0], scale: 0.6, seed: 2 }); skyline(c, -400 + px * 3, 1500, 1950 + py * 3, t, { col: P.city[1], scale: 0.8, seed: 5 });
}
function outsideWorld(c, t) {
  facade(c, -900, 1500, ROOF1, 3700, { P, ledgeY: 1200, pipeX: 1180, windows: [{ x: 170, y: 850, w: 260, h: 330, lit: true }, { x: 650, y: 850, w: 260, h: 330, lit: true }, { x: 170, y: 1500, w: 260, h: 330 }, { x: 650, y: 1500, w: 260, h: 330, lit: true }, { x: 170, y: 2150, w: 260, h: 330, lit: true }, { x: 650, y: 2150, w: 260, h: 330 }, { x: 170, y: 2800, w: 260, h: 330 }, { x: 650, y: 2800, w: 260, h: 330, lit: true }] });
  // the open window, crammed with clones
  c.fillStyle = '#3a2c58'; c.fillRect(170, 850, 260, 330); const cr = rng(3); for (let i = 0; i < 9; i++) { const x = 200 + cr() * 200, y = 900 + cr() * 240; c.beginPath(); c.arc(x, y, 34, 0, Math.PI * 2); c.fillStyle = CLONE.headCol; c.fill(); c.lineWidth = 7; c.strokeStyle = CLONE.ink; c.stroke(); c.fillStyle = CLONE.ink; c.fillRect(x + 4, y - 8, 6, 12); c.fillRect(x + 16, y - 8, 6, 12); }
  roof(c, -900, 1800, ROOF1, { P, vents: [400, 900], antenna: 600 });
  c.fillStyle = '#24183e'; c.fillRect(1800, ROOF1, 500, 3500);                                              // the alley
  facade(c, 2300, 3320, ROOF2, 3700, { P, seed: 8, windows: [{ x: 2450, y: 900, w: 240, h: 300, lit: true }, { x: 2900, y: 900, w: 240, h: 300 }, { x: 2450, y: 1600, w: 240, h: 300 }, { x: 2900, y: 1600, w: 240, h: 300, lit: true }, { x: 2450, y: 2300, w: 240, h: 300, lit: true }, { x: 2900, y: 2300, w: 240, h: 300 }] });
  roof(c, 2300, 3320, ROOF2, { P, vents: [2700] });
  c.strokeStyle = '#1b1d2a'; c.lineWidth = 9; c.beginPath(); c.moveTo(1815, ROOF1); c.lineTo(1815, -170); c.moveTo(2405, ROOF2); c.lineTo(2405, 100); c.stroke();
  washLine(c, ZIP[0], ZIP[1], ZIP[2], ZIP[3], t, { sag: 0, n: 8 });
  // the street fair: ground, stalls, bunting, the trampoline
  c.fillStyle = '#3d2b5c'; c.fillRect(3320, TR[1] + 120, 1400, 800); bunting(c, 3330, 4300, TR[1] - 480, t); lightPool(c, TR[0], TR[1] + 100, 700, 200, '255,200,140', 0.35);
  for (const [sx, col] of [[4080, '#ef476f'], [3420, '#06d6a0']]) { c.fillStyle = col; c.fillRect(sx - 90, TR[1] - 120, 180, 240); c.fillStyle = '#fff'; for (let i = 0; i < 4; i++) c.fillRect(sx - 90 + i * 45, TR[1] - 160, 22, 40); }
  const lands = OUT.flatMap(a => a.events.filter(e => e.kind === 'land' && e.y === TR[1]).map(e => e.t)), sink = Math.max(0, ...lands.map(l => Math.exp(-Math.abs(t - l) * 9) * 40));
  trampoline(c, TR[0], TR[1] + 20, 900, sink);
  const J = drawActors(c, stick, t, [...OUT, ...FALL], { only: a => t < tTag || a === pip2 || a.born > tTag });
  for (const a of OUT) if (a.born > tOut) { const k = sg(t, a.born, a.born + 0.3); if (k > 0 && k < 1) { const s = a.at(a.born); popBurst(c, s.x, s.y - HX * 0.5, k, '#ffd166', 0.7); } }
  return J[0];
}

// ------------------------------------------------------------------ SKY: the hook (and the loop's last frame)
const rs = rng(5), SKY = [];
const hero = actor({ h: 560, x: 540, y: 3000, face: 'r', t0: -3 });
hero.act(0.01, (lt, s) => ({ ...s, air: [540, 1000] }), s => ({ ...s, air: [540, 1000] })).skydive(10, { drift: [0, 0], spin: 0.05, expr: 'scared', gaze: [-0.1, 0.5] }); SKY.push(hero);
for (let i = 0; i < 22; i++) { const h = 140 + rs() * 520, a = actor({ h, x: rs() * 1080, y: 9000, t0: -3, style: { ...CLONE, alpha: 0.55 + 0.45 * (h / 660) } });
  const y0 = -300 + rs() * 2300; a.act(0.01, (lt, s) => ({ ...s, air: [s.x, y0] }), s => ({ ...s, air: [s.x, y0] })).skydive(10, { drift: [(rs() - 0.5) * 60, -40 - rs() * 140], spin: (rs() - 0.5) * 3, seed: i, rot0: rs() * 6, expr: rs() < 0.5 ? 'scared' : 'happy' }); a.z = h; SKY.push(a); }
SKY.sort((a, b) => a.h - b.h);
function skyScene(c, tt) {   // screen space; the world scrolls up past the fallers = they are falling
  skyGrad(c, 0, 0, 1080, 1920, P.sky); sun(c, 800, 1500 - tt * 40, 110, P.sun);
  clouds(c, -400, 1500, 2200 - ((tt * 520) % 2600), 0, { col: P.cloud, seed: 3, n: 8, a: 0.75, speed: 0, spread: 2400 });
  skyline(c, -200, 1300, 2650 - tt * 60, tt, { col: P.city[0], scale: 0.7, seed: 12 }); haze(c, 0, 1300, 1080, 620, '255,170,140', 0.35);
  for (const a of SKY.filter(q => q !== hero)) { const s = a.at(tt); stick(c, { h: a.h, t: tt + a.h, ...a.style, ...s, air: [((s.air[0] % 1240) + 1240) % 1240 - 80, ((s.air[1] + 400) % 2500 + 2500) % 2500 - 400] }); }
  const s = hero.at(tt); for (let i = 0; i < 12; i++) { const x = (i * 97 + 30) % 1080, y = ((i * 311 - tt * 2600) % 2200 + 2200) % 2200 - 140; c.fillStyle = 'rgba(255,255,255,0.35)'; c.fillRect(x, y, 5, 140); }
  return stick(c, { h: 560, t: tt, ...s });
}

// ------------------------------------------------------------------ shots, sound
const follow = (a, z, o = {}) => (lt, t) => { const s = a.at(t), hx = s.air ? s.air[0] : s.x, hy = s.air ? s.air[1] : s.y - a.h * 0.55; return { x: hx + (o.dx || 0), y: hy + (o.dy || 0), z, ay: o.ay ?? 0.5, rot: o.rot || 0 }; };
export const { T, setup, duration, events, draw, overlayAt } = episode({
  overlayAt: 99,
  build: ({ shot, sfx, music }) => {
    const base = { noCaption: true, push: 0, vignette: 0.22 };
    const R = (a, b, cam, o = {}) => shot(a, b, (c, t) => roomWorld(c, t, o), { ...base, cam, ...o });
    const O = (a, b, cam, o = {}) => shot(a, b, (c, t) => outsideWorld(c, t), { ...base, cam, bg: (c, t, lt) => outsideBg(c, cam(lt, t), t), ...o });
    // SKY hook 0-3.0, then a rewind to "earlier"
    shot(0, 3.0, () => {}, { ...base, bg: (c, t) => { const J = skyScene(c, t); emote(c, J.head.x + 120, J.head.y - 140, '!', sg(t, 1.6, 1.9)); } });
    shot(3.0, 3.6, () => {}, { ...base, vignette: 0.4, bg: (c, t, lt) => skyScene(c, 3.0 * (1 - lt / 0.6)),
      over: (c, t, lt) => { c.fillStyle = 'rgba(255,255,255,0.10)'; for (let y = (lt * 3000) % 60; y < 1920; y += 60) c.fillRect(0, y, 1080, 10); c.fillStyle = '#fff'; c.globalAlpha = 0.9;
        for (const dx of [0, 70]) { c.beginPath(); c.moveTo(150 + dx, 140); c.lineTo(220 + dx, 100); c.lineTo(220 + dx, 180); c.closePath(); c.fill(); } c.globalAlpha = 1; } });
    // ROOM
    R(3.6, tJump, (lt, t) => camMove(camAt(540, 1260, 1.0), camAt(420, 1300, 1.12), sg(t, 3.6, tJump)), { in: ['flash', 0.25] });
    R(tJump, tLand1 + 0.05, (lt, t) => camMove(camAt(470, 1380, 1.25, { ay: 0.58 }), camAt(470, 1050, 1.25, { ay: 0.5 }), sg(t, tJump, tGrab), ease.out), { in: ['whip', 0.15] });
    R(tLand1 + 0.05, tPlay, (lt, t) => kick(camAt(390, 1320, 1.55), t, tLand1 + 0.1, 12));
    R(tPlay, tFill, (lt, t) => handheld(camAt(500, 1300, 1.2), t, 6), { emotes: (c, t, J) => emote(c, J.head.x + 70, J.head.y - 120, 'idea', sg(t, tPlay + 0.1, tPlay + 0.35) * (t < tPlay + 0.9 ? 1 : 0)) });
    R(tFill, tFreeze - 0.9, (lt, t) => camMove(camAt(500, 1300, 1.2), camAt(540, 1150, 0.86), sg(t, tFill, tFreeze - 0.9)));
    R(tFreeze - 0.9, tSneeze - 0.72, (lt, t) => { const s = pip.at(t); return handheld(camAt(s.x + 30, FY - H0 * 0.8, 2.3), t, 3); }, { emotes: (c, t, J) => emote(c, J.head.x + 90, J.head.y - 60, 'sweat', sg(t, tFreeze, tFreeze + 0.3)) });
    R(tSneeze - 0.72, tSneeze + 0.1, (lt, t) => camMove(camAt(pip.at(t).x + 40, FY - H0 * 0.85, 2.6), camAt(pip.at(t).x + 40, FY - H0 * 0.85, 3.4), sg(t, tSneeze - 0.72, tSneeze), ease.in));
    R(tSneeze + 0.1, tMass, (lt, t) => camAt(540, 1180, 0.86), { in: ['flash', 0.12] });
    R(tMass, tCrawl, (lt, t) => kick(handheld(camAt(540, 1170, 0.84), t, 8), t, tMass + 0.15, 40), { over: (c, t) => impactFrame(c, t, tMass + 0.15, 540, 1100, 0.07) });
    R(tCrawl, tOut, (lt, t) => { const s = pip.at(t); return camAt(s.x + 60, FY - 140, 1.5, { ay: 0.62 }); });
    // OUTSIDE
    O(tOut, tClimb, (lt, t) => camMove(camAt(420, 1000, 0.62), camAt(900, 950, 0.62), sg(t, tOut, tClimb)), { in: ['whip', 0.2] });
    O(tClimb, tRun, (lt, t) => { const s = pip2.at(t); return camAt(1150, (s.air ? s.air[1] : 500) + 80, 0.85, { ay: 0.38, rot: -0.06 }); });
    O(tRun, tEdge, follow(pip2, 0.8, { dx: 120, ay: 0.55 }));
    O(tEdge, tZip, (lt, t) => camAt(1720, 120 - 10, 2.2, { ay: 0.42 }), { in: ['whip', 0.12] });
    O(tZip, tTurn, (lt, t) => { const s = pip2.at(t); return camAt(lerp(1900, 2500, sg(t, tZip, tTurn)), 380, 0.6, { ay: 0.45 }); });
    O(tTurn, tLeap, (lt, t) => camMove(camAt(2700, 420, 0.72), camAt(3000, 420, 0.95), sg(t, tTurn, tLeap)), { emotes: null });
    O(tLeap, tBoing - 0.15, (lt, t) => { const s = pip2.at(t); return camAt(lerp(3300, TR[0], sg(t, tLeap, tBoing)), (s.air ? s.air[1] : s.y) + 120, 0.7, { ay: 0.45 }); },
      { over: (c, t) => { for (let i = 0; i < 14; i++) { const x = (i * 83 + 20) % 1080, y = ((i * 271 + t * 4200) % 2100) - 100; c.fillStyle = 'rgba(255,255,255,0.4)'; c.fillRect(x, 1920 - y, 6, 170); } } });
    O(tBoing - 0.15, tTag, (lt, t) => kick(camMove(camAt(TR[0], TR[1] - 300, 0.85, { ay: 0.7 }), camAt(TR[0], TR[1] - 900, 0.36, { ay: 0.7 }), sg(t, tBoing + 0.1, tTag - 0.2)), t, tBoing, 40),
      { time: slowmo(0.1, 0.35, 0.5), over: (c, t) => impactFrame(c, t, tBoing, 540, 1300, 0.06) });
    O(tTag, END - 0.0, (lt, t) => camAt(TR[0] + 40, TR[1] - 170, 2.0, { ay: 0.5 }), { in: ['whip', 0.12] });
    shot(END, END + 0.75, () => {}, { ...base, bg: (c, t) => skyScene(c, t - (END + 0.75)), in: ['flash', 0.15] });
    // SOUND: music arc, pops on every birth (grouped), boings on his jumps, thumps on landings
    music(0, 'tense'); music(3.0, 'stop'); music(3.62, 'playful'); music(tFreeze - 0.9, 'tense'); music(tFreeze + 0.3, 'stop'); music(tMass, 'hit'); music(tMass + 0.4, 'playful');
    music(tTurn + 0.6, 'tense'); music(tLeap, 'hit'); music(tBoing, 'playful'); music(tTag + 0.4, 'stop'); music(END, 'tense');
    sfx(0.05, 'whoosh', 0.8); sfx(1.5, 'whoosh', 0.6); sfx(3.0, 'rewind', 1.0); sfx(END, 'whoosh', 0.8);
    let last = -1; for (const b of [...births, ...outBirths].sort((x, y) => x - y)) if (b - last > 0.09) { sfx(b, 'pop', b > tMass && b < tMass + 0.6 ? 1.0 : 0.7); last = b; }
    for (const a of [pip, pip2]) for (const e of a.events) { if (e.kind === 'takeoff') sfx(e.t - 0.02, 'boing', 0.6); if (e.kind === 'land') sfx(e.t, 'thump', 0.6); if (e.kind === 'skid') sfx(e.t - 0.5, 'skid', 0.9); }
    sfx(tFreeze, 'tick', 0.4); sfx(tFreeze + 0.6, 'tick', 0.4); sfx(tSneeze - 0.1, 'whoosh', 0.5); sfx(tMass + 0.15, 'bang', 1.0); sfx(tMass + 0.2, 'cheer', 0.8);
    sfx(tOut, 'creak', 0.8); sfx(tOut + 0.2, 'whoosh', 0.7); sfx(tZip, 'chain', 0.6); sfx(tZip + 0.1, 'whoosh', 0.6); sfx(tLeap + 0.2, 'whoosh', 0.9); sfx(tBoing, 'boing', 1.0); sfx(tBoing + 0.15, 'cheer', 0.7); sfx(tTurn + 0.3, 'drum', 0.5);
    return END + 0.75;
  },
});
export const _times = { tJump, tGrab, tLand1, tPlay, tFill, tFreeze, tSneeze, tMass, tCrawl, tOut, tClimb, tRun, tEdge, tZip, tTurn, tLeap, tBoing, tTag, END };
export const _counts = () => ({ room: ROOM.length, out: OUT.length });
