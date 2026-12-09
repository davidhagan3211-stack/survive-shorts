// The Pig War (1859): private demo, episode 2 of the history pivot (user brief 2026-12-09, after Emu War v2 = 7.5/10).
// Directed shot by shot: every scene has its own set, angle, gag and acting. Facts: FACTS_pig_war.md.
import { INK, PAL, LINE, stroke, fillStroke, rng, caption, mayhemMeter } from '../engine/style.js';
import { person, hat } from '../engine/character.js';
import { act } from '../engine/cast.js';
import { projector, pathOf, sea, land, coast, pin, stamp, route } from '../engine/map.js';
import { clamp, lerp, ease, seg, pop, walk, shake, burst, bubble, wash, vignette, stampText, dust, speedLines } from '../engine/kit.js';
import { blit, plane, cached, mix, motes, cloud } from '../engine/sets.js';
import { pig, flag, warship, cannon, conifer, logCabin, railFence, potatoPatch, potato, wedgeTent, pnw, drawPnw, shipCabin, office } from '../engine/pnw.js';

export const WORLD = '10m';
const W = 1080, H = 1920, u = 1;
let WORDS = [], CAPS = [], GRAIN, NA = [], DAY, STORM, DUSK, BEACH, END = 0;
const SHOTS = [], SFX = [];
const KEY = /^(1859|war|pig|island|cutlar|potatoes|shot|ten|hundred|arrest|sixty-four|three|warships|more|thousand|sixty-one|fourteen|cannons|governor|refused|squabble|stayed|twelve|holidays|sports|german|america|casualty)$/i;
const norm = w => w.toLowerCase().replace(/[^a-z0-9-]/g, '');
export const T = (w, after = 0) => { const x = WORDS.find(k => k.s >= after - 1e-3 && norm(k.w) === w); if (!x) throw new Error('no word ' + w + ' after ' + after); return x.s; };

