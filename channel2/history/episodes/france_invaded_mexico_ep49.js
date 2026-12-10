// France invaded Mexico over some stolen pastries (1838), Minute Mayhem history episode 49. Built to STYLE_GUIDE section 9
// (turned poses, interaction, full-body acting, two shots inside the setting, story-only jokes, one label at a time, motivated
// transitions). Plan: channel2/stories/france_invaded_mexico_ep49/SCRIPT_STORYBOARD.md. Facts: FACTS_france_invaded_mexico_ep49.md.
import { INK, PAL, LINE, stroke, fillStroke, rng, caption, mayhemMeter } from '../engine/style.js';
import { person, hat } from '../engine/character.js';
import { projector, pathOf, sea, land, coast, pin, stamp, route } from '../engine/map.js';
import { clamp, lerp, ease, seg, pop, walk, run, shake, burst, wash, vignette, stampText, dust, speedLines, bubble, sky } from '../engine/kit.js';
import { cached, motes, cloud } from '../engine/sets.js';
import { office, warship, cannon } from '../engine/pnw.js';
import { P, oneLeg, tricolour, eclair, eclairTray, crumbs, bakery, shelfCakes, basket, cakeStand, cakeItem, flour, pesoSack, miniBakery, claimForm, seesaw,
  horse, carriage, palace, throne, gate, sunsetSky, smokePuffs, dune, fortress, fieldTent, street, leg, coffin, spade, drum, candle, umbrella, bottleShip, calendar, toque, eyeshade } from '../engine/pastry.js';

const W = 1080, H = 1920, u = 1, FRR = '#c8323a';
let WORDS = [], CAPS = [], GRAIN, LANDS = [], END = 0, BAK, PAL_, TENT, STREET;
const SHOTS = [], SFX = [];
const KEY = /^(1838|pastries|stolen|fleet|warships|sixty|thousand|pesos|grievances|blockaded|bombarded|veracruz|leg|funeral|parade|cut|king|six|hundred|dug|power|peace|total|november|cakes|looted|ate)$/i;
const norm = w => w.toLowerCase().replace(/[^a-z0-9-]/g, '');
export const T = (w, after = 0) => { const x = WORDS.find(k => k.s >= after - 1e-3 && norm(k.w) === w); if (!x) throw new Error('no word ' + w + ' after ' + after); return x.s; };

