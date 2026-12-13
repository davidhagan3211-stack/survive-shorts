// Operation Mincemeat (1943), Minute Mayhem history episode 55. Built to STYLE_GUIDE section 9 (turned poses, interaction,
// full-body acting, two shots inside the setting, story-only jokes, one label at a time, motivated transitions, Mayhem Meter on
// three beats only). Plan: channel2/stories/operation_mincemeat_1943_ep55/SCRIPT_STORYBOARD.md. Facts: FACTS_operation_mincemeat_1943_ep55.md.
import { INK, PAL, LINE, stroke, fillStroke, rng, caption, mayhemMeter } from '../engine/style.js';
import { person } from '../engine/character.js';
import { projector, pathOf, sea, land, coast } from '../engine/map.js';
import { clamp, lerp, ease, seg, walk, run, shake, burst, wash, vignette, dust, speedLines } from '../engine/kit.js';
import { cached, motes, cloud } from '../engine/sets.js';
import { umbrella } from '../engine/pastry.js';
import * as M from '../engine/mincemeat.js';
const { CAST, who, rr, ell, poly, ln, txt } = M;

export const WORLD = '10m';
const W = 1080, H = 1920, u = 1;
let WORDS = [], CAPS = [], GRAIN, EU = [], END = 0;
const SHOTS = [], SFX = [], METER = [];
const KEY = /^(1943|dead|fool|hitler|montagu|cholmondeley|martin|pam|mi5|overdue|chained|briefcase|greece|submarine|fisherman|germans|believed|sicily|fewer|swallowed|sinker|glyndwr|michael|secret|fifty|fooled|thirtieth)$/i;
const norm = w => w.toLowerCase().replace(/[^a-z0-9-]/g, '');
export const T = (w, after = 0) => { const x = WORDS.find(k => k.s >= after - 1e-3 && norm(k.w) === w); if (!x) throw new Error('no word ' + w + ' after ' + after); return x.s; };