export function setup(data) {
  WORDS = data.words; const topo = window.topojson, w = data.world;
  NA = topo.feature(w, w.objects.countries).features.filter(f => ['United States of America', 'Canada'].includes(f.properties.name));
  GRAIN = cached('grain', W, H, g => { const img = g.createImageData(W, H), r = rng(11); for (let i = 0; i < img.data.length; i += 4) { const v = r() * 255; img.data[i] = img.data[i + 1] = img.data[i + 2] = v; img.data[i + 3] = 12; } g.putImageData(img, 0, 0); });
  DAY = pnw('day', {}); STORM = pnw('storm', { sky0: '#3d4a63', sky1: '#8d97a3', water: '#3b6476', fence: false, cloud: '#5d6779' });
  DUSK = pnw('dusk', { sky0: '#6d5a8a', sky1: '#f2a564', fence: false }); BEACH = pnw('beach', { sky0: '#a9c7d6', sky1: '#eef2ea', ground: '#d8c79a', fence: false, sea: true });
  let cur = []; const flush = () => { if (cur.length) CAPS.push({ s: cur[0].s, words: cur.map(x => x.w.replace(/[^\w,'-]/g, '').toUpperCase()) }); cur = []; };
  WORDS.forEach(x => { cur.push(x); if (x.end || x.comma || cur.length === 3 || (cur.length === 2 && x.w.length > 8)) flush(); }); flush();
  CAPS.forEach((cp, i) => cp.e = i + 1 < CAPS.length ? Math.min(CAPS[i + 1].s, cp.s + 2.2) : cp.s + 1.2);
}

// ------------------------------------------------------------------ cast (distinct silhouettes and personalities)
const CUTLAR = { costume: 'settler', hairStyle: 'wild', hairColor: '#b5562e', skin: 0, bw: 0.78, hy: 1.12 };                  // lanky, frazzled
const GRIFFIN = { costume: 'hbc', hat: 'tophat', skin: 0, bw: 1.3, belly: 1.35, sideburns: '#8a6a4a', hr: 0.92 };              // round, pompous
const PICKETT = { costume: 'bluecoat', hat: 'kepi', hairStyle: 'ringlets', hairColor: '#8a5a2a', moustache: '#8a5a2a', skin: 1 }; // vain, dashing
const DOUGLAS = { costume: 'governor', hat: 'hair', hairCol: 0, skin: 2, bw: 1.1, sideburns: '#2c2230' };                        // stern
const BAYNES = { costume: 'naval', hat: 'bicorne', skin: 0, sideburns: '#d9d4cc', bw: 0.95 };                                    // unflappable
const KAISER = { costume: 'kaiser', hairStyle: 'bald', sideburns: '#f1eee8', moustache: '#f1eee8', skin: 0, bw: 1.15, belly: 1.0 };
const RED = k => ({ costume: 'redcoat', hat: 'shako', skin: k % 5 }), BLUE = k => ({ costume: 'bluecoat', hat: 'kepi', skin: (k + 2) % 5 });
const walker = (c, p, x, y, h, ph, amt = 1, extra = {}) => { const w = walk(ph, amt); person(c, u, { ...p, x, y: y - w.bob, h, pose: { ...w, ...extra } }); };
const tag = (c, text, sub, k, y = 300) => { if (k > 0) { c.save(); c.globalAlpha = clamp(k * 3); stamp(c, u, 540, y, text, sub); c.restore(); } };
const badge = (c, text, x, y, col = PAL.teal) => { c.save(); c.font = '900 34px "Inter", sans-serif'; const w = c.measureText(text).width + 40; c.beginPath(); c.roundRect(x - w / 2, y - 30, w, 60, 30); fillStroke(c, u, col, 5); c.fillStyle = '#fff6df'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(text, x, y + 2); c.restore(); };
const counter = (c, x, y, n, label, col, k = 1) => { if (k <= 0) return; c.save(); c.translate(x, y); c.scale(ease.back(clamp(k)), ease.back(clamp(k))); c.rotate(-0.03); c.font = '900 110px "Inter", sans-serif'; c.textAlign = 'center'; c.textBaseline = 'middle'; const s = typeof n === 'number' ? n.toLocaleString('en-GB') : n;
  c.lineWidth = 22; c.strokeStyle = INK; c.lineJoin = 'round'; c.strokeText(s, 0, 0); c.fillStyle = col; c.fillText(s, 0, 0); c.font = '900 38px "Inter", sans-serif'; c.lineWidth = 10; c.strokeText(label, 0, 80); c.fillStyle = '#fff6df'; c.fillText(label, 0, 80); c.restore(); };
function rifle(c, x, y, s, rot) { c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s); c.beginPath(); c.moveTo(-160, 10); c.lineTo(-40, 0); c.lineTo(-30, 22); c.lineTo(-170, 40); c.closePath(); fillStroke(c, 1 / s, '#7a5534'); c.beginPath(); c.rect(-40, -6, 330, 12); fillStroke(c, 1 / s, '#5c626e'); c.restore(); }
function blurred(c, px, fn) { c.save(); c.filter = `blur(${px}px)`; fn(); c.restore(); }
const sfx = (t, k, g = 1) => SFX.push([+t.toFixed(3), k, g]);
const shot = (a, b, meter, f) => SHOTS.push({ a, b, meter, f });

// ------------------------------------------------------------------ the hook (also the loop ending)
function hook(c, t, lt, tOver) {
  if (t >= tOver) {                     // "Over a pig.": smash cut to a low hero shot of the pig, both armies skidding to a stop behind it
    const k = t - tOver; drawPnw(c, DAY, { x: 500, y: -60, z: 1.25 });
    const r = rng(4); for (let i = 0; i < 14; i++) { const side = i % 2 ? 1 : -1, x = 540 + side * (230 + (i >> 1) * 60) + side * 80 * (1 - ease.out(clamp(k / 0.4))), y = 1260 + (i >> 1) * 8;
      person(c, u, { ...(side < 0 ? RED(i) : BLUE(i)), expr: 'gasp', x, y, h: 260, pose: { lean: -side * 0.25 * (1 - clamp(k / 0.5)), armL: [2.4, 0.4], armR: [2.4, 0.4] } }); }
    dust(c, 300, 1270, clamp(k / 0.8), 3, 8, 120); dust(c, 780, 1270, clamp(k / 0.8), 4, 8, 120);
    potatoPatch(c, -40, 1120, 1560, 2, 0.4, t);
    const z = 1 + ease.back(clamp(k / 0.35)) * 0.08; c.save(); c.translate(540, 1500); c.scale(z, z); c.translate(-540, -1500);
    pig(c, u, { x: 470, y: 1820, h: 620, expr: k < 0.45 ? 'neutral' : 'calm', gaze: [0.2, 0.5], chew: t, potato: true, tag: true }); c.restore();
    return;
  }
  // both armies charge across the meadow toward each other; a warship's guns run out in the bay; the camera rushes in
  const cam = { x: 200 + lt * 60, y: 0, z: 1.05 + lt * 0.04 }; drawPnw(c, BEACH, cam);
  plane(c, cam, 0.3, () => { warship(c, u, 560, 1080, 560, t, { guns: clamp(lt / 1.5), seed: 1 }); warship(c, u, 1150, 1120, 440, t, { guns: clamp(lt / 1.5), seed: 2 }); });
  for (let i = 0; i < 16; i++) { const side = i % 2 ? 1 : -1, row = i >> 1, ph = t * 2.6 + i * 0.37, x = 540 + side * (470 - lt * 60 + row * 40), y = 1400 + row * 70, h = 300 + row * 45;
    walker(c, { ...(side < 0 ? RED(i) : BLUE(i)), expr: 'rage', flip: side > 0 }, x, y, h, ph, 1.9, { lean: side * 0.22, armL: [2.3, 0.5], armR: [1.4, 1.2] }); if (i % 3 === 0) dust(c, x - side * 80, y, (t * 2 + i * 0.3) % 1, i, 4, 60); }
  cannon(c, u, 980, 1700, 1.2, -0.2 + Math.sin(t * 3) * 0.03); cannon(c, u, 110, 1720, -1.1, 0.2);
  flag(c, u, 70, 1240, 190, 'uk', t); flag(c, u, 1000, 1240, 190, 'us', t);
  const yr = seg(t, 0.55, 0.9); if (yr > 0) tag(c, 'SAN JUAN ISLAND', '1859', yr, 300);
}

function buildShots() {
  const tOver = T('over'), tBoth = T('both'), tThen = T('then'), tLyman = T('lyman'), tCaught = T('caught'), tPig2 = T('pig', 12), tSo = T('so'), tShot = T('shot'), tHe = T('he', tShot), tTen = T('ten'), tBrit = T('british', tTen), tHund = T('hundred'), tThreat = T('threatened'),
    tSo2 = T('so', 20), tSixty = T('sixty-four'), tBrit2 = T('britain', 23), tThree = T('three'), tThen2 = T('then', 25), tShips = T('ships'), tSoon = T('soon'), tTwo = T('two', 28), tFour = T('four'), tFourteen = T('fourteen'), tGov = T('the', 34), tOrd = T('ordered'),
    tBut = T('but'), tRef = T('refused'), tSquab = T('squabble'), tSo3 = T('so', 42), tStayed = T('stayed'), tTwelve = T('twelve'), tThey = T('they', 46), tPlayed = T('played'), tThen3 = T('then', 49), tSettled = T('settled'), tIsland = T('island', 50), tOnly = T('the', 53), tCas = T('casualty'), tPigE = T('pig', 55), tBec = T('because'), tOver2 = T('over', 60);
  END = WORDS[WORDS.length - 1].e + 0.5;

  shot(0, tBoth, 2, (c, t, lt) => hook(c, t, lt, tOver));
  sfx(0.0, 'drum', 0.8); sfx(tOver - 0.1, 'skid', 1); sfx(tOver + 0.1, 'oink', 0.9);

  // MAP: a 49th-parallel border that stops at the sea; two straits, two claims; the flags shove each other; dive in.
  shot(tBoth, tThen, 3, (c, t, lt) => {
    const zk = ease.io(seg(t, tBoth, T('san') + 0.3)), dive = ease.in(seg(t, tThen - 0.45, tThen));
    const P = projector([-125.5, 47.6, -121.8, 49.6], 40, 380, 1000, 1000), isl = P([-123.05, 48.53]);
    sea(c, u, 0, 0, W, H, t * 3);
    const z = lerp(0.75, 1.12, zk) * (1 + dive * 7); c.save(); c.translate(540, 900); c.scale(z, z); c.translate(-lerp(540, isl[0], zk), -lerp(880, isl[1], zk));
    for (const f of NA) { const path = pathOf(f.geometry, P); land(c, u * 0.6, path, f.properties.name === 'Canada' ? '#f1e2bf' : '#e8d9b8'); coast(c, u * 0.45, path); }
    const [bx0, by] = P([-121.8, 49]), [bx1] = P([-123.32, 49]); c.save(); c.setLineDash([12, 10]); c.beginPath(); c.moveTo(bx0, by); c.lineTo(bx1, by); stroke(c, u * 0.7, 5); c.restore();
    const hk = seg(t, T('claimed') - 0.2, T('claimed') + 0.4);
    c.save(); c.globalAlpha = hk; route(c, u * 0.5, [P([-123.25, 48.95]), P([-123.2, 48.65]), P([-123.12, 48.38])], 1);
    c.setLineDash([10, 8]); c.beginPath(); [P([-122.78, 48.85]), P([-122.82, 48.62]), P([-122.75, 48.42])].forEach(([x, y], i) => i ? c.lineTo(x, y) : c.moveTo(x, y)); c.lineWidth = 6; c.strokeStyle = '#2c3d6b'; c.stroke(); c.restore();
    const shove = Math.sin(t * 9) * 8 * hk; flag(c, u, isl[0] - 70 + shove, isl[1] - 90, 60, 'uk', t); flag(c, u, isl[0] + 10 + shove, isl[1] - 90, 60, 'us', t);
    c.font = '800 26px "Inter", sans-serif'; c.fillStyle = INK; c.textAlign = 'center'; const vi = P([-124.6, 48.95]); vi[0] = Math.max(vi[0], 150); c.fillText('VANCOUVER ISLAND', vi[0], vi[1]); c.fillText('(BRITISH)', vi[0], vi[1] + 22);
    const wa = P([-122.3, 48.0]); c.fillText('WASHINGTON TERRITORY', wa[0], wa[1]); c.fillText('(U.S.)', wa[0], wa[1] + 22); const hs = P([-123.35, 48.45]); c.fillStyle = '#c8323a'; c.fillText('UK: HARO STRAIT', hs[0] - 40, hs[1] + 30); const rs = P([-122.6, 48.3]); c.fillStyle = '#2c3d6b'; c.fillText('US: ROSARIO STRAIT', rs[0] + 30, rs[1] + 40);
    c.restore();
    tag(c, 'THE BORDER: 49TH PARALLEL', 'BUT WHICH CHANNEL AT SEA?', seg(t, tBoth, tBoth + 0.3), 1470);
    if (hk > 0) badge(c, 'FACT: BOTH SIDES CLAIMED THE ISLANDS', 540, 470, PAL.teal);
    wash(c, '#fff6df', dive);
  });
  sfx(T('claimed'), 'whoosh', 0.5); sfx(tThen - 0.4, 'whoosh', 0.7);

  // CUTLAR: his cabin door swings open, coffee in hand; the pig is in his potatoes; the double-take; coffee everywhere.
  shot(tThen, tSo, 3, (c, t, lt) => {
    const cam = { x: 300, y: 0, z: 1.1 }; drawPnw(c, DAY, cam);
    plane(c, cam, 0.85, () => { logCabin(c, 420, 1420, 1.15, seg(lt, 0.1, 0.5)); railFence(c, 760, 1500, 1460, 120); });
    potatoPatch(c, 420, 1150, 1560, 3, seg(t, tCaught, tSo) * 0.5, t);
    const see = t > tCaught, take = seg(t, tCaught, tCaught + 0.35);
    const pose = see ? act(t, [[tCaught, { armR: [1.6, 1.4], armL: [0.3, 0.2] }], [tCaught + 0.25, { armR: [2.9, 0.2], armL: [2.6, 0.4], lean: -0.15 }], [tSo, { armR: [2.7, 0.3], armL: [2.5, 0.5], lean: -0.1 }]]) : { armR: [1.6, 1.4], armL: [0.3, 0.2] };
    const cx = lerp(170, 260, ease.out(seg(lt, 0.2, 1.2)));
    person(c, u, { ...CUTLAR, expr: !see ? 'calm' : take < 1 ? 'gasp' : 'rage', x: cx, y: 1800 - Math.sin(take * Math.PI) * 60, h: 820, gaze: see ? [0.8, 0.3] : [0.3, 0], pose });
    if (!see) { c.beginPath(); c.roundRect(cx + 120, 1330, 60, 70, 8); fillStroke(c, u, '#f1ead8'); } else { const k = seg(t, tCaught, tCaught + 0.6); for (let i = 0; i < 6; i++) { c.beginPath(); c.arc(cx + 150 + i * 30 * k, 1250 - Math.sin(k * 3) * 140 + i * 18 * k * k * 5, 12, 0, 7); c.fillStyle = '#6b3e1e'; c.fill(); } }
    pig(c, u, { x: 860, y: 1720, h: 400, flip: true, expr: see ? 'calm' : 'proud', chew: t, potato: true, tag: true, gaze: see ? [-0.7, 0] : [0, 0.6], tilt: see ? 0 : 0.2 });
    if (t > tLyman - 0.1) badge(c, 'LYMAN CUTLAR · AMERICAN FARMER', 540, 470, PAL.navy);
    if (t > tPig2 - 0.2) badge(c, 'PIG: HUDSON\'S BAY COMPANY (BRITISH)', 540, 550, '#c8323a');
  });
  sfx(tThen + 0.1, 'creak', 0.6); sfx(tCaught + 0.05, 'boing', 0.6); sfx(tCaught + 0.2, 'splash', 0.4);

  // "So he shot it.": close on Cutlar's furious aim... then the wide: BANG, a forest of birds explodes upward. (No pig shown hit.)
  shot(tSo, tHe, 4, (c, t, lt) => {
    if (t < tShot + 0.12) { blurred(c, 6, () => drawPnw(c, DAY, { x: 700, y: -100, z: 1.6 }));
      person(c, u, { ...CUTLAR, expr: 'rage', x: 640, y: 2700, h: 2300, gaze: [-0.6, 0.1], pose: { armR: [1.5, 0.4], armL: [1.4, 0.6] } }); rifle(c, 640, 1350, 2.2, Math.PI + 0.05); return; }
    const k = t - tShot; drawPnw(c, DAY, { x: 300, y: 0, z: 1.0 });
    plane(c, { x: 300, y: 0, z: 1 }, 0.85, () => logCabin(c, 420, 1420, 0.8));
    burst(c, u, 540, 900, 260, clamp(k / 0.6), '#fff6df', 14); c.save(); c.font = '900 200px "Inter", sans-serif'; c.textAlign = 'center'; c.lineWidth = 30; c.strokeStyle = INK; const s = ease.back(clamp(k / 0.25)); c.translate(540, 920); c.scale(s, s); c.rotate(-0.08); c.strokeText('BANG!', 0, 0); c.fillStyle = PAL.coral; c.fillText('BANG!', 0, 0); c.restore();
    const r = rng(8); for (let i = 0; i < 26; i++) { const bx = r() * 1080 + (r() - 0.5) * k * 600, by = 1050 - k * (400 + r() * 500); c.save(); c.translate(bx, by); const fl = Math.sin(t * 30 + i) * 12; c.beginPath(); c.moveTo(-20, fl); c.quadraticCurveTo(-8, -8, 0, 0); c.quadraticCurveTo(8, -8, 20, fl); stroke(c, u, 6, INK); c.restore(); }
    for (let i = 0; i < 3; i++) dust(c, 640 + i * 40, 1420, clamp((k - i * 0.1) / 1.0), 30 + i, 7, 110);
  });
  sfx(tShot, 'bang', 1); sfx(tShot + 0.1, 'birds', 0.6);

  // THE BILL: over the fence. Cutlar offers $10; Griffin swells up; the price tag slams to $100; a pair of irons dangles.
  shot(tHe, tSo2, 4, (c, t, lt) => {
    drawPnw(c, DAY, { x: 900, y: -40, z: 1.15 });
    railFence(c, -100, 1200, 1500, 150);
    const hund = t > tHund, threat = seg(t, tThreat, tThreat + 0.4), puff = hund ? 1 + 0.12 * ease.back(clamp((t - tHund) / 0.3)) : 1;
    person(c, u, { ...CUTLAR, expr: threat > 0 ? 'gasp' : hund ? 'sheepish' : 'calm', x: 260, y: 1880, h: 860, gaze: [0.7, 0], pose: { armR: [1.6, 0.4], armL: threat > 0 ? [2.5, 0.4] : [0.3, 0.2] } });
    c.save(); c.translate(440, 1400); c.rotate(-0.1 + Math.sin(t * 5) * 0.05); c.beginPath(); c.rect(-70, -38, 140, 76); fillStroke(c, u, '#b8d4a8'); c.font = '900 44px "Inter", sans-serif'; c.fillStyle = '#2f5d4a'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText('$10', 0, 2); c.restore();
    c.save(); c.translate(790, 1880); c.scale(puff, puff); c.translate(-790, -1880);
    person(c, u, { ...GRIFFIN, flip: true, expr: hund ? 'rage' : t > tBrit ? 'disgusted' : 'smug', x: 790, y: 1880, h: 860, gaze: [-0.7, 0], pose: hund ? { armR: [2.6, 0.3], armL: [1.0, 1.0] } : { armR: [0.6, 1.4], armL: [0.6, 1.4] } }); c.restore();
    const pk = pop(t, tHund - 0.05, 0.3); if (pk > 0) { c.save(); c.translate(760, 760); c.scale(pk, pk); c.rotate(0.06); c.beginPath(); c.roundRect(-190, -90, 380, 180, 20); fillStroke(c, u, '#fffaf0'); c.font = '900 120px "Inter", sans-serif'; c.fillStyle = '#c8323a'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText('$100', 0, 6); c.restore(); }
    if (threat > 0) { const y = lerp(-200, 560, ease.out(threat)) + Math.sin(t * 6) * 15; c.beginPath(); c.moveTo(540, 0); c.lineTo(540, y - 60); stroke(c, u, 6); for (const sd of [-1, 1]) { c.beginPath(); c.arc(540 + sd * 60, y, 50, 0, 7); c.lineWidth = 22; c.strokeStyle = INK; c.stroke(); c.lineWidth = 14; c.strokeStyle = '#8a8f99'; c.stroke(); } c.beginPath(); c.moveTo(560 - 50, y - 50); c.lineTo(540 + 10, y - 60); stroke(c, u, 8, '#8a8f99'); }
    badge(c, 'CHARLES GRIFFIN · HUDSON\'S BAY CO.', 540, 470, '#c8323a');
  });
  sfx(tTen, 'pop', 0.5); sfx(tHund, 'thump', 0.9); sfx(tHund + 0.05, 'boing', 0.4); sfx(tThreat + 0.2, 'chain', 0.7);

  // PICKETT LANDS: the rowboat grinds onto the beach; he leaps out, flips his ringlets; 64 men fall in behind.
  shot(tSo2, tBrit2, 5, (c, t, lt) => {
    const cam = { x: 100 + lt * 40, y: 0, z: 1.05 }; drawPnw(c, BEACH, cam);
    const n = Math.floor(clamp((t - tSixty + 0.4) / 1.0) * 14); for (let i = 0; i < 14; i++) { if (i >= n) continue; const row = i % 2, x = 620 + (i >> 1) * 70 - row * 30, y = 1250 + row * 50;
      person(c, u, { ...BLUE(i), expr: 'proud', x, y, h: 300 + row * 30, pose: { armR: [0.4, 1.8], armL: [0.15, -0.1] } }); }
    const bx = lerp(-300, 180, ease.out(seg(lt, 0, 0.8))); c.beginPath(); c.moveTo(bx - 250, 1620); c.lineTo(bx + 230, 1620); c.lineTo(bx + 170, 1700); c.lineTo(bx - 210, 1700); c.closePath(); fillStroke(c, u, '#7a5534');
    const jump = seg(lt, 0.8, 1.3), px = lerp(bx, 430, ease.out(jump)), py = 1800 - Math.sin(jump * Math.PI) * 220 - (1 - jump) * 120 * (jump > 0);
    const flip = seg(t, tSixty - 0.2, tSixty + 0.4);
    person(c, u, { ...PICKETT, expr: flip > 0 ? 'proud' : 'smug', x: jump > 0 ? px : bx, y: jump > 0 ? Math.min(1800, py) : 1640, h: 820, pose: act(t, [[tSo2, { armR: [2.6, 0.3], armL: [0.3, 0] }], [tSixty - 0.2, { armR: [2.6, 1.6], armL: [0.3, 0], tilt: 0 }], [tSixty + 0.1, { armR: [2.9, 1.9], armL: [0.6, 0.8], tilt: -0.25 }], [tSixty + 0.5, { armR: [1.0, 1.5], armL: [0.6, 0.8], tilt: 0.05 }]]) });
    if (flip > 0 && flip < 1) burst(c, u, 520, 1020, 60, flip, '#fff6df', 6);
    counter(c, 780, 760, Math.round(64 * ease.out(seg(t, tSixty, tSixty + 0.8))), 'U.S. SOLDIERS', '#7d9cc4', seg(t, tSixty - 0.1, tSixty + 0.2) * 4);
    badge(c, 'CAPT. GEORGE PICKETT', 540, 470, PAL.navy); tag(c, '27 JULY 1859', 'SAN JUAN ISLAND', seg(t, tSo2, tSo2 + 0.3), 300);
  });
  sfx(tSo2 + 0.6, 'thump', 0.5); sfx(tSixty, 'ding', 0.4); sfx(tSixty, 'drum', 0.6);

  // THREE WARSHIPS: from the shore, Pickett watches three hulls slide round the point and run out their guns.
  shot(tBrit2, tThen2, 5, (c, t, lt) => {
    const cam = { x: 600, y: 120, z: 1.0 }; blit(c, BEACH.sky, cam, 0.08, -300); blit(c, BEACH.far, cam, 0.25, -300);
    c.fillStyle = '#4f8fa8'; c.fillRect(0, 980, W, 500); for (let i = 0; i < 40; i++) { c.beginPath(); const x = (i * 137 + t * 30) % 1200 - 60, y = 1000 + (i % 8) * 55; c.moveTo(x, y); c.quadraticCurveTo(x + 20, y - 8, x + 40, y); stroke(c, u, 4, 'rgba(255,255,255,0.45)'); }
    for (let i = 0; i < 3; i++) { const k = ease.out(seg(t, tBrit2 - 0.2 + i * 0.3, tThree + 0.6 + i * 0.3)); warship(c, u, lerp(1500, 260 + i * 290, k), 1060 + i * 90, 420 + i * 60, t, { guns: seg(t, tThree + 0.3, tThree + 1.0), seed: i }); }
    c.fillStyle = '#d8c79a'; c.beginPath(); c.moveTo(0, 1480); c.quadraticCurveTo(540, 1430, 1080, 1490); c.lineTo(1080, 1920); c.lineTo(0, 1920); c.fill();
    person(c, u, { ...PICKETT, back: true, x: 330, y: 2150, h: 900, pose: { armR: [2.5, 0.4], armL: [0.3, 0.2] } });
    counter(c, 760, 1230, Math.min(3, Math.floor(seg(t, tThree - 0.1, tThree + 0.6) * 3) + 1), 'BRITISH WARSHIPS', '#e05a5a', seg(t, tThree - 0.2, tThree) * 5);
  });
  sfx(tThree, 'horn', 0.7); sfx(tThree + 0.5, 'clonk', 0.4);

  // ESCALATION: split screen. Top: the bay fills with ships. Bottom: the camp fills with soldiers. Counters race.
  shot(tThen2, tSoon, 6, (c, t, lt) => {
    c.save(); c.beginPath(); c.rect(0, 0, W, 955); c.clip(); c.fillStyle = '#4f8fa8'; c.fillRect(0, 0, W, 955); const g = c.createLinearGradient(0, 0, 0, 380); g.addColorStop(0, '#a9c7d6'); g.addColorStop(1, '#eef2ea'); c.fillStyle = g; c.fillRect(0, 0, W, 380);
    const ns = 3 + Math.floor(seg(t, tThen2 + 0.8, tShips + 0.5) * 2.99); for (let i = 0; i < ns; i++) { const k = pop(t, i < 3 ? 0 : tThen2 + 0.8 + (i - 3) * 0.5, 0.4); c.save(); c.translate(150 + (i % 3) * 360 + (i > 2) * 180, 560 + (i > 2) * 220); c.scale(k, k); warship(c, u, 0, 0, 380, t, { guns: 1, seed: i }); c.restore(); }
    c.restore();
    c.save(); c.beginPath(); c.rect(0, 965, W, 955); c.clip(); c.fillStyle = '#9bb55e'; c.fillRect(0, 965, W, 955); c.fillStyle = '#cfe3ea'; c.fillRect(0, 965, W, 140);
    for (let i = 0; i < 6; i++) conifer(c, 80 + i * 190, 1140, 220, '#2f5d4a', 0, '#cfe3ea', i);
    const nm = Math.floor(seg(t, tThen2 + 0.1, T('soldiers', 25) + 0.6) * 24); for (let i = 0; i < 24; i++) { if (i >= nm) continue; const row = Math.floor(i / 8), x = 110 + (i % 8) * 120 + row * 30, y = 1330 + row * 130;
      person(c, u, { ...BLUE(i), expr: i % 3 ? 'proud' : 'rage', x, y: y - (1 - pop(t, tThen2 + 0.1 + i * 0.04, 0.3)) * 60, h: 230 + row * 30, pose: { armR: [0.4, 1.8] } }); }
    c.restore(); c.beginPath(); c.moveTo(0, 960); c.lineTo(W, 960); stroke(c, u, 12);
    counter(c, 540, 300, 'MORE SHIPS', '', '#e05a5a', pop(t, tShips - 0.3, 0.3)); counter(c, 540, 1040, 'MORE SOLDIERS', '', '#7d9cc4', pop(t, T('soldiers', 25) - 0.3, 0.3));
  });
  sfx(T('soldiers', 25), 'drum', 0.6); sfx(tShips, 'horn', 0.6);

  // THE STANDOFF: storm light; a long tracking shot along 2,000+ redcoats, then the 461 Americans and their 14 cannons.
  shot(tSoon, tGov, 7, (c, t, lt) => {
    const pan = ease.io(seg(t, tSoon, tFourteen + 0.4)), cam = { x: lerp(-100, 900, pan), y: 0, z: 1.05 }; drawPnw(c, STORM, cam);
    if (Math.sin(t * 2.3) > 0.97) wash(c, '#ffffff', 0.25);
    c.save(); c.translate(-lerp(-100, 900, pan) * 0.9, 0);
    for (let row = 0; row < 4; row++) for (let i = 0; i < 12; i++) { const x = -150 + i * 85 + row * 30, y = 1250 + row * 110; person(c, u, { ...RED(i + row), expr: row === 3 && i % 4 === 0 ? 'rage' : 'neutral', x, y, h: 210 + row * 45, pose: { armR: [0.3, 1.6], armL: [0.1, 0] } }); }
    for (let row = 0; row < 3; row++) for (let i = 0; i < 6; i++) { const x = 1300 + i * 90 + row * 30, y = 1250 + row * 130; person(c, u, { ...BLUE(i + row), flip: true, expr: row === 2 && i === 1 ? 'gasp' : 'neutral', x, y, h: 230 + row * 50, pose: { armR: [0.3, 1.6] } }); }
    for (let i = 0; i < 4; i++) cannon(c, u, 1250 + i * 160, 1800, -0.9, 0.15);
    flag(c, u, 1060, 1050, 150, 'uk', t); flag(c, u, 1180, 1050, 150, 'us', t); c.restore();
    counter(c, 540, 560, Math.round(2140 * ease.out(seg(t, tTwo - 0.1, tTwo + 1.0))), 'BRITISH (AT SEA AND ASHORE)', '#e05a5a', seg(t, tTwo - 0.2, tTwo) * 5);
    if (t > tFour - 0.2) { counter(c, 760, 860, Math.round(461 * ease.out(seg(t, tFour, tFour + 1.0))), t > tFourteen ? 'AMERICANS + 14 CANNONS' : 'AMERICANS', '#7d9cc4', seg(t, tFour - 0.2, tFour) * 5); }
  });
  sfx(tSoon, 'thunder', 0.6); sfx(tTwo, 'drum', 0.5); sfx(tFour, 'drum', 0.5); sfx(tFourteen, 'thump', 0.7);

  // GOVERNOR DOUGLAS: his office. He pounds the desk; papers fly; he points at the sea: "Land the marines!"
  shot(tGov, tBut, 7, (c, t, lt) => {
    c.drawImage(office('gov'), 0, 0);
    const pound = Math.max(0, Math.sin(t * 9)) * (t > tOrd), [sx, sy] = shake(t, 6 * pound, 40);
    c.save(); c.translate(sx, sy); person(c, u, { ...DOUGLAS, expr: 'rage', x: 540, y: 1640, h: 1050, gaze: [0.5, 0], pose: t > T('marines') ? { armR: [2.4, 0.1], armL: [1.3, 1.0], lean: -0.05 } : { armR: [1.0 + pound * 0.8, 1.4], armL: [1.0, 1.4] } }); c.restore();
    c.beginPath(); c.roundRect(60, 1380, 960, 90, 10); fillStroke(c, u, '#7a5534'); c.fillStyle = '#5a3e2b'; c.fillRect(100, 1470, 880, 450);
    const r = rng(2); for (let i = 0; i < 8; i++) { const k = clamp((t - tOrd - i * 0.05) / 1.2); if (k <= 0) continue; c.save(); c.translate(300 + r() * 500 + (r() - 0.5) * k * 600, 1370 - Math.sin(k * 3) * 500 + k * 200); c.rotate(k * 6 + i); c.beginPath(); c.rect(-40, -50, 80, 100); fillStroke(c, u, '#fffaf0', 4); c.restore(); }
    badge(c, 'GOVERNOR JAMES DOUGLAS (BRITISH)', 540, 470, '#c8323a');
    bubble(c, u, 640, 640, 620, 150, 'LAND THE MARINES!', pop(t, T('marines') - 0.1, 0.3), [-1, 1]);
  });
  sfx(tOrd, 'thump', 0.8); sfx(tOrd + 0.22, 'thump', 0.7); sfx(T('marines'), 'whoosh', 0.4);

  // ADMIRAL BAYNES: his cabin, tea in hand. Reads the order. Tears it in two. Glances at a little drawing of a pig.
  shot(tBut, tSo3, 7, (c, t, lt) => {
    c.drawImage(shipCabin(), 0, 0);
    const tear = seg(t, tRef, tRef + 0.35);
    person(c, u, { ...BAYNES, expr: t > tSquab ? 'calm' : t > tRef ? 'deadpan' : 'calm', x: 540, y: 1760, h: 1100, gaze: t > tSquab ? [0.8, 0.5] : [0, 0.4], pose: t < tRef ? { armR: [1.0, 1.5], armL: [1.0, 1.5] } : { armR: [1.3 + tear * 0.6, 1.0], armL: [1.3 + tear * 0.6, 1.0] } });
    const pk = t < tRef ? 0 : tear; c.save(); c.translate(540, 1240); for (const sd of [-1, 1]) { c.save(); c.translate(sd * pk * 140, pk * 30); c.rotate(sd * pk * 0.4); c.beginPath(); c.rect(sd < 0 ? -110 : 0, -70, 110, 140); fillStroke(c, u, '#fffaf0', 4); c.font = '900 28px "Inter", sans-serif'; c.fillStyle = '#c8323a'; c.textAlign = 'center'; c.fillText(sd < 0 ? 'ORD' : 'ERS', sd * 55, -10); c.restore(); } c.restore();
    c.save(); c.translate(860, 1330); c.rotate(-0.08); c.beginPath(); c.rect(-90, -70, 180, 140); fillStroke(c, u, '#f1ead8', 4); pig(c, u, { x: 0, y: 40, h: 110, expr: 'calm', tag: true }); c.restore();
    c.save(); c.translate(230, 1360); c.beginPath(); c.roundRect(-45, -60, 90, 80, 14); fillStroke(c, u, '#fffaf0'); c.beginPath(); c.arc(45, -20, 22, -1.5, 1.5); stroke(c, u, 8); for (let i = 0; i < 3; i++) { const k = (t * 0.6 + i / 3) % 1; c.beginPath(); c.moveTo(-15 + i * 15, -70 - k * 90); c.quadraticCurveTo(-5 + i * 15, -90 - k * 90, -15 + i * 15, -110 - k * 90); c.globalAlpha = 1 - k; stroke(c, u, 4, '#ffffff'); c.globalAlpha = 1; } c.restore();
    badge(c, 'REAR ADMIRAL ROBERT BAYNES', 540, 470, PAL.navy); if (t > tSquab - 0.3) badge(c, 'REAL QUOTE · PARAPHRASED', 540, 550, PAL.teal);
  });
  sfx(tBut, 'clink', 0.5); sfx(tRef, 'rip', 0.9);

  // TWELVE YEARS: two camps on one island. Day-night races; snow comes and goes; a calendar flips 1860 to 1872; the sentries' beards grow.
  shot(tSo3, tThey, 7, (c, t, lt) => {
    const k = seg(t, tStayed - 0.3, tThey), day = (Math.sin(k * Math.PI * 2 * 6) + 1) / 2;
    const sky0 = mix('#1d2346', '#8fc3dc', day), sky1 = mix('#3a3f6a', '#e8f1ea', day);
    const g = c.createLinearGradient(0, 0, 0, 1000); g.addColorStop(0, sky0); g.addColorStop(1, sky1); c.fillStyle = g; c.fillRect(0, 0, W, 1000);
    const sa = k * Math.PI * 2 * 6; c.beginPath(); c.arc(540 + Math.cos(sa - Math.PI / 2) * 600, 900 + Math.sin(sa - Math.PI / 2) * 600, 60, 0, 7); c.fillStyle = day > 0.5 ? '#fff1c9' : '#e8ecf5'; c.fill();
    blit(c, DAY.far, { x: 300, y: 0, z: 1 }, 0.25, -300);
    const snow = Math.max(0, Math.sin(k * Math.PI * 2 * 3)); c.fillStyle = mix('#9bb55e', '#f4f7fa', snow); c.fillRect(0, 1000, W, 920);
    for (const [x, kind] of [[240, 'uk'], [840, 'us']]) { for (let i = 0; i < 3; i++) wedgeTent(c, x - 140 + i * 140, 1250 + (i % 2) * 20, 130, kind === 'uk' ? '#f1ead8' : '#e9e4d4'); flag(c, u, x - 10, 980, 120, kind, t); }
    const beard = k > 0.35 ? (k > 0.7 ? '#e8e2d8' : '#6b4a30') : null;
    person(c, u, { ...RED(1), expr: 'deadpan', beard, x: 240, y: 1700, h: 600, pose: { armR: [0.3, 1.6] } }); person(c, u, { ...BLUE(1), expr: 'deadpan', beard, x: 840, y: 1700, h: 600, flip: true, pose: { armR: [0.3, 1.6] } });
    if (snow > 0.2) { const r = rng(5); c.fillStyle = 'rgba(255,255,255,0.85)'; for (let i = 0; i < 80; i++) { c.beginPath(); c.arc((r() * W + t * 40) % W, (r() * H + t * 200 * (0.5 + r())) % H, 4 + r() * 4, 0, 7); c.fill(); } }
    const yr = 1860 + Math.floor(k * 12.99); c.save(); c.translate(540, 760); c.rotate(-0.04); c.beginPath(); c.roundRect(-170, -140, 340, 280, 20); fillStroke(c, u, '#fffaf0'); c.fillStyle = '#c8323a'; c.fillRect(-168, -138, 336, 70); c.font = '900 120px "Inter", sans-serif'; c.fillStyle = INK; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(String(Math.min(1872, yr)), 0, 40); c.restore();
    if (t < tStayed) { const dk = 1 - clamp((t - tSo3) / 0.4); wash(c, '#000', 0); }
    badge(c, 'FACT: JOINT OCCUPATION, 1860-1872', 540, 470, PAL.teal);
  });
  sfx(tStayed, 'tick', 0.4); for (let i = 0; i < 12; i++) sfx(tTwelve - 0.3 + i * 0.12, 'tick', 0.35);

  // HOLIDAYS: a shared feast under both flags, mugs clink; SPORTS: a tug of war that ends with everyone in a heap.
  shot(tThey, tThen3, 7, (c, t, lt) => {
    drawPnw(c, DAY, { x: 400, y: 0, z: 1.12 });
    if (t < tPlayed) { for (let i = 0; i < 9; i++) { c.beginPath(); c.moveTo(i * 130, 760 + (i % 2) * 20); c.lineTo(i * 130 + 130, 760 + ((i + 1) % 2) * 20); stroke(c, u, 4); c.beginPath(); c.moveTo(i * 130 + 40, 770); c.lineTo(i * 130 + 80, 770); c.lineTo(i * 130 + 60, 820); c.closePath(); fillStroke(c, u, i % 2 ? '#c8323a' : '#2c3d6b', 4); }
      const clink = seg(t, T('holidays') - 0.1, T('holidays') + 0.3);
      for (let i = 0; i < 6; i++) { const side = i < 3 ? -1 : 1, x = 540 + side * (130 + (i % 3) * 150); person(c, u, { ...(side < 0 ? RED(i) : BLUE(i)), hat: i % 3 === 1 ? null : side < 0 ? 'shako' : 'kepi', hairStyle: i % 3 === 1 ? 'wild' : undefined, expr: 'laughing', flip: side > 0, x, y: 1640, h: 560, pose: { armR: [lerp(1.6, 2.3, clink), 0.5], armL: [0.6, 0.8], tilt: Math.sin(t * 4 + i) * 0.06 } });
        c.save(); c.translate(x + side * -150 * (0.6 + 0.4 * clink), 1220 - clink * 40); c.beginPath(); c.roundRect(-28, -40, 56, 80, 8); fillStroke(c, u, '#e2b84a'); c.restore(); }
      c.beginPath(); c.roundRect(80, 1600, 920, 60, 12); fillStroke(c, u, '#8a6a46'); for (let i = 0; i < 5; i++) { c.beginPath(); c.ellipse(200 + i * 170, 1590, 55, 26, 0, 0, 7); fillStroke(c, u, i % 2 ? '#c9853a' : '#e8d4a8', 4); }
      burst(c, u, 540, 1160, 70, clink, '#fff6df', 8);
    } else { const k = t - tPlayed, fall = seg(k, 0.55, 0.9), pull = Math.sin(k * 7) * 40 * (1 - fall);
      c.beginPath(); c.moveTo(-50, 1500 - fall * 60); c.lineTo(1130, 1500 - fall * 60); stroke(c, u, 22); stroke(c, u, 14, '#c9a26b');
      c.beginPath(); c.moveTo(540 + pull, 1470); c.lineTo(540 + pull, 1530); stroke(c, u, 16, '#f2c94c');
      for (let i = 0; i < 6; i++) { const side = i < 3 ? -1 : 1, x = 540 + pull + side * (180 + (i % 3) * 140) - side * fall * 60, flipK = fall * (1.2 + (i % 3) * 0.2);
        person(c, u, { ...(side < 0 ? RED(i) : BLUE(i)), expr: fall > 0 ? 'gasp' : 'rage', flip: side > 0, x, y: 1700 + fall * 40, h: 520, pose: { lean: side * (0.35 - flipK), armL: [1.5, 0.2], armR: [1.6, 0.1], legL: [side * 0.5, 0], legR: [side * 0.2, 0] } }); }
      if (fall > 0) dust(c, 540, 1700, fall, 7, 10, 260);
    }
    badge(c, 'FACT: SHARED HOLIDAYS AND SPORTS', 540, 470, PAL.teal);
  });
  sfx(T('holidays') + 0.1, 'clink', 0.8); sfx(tPlayed + 0.6, 'thump', 0.9); sfx(tPlayed + 0.7, 'cheer', 0.6);

  // THE KAISER: a Berlin study. An arbitration file; the giant stamp; the island turns American.
  shot(tThen3, tOnly, 8, (c, t, lt) => {
    c.drawImage(office('berlin', '#5a2a6a'), 0, 0);
    const sk = seg(t, T('island', 50) - 0.2, T('island', 50) + 0.1), up = seg(t, tSettled - 0.4, T('island', 50) - 0.2);
    person(c, u, { ...KAISER, expr: sk >= 1 ? 'proud' : 'deadpan', x: 540, y: 1560, h: 1000, gaze: [0, 0.6], pose: { armR: [lerp(1.0, 2.9, up) - sk * 1.9, 0.6], armL: [1.0, 1.4] } });
    c.beginPath(); c.roundRect(40, 1340, 1000, 90, 10); fillStroke(c, u, '#7a5534'); c.fillStyle = '#5a3e2b'; c.fillRect(80, 1430, 920, 490);
    c.save(); c.translate(540, 1300); c.beginPath(); c.rect(-260, -120, 520, 220); fillStroke(c, u, '#f1ead8'); c.font = '800 26px "Inter", sans-serif'; c.fillStyle = INK; c.textAlign = 'center'; c.fillText('ARBITRATION · SAN JUAN WATER BOUNDARY', 0, -80);
    c.beginPath(); c.ellipse(0, 10, 70, 40, 0.3, 0, 7); fillStroke(c, u, sk >= 1 ? '#a9bde0' : '#e8d9b8', 5); c.restore();
    const sy = lerp(800, 1290, ease.in(sk)) - (1 - up) * 200; c.save(); c.translate(820, sy); c.beginPath(); c.roundRect(-40, -180, 80, 150, 20); fillStroke(c, u, '#7a5534'); c.beginPath(); c.rect(-90, -30, 180, 40); fillStroke(c, u, '#3a2a1e'); c.restore();
    if (sk >= 1) { stampText(c, u, 640, 1310, 'U.S.A.', seg(t, T('island', 50) + 0.1, T('island', 50) + 0.6), '#2c3d6b', -0.12); const [sx, sy2] = shake(t, 8 * (1 - seg(t, T('island', 50), T('island', 50) + 0.3)), 50); c.translate(sx, sy2); }
    badge(c, 'KAISER WILHELM I · RULED 21 OCT 1872', 540, 470, '#5a2a6a');
  });
  sfx(T('island', 50) + 0.08, 'stamp', 1.0);

  // THE ONLY CASUALTY: a tiny wooden marker with a potato on top; one redcoat, one bluecoat, hats off. Then the pig rises, halo and all.
  shot(tOnly, tBec, 8, (c, t, lt) => {
    drawPnw(c, DUSK, { x: 500, y: 0, z: 1.15 });
    c.beginPath(); c.rect(525, 1500, 30, 160); fillStroke(c, u, '#8a6a46'); c.beginPath(); c.rect(470, 1540, 140, 30); fillStroke(c, u, '#8a6a46'); potato(c, 540, 1488, 34, 0.2);
    for (const [p, x, fl] of [[RED(2), 260, false], [BLUE(2), 820, true]]) person(c, u, { ...p, hat: null, hairStyle: 'wild', hairColor: '#5b3a29', expr: t > tPigE + 0.3 ? 'gasp' : 'crying', flip: fl, x, y: 1820, h: 700, gaze: t > tPigE + 0.3 ? [0, -0.8] : [0, 0.5], pose: { armR: [1.2, 1.4], armL: [0.6, 0.9] } });
    const rise = seg(t, tPigE - 0.1, tBec + 0.2); if (rise > 0) pig(c, u, { x: 540 + Math.sin(t * 2) * 40, y: lerp(1480, 900, ease.out(rise)), h: 360, ghost: true, wings: true, halo: true, ph: t, expr: 'proud', potato: true, chew: t });
    if (rise > 0) motes(c, t, 30, 'rgba(255,240,180,0.8)');
    badge(c, 'FACT: NO HUMAN CASUALTIES', 540, 470, PAL.teal);
  });
  sfx(tCas, 'tick', 0.0); sfx(tPigE, 'harp', 0.9);

  shot(tBec, END, 8, (c, t, lt) => hook(c, t, lt, tOver2));
  sfx(tBec, 'drum', 0.8); sfx(tOver2 - 0.1, 'skid', 1); sfx(tOver2 + 0.1, 'oink', 0.9);
}

export const overlayAt = () => 15.4;  // between "So he shot it" and the negotiation
export function duration() { if (!END) buildShots(); return END; }
export const events = () => { duration(); return { sfx: SFX, music: [[0, 'playful'], [T('soon') - 0.1, 'tense'], [T('but'), 'stop'], [T('refused'), 'playful'], [T('the', 53), 'mystery'], [T('because'), 'playful']] }; };
export function draw(c, t) {
  duration();
  const s = SHOTS.find(x => t >= x.a && t < x.b) || SHOTS[SHOTS.length - 1], lt = t - s.a;
  c.save(); c.fillStyle = PAL.paper; c.fillRect(0, 0, W, H);
  const z = 1 + 0.05 * (1 - ease.out(clamp(lt / 0.4))); c.translate(540, 960); c.scale(z, z); c.translate(-540, -960);
  s.f(c, t, lt); c.restore();
  vignette(c, 0.3);
  const cp = CAPS.find(x => t >= x.s && t < x.e);
  if (cp) { const key = cp.words.map((w, i) => KEY.test(w.replace(/,/g, '')) ? i : -1).filter(i => i >= 0); caption(c, u, 540, 1640, cp.words.join(' '), key, 0.85 + 0.15 * ease.back(clamp((t - cp.s) / 0.18))); }
  const prev = SHOTS[Math.max(0, SHOTS.indexOf(s) - 1)].meter; mayhemMeter(c, u, 190, 175, lt < 0.4 ? prev : s.meter);
  if (lt < 0.05 && s.a > 0) wash(c, '#fff6df', 0.3);
  c.drawImage(GRAIN, 0, 0);
}
