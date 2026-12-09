// The Great Emu War (1932), demo v2 (user brief 2026-12-09): layered sets, varied cameras (tracking, overhead,
// over-the-shoulder, inserts, close-ups), acting secondary characters, a stronger hook, verified facts (FACTS_emu_war.md).
// Same narration take as v1. Non-graphic: no bird is ever shown hurt.
import { INK, PAL, LINE, stroke, fillStroke, rng, caption, mayhemMeter } from '../engine/style.js';
import { person, hat } from '../engine/character.js';
import { emu2, emuHeadCU, emuTop, act } from '../engine/cast.js';
import { projector, pathOf, sea, land, coast, route, pin, stamp } from '../engine/map.js';
import { clamp, lerp, ease, seg, pop, walk, shake, lewisGun, truck, crate, burst, bubble, wash, vignette, stampText, dust, speedLines } from '../engine/kit.js';
import { wheatbelt, drawWheatbelt, wheatBand, blit, plane, gumTree, saltbush, tuft, rock, stook, bellTent, postsAndWire, motes, cached, mix } from '../engine/sets.js';

const W = 1080, H = 1920, u = 1;
let WORDS = [], AU = null, CAPS = [], GRAIN, FARM, BUSH, DAM, CAMP, END = 0;
const SHOTS = [];
const KEY = /^(1932|war|birds|twenty|thousand|emus|everything|november|meredith|two|ten|rounds|easy|fifty|kilometres|hour|dam|jammed|truck|bumpy|outran|week|back|good|tanks|stayed)$/i;
export const T = (w, after = 0) => { const x = WORDS.find(k => k.s >= after - 1e-3 && k.w.toLowerCase().replace(/[^a-z0-9]/g, '') === w); if (!x) throw new Error('no word ' + w); return x.s; };