export function setup(data) {
  WORDS = data.words; const topo = window.topojson, w = data.world;
  EU = topo.feature(w, w.objects.countries).features;
  GRAIN = cached('grain', W, H, g => { const img = g.createImageData(W, H), r = rng(11); for (let i = 0; i < img.data.length; i += 4) { const v = r() * 255; img.data[i] = img.data[i + 1] = img.data[i + 2] = v; img.data[i + 3] = 12; } g.putImageData(img, 0, 0); });
  let cur = []; const flush = () => { if (cur.length) CAPS.push({ s: cur[0].s, words: cur.map(x => x.w.replace(/[^\w,'-]/g, '').toUpperCase()) }); cur = []; };
  WORDS.forEach(x => { cur.push(x); if (x.end || x.comma || cur.length === 3 || (cur.length === 2 && x.w.length > 8)) flush(); }); flush();
  CAPS.forEach((cp, i) => cp.e = i + 1 < CAPS.length ? Math.min(CAPS[i + 1].s, cp.s + 2.2) : cp.s + 1.2);
}

// ------------------------------------------------------------------ small helpers
const badge = (c, text, x, y, col = PAL.teal, k = 1) => { c.save(); c.globalAlpha = clamp(k * 4); c.font = '900 32px "Inter", sans-serif'; const w = c.measureText(text).width + 40; c.beginPath(); c.roundRect(x - w / 2, y - 30, w, 60, 30); fillStroke(c, u, col, 5); c.fillStyle = '#fff6df'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(text, x, y + 2); c.restore(); };
const sfx = (t, k, g = 1) => SFX.push([+t.toFixed(3), k, g]);
const shot = (a, b, f) => SHOTS.push({ a, b, f });
const C = CAST;
const P = (c, def, o) => who(c, { ...def, ...o });
const sq = (t, a, b) => ease.io(seg(t, a, b));
const ZOOM = (c, cx, cy, z) => { c.translate(cx, cy); c.scale(z, z); c.translate(-cx, -cy); };
function sparkle(c, x, y, s, t) { c.save(); c.translate(x, y); c.rotate(t * 2); c.beginPath(); for (let i = 0; i < 8; i++) { const r = i % 2 ? 5 * s : 18 * s, a = i * Math.PI / 4; c.lineTo(Math.cos(a) * r, Math.sin(a) * r); } c.closePath(); fillStroke(c, u, '#fff2a8', 2.5); c.restore(); }
function steamPuff(c, x, y, t, n = 5, size = 40) { const r = rng(7); for (let i = 0; i < n; i++) { const k = (t * 0.5 + i / n) % 1; c.beginPath(); c.arc(x + Math.sin(k * 6 + i) * 26 + r() * 10, y - k * 220, size * (0.5 + k), 0, 7); c.fillStyle = `rgba(240,244,248,${0.65 * (1 - k)})`; c.fill(); } }
function pool(c, t, x, y, s = 1, who_ = C.TYPIST, flip = false, seed = 0) {      // a typist at her desk, busy
  c.save(); c.translate(x, y); c.scale(s, s);
  P(c, who_, { x: 0, y: -30, h: 300, turn: 0.8, flip, expr: 'calm', pose: { lean: 0.06, armL: [0.9 + Math.sin(t * 14 + seed) * 0.12, 0.9], armR: [1.0 + Math.cos(t * 12 + seed) * 0.12, 0.8] } });
  rr(c, -130, -30, 260, 22, 4, '#a87a4a', 5); ln(c, -110, -8, -110, 80, 6); ln(c, 110, -8, 110, 80, 6); M.typewriter(c, 30 * (flip ? -1 : 1), -34, 0.7, t, Math.abs(Math.sin(t * 14 + seed))); c.restore(); }
function desk(c, x, y, w, col = '#a87a4a') { rr(c, x - w / 2, y, w, 34, 6, col, 6); ln(c, x - w / 2 + 30, y + 34, x - w / 2 + 30, y + 190, 8); ln(c, x + w / 2 - 30, y + 34, x + w / 2 - 30, y + 190, 8); }
const hold = (c, a, b, cx) => 0;
function cobwebs(c, t, lt) {   // gag for "secret for over fifty years": webs and dust gather, a calendar flips fast, a spider drops
  const k = clamp(lt / 1.6);
  c.save(); c.globalAlpha = 0.85 * k; for (const [x, y, d] of [[350, 960, 1], [730, 960, -1]]) { for (let i = 0; i < 4; i++) ln(c, x, y, x + d * 140 * Math.cos(i * 0.4), y + 140 * Math.sin(i * 0.4 + 0.1) * 1.1, 2.5, '#f2f2f2'); for (let r = 1; r < 4; r++) { c.beginPath(); for (let i = 0; i < 4; i++) c.lineTo(x + d * 40 * r * Math.cos(i * 0.4), y + 40 * r * Math.sin(i * 0.4 + 0.1) * 1.1); stroke(c, u, 2, '#f2f2f2'); } } c.restore();
  const sy = 700 + ease.out(k) * 240; ln(c, 350, 960, 350, sy, 2, '#f2f2f2'); ell(c, 350, sy + 10, 12, 10, '#2a2a30', 3);
  c.save(); c.translate(900, 560); c.rotate(0.05); rr(c, -80, -90, 160, 180, 10, '#fffaf0', 6); rr(c, -80, -90, 160, 44, 8, '#c8323a', 6); const yr = 1943 + Math.floor(k * 54); txt(c, String(yr), 0, 10, 44, '#2c3d6b', {}); const fl = (t * 9) % 1; c.save(); c.translate(0, -44); c.scale(1, 1 - fl); rr(c, -76, 0, 152, 100, 6, '#f6f1e6', 4); c.restore(); c.restore();
  for (let i = 0; i < 14; i++) { const x = 300 + ((i * 97) % 480), y = 880 + ((t * 70 + i * 53) % 560); ell(c, x, y, 5, 5, 'rgba(200,190,170,0.8)', 0); }
}

// ------------------------------------------------------------------ 1: THE HOOK (also the loop): the canister, mid-heave
function dock(c, t, lt) {
  c.drawImage(M.basement(), 0, 0);
  steamPuff(c, 130, 300, t, 5, 36); steamPuff(c, 770, 290, t + 1.3, 4, 32);
  const sw = Math.sin(t * 3.2) * 0.22; M.bulb(c, 540, 0, 330, sw, 1);
  // rats scatter along the back wall of the floor, away from the commotion
  for (let i = 0; i < 4; i++) { const k = t * 360 - i * 90; M.rat(c, 520 + k * (i % 2 ? 1 : -1.2) + (i % 2 ? 0 : 120), 1100 + i * 18, 0.9, t + i, i % 2 ? 1 : -1); }
  // far helper: a clerk with a clipboard watches from the back, aghast
  P(c, C.CLERKM, { x: 900, y: 1130, h: 300, turn: 0.7, flip: true, expr: 'gasp', pose: { armL: [0.3, 1.3], armR: [1.2, 0.8] } });
  const trip = Math.sin(clamp(lt / 1.6) * Math.PI), wob = Math.sin(t * 7) * 0.05 + trip * 0.12;
  M.canister(c, 880, 1215, 1.25, 0);
  M.lidDisc(c, 520 + Math.sin(t * 6) * 14, 1432, 0.75, 1.2 + Math.sin(t * 4) * 0.5);
  // trestle under the canister
  poly(c, [[620, 1340], [580, 1500], [640, 1500], [680, 1340]], '#7a5534', 6); poly(c, [[930, 1340], [970, 1500], [910, 1500], [880, 1340]], '#7a5534', 6);
  // the stretcher between the two officers, both in profile, one stumbling on the lid
  const fx = 360 + Math.min(1, lt / 2.8) * 30;
  c.save(); c.translate(fx, 1230 - trip * 30); M.stretcher(c, 0, 0, 500, 0.95, wob); c.restore();
  const m = { ...C.MONTAGU }, ch = { ...C.CHOL };
  P(c, m, { x: fx - 230, y: 1500, h: 700, turn: 1, expr: lt > 1.2 ? 'panic' : 'gasp', gaze: [0.5, 0.2], pose: { lean: -0.1 - trip * 0.1, armL: [-0.1, 0], armR: [1.1, 0.5], legL: [0.3, 0.1], legR: [-0.3, 0.1] } });
  P(c, ch, { x: fx + 215, y: 1520, h: 520, turn: 1, expr: 'shocked', gaze: [0.6, 0.6], pose: { lean: 0.16 + trip * 0.45, armL: [0.0, 0], armR: [1.2 + trip * 0.4, 0.5], legL: [0.8 * trip + 0.1, 0.4], legR: [-0.5, 0.4] } });
  // foreground crates frame the shot
  rr(c, -30, 1580, 300, 210, 6, '#8a6a46', 7); ln(c, -30, 1650, 270, 1650, 5); ln(c, 120, 1580, 120, 1790, 5); rr(c, 820, 1640, 300, 200, 6, '#7a5a3a', 7); ln(c, 820, 1710, 1120, 1710, 5); txt(c, 'FRAGILE', 970, 1762, 38, '#7a2a2a', { rot: -0.05 });
  if (lt > 1.0 && lt < 1.7) burst(c, u, 520, 1380, 70, seg(lt, 1.0, 1.7), PAL.mustard, 9);
}

function buildShots() {
  const tNames1 = T('ewen'), tMont = T('montagu'), tAnd = T('and', 6.8), tChol = T('cholmondeley'), tInv = T('invented'), tMaj = T('major'), tMart = T('martin');
  const tThey = T('they', 12), tPam = T('pam'), tHer = T('her'), tMI5 = T('mi5'), tThey2 = T('they', 17), tLove = T('love'), tThe = T('theatre'), tOver = T('overdue'), tBank = T('bank'), tLet2 = T('letter', 21);
  const tThen = T('then', 22), tChain = T('chained'), tBrief = T('briefcase'), tFull = T('full'), tPlans = T('plans'), tGreece = T('greece');
  const tOn = T('on', 27), tApril = T('april'), tSub = T('submarine'), tSlip = T('slipped'), tInto = T('into'), tSpain = T('spain');
  const tA = T('a', 31.5), tFish = T('fisherman'), tFound = T('found'), tThe2 = T('the', 33), tPap = T('papers'), tReach = T('reached'), tGer = T('germans');
  const tHit = T('hitler', 36), tBel = T('believed'), tHe = T('he', 37), tTroops = T('troops'), tGr2 = T('greece', 38);
  const tIn = T('in', 39), tJuly = T('july'), tAllies = T('allies'), tLanded = T('landed'), tSic = T('sicily'), tFirst = T('first'), tWeek = T('week'), tFew = T('fewer'), tFeared = T('feared');
  const tMsg = T('message'), tChur = T('churchill'), tSwal = T('swallowed'), tRod = T('rod'), tLine = T('line'), tSink = T('sinker');
  const tAnd2 = T('and', 50), tName = T('name'), tGly = T('glyndwr'), tMich = T('michael'), tSecret = T('secret'), tFifty = T('fifty'), tYears = T('years'), tSo = T('so'), tFooled = T('fooled'), tHit2 = T('hitler', 59);
  END = WORDS[WORDS.length - 1].e + 1.0;
  const LASTF = END - 0.7;

  // 1 HOOK (0-3.0): dock basement, two officers in profile heave a blanket-wrapped dead man toward a tin canister; one trips on the lid.
  shot(0, T('man'), (c, t, lt) => { dock(c, t, lt); });
  sfx(0.05, 'clonk', 0.8); sfx(0.5, 'skid', 0.5); sfx(1.1, 'boing', 0.6); sfx(1.4, 'thump', 0.8);
  METER.push([]);

  // 2 (3.0-4.8) "to fool Hitler": the lid is clamped; the clang shakes a silhouette poster of the target off its nail.
  shot(T('man'), tNames1 - 0.0 > 0 ? T('two') : 0, (c, t, lt) => {
    c.drawImage(M.basement(), 0, 0); ZOOM(c, 700, 1000, 1.5);
    const clang = seg(t, tHit - 0.2, tHit + 0.1), shk = M.stampMark ? shake(t, 8 * (1 - seg(t, tHit, tHit + 0.5)) * (clang > 0 ? 1 : 0), 50) : [0, 0]; c.translate(shk[0], shk[1]);
    // the poster on the wall: a dark silhouette in a frame, dropping crooked
    c.save(); c.translate(430, 520); c.rotate(-0.1 * ease.back(clang) + Math.sin(t * 3) * 0.01); rr(c, -120, -150, 240, 300, 8, '#f1e6c8', 7); c.beginPath(); c.rect(-96, -126, 192, 252); c.fillStyle = '#c9b48a'; c.fill();
    c.fillStyle = '#1a1a22'; c.beginPath(); c.ellipse(0, -30, 44, 52, 0, 0, 7); c.fill(); c.beginPath(); c.moveTo(-80, 126); c.quadraticCurveTo(-70, 40, 0, 30); c.quadraticCurveTo(70, 40, 80, 126); c.fill(); rr(c, -34, -88, 68, 22, 5, '#1a1a22', 0); rr(c, -14, -6, 28, 9, 3, '#c9b48a', 0); txt(c, '?', 0, 90, 70, '#ef5b4c', { out: 8 }); c.restore();
    ln(c, 430, 340, 430, 372, 4);
    M.canister(c, 800, 1180, 1.3, ease.out(seg(t, T('man') + 0.2, tHit - 0.1)));
    const mal = Math.max(0, Math.sin((t - T('dead')) * 12)) * seg(t, T('dead'), tHit);
    P(c, C.CHOL, { x: 470, y: 1500, h: 560, turn: 0.55, expr: clang > 0 ? 'gasp' : 'furious', pose: { lean: 0.1, armL: [0, 0], armR: [1.6 + mal * 0.5, 0.4] } });
    c.save(); c.translate(560, 1210); c.rotate(-0.4 + mal * 0.7); ln(c, 0, 0, 0, 90, 11, '#7a5534'); rr(c, -30, -40, 70, 44, 8, '#8a8f98', 5); c.restore();
    P(c, C.MONTAGU, { x: 180, y: 1520, h: 760, turn: 0.45, flip: false, expr: clang > 0.5 ? 'shocked' : 'deadpan', pose: { lean: 0.04 + clang * 0.05, armL: [0.1, 0], armR: [2.3 * clang + 0.6 * (1 - clang), 0.7] } });
    if (clang > 0 && clang < 1) burst(c, u, 640, 1170, 90, clang, PAL.mustard, 10);
    steamPuff(c, 130, 700, t, 4, 30);
  });
  sfx(T('dead'), 'clink', 0.5); sfx(T('dead') + 0.3, 'clink', 0.5); sfx(tHit - 0.15, 'clonk', 1.0); sfx(tHit, 'bang', 0.5);

  // 3 (4.8-8.4) WAR-ROOM, camera inside: typewriters and a tea trolley in the foreground, clerks racing across; the officers at the board.
  shot(T('two'), tInv, (c, t, lt) => {
    c.drawImage(M.warRoom(), 0, 0); const sw = sq(t, T('two'), tInv);
    ZOOM(c, 540, 900, lerp(1.0, 1.12, sw));
    M.blackboard(c, 540, 560, 520, 330, ch => { ch.font = ''; txt(ch, 'OPERATION', 540, 470, 56, 'rgba(246,241,230,0.9)', {}); txt(ch, 'MINCEMEAT?', 540, 540, 56, 'rgba(246,241,230,0.9)', {}); M.chalkStick(ch); ch.beginPath(); ch.moveTo(380, 620); ch.lineTo(700, 610); ch.stroke(); });
    pool(c, t, 150, 1130, 0.9, C.TYPIST, false, 1); pool(c, t, 920, 1140, 0.9, C.CLERK, true, 3);
    // officers at the board: three-quarter, facing each other and the board
    const a = Math.sin(t * 5) * 0.05;
    P(c, C.MONTAGU, { x: 400, y: 1350, h: 700, turn: 0.55, expr: 'proud', gaze: [0.4, -0.3], pose: { lean: 0.03, armL: [0.1, 0], armR: [2.6 + a, 0.2] } });
    P(c, C.CHOL, { x: 700, y: 1360, h: 520, turn: 0.55, flip: true, expr: 'smug', gaze: [-0.4, -0.3], pose: { lean: -0.03, armL: [0.1, 0], armR: [2.2 + a, 0.2] } });
    // foreground: desk with typewriters, a runner with papers, the tea trolley rushing through
    desk(c, 330, 1620, 620); M.typewriter(c, 200, 1625, 1.2, t, Math.abs(Math.sin(t * 13))); M.typewriter(c, 450, 1625, 1.2, t, Math.abs(Math.sin(t * 11)));
    const run1 = ease.io(seg(t, T('two') + 0.1, tMont + 0.9)); const rx = lerp(-300, 1500, run1), wk = walk(t * 2.4, 1.2);
    P(c, C.CLERKM, { x: rx, y: 1840, h: 560, turn: 1, expr: 'panic', pose: { ...wk, lean: 0.15, armL: [0.9, -0.2], armR: [0.5, 0.9] } });
    for (let i = 0; i < 4; i++) M.paper(c, rx - 70 - i * 60, 1560 - Math.abs(Math.sin(t * 8 + i)) * 30 + i * 40, 52, 40, Math.sin(t * 5 + i), 2);
    M.teaTrolley(c, lerp(1500, -400, sq(t, tMont + 0.5, tInv)), 1860, 1.3, t * 0.8);
    if (t > tMont - 0.1 && t < tChol - 0.2) badge(c, 'EWEN MONTAGU', 540, 340, '#2c3d6b', seg(t, tMont - 0.1, tMont + 0.1));
    if (t >= tChol - 0.2) badge(c, 'CHARLES CHOLMONDELEY', 540, 340, '#7a2a2a', seg(t, tChol - 0.2, tChol));
  });
  sfx(T('two') + 0.2, 'whoosh', 0.5); for (let i = 0; i < 6; i++) sfx(T('two') + i * 0.5, 'tick', 0.3); sfx(tMont + 0.6, 'whoosh', 0.5); sfx(tMont, 'ding', 0.3); sfx(tChol - 0.2, 'ding', 0.3);

  // 4 (8.4-12.9) the chalk figure: Montagu draws the moustache with ceremony; MAJOR WILLIAM MARTIN appears, letter by letter.
  shot(tInv, tThey, (c, t, lt) => {
    c.drawImage(M.warRoom(), -120, 0); wash(c, '#c8642a', 0.28); ZOOM(c, 540, 720, lerp(1.35, 1.6, sq(t, tInv, tThey)));
    const arg = seg(t, tMaj + 0.3, tMart + 1.3), argA = Math.abs(Math.sin(arg * Math.PI * 3)) * (arg > 0 && arg < 1 ? 1 : 0), wk = seg(t, tMart + 0.6, tMart + 1.0) * (1 - seg(t, tMart + 1.0, tMart + 1.4));
    const fig = seg(t, tInv + 0.3, T('officer') + 0.6), cap = seg(t, T('royal'), T('marines') + 0.5), mo = seg(t, tMaj - 0.5, tMaj + 0.3), name = seg(t, tMaj, tMart + 0.6);
    M.blackboard(c, 540, 640, 640, 560, ch => { M.chalkStick(ch);
      if (fig > 0) { ch.beginPath(); ch.arc(540, 600, 70 * Math.min(1, fig * 2), 0, 7); ch.stroke(); ch.beginPath(); ch.moveTo(540, 670); ch.lineTo(540, 790 * Math.min(1, fig) + 0 * 1); ch.stroke(); if (fig > 0.5) { ch.beginPath(); ch.moveTo(460, 720); ch.lineTo(620, 720); ch.moveTo(540, 790); ch.lineTo(470, 880); ch.moveTo(540, 790); ch.lineTo(610, 880); ch.stroke(); } if (fig > 0.8) { ch.beginPath(); ch.arc(515, 590, 6, 0, 7); ch.stroke(); if (wk > 0) { ch.beginPath(); ch.moveTo(550, 590); ch.lineTo(580, 590); ch.stroke(); } else { ch.beginPath(); ch.arc(565, 590, 6, 0, 7); ch.stroke(); } } }
      if (cap > 0) { ch.save(); ch.translate(wk * 30, -wk * 30); ch.rotate(wk * 0.25); ch.beginPath(); ch.ellipse(540, 540, 84, 24, 0, Math.PI, 0); ch.stroke(); ch.beginPath(); ch.moveTo(470, 540); ch.lineTo(610, 540); ch.lineTo(650, 552); ch.stroke(); ch.restore(); }
      if (mo > 0) { ch.lineWidth = 9; const mw = 40 + 70 * argA; ch.beginPath(); ch.moveTo(540 - mw, 636 + argA * 10); ch.quadraticCurveTo(540 - 10, 620 - argA * 14, 540, 636); ch.quadraticCurveTo(540 + 10, 620 - argA * 14, 540 + mw, 636 + argA * 10); ch.stroke(); ch.lineWidth = 6; }
    });
    // chalk caption written letter by letter
    { const full = 'MAJOR WILLIAM MARTIN', n = Math.floor(full.length * seg(t, tMaj, tMart + 0.5)); if (n > 0) { txt(c, full.slice(0, n), 540, 880, 42, '#f6f1e6', {}); } }
    // Montagu flourishes the chalk (profile), Cholmondeley admires with folded arms (three-quarter, other side)
    const flo = Math.sin(t * 9) * 0.25 * seg(t, tMaj - 0.5, tMaj + 0.4) * (1 - seg(t, tMaj + 0.6, tMaj + 0.9));
    P(c, C.MONTAGU, { x: 230, y: 1470, h: 760, turn: 1, expr: argA > 0.3 ? 'furious' : 'proud', gaze: [0.5, -0.5], pose: { lean: 0.05 + argA * 0.08, armL: [0.1, 0], armR: [2.4 + flo + argA * 0.5, 0.3 + flo], tilt: -0.05 } });
    P(c, C.CHOL, { x: 860, y: 1480, h: 560, turn: 1, flip: true, expr: argA > 0.3 ? 'furious' : (tMaj > t ? 'smug' : 'laughing'), gaze: [-0.5, -0.4], pose: { lean: -0.04 - argA * 0.08, armL: [1.0, 1.7], armR: [2.2 + argA * 0.6, 0.5] } });
    if (argA > 0.4) { txt(c, '!?', 540, 400, 90, '#ef5b4c', { out: 14, rot: Math.sin(t * 20) * 0.1 }); }
    // foreground: a typist's wheeled chair and a paper stack sliding past
    rr(c, -40, 1700, 380, 60, 14, '#3f6b4a', 7); ln(c, 150, 1760, 150, 1850, 8); M.paper(c, 100, 1690, 180, 20, 0, 0);
    if (mo > 0 && mo < 1) sparkle(c, 560, 700, 1.4, t); if (cap > 0 && cap < 1) sparkle(c, 700, 560, 1.0, t + 1);
  });
  sfx(tInv + 0.5, 'tick', 0.5); sfx(T('royal'), 'tick', 0.4); sfx(tMaj - 0.4, 'whoosh', 0.4); sfx(tMaj, 'ding', 0.4); sfx(tMart + 0.3, 'harp', 0.3);

  // 5 (12.9-15.3) "a fiancée called Pam": the photo is pinned beside the chalk man; a typist waves from the back.
  shot(tThey, tHer, (c, t, lt) => {
    c.drawImage(M.warRoom(), -300, 0); wash(c, '#7a2a5a', 0.3); ZOOM(c, 600, 750, lerp(1.35, 1.2, sq(t, tThey, tHer)));
    M.blackboard(c, 470, 650, 560, 520, ch => { M.chalkStick(ch); ch.beginPath(); ch.arc(400, 620, 60, 0, 7); ch.stroke(); ch.moveTo(400, 680); ch.lineTo(400, 810); ch.moveTo(330, 720); ch.lineTo(470, 720); ch.moveTo(400, 810); ch.lineTo(340, 890); ch.moveTo(400, 810); ch.lineTo(460, 890); ch.stroke(); ch.beginPath(); ch.ellipse(400, 560, 70, 20, 0, Math.PI, 0); ch.stroke();
      const hr = seg(t, T('fiance') + 0.3, tPam + 0.4); ch.strokeStyle = 'rgba(239,91,76,0.95)'; ch.lineWidth = 8; ch.beginPath(); ch.moveTo(570, 600); ch.bezierCurveTo(540, 560, 590, 520, 600, 560 + (1 - hr) * 0); ch.bezierCurveTo(610, 520, 660, 560, 630, 600 + 0); if (hr > 0) ch.stroke(); });
    const pin = ease.back(seg(t, T('fiance') + 0.1, tPam + 0.1)), swing = Math.sin((t - tPam) * 6) * 0.05;
    c.save(); c.translate(620, 640 - (1 - pin) * 180); c.rotate(0.06 + swing); rr(c, -80, -100, 160, 200, 6, '#fffaf0', 6); c.fillStyle = '#c9b48a'; c.fillRect(-64, -84, 128, 140);
    P(c, { ...C.TYPIST, hat: null, gear: ['bun'] }, { x: 0, y: 52, h: 180, expr: 'smug', pose: {} }); txt(c, 'PAM', 0, 82, 28, '#7a2a2a', {}); ell(c, 0, -108, 10, 10, '#ef5b4c', 3); c.restore();
    P(c, C.MONTAGU, { x: 180, y: 1480, h: 780, turn: 0.55, expr: 'proud', gaze: [0.5, -0.4], pose: { lean: 0.03, armL: [0.1, 0], armR: [2.9 * Math.max(pin, 0.2) , 0.3] } });
    P(c, C.CHOL, { x: 900, y: 1500, h: 560, turn: 0.55, flip: true, expr: 'laughing', pose: { lean: -0.04 + Math.sin(t * 9) * 0.02, armL: [0.1, 0], armR: [1.0, 1.6] } });
    // typing pool in the back: Pam's real face waves sheepishly
    const wave = seg(t, tPam, tPam + 0.3); pool(c, t, 540, 1260, 0.75, C.TYPIST, false, 5); P(c, C.CLERK, { x: 800, y: 1250, h: 400, turn: 0.35, flip: true, expr: 'sheepish', gaze: [-0.5, -0.2], pose: { armR: [2.5 + Math.sin(t * 10) * 0.3, 0.2], armL: [0.2, 0] } });
    desk(c, 600, 1560, 760, '#a87a4a'); M.paper(c, 380, 1550, 120, 14, 0, 0); void wave;
  });
  sfx(T('fiance') + 0.1, 'pop', 0.6); sfx(tPam, 'ding', 0.5); sfx(tPam + 0.4, 'harp', 0.3);
  METER.push([tPam - 0.3, tPam + 1.7, 3]);

  // 6 (15.3-18.0) "Her photo was really an MI5 clerk": Montagu does a triple take between photo and clerk. Badge FACT.
  shot(tHer, tThey2, (c, t, lt) => {
    c.drawImage(M.warRoom(), -200, 0); ZOOM(c, 540, 1000, 1.12);
    const step = sq(t, tHer + 0.2, tMI5 - 0.2), tk = seg(t, tMI5 - 0.3, tMI5 + 0.3), look = Math.floor((t - tHer) * 2.2) % 2;
    pool(c, t, 150, 1090, 0.7, C.TYPIST, false, 2);
    // the clerk steps forward holding the photo beside her face
    const cx = lerp(760, 640, step);
    P(c, C.CLERK, { x: cx, y: 1500, h: 760, turn: 0.55, flip: true, expr: tk > 0.5 ? 'proud' : 'sheepish', gaze: [-0.4, 0], pose: { lean: -0.02, armL: [0.1, 0], armR: [2.4, 1.0] } });
    c.save(); c.translate(cx - 150, 900); c.rotate(-0.1 + Math.sin(t * 4) * 0.02); rr(c, -75, -95, 150, 190, 6, '#fffaf0', 6); c.fillStyle = '#c9b48a'; c.fillRect(-60, -80, 120, 130); P(c, { ...C.TYPIST, hat: null }, { x: 0, y: 50, h: 170, expr: 'smug', pose: {} }); c.restore();
    // Montagu, in profile, looks photo-clerk-photo-clerk (head tilts) and recoils at the end
    const rec = seg(t, tMI5 + 0.5, tMI5 + 0.9);
    P(c, C.MONTAGU, { x: 300 - rec * 40, y: 1500, h: 780, turn: 1, expr: rec > 0 ? 'shocked' : 'deadpan', gaze: [look ? 0.7 : 0.3, 0], pose: { lean: -0.05 - rec * 0.15, tilt: Math.sin((t - tHer) * 4.4) * 0.12, armL: [0.1, 0], armR: [0.9 + rec * 1.4, 0.8] } });
    P(c, C.CHOL, { x: 540, y: 1560, h: 480, turn: 0.8, flip: true, expr: 'laughing', pose: { lean: Math.sin(t * 12) * 0.04, armL: [0.4, 1.6], armR: [0.3, 1.5] } });
    desk(c, 560, 1700, 900); M.paper(c, 300, 1690, 140, 14, 0.1, 0);
    // the sneeze: papers burst from the typist at the back as the shot ends
    const sn = seg(t, tThey2 - 0.5, tThey2 - 0.05); if (sn > 0) { for (let i = 0; i < 9; i++) M.paper(c, 150 + sn * (200 + i * 90), 1010 - Math.sin(sn * 3 + i) * 120 + i * 20, 70, 52, sn * 6 + i, 2); }
    if (t > tMI5 - 0.1 && t < tThey2 + 0.0) badge(c, 'FACT: PHOTO = MI5 CLERK JEAN LESLIE', 540, 340, '#2c3d6b', seg(t, tMI5 - 0.1, tMI5 + 0.1));
  });
  sfx(tHer + 0.3, 'tick', 0.4); sfx(tMI5 + 0.45, 'boing', 0.7); sfx(tMI5 + 0.5, 'pop', 0.6); sfx(tThey2 - 0.45, 'whoosh', 0.6);

  // 7 (18.0-20.5) over Montagu's shoulder: letters aged in a teacup, ticket stubs stamped; stubs fly in from the sneeze.
  shot(tThey2, tOver - 0.5, (c, t, lt) => {
    c.drawImage(M.basement(), -100, -60); wash(c, '#e8a43a', 0.18); ZOOM(c, 600, 1050, 1.1 + lt * 0.02);
    desk(c, 640, 1250, 1000, '#a87a4a');
    // the teacup: letters dunked, then pegged to dry on a string
    const dunk = Math.max(0, Math.sin((t - tLove) * 4.5)) * seg(t, tLove - 0.3, tThe - 0.1);
    M.teacup(c, 780, 1260, 1.3, 1, t); M.paper(c, 780, 1130 + dunk * 110, 110, 80, 0.2, 3, '#e8d3a0');
    ln(c, 100, 460, 1100, 540, 4); for (let i = 0; i < 5; i++) { const x = 250 + i * 160; ln(c, x, 470 + i * 15, x, 500 + i * 15, 3); M.paper(c, x, 560 + i * 15 + (i > seg(t, tLove, tThe) * 5 ? 0 : 0), 90, 110, Math.sin(t * 2 + i) * 0.05, 3, i < 2 + seg(t, tLove, tThe) * 3 ? '#e8d3a0' : '#f6f1e6'); }
    for (let i = 0; i < 6; i++) { const k = seg(t, tThey2 - 0.1 + i * 0.05, tLove + 0.6); M.paper(c, lerp(-100, 300 + i * 90, ease.out(k)), lerp(200, 1215, ease.in(k)) - Math.abs(Math.sin(t * 6 + i)) * 20, 52, 34, i + t * 2 * (1 - k), 0, '#f2d27a'); }
    P(c, C.CHOL, { x: 800, y: 1480, h: 600, turn: 0.55, flip: true, expr: 'smug', gaze: [-0.4, 0.5], pose: { lean: 0.08 + dunk * 0.06, armL: [0.3, 0.2], armR: [1.2 + dunk * 0.5, 0.7] } });
    // Montagu from behind in the foreground, stamping a stub
    const st = Math.max(0, Math.sin((t - tThe) * 7)) * seg(t, tThe - 0.1, tOver - 0.6);
    P(c, C.MONTAGU, { back: true, x: 220, y: 2020, h: 1500, expr: 'neutral', pose: { lean: 0.02 + st * 0.03, armL: [0.2, 0.1], armR: [2.0 + st * 0.2, 0.3] } });
    M.stampTool(c, 560, 1180, 1.3, 1 - st); M.paper(c, 560, 1235, 100, 70, 0.1, 2, '#f2d27a');
    if (st > 0.8) burst(c, u, 560, 1215, 60, 0.3, PAL.mustard, 8);
  });
  sfx(tThey2 + 0.1, 'whoosh', 0.5); for (let i = 0; i < 3; i++) sfx(tLove + 0.3 + i * 0.7, 'splash', 0.25); for (let i = 0; i < 3; i++) sfx(tThe + 0.1 + i * 0.4, 'stamp', 0.3);

  // 8 (20.5-22.7) the bank letter: OVERDUE stamped, then again, then once more; the ink blot lands on Montagu's nose.
  shot(tOver - 0.5, tThen, (c, t, lt) => {
    c.drawImage(M.basement(), -500, 0); wash(c, '#2a6a8a', 0.3); ZOOM(c, 540, 1000, 1.18);
    desk(c, 560, 1330, 1000, '#a87a4a');
    const n = (t > tOver) + (t > tBank + 0.1) + (t > tLet2 - 0.05);
    // the letter: a big sheet with a bank crest and a red OVERDUE stamp piling up
    c.save(); c.translate(540, 1180); c.rotate(-0.04); rr(c, -230, -170, 460, 330, 6, '#fffaf0', 7); txt(c, 'BANK LETTER', 0, -120, 34, '#4a4a55', {}); for (let i = 0; i < 3; i++) ln(c, -180, -70 + i * 36, 140 - i * 40, -70 + i * 36, 4, 'rgba(31,35,64,0.4)');
    if (n > 0) M.stampMark(c, -20, 20, 'OVERDUE', seg(t, tOver, tOver + 0.3), '#c8323a', -0.22, 84); if (n > 1) M.stampMark(c, 40, 70, 'OVERDUE', seg(t, tBank + 0.1, tBank + 0.4), '#c8323a', 0.18, 100); if (n > 2) M.stampMark(c, 0, 20, 'OVERDUE', seg(t, tLet2 - 0.05, tLet2 + 0.25), '#c8323a', -0.08, 130); c.restore();
    // the clerk stamps; each thump recoils the desk
    const hit = n > 0 ? Math.abs(Math.sin((t - tOver) * 5.2)) : 0; M.stampTool(c, 900, 1090, 1.5, 1 - hit);
    P(c, C.CLERKM, { x: 960, y: 1640, h: 620, turn: 0.7, flip: true, expr: 'furious', pose: { lean: 0.05 + hit * 0.06, armL: [0.1, 0], armR: [2.0 - hit * 0.5, 0.2] } });
    // Montagu holds the letter to the lamp (profile), tilts: "more overdue"; the blot lands
    const blot = seg(t, tLet2 + 0.15, tLet2 + 0.45), rec = seg(t, tLet2 + 0.3, tLet2 + 0.7);
    P(c, C.MONTAGU, { x: 200 - rec * 30, y: 1650, h: 900, turn: 1, expr: rec > 0 ? 'gasp' : 'deadpan', gaze: [0.8, 0.2], pose: { lean: -0.04 - rec * 0.2, tilt: 0.12 * Math.sin((t - tOver) * 3), armL: [0.1, 0], armR: [1.9 + rec * 0.6, 0.5] } });
    if (blot > 0) { const bx = 200 + 0 + 135, by = 1650 - 450 - 180 * 0.92 * 0.2 + 15; c.save(); c.globalAlpha = Math.min(1, blot * 3); ell(c, 345 - rec * 30, 1138 - (1 - blot) * 260, 14 + 8 * blot, 12 + 6 * blot, '#14161a', 0); c.restore(); }
    if (n >= 1) { for (let i = 0; i < n; i++) steamPuff(c, 0, 0, 0, 0); }
    for (let i = 0; i < 3; i++) M.paper(c, 120 + i * 40, 300 + i * 30, 70, 50, 0.5 * i, 2);
  });
  sfx(tOver, 'stamp', 0.9); sfx(tBank + 0.15, 'stamp', 0.9); sfx(tLet2 - 0.05, 'stamp', 1.0); sfx(tLet2 + 0.2, 'splash', 0.4); sfx(tLet2 + 0.4, 'boing', 0.5);

  // 9 (22.7-26.0) QUIET: the room empties, a spotlight, a cold cup, the briefcase; the chain slides onto the handle.
  shot(tThen, tPlans + 0.4, (c, t, lt) => {
    c.drawImage(M.warRoom(), -300, 0); wash(c, '#0a1020', 0.72);
    const g = c.createRadialGradient(540, 1180, 30, 540, 1180, 620); g.addColorStop(0, 'rgba(255,240,180,0.55)'); g.addColorStop(1, 'rgba(255,240,180,0)'); c.fillStyle = g; c.fillRect(0, 500, 1080, 1300);
    ZOOM(c, 540, 1180, lerp(1.0, 1.2, sq(t, tThen, tPlans + 0.4)));
    desk(c, 540, 1300, 900, '#a87a4a'); M.teacup(c, 540, 1296, 1.4, 0, t);
    const ch = seg(t, tChain - 0.2, tBrief + 0.4);
    M.briefcase(c, 540, 1170 - Math.sin(t * 2) * 3, 1.5, 0, ch);
    // two exhausted officers slump on either side, profile, facing the case
    P(c, C.MONTAGU, { x: 190, y: 1660, h: 820, turn: 1, expr: 'deadpan', gaze: [0.8, 0.4], pose: { lean: 0.12 + Math.sin(t * 1.4) * 0.01, tilt: 0.18, armL: [0.2, 0.1], armR: [0.7, 0.8] } });
    P(c, C.CHOL, { x: 890, y: 1660, h: 640, turn: 1, flip: true, expr: 'deadpan', gaze: [-0.8, 0.4], pose: { lean: -0.14, tilt: -0.2, armL: [0.2, 0.1], armR: [0.7, 0.8] } });
    const cl = 100;
    // clock: the ticking is the only movement
    ell(c, 540, 360, 90, 90, '#fffaf0', 8); ln(c, 540, 360, 540 + Math.sin(t * 6.28) * 60, 360 - Math.cos(t * 6.28) * 60, 4); ln(c, 540, 360, 540, 310, 7); ln(c, 540, 360, 580, 372, 7);
    // a single rat sneaks off with a crumb of the cake they never ate
    M.rat(c, lerp(-100, 1200, seg(t, tThen + 0.3, tPlans + 0.4)), 1830, 1, t, 1); void cl;
  });
  sfx(tThen, 'tick', 0.6); for (let i = 0; i < 5; i++) sfx(tThen + 0.5 + i, 'tick', 0.35); sfx(tChain + 0.1, 'chain', 0.7); sfx(tBrief + 0.2, 'clink', 0.6);

  // 10 (26.0-27.9) the map: Greece gets the big red arrow; behind Sicily a tiny real arrow hides ("shh"); planners tiptoe over the sea.
  shot(tPlans + 0.4, tOn, (c, t, lt) => {
    const sc = lerp(1.2, 1.0, sq(t, tPlans + 0.4, tOn)); sea(c, u, 0, 0, W, H, t * 3);
    c.save(); c.translate(540, 960); c.scale(sc, sc); c.translate(-540, -960);
    const Pj = projector([4, 34, 30, 46], 0, 340, 1080, 1180), gr = Pj([22.2, 39.4]), si = Pj([14.0, 37.6]), it = Pj([12.4, 42.0]);
    for (const f of EU) { const path = pathOf(f.geometry, Pj); land(c, u * 0.6, path, '#efe2c2'); coast(c, u * 0.4, path); }
    // the big red arrow from Italy-ish to Greece
    const big = ease.out(seg(t, tGreece - 0.6, tGreece + 0.1)); c.save(); c.translate(it[0] + 40, it[1] + 60); const ax = (gr[0] - it[0]), ay = (gr[1] - it[1]);
    c.beginPath(); c.moveTo(0, 0); c.quadraticCurveTo(ax * 0.5 * big, (ay * 0.5 - 90) * big, ax * big, ay * big); c.lineWidth = 34; c.strokeStyle = INK; c.lineCap = 'round'; c.stroke(); c.lineWidth = 22; c.strokeStyle = '#ef5b4c'; c.stroke();
    if (big > 0.3) { c.translate(ax * big, ay * big); c.rotate(Math.atan2(ay * 0.5 + 90, ax * 0.5)); poly(c, [[10, 0], [-40, -40], [-40, 40]], '#ef5b4c', 6); } c.restore();
    // the tiny hidden arrow, peeking out from behind Sicily with a "shh"
    const hid = seg(t, tGreece + 0.1, tGreece + 0.6); if (hid > 0) { c.save(); c.translate(si[0] - 20, si[1] - 6); ln(c, 0, 0, 40 * hid, -26 * hid, 8, INK); ln(c, 0, 0, 40 * hid, -26 * hid, 4, PAL.teal); poly(c, [[44 * hid, -28 * hid], [26 * hid, -30 * hid], [38 * hid, -14 * hid]], PAL.teal, 3); txt(c, 'shh', -6, -52, 36, '#fff6df', { out: 9, rot: -0.1 }); c.restore(); }
    txt(c, 'GREECE', gr[0] + 10, gr[1] + 70, 34, INK, {}); txt(c, 'SICILY', si[0] + 20, si[1] + 54, 28, INK, {});
    c.restore();
    // planners tiptoe across the map (tiny), on a ghostly sea
    for (let i = 0; i < 2; i++) { const kk = (t * 0.35 + i * 0.5) % 1, w = walk(t * 1.2 + i * 0.5, 0.6); P(c, i ? C.CHOL : C.MONTAGU, { x: lerp(-120, 1220, kk), y: 1700 + i * 100, h: i ? 300 : 400, turn: 1, expr: 'scheming', gaze: [0.4, 0], pose: { ...w, lean: 0.12 } }); }
    if (t > tGreece - 0.1) badge(c, 'FAKE PLAN: GREECE', 540, 330, '#7a2a2a', seg(t, tGreece - 0.1, tGreece + 0.1));
  });
  sfx(tGreece - 0.6, 'whoosh', 0.6); sfx(tGreece, 'stamp', 0.5); sfx(tGreece + 0.5, 'pop', 0.5);

  // 11 (27.9-32.1) night sea, low at the waterline: a submarine surfaces; two sailors ease the stiff Major down; salute; the gull flees.
  shot(tOn, tA, (c, t, lt) => {
    c.drawImage(M.nightSea(), 0, 0); wash(c, '#5a9ad8', 0.3); { const mg = c.createRadialGradient(540, 1150, 40, 540, 1150, 700); mg.addColorStop(0, 'rgba(200,230,255,0.45)'); mg.addColorStop(1, 'rgba(200,230,255,0)'); c.fillStyle = mg; c.fillRect(0, 700, W, 900); }
    const sur = ease.out(seg(t, tOn, tApril + 0.2)), hatch = seg(t, tSub - 0.1, tSub + 0.3), slip = seg(t, tSlip - 0.2, tInto + 0.4);
    c.save(); c.translate(0, 1220); c.filter = 'brightness(1.9) saturate(1.3)'; M.submarine(c, 400, lerp(120, 0, sur), 1.35, t, hatch); c.filter = 'none'; c.restore();
    // hatch pops
    // sailors on deck, profile, easing the Major (bundle) down a plank; one salutes; the other tips his own cap and loses it
    const salute = seg(t, tInto + 0.3, tSpain - 0.2);
    const bx = lerp(800, 1000, slip), by = lerp(1080, 1260, ease.in(slip)) + sur * 0 - 0;
    if (t > tSub + 0.1) { c.save(); c.translate(bx, by + (1 - sur) * 120); c.rotate(lerp(-0.1, 0.9, ease.in(slip))); c.filter = 'brightness(1.6)'; M.stretcher(c, 0, 0, 300, 0.8, 0); c.filter = 'none'; c.restore(); }
    for (let i = 0; i < 2; i++) { const sx = i ? 960 : 700; if (t > tSub - 0.2) P(c, C.SAILOR, { x: sx, y: 1128 + (1 - sur) * 120, h: 400, turn: 1, flip: i === 0 && false, expr: i ? 'calm' : 'sheepish', gaze: [0.5, 0.4], pose: { lean: 0.1 - slip * 0.1, armL: [0.2, 0], armR: [i ? 2.6 * salute + 1.0 * (1 - salute) : 1.1 + slip * 0.6, i ? 1.0 : 0.5] } }); }
    // water foreground
    c.beginPath(); c.moveTo(0, 1250); for (let x = 0; x <= 1080; x += 60) c.lineTo(x, 1250 + Math.sin(x * 0.02 + t * 2) * 12); c.lineTo(1080, 1920); c.lineTo(0, 1920); c.closePath(); c.fillStyle = 'rgba(40,96,170,0.84)'; c.fill(); stroke(c, u, 5);
    for (let i = 0; i < 6; i++) { const y = 1330 + i * 90; c.beginPath(); for (let x = 0; x <= 1080; x += 40) c.lineTo(x, y + Math.sin(x * 0.03 + t * 2 + i) * 8); stroke(c, u, 3, 'rgba(180,220,255,0.35)'); }
    if (slip > 0.7) { burst(c, u, 1040, 1280, 120, seg(slip, 0.7, 1), '#cfe6ff', 12); }
    // the startled gull
    const g0 = seg(t, tSpain - 0.4, tA); M.gull(c, lerp(300, 120, g0), lerp(520, -100, ease.in(g0)), 1 + g0, t, 0.1 + g0 * -0.4);
    if (t > tApril - 0.2) badge(c, '30 APRIL 1943 · HUELVA, SPAIN', 540, 330, '#26357a', seg(t, tApril - 0.2, tApril + 0.05));
  });
  sfx(tOn, 'whoosh', 0.5); sfx(tApril, 'splash', 0.9); sfx(tSub - 0.1, 'bang', 0.5); sfx(tSub + 0.3, 'clonk', 0.5); sfx(tInto + 0.2, 'splash', 1.0); sfx(tSpain - 0.2, 'pop', 0.4); sfx(tSpain, 'birds', 0.4);

  // 12 (32.1-33.9) dawn beach: the fisherman (three-quarter) spots the floating Major; fish go flying; the donkey rears; a crab scuttles.
  shot(tA, tThe2, (c, t, lt) => {
    c.drawImage(M.beachDawn(), 0, 0); ZOOM(c, 540, 1100, lerp(1.0, 1.1, sq(t, tA, tThe2)));
    // the Major floats at the water's edge, case chained to his wrist, a gentle bob
    c.save(); c.translate(760, 930 + Math.sin(t * 2) * 6); c.rotate(-0.04); M.stretcher(c, 0, 0, 360, 0.8, 0); c.restore(); M.briefcase(c, 640, 960 + Math.sin(t * 2 + 1) * 5, 0.7, 0.2, 0);
    ln(c, 640, 940, 700, 920, 4, '#c9ced6');
    c.beginPath(); for (let x = 0; x <= 1080; x += 50) c.lineTo(x, 975 + Math.sin(x * 0.03 + t * 2) * 8); c.lineTo(1080, 1100); c.lineTo(0, 1100); c.closePath(); c.fillStyle = 'rgba(159,199,217,0.9)'; c.fill(); stroke(c, u, 4);
    const spot = seg(t, tFish + 0.05, tFound + 0.2), drop = seg(t, tFound - 0.1, tFound + 0.5);
    // dropped basket, fish flopping over the sand
    c.save(); c.translate(250, 1400); c.rotate(drop * 1.8); rr(c, -80, -60, 160, 100, 10, '#a87a4a', 6); ln(c, -80, -20, 80, -20, 4); c.restore();
    for (let i = 0; i < 5; i++) { const k = clamp(drop * 1.2 - i * 0.05); if (k > 0) M.fish(c, 250 + (i - 1.5) * 120 * ease.out(k) + 60, 1400 - Math.sin(k * 3.14) * 220 * (1 - i * 0.1) + (k > 0.9 ? 100 : 0), 0.7, 0.3 * i, t * 8 + i, ['#6aa6c8', '#e6a23a', '#8aa86a', '#c98b8b', '#6aa6c8'][i]); }
    P(c, C.FISHER, { x: 420, y: 1560, h: 680, turn: 0.6, expr: spot > 0.2 ? 'gasp' : 'calm', gaze: [0.8, -0.4], pose: { lean: -0.05 - 0.1 * spot, armL: [0.1, 0], armR: [spot * 2.6, 0.2 + drop], legL: [spot * 0.2, 0], legR: [-spot * 0.3, 0] } });
    M.donkey(c, 880, 1400, 1.0, t, ease.out(seg(t, tFound, tFound + 0.4)), -1);
    M.crab(c, lerp(980, 700, seg(t, tA, tThe2)), 1630, 1.0, t, 0); M.crab(c, lerp(150, 330, seg(t, tA, tThe2)), 1700, 0.8, t + 1, 0);
    steamPuff(c, 760, 640, t, 0, 0);
  });
  sfx(tFish, 'birds', 0.4); sfx(tFound - 0.1, 'oink', 0.0); sfx(tFound + 0.05, 'bang', 0.2); sfx(tFound + 0.3, 'boing', 0.6); sfx(tFound + 0.5, 'splash', 0.3);

  // 13 (33.9-36.5) Spanish office, inside: officials toss the briefcase like a hot potato; a coat-collared man slides it under GERMANY; camera flash.
  shot(tThe2, tHit, (c, t, lt) => {
    c.drawImage(M.spanishOffice(), 0, 0); ZOOM(c, 540, 1100, lerp(1.0, 1.12, sq(t, tThe2, tHit)));
    M.doorGermany(c, 880, 1270, 1.15, 0);
    // the hot-potato toss between two officials: the case flies in an arc; each catcher juggles it
    const ph = (t - tThe2) * 1.3, per = ph % 1, side = Math.floor(ph) % 2, ax = side ? 760 : 250, bx = side ? 250 : 760;
    const caseX = lerp(ax, bx, per), caseY = 1020 - Math.sin(per * Math.PI) * 320;
    const sl = seg(t, tGer - 0.6, tGer + 0.2);
    P(c, C.OFFICIAL, { x: 230, y: 1560, h: 760, turn: 0.8, expr: 'panic', pose: { lean: Math.sin(t * 9) * 0.04, armL: [2.5, 0.2 + Math.sin(t * 14) * 0.2], armR: [2.4, 0.3 - Math.sin(t * 14) * 0.2] } });
    P(c, { ...C.OFFICIAL, tint: { torso: '#4a2a2a', sleeve: '#4a2a2a' } }, { x: 820, y: 1580, h: 700, turn: 0.8, flip: true, expr: 'panic', pose: { lean: -Math.sin(t * 9) * 0.04, armL: [2.5, 0.3 - Math.sin(t * 14) * 0.2], armR: [2.4, 0.2 + Math.sin(t * 14) * 0.2] } });
    if (sl < 0.2) { M.briefcase(c, caseX, caseY, 0.85, per * 6, 0); for (let i = 0; i < 3; i++) { const sp = (t * 6 + i) % 1; ln(c, caseX - 20 + i * 20, caseY - 70 - sp * 30, caseX - 20 + i * 20, caseY - 90 - sp * 30, 4, '#ef5b4c'); } }
    else { M.briefcase(c, lerp(520, 880, ease.in(sl)), lerp(1520, 1520, sl) + 0, 0.85, 0, 0); }
    // the man in the long coat belly-crawls the case to the door
    const mx = lerp(300, 780, ease.io(sl));
    P(c, { ...C.OFFICIAL, hat: null, gear: ['bowler'], tint: { torso: '#2a2a30', sleeve: '#2a2a30', legs: '#2a2a30' } }, { x: mx, y: 1860, h: 560, turn: 1, expr: 'scheming', gaze: [0.8, 0.3], pose: { lean: 0.2, armR: [1.4, 0.4], legL: [Math.sin(t * 8) * 0.5, 0.4], legR: [-Math.sin(t * 8) * 0.5, 0.4] } });
    // the giant camera in a corner, its operator ducking behind it
    const fl = Math.max(0, 1 - Math.abs((t - (tPap + 0.3)) * 7)); M.camera(c, 130, 1450, 1.3, fl);
    P(c, C.CLERKM, { x: 300, y: 1880, h: 560, turn: 0.5, expr: fl > 0 ? 'shocked' : 'scheming', pose: { lean: 0.03, armL: [1.9, 0.3], armR: [1.9, 0.3] } });
    if (fl > 0) wash(c, '#ffffff', fl * 0.6);
  });
  sfx(tThe2 + 0.1, 'whoosh', 0.4); for (let i = 0; i < 3; i++) sfx(tThe2 + 0.6 + i * 0.77, 'boing', 0.3); sfx(tPap + 0.3, 'bang', 0.3); sfx(tGer - 0.2, 'skid', 0.6); sfx(tGer + 0.3, 'clonk', 0.6);

  // 14 (36.5-39.4) BERLIN: a general reads the papers upside down through a huge magnifier; a silhouette jabs Greece; toy tanks slide. Meter beat 1.
  shot(tHit, tIn, (c, t, lt) => {
    c.drawImage(M.berlinRoom(), 0, 0);
    // the silhouette of the leader, back to the map, jabbing Greece: he is only a dark shape
    c.save(); c.translate(560, 1110); c.fillStyle = '#12121a'; const jab = Math.max(0, Math.sin((t - tHe) * 7)) * seg(t, tHe - 0.1, tGr2 + 0.2);
    c.beginPath(); c.moveTo(-130, 0); c.quadraticCurveTo(-120, -300, -60, -350); c.lineTo(60, -350); c.quadraticCurveTo(130, -300, 140, 0); c.closePath(); c.fill(); c.beginPath(); c.ellipse(0, -430, 68, 78, 0, 0, 7); c.fill();
    c.beginPath(); c.ellipse(0, -508, 78, 30, 0, Math.PI, 0); c.fill(); c.fillRect(-84, -510, 168, 24); c.fillRect(46, -400, 24, 12);
    c.beginPath(); c.moveTo(60, -300); c.lineTo(160 + jab * 60, -420 - jab * 20); c.lineWidth = 34; c.strokeStyle = '#12121a'; c.lineCap = 'round'; c.stroke(); c.restore();
    // the toy tanks slide toward Greece along the table, tipping off the edge at the end
    c.beginPath(); c.roundRect(-40, 1310, 1160, 90, 14); fillStroke(c, u, '#7a5534', 7);
    const sl = seg(t, tHe + 0.1, tGr2 + 0.2); for (let i = 0; i < 4; i++) M.tankToy(c, lerp(120 + i * 40, 760 + i * 70, ease.io(sl)) + Math.sin(t * 10 + i) * 4, 1290, 0.8, Math.sin(t * 8 + i) * 0.03);
    // the officer, three-quarter, reading the pages upside down; the page is upside down on his side, a monocle and a huge magnifier
    P(c, C.GERMAN, { x: 270, y: 1700, h: 880, turn: 0.55, expr: t > tBel ? 'proud' : 'deadpan', gaze: [0.4, 0.5], pose: { lean: 0.06 + Math.sin(t * 2) * 0.01, tilt: 0.05, armL: [0.1, 0], armR: [1.9, 0.9] } });
    M.paper(c, 520, 1420, 360, 260, Math.PI + 0.12, 5, '#fffaf0'); txt(c, 'GREECE', 520, 1425, 40, '#7a2a2a', { rot: Math.PI + 0.12 }); M.magnifier(c, 520, 1390, 1.2, -0.3 + Math.sin(t * 4) * 0.1);
    for (let i = 0; i < 2; i++) { const j = Math.max(0, Math.sin(t * 5 + i)); P(c, C.CLERKM, { x: 920 + i * 70, y: 1520 + i * 20, h: 360, turn: 0.7, flip: true, expr: 'calm', pose: { armR: [2.4 * (1 - i) + 0.2, 0.2], armL: [0.2, 0] } }); void j; }
    if (t > tGr2 - 0.1) badge(c, 'GERMAN TROOPS SENT TO GREECE', 540, 330, '#7a2a2a', seg(t, tGr2 - 0.1, tGr2 + 0.1));
    if (jab > 0.9) burst(c, u, 960, 650, 60, 0.3, PAL.mustard, 9);
  });
  sfx(tHit, 'drum', 0.5); sfx(tBel, 'ding', 0.5); sfx(tHe + 0.2, 'thump', 0.6); sfx(tHe + 0.9, 'thump', 0.6); sfx(tTroops, 'drum', 0.7); sfx(tGr2 + 0.4, 'skid', 0.5);
  METER.push([tHit + 0.1, tHit + 2.3, 3]);

  // 15 (39.4-42.7) SICILY, July: wide beach, ramp drops, soldiers stride up an empty beach.
  shot(tIn, tFirst - 0.1, (c, t, lt) => {
    c.save(); const sk = c.createLinearGradient(0, 0, 0, 800); sk.addColorStop(0, '#8ecae6'); sk.addColorStop(1, '#fdf1c8'); c.fillStyle = sk; c.fillRect(0, 0, W, H); ell(c, 840, 220, 90, 90, '#fff2a8', 7); cloud(c, 260, 260, 400, '#fff'); cloud(c, 700, 420, 300, '#fff');
    c.fillStyle = '#4aa3c7'; c.fillRect(0, 760, W, 330); ln(c, 0, 760, W, 760, 5); for (let i = 0; i < 6; i++) { c.beginPath(); for (let x = 0; x <= W; x += 40) c.lineTo(x, 810 + i * 44 + Math.sin(x * 0.03 + t * 2 + i) * 6); stroke(c, u, 3, 'rgba(255,255,255,0.6)'); }
    c.fillStyle = '#ecd29a'; c.beginPath(); c.moveTo(0, 1060); c.quadraticCurveTo(540, 1000, W, 1060); c.lineTo(W, H); c.lineTo(0, H); c.fill(); ln(c, 0, 1060, W, 1060, 0);
    // distant hill town
    c.beginPath(); c.moveTo(-20, 760); c.quadraticCurveTo(300, 640, 700, 740); c.lineTo(700, 780); c.lineTo(-20, 780); c.closePath(); fillStroke(c, u, '#9aa86a', 5);
    // landing craft, ramp dropping
    const ramp = ease.out(seg(t, tIn + 0.1, tAllies + 0.2));
    c.save(); c.translate(200, 1040); poly(c, [[-180, -120], [260, -120], [330, 40], [-160, 60]], '#6b7a4a', 7); c.save(); c.translate(260, -100); c.rotate(ramp * 1.0); rr(c, 0, -10, 200, 24, 4, '#4a4f3a', 5); c.restore(); rr(c, -130, -170, 150, 60, 8, '#58663a', 5); c.restore();
    // two more landing craft further out, ramps down, troops streaming off
    for (const [cx, cy, cs] of [[600, 1000, 0.6], [880, 950, 0.5]]) { c.save(); c.translate(cx, cy); c.scale(cs, cs); poly(c, [[-180, -120], [260, -120], [330, 40], [-160, 60]], '#6b7a4a', 8); c.save(); c.translate(260, -100); c.rotate(ramp * 1.0); rr(c, 0, -10, 200, 24, 4, '#4a4f3a', 6); c.restore(); rr(c, -130, -170, 150, 60, 8, '#58663a', 6); c.restore(); }
    for (let i = 0; i < 6; i++) { const k = (t * 0.5 + i * 0.17) % 1; if (t > tAllies) P(c, C.SOLDIER, { x: lerp(i % 2 ? 640 : 900, 520 + i * 90, ease.out(k)), y: lerp(1010, 1130, k), h: lerp(130, 230, k), turn: 1, expr: 'calm', pose: { ...walk(t * 2 + i, 0.8), armR: [0.5, 1.4], armL: [0.2, 0.6] } }); }
    // gag: a soldier plants the flag in a sandcastle
    { const fl = seg(t, tLanded, tSic), cx = 480; poly(c, [[cx - 90, 1180], [cx - 60, 1110], [cx + 60, 1110], [cx + 90, 1180]], '#d9b878', 6); rr(c, cx - 22, 1060, 44, 50, 4, '#d9b878', 5); ln(c, cx, 1060 - 10 * 0, cx, 960 + (1 - ease.out(fl)) * -120 + 40, 5); if (fl > 0.3) poly(c, [[cx, 960], [cx + 70, 985 + Math.sin(t * 8) * 6], [cx, 1010]], '#c8323a', 5); }
    // soldiers stride up the beach, in profile, helmets, rifles on shoulders
    for (let i = 0; i < 5; i++) { const sx = lerp(300, 380 + i * 160, ease.out(seg(t, tAllies + i * 0.12, tSic + 0.6))), w = walk(t * 1.8 + i * 0.3, 0.9); P(c, C.SOLDIER, { x: sx, y: 1220 + i * 70, h: 320 + i * 40, turn: 1, expr: 'calm', pose: { ...w, armR: [0.5, 1.4], armL: [0.2, 0.6] } }); }
    // the lone sentry in a deck chair with a coffee
    const sip = Math.sin(t * 3) * 0.06, drop = seg(t, tSic + 0.2, tSic + 0.5);
    rr(c, 780, 1150, 150, 22, 6, '#c8323a', 6); ln(c, 800, 1170, 770, 1260, 6); ln(c, 910, 1170, 940, 1260, 6); ln(c, 800, 1090, 780, 1170, 6);
    P(c, C.SOLDIER, { x: 860, y: 1230, h: 330, turn: 0.9, flip: true, expr: drop > 0 ? 'gasp' : 'calm', gaze: [-0.6, 0], pose: { lean: -0.05, legL: [1.4, -0.1], legR: [1.5, -0.2], armR: [2.0 + sip, 1.6] } });
    c.save(); c.translate(790, 980 + drop * 160); c.rotate(drop * 1.5); M.teacup(c, 0, 40, 0.7, 1 - drop, t); c.restore();
    if (t > tJuly - 0.1) badge(c, 'JULY 1943: SICILY', 540, 330, '#26357a', seg(t, tJuly - 0.1, tJuly + 0.1));
    c.restore();
  });
  sfx(tIn, 'whoosh', 0.4); sfx(tAllies + 0.1, 'clonk', 0.8); sfx(tLanded, 'drum', 0.5); sfx(tSic + 0.3, 'clink', 0.6); sfx(tSic + 0.4, 'boing', 0.4);
  METER.push([tSic - 0.2, tSic + 1.5, 5]);

  // 16 (42.7-45.7) "far fewer lives than feared": a storm cloud of dread over the staff deflates into a puff; CLOSED sign flaps; a relieved sigh.
  shot(tFirst - 0.1, tMsg, (c, t, lt) => {
    c.save(); const df = ease.io(seg(t, tFew - 0.2, tFeared + 0.2)), sk = c.createLinearGradient(0, 0, 0, 900); sk.addColorStop(0, M ? '#8ecae6' : '#8ecae6'); sk.addColorStop(1, '#fdf1c8'); c.fillStyle = sk; c.fillRect(0, 0, W, H);
    c.fillStyle = '#ecd29a'; c.fillRect(0, 900, W, 1020); ln(c, 0, 900, W, 900, 6);
    c.fillStyle = '#4aa3c7'; c.fillRect(0, 760, W, 140); ln(c, 0, 760, W, 760, 5);
    // the cloud of dread: black-grey, then it deflates to a puff and the sun comes out
    c.save(); c.translate(540, 360); const sc = lerp(1.9, 0.4, df); c.scale(sc, sc * (1 - 0.2 * df)); c.globalAlpha = 1; cloud(c, 0, 0, 520, mixDark(df)); for (let i = 0; i < 3; i++) ln(c, -120 + i * 120, 90, -140 + i * 120, 190 + Math.sin(t * 9 + i) * 20, 10, '#3a3f55'); c.restore();
    if (df > 0.5) { ell(c, 880, 220, 100 * seg(df, 0.5, 1), 100 * seg(df, 0.5, 1), '#fff2a8', 7); }
    // the CLOSED sign, flapping on the beach
    c.save(); c.translate(180, 1160); ln(c, 0, 0, 0, 220, 10, '#7a5534'); c.rotate(Math.sin(t * 6) * 0.08); rr(c, -120, -60, 240, 100, 8, '#fffaf0', 7); txt(c, 'CLOSED', 0, -8, 52, '#c8323a', {}); c.restore();
    // soldiers: one flopping onto the sand, relieved; the sentry still holds his empty hand
    const sg = Math.sin(t * 2.4) * 0.03; P(c, C.SOLDIER, { x: 560, y: 1500, h: 700, turn: 0.55, expr: df > 0.6 ? 'proud' : 'sheepish', pose: { lean: -0.06 + sg, armL: [1.4, 0.4], armR: [2.8 * df + 0.2, 0.3] } });
    P(c, C.SOLDIER, { x: 880, y: 1560, h: 600, turn: 0.6, flip: true, expr: df > 0.6 ? 'laughing' : 'shocked', pose: { lean: 0.04 + Math.sin(t * 9) * 0.04 * df, armL: [2.4 * df, 0.2], armR: [0.4, 1.5] } });
    P(c, C.SOLDIER, { x: 280, y: 1620, h: 640, turn: 0.7, expr: 'proud', gaze: [0.4, 0], pose: { lean: 0.02, armL: [0.1, 0], armR: [2.3 * df, 0.8], legL: [0.2, 0.1] } });
    if (df > 0.2 && df < 0.9) for (let i = 0; i < 4; i++) { const k = (t * 1.2 + i * 0.25) % 1; c.fillStyle = `rgba(255,255,255,${0.7 * (1 - k)})`; c.beginPath(); c.arc(430 + i * 90, 520 - k * 160, 12 + k * 14, 0, 7); c.fill(); }
    c.restore();
  });
  sfx(tFirst, 'tick', 0.5); sfx(tFew - 0.1, 'rewind', 0.4); sfx(tFeared + 0.1, 'pop', 0.8); sfx(tFeared + 0.3, 'harp', 0.4);

  // 17 (45.7-50.6) the cable: a clerk taps the key; the strip curls out: SWALLOWED, ROD, LINE AND SINKER; the stand-in grins; a fish leaps on a hook. Meter beat 2.
  shot(tMsg, tAnd2, (c, t, lt) => {
    c.drawImage(M.office ? M.warRoom() : M.warRoom(), -150, 0); wash(c, '#7a2a30', 0.25); ZOOM(c, 540, 1100, lerp(1.0, 1.1, sq(t, tMsg, tAnd2)));
    // the armchair stand-in: bowler, cigar, grin, with the cable strip draped over his lap
    M.armchair(c, 700, 1420, 1.5);
    const grin = seg(t, tSwal - 0.2, tSwal + 0.3), cig = Math.sin(t * 3) * 0.02;
    P(c, C.CHURCHILL, { x: 700, y: 1360, h: 640, turn: 0.55, flip: true, expr: grin > 0.5 ? 'proud' : 'neutral', gaze: [-0.5, 0], pose: { lean: -0.04 + cig + grin * 0.04, armL: [1.0, 1.4], armR: [0.8 + grin * 0.8, 1.2] } });
    // telegraph desk at the left with a clerk tapping, in profile
    desk(c, 240, 1450, 440); M.telegraph(c, 240, 1450, 1.0, t);
    const tap = Math.abs(Math.sin(t * 13)); P(c, C.CLERKM, { x: 130, y: 1700, h: 640, turn: 1, expr: 'calm', gaze: [0.8, 0.4], pose: { lean: 0.1, armR: [1.3 + tap * 0.2, 0.5], armL: [0.1, 0] } });
    // the paper strip curling up and across the room
    const st = ease.out(seg(t, tSwal - 0.3, tSink + 0.4)), n = Math.floor(40 * st); c.beginPath(); c.moveTo(260, 1340); for (let i = 1; i <= n; i++) { const k = i / 40; c.lineTo(260 + k * 520, 1340 - Math.sin(k * 3.14) * 480 + Math.sin(k * 14 + t * 3) * 18); } c.lineWidth = 56; c.lineCap = 'round'; c.strokeStyle = INK; c.stroke(); c.lineWidth = 46; c.strokeStyle = '#fff6d8'; c.stroke();
    const S = tSwal - 0.2; const lbl = [['SWALLOWED,', tSwal], ['ROD,', tRod], ['LINE', tLine], ['AND SINKER', tSink]]; let y = 560; for (const [s, ts] of lbl) { const kk = seg(t, ts - 0.1, ts + 0.2); if (kk > 0) { c.save(); c.translate(540, y); c.rotate(-0.04); c.globalAlpha = Math.min(1, kk * 3); rr(c, -250, -38, 500, 76, 12, '#fff6d8', 6); txt(c, s, 0, 2, 50, '#7a2a2a', {}); c.restore(); } y += 90; } void S;
    // the leaping fish on a rod-and-line (rod, line, sinker): the story's own pun
    const lf = seg(t, tRod - 0.2, tSink + 0.4); if (lf > 0) { const fy = lerp(1300, 760, Math.sin(lf * 3.14)) ; ln(c, 960, 620, 960, fy - 30, 4); ln(c, 960, 620, 1100, 560, 8, '#7a5534'); M.fish(c, 960, fy + 30, 0.9, -1.2 + Math.sin(t * 8) * 0.3, t * 8, '#6aa6c8'); ell(c, 960, 1180 - lf * 30, 16, 20, '#8f99a1', 4); }
    if (t > tChur - 0.1 && t < tAnd2 - 0.2) badge(c, 'PARAPHRASED · CABLE SENT BY BRIG. HOLLIS', 540, 330, '#6a4a2c', seg(t, tChur - 0.1, tChur + 0.1));
  });
  sfx(tMsg, 'tick', 0.5); for (let i = 0; i < 6; i++) sfx(tMsg + 0.3 + i * 0.12, 'tick', 0.4); sfx(tSwal, 'rip', 0.5); sfx(tRod, 'splash', 0.5); sfx(tLine, 'chain', 0.4); sfx(tSink, 'clonk', 0.7); sfx(tSink + 0.3, 'cheer', 0.4);
  METER.push([tSwal, tSwal + 2.3, 6]);

  // 18 (50.6-52.7) cemetery at dusk: push toward the white stone; a question mark; the ghost peeks; a hand chisels a second line.
  shot(tAnd2, tGly, (c, t, lt) => {
    c.drawImage(M.cemetery(), 0, 0); const z = lerp(1.0, 1.25, sq(t, tAnd2, tGly)); ZOOM(c, 540, 1100, z);
    const peek = ease.back(seg(t, tName - 0.2, tName + 0.4)); M.ghost(c, 800 - peek * 20, 1460 - (1 - peek) * 80, 1.4, t, -1);
    M.gravestone(c, 540, 1500, 1.05, 'x', '', 0); const q = seg(t, tName - 0.4, tName + 0.3);
    if (q > 0) txt(c, '?', 540 + Math.sin(t * 2) * 12, 560 - q * 60, 220, '#fff6df', { out: 20 });
    const ck = Math.max(0, Math.sin(t * 16)); c.save(); c.translate(980 - seg(t, tName, tName + 0.3) * 0, 1220); ln(c, 0, 0, -170, 60, 34, '#3f6b78'); ell(c, -190, 70, 30, 30, '#f6d2b8', 5);
    ln(c, -200, 90, -300, 140 + ck * 10, 9, '#9aa0ad'); c.save(); c.translate(-250 + ck * 12, 60 - ck * 40); c.rotate(-0.5); rr(c, -10, -60, 36, 60, 6, '#7a5534', 5); ln(c, 8, 0, 8, 80, 10, '#7a5534'); c.restore(); c.restore();
    if (ck > 0.9) burst(c, u, 740, 1380, 40, 0.3, '#fff6df', 8);
    for (let i = 0; i < 3; i++) { const k = (t * 0.8 + i / 3) % 1; ell(c, 140 + i * 400, 1900 - k * 800, 6, 6, 'rgba(255,240,170,0.8)', 0); }
  });
  sfx(tAnd2, 'creak', 0.4); sfx(tName + 0.3, 'pop', 0.5); for (let i = 0; i < 3; i++) sfx(tName + 0.5 + i * 0.3, 'clink', 0.4);

  // 19 (52.7-54.4) the chisel finishes: GLYNDWR MICHAEL appears in the stone as the dust flies.
  shot(tGly, tSecret - 0.1, (c, t, lt) => {
    c.drawImage(M.cemetery(), 0, 0); ZOOM(c, 540, 1100, 1.3); const k2 = ease.io(seg(t, tGly - 0.2, tMich + 0.55));
    M.gravestone(c, 540, 1500, 1.05, 'x', 'y', k2); const ck = Math.max(0, Math.sin(t * 17));
    c.save(); c.translate(540 + k2 * 160 - 80, 1230); c.rotate(-0.4); ln(c, 0, 0, 0, 80, 12, '#9aa0ad'); c.save(); c.translate(26 + ck * 10, -52 - ck * 30); c.rotate(0.5); rr(c, -16, -32, 40, 60, 6, '#7a5534', 5); c.restore(); c.restore();
    dust(c, 540 + k2 * 160 - 80, 1250, (t * 3) % 1, 6, 6, 40);
    const sp = seg(t, tMich + 0.4, tMich + 0.9); for (let i = 0; i < 6 * sp; i++) sparkle(c, 400 + i * 50, 1000 + Math.sin(i * 2 + t * 4) * 40 - sp * 60, 1.0, t + i);
    P(c, C.CHOL, { x: 90, y: 1900, h: 620, turn: 0.9, expr: 'calm', gaze: [0.7, -0.4], pose: { lean: 0.04, armL: [0.1, 0], armR: [0.6, 1.3] } });
  });
  sfx(tGly - 0.2, 'clink', 0.5); for (let i = 0; i < 6; i++) sfx(tGly + i * 0.22, 'clink', 0.4); sfx(tMich + 0.55, 'ding', 0.5);

  // 20 (54.4-56.8) "Secret for over fifty years": the planners, either side of the stone, finger on lips, then tip their hats; ghost grins. Badge: name added 1997.
  shot(tSecret - 0.1, tSo, (c, t, lt) => {
    c.drawImage(M.cemetery(), 0, 0); ZOOM(c, 540, 1100, lerp(1.15, 1.0, sq(t, tSecret - 0.1, tSo)));
    M.gravestone(c, 540, 1500, 1.0, 'x', 'y', 1); cobwebs(c, t, lt); const shh = seg(t, tSecret, tSecret + 0.3), hat = seg(t, tYears - 0.3, tYears + 0.3), nod = Math.sin(hat * Math.PI);
    P(c, C.MONTAGU, { x: 110, y: 1760, h: 760, turn: 0.8, expr: 'calm', gaze: [0.6, 0], pose: { lean: 0.03 + nod * 0.08, armL: [0.1, 0], armR: [2.4 * shh * (1 - hat) + hat * 2.9, 1.4 * (1 - hat) + hat * 0.2] } });
    P(c, C.CHOL, { x: 970, y: 1770, h: 580, turn: 0.8, flip: true, expr: 'smug', gaze: [-0.6, 0], pose: { lean: -0.03 - nod * 0.08, armL: [0.1, 0], armR: [2.4 * shh * (1 - hat) + hat * 2.9, 1.4 * (1 - hat) + hat * 0.2] } });
    if (shh > 0.3 && hat < 0.5) { txt(c, 'shh', 230, 1100, 70, '#fff6df', { out: 14, rot: -0.12 }); txt(c, 'shh', 850, 1040, 70, '#fff6df', { out: 14, rot: 0.1 }); }
    M.ghost(c, 810, 1180, 1.0, t, -1);
    if (t > tSecret + 0.05) badge(c, 'NAME ADDED TO THE GRAVE · 1997', 540, 200, '#26357a', seg(t, tSecret + 0.05, tSecret + 0.25));
  });
  sfx(tSecret, 'pop', 0.5); sfx(tYears - 0.2, 'whoosh', 0.3); sfx(tYears + 0.1, 'harp', 0.5);

  // 21 (56.8-END-0.7) "So in 1943, a dead man fooled Hitler": the camera pulls out of the cemetery; the dock waits behind. Meter beat 3.
  shot(tSo, LASTF, (c, t, lt) => {
    c.drawImage(M.cemetery(), 0, 0); const z = lerp(1.1, 0.9, sq(t, tSo, LASTF)); ZOOM(c, 540, 1100, z);
    M.gravestone(c, 540, 1500, 1.0, 'x', 'y', 1);
    const w = Math.sin(t * 3) * 0.02; P(c, C.MONTAGU, { x: 110, y: 1760, h: 760, turn: 0.8, expr: 'proud', pose: { lean: 0.02 + w, armR: [2.8, 0.2], armL: [0.1, 0] } }); P(c, C.CHOL, { x: 970, y: 1770, h: 580, turn: 0.8, flip: true, expr: 'laughing', pose: { lean: -0.02 - w, armR: [2.8, 0.2], armL: [0.1, 0] } });
    const g = seg(t, tFooled - 0.2, tHit2 + 0.5); M.ghost(c, 810, 1180 - g * 20, 1.0 + g * 0.2, t, -1);
    for (let i = 0; i < 8 * g; i++) { const a = i * 0.78 + t, d = 300 + g * 120; sparkle(c, 540 + Math.cos(a) * d, 1000 + Math.sin(a) * d * 0.5, 1.2, t + i); }
    // the final wipe: the sea of the first frame floods in from the left
    
  });
  sfx(tSo, 'harp', 0.5); sfx(tFooled, 'drum', 0.6); sfx(tHit2, 'stamp', 0.7); sfx(tHit2 + 0.5, 'cheer', 0.4);

  // 22 (the last 0.7 s): the first frame again, so the video loops into the heave.
  shot(LASTF, END + 1, (c, t, lt) => { dock(c, 0.02 + lt * 0.0, 0); });
  sfx(LASTF, 'whoosh', 0.5);
}
const mixDark = k => { const a = [58, 63, 85], b = [255, 255, 255], m = a.map((v, i) => Math.round(lerp(v, b[i], k))); return `rgb(${m})`; };

export const overlayAt = () => { if (!END) buildShots(); return T('then', 22) + 0.1; };   // the quiet briefcase beat: no badge, no reveal, 2.9 s
export function duration() { if (!END) buildShots(); return END; }
export const events = () => { duration(); return { sfx: SFX, music: [[0, 'tense'], [T('two'), 'playful'], [T('then', 22), 'stop'], [T('greece'), 'tense'], [T('a', 31.5), 'playful'], [T('hitler', 36), 'tense'], [T('in', 39), 'playful'], [T('and', 50), 'stop'], [T('secret'), 'playful'], [T('so'), 'hit']] }; };
export function draw(c, t) {
  duration();
  const s = SHOTS.find(x => t >= x.a && t < x.b) || SHOTS[SHOTS.length - 1], lt = t - s.a;
  c.save(); c.fillStyle = PAL.paper; c.fillRect(0, 0, W, H);
  const z = 1 + 0.04 * (1 - ease.out(clamp(lt / 0.4))) * (s.a > 0 ? 1 : 0); c.translate(540, 960); c.scale(z, z); c.translate(-540, -960);
  s.f(c, t, lt); c.restore();
  vignette(c, 0.3);
  const cp = CAPS.find(x => t >= x.s && t < x.e);
  if (cp) { const key = cp.words.map((w, i) => KEY.test(w.replace(/,/g, '')) ? i : -1).filter(i => i >= 0); caption(c, u, 540, 1640, cp.words.join(' '), key, 0.85 + 0.15 * ease.back(clamp((t - cp.s) / 0.18))); }
  const mw = METER.find(m => m.length && t >= m[0] && t < m[1]); if (mw) { const k = clamp(Math.min((t - mw[0]) / 0.25, (mw[1] - t) / 0.25)); c.save(); c.globalAlpha = k; mayhemMeter(c, u, 190, 175, mw[2]); c.restore(); }
  if (lt < 0.05 && s.a > 0) wash(c, '#fff6df', 0.25);
  c.drawImage(GRAIN, 0, 0);
}