export function setup(data) {
  WORDS = data.words; const topo = window.topojson, w = data.world;
  LANDS = topo.feature(w, w.objects.countries).features;
  GRAIN = cached('grain', W, H, g => { const img = g.createImageData(W, H), r = rng(11); for (let i = 0; i < img.data.length; i += 4) { const v = r() * 255; img.data[i] = img.data[i + 1] = img.data[i + 2] = v; img.data[i + 3] = 12; } g.putImageData(img, 0, 0); });
  BAK = bakery(); PAL_ = palace(); TENT = fieldTent(); STREET = street();
  let cur = []; const flush = () => { if (cur.length) CAPS.push({ s: cur[0].s, words: cur.map(x => x.w.replace(/[^\w,'-]/g, '').toUpperCase()) }); cur = []; };
  WORDS.forEach(x => { cur.push(x); if (x.end || x.comma || cur.length === 3 || (cur.length === 2 && x.w.length > 8)) flush(); }); flush();
  CAPS.forEach((cp, i) => cp.e = i + 1 < CAPS.length ? Math.min(CAPS[i + 1].s, cp.s + 2.2) : cp.s + 1.2);
}

// ------------------------------------------------------------------ cast: every silhouette different
const REMONTEL = { costume: 'farmer', tint: { torso: '#fbf8f0', sleeve: '#fbf8f0', overalls: '#efe6d0', legs: '#5a5a6a', shoes: '#2a1e14' }, hat: 'toque', curl: '#3a2a1e', skin: 0, bw: 1.35, belly: 1.4, hr: 1.12 };
const OFF_A = { costume: 'bluecoat', tint: { epaulettes: '#e2b84a', legs: '#f4efe4' }, hat: 'shako', skin: 3, bw: 0.78, hy: 1.1, moustache: '#2c2230' };      // thin, tall
const OFF_B = { costume: 'bluecoat', tint: { epaulettes: '#e2b84a', legs: '#f4efe4' }, hat: 'shako', skin: 2, bw: 1.3, belly: 1.25, sideburns: '#2c2230' };       // stout
const CLERK = { costume: 'clerk17', tint: { ruff: null, torso: '#e8dfc8', sleeve: '#e8dfc8', legs: '#4a4a56' }, hat: 'eyeshade', skin: 1, bw: 0.8, hr: 0.95 };
const KING = { costume: 'emperor', tint: { torso: '#26357a', sleeve: '#26357a' }, hat: 'crown', skin: 0, bw: 1.3, belly: 1.6, sideburns: '#cfc9c0', hr: 1.05 };
const ADMIRAL = { costume: 'naval', hat: 'bicorne', skin: 1, bw: 1.05, sideburns: '#c9c3bb', moustache: '#c9c3bb' };
const SAILOR = { costume: 'soldier', tint: { torso: '#f3efe6', sleeve: '#f3efe6', legs: '#243a6b', belt: '#243a6b', pockets: false }, hat: 'kepi', skin: 2, bw: 0.95 };
const SANTA = { costume: 'bluecoat', tint: { torso: '#26357a', sleeve: '#26357a', epaulettes: '#e2b84a', sash: '#2f6b4a', legs: '#f0e6cf' }, hat: 'bicorne', skin: 2, bw: 0.95, hy: 1.05, sideburns: '#2c2230' };
const BRIT = { costume: 'redcoat', hat: 'tophat', skin: 0, bw: 0.9, moustache: '#d9a441' };
const SURGEON = { costume: 'hbc', tint: { torso: '#efe8d6', sleeve: '#efe8d6', waistcoat: null, legs: '#5a5a66' }, hairStyle: 'bald', skin: 1, bw: 1.0, beard: '#5b3a29' };
const ORDERLY = { costume: 'farmer', tint: { torso: '#cfc7b4', sleeve: '#cfc7b4', overalls: '#8a7a60', legs: '#8a7a60' }, skin: 3, bw: 0.85 };
const DIGGER = k => ({ costume: 'farmer', tint: { torso: k ? '#8a7a60' : '#b5562e', sleeve: k ? '#8a7a60' : '#b5562e', overalls: '#6a5a45' }, hat: 'straw', skin: 3 + k % 2 - 1, bw: k ? 1.1 : 0.85 });
const PRIEST = { costume: 'doublet', tint: { ruff: null, torso: '#1d1b24', sleeve: '#1d1b24', buttons: '#c9c3bb', chain: null }, hairStyle: 'bald', skin: 1, bw: 0.95 };
const SOLDIER = k => ({ costume: 'bluecoat', tint: { epaulettes: '#e2b84a', legs: '#f4efe4' }, hat: 'shako', skin: [2, 3, 1, 4][k % 4], bw: 0.9 + (k % 3) * 0.1 });
const CROWD = k => ({ costume: 'farmer', tint: { torso: '#232a52', sleeve: '#232a52', overalls: '#232a52', legs: '#1b1d2b' }, skin: 1 + k % 4, hairCol: k % 3, back: true, bw: 0.9 + (k % 3) * 0.12 });

const badge = (c, text, x, y, col = PAL.teal, fs = 34) => { c.save(); c.font = `900 ${fs}px "Inter", sans-serif`; const w = c.measureText(text).width + fs * 1.2, hh = fs * 1.8; c.beginPath(); c.roundRect(x - w / 2, y - hh / 2, w, hh, hh / 2); fillStroke(c, u, col, 5); c.fillStyle = '#fff6df'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(text, x, y + fs * 0.06); c.restore(); };
const sfx = (t, k, g = 1) => SFX.push([+t.toFixed(3), k, g]);
const shot = (a, b, meter, f) => SHOTS.push({ a, b, meter, f });
function tumble(c, p, x, y, h, rot, pose = {}) { c.save(); c.translate(x, y); c.rotate(rot); P(c, u, { ...p, x: 0, y: h * 0.5, h, pose: { ...pose } }); c.restore(); }
const flail = (t, k = 1, s = 0) => ({ armL: [2.2 + Math.sin(t * 17 + s) * 0.7 * k, 0.5 + Math.sin(t * 13 + s) * 0.4], armR: [2.0 + Math.cos(t * 15 + s) * 0.7 * k, 0.6], legL: [0.5 + Math.sin(t * 16 + s) * 0.5 * k, 0.3], legR: [-0.4 + Math.cos(t * 14 + s) * 0.5 * k, 0.4] });
// a hat that is no longer on a head: draws at its own position
function lostHat(c, kind, x, y, rot, r = 60) { c.save(); c.translate(x, y); c.rotate(rot); if (kind === 'eyeshade') eyeshade(c, u, r); else if (kind === 'toque') toque(c, u, r); else hat(c, u, r, kind, '#2c2230'); c.restore(); }
const stuffed = (c, x, y, r, f, skin, k = 1) => { c.beginPath(); c.ellipse(x + f * r * 0.55, y + r * 0.42, r * 0.5 * k, r * 0.42 * k, 0, 0, 7); fillStroke(c, u, skin, LINE.main * 0.8); };
const skinOf = p => PAL.skins[p.skin ?? 1];
function waves(c, t, y, amp, col, seed = 1, foam = true) {
  c.beginPath(); c.moveTo(-20, 2100); c.lineTo(-20, y); for (let x = -20; x <= W + 40; x += 40) c.lineTo(x, y + Math.sin(x * 0.012 + t * 2 + seed) * amp + Math.sin(x * 0.03 - t * 1.5 + seed * 2) * amp * 0.4); c.lineTo(W + 40, 2100); c.closePath(); fillStroke(c, u, col, LINE.inner);
  if (foam) for (let x = 0; x < W; x += 90) { const yy = y + Math.sin((x + 20) * 0.012 + t * 2 + seed) * amp + Math.sin((x + 20) * 0.03 - t * 1.5 + seed * 2) * amp * 0.4; c.beginPath(); c.moveTo(x, yy + 4); c.quadraticCurveTo(x + 20, yy - 14, x + 44, yy + 2); stroke(c, u, 5, 'rgba(255,255,255,0.8)'); }
}
function bowWipe(c, t, a = 5.95, d = 0.9) { const k = seg(t, a, a + d); if (k <= 0 || k >= 1) return; const s = lerp(W + 100, -1100, ease.io(k));
  c.save(); c.beginPath(); c.moveTo(s + 300, -60); c.bezierCurveTo(s - 40, 400, s - 90, 1400, s + 300, 1980); c.lineTo(s + 950, 1980); c.lineTo(s + 950, -60); c.closePath(); fillStroke(c, u, '#1f1d24', 10);
  c.fillStyle = '#f1ead8'; c.beginPath(); c.moveTo(s + 330, 880); c.bezierCurveTo(s + 160, 960, s + 140, 1040, s + 330, 1100); c.lineTo(s + 950, 1100); c.lineTo(s + 950, 880); c.fill();
  for (let i = 0; i < 3; i++) { c.fillStyle = '#1f1d24'; c.fillRect(s + 520 + i * 180, 920, 70, 60); c.fillStyle = '#4a4f5a'; c.fillRect(s + 510 + i * 180, 940, 40, 22); } c.restore(); }

// ------------------------------------------------------------------ the hook (also the loop)
function fleet(c, t, fin = 0, tPlop = 0) {
  const bob = Math.sin(t * 1.7) * 9; c.save(); c.translate(0, bob);
  const pz = (fin ? lerp(1.0, 1.3, ease.io(seg(t, END - 1.4, END - 0.1))) : lerp(1.3, 1.38, seg(t, 0, 5.9))); c.translate(900, 1750); c.rotate(Math.sin(t * 2.1) * 0.035); c.scale(pz, pz); c.translate(-900, -1750);
  sky(c, 0, -40, W, 1300, '#7cc7ee', '#e6f6ff'); c.beginPath(); c.arc(840, 330, 120, 0, 7); c.fillStyle = '#ffe9a0'; c.fill(); cloud(c, 230, 330, 330); cloud(c, 700, 560, 260, '#fff'); cloud(c, 980, 780, 200);
  c.fillStyle = '#5fa8d8'; c.fillRect(0, 1180, W, 900);
  const ret = fin ? seg(t, END - 1.4, END - 0.1) : 0, drift = fin * 110 * (1 - ret);
  warship(c, u, 120 + drift, 1215, 400, t, { ensign: false, seed: 2, guns: 1 }); warship(c, u, 640 + drift, 1235, 470, t, { ensign: false, seed: 4, guns: 1 }); if (fin) warship(c, u, -300 + drift * 3, 1200, 380, t, { ensign: false, seed: 7, guns: 1 });
  waves(c, t, 1262, 8, '#4d9cc6', 3, false);
  for (let i = 0; i < 2; i++) { const k = ((t * 0.7 + i * 0.5) % 1); smokePuffs(c, 300 + i * 420, 1170, t + i, 3, 28, 'rgba(255,255,255,0.8)'); }
  const x = 360, y = 1780, L = 1560; warship(c, u, x, y, L, t, { ensign: false, seed: 0, guns: 1.4 });
  tricolour(c, u, x + 0.36 * L, y - L * 0.66, 120, t, false);
  for (const gx of [-0.34, -0.02, 0.3]) smokePuffs(c, x + gx * L, y - L * 0.055, t * 1.3 + gx * 9, 3, 26, 'rgba(255,255,255,0.85)');
  for (const gx of [-0.34, -0.02, 0.3]) { const k = ((t * 0.8 + gx * 4 + 5) % 1.5); if (k < 0.3) burst(c, u, x + gx * L, y - L * 0.055, 150, k / 0.3, PAL.mustard, 10); }
  const deck = y - L * 0.1;
  const ph = t * 1.5, w = walk(ph, 1), sw = Math.sin(t * 2.6) * 0.04 + (fin ? 0 : 0);
  const trayTilt = fin ? lerp(lerp(0.05, 0.42, ease.io(seg(t, tPlop - 1.2, tPlop - 0.1))), sw, ret) : sw;
  const sx = 400 + (fin ? Math.sin(t * 1.2) * 20 : Math.sin(t * 1.5) * 24), sh = 560;
  P(c, u, { ...SAILOR, turn: 1, x: sx, y: deck - w.bob, h: sh, expr: fin && t > tPlop - 0.5 ? 'gasp' : 'proud', pose: { ...w, armL: [-1.7, 0.05], armR: [1.65, 0.05], lean: 0.03 } });
  const hx = sx + 250, hy = deck - w.bob - sh * 0.5 + 40;
  eclairTray(c, u, hx, hy, 0.75, trayTilt, fin && ret < 0.5 ? 5 : -1);
  if (fin && ret < 0.3) { const kk = t - (tPlop - 0.3); if (kk > 0) { const ex = hx + 50 + kk * 330, ey = hy - 100 + 600 * kk * kk + kk * 60; if (ey < 1830) eclair(c, u, ex, ey, 0.85, 0.5 + kk * 3); } }
  P(c, u, { ...ADMIRAL, turn: 1, x: 910, y: deck - Math.abs(Math.sin(t * 1.5 + 1)) * 5, h: 600, expr: 'proud', pose: { armL: [-1.55, 0], armR: [0.2, 0.1], lean: -0.04 } });
  waves(c, t, 1800, 14, '#2f86ab', 5); waves(c, t, 1880, 18, '#256f92', 8);
  if (fin) { const k = t - tPlop; if (k > 0 && k < 1.4) { for (let i = 0; i < 3; i++) { const r = 40 + k * 120 + i * 40; c.beginPath(); c.ellipse(800, 1840, r, r * 0.25, 0, 0, 7); c.save(); c.globalAlpha = (1 - k / 1.4) * (1 - i * 0.25); stroke(c, u, 6, '#fff'); c.restore(); }
      if (k < 0.5) for (let i = 0; i < 6; i++) { c.beginPath(); c.arc(800 + (i - 2.5) * 30, 1830 - Math.sin(k * 6.28) * 150 * (0.5 + i % 3 * 0.3), 9, 0, 7); c.fillStyle = '#e8f6ff'; c.fill(); } } }
  c.restore();
}

function buildShots() {
  const b = {}; b.a = T('a', 6) - 0.15; b.mex = T('mexican') - 0.1; b.his = T('his', 11) - 0.1; b.leg = T('legend') - 0.05; b.he = T('he', 15) - 0.05; b.the1 = T('the', 18) - 0.1; b.so1 = T('so', 20) - 0.05;
  b.of = T('of', 22) - 0.1; b.the2 = T('the', 23) - 0.1; b.tot = T('total') - 0.05; b.so2 = T('so', 29) - 0.05; b.on = T('on', 32) - 0.05; b.they = T('they', 34) - 0.05; b.gen = T('general') - 0.05;
  b.cannon = T('a', 39.5) - 0.05; b.doc = T('doctors') - 0.05; b.brit = T('britain') - 0.05; b.and1 = T('and', 47) - 0.05; b.war = T('the', 48.5) - 0.05; b.then = T('then') - 0.05; b.and2 = T('and', 52.5) - 0.05;
  b.aleg = T('a', 55) - 0.05; b.with = T('with') - 0.05; b.so3 = T('so', 58) - 0.05;
  END = WORDS[WORDS.length - 1].e + 1.0;
  const tPast = T('pastries'), tMons = T('monsieur'), tSaid = T('said'), tLoot = T('looted'), tAte = T('ate'), tDem = T('demanded'), tSixty = T('sixty'), tPesos = T('pesos'), tWorth = T('worth'), tUnder = T('under'), tThou = T('thousand', 19);
  const tCompl = T('complained'), tKing = T('king', 21), tAdded = T('added'), tGriev = T('grievances'), tBill = T('bill'), tSix = T('six'), tPes2 = T('pesos', 27), tBlock = T('blockaded'), tCoast = T('coast');
  const t27 = T('twenty-seventh'), tNov = T('november'), tBomb = T('bombarded'), tFort = T('fortress'), tVera = T('veracruz'), tSanta = T('santa', 37), tDef = T('defence'), tShot = T('shot'), tShat = T('shattered'), tLegS = T('leg', 41);
  const tCut = T('cut'), tOff = T('off'), tPeace = T('peace'), tMonths = T('months'), tPower = T('power'), tDug = T('dug'), tUp = T('up', 52), tFun = T('funeral'), tALeg = T('leg', 55), tPar = T('parade'), tFleetE = T('fleet', 59);

  // 1 HOOK: mid-action from frame 0, camera low on the waves: a French frigate, an eclair tray carried aloft, the admiral pointing the way
  shot(0, b.a, 1, (c, t, lt) => { fleet(c, t); stampText(c, u, 540, 450, '1838', Math.max(0.3, seg(t, 0.15, 0.5)), PAL.coral, -0.08); bowWipe(c, t); });
  sfx(0.05, 'whoosh', 0.7); sfx(0.4, 'bang', 0.5); sfx(1.3, 'bang', 0.5); sfx(2.1, 'horn', 0.5); sfx(2.7, 'bang', 0.5); sfx(3.9, 'bang', 0.5); sfx(4.9, 'thump', 0.5); sfx(5.95, 'whoosh', 0.9);

  // 2 INSIDE THE SHOP: Remontel proud among his cakes (foreground basket and cake stand frame the view)
  shot(b.a, b.mex, 2, (c, t, lt) => {
    c.drawImage(BAK, 0, 0); shelfCakes(c, u, 1);
    const hop = Math.abs(Math.sin(t * 5)) * 10, arr = Math.sin(t * 3.4);
    for (const [cx, cy, k] of [[860, 1230, 0], [980, 1230, 1]]) cakeItem(c, u, cx, cy, 0.85, k);
    P(c, u, { ...REMONTEL, turn: 0.5, x: 430, y: 1590 - hop, h: 700, expr: lt < 1.3 ? 'proud' : 'laughing', pose: { lean: 0.04 + arr * 0.04, armL: [-1.2 + arr * 0.4, -0.7], armR: [0.5 - arr * 0.4, 0.4], legL: [0.15, 0], legR: [-0.15 + hop * 0.01, 0] } });
    eclairTray(c, u, 560, 1090 - hop, 0.55, 0, -1);
    for (let i = 0; i < 3; i++) { const k = (t * 0.6 + i / 3) % 1; c.save(); c.globalAlpha = Math.sin(k * 3.14); c.font = '900 70px "Inter", sans-serif'; c.fillStyle = PAL.coral; c.strokeStyle = INK; c.lineWidth = 9; c.strokeText('♪', 560 + i * 60 + Math.sin(k * 9) * 20, 980 - k * 260); c.fillText('♪', 560 + i * 60 + Math.sin(k * 9) * 20, 980 - k * 260); c.restore(); }
    basket(c, u, 150, 1960, 1.05); cakeStand(c, u, 930, 1990, 1.1, 3);
    if (t > tMons - 0.05) badge(c, 'MONSIEUR REMONTEL · PASTRY COOK', 540, 470, '#7a2a2a');
    bowWipe(c, t);
  });
  sfx(b.a + 0.4, 'harp', 0.3); sfx(tMons, 'ding', 0.4);

  // 3 THE LOOTING: officers burst in from the right, sweep the shelves, flip a table, rip the tray out of his hands
  shot(b.mex, b.his, 3, (c, t, lt) => {
    const k = t - b.mex, ax = lerp(1500, 520, ease.out(seg(t, b.mex, b.mex + 0.9))) - (t > b.mex + 1.3 ? ease.in(seg(t, b.mex + 1.3, b.his)) * 1500 : 0), bx = ax + 180;
    const [sx, sy] = shake(t, k > 0.85 && k < 1.2 ? 12 : 3, 40); c.save(); c.translate(sx, sy);
    c.drawImage(BAK, 0, 0); shelfCakes(c, u, 1, Math.min(ax, 1300) + 60 * 0 + (t > b.mex + 1.3 ? 0 : 0));
    const tabK = seg(t, b.mex + 0.85, b.mex + 1.5), tx = 600 + tabK * 120, ty = 1600 - Math.sin(tabK * 3.14) * 380;
    c.save(); c.translate(tx, ty); c.rotate(tabK * 2.8); c.beginPath(); c.ellipse(0, -120, 150, 34, 0, 0, 7); fillStroke(c, u, '#8a5a34'); c.beginPath(); c.moveTo(0, -90); c.lineTo(0, 0); stroke(c, u, 18); stroke(c, u, 10, '#6e4a2c'); c.restore();
    if (tabK < 1) for (let i = 0; i < 3; i++) cakeItem(c, u, tx - 80 + i * 80 + tabK * (i - 1) * 260, ty - 140 - tabK * 200 * (i % 2 + 1) + tabK * tabK * 350 + (1 - tabK) * 0, 0.7, i * 2 % 5);
    const tug = seg(t, b.mex + 1.0, b.mex + 1.35), yank = seg(t, b.mex + 1.3, b.mex + 1.6);
    const rx = t < b.mex + 1.3 ? 330 : 330 + (1 - ease.out(yank)) * 0 - yank * 120;
    if (t < b.mex + 1.45) P(c, u, { ...REMONTEL, turn: 0.75, x: rx, y: 1590, h: 700, expr: tug > 0 ? 'rage' : 'gasp', pose: { lean: 0.15 * tug - 0.1 * yank, armL: [-1.5, 0.1], armR: [1.3, 0.1], legL: [0.3, 0], legR: [-0.3, 0] } });
    else { c.save(); c.translate(rx - 60 + yank * 0, 1560); c.rotate(-1.45); P(c, u, { ...REMONTEL, turn: 0.6, x: 0, y: 350, h: 700, expr: 'sheepish', pose: { armL: [-2.6, 0.2], armR: [2.4, 0.2] } }); c.restore(); }
    const wA = run(t * 2.2, 1), wB = run(t * 2.0 + 0.3, 1), going = t > b.mex + 1.3;
    P(c, u, { ...OFF_A, flip: true, turn: 1, x: ax, y: 1570 - wA.bob, h: 820, expr: 'laughing', pose: { ...wA, armL: [-0.9, -0.5], armR: [1.0, 0.3] } });
    P(c, u, { ...OFF_B, flip: true, turn: 1, x: bx, y: 1600 - wB.bob, h: 760, expr: 'smug', pose: { ...wB, armL: [-1.4 + (going ? 0.2 : 0), -0.1], armR: [1.2, 0.2] } });
    const tray = t < b.mex + 1.3 ? [lerp(bx - 60, rx + 120, tug), 1230] : [bx - 90, 1240];
    if (t > b.mex + 0.6) eclairTray(c, u, tray[0], tray[1], 0.55, 0, -1);
    flour(c, rx + 80, 1250, seg(t, b.mex + 1.3, b.mex + 1.9), 4, 180); if (tabK > 0.6) flour(c, 700, 1560, seg(t, b.mex + 1.35, b.mex + 1.9), 7, 150);
    basket(c, u, 150, 1960, 1.05); c.restore();
  });
  sfx(b.mex - 0.02, 'bang', 0.7); sfx(b.mex + 0.9, 'clonk', 0.8); sfx(b.mex + 1.0, 'clink', 0.6); sfx(b.mex + 1.35, 'rip', 0.5); sfx(b.mex + 1.55, 'thump', 0.7);

  // 4 QUIET GAP (the subscribe overlay sits in the top strip here): the empty shop, Remontel's back to us; one crumb falls; he turns and slumps
  shot(b.his, b.leg, 3, (c, t, lt) => {
    const pz = lerp(1, 1.18, ease.io(seg(t, b.his, b.leg))); c.save(); c.translate(540, 1100); c.scale(pz, pz); c.translate(-540, -1100);
    c.drawImage(BAK, 0, 0); shelfCakes(c, u, 0.04);
    for (const [x, y, r] of [[250, 1600, 0.3], [700, 1650, 1.2], [480, 1720, 2.2]]) { c.save(); c.translate(x, y); c.rotate(r); c.beginPath(); c.ellipse(0, 0, 70, 20, 0, 0, 7); c.fillStyle = 'rgba(255,250,240,0.85)'; c.fill(); c.restore(); }
    eclairTray(c, u, 860, 1235, 0.6, 0.0, 0); c.save(); c.beginPath(); c.rect(600, 1000, 500, 300); c.clip(); c.restore();
    const turn = seg(t, b.his + 0.8, b.his + 1.2), slump = ease.out(seg(t, b.his + 1.1, b.his + 1.5));
    P(c, u, { ...REMONTEL, back: turn < 0.5, turn: turn >= 0.5 ? 0.5 : 0, x: 400, y: 1600, h: 700 * (1 - 0.1 * slump), expr: slump > 0 ? 'crying' : 'deadpan', pose: { lean: 0.12 * slump, armL: [0.3, -0.1 + slump * 0.2], armR: [0.3, -0.1], legL: [0.15, 0], legR: [-0.15, 0] } });
    const ck = seg(t, b.his + 0.35, b.his + 0.85); if (ck > 0 && ck < 1) { c.beginPath(); c.ellipse(660, 700 + ck * 540, 10, 7, 0, 0, 7); fillStroke(c, u, '#e3a85c', 3); } if (ck >= 1) crumbs(c, 0, 0, 0, 0);
    c.restore();
  });
  sfx(b.his + 0.85, 'tick', 0.5); sfx(b.his + 1.15, 'boing', 0.3);

  // 5 THE LEGEND: crumb close-up. Two officers in profile, cheeks stuffed; one licks cream off his sword, the other burps and his shako hops.
  shot(b.leg, b.he, 4, (c, t, lt) => {
    const g = c.createRadialGradient(540, 900, 100, 540, 900, 1200); g.addColorStop(0, '#fbe9c8'); g.addColorStop(1, '#e8b87a'); c.fillStyle = g; c.fillRect(0, 0, W, H);
    for (let i = 0; i < 24; i++) { const k = (t * 0.5 + i * 0.137) % 1; c.beginPath(); c.arc((i * 211) % W, k * 2000 - 50, 6 + (i % 4) * 4, 0, 7); fillStroke(c, u, i % 2 ? '#e3a85c' : '#fff0d8', 3); }
    const chew = Math.sin(t * 16) * 0.5 + 0.5, burp = seg(t, tAte + 0.15, tAte + 0.5) * (1 - seg(t, tAte + 0.7, tAte + 1.0));
    const hA = 1300, hB = 1300, yy = 1900, rA = hA * 0.21, hcy = yy - hA * 0.5 - rA * 0.92;
    P(c, u, { ...OFF_A, hat: null, turn: 1, x: 260, y: yy, h: hA, expr: 'proud', pose: { lean: 0.05, tilt: 0.04 * chew } });
    P(c, u, { ...OFF_B, hat: null, flip: true, turn: 1, x: 830, y: yy, h: hB, expr: burp > 0.3 ? 'gasp' : 'smug', pose: { lean: -0.04, tilt: -0.03 * chew } });
    stuffed(c, 260 + rA * 0.42, hcy, rA, 1, skinOf(OFF_A), 1 + chew * 0.1); stuffed(c, 830 - rA * 0.42, hcy, rA, -1, skinOf(OFF_B), 1 - burp * 0.5);
    c.save(); c.translate(260 + 20, hcy); hat(c, u, rA, 'shako', '#2c2230'); c.restore();
    c.save(); c.translate(830 - 20, hcy - Math.sin(burp * 3.14) * 150); c.scale(1, 1); hat(c, u, rA, 'shako', '#2c2230'); c.restore();
    // the sword, dripping cream, between them; a pink tongue licks it
    c.save(); c.translate(560, hcy + rA * 1.1); c.rotate(-0.1); c.beginPath(); c.rect(-300, -9, 560, 18); fillStroke(c, u, '#d7dce2', 4); c.beginPath(); c.ellipse(-260, 0, 90, 16, 0, 0, 7); fillStroke(c, u, '#fff6e0', 3); c.restore();
    const lick = Math.max(0, Math.sin(t * 7)); c.beginPath(); c.ellipse(260 + rA * 1.35 + lick * 40, hcy + rA * 0.62, 60 + lick * 20, 18, 0.15, 0, 7); fillStroke(c, u, PAL.coral, LINE.inner);
    if (burp > 0) { c.save(); c.globalAlpha = burp; for (let i = 0; i < 4; i++) { c.beginPath(); c.arc(700 - rA * 0.4 - i * 42, hcy + rA * 0.72 - i * 12, 24 + i * 10, 0, 7); fillStroke(c, u, '#e9f5d0', 4); } c.restore(); }
    stampText(c, u, 540, 1330, 'LEGEND', seg(t, b.leg + 0.02, b.leg + 0.45), PAL.coral, -0.1);
  });
  sfx(b.leg + 0.02, 'stamp', 0.7); sfx(b.leg + 0.4, 'pop', 0.3); sfx(b.leg + 0.9, 'pop', 0.3); sfx(tAte + 0.3, 'boing', 0.6); sfx(tAte + 0.25, 'whoosh', 0.3);

  // 6 THE CLAIM: Remontel (profile, left) slaps the form on the counter; the clerk (profile, right) reels, his eyeshade flying
  shot(b.he, b.the1, 5, (c, t, lt) => {
    c.drawImage(office('office', '#7a2030'), 0, 0);
    const slap = seg(t, tSixty - 0.12, tSixty + 0.12), after = seg(t, tSixty + 0.08, tSixty + 0.7), walkK = ease.out(seg(t, b.he, tDem + 0.2)), wk = walk(t * 2.2, 1 - walkK);
    rrC(c, 380, 1360, 330, 340, '#8a5a34'); rrC(c, 350, 1330, 390, 50, '#b98a52');
    P(c, u, { ...CLERK, hat: after > 0.05 ? null : 'eyeshade', flip: true, turn: 1, x: 800 + after * 30, y: 1700, h: 800, expr: after > 0.05 ? 'gasp' : 'deadpan', pose: { lean: -0.32 * ease.out(after), armL: [-2.4 * after, 0.3], armR: [2.3 * after, 0.3], legL: [0.12, 0], legR: [-0.12 - after * 0.3, 0] } });
    if (after > 0) lostHat(c, 'eyeshade', 800 + 30 + after * 140 + 20, 940 - after * 360 + after * after * 700, after * 7, 70);
    const px = lerp(40, 250, walkK);
    P(c, u, { ...REMONTEL, turn: 1, x: px, y: 1700 - wk.bob * (1 - walkK), h: 760, expr: slap > 0 ? 'rage' : 'furious', pose: { ...wk, lean: 0.08 + 0.1 * slap, armL: slap > 0.9 ? [-1.45, 0.1] : [-2.4 + slap * 1.0, 0.1], armR: [0.3, 0.2] } });
    const fx = slap < 1 ? lerp(px + 260, 480, slap) : 480, fy = slap < 1 ? lerp(1090, 1290, slap) : 1290; claimForm(c, u, fx, fy, 250, slap < 1 ? -0.3 + slap * 0.3 : 0.05, slap >= 1 && slap < 1.01 ? 1 : 0);
    if (slap >= 1) burst(c, u, 480, 1260, 130, seg(t, tSixty + 0.1, tSixty + 0.5), PAL.mustard, 10);
    if (t > tSixty - 0.1) badge(c, '60,000 PESOS', 540, 430, '#7a2a2a', 84);
  });
  sfx(b.he + 0.05, 'thump', 0.4); sfx(b.he + 0.4, 'thump', 0.4); sfx(tSixty + 0.1, 'bang', 0.9); sfx(tSixty + 0.15, 'whoosh', 0.5);

  // 7 THE SHOP IS WORTH LESS: a see-saw. The doll-size bakery sits on the left; a giant sack of pesos slams down on the right.
  shot(b.the1, b.so1, 6, (c, t, lt) => {
    sky(c, 0, 0, W, 1300, '#bfe3f2', '#f6ecd0'); c.fillStyle = '#b8c98a'; c.fillRect(0, 1360, W, 700); c.beginPath(); c.moveTo(0, 1360); c.lineTo(W, 1360); stroke(c, u, 6);
    const hit = tUnder + 0.55 + 0.1, drop = seg(t, tUnder - 0.1, hit), slam = seg(t, hit, hit + 0.18), fall = seg(t, hit + 0.2, hit + 0.9);
    const tilt = lerp(-0.1, 0.36, ease.in(slam)) - ease.out(seg(t, hit + 0.4, hit + 0.9)) * 0.05;
    seesaw(c, u, 540, 1100, tilt);
    const lx = 540 - 400 * Math.cos(tilt), ly = 1100 - 400 * Math.sin(tilt) - 26, rx = 540 + 400 * Math.cos(tilt), ry = 1100 + 400 * Math.sin(tilt) - 26;
    if (slam < 0.5) miniBakery(c, u, lx, ly, 1.1, tilt); else { const k = t - (hit + 0.1); miniBakery(c, u, lx - k * 60, ly - 900 * k + 1200 * k * k * 0.5 - 200 * Math.min(1, k * 2), 1.1, tilt - k * 8); }
    const sy = drop < 1 ? lerp(-500, ry, ease.in(drop)) : ry; pesoSack(c, u, rx, sy, 0.95, drop < 1 ? Math.sin(t * 8) * 0.04 : 0);
    if (slam > 0) { burst(c, u, rx, ry, 190, seg(t, hit, hit + 0.45), PAL.mustard, 12); dust(c, rx - 100, ry, seg(t, hit, hit + 0.8), 3, 8, 90); }
    const jump = seg(t, hit, hit + 0.3) * (1 - seg(t, hit + 0.3, hit + 0.8));
    P(c, u, { ...REMONTEL, turn: 0.6, x: 540, y: 1860 - jump * 80, h: 600, expr: slam > 0 ? 'gasp' : 'sheepish', gaze: [0, slam > 0 ? -0.8 : 0], pose: { lean: -0.05, armL: [-2.2 * slam, 0.2], armR: [2.3 * slam, 0.2] } });
    if (t > tWorth + 0.05) badge(c, 'SHOP VALUE: UNDER 1,000', 540, 430, '#2a9d8f', 54);
    if (slam > 0 && slam < 1) { const [sx, sy2] = shake(t, 16 * (1 - slam), 40); c.translate(sx, sy2); }
  });
  sfx(tUnder - 0.1, 'whoosh', 0.6); sfx(tUnder + 0.65, 'clonk', 1.0); sfx(tUnder + 0.7, 'boing', 0.8); sfx(tUnder + 1.1, 'pop', 0.4);

  // 8 TO THE KING: a coach gallops across (sped-up street), then we push through the palace doors into the throne room; the form is tugged
  shot(b.so1, b.of, 6, (c, t, lt) => {
    c.save(); c.drawImage(STREET, 0, 0); const off = (t * 700) % 1080; for (let i = -1; i < 2; i++) { c.save(); c.globalAlpha = 0.5; c.translate(-off + i * 1080, 0); c.fillStyle = 'rgba(255,255,255,0.0)'; c.restore(); }
    c.fillStyle = 'rgba(198,162,107,0.9)'; for (let i = 0; i < 8; i++) { const x = ((i * 190 - t * 1400) % 1500 + 1500) % 1500 - 200; c.fillRect(x, 1700 + (i % 3) * 60, 120, 10); }
    const gp = (t * 3.3), px = 400;
    horse(c, u, px + 360, 1500, 0.95, { ph: gp, col: '#8a5a34' }); carriage(c, u, px - 140, 1500, t); c.beginPath(); c.moveTo(px + 70, 1330); c.lineTo(px + 250, 1330); stroke(c, u, 8);
    P(c, u, { ...REMONTEL, turn: 0.7, x: px - 120, y: 1370 + Math.sin(t * 22) * 5, h: 440, expr: 'furious', pose: { armL: [-2.5 + Math.sin(t * 14) * 0.3, 0], armR: [0.3, 0] } });
    rrC(c, px - 230, 1330, 220, 30, '#26357a'); claimForm(c, u, px - 280, 1250 + Math.sin(t * 12) * 20, 190, -0.5 + Math.sin(t * 12) * 0.3, 0);
    speedLines(c, u, 0, 700, W, 900, t * 3, 1); c.restore();
    // push through the doors: the gate zooms from the far end of the street to fill the frame, the doors swing in
    const dk = seg(t, b.so1 + 0.6, b.of - 0.02);
    if (dk > 0) { c.save(); const z = lerp(0.25, 3.0, ease.in(dk)); c.translate(540, 1100); c.scale(z, z); c.translate(-540, -1100); c.fillStyle = '#e8d9b8'; c.fillRect(-1500, -1500, 4000, 3500); c.fillStyle = '#c9bda4'; c.fillRect(-1500, 1100, 4000, 900); gate(c, u, 540, 1100, 460, 560, ease.out(seg(dk, 0.7, 1))); c.restore(); }
    if (dk > 0.97) wash(c, '#fff6df', seg(dk, 0.97, 1) * 0.9);
  });
  sfx(b.so1 + 0.05, 'whoosh', 0.7); for (let i = 0; i < 4; i++) sfx(b.so1 + 0.1 + i * 0.22, 'thump', 0.25); sfx(b.of - 0.5, 'creak', 0.8); sfx(b.of - 0.2, 'bang', 0.6);

  shot(b.of, b.the2, 6, (c, t, lt) => {      // 8b inside the palace: the tug of war over the form
    c.drawImage(PAL_, 0, 0); throne(c, u, 830, 1310, 1.0);
    const tug = Math.sin((t - b.of) * 13) * seg(t, b.of + 0.35, b.the2) , pull = 0.5 + tug * 0.5;
    const kx = 830, rx = 190;
    P(c, u, { ...REMONTEL, turn: 0.9, x: rx + tug * 18, y: 1700, h: 800, expr: 'furious', pose: { lean: 0.18 + tug * 0.05, armL: [-1.6, 0.1], armR: [1.4, 0.1], legL: [0.4, 0], legR: [-0.3, 0] } });
    P(c, u, { ...KING, flip: true, turn: 0.9, x: kx - tug * 18, y: 1700, h: 900, expr: 'rage', pose: { lean: -0.12 - tug * 0.04, armL: [-1.6, 0.1], armR: [1.5, 0.1], legL: [0.3, 0], legR: [-0.3, 0] } });
    const mid = (rx + kx) / 2 + 60 + tug * 8; claimForm(c, u, mid, 1090, 230, 1.45, 0); claimForm(c, u, mid + 20, 1090, 230, 1.6, 0.8);
    stars_(c, mid, 1000, t);
  });
  sfx(b.of + 0.35, 'tick', 0.4); sfx(b.of + 0.5, 'rip', 0.4);

  // 9 THE LIST: the form unrolls into a scroll along the floor; courtiers lean over it adding entries; the king stamps
  shot(b.the2, b.tot, 7, (c, t, lt) => {
    c.drawImage(PAL_, 0, 0); throne(c, u, 830, 1300, 1.0);
    const len = ease.out(seg(t, b.the2 + 0.15, tGriev + 0.2)) * 1500, y0 = 1560, st = seg(t, tGriev - 0.1, tGriev + 0.15);
    c.save(); c.beginPath(); c.moveTo(900, y0 - 90); c.lineTo(900 - len, y0 - 130); c.lineTo(900 - len, y0 + 230); c.lineTo(900, y0 + 190); c.closePath(); fillStroke(c, u, '#fbf3df', 6); c.clip();
    const r = rng(5); for (let i = 0; i < 40; i++) { const ex = 900 - 60 - i * 70; if (ex < 900 - len) break; for (let j = 0; j < 3; j++) { c.beginPath(); c.moveTo(ex, y0 - 40 + j * 80); c.lineTo(ex - 50 * (0.5 + r() * 0.5), y0 - 40 + j * 80); stroke(c, u, 6, '#4a4a5a'); } } c.restore();
    c.beginPath(); c.ellipse(900 - len, y0 + 50, 40, 190, 0, 0, 7); fillStroke(c, u, '#efe3c4', 6);
    const cour = [[OFF_B, 640, 'noble17'], [CLERK, 380, 'clerk17'], [ADMIRAL, 130, 'doublet']];
    cour.forEach(([p0, cx, cs], i) => { if (len < 900 - cx + 40) return; const bw = Math.sin(t * 9 + i * 2);
      P(c, u, { ...p0, costume: cs, tint: cs === 'noble17' ? { torso: '#7a2a2a', sleeve: '#7a2a2a', legs: '#2a1e14' } : cs === 'doublet' ? { torso: '#3a3a6a', sleeve: '#3a3a6a' } : p0.tint, hat: i === 1 ? 'eyeshade' : null, flip: false, turn: 0.55, x: cx, y: 1500, h: 620, expr: 'smug', pose: { lean: 0.2 + bw * 0.05, armL: [-1.1, 0.4], armR: [0.9 + bw * 0.2, 0.5] } }); });
    P(c, u, { ...KING, flip: true, turn: 0.75, x: 830, y: 1300, h: 760, expr: st > 0.8 ? 'proud' : 'smug', pose: { legL: [1.45, -1.4], legR: [1.5, -1.4], lean: -0.05 - st * 0.08, armL: [-1.9 + st * 1.5, 0.3], armR: [0.4, 0.7] } });
    if (st > 0) burst(c, u, 700, 1130, 120, seg(t, tGriev + 0.1, tGriev + 0.5), PAL.coral, 12);
    P(c, u, { ...REMONTEL, turn: 0.4, x: 960, y: 1900, h: 520, flip: true, expr: t > tGriev ? 'gasp' : 'sheepish', pose: { armL: [0.5, 1.3], armR: [0.4, 1.4] } });
  });
  sfx(b.the2 + 0.2, 'rip', 0.5); sfx(tAdded, 'whoosh', 0.4); for (let i = 0; i < 4; i++) sfx(tAdded + 0.4 + i * 0.35, 'tick', 0.3); sfx(tGriev + 0.1, 'stamp', 0.9);

  // 10 THE TOTAL: close on the bottom of the scroll; the king's stamp slams "600,000 pesos"; Remontel's tiny form in the corner
  shot(b.tot, b.so2, 8, (c, t, lt) => {
    c.fillStyle = '#c9bda4'; c.fillRect(0, 0, W, H); rrC(c, 60, 0, 960, 1760, '#fbf3df'); c.beginPath(); c.rect(60, -20, 960, 1780); c.lineWidth = 8; c.strokeStyle = INK; c.stroke();
    const r = rng(9); for (let j = 0; j < 12; j++) { c.beginPath(); c.moveTo(130, 120 + j * 100); c.lineTo(130 + 500 * (0.5 + r() * 0.5) + (j % 3) * 100, 120 + j * 100); stroke(c, u, 8, '#4a4a5a'); }
    c.beginPath(); c.moveTo(130, 1360); c.lineTo(950, 1360); stroke(c, u, 8); c.beginPath(); c.moveTo(130, 1385); c.lineTo(950, 1385); stroke(c, u, 8);
    claimForm(c, u, 860, 330, 130, 0.2, 0); c.save(); c.translate(770, 330); c.beginPath(); c.moveTo(0, 0); c.lineTo(0, 0); c.restore();
    const down = ease.in(seg(t, tSix - 0.35, tSix + 0.28)), sy = lerp(-400, 720, down), hitK = seg(t, tSix + 0.28, tSix + 0.7);
    P(c, u, { ...KING, back: true, x: 640, y: 2330, h: 900, pose: { armL: [-0.2, 0], armR: [0, 0] }, hat: 'crown' });
    c.save(); c.translate(540, sy); c.beginPath(); c.rect(-18, -700, 36, 600); fillStroke(c, u, '#7a4a2e'); rrC(c, -170, -120, 340, 120, '#e2b84a'); rrC(c, -210, 0, 420, 54, '#7a4a2e'); c.restore();
    if (hitK > 0) { const k = hitK; stampText(c, u, 540, 760, '600,000 PESOS', Math.min(1, k * 2.2), PAL.coral, -0.07); burst(c, u, 540, 760, 420, k, PAL.mustard, 14); const [sx, sy2] = shake(t, 18 * (1 - k), 40); c.translate(sx, sy2); }
    for (const [cx, cs, fl, k] of [[930, 'noble17', true, 0], [60, 'clerk17', false, 1]]) { const sc = Math.sin(t * 10 + k * 2); P(c, u, { ...(k ? CLERK : OFF_B), costume: cs, tint: k ? CLERK.tint : { torso: '#7a2a2a', sleeve: '#7a2a2a', legs: '#2a1e14' }, hat: k ? 'eyeshade' : null, flip: fl, turn: 1, x: cx, y: 1500 + k * 0, h: 560, expr: hitK > 0 ? 'gasp' : 'smug', pose: { lean: 0.12, armL: [-1.3 + sc * 0.25, 0.3], armR: [0.4, 0.4] } }); }
    const bw = seg(t, tSix + 0.35, tSix + 0.9); P(c, u, { ...REMONTEL, turn: 0.4, x: 170, y: 1960, h: 700, expr: bw > 0 ? 'gasp' : 'sheepish', pose: { lean: 0.05 - bw * 0.05, armL: [0.3 + 2.0 * bw, 0.5], armR: [0.3, 1.2] } });
  });
  sfx(tSix - 0.35, 'whoosh', 0.6); sfx(tSix + 0.28, 'stamp', 1.0); sfx(tSix + 0.3, 'thump', 0.7);

  // 11 THE BLOCKADE: dive into the map from France to Veracruz; the dashed route, then a ring of ships around the port
  shot(b.so2, b.on, 6, (c, t, lt) => {
    sea(c, u, 0, 0, W, H, t * 3); const P = projector([-102, 6, 14, 56], 0, 0, 2400, 1500), vz = P([-96.13, 19.2]), br = P([-4.5, 48.4]);
    const k = ease.io(seg(t, b.so2, tCoast - 0.2)), z = lerp(0.46, 1.9, k), cx = lerp(1700, vz[0], k), cy = lerp(620, vz[1], k);
    c.save(); c.translate(540, 900); c.scale(z, z); c.translate(-cx, -cy);
    for (const f of LANDS) { const path = pathOf(f.geometry, P); land(c, u * 0.7, path, '#efe2c2'); coast(c, u * 0.5, path); }
    const pts = [br, P([-25, 42]), P([-50, 33]), P([-72, 25]), P([-84, 23.5]), P([-92, 21]), [vz[0] + 30, vz[1] - 10]], rk = ease.out(seg(t, b.so2 + 0.1, tCoast - 0.4));
    route(c, u * 2, pts, Math.max(0.3, rk));
    const n = Math.floor(rk * (pts.length - 1)); if (rk < 1) { const px = pts[Math.min(pts.length - 1, n)]; warship(c, u, px[0], px[1], 90, t, { ensign: false, seed: 1 }); }
    pin(c, u * 1.6, vz[0], vz[1], PAL.coral); c.font = '900 26px "Inter", sans-serif'; c.fillStyle = INK; c.textAlign = 'center'; c.fillText('VERACRUZ', vz[0], vz[1] + 38);
    const ring = ease.out(seg(t, tBlock + 0.6, tCoast + 0.2)); if (ring > 0) for (let i = 0; i < 7; i++) { const a = -0.9 + i * 0.52, d = 90 * ring; warship(c, u, vz[0] + Math.cos(a) * d * 1.5 + 10, vz[1] + Math.sin(a) * d * 0.6 - 6, 80, t, { ensign: false, seed: i }); }
    c.restore();
  });
  sfx(b.so2, 'whoosh', 0.7); sfx(tBlock, 'horn', 0.6); sfx(tCoast - 0.1, 'thunder', 0.4);

  // 12 INSIDE THE DECK (camera behind the gunners, looking out of the gun port): fuse, flash. The same view starts shot 13 before the whip pan.
  const deckView = (c, t, fireK, fused) => {
    sky(c, 0, 0, W, 1050, '#8fd0f0', '#e6f6ff'); c.fillStyle = '#5fa8d8'; c.fillRect(0, 1050, W, 700); waves(c, t, 1100, 8, '#4d9cc6', 3, false);
    fortress(c, u, 760, 1110, 260, 0, t); warship(c, u, 230, 1130, 340, t, { ensign: false, seed: 3 });
    c.fillStyle = '#3a2a1e'; c.fillRect(0, 0, W, 330); c.fillRect(0, 1250, W, 700); c.fillRect(0, 0, 120, 1250); c.fillRect(W - 120, 0, 120, 1250);
    c.beginPath(); c.rect(120, 330, 840, 920); stroke(c, u, 12, '#6e4a2c');
    for (let y = 1250; y < 1920; y += 70) { c.beginPath(); c.moveTo(0, y); c.lineTo(W, y); stroke(c, u, 4, 'rgba(0,0,0,0.35)'); }
    const rec = fireK > 0 ? Math.sin(Math.min(1, fireK * 3) * 3.14) * 1 : 0;
    cannon(c, u, 480 + rec * 70, 1240 + rec * 20, 2.6, -0.08, rec * 0.8);
    for (const [sx, k] of [[190, 0], [880, 1]]) { const ear = fused > 0.9 ? 1 : 0; P(c, u, { ...SAILOR, back: true, x: sx, y: 1960, h: 860, expr: 'gasp', pose: { lean: k ? -0.05 : 0.05, armL: ear ? [-2.6, 1.8] : [-1.0, 0.3], armR: ear ? [2.6, 1.8] : [0.5, 0.3] } }); }
    for (const [kx, ky] of [[470, 1860], [650, 1880]]) { c.beginPath(); c.roundRect(kx - 90, ky - 200, 180, 200, 22); fillStroke(c, u, '#8a5a34'); for (const hy of [-150, -50]) { c.beginPath(); c.moveTo(kx - 88, ky + hy); c.lineTo(kx + 88, ky + hy); stroke(c, u, 8, '#3a2a1e'); } c.font = '900 44px "Inter", sans-serif'; c.fillStyle = '#efe6d0'; c.textAlign = 'center'; c.fillText('POUDRE', kx, ky - 90); }
    if (fused > 0 && fireK <= 0) { const fx = lerp(470, 640, fused), fy = lerp(1650, 1130, fused); c.beginPath(); c.moveTo(470, 1650); c.quadraticCurveTo(300, 1400, 640, 1130); stroke(c, u, 6, '#d9c9a8'); const q = 1 - fused, bx = (1 - q) ** 2 * 470 + 2 * (1 - q) * q * 300 + q * q * 640 + 0, by = (1 - q) ** 2 * 1650 + 2 * (1 - q) * q * 1400 + q * q * 1130;
      c.save(); c.translate(bx, by); for (let i = 0; i < 6; i++) { c.beginPath(); c.arc(Math.cos(i * 1.2 + t * 30) * 20, Math.sin(i * 1.7 + t * 30) * 20, 6, 0, 7); c.fillStyle = i % 2 ? PAL.mustard : '#fff'; c.fill(); } c.restore(); }
    if (fireK > 0) { const k = fireK; c.save(); c.globalAlpha = Math.max(0, 1 - k * 2.2); c.fillStyle = '#fff6c8'; c.fillRect(0, 0, W, H); c.restore(); smokePuffs(c, 760, 1100, t * 2.2, 8, 130 * Math.min(1, k * 3), 'rgba(110,104,120,0.9)'); burst(c, u, 800, 1090, 220, seg(k, 0, 0.35), PAL.mustard, 12); }
  };
  shot(b.on, b.they, 6, (c, t, lt) => {
    deckView(c, t, 0, seg(t, t27 + 0.25, b.they - 0.1)); const sh = seg(t, b.they - 0.5, b.they) * 6; c.save();
    if (t > t27 - 0.05) badge(c, '27 NOV 1838', 540, 470, '#7a2a2a'); c.restore();
  });
  sfx(b.on + 0.05, 'chain', 0.5); sfx(t27 + 0.3, 'tick', 0.3); sfx(t27 + 0.7, 'tick', 0.3); sfx(t27 + 1.1, 'tick', 0.3); sfx(b.they - 0.3, 'tick', 0.4);

  // 13 BOOM, WHIP PAN: the cannon fires, we whip across to the fortress taking hits from the whole line of ships
  const fortView = (c, t, tk) => {
    sky(c, 0, 0, W, 1100, '#9ad4ef', '#fbe3c0'); c.fillStyle = '#5fa8d8'; c.fillRect(0, 1100, W, 900); waves(c, t, 1150, 10, '#4d9cc6', 3, false);
    const hit = seg(t, tBomb + 0.5, tVera + 0.6);
    fortress(c, u, 620, 1230, 700, hit, t);
    for (let i = 0; i < 3; i++) warship(c, u, 130 + i * 40, 1500 + i * 150, 470 - i * 30, t, { ensign: false, seed: i });
    for (let i = 0; i < 4; i++) { const t0 = tBomb + 0.05 + i * 0.7, k = seg(t, t0, t0 + 0.55); if (k > 0 && k < 1) { const bx = lerp(330, 640 + (i % 2) * 120, k), by = lerp(1450, 1060, k) - Math.sin(k * 3.14) * 260; c.beginPath(); c.arc(bx, by, 22, 0, 7); fillStroke(c, u, '#2a2a30', 4); }
      if (k >= 1) { const kk = seg(t, t0 + 0.55, t0 + 1.2); dust(c, 640 + (i % 2) * 120, 1080, kk, i + 2, 8, 110); burst(c, u, 640 + (i % 2) * 120, 1080, 130, seg(t, t0 + 0.55, t0 + 0.9), PAL.mustard, 10); }
      smokePuffs(c, 330 - 40 * 0, 1450, t + i, 2, 45, 'rgba(255,255,255,0.6)'); }
    for (let i = 0; i < 3; i++) smokePuffs(c, 820 + i * 60, 880, t + i * 2, 4, 90, 'rgba(70,64,80,0.55)');
  };
  shot(b.they, b.gen, 8, (c, t, lt) => {
    const pk = ease.io(seg(t, b.they + 0.35, b.they + 0.75)), shk = shake(t, 10 * (1 - seg(t, b.they, b.they + 0.5)), 40);
    c.save(); c.translate(-W * pk, 0); if (pk < 1) deckView(c, t, seg(t, b.they, b.they + 0.7), 0); c.restore();
    c.save(); c.translate(W * (1 - pk), 0); if (pk > 0) fortView(c, t); c.restore();
    if (pk > 0 && pk < 1) { c.save(); c.globalAlpha = 0.6; speedLines(c, u, 0, 0, W, H, t * 6, 1); c.restore(); }
    if (t > tVera + 0.55) { const [sx, sy] = shake(t, 14 * (1 - seg(t, tVera + 0.55, tVera + 1.1)), 40); c.translate(sx, sy); }
  });
  sfx(b.they + 0.0, 'bang', 1.0); sfx(b.they + 0.25, 'whoosh', 0.7); sfx(tBomb + 0.6, 'bang', 0.7); sfx(tBomb + 1.3, 'bang', 0.7); sfx(tFort + 0.5, 'bang', 0.8); sfx(tVera + 0.5, 'thunder', 0.9);

  // 14-15 SANTA ANNA: sunset shore, a rearing horse, the sword at the ships; a cannonball takes his leg, the horse bolts, he drops behind a dune; the leg lands upright in the sand
  const tHit = tShat + 0.1, tLand = tLegS + 0.25;
  shot(b.gen, b.doc, 8, (c, t, lt) => {
    sunsetSky(c, 0, 1000); c.fillStyle = '#d98a6a'; c.fillRect(0, 1000, W, 200); waves(c, t, 1020, 6, '#c97a7a', 2, false);
    for (let i = 0; i < 4; i++) warship(c, u, 90 + i * 120, 1030 + i * 6, 170, t, { ensign: false, seed: i });
    smokePuffs(c, 300, 960, t, 6, 70, 'rgba(70,56,70,0.6)'); smokePuffs(c, 560, 980, t + 1, 5, 80, 'rgba(70,56,70,0.55)');
    dune(c, u, 0, W, 1150, 60, '#e9c98b', 3);
    const gone = t > tHit, bolt = seg(t, tHit, tHit + 0.7);
    const hx = 470 + bolt * 900, rear = gone ? 0.5 : 0.75 + Math.sin(t * 3) * 0.12;
    if (hx < 1700) { c.save(); c.translate(hx, 0); c.scale(-1, 1); c.translate(-hx, 0);
      horse(c, u, hx, 1620, 1.5, { ph: t * 2.2, rear, col: '#7a4a2e', rider: gone ? null : (cc, sx, sy) => { const hs = 560; P(cc, u, { ...SANTA, turn: 1, x: sx, y: sy + hs * 0.24, h: hs, expr: 'rage', pose: { legL: [0.8, 0.6], legR: [0.9, 0.7], lean: -0.05, armL: [-2.0, 0.05], armR: [0.4, 0.4] } });
        cc.save(); cc.translate(sx + 100, sy - hs * 0.26); cc.rotate(-1.15); cc.beginPath(); cc.rect(0, -8, 330, 16); fillStroke(cc, u, '#d7dce2', 5); cc.restore(); } });
      c.restore(); }
    if (t > b.gen + 0.2 && t < tHit + 0.3 && false) {}
    // the cannonball: whistles in from the sea, hits the rider's leg
    const bk = seg(t, tShot - 0.25, tHit); if (bk > 0 && bk < 1) { const bx = lerp(120, 720, bk * bk), by = lerp(1040, 1330, bk); c.beginPath(); c.arc(bx, by, 14 + 16 * bk, 0, 7); fillStroke(c, u, '#2a2a30', 5); c.beginPath(); c.moveTo(bx - 20, by - 6); c.lineTo(bx - 200 * bk, by - 40 * bk); stroke(c, u, 6, 'rgba(255,255,255,0.6)'); }
    if (t > tHit) { burst(c, u, 720, 1330, 200, seg(t, tHit, tHit + 0.4), '#fff6c8', 12); dust(c, 720, 1350, seg(t, tHit, tHit + 0.9), 3, 8, 120); }
    // the leg flies off and lands upright in the sand
    const fk = seg(t, tHit, tLand); if (fk > 0 && fk < 1) leg(c, u, lerp(720, 250, fk), lerp(1330, 1560, fk * fk) - Math.sin(fk * 3.14) * 700, 0.9, fk * 13);
    if (fk >= 1) { const w2 = Math.sin((t - tLand) * 14) * 0.12 * Math.max(0, 1 - (t - tLand) * 1.6); leg(c, u, 250, 1560, 0.9, w2); dust(c, 250, 1560, seg(t, tLand, tLand + 0.7), 6, 7, 90); }
    // the general falls off, drops behind the dune and shakes his fist (legs hidden by the dune)
    const fall = seg(t, tHit, tHit + 0.75), sit = seg(t, tHit + 0.75, tHit + 1.1);
    if (t > tHit && sit < 1) { const x = lerp(720, 560, fall), y = lerp(1180, 1500, fall * fall) - Math.sin(fall * 3.14) * 250; c.save(); c.translate(x, y); c.rotate(-fall * 5.5 + 0.2); oneLeg(c, u, { ...SANTA, turn: 1, x: 0, y: 330, h: 560, expr: 'gasp', pose: { armL: [-2.6, 0.3], armR: [2.4, 0.3] } }, false); c.restore(); }
    if (sit > 0) { const sh = Math.sin(t * 15) * 0.4; P(c, u, { ...SANTA, turn: 0.6, x: 560, y: 1780, h: 580, expr: 'rage', pose: { lean: -0.04, armL: [-2.3 + sh, 0.6], armR: [2.2 - sh, 0.5] } }); }
    dune(c, u, 0, W, 1610, 40, '#e0bf80', 7);
    if (t > tSanta + 0.15 && t < tHit - 0.2) badge(c, 'GENERAL SANTA ANNA', 540, 470, '#26357a');
  });
  sfx(b.gen + 0.2, 'horn', 0.5); sfx(tShot - 0.2, 'whoosh', 1.0); sfx(tHit, 'bang', 1.0); sfx(tHit + 0.05, 'boing', 0.7); sfx(tLand, 'thump', 0.7); sfx(tLand + 0.05, 'pop', 0.6);

  // 16 THE FIELD TENT: the surgeon saws (zzz), the orderly holds the general, the boot pops out over the screen into a bucket
  shot(b.doc, b.brit, 8, (c, t, lt) => {
    c.drawImage(TENT, 0, 0); const saw = Math.sin(t * 22), cutK = seg(t, tCut - 0.1, tOff);
    rrC(c, 80, 1250, 880, 90, '#8a5a34'); c.beginPath(); c.rect(120, 1340, 40, 340); fillStroke(c, u, '#6e4a2c'); c.beginPath(); c.rect(880, 1340, 40, 340); fillStroke(c, u, '#6e4a2c');
    tumble(c, { ...SANTA, hat: null, turn: 0.6, expr: t > tOff ? 'deadpan' : 'crying' }, 300, 1000, 640, -1.57 + 0.04 * Math.sin(t * 9) * (t > tOff ? 0 : 1), { armL: [1.5, 0.3], armR: [0.3, 0.6], legL: [0, 0], legR: [0, 0] });
    c.beginPath(); c.moveTo(310, 1250); c.lineTo(960, 1250); c.lineTo(960, 1330); c.lineTo(310, 1330); c.closePath(); fillStroke(c, u, '#fbf8f0');
    c.beginPath(); c.moveTo(430, 1250); c.quadraticCurveTo(540, 1130, 740, 1250); fillStroke(c, u, '#fbf8f0');
    P(c, u, { ...ORDERLY, flip: false, turn: 0.8, x: 160, y: 1250 + 0, h: 520, expr: 'disgusted', pose: { lean: 0.1, armL: [-1.7, 0.3], armR: [1.5, 0.3] } });
    P(c, u, { ...SURGEON, flip: true, turn: 1, x: 820, y: 1700, h: 800, expr: 'deadpan', pose: { lean: 0.1 + saw * 0.02 * cutK, armL: [-1.6 - saw * 0.2 * cutK, 0.4], armR: [0.5, 0.5] } });
    c.save(); c.translate(660 + saw * 24 * cutK, 1300); c.beginPath(); c.rect(-70, -14, 140, 28); fillStroke(c, u, '#c9d0d8', 4); for (let i = 0; i < 9; i++) { c.beginPath(); c.moveTo(-64 + i * 16, 14); c.lineTo(-56 + i * 16, 24); stroke(c, u, 3); } c.restore();
    if (cutK > 0 && t < tOff) for (let i = 0; i < 3; i++) { c.save(); c.font = '900 60px "Inter", sans-serif'; c.fillStyle = '#fff6df'; c.strokeStyle = INK; c.lineWidth = 8; c.strokeText('Z', 560 + i * 50, 1080 - i * 60 - cutK * 20); c.fillText('Z', 560 + i * 50, 1080 - i * 60 - cutK * 20); c.restore(); }
    const bk = seg(t, tOff, tOff + 0.7); if (bk > 0) { if (bk < 1) leg(c, u, lerp(620, 930, bk), lerp(1300, 1640, bk * bk) - Math.sin(bk * 3.14) * 560, 0.7, bk * 9); else { leg(c, u, 930, 1640, 0.7, 0.3); } }
    rrC(c, 880, 1640, 140, 150, '#6a7a88'); dust(c, 950, 1640, seg(t, tOff + 0.65, tOff + 1.2), 4, 5, 50);
  });
  sfx(tCut - 0.1, 'creak', 0.6); for (let i = 0; i < 6; i++) sfx(tCut + i * 0.1, 'rip', 0.25); sfx(tOff, 'pop', 0.8); sfx(tOff + 0.65, 'clonk', 0.9);

  // 17 BRITAIN BROKERS PEACE: the British officer stands between the admiral and a Mexican officer and pushes them together; a peace scroll, a ship in a bottle; the calendar flips
  shot(b.brit, b.and1, 5, (c, t, lt) => {
    c.drawImage(office('office', '#7a2030'), 0, 0); const shk = ease.io(seg(t, tPeace - 0.1, tPeace + 0.5)), cal = seg(t, tMonths - 0.1, tMonths + 0.5);
    rrC(c, 60, 1330, 960, 70, '#8a5a34'); rrC(c, 140, 1400, 60, 350, '#6e4a2c'); rrC(c, 880, 1400, 60, 350, '#6e4a2c');
    c.save(); c.translate(540, 1318); c.rotate(-0.04); c.beginPath(); c.rect(-150, -30, 300, 40); fillStroke(c, u, '#fbf3df'); c.beginPath(); c.arc(0, -10, 14, 0, 7); fillStroke(c, u, FRR, 3); c.restore(); bottleShip(c, u, 850, 1320, 1.0);
    const m = shk;
    P(c, u, { ...BRIT, flip: true, turn: 0.5, x: 540, y: 1700, h: 560, expr: m > 0.6 ? 'proud' : 'smug', pose: { lean: 0, armL: [-2.6 - Math.sin(t * 9) * 0.15 * m, 0.3], armR: [2.6, 0.3] } });
    P(c, u, { ...ADMIRAL, turn: 1, x: 230 + m * 110, y: 1800, h: 800, expr: m > 0.6 ? 'proud' : 'furious', pose: { lean: 0.08 * m, armL: [-1.5 + Math.sin(t * 14) * 0.12 * m, 0.02], armR: [0.3, 0.2] } });
    P(c, u, { ...OFF_B, flip: true, turn: 1, x: 850 - m * 110, y: 1800, h: 760, expr: m > 0.6 ? 'proud' : 'furious', pose: { lean: -0.08 * m, armL: [-1.5 + Math.sin(t * 14) * 0.12 * m, 0.02], armR: [0.3, 0.2] } });
    if (m > 0.8) burst(c, u, 540, 1240, 90, seg(m, 0.8, 1), PAL.mustard, 8);
    umbrella(c, u, 740, 1960, 1.4, 0.15);
    calendar(c, u, 860, 480, 1.0, 'MARCH 1839', 1);
  });
  sfx(tPeace - 0.1, 'thump', 0.5); sfx(tPeace + 0.3, 'clink', 0.7); sfx(tMonths - 0.1, 'rip', 0.4); sfx(tMonths + 0.3, 'ding', 0.6);

  // 18 "AND SANTA ANNA?": he hops towards us on his crutch, eyebrow up
  shot(b.and1, b.war, 5, (c, t, lt) => {
    c.drawImage(TENT, 0, 0); const k = ease.out(seg(t, b.and1, b.and1 + 0.9)), hop = Math.abs(Math.sin(t * 7)) * 30 * (1 - k * 0.6), q = seg(t, T('santa', 47) + 0.3, T('santa', 47) + 0.6);
    oneLeg(c, u, { ...SANTA, turn: 0.5, x: lerp(900, 540, k), y: 1900 - hop, drop: 0, h: lerp(900, 1300, k), expr: 'smug', pose: { lean: 0.03, armL: [-0.5, 0.2], armR: [0.4, 0.3] } });
    if (q > 0) { c.save(); c.translate(780, 560); c.scale(ease.back(q), ease.back(q)); c.beginPath(); c.arc(0, 0, 120, 0, 7); fillStroke(c, u, '#fffaf0'); c.font = '900 190px "Inter", sans-serif'; c.fillStyle = INK; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText('?', 0, 12); c.restore(); }
  });
  sfx(b.and1 + 0.1, 'thump', 0.4); sfx(b.and1 + 0.5, 'thump', 0.4); sfx(b.and1 + 0.9, 'ding', 0.4);

  // 19 BACK TO POWER: a mustard sunburst, the palace steps, the crowd in dark silhouette in the foreground throwing hats; he tips his own
  shot(b.war, b.then, 7, (c, t, lt) => {
    sky(c, 0, 0, W, 1920, '#f6cf7a', '#ef8a5a'); c.save(); c.translate(540, 800); for (let i = 0; i < 14; i++) { c.rotate(0.45); c.beginPath(); c.moveTo(0, 0); c.lineTo(-90, -1500); c.lineTo(90, -1500); c.closePath(); c.fillStyle = i % 2 ? 'rgba(242,179,61,0.7)' : 'rgba(255,240,170,0.5)'; c.fill(); } c.restore();
    rrC(c, 110, 480, 860, 500, '#f2d9b8'); for (let i = 0; i < 5; i++) { rrC(c, 150 + i * 160, 540, 70, 440, '#fbf3df'); } c.beginPath(); c.moveTo(80, 480); c.lineTo(540, 330); c.lineTo(1000, 480); c.closePath(); fillStroke(c, u, '#d9a07a'); for (let k = 0; k < 3; k++) { c.fillStyle = ['#2f6b4a', '#fbf8f0', '#c8323a'][k]; c.fillRect(540 + k * 47, 180, 48, 90); } c.beginPath(); c.moveTo(540, 170); c.lineTo(540, 360); stroke(c, u, 8); c.beginPath(); c.rect(540, 180, 141, 90); stroke(c, u, 5);
    for (let i = 0; i < 9; i++) { c.beginPath(); c.rect(0 + i * 0, 980 + i * 70, 1080, 70); fillStroke(c, u, i % 2 ? '#d9cdb3' : '#c9bda4', 4); }
    const climb = ease.io(seg(t, b.war, then_(b))), sx = lerp(300, 640, climb), sy = lerp(1500, 1130, climb), tip = seg(t, then_(b) - 0.6, then_(b) - 0.2);
    oneLeg(c, u, { ...SANTA, turn: 1, x: sx, y: sy, h: 640, expr: 'proud', pose: { lean: 0.05 + Math.sin(t * 8) * 0.03, armL: [-2.4 * tip, 0.2], armR: [0.4, 0.3] } });
    for (let i = 0; i < 6; i++) { const k = seg(t, b.war + 0.2 + i * 0.25, b.war + 1.5 + i * 0.25); if (k > 0 && k < 1) lostHat(c, ['tophat', 'straw', 'shako', 'kepi', 'bicorne', 'straw'][i], 140 + i * 160 + Math.sin(k * 6) * 40, 1700 - 1000 * Math.sin(k * 3.14), k * 8 + i, 60); }
    for (let i = 0; i < 6; i++) { const cx = 90 + i * 190, tossing = Math.sin(t * 6 + i) > 0.2; P(c, u, { ...CROWD(i), x: cx, y: 2060, h: 760 + (i % 2) * 80, pose: { armL: [tossing ? 2.9 : 0.6, 0.2], armR: [tossing ? -2.9 : 0.6, 0.2], lean: Math.sin(t * 5 + i) * 0.04 } }); }
  });
  sfx(b.war + 0.1, 'harp', 0.5); sfx(b.war + 0.4, 'cheer', 0.8); sfx(then_(b) - 0.5, 'pop', 0.5);

  // 20 THE LEG IS DUG UP: gravediggers in profile haul the boot out of the ground like a carrot
  shot(b.then, b.and2, 8, (c, t, lt) => {
    sky(c, 0, 0, W, 1250, '#6a4a7a', '#ef9a6a'); c.fillStyle = '#8a7a58'; c.fillRect(0, 1250, W, 700); c.beginPath(); c.moveTo(0, 1250); c.lineTo(W, 1250); stroke(c, u, 6);
    const tug = seg(t, b.then + 0.5, tUp), pop_ = seg(t, tUp - 0.05, tUp + 0.3), ex = Math.sin((t - b.then) * 14) * 0.5 + 0.5;
    c.beginPath(); c.ellipse(540, 1480, 230, 50, 0, 0, 7); fillStroke(c, u, '#4a3a2a'); rrC(c, 880, 1000, 90, 260, '#c9c3bb'); c.beginPath(); c.arc(925, 1000, 45, Math.PI, 0); fillStroke(c, u, '#c9c3bb');
    const rise = ease.out(tug) * 160 + (pop_ > 0 ? ease.out(pop_) * 200 : 0), jump = pop_ > 0 ? Math.sin(pop_ * 3.14) * 80 : 0;
    c.save(); c.beginPath(); c.rect(0, 0, W, 1480); c.clip(); leg(c, u, 540, 1560 - rise - jump + (pop_ > 0 ? 0 : 0), 1.0, pop_ > 0 ? Math.sin(t * 20) * 0.2 : 0); c.restore();
    const lean = tug * 0.25 * (1 + 0.3 * ex);
    P(c, u, { ...DIGGER(0), turn: 1, x: 250 - pop_ * 60, y: 1700, h: 720, expr: pop_ > 0 ? 'gasp' : 'furious', pose: { lean: -lean + pop_ * 0.2, armL: [-1.3, 0.4], armR: [1.2, 0.4], legL: [0.3, 0], legR: [-0.3, 0] } });
    P(c, u, { ...DIGGER(1), flip: true, turn: 1, x: 830 + pop_ * 60, y: 1700, h: 760, expr: pop_ > 0 ? 'gasp' : 'furious', pose: { lean: lean - pop_ * 0.2, armL: [-1.3, 0.4], armR: [1.2, 0.4], legL: [0.3, 0], legR: [-0.3, 0] } });
    spade(c, u, 450, 1610, 1.0, -0.4); if (pop_ > 0) { dust(c, 540, 1500, seg(t, tUp, tUp + 0.9), 5, 9, 130); burst(c, u, 540, 1350, 200, seg(t, tUp, tUp + 0.4), '#8a6a3a', 10); }
  });
  sfx(b.then + 0.3, 'clink', 0.6); sfx(b.then + 0.6, 'clink', 0.5); sfx(tDug, 'clonk', 0.6); sfx(tUp, 'pop', 0.9);

  // 21 THE FUNERAL: whip pan into the ranks; a tiny coffin on a gun carriage rolls past between the soldiers; the general salutes
  shot(b.and2, b.aleg, 8, (c, t, lt) => {
    c.drawImage(STREET, 0, 0); const k = seg(t, b.and2, b.aleg), cx = lerp(1250, 180, ease.io(k));
    const wk = walk(t * 1.6, 1); P(c, u, { ...PRIEST, turn: 1, x: cx + 440, y: 1480 - wk.bob, h: 480, expr: 'calm', pose: { ...wk, armL: [-1.2, 0.5], armR: [0.5, 0.3] } }); candle(c, u, cx + 440 + 90, 1290 - wk.bob, 1.1, t);
    coffin(c, u, cx, 1500, 0.9);
    for (let i = 0; i < 3; i++) { const w2 = walk(t * 1.6 + i * 0.5, 1); P(c, u, { ...SOLDIER(i), turn: 1, flip: true, x: cx - 330 - i * 190, y: 1490 - w2.bob, h: 470, expr: 'deadpan', pose: w2 }); }
    oneLeg(c, u, { ...SANTA, flip: true, turn: 0.8, x: 860, y: 1560, h: 520, expr: 'proud', pose: { armL: [-2.5, 2.2], armR: [0.4, 0.3] } });
    for (const [sx, fl] of [[110, 0], [1000, 1]]) P(c, u, { ...SOLDIER(sx), back: true, x: sx, y: 2100, h: 1250, pose: { armL: [0.2, 0.1], armR: [0.2, 0.1] } });
    if (k < 0.2) { c.save(); c.globalAlpha = 0.5 * (1 - k * 5); speedLines(c, u, 0, 0, W, H, t * 6, -1); c.restore(); }
  });
  sfx(b.and2 - 0.05, 'whoosh', 0.6); for (let i = 0; i < 5; i++) sfx(b.and2 + 0.2 + i * 0.5, 'drum', 0.3);

  // 22 "A LEG.": a beat: the boot on a velvet cushion with a medal
  shot(b.aleg, b.with, 8, (c, t, lt) => {
    c.fillStyle = '#7a1f2a'; c.fillRect(0, 0, W, H); const g = c.createRadialGradient(540, 900, 50, 540, 900, 1100); g.addColorStop(0, 'rgba(255,230,160,0.6)'); g.addColorStop(1, 'rgba(0,0,0,0)'); c.fillStyle = g; c.fillRect(0, 0, W, H);
    rrC(c, 100, 1200, 880, 240, '#2c3d6b'); for (let i = 0; i < 4; i++) { c.beginPath(); c.arc(130 + i * 270, 1200, 22, 0, 7); fillStroke(c, u, '#e2b84a', 4); }
    const pk = ease.back(seg(t, b.aleg, b.aleg + 0.25)); c.save(); c.translate(540, 1230); c.scale(1.8 * pk, 1.8 * pk); leg(c, u, 0, 0, 1.2, 0); c.restore();
    c.save(); c.translate(430, 880); c.beginPath(); c.arc(0, 0, 36, 0, 7); fillStroke(c, u, '#e2b84a', 5); c.beginPath(); c.moveTo(-24, 30); c.lineTo(-40, 100); c.lineTo(-10, 86); c.lineTo(10, 100); c.lineTo(24, 30); fillStroke(c, u, FRR, 4); c.restore();
  });
  sfx(b.aleg, 'ding', 0.6); sfx(b.aleg + 0.2, 'harp', 0.5);

  // 23 "WITH A PARADE": confetti, a band, the coffin, the general saluting at the end
  shot(b.with, b.so3, 9, (c, t, lt) => {
    c.drawImage(STREET, 0, 0); const mv = (t - b.with) * 160;
    for (let i = 0; i < 4; i++) { const x = ((i * 330 - mv * 2) % 1500 + 1500) % 1500 - 200, w2 = walk(t * 2.2 + i * 0.3, 1); P(c, u, { ...SOLDIER(i), turn: 1, x, y: 1560 - w2.bob, h: 620, expr: 'proud', pose: { ...w2, armL: [-1.4, 0.5], armR: [1.3, 0.5] } }); if (i % 2) drum(c, u, x + 70, 1330 - w2.bob, 0.8); }
    coffin(c, u, 640, 1640, 1.0);
    oneLeg(c, u, { ...SANTA, flip: true, turn: 0.8, x: 900, y: 1700, h: 620, expr: 'proud', pose: { armL: [-2.5, 2.2], armR: [0.4, 0.3] } });
    const r = rng(14); for (let i = 0; i < 70; i++) { const x0 = r() * W, sp = 120 + r() * 200, ph = r() * 6, y = ((r() * 2000 + t * sp) % 2000) - 40; c.save(); c.translate(x0 + Math.sin(t * 3 + ph) * 30, y); c.rotate(t * 4 + ph); c.fillStyle = [FRR, PAL.mustard, PAL.teal, '#fff', '#2f6b4a'][i % 5]; c.fillRect(-9, -5, 18, 10); c.restore(); }
    for (const [sx, fl] of [[60, 0], [1030, 1]]) P(c, u, { ...CROWD(sx), x: sx, y: 2060, h: 1100, pose: { armL: [2.8, 0.2], armR: [-2.8, 0.2] } });
  });
  sfx(b.with, 'cheer', 0.7); for (let i = 0; i < 5; i++) sfx(b.with + 0.1 + i * 0.4, 'drum', 0.35); sfx(tPar + 0.3, 'horn', 0.4);

  // 24 THE ECHO OF FRAME 0: the fleet again, the tray still aloft; one eclair slides off and plops into the sea (it loops to frame 0)
  const tPlop = T('pastries', 60) + 0.1;
  shot(b.so3, END, 1, (c, t, lt) => { fleet(c, t, seg(t, b.so3, END), tPlop); });
  sfx(b.so3, 'horn', 0.5); sfx(tFleetE, 'whoosh', 0.4); sfx(tPlop + 0.45, 'splash', 0.9); sfx(tPlop + 0.5, 'pop', 0.4);
}

const then_ = b => b.then;
function stars_(c, x, y, t) { for (let i = 0; i < 4; i++) { const a = t * 6 + i * 1.57; c.save(); c.translate(x + Math.cos(a) * 80, y + Math.sin(a) * 30); c.beginPath(); for (let k = 0; k < 10; k++) { const rr_ = k % 2 ? 7 : 18, bb = k * Math.PI / 5; c.lineTo(Math.cos(bb) * rr_, Math.sin(bb) * rr_); } c.closePath(); fillStroke(c, u, PAL.mustard, LINE.inner); c.restore(); } }
function rrC(c, x, y, w, h, col) { c.beginPath(); c.roundRect(x, y, w, h, 12); fillStroke(c, u, col); }

export const overlayAt = () => 11.1;   // the empty shop after the looting: top strip only, before the LEGEND stamp, no badge, no number
export function duration() { if (!END) buildShots(); return END; }
export const events = () => { duration(); return { sfx: SFX, music: [[0, 'playful']] }; };
export function draw(c, t) {
  duration();
  const s = SHOTS.find(x => t >= x.a && t < x.b) || SHOTS[SHOTS.length - 1], lt = t - s.a;
  c.save(); c.fillStyle = PAL.paper; c.fillRect(0, 0, W, H);
  const z = 1 + 0.04 * (1 - ease.out(clamp(lt / 0.4))); c.translate(540, 960); c.scale(z, z); c.translate(-540, -960);
  s.f(c, t, lt); c.restore();
  vignette(c, 0.3);
  const cp = CAPS.find(x => t >= x.s && t < x.e);
  if (cp) { const key = cp.words.map((w, i) => KEY.test(w.replace(/,/g, '')) ? i : -1).filter(i => i >= 0); caption(c, u, 540, 1640, cp.words.join(' '), key, 0.85 + 0.15 * ease.back(clamp((t - cp.s) / 0.18))); }
  const prev = SHOTS[Math.max(0, SHOTS.indexOf(s) - 1)].meter; mayhemMeter(c, u, 190, 175, lt < 0.4 ? prev : s.meter);
  if (lt < 0.05 && s.a > 0) wash(c, '#fff6df', 0.25);
  c.drawImage(GRAIN, 0, 0);
}