export function setup(data) {
  WORDS = data.words; const topo = window.topojson, w = data.world;
  AU = topo.feature(w, w.objects.countries).features.find(f => f.properties.name === 'Australia').geometry;
  GRAIN = cached('grain', W, H, g => { const img = g.createImageData(W, H), r = rng(11); for (let i = 0; i < img.data.length; i += 4) { const v = r() * 255; img.data[i] = img.data[i + 1] = img.data[i + 2] = v; img.data[i + 3] = 12; } g.putImageData(img, 0, 0); });
  FARM = wheatbelt('farm');
  BUSH = wheatbelt('bush', { farm: false, stooks: false, ground: '#cf8a52', sky0: '#79b9d6', sky1: '#f6e2bb' });
  DAM = wheatbelt('dam', { farm: false, stooks: false, ground: '#d59a5c', sky0: '#ee9a5c', sky1: '#fbe0b0' });
  CAMP = wheatbelt('camp', { farm: false, stooks: false, ground: '#c98f5a', sky0: '#6d5a8a', sky1: '#f2a564' });
  let cur = []; const flush = () => { if (cur.length) CAPS.push({ s: cur[0].s, words: cur.map(x => x.w.replace(/[^\w,']/g, '').toUpperCase()) }); cur = []; };
  WORDS.forEach(x => { cur.push(x); if (x.end || x.comma || cur.length === 3 || (cur.length === 2 && x.w.length > 7)) flush(); }); flush();
  CAPS.forEach((cp, i) => cp.e = i + 1 < CAPS.length ? Math.min(CAPS[i + 1].s, cp.s + 2.2) : cp.s + 1.2);
}

// ------------------------------------------------------------------ cast
const MER = { costume: 'soldier', hat: 'slouch', skin: 0, moustache: '#5b3a29' };
const S1 = { costume: 'soldier', hat: 'slouch', skin: 2 }, S2 = { costume: 'soldier', hat: 'slouch', skin: 3, moustache: '#2c2230' };
const FARMER = { costume: 'farmer', hat: 'straw', skin: 1, beard: '#c9c3bb' }, FARMER2 = { costume: 'farmer', hat: 'hair', hairCol: 2, skin: 3 };
const walker = (c, p, x, y, h, ph, amt = 1, extra = {}) => { const w = walk(ph, amt); person(c, u, { ...p, x, y: y - w.bob, h, pose: { ...w, ...extra } }); };
const tag = (c, text, sub, k, y = 300) => { if (k > 0) { c.save(); c.globalAlpha = clamp(k * 3); stamp(c, u, 540, y, text, sub); c.restore(); } };
const badge = (c, text, x, y, col = PAL.teal) => { c.save(); c.font = '900 34px "Inter", sans-serif'; const w = c.measureText(text).width + 40; c.beginPath(); c.roundRect(x - w / 2, y - 30, w, 60, 30); fillStroke(c, u, col, 5); c.fillStyle = '#fff6df'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(text, x, y + 2); c.restore(); };
function casings(c, x, y, t0, t, t1) { const r = rng(7); for (let i = 0; i < 40; i++) { const ts = t0 + i * 0.07; if (ts > t1 || t < ts) continue; const a = t - ts; if (a > 0.8) continue;
  const vx = 180 + r() * 160, vy = -500 - r() * 200; c.save(); c.translate(x - vx * a, y + vy * a + 1400 * a * a); c.rotate(a * 20); c.fillStyle = '#d9a441'; c.strokeStyle = INK; c.lineWidth = 3; c.beginPath(); c.rect(-9, -4, 18, 8); c.fill(); c.stroke(); c.restore(); } }
function blurred(c, px, fn) { c.save(); c.filter = `blur(${px}px)`; fn(); c.restore(); }

// ------------------------------------------------------------------ shots
const shot = (a, b, meter, f) => SHOTS.push({ a, b, meter, f });

// Hook (and loop ending): a Lewis-gun team fires at a stampede that doesn't care; a hat flies; then the giant emu.
function hook(c, t, lt, tBirds, tYear) {
  if (t >= tBirds) {                                     // "Against birds": extreme close-up, shallow depth of field
    const k = t - tBirds; blurred(c, 7, () => drawWheatbelt(c, FARM, { x: 500, y: -80, z: 1.5 }, t, [800, 1150, 300]));
    blurred(c, 4, () => { for (let i = 0; i < 3; i++) emu2(c, u, { x: 150 + i * 330, y: 1500, h: 380, gait: 'walk', ph: t * 1.3 + i * 0.3, flip: i % 2, expr: 'neutral', seed: i }); wheatBand(c, -20, 1100, 1650, 220, t, 0, 4); });
    const z = 1 + ease.back(clamp(k / 0.3)) * 0.06; c.save(); c.translate(540, 900); c.scale(z, z); c.translate(-540, -900);
    emuHeadCU(c, u, 470, 760 + (1 - ease.out(clamp(k / 0.25))) * 900, 270, k > 0.55 && k < 0.7 ? 'laughing' : 'deadpan', [-0.45, 0.25], -0.08);
    c.restore(); return;
  }
  const cam = { x: lt * 140, y: 0, z: 1.05 }; drawWheatbelt(c, FARM, cam, t, [1100, 1150, 300]);
  const r = rng(3);                                      // midground stampede, right to left, unbothered
  for (let i = 0; i < 9; i++) { const sp = 380 + r() * 160, x = ((1500 + i * 230 - lt * sp) % 1700 + 1700) % 1700 - 200, y = 1180 + r() * 160;
    emu2(c, u, { x, y, h: 300 + (y - 1180) * 0.8, gait: 'run', ph: t * 2.4 + i * 0.3, flip: true, expr: i % 3 ? 'laughing' : 'smug', seed: i }); dust(c, x + 110, y, (t * 2 + i * 0.37) % 1, i, 4, 60); }
  wheatBand(c, -20, 1100, 1420, 160, t, 0, 7);
  const firing = (lt % 1.4) < 0.9, [sx, sy] = firing ? shake(t, 5, 55) : [0, 0];
  c.save(); c.translate(sx, sy);
  person(c, u, { ...S1, expr: firing ? 'furious' : 'panic', x: 330, y: 1800, h: 820, pose: { lean: 0.12, armL: [1.3, 0.7], armR: [1.1, 0.9] } });
  lewisGun(c, u, 300, 1590, 1.15, -0.2, 0); if (firing) burst(c, u, 300 + Math.cos(-0.2) * 370, 1590 - 80, 80, (t * 14) % 1 * 0.9 + 0.05, '#ffd166', 10);
  c.restore(); casings(c, 360, 1560, 0.1, t, 4.6);
  const hk = seg(lt, 2.2, 3.4);                         // an emu vaults the loader; his hat goes
  walker(c, { ...S2, hat: hk > 0.1 ? null : 'slouch', expr: hk > 0.1 ? 'shocked' : 'neutral' }, 820, 1850, 720, 0, 0, hk > 0.1 ? { armL: [2.6, 0.4], armR: [2.6, 0.4], tilt: -0.15 } : { armL: [1.2, 1.0], armR: [1.5, 0.6] });
  if (hk > 0 && hk < 1) { emu2(c, u, { x: lerp(1250, -200, hk), y: 1500 - Math.sin(hk * Math.PI) * 650, h: 620, gait: 'run', ph: t * 2.6, flip: true, expr: 'laughing', squash: -0.2 }); }
  if (hk > 0.1) { const k2 = clamp((hk - 0.1) / 0.9); c.save(); c.translate(lerp(830, 300, k2), 1120 - Math.sin(k2 * Math.PI) * 520); c.rotate(k2 * 9); hat(c, u, 150, 'slouch'); c.restore(); }
  tag(c, 'WESTERN AUSTRALIA', '1932', seg(t, tYear, tYear + 0.3), 300);
}

function buildShots() {
  const tB1 = T('against'), tAbout = T('about'), tWest = T('western'), tAnd = T('and', tWest), tEv = T('everything'), tSo = T('so'), tMaj = T('major'), tSol = T('soldiers'), tGun = T('machine'), tTen = T('ten'),
    tEasy = T('easy'), tThe = T('the', tEasy), tSplit = T('split'), tSprint = T('sprinted'), tFifty = T('fifty'), tAt = T('at', 26), tFlock = T('flock'), tWalk = T('walked'), tSold = T('the', 31), tFire = T('opened'), tAndG = T('and', tFire), tJam = T('jammed'),
    tSo2 = T('so', 35), tRide = T('the', 38), tAndE = T('and', 41), tAfter = T('after'), tPull = T('pulled'), tCame = T('came'), tGave = T('gave'), tMer2 = T('meredith', 49), tFace = T('face'), tTanks = T('tanks'), tAnd2 = T('and', 53), tStay = T('stayed'), tBec = T('because'), tYear2 = T('1932', 56), tB2 = T('against', 60);
  END = WORDS[WORDS.length - 1].e + 0.45;

  shot(0, tAbout, 2, (c, t, lt) => hook(c, t, lt, tB1, 0.05));

  // MAP: inland emus flood the wheat belt (arrows + walking tokens + vanishing wheat icons), zoom to Campion, dive in.
  shot(tAbout, tAnd, 3, (c, t, lt) => {
    const P = projector([111, -45, 156, -9], 40, 330, 1000, 900), camp = P([118.4, -31.05]), zk = ease.io(seg(t, tWest - 0.5, tWest + 0.7)), dive = ease.in(seg(t, tAnd - 0.45, tAnd));
    const z = lerp(1, 2.4, zk) * (1 + dive * 6), fx = lerp(540, camp[0], zk), fy = lerp(780, camp[1], zk);
    sea(c, u, 0, 0, W, H, t * 3);
    c.save(); c.translate(540, 860); c.scale(z, z); c.translate(-fx, -fy);
    const path = pathOf(AU, P); land(c, u, path, '#f1e2bf');
    c.save(); c.clip(path); const [wx] = P([129, 0]); c.fillStyle = 'rgba(239,91,76,0.28)'; c.fillRect(-500, -500, wx + 500, 3000);
    const r = rng(9); for (let i = 0; i < 26; i++) { const p = P([114 + r() * 12, -14 - r() * 22]); gumTree(c, p[0], p[1], 24 + r() * 8, i, 0, '#f1e2bf'); }
    c.restore(); coast(c, u, path);
    const [bx, by0] = P([129, -14.9]), [, by1] = P([129, -31.7]); c.save(); c.setLineDash([10, 9]); c.beginPath(); c.moveTo(bx, by0); c.lineTo(bx, by1); stroke(c, u, 3.5); c.restore();
    const belt = []; const rb = rng(21); for (let i = 0; i < 26; i++) belt.push(P([115.6 + rb() * 5.5, -34.2 + rb() * 6.5]));
    const ek = seg(t, T('emus', 6) - 0.3, T('fields') + 0.3);
    belt.forEach(([x, y], i) => { const gone = ek * 30 > i + 4; if (!gone) stook(c, x, y, 34 / Math.sqrt(z)); });
    for (let a = 0; a < 3; a++) { const s = P([126 + a, -24 - a * 3]), e2 = P([119.5, -30 - a * 1.2]); route(c, u * 0.6, [s, [(s[0] + e2[0]) / 2, (s[1] + e2[1]) / 2 - 20], e2], clamp(ek * 1.6 - a * 0.15)); }
    const re = rng(5); for (let i = 0; i < 12; i++) { const tk = clamp(ek * 1.4 - i * 0.05), s = P([125 + re() * 3, -23 - re() * 6]), e2 = belt[i % belt.length];
      if (tk <= 0) continue; const x = lerp(s[0], e2[0] + (re() - 0.5) * 20, ease.io(tk)), y = lerp(s[1], e2[1] + (re() - 0.5) * 20, ease.io(tk));
      emu2(c, u, { x, y, h: 62 / z, gait: tk < 1 ? 'run' : 'peck', ph: t * 2.5 + i * 0.3, flip: true, expr: 'smug', seed: i }); }
    if (zk > 0.3) { pin(c, u * 0.5, camp[0], camp[1]); const pe = P([115.86, -31.95]); c.beginPath(); c.arc(pe[0], pe[1], 4, 0, 7); fillStroke(c, u * 0.5, INK); c.font = '800 13px "Inter", sans-serif'; c.fillStyle = INK; c.fillText('Perth', pe[0] - 38, pe[1] + 4); c.fillText('Campion', camp[0] + 8, camp[1] - 18); }
    c.restore();
    const cnt = Math.round(20000 * ease.out(seg(t, T('twenty') - 0.1, T('emus', 6) + 0.6)));
    c.save(); c.translate(540, 1420); c.rotate(-0.03); c.beginPath(); c.roundRect(-360, -100, 720, 200, 30); fillStroke(c, u, PAL.paper);
    c.font = '900 110px "Inter", sans-serif'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillStyle = PAL.coral; c.fillText('≈' + cnt.toLocaleString('en-GB'), -70, -8); c.font = '800 34px "Inter", sans-serif'; c.fillStyle = INK; c.fillText('EMUS (ESTIMATE)', -70, 62); c.restore();
    emu2(c, u, { x: 800, y: 1510, h: 230, gait: 'walk', ph: t * 1.5, flip: true, expr: 'smug' });
    if (zk > 0.2) tag(c, 'THE WHEAT BELT', 'WESTERN AUSTRALIA', zk, 1150);
    wash(c, '#fff6df', dive);
  });

  // FARM: emus flatten the fence and the crop; the farmer charges out; one emu steals his hat. A neighbour shakes a fist.
  shot(tAnd, tSo, 3, (c, t, lt) => {
    const cam = { x: 200 + lt * 40, y: 0, z: 1.08 }, eat = seg(t, tAnd, tEv + 0.6) * 0.85, grab = seg(t, tEv - 0.1, tEv + 0.6);
    drawWheatbelt(c, FARM, cam, t, [1000, 1140, 260]);
    postsAndWire(c, -60, 1200, 1330, 120, 220, lt > 0.5 ? 3 : -1);
    if (lt > 0.4 && lt < 1.2) dust(c, 640, 1330, seg(lt, 0.4, 1.2), 9, 8, 100);
    emu2(c, u, { x: 690, y: 1360, h: 420, gait: lt < 0.6 ? 'run' : 'peck', ph: t * 2.2, flip: true, expr: 'smug', seed: 2 });
    emu2(c, u, { x: 960, y: 1420, h: 470, gait: 'peck', ph: t * 1.7 + 0.4, flip: true, expr: 'laughing', seed: 3 });
    walker(c, { ...FARMER2, expr: 'furious' }, 120, 1340, 380, 0, 0, { armR: [2.6 + Math.sin(t * 14) * 0.25, 0.9], armL: [0.3, 0.2] });
    wheatBand(c, -20, 1100, 1560, 200, t, eat, 5);
    const run = lt < 1.0, fxp = run ? lerp(-150, 330, ease.out(seg(lt, 0, 1.0))) : 330;
    const pose = grab > 0 ? { armL: [2.8, 0.5], armR: [2.8, 0.5], tilt: -0.15 } : act(lt, [[0, { armL: [1.6, 1], armR: [2.6, 0.4] }], [0.5, { armL: [2.4, 0.6], armR: [1.4, 1.0] }], [1, { armL: [1.6, 1], armR: [2.6, 0.4] }]]);
    if (run) walker(c, { ...FARMER, expr: 'furious' }, fxp, 1820, 860, t * 2.5, 1.6, pose);
    else person(c, u, { ...FARMER, hat: grab > 0.05 ? null : 'straw', expr: grab > 0 ? 'crying' : 'shocked', x: fxp, y: 1820 - (grab > 0 ? Math.max(0, Math.sin(grab * 9)) * 30 : 0), h: 860, pose });
    if (grab > 0.05) { const k2 = clamp((grab - 0.05) / 0.95), hx = lerp(330, 760, ease.out(k2)), hy = lerp(860, 1050, k2) - Math.sin(k2 * 3.14) * 260; c.save(); c.translate(hx, hy); c.rotate(k2 * 4); hat(c, u, 120, 'straw'); c.restore(); }
    wheatBand(c, -20, 1100, 1930, 280, t, eat * 0.6, 8);
  });

  // ARRIVAL: the army truck rolls in; Meredith hops down and salutes; two soldiers raise two Lewis guns; farmers cheer.
  shot(tSo, tTen - 0.05, 3, (c, t, lt) => {
    const cam = { x: lt * 25, y: 0, z: 1 }; drawWheatbelt(c, BUSH, cam, t);
    const tx = lerp(-500, 650, ease.out(seg(t, tSo - 0.2, tMaj - 0.1))), moving = t < tMaj - 0.1, tr = truck(c, u, tx, 1460, 1.0, moving ? t : 0, moving ? 0.6 : 0);
    if (moving) dust(c, tx - 330, 1450, (t * 2.5) % 1, 2, 8, 120);
    [[90, FARMER, 'laughing'], [210, FARMER2, 'laughing']].forEach(([x, p, e], i) => person(c, u, { ...p, expr: t > tGun ? e : 'neutral', x, y: 1330, h: 330, pose: t > tGun ? { armL: [2.6 + Math.sin(t * 12 + i) * 0.2, 0.3], armR: [2.6 - Math.sin(t * 12 + i) * 0.2, 0.3] } : {} }));
    const hop = seg(t, tMaj, tMaj + 0.5), mx = lerp(tx + 200, 380, ease.out(hop)), my = 1700 - Math.sin(hop * 3.14) * 160 - (1 - hop) * 150;
    if (t >= tMaj) person(c, u, { ...MER, expr: 'smug', x: mx, y: Math.min(1700, my), h: 700, pose: act(t, [[tMaj, { armR: [1.8, 0.4], armL: [1.8, 0.4] }], [tMaj + 0.5, { armR: [0.3, 0], armL: [0.2, 0] }], [tMaj + 0.9, { armR: [2.9, 1.7], armL: [0.15, -0.1] }], [tSol, { armR: [2.9, 1.7] }], [tSol + 0.4, { armR: [1.2, 0.9], armL: [0.15, -0.1] }]]) });
    [[700, S1], [930, S2]].forEach(([x0, p], i) => { const k = seg(t, tSol - 0.3 + i * 0.25, tSol + 0.3 + i * 0.25); if (k <= 0) return;
      const x = lerp(tx + 80, x0, ease.out(k)), y = 1640 - Math.sin(k * 3.14) * 140, up = pop(t, tGun + i * 0.25, 0.4);
      person(c, u, { ...p, expr: up > 0 ? 'laughing' : 'neutral', x, y, h: 560, pose: up > 0 ? { armL: [2.7, 0.3], armR: [2.7, 0.3] } : { armL: [0.6, 0.6], armR: [0.6, 0.6] } });
      if (up > 0) { c.save(); c.translate(x, y - 560 * 0.98 - 30 * up); c.scale(up, up); lewisGun(c, u, -200, 0, 0.8, 0); c.restore(); } });
    tag(c, 'NOVEMBER 1932', 'CAMPION, W.A.', seg(t, T('november') - 0.1, T('november') + 0.3), 300);
    badge(c, 'MAJOR G.P.W. MEREDITH', 540, 470, PAL.navy);
  });

  // INSERT (low angle): crates slam down, stencilled 10,000 ROUNDS; an emu peeks over the stack.
  shot(tTen - 0.05, tEasy, 3, (c, t, lt) => {
    blurred(c, 5, () => drawWheatbelt(c, BUSH, { x: 300, y: -250, z: 1.3 }, t));
    for (let i = 0; i < 3; i++) { const k = seg(t, tTen - 0.05 + i * 0.22, tTen + 0.17 + i * 0.22), y = lerp(-400, [1650, 1650, 1370][i], ease.in(k)); if (k <= 0) continue;
      crate(c, u, [310, 770, 540][i], y, 420, 280, i === 2 ? '10,000 ROUNDS' : ''); if (k >= 1) dust(c, [310, 770, 540][i], [1650, 1650, 1370][i], seg(t, tTen + 0.17 + i * 0.22, tTen + 0.9 + i * 0.22), i, 8, 130); }
    const pk = seg(t, tEasy - 0.9, tEasy - 0.4); if (pk > 0) emu2(c, u, { x: 900, y: 1700 + (1 - ease.out(pk)) * 400, h: 900, expr: 'scheming', flip: true, gaze: [-0.8, 0.3] });
    badge(c, 'FACT: 10,000 ROUNDS OF AMMUNITION', 540, 470, PAL.teal);
    c.fillStyle = '#c8794a'; c.fillRect(0, 1650, W, 300);
  });

  // "Easy, right?": smug close-up; an emu strolls past behind him (out of focus).
  shot(tEasy, tThe, 3, (c, t, lt) => {
    blurred(c, 8, () => { drawWheatbelt(c, BUSH, { x: 600, y: -200, z: 1.6 }, t); emu2(c, u, { x: lerp(1300, -300, lt / 1.2), y: 1450, h: 700, gait: 'walk', ph: t * 1.4, flip: true, expr: 'smug' }); });
    person(c, u, { ...MER, expr: 'smug', gaze: [0.2, 0.1], x: 500, y: 2950, h: 2700, pose: { armR: [2.4, 1.9], tilt: 0.06 + Math.sin(lt * 3) * 0.02 } });
    burst(c, u, 880, 560, 80, seg(t, tEasy + 0.1, tEasy + 0.9), '#fff6df', 8);
  });

  // OVERHEAD: the flock splits into small groups and scatters from the guns.
  shot(tThe, tSprint, 4, (c, t, lt) => {
    const bg = cached('overhead', W, H, g => { g.fillStyle = '#d9a24b'; g.fillRect(0, 0, W, H); const r = rng(2);
      for (let y = 0; y < H; y += 26) { g.beginPath(); g.moveTo(0, y); g.lineTo(W, y + 8); g.lineWidth = 10; g.strokeStyle = 'rgba(170,110,40,0.25)'; g.stroke(); }
      for (let i = 0; i < 14; i++) { const x = r() * W, y = r() * H; g.beginPath(); g.arc(x, y, 60 + r() * 40, 0, 7); g.fillStyle = 'rgba(31,35,64,0.18)'; g.fill(); g.beginPath(); g.arc(x - 10, y - 10, 55 + r() * 30, 0, 7); g.fillStyle = '#6e8452'; g.fill(); g.lineWidth = 5; g.strokeStyle = INK; g.stroke(); }
      for (let i = 0; i < 8; i++) postsAndWire(g, -50, W + 50, 1700, 0, 160); });
    c.save(); const z = 1.15 - lt * 0.03; c.translate(540, 960); c.scale(z, z); c.translate(-540, -960); c.drawImage(bg, 0, 0);
    const sk = clamp((t - tSplit + 0.1) / 2.4), r = rng(4), dirs = [-3.1, -2.05, -1.05, 0.0];
    for (let i = 0; i < 28; i++) { const g = i % 4, a = dirs[g] + (r() - 0.5) * 0.15, ox = (r() - 0.5) * 300, oy = (r() - 0.5) * 260, d = ease.out(sk) * 640;
      const x = 540 + ox * (1 - ease.out(sk) * 0.75) + Math.cos(a) * d, y = 820 + oy * (1 - ease.out(sk) * 0.75) + Math.sin(a) * d * 0.9;
      if (sk > 0) for (let k = 1; k < 4; k++) { c.beginPath(); c.arc(x - Math.cos(a) * k * 50, y - Math.sin(a) * k * 50, 20 + k * 10, 0, 7); c.fillStyle = `rgba(240,220,180,${0.3 - k * 0.07})`; c.fill(); }
      emuTop(c, u, x, y, 110, sk > 0 ? a : -Math.PI / 2 + (r() - 0.5), t * 3 + i * 0.2, sk > 0 ? 1 : 0.2); }
    for (const [x, rot] of [[440, 0], [640, 0.1]]) { c.save(); c.translate(x, 1560); c.rotate(rot); c.beginPath(); c.ellipse(0, 0, 95, 80, 0, 0, 7); fillStroke(c, u, '#9c8656'); c.beginPath(); c.ellipse(0, 0, 50, 42, 0, 0, 7); fillStroke(c, u, '#8d7a4f');
      c.beginPath(); c.ellipse(0, 110, 70, 50, 0, 0, 7); fillStroke(c, u, '#a08a5a'); c.restore(); }
    c.save(); c.translate(540, 1470); c.rotate(-Math.PI / 2 + Math.sin(t * 6) * 0.5 * (sk > 0)); c.beginPath(); c.roundRect(-20, -20, 260, 40, 14); fillStroke(c, u, '#5c626e'); c.beginPath(); c.arc(60, 0, 46, 0, 7); fillStroke(c, u, '#3f4450'); c.restore();
    c.restore(); badge(c, 'FACT: THEY SCATTERED INTO SMALL GROUPS', 540, 470, PAL.teal);
  });

  // TRACKING: one emu at full sprint; a soldier gives chase and gives up; the speedometer says 50.
  shot(tSprint, tAt, 4, (c, t, lt) => {
    const cam = { x: lt * 1400, y: -60, z: 1.1 }; drawWheatbelt(c, BUSH, cam, t);
    speedLines(c, u, 0, 900, W, 900, t, 1);
    emu2(c, u, { x: 620, y: 1640, h: 900, gait: 'run', ph: t * 3, expr: 'smug', gaze: [-0.8, 0], seed: 4 }); dust(c, 320, 1640, (t * 3) % 1, 3, 8, 140);
    const sx = lerp(260, -300, ease.in(seg(lt, 0, 1.8))); walker(c, { ...S1, expr: 'panic' }, sx, 1700, 560, t * 3, 1.8, { lean: -0.15, armL: [2.5, 0.4], armR: [2.5, 0.4] });
    wheatBand(c, -20, 1100, 1930, 150, t, 0.4, 9);
    const gk = pop(t, tFifty - 0.2, 0.4); if (gk > 0) { c.save(); c.translate(540, 470); c.scale(gk, gk); c.beginPath(); c.arc(0, 0, 210, Math.PI, 0); c.lineTo(210, 40); c.lineTo(-210, 40); c.closePath(); fillStroke(c, u, PAL.paper);
      for (let i = 0; i <= 6; i++) { const a = Math.PI + i * Math.PI / 6; c.beginPath(); c.moveTo(Math.cos(a) * 170, Math.sin(a) * 170); c.lineTo(Math.cos(a) * 200, Math.sin(a) * 200); stroke(c, u, 6); }
      const nk = Math.PI + ease.elastic(seg(t, tFifty, tFifty + 0.9)) * Math.PI * 0.82 + Math.sin(t * 40) * 0.03; c.beginPath(); c.moveTo(0, 0); c.lineTo(Math.cos(nk) * 170, Math.sin(nk) * 170); stroke(c, u, 12, PAL.coral);
      c.beginPath(); c.arc(0, 0, 22, 0, 7); fillStroke(c, u, INK); c.font = '900 60px "Inter", sans-serif'; c.textAlign = 'center'; c.fillStyle = INK; c.fillText('UP TO 50 KM/H', 0, 115); c.restore(); }
  });

  // DAM, over the shoulder: two soldiers hide behind saltbush; a huge flock wanders right up to the water.
  shot(tAt, tWalk + 0.4, 5, (c, t, lt) => {
    const cam = { x: 400, y: 0, z: 1.05 + lt * 0.03 }; drawWheatbelt(c, DAM, cam, t);
    plane(c, cam, 0.7, () => { c.beginPath(); c.ellipse(700, 1170, 520, 90, 0, 0, 7); fillStroke(c, u, '#4f9fb3'); for (let i = 0; i < 4; i++) { const k = (t * 0.4 + i / 4) % 1; c.beginPath(); c.ellipse(700, 1170, 150 + k * 330, 25 + k * 55, 0, 0, 7); c.lineWidth = 4; c.strokeStyle = `rgba(255,255,255,${0.4 * (1 - k)})`; c.stroke(); }
      gumTree(c, 260, 1130, 420, 7); gumTree(c, 1160, 1120, 380, 9); });
    const r = rng(31), n = Math.floor(clamp((t - tFlock + 0.6) / 1.2) * 26), items = []; for (let i = 0; i < 26; i++) items.push([r(), r(), i]);
    items.sort((a, b) => a[1] - b[1]).forEach(([a, b, i]) => { if (i >= n) return; const adv = ease.io(seg(t, tFlock - 0.4 + i * 0.04, tWalk + 0.6));
      const y = lerp(1100, 1290, b) + adv * 90, x = lerp(560, 1120, a) - adv * 160, h = 150 + (y - 1080) * 0.9; emu2(c, u, { x, y, h, gait: adv > 0 && adv < 1 ? 'walk' : 'peck', ph: t * 1.3 + i * 0.3, flip: true, expr: 'neutral', seed: i }); });
    for (let i = 0; i < 6; i++) saltbush(c, i * 220 - 40, 1700, 330, i % 2 ? '#8b9a70' : '#9aaa7e');
    person(c, u, { ...S2, back: true, x: 170, y: 2250, h: 950, pose: { armL: [1.0, 1.0], armR: [1.0, 1.0] } });
    person(c, u, { ...MER, back: true, x: 930, y: 2280, h: 950, pose: { armL: [0.8, 1.1], armR: [0.9, 1.0], tilt: Math.sin(t * 2) * 0.05 } });
    c.save(); c.translate(560, 1720); c.rotate(-0.05); lewisGun(c, u, -150, 0, 0.9, 0); c.restore();
    tag(c, 'THE DAM AMBUSH', 'NOVEMBER 1932', seg(t, tAt, tAt + 0.3), 300);
  });

  // REVERSE, front: the gunners grin and wait (sweat).
  shot(tWalk + 0.4, tFire, 5, (c, t, lt) => {
    blurred(c, 5, () => drawWheatbelt(c, DAM, { x: 0, y: -150, z: 1.3 }, t));
    person(c, u, { ...S1, expr: lt < 1.2 ? 'scheming' : 'panic', gaze: [Math.sin(t * 5) * 0.7, 0], x: 330, y: 2350, h: 1700, pose: { armL: [1.1, 0.9], armR: [1.0, 1.0] } });
    person(c, u, { ...MER, expr: 'scheming', gaze: [0.8, 0], x: 860, y: 2200, h: 1300, pose: { armR: [1.4, 1.2], tilt: 0.06 } });
    c.save(); c.translate(240, 1800); lewisGun(c, u, 0, 0, 1.4, 0.0); c.restore();
  });

  // FIRE: side view, muzzle flashes, casings fly; the emus scatter in a flapping panic (comic, unharmed).
  shot(tFire, tJam, 6, (c, t, lt) => {
    const cam = { x: 400 + lt * 30, y: 0, z: 1.1 }; drawWheatbelt(c, DAM, cam, t);
    const r = rng(17); for (let i = 0; i < 10; i++) { const x = 650 + r() * 500 + lt * 300 * (r() - 0.2), y = 1250 + r() * 200; emu2(c, u, { x, y, h: 300 + (y - 1250) * 0.7, gait: 'run', ph: t * 3 + i, flip: r() > 0.5, expr: 'panic', seed: i, squash: Math.sin(t * 20 + i) * 0.1 }); }
    const [sx, sy] = shake(t, 7, 60); c.save(); c.translate(sx, sy);
    person(c, u, { ...S1, expr: 'furious', x: 250, y: 1950, h: 950, pose: { lean: 0.1, armL: [1.3, 0.7], armR: [1.2, 0.8] } });
    lewisGun(c, u, 170, 1650, 1.2, -0.12); burst(c, u, 170 + 400 * 1.2 * 0.99, 1650 - 55, 100, (t * 15) % 1 * 0.9 + 0.05, '#ffd166', 10); c.restore();
    casings(c, 320, 1620, tFire, t, tJam);
    bubble(c, u, 640, 640, 520, 170, 'RAT-A-TAT', pop(t, tFire + 0.05, 0.25), [-1, 1]);
  });

  // JAM: insert on the gun: CLUNK, smoke. Then the deadpan gunner, and an emu laughing.
  shot(tJam, tSo2, 6, (c, t, lt) => {
    if (lt < 0.9) { blurred(c, 6, () => drawWheatbelt(c, DAM, { x: 200, y: -100, z: 1.5 }, t)); const [sx, sy] = shake(t, 14 * (1 - clamp(lt / 0.3)), 40);
      c.save(); c.translate(sx, sy); lewisGun(c, u, -60, 1100, 2.4, -0.05, seg(lt, 0, 0.2)); c.restore();
      for (let i = 0; i < 4; i++) dust(c, 450 + i * 80, 950, clamp((lt - i * 0.1) / 0.9), 40 + i, 7, 140); bubble(c, u, 560, 560, 440, 190, 'CLUNK.', pop(t, tJam, 0.3), [-1, 1]); badge(c, 'FACT: THE GUN JAMMED', 540, 1380, PAL.teal); }
    else if (lt < 1.4) { blurred(c, 6, () => drawWheatbelt(c, DAM, { x: 200, y: -100, z: 1.5 }, t)); person(c, u, { ...S1, expr: 'deadpan', x: 540, y: 3000, h: 2800, pose: {} }); for (let i = 0; i < 2; i++) dust(c, 300 + i * 400, 1500, clamp((lt - 0.9) / 0.6), 50 + i, 6, 120); }
    else { blurred(c, 6, () => drawWheatbelt(c, DAM, { x: 900, y: -100, z: 1.5 }, t)); emuHeadCU(c, u, 500, 820, 260, 'laughing', [0, 0], Math.sin(t * 14) * 0.08); }
  });

  // TRUCK 1: bolting the gun onto the truck (wrench, sparks of effort).
  shot(tSo2, tRide, 6, (c, t, lt) => {
    const cam = { x: 600, y: 0, z: 1.15 }; drawWheatbelt(c, BUSH, cam, t);
    const tr = truck(c, u, 700, 1620, 1.4, 0, 0);
    lewisGun(c, u, 380, tr.deckY - 90, 0.85, -0.12 + (lt < 1.6 ? Math.sin(t * 25) * 0.04 : 0));
    person(c, u, { ...S2, expr: 'furious', x: 170, y: 1880, h: 700, pose: { lean: 0.15, armR: [1.7 + Math.sin(t * 16) * 0.5, 0.9], armL: [1.2, 0.9] } });
    [T('bolted'), T('machine', 36), T('truck')].forEach((tt, i) => burst(c, u, 450 + i * 120, tr.deckY - 40, 60, seg(t, tt, tt + 0.4), '#fff6df', 8));
    person(c, u, { ...MER, expr: 'smug', x: 960, y: 1300, h: 380, pose: { armR: [2.4, 1.9] } });
  });

  // TRUCK 2: tracking alongside. Too bumpy to aim; the emus pull level.
  shot(tRide, tAndE, 7, (c, t, lt) => {
    const cam = { x: lt * 1500, y: 0, z: 1.05 }; drawWheatbelt(c, BUSH, cam, t);
    const r = rng(6); for (let i = 0; i < 6; i++) { const x = ((i * 380 - lt * 1500) % 2280 + 2280) % 2280 - 300; gumTree(c, x, 1230, 300 + r() * 60, i + 20); }
    speedLines(c, u, 0, 1000, W, 700, t, 1);
    const tr = truck(c, u, 520, 1640, 1.3, t, 1.2); dust(c, 80, 1640, (t * 3) % 1, 5, 9, 150);
    const hop = Math.abs(Math.sin(t * 9)) * 200;
    person(c, u, { ...S1, expr: 'panic', x: 330, y: tr.deckY - hop, h: 520, pose: { armL: [2.6, 0.4], armR: [2.2 + Math.sin(t * 11) * 0.5, 0.5], legL: [0.7, -0.6], legR: [-0.5, -0.7], tilt: Math.sin(t * 13) * 0.25 } });
    c.save(); c.translate(340, tr.deckY - 60 - hop * 0.5); c.rotate(Math.sin(t * 11) * 0.7); lewisGun(c, u, -80, 0, 0.7, 0); c.restore();
    for (let i = 0; i < 3; i++) { const x = lerp(-300 - i * 140, 900 + i * 80, ease.io(seg(t, tRide + 0.5 + i * 0.3, tAndE + 0.2))); emu2(c, u, { x, y: 1790 + (i % 2) * 60, h: 600, gait: 'run', ph: t * 3.3 + i * 0.4, expr: 'laughing', seed: i }); }
    bubble(c, u, 640, 640, 560, 160, 'HOLD STILL!', pop(t, T('nobody') - 0.2, 0.3), [-1, 1]);
  });

  // TRUCK 3: low front angle. The emus pour past the camera; the truck shrinks in their dust.
  shot(tAndE, tAfter, 7, (c, t, lt) => {
    const cam = { x: 900, y: 80, z: 1.1 }; drawWheatbelt(c, BUSH, cam, t);
    truck(c, u, 540, 1260, 0.35 - lt * 0.05, t, 0.8); dust(c, 540, 1260, (t * 2) % 1, 2, 9, 120);
    const r = rng(12); for (let i = 0; i < 7; i++) { const k = (lt * 0.7 + i / 7) % 1, x = 540 + (r() - 0.5) * 300 + (r() > 0.5 ? 1 : -1) * k * k * 900, y = 1260 + k * 700, h = 120 + k * 1300;
      emu2(c, u, { x, y, h, gait: 'run', ph: t * 3 + i * 0.3, flip: x < 540, expr: i === 0 ? 'smug' : 'laughing', gaze: [0, 0.6], seed: i }); }
    stampText(c, u, 540, 560, 'OUTRUN', seg(t, T('outran'), T('outran') + 0.5), PAL.coral, -0.08);
  });

  // MAP 2: the campaign on paper. Withdrawn 8 Nov, back 13 Nov, over 10 Dec (route tokens + dated stamps).
  shot(tAfter, tMer2, 7, (c, t, lt) => {
    const P = projector([113, -36, 124, -28], 60, 380, 960, 1000), pe = P([115.86, -31.95]), ca = P([118.4, -31.05]);
    sea(c, u, 0, 0, W, H, t * 3); const path = pathOf(AU, P); c.save(); c.translate(0, 0); land(c, u, path, '#f1e2bf'); c.save(); c.clip(path); const r = rng(4); for (let i = 0; i < 30; i++) { const p = P([114 + r() * 10, -35 + r() * 7]); stook(c, p[0], p[1], 30); } c.restore(); coast(c, u, path);
    const leg = (k, a, b) => { const x = lerp(a[0], b[0], ease.io(k)), y = lerp(a[1], b[1], ease.io(k)); return [x, y]; };
    const k1 = seg(t, tPull - 0.2, tPull + 0.5), k2 = seg(t, tCame - 0.1, tCame + 0.5), k3 = seg(t, tGave - 0.1, tGave + 0.5);
    const pos = k3 > 0 ? leg(k3, ca, pe) : k2 > 0 ? leg(k2, pe, ca) : leg(k1, ca, pe);
    route(c, u, [ca, [(ca[0] + pe[0]) / 2, ca[1] - 60], pe], 1);
    pin(c, u, ca[0], ca[1]); c.beginPath(); c.arc(pe[0], pe[1], 12, 0, 7); fillStroke(c, u, INK); c.font = '800 34px "Inter", sans-serif'; c.fillStyle = INK; c.textAlign = 'center'; c.fillText('PERTH', pe[0], pe[1] + 50); c.fillText('CAMPION', ca[0], ca[1] + 50);
    truck(c, u, pos[0], pos[1] - 10, 0.25, t, 0.5);
    for (let i = 0; i < 6; i++) { const d = Math.sin(t * 8 + i); emu2(c, u, { x: ca[0] - 60 + i * 60, y: ca[1] + 170 + (i % 2) * 40, h: 110, gait: 'walk', ph: t * 2 + i * 0.3, flip: i % 2, expr: 'laughing', lean: d * 0.1, seed: i }); }
    c.restore();
    stampText(c, u, 540, 1150, 'OUT · 8 NOV', seg(t, tPull, tPull + 0.5), PAL.coral, -0.1);
    stampText(c, u, 540, 1310, 'BACK · 13 NOV', seg(t, tCame, tCame + 0.5), PAL.navy, 0.06);
    stampText(c, u, 540, 1470, 'OVER · 10 DEC', seg(t, tGave, tGave + 0.5), PAL.coral, -0.05);
  });

  // QUOTE: dusk camp; Meredith's verdict, with the thought-bubble gag clearly marked as imagined.
  shot(tMer2, tAnd2, 8, (c, t, lt) => {
    const cam = { x: 300 + lt * 20, y: 0, z: 1.05 }; drawWheatbelt(c, CAMP, cam, t);
    plane(c, cam, 0.7, () => { bellTent(c, 120, 1350, 420); bellTent(c, 1050, 1330, 380); });
    person(c, u, { ...S2, expr: 'deadpan', x: 900, y: 1520, h: 420, pose: { armR: [1.2, 1.4] } });
    emu2(c, u, { x: 1000, y: 1330 + Math.max(0, Math.sin(lt * 2)) * 0, h: 520, expr: 'smug', flip: true, neck: 0.2, gaze: [-0.8, 0] });
    person(c, u, { ...MER, expr: t > tTanks ? 'shocked' : 'deadpan', x: 280, y: 1880, h: 1080, gaze: [0.6, -0.6], pose: act(t, [[tMer2, { armR: [1.4, 1.6], tilt: 0.08 }], [tFace, { armR: [1.7, 0.3], tilt: -0.05 }], [tTanks, { armR: [1.9, 0.2], armL: [1.6, 0.4], tilt: -0.1 }]]) });
    badge(c, 'REAL QUOTE · PARAPHRASED', 540, 470, PAL.navy);
    const bk = pop(t, T('these') - 0.1, 0.4); if (bk > 0) { c.save(); c.translate(700, 820); c.scale(bk, bk);
      for (const [x, y, r] of [[-280, 400, 24], [-230, 330, 38]]) { c.beginPath(); c.arc(x, y, r, 0, 7); fillStroke(c, u, '#fffaf0'); }
      c.beginPath(); c.ellipse(0, 0, 340, 280, 0, 0, 7); fillStroke(c, u, '#fffaf0'); c.font = '800 30px "Inter", sans-serif'; c.fillStyle = PAL.rust; c.textAlign = 'center'; c.fillText('(IMAGINED)', 0, 245); c.restore();
      const tk = pop(t, tFace, 0.45); if (tk > 0) { c.save(); c.translate(700 + lerp(-120, 20, ease.out(seg(t, tFace, tTanks + 0.6))), 900); c.scale(tk * 0.9, tk * 0.9);
        emu2(c, u, { x: 0, y: 40, h: 420, expr: t > tTanks ? 'laughing' : 'scheming', hat: 'helm', gaze: [0.6, 0] });
        c.beginPath(); c.roundRect(-210, -40, 420, 150, 26); fillStroke(c, u, PAL.moss); c.beginPath(); c.roundRect(150, -10, 190, 34, 10); fillStroke(c, u, '#55722e');
        c.beginPath(); c.roundRect(-240, 90, 480, 90, 45); fillStroke(c, u, '#3f4450'); for (let i = 0; i < 6; i++) { c.beginPath(); c.arc(-190 + i * 76, 135, 26, 0, 7); fillStroke(c, u, '#8a8f99', LINE.inner); }
        c.restore(); }
      burst(c, u, 960, 650, 80, seg(t, tTanks, tTanks + 0.6), PAL.coral, 10); }
  });

  // STAYED: low-angle hero shot; the emu in Meredith's hat; the flock rises from the wheat behind.
  shot(tAnd2, tBec, 8, (c, t, lt) => {
    const cam = { x: 700, y: 120, z: 1.15 }; drawWheatbelt(c, FARM, cam, t, [1300, 1130, 280]);
    const r = rng(77); for (let i = 0; i < 9; i++) { const k = pop(t, tStay + 0.05 + i * 0.06, 0.3); emu2(c, u, { x: 60 + r() * 960, y: 1330 + 420 * (1 - k), h: 380, expr: i % 2 ? 'laughing' : 'smug', flip: i % 2, gait: 'stand', seed: i }); }
    wheatBand(c, -20, 1100, 1360, 140, t, 0.3, 13);
    const x = lerp(1300, 560, ease.out(seg(t, tAnd2, tStay - 0.1))), stopped = t > tStay - 0.1;
    emu2(c, u, { x, y: 1860, h: 1150, gait: stopped ? 'stand' : 'walk', ph: t * 1.3, flip: true, hat: 'slouch', expr: stopped ? 'smug' : 'scheming', gaze: stopped ? [-0.2, 0.6] : [-0.7, 0], tilt: stopped ? -0.08 + Math.sin(t * 3) * 0.04 : 0, neck: 0.05, seed: 1 });
    wheatBand(c, -20, 1100, 1950, 260, t, 0.5, 21);
  });

  shot(tBec, END, 8, (c, t, lt) => hook(c, t, lt, tB2, tYear2));          // the loop
}

export function duration() { if (!END) buildShots(); return END; }
export function draw(c, t) {
  duration();
  const s = SHOTS.find(x => t >= x.a && t < x.b) || SHOTS[SHOTS.length - 1], lt = t - s.a;
  c.save(); c.fillStyle = PAL.paper; c.fillRect(0, 0, W, H);
  const z = 1 + 0.05 * (1 - ease.out(clamp(lt / 0.4))); c.translate(540, 960); c.scale(z, z); c.translate(-540, -960);
  s.f(c, t, lt); c.restore();
  motes(c, t, 18); vignette(c, 0.3);
  const cp = CAPS.find(x => t >= x.s && t < x.e);
  if (cp) { const key = cp.words.map((w, i) => KEY.test(w.replace(/,/g, '')) ? i : -1).filter(i => i >= 0); caption(c, u, 540, 1640, cp.words.join(' '), key, 0.85 + 0.15 * ease.back(clamp((t - cp.s) / 0.18))); }
  const prev = SHOTS[Math.max(0, SHOTS.indexOf(s) - 1)].meter; mayhemMeter(c, u, 190, 175, lt < 0.4 ? prev : s.meter);
  if (lt < 0.05 && s.a > 0) wash(c, '#fff6df', 0.3);
  c.drawImage(GRAIN, 0, 0);
}
