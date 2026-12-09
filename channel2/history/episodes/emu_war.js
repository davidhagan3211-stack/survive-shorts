// The Great Emu War (1932): private demo episode. Every shot is anchored to a narration word (words.json from
// studio-voice.yml), so the picture tells the story with the sound off. Non-graphic: no bird is ever shown hurt.
import { INK, PAL, LINE, stroke, fillStroke, rng, caption, mayhemMeter } from '../engine/style.js';
import { person, emu, hat } from '../engine/character.js';
import { projector, pathOf, sea, land, coast, pin, stamp } from '../engine/map.js';
import { clamp, lerp, ease, seg, pop, walk, run, shake, lewisGun, truck, crate, wheat, sky, hills, fence, dust,
  speedLines, burst, bubble, wash, vignette, stampText } from '../engine/kit.js';

const W = 1080, H = 1920, u = 1;
let WORDS = [], AU = null, AUP = null, GRAIN = null, CAPS = [];
const KEY = /^(1932|war|birds|twenty|thousand|emus|everything|november|meredith|two|ten|rounds|easy|fifty|kilometres|hour|dam|jammed|truck|bumpy|outran|week|back|good|tanks|stayed)$/i;

export function setup(data) {
  WORDS = data.words;
  const topo = window.topojson, w = data.world;
  AU = topo.feature(w, w.objects.countries).features.find(f => f.properties.name === 'Australia').geometry;
  AUP = projector([111, -45, 156, -9], 40, 420, 1000, 900);
  GRAIN = document.createElement('canvas'); GRAIN.width = W; GRAIN.height = H;
  const g = GRAIN.getContext('2d'), img = g.createImageData(W, H), r = rng(11);
  for (let i = 0; i < img.data.length; i += 4) { const v = r() * 255; img.data[i] = img.data[i + 1] = img.data[i + 2] = v; img.data[i + 3] = 14; }
  g.putImageData(img, 0, 0);
  // captions: 1-3 words, broken at sentence ends and commas
  let cur = [];
  const flush = () => { if (cur.length) CAPS.push({ s: cur[0].s, words: cur.map(x => x.w.replace(/[^\w,']/g, '').toUpperCase()) }); cur = []; };
  WORDS.forEach((x, i) => { cur.push(x); if (x.end || x.comma || cur.length === 3 || (cur.length === 2 && x.w.length > 7)) flush(); });
  flush();
  CAPS.forEach((cp, i) => cp.e = i + 1 < CAPS.length ? Math.min(CAPS[i + 1].s, cp.s + 2.2) : cp.s + 1.2);
}

// time of the n-th occurrence of a word at or after `after`
export const T = (w, after = 0) => { const x = WORDS.find(k => k.s >= after - 1e-3 && k.w.toLowerCase().replace(/[^a-z0-9]/g, '') === w); if (!x) throw new Error('no word ' + w + ' after ' + after); return x.s; };

// ------------------------------------------------------------------ cast helpers
const MER = { costume: 'soldier', hat: 'slouch', skin: 0, moustache: '#5b3a29' };
const SOL = [{ costume: 'soldier', hat: 'slouch', skin: 2 }, { costume: 'soldier', hat: 'slouch', skin: 3, moustache: '#2c2230' }];
const FARM = { costume: 'farmer', hat: 'straw', skin: 1, beard: '#c9c3bb' };
function emuRun(c, x, y, h, t, o = {}) { const ph = t * 3.2 + (o.seed || 0), s = Math.sin(ph * 6.28);
  emu(c, u, { x, y: y - Math.abs(Math.cos(ph * 6.28)) * h * 0.04, h, expr: o.expr || 'smug', flip: o.flip, legs: [s * 0.75, -s * 0.75], lean: o.lean ?? 0.12, gaze: o.gaze, hat: o.hat }); }
function emuWalk(c, x, y, h, t, o = {}) { const ph = t * 1.3 + (o.seed || 0), s = Math.sin(ph * 6.28);
  emu(c, u, { x, y: y - Math.abs(Math.cos(ph * 6.28)) * h * 0.015, h, expr: o.expr || 'smug', flip: o.flip, legs: [s * 0.35, -s * 0.35], lean: o.lean ?? 0.03, tilt: o.tilt, gaze: o.gaze, hat: o.hat }); }
function emuPeck(c, x, y, h, t, o = {}) { const k = Math.max(0, Math.sin(t * 7 + (o.seed || 0)));
  emu(c, u, { x, y, h, expr: o.expr || 'smug', flip: o.flip, lean: 0.25 + 0.35 * k, tilt: 0.5 * k, gaze: [0.4, 0.8] }); }
function walker(c, p, x, y, h, t, amt = 1) { const w = walk(t * 1.6 + (p.seed || 0), amt); person(c, u, { ...p, x, y: y - w.bob, h, pose: { ...w, ...(p.pose || {}) } }); }

// ------------------------------------------------------------------ sets
function fieldSet(c, t, px = 0, eaten = 0) {
  sky(c, 0, 0, W, 1250, '#f39a5a', '#fde3b0');
  c.beginPath(); c.arc(820 - px * 0.05, 520, 120, 0, 7); c.fillStyle = '#fff1c9'; c.fill();
  for (let i = 0; i < 3; i++) { const cx = ((150 + i * 420 - px * 0.1 + t * 12) % 1400) - 150; c.beginPath(); c.ellipse(cx, 330 + i * 90, 110, 34, 0, 0, 7); c.fillStyle = 'rgba(255,250,240,0.75)'; c.fill(); }
  c.save(); c.translate(-px * 0.25 % 1500, 0); hills(c, u, -200, 1010, 3200, '#d9a86a', 70, 2); c.restore();
  c.save(); c.translate(-px * 0.5 % 1600, 0); hills(c, u, -200, 1110, 3400, '#c48d55', 45, 5); c.restore();
  c.fillStyle = '#e3aa45'; c.fillRect(0, 1110, W, H - 1110);
  for (let i = 0; i < 9; i++) { c.beginPath(); c.moveTo(0, 1150 + i * i * 9); c.lineTo(W, 1150 + i * i * 9); stroke(c, u, 3, 'rgba(160,110,40,0.35)'); }
  c.save(); c.translate(-(px * 0.7 % 170), 0); fence(c, u, -170, W + 340, 1180); c.restore();
  c.save(); c.translate(-(px % 13), 0); wheat(c, u, -40, W + 40, 1290, 150, t, eaten, 3); c.restore();
}
function roadSet(c, t, px = 0) {
  sky(c, 0, 0, W, 1200, '#8ecae6', '#f9e8c4');
  c.save(); c.translate(-px * 0.2 % 1500, 0); hills(c, u, -200, 1060, 3200, '#b98a52', 60, 8); c.restore();
  c.fillStyle = '#c8794a'; c.fillRect(0, 1060, W, H - 1060);
  c.fillStyle = '#d99a62'; c.beginPath(); c.moveTo(0, 1250); c.lineTo(W, 1230); c.lineTo(W, 1480); c.lineTo(0, 1500); c.fill();
  const r = rng(4); for (let i = 0; i < 16; i++) { const x = ((r() * 2400 - px * 0.9) % 2400 + 2400) % 2400 - 200, y = 1100 + r() * 120;
    c.beginPath(); c.ellipse(x, y, 40 + r() * 40, 24, 0, Math.PI, 0); fillStroke(c, u, PAL.moss, LINE.inner); }
  for (let i = 0; i < 12; i++) { const x = ((i * 190 - px) % 2280 + 2280) % 2280 - 100; c.beginPath(); c.ellipse(x, 1560 + (i % 3) * 60, 12, 6, 0, 0, 7); c.fillStyle = 'rgba(90,50,30,0.35)'; c.fill(); }
}
function damSet(c, t) {
  sky(c, 0, 0, W, 1150, '#f0a35e', '#fbe0b0');
  hills(c, u, -200, 1000, 1600, '#c99a63', 50, 12);
  c.fillStyle = '#d59a5c'; c.fillRect(0, 1000, W, H - 1000);
  c.beginPath(); c.ellipse(560, 1150, 480, 95, 0, 0, 7); fillStroke(c, u, '#4f9fb3');
  for (let i = 0; i < 5; i++) { const k = (t * 0.4 + i / 5) % 1; c.beginPath(); c.ellipse(560, 1150, 120 + k * 330, 22 + k * 60, 0, 0, 7); c.lineWidth = 4; c.strokeStyle = `rgba(255,255,255,${0.4 * (1 - k)})`; c.stroke(); }
  for (let i = 0; i < 10; i++) { const x = 90 + i * 100; c.beginPath(); c.moveTo(x, 1250); c.quadraticCurveTo(x + 10, 1200, x + Math.sin(t * 2 + i) * 12, 1160); stroke(c, u, 6, PAL.moss); }
}
function deskSet(c) {
  c.fillStyle = '#7a5534'; c.fillRect(0, 0, W, H);
  for (let i = 0; i < 14; i++) { c.beginPath(); c.moveTo(0, i * 150 + 40); c.bezierCurveTo(300, i * 150 + 70, 700, i * 150 + 10, W, i * 150 + 50); stroke(c, u, 4, 'rgba(40,25,10,0.3)'); }
}

// ------------------------------------------------------------------ shots (global time t, local time lt)
const SHOTS = [];
const shot = (a, b, f, meter) => SHOTS.push({ a, b, f, meter });

function marching(c, t, lt, tBirds) {             // opening and the loop ending share this composition
  fieldSet(c, t, lt * 70);
  const k = tBirds == null ? 0 : seg(t, tBirds - 0.05, tBirds + 0.25), up = ease.back(k);
  [[MER, 250], [SOL[0], 545], [SOL[1], 835]].forEach(([p, x], i) => {
    const react = k > 0;
    walker(c, { ...p, expr: react ? 'shocked' : (i ? 'neutral' : 'smug'), seed: i * 0.3, pose: react ? { armL: [2.4, 0.5], armR: [2.6, 0.3], tilt: -0.1 } : (i ? { armR: [0.5, 1.3] } : { armR: [2.7, 0.8] }) },
      x, 1500 + (react ? -Math.max(0, Math.sin(k * 3.14)) * 60 : 0), 640, lt, react ? 0 : 1);
    if (i && !react) lewisGun(c, u, x - 85, 1240, 0.55, -0.5);
  });
  if (k > 0) { emu(c, u, { x: 640, y: 2050 + (1 - up) * 700, h: 1500, expr: 'smug', flip: true, gaze: [-0.2, 0.5], tilt: -0.1 }); burst(c, u, 900, 900, 160, seg(t, tBirds, tBirds + 0.6), PAL.mustard); }
  else { const peek = seg(lt, 1.5, 2.2) - seg(lt, 3.6, 4.0); emu(c, u, { x: 990, y: 1640 + (1 - peek) * 600, h: 700, expr: 'scheming', flip: true, gaze: [-0.8, -0.3] }); }
}

function bigYear(c, t, at, text = '1932') { const k = seg(t, at, at + 0.35); if (k <= 0) return;
  c.save(); c.translate(540, 430); const s = 2.0 - ease.out(k); c.scale(s, s); c.rotate(-0.04);
  c.font = '900 260px "Inter", sans-serif'; c.textAlign = 'center'; c.textBaseline = 'middle';
  c.lineWidth = 34; c.strokeStyle = INK; c.lineJoin = 'round'; c.strokeText(text, 0, 0); c.fillStyle = PAL.coral; c.fillText(text, 0, 0);
  c.restore(); }

function buildShots() {
  const tBirds1 = T('against'), tAbout = T('about'), tAnd = T('and', T('australia', 9)), tSo = T('so'), tEasy = T('easy'), tThe = T('the', tEasy),
    tAt = T('at', 26), tSold = T('the', 31), tSo2 = T('so', 35), tAfter = T('after'), tMer2 = T('meredith', 49), tAnd2 = T('and', 53), tBecause = T('because'),
    tBirds2 = T('against', 60), END = WORDS[WORDS.length - 1].e + 0.45;

  // S1-2: hook. Soldiers march through wheat; a sneaky emu peeks; "Against birds" -> a giant emu fills the frame.
  shot(0, tAbout, (c, t, lt) => { marching(c, t, lt, tBirds1); bigYear(c, t, 0.05); }, 1);

  // S3: the invasion on the map, emu tokens multiply, a counter climbs.
  shot(tAbout, tAnd, (c, t, lt) => {
    const zk = ease.io(seg(t, T('western') - 0.6, T('western') + 0.8)), z = lerp(1, 1.9, zk), [fx, fy] = AUP([118, -31]);
    sea(c, u, 0, 0, W, H, t);
    c.save(); c.translate(540, 900); c.scale(z, z); c.translate(-lerp(540, fx, zk), -lerp(900, fy, zk));
    const path = pathOf(AU, AUP); land(c, u, path);
    const hk = seg(t, T('western'), T('western') + 0.4);
    if (hk > 0) { c.save(); c.clip(path); const [wx] = AUP([129, 0]); c.fillStyle = `rgba(239,91,76,${0.5 * hk})`; c.fillRect(-2000, -2000, wx + 2000, 6000); c.restore(); }
    coast(c, u, path);
    const r = rng(5), n = Math.floor(ease.out(seg(t, T('emus', 6) - 0.4, T('fields'))) * 28);
    for (let i = 0; i < 28; i++) { const p = AUP([115.5 + r() * 6, -34 + r() * 6]); if (i >= n) continue; const k2 = clamp((t - (T('emus', 6) - 0.4) - i * 0.03) * 4);
      emuWalk(c, p[0] + Math.sin(t * 2 + i) * 6, p[1], 95 * ease.back(k2), t, { seed: i * 0.37, flip: i % 2 }); }
    c.restore();
    const cnt = Math.round(20000 * ease.out(seg(t, T('twenty') - 0.1, T('emus', 6) + 0.6)));
    c.save(); c.translate(540, 1390); c.rotate(-0.03); c.beginPath(); c.roundRect(-330, -95, 660, 190, 30); fillStroke(c, u, PAL.paper);
    c.font = '900 120px "Inter", sans-serif'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillStyle = PAL.coral; c.fillText(cnt.toLocaleString('en-GB'), -50, 0);
    c.restore(); emu(c, u, { x: 790, y: 1475, h: 200, expr: 'smug', flip: true, tilt: Math.sin(t * 4) * 0.15 });
    if (hk > 0) stamp(c, u, 540, 300, 'WESTERN AUSTRALIA', 'WHEAT COUNTRY');
  }, 2);

  // S4: the farmer loses everything (wheat vanishes, an emu walks off with his hat).
  shot(tAnd, tSo, (c, t, lt) => {
    const tEv = T('everything'), eat = seg(t, tAnd, tEv + 0.5) * 0.85, grab = seg(t, tEv - 0.1, tEv + 0.4);
    fieldSet(c, t, 0, eat);
    emuPeck(c, 760, 1330, 520, t, { seed: 1 }); emuPeck(c, 1010, 1300, 470, t, { seed: 2.5, flip: true });
    const [sx, sy] = shake(t, grab > 0 ? 6 : 0);
    person(c, u, { ...FARM, hat: grab > 0 ? null : 'straw', expr: grab > 0 ? 'crying' : 'shocked', x: 300 + sx, y: 1500 + sy, h: 820, pose: grab > 0 ? { armL: [2.7, 0.6], armR: [2.7, 0.6], tilt: -0.12 } : { armL: [1.2, 1.2], armR: [1.4, 0.9] } });
    if (grab > 0) { const hx = lerp(330, 640, ease.out(grab)), hy = lerp(820, 860, grab) - Math.sin(grab * 3.14) * 160; c.save(); c.translate(hx, hy); c.rotate(grab * 2.5); hat(c, u, 85, 'straw'); c.restore(); }
    wheat(c, u, -40, W + 40, 1700, 230, t, eat, 9);
  }, 3);

  // S5: Meredith arrives; two soldiers; two guns pop in; 10,000 rounds slams down.
  shot(tSo, tEasy, (c, t, lt) => {
    const tMaj = T('major'), tSol = T('soldiers'), tGun = T('machine'), tTen = T('ten');
    roadSet(c, t, 0);
    stamp(c, u, 540, 300, 'NOVEMBER 1932', 'CAMPION, W.A.');
    const mx = lerp(-200, 300, ease.out(seg(t, tMaj - 0.5, tMaj + 1.0))), walking = t < tMaj + 1.0;
    const salute = seg(t, tMaj + 1.0, tMaj + 1.3);
    if (walking) walker(c, { ...MER, expr: 'smug' }, mx, 1400, 640, t);
    else person(c, u, { ...MER, expr: 'smug', x: mx, y: 1400, h: 640, pose: { armR: [lerp(0.2, 2.9, salute), lerp(-0.1, 1.6, salute)], armL: [0.15, -0.1] } });
    [700, 900].forEach((x0, i) => { const k = seg(t, tSol - 0.2 + i * 0.25, tSol + 0.6 + i * 0.25); if (k <= 0) return;
      const x = lerp(1300, x0, ease.out(k)), hasGun = t > tGun + i * 0.2;
      if (k < 1) walker(c, { ...SOL[i], expr: 'neutral' }, x, 1330, 520, t + i); else person(c, u, { ...SOL[i], expr: hasGun ? 'laughing' : 'neutral', x, y: 1330, h: 520, pose: { armL: [0.9, 1.1], armR: [0.7, 1.2] } });
      if (hasGun) { const p2 = pop(t, tGun + i * 0.2); c.save(); c.translate(x - 20, 1140); c.scale(p2, p2); lewisGun(c, u, -130, 0, 0.55, -0.15); c.restore(); }
    });
    const ck = seg(t, tTen - 0.25, tTen + 0.05);
    if (ck > 0) { const y = lerp(-200, 1720, ease.in(ck)) + 0; crate(c, u, 560, y - 120, 640, 240, '10,000 ROUNDS'); if (ck >= 1) dust(c, 560, 1600, seg(t, tTen + 0.05, tTen + 0.8), 3, 9, 160); }
  }, 3);

  // S6: "Easy, right?" Smug close-up, thumbs-up.
  shot(tEasy, tThe, (c, t, lt) => {
    sky(c, 0, 0, W, H, '#8ecae6', '#f9e8c4'); c.save(); c.translate(540, 900); c.rotate(t * 0.15); for (let i = 0; i < 16; i++) { c.rotate(Math.PI / 8); c.beginPath(); c.moveTo(0, 0); c.lineTo(1400, -120); c.lineTo(1400, 120); c.closePath(); c.fillStyle = i % 2 ? 'rgba(255,255,255,0.18)' : 'rgba(242,179,61,0.15)'; c.fill(); } c.restore();
    const z = 1 + lt * 0.05; c.save(); c.translate(540, 960); c.scale(z, z); c.translate(-540, -960);
    person(c, u, { ...MER, expr: 'smug', gaze: [0.2, 0.1], x: 520, y: 2900, h: 2700, pose: { armR: [2.4, 1.9], tilt: 0.06 } });
    c.restore(); burst(c, u, 860, 520, 90, seg(t, tEasy + 0.1, tEasy + 0.9), '#fff6df', 8);
  }, 3);

  // S7: the emus split into groups and sprint at 50 km/h.
  shot(tThe, tAt, (c, t, lt) => {
    const tSplit = T('split'), tFifty = T('fifty'); fieldSet(c, t, 0, 0.3);
    const sk = clamp((t - tSplit) / 2.2), r = rng(21);
    const dirs = [[-1, -0.25], [1, -0.2], [-1, 0.3], [1, 0.35]];
    for (let i = 0; i < 16; i++) { const g = i % 4, [dx, dy] = dirs[g], ox = (r() - 0.5) * 220, oy = (r() - 0.5) * 120;
      const d = ease.in(sk) * 1100, x = 540 + ox * (1 + sk) + dx * d, y = 1400 + oy + dy * d * 0.7, h = 430 + (y - 1300) * 0.35;
      if (sk <= 0) emuWalk(c, x, y, h, t, { seed: i * 0.21, flip: dx < 0 }); else emuRun(c, x, y, h, t, { seed: i * 0.13, flip: dx < 0, expr: i % 3 ? 'laughing' : 'smug' });
      if (sk > 0 && sk < 1) dust(c, x - dx * 60, y, (t * 2 + i * 0.3) % 1, i, 4, 50); }
    if (sk > 0) speedLines(c, u, 0, 1150, W, 500, t, 1);
    person(c, u, { ...SOL[0], expr: sk > 0 ? 'panic' : 'scheming', x: 170, y: 1900, h: 900, pose: { armL: [0.9, 1.0], armR: [0.8, 1.2], tilt: Math.sin(t * 6) * 0.15 * (sk > 0) } });
    lewisGun(c, u, 140, 1480, 0.9, Math.sin(t * 5) * 0.4 * (sk > 0) - 0.1);
    const gk = pop(t, tFifty - 0.2, 0.4);
    if (gk > 0) { c.save(); c.translate(540, 420); c.scale(gk, gk); c.beginPath(); c.arc(0, 0, 210, Math.PI, 0); c.lineTo(210, 40); c.lineTo(-210, 40); c.closePath(); fillStroke(c, u, PAL.paper);
      for (let i = 0; i <= 6; i++) { const a = Math.PI + i * Math.PI / 6; c.beginPath(); c.moveTo(Math.cos(a) * 170, Math.sin(a) * 170); c.lineTo(Math.cos(a) * 200, Math.sin(a) * 200); stroke(c, u, 6); }
      const nk = Math.PI + ease.elastic(seg(t, tFifty, tFifty + 0.9)) * Math.PI * 0.82 + Math.sin(t * 40) * 0.03; c.beginPath(); c.moveTo(0, 0); c.lineTo(Math.cos(nk) * 170, Math.sin(nk) * 170); stroke(c, u, 12, PAL.coral);
      c.beginPath(); c.arc(0, 0, 22, 0, 7); fillStroke(c, u, INK); c.font = '900 64px "Inter", sans-serif'; c.textAlign = 'center'; c.fillStyle = INK; c.fillText('50 KM/H', 0, 120); c.restore(); }
  }, 4);

  // S8: the dam. A huge flock walks right up to the guns; the soldiers can't believe their luck.
  shot(tAt, tSold, (c, t, lt) => {
    const tFlock = T('flock'), tUp = T('up', 29); damSet(c, t); stamp(c, u, 540, 300, 'THE DAM', 'DECEMBER 1932');
    const r = rng(31), n = Math.floor(clamp((t - tFlock + 0.5) / 1.2) * 24);
    const items = []; for (let i = 0; i < 24; i++) items.push([r(), r(), i]);
    items.sort((a, b) => a[1] - b[1]).forEach(([a, b, i]) => { if (i >= n) return; const adv = ease.io(seg(t, tFlock - 0.3 + i * 0.03, tUp + 0.4));
      const y = lerp(1060, 1380, b) + adv * 140, x = lerp(560, 1000, a) + adv * -120, h = 180 + (y - 1000) * 0.9; emuWalk(c, x, y, h, t, { seed: i * 0.3, flip: true, expr: i % 5 ? 'neutral' : 'smug' }); });
    const grin = t > tFlock;
    person(c, u, { ...SOL[1], expr: grin ? 'scheming' : 'neutral', x: 240, y: 1800, h: 760, pose: { armL: [1.0, 1.0], armR: [0.9, 1.2] } });
    person(c, u, { ...MER, expr: grin ? 'laughing' : 'neutral', x: 120, y: 1700, h: 700, pose: { armR: [1.5, 0.6] } });
    lewisGun(c, u, 210, 1450, 0.85, -0.08);
  }, 5);

  // S9: waited... opened fire... and the gun jammed. (Muzzle flashes only; the shots go nowhere.)
  shot(tSold, tSo2, (c, t, lt) => {
    const tFire = T('opened'), tJam = T('jammed'); damSet(c, t);
    const firing = t >= tFire && t < tJam - 0.35, jam = seg(t, tJam, tJam + 0.25);
    const [sx, sy] = firing ? shake(t, 9, 60) : jam > 0 && jam < 1 ? shake(t, 14, 40) : [0, 0];
    c.save(); c.translate(sx, sy);
    for (let i = 0; i < 5; i++) emuWalk(c, 760 + i * 70, 1180 + (i % 2) * 40, 330, t * 0.3, { seed: i, flip: true, expr: t > tJam ? 'laughing' : 'neutral' });
    person(c, u, { ...SOL[0], expr: t > tJam + 0.1 ? 'deadpan' : t > tFire ? 'furious' : 'scheming', x: 200, y: 2050, h: 1100, pose: { armL: [1.3, 0.6], armR: [1.2, 0.8], tilt: t > tJam ? 0.12 : 0 } });
    lewisGun(c, u, 120, 1480, 1.4, -0.05, jam);
    if (firing) { const f = (t * 15) % 1; burst(c, u, 120 + 315 * 1.4, 1480 - 8, 90, f * 0.9 + 0.05, '#ffd166', 10); }
    if (t > tSold && t < tFire) { c.save(); c.globalAlpha = 0.8; c.beginPath(); c.ellipse(330, 1080, 18, 28, 0, 0, 7); c.fillStyle = '#8ecae6'; c.fill(); c.restore(); }
    c.restore();
    if (firing) bubble(c, u, 640, 700, 520, 170, 'RAT-A-TAT', pop(t, tFire, 0.25), [-1, 1]);
    if (jam > 0) { for (let i = 0; i < 3; i++) dust(c, 300 + i * 60, 1400, clamp((t - tJam - i * 0.15) / 1.2), 40 + i, 6, 90);
      bubble(c, u, 560, 700, 440, 190, 'CLUNK.', pop(t, tJam, 0.3), [-1, 1]); }
  }, 6);

  // S10: a machine gun bolted on a truck. Too bumpy to shoot; the emus overtake it.
  shot(tSo2, tAfter, (c, t, lt) => {
    const tRide = T('the', 38), tOut = T('outran'), moving = t >= tRide, sp = moving ? (t - tRide) * 900 : 0;
    roadSet(c, t, sp);
    const tk = truck(c, u, 470, 1500, 1.15, moving ? t : 0, moving ? 1 : 0);
    if (!moving) { [T('bolted'), T('machine', 36), T('truck')].forEach((tt, i) => burst(c, u, 330 + i * 70, tk.deckY - 60, 70, seg(t, tt, tt + 0.4), '#fff6df', 8));
      person(c, u, { ...SOL[1], expr: 'furious', x: 120, y: 1700, h: 600, pose: { armR: [2.0 + Math.sin(t * 18) * 0.5, 0.8] } }); }
    const hop = moving ? Math.abs(Math.sin(t * 9)) * 170 : 0;
    person(c, u, { ...SOL[0], expr: moving ? 'panic' : 'smug', x: 270, y: tk.deckY - hop, h: 430, pose: moving ? { armL: [2.6, 0.4], armR: [2.4, 0.5], legL: [0.6, -0.5], legR: [-0.4, -0.6], tilt: Math.sin(t * 13) * 0.2 } : { armR: [1.0, 1.0] } });
    c.save(); c.translate(250, tk.deckY - 40 - hop * 0.6); c.rotate(moving ? Math.sin(t * 11) * 0.5 : -0.05); lewisGun(c, u, -60, 0, 0.6, 0); c.restore();
    if (moving) { speedLines(c, u, 0, 1050, W, 600, t, 1); dust(c, 80, 1560, (t * 3) % 1, 5, 7, 110);
      for (let i = 0; i < 4; i++) { const x = lerp(-250 - i * 160, 1350 + i * 40, ease.io(seg(t, tRide + 0.8 + i * 0.25, tOut + 1.0 + i * 0.2))), lead = i === 0 && t > tOut;
        emuRun(c, x, 1720 + (i % 2) * 70, 560, t * 1.6, { seed: i * 0.4, expr: lead ? 'smug' : 'laughing', gaze: lead ? [-0.9, 0] : [0.6, 0] }); } }
  }, 7);

  // S11: the war report. Pulled out / came back / gave up: three stamps.
  shot(tAfter, tMer2, (c, t, lt) => {
    deskSet(c); c.save(); c.translate(540, 960); c.rotate(-0.03 + Math.sin(lt * 0.8) * 0.01);
    c.beginPath(); c.roundRect(-440, -640, 880, 1260, 18); c.fillStyle = PAL.paper; c.shadowColor = 'rgba(0,0,0,0.35)'; c.shadowOffsetY = 18; c.fill(); c.shadowColor = 'transparent'; stroke(c, u);
    c.font = '900 64px "Inter", sans-serif'; c.textAlign = 'center'; c.fillStyle = INK; c.fillText('WAR REPORT', 0, -530);
    c.font = '700 40px "Inter", sans-serif'; c.fillStyle = PAL.rust; c.fillText('OPERATION EMU · CAMPION, W.A.', 0, -470);
    for (let i = 0; i < 4; i++) { c.beginPath(); c.moveTo(-360, -400 + i * 40); c.lineTo(360 - (i % 2) * 140, -400 + i * 40); stroke(c, u, 6, 'rgba(31,35,64,0.25)'); }
    c.restore();
    stampText(c, u, 540, 820, 'PULLED OUT', seg(t, T('pulled'), T('pulled') + 0.5), PAL.coral, -0.12);
    stampText(c, u, 560, 1080, 'CAME BACK', seg(t, T('came'), T('came') + 0.5), PAL.navy, 0.06);
    stampText(c, u, 530, 1340, 'GAVE UP', seg(t, T('gave'), T('gave') + 0.5), PAL.coral, -0.08);
    const dance = Math.sin(t * 8); emu(c, u, { x: 900, y: 1720, h: 380, expr: 'laughing', flip: true, legs: [dance * 0.5, -dance * 0.2], lean: dance * 0.12, tilt: -dance * 0.2 });
  }, 7);

  // S12: Meredith's verdict: they could face machine guns like tanks (the thought bubble shows it).
  shot(tMer2, tAnd2, (c, t, lt) => {
    const tFace = T('face'), tTanks = T('tanks'); sky(c, 0, 0, W, H, '#cfe8f0', '#f4e9d2');
    c.fillStyle = '#c8794a'; c.fillRect(0, 1550, W, 400);
    person(c, u, { ...MER, expr: t > tTanks ? 'shocked' : 'deadpan', x: 260, y: 1820, h: 1050, gaze: [0.6, -0.6], pose: { armR: [1.4, 1.6], tilt: 0.08 } });
    const bk = pop(t, T('these') - 0.1, 0.4);
    if (bk > 0) { c.save(); c.translate(700, 650); c.scale(bk, bk);
      for (const [x, y, r] of [[-260, 470, 26], [-210, 400, 40]]) { c.beginPath(); c.arc(x, y, r, 0, 7); fillStroke(c, u, '#fffaf0'); }
      c.beginPath(); for (let i = 0; i < 14; i++) { const a = i / 14 * 6.28; c.ellipse(Math.cos(a) * 280, Math.sin(a) * 240, 90, 80, 0, 0, 7); } c.fillStyle = '#fffaf0'; c.fill();
      c.beginPath(); c.ellipse(0, 0, 330, 290, 0, 0, 7); c.fillStyle = '#fffaf0'; c.fill(); stroke(c, u, LINE.main);
      c.restore();
      const tk = pop(t, tFace, 0.45), rk = ease.out(seg(t, tFace, tTanks + 0.6)); if (tk > 0) { c.save(); c.translate(700 + lerp(-120, 20, rk), 760); c.scale(tk * 0.95, tk * 0.95);
        emu(c, u, { x: 10, y: 60, h: 420, expr: t > tTanks ? 'laughing' : 'scheming', hat: 'helm', gaze: [0.6, 0] });
        c.beginPath(); c.roundRect(-210, -10, 420, 140, 26); fillStroke(c, u, PAL.moss); c.beginPath(); c.roundRect(150, 20, 190, 34, 10); fillStroke(c, u, '#55722e');
        c.beginPath(); c.roundRect(-240, 110, 480, 90, 45); fillStroke(c, u, '#3f4450'); for (let i = 0; i < 6; i++) { c.beginPath(); c.arc(-190 + i * 76, 155, 26, 0, 7); fillStroke(c, u, '#8a8f99', LINE.inner); c.beginPath(); c.moveTo(-190 + i * 76, 155); c.lineTo(-190 + i * 76 + Math.cos(t * 9) * 22, 155 + Math.sin(t * 9) * 22); stroke(c, u, 4); }
        c.restore(); }
      burst(c, u, 940, 470, 80, seg(t, tTanks, tTanks + 0.6), PAL.coral, 10); }
  }, 8);

  // S13: "And the emus? They stayed." An emu in Meredith's hat owns the field.
  shot(tAnd2, tBecause, (c, t, lt) => {
    const tStay = T('stayed'); fieldSet(c, t, 0, 0.6);
    const r = rng(77); for (let i = 0; i < 7; i++) { const k = pop(t, tStay + 0.05 + i * 0.07, 0.3); emu(c, u, { x: 80 + r() * 920, y: 1300 + 380 * (1 - k), h: 380, expr: i % 2 ? 'laughing' : 'smug', flip: i % 2, gaze: [0, 0.3] }); }
    c.fillStyle = '#e3aa45'; c.fillRect(0, 1300, W, 40); wheat(c, u, -40, W + 40, 1340, 120, t, 0.5, 13);
    const x = lerp(1250, 560, ease.out(seg(t, tAnd2, tStay - 0.1))), stopped = t > tStay - 0.1;
    if (stopped) emu(c, u, { x, y: 1720, h: 1050, expr: 'smug', hat: 'slouch', gaze: [-0.2, 0.6], tilt: -0.08 + Math.sin(t * 3) * 0.04, legs: [0.15, -0.1], flip: true });
    else emuWalk(c, x, 1720, 1050, t, { flip: true, hat: 'slouch', expr: 'scheming' });
  }, 8);

  // S14: the loop. Same composition as the opening; "Against birds" pops the giant emu again.
  shot(tBecause, END, (c, t, lt) => { marching(c, t, lt, tBirds2); bigYear(c, t, T('1932', 56)); }, 8);
  return END;
}

let END = 0;
export function duration() { if (!END) END = buildShots(); return END; }

export function draw(c, t) {
  duration();
  const s = SHOTS.find(x => t >= x.a && t < x.b) || SHOTS[SHOTS.length - 1], lt = t - s.a;
  c.save(); c.fillStyle = PAL.paper; c.fillRect(0, 0, W, H);
  const z = 1 + 0.06 * (1 - ease.out(clamp(lt / 0.45))) + lt * 0.006;          // punch-in on every cut + a slow push
  c.translate(540, 960); c.scale(z, z); c.translate(-540, -960);
  s.f(c, t, lt); c.restore();
  vignette(c, 0.28);
  const cp = CAPS.find(x => t >= x.s && t < x.e);
  if (cp) { const key = cp.words.map((w, i) => KEY.test(w.replace(/,/g, '')) ? i : -1).filter(i => i >= 0);
    caption(c, u, 540, 1640, cp.words.join(' '), key, 0.85 + 0.15 * ease.back(clamp((t - cp.s) / 0.18))); }
  const prev = SHOTS[Math.max(0, SHOTS.indexOf(s) - 1)].meter, lvl = s.meter;
  mayhemMeter(c, u, 190, 175, lt < 0.4 ? prev : lvl);
  if (lt < 0.06 && s.a > 0) wash(c, '#fff6df', 0.35);
  c.drawImage(GRAIN, 0, 0);
}
