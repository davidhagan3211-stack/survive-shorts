// The Defenestration of Prague (1618): private demo, episode 3 of the history pivot, the first made to the direction rules
// in STYLE_GUIDE.md section 9 (turned poses, interaction, full-body acting, inside-the-world views, story jokes, few labels,
// motivated transitions). Facts: FACTS_prague_window.md.
import { INK, PAL, LINE, stroke, fillStroke, rng, caption, mayhemMeter } from '../engine/style.js';
import { person } from '../engine/character.js';
import { projector, pathOf, sea, land, coast, pin, stamp } from '../engine/map.js';
import { clamp, lerp, ease, seg, pop, walk, run, shake, burst, wash, vignette, stampText, dust, speedLines } from '../engine/kit.js';
import { cached, motes } from '../engine/sets.js';
import { office } from '../engine/pnw.js';
import { windowFrame, councilRoom, regentsTable, castleWall, skyline, dungHeap, angel, scroll, coatOfArms, flame } from '../engine/prague.js';

const W = 1080, H = 1920, u = 1;
let WORDS = [], CAPS = [], GRAIN, EU = [], ROOM, WALL, CITY, END = 0;
const SHOTS = [], SFX = [];
const KEY = /^(1618|window|thirty-year|furious|catholic|royal|promise|trial|guilty|first|second|secretary|twenty|survived|miracle|dung|slope|rolled|rebelled|war|noble|hohenfall|high|fall)$/i;
const norm = w => w.toLowerCase().replace(/[^a-z0-9-]/g, '');
export const T = (w, after = 0) => { const x = WORDS.find(k => k.s >= after - 1e-3 && norm(k.w) === w); if (!x) throw new Error('no word ' + w + ' after ' + after); return x.s; };

export function setup(data) {
  WORDS = data.words; const topo = window.topojson, w = data.world;
  EU = topo.feature(w, w.objects.countries).features;
  GRAIN = cached('grain', W, H, g => { const img = g.createImageData(W, H), r = rng(11); for (let i = 0; i < img.data.length; i += 4) { const v = r() * 255; img.data[i] = img.data[i + 1] = img.data[i + 2] = v; img.data[i + 3] = 12; } g.putImageData(img, 0, 0); });
  ROOM = councilRoom(); WALL = castleWall(); CITY = skyline();
  let cur = []; const flush = () => { if (cur.length) CAPS.push({ s: cur[0].s, words: cur.map(x => x.w.replace(/[^\w,'-]/g, '').toUpperCase()) }); cur = []; };
  WORDS.forEach(x => { cur.push(x); if (x.end || x.comma || cur.length === 3 || (cur.length === 2 && x.w.length > 8)) flush(); }); flush();
  CAPS.forEach((cp, i) => cp.e = i + 1 < CAPS.length ? Math.min(CAPS[i + 1].s, cp.s + 2.2) : cp.s + 1.2);
}

// ------------------------------------------------------------------ cast: three silhouettes the viewer can tell apart while falling
const MARTINIC = { costume: 'doublet', hat: 'plumed', skin: 0, bw: 0.82, hy: 1.12, beard: '#4a3e3a', moustache: '#4a3e3a' };          // tall, stiff, pompous
const SLAVATA = { costume: 'doublet', hairStyle: 'bald', skin: 1, bw: 1.25, belly: 1.15, moustache: '#5b3a29', sideburns: '#5b3a29' }; // round, panicky
const FABRICIUS = { costume: 'clerk17', hat: 'coif', skin: 0, bw: 0.9, hr: 1.08 };                                                      // small clerk, papers
const THURN = { costume: 'noble17', hat: 'plumed', skin: 1, bw: 1.08, beard: '#7a3a22', moustache: '#7a3a22' };                       // fiery leader
const NOBLE = k => ({ costume: 'noble17', hat: k % 3 ? 'plumed' : null, hairStyle: k % 3 ? null : 'wild', hairColor: ['#5b3a29', '#2c2230', '#a0612f'][k % 3], skin: (k + 2) % 5,
  moustache: k % 2 ? '#3a2a1e' : null, tint: { torso: ['#2c4a6b', '#4a5a2a', '#6b2a4a', '#7a2a2a'][k % 4], sleeve: ['#2c4a6b', '#4a5a2a', '#6b2a4a', '#7a2a2a'][k % 4] } });
const EMPEROR = { costume: 'emperor', hat: 'crown', skin: 0, beard: '#8a6a4a', moustache: '#8a6a4a', bw: 1.1, belly: 0.9 };
const FALLERS = [MARTINIC, SLAVATA, FABRICIUS];

const badge = (c, text, x, y, col = PAL.teal) => { c.save(); c.font = '900 34px "Inter", sans-serif'; const w = c.measureText(text).width + 40; c.beginPath(); c.roundRect(x - w / 2, y - 30, w, 60, 30); fillStroke(c, u, col, 5); c.fillStyle = '#fff6df'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(text, x, y + 2); c.restore(); };
const tag = (c, text, sub, k, y) => { if (k > 0) { c.save(); c.globalAlpha = clamp(k * 3); stamp(c, u, 540, y, text, sub); c.restore(); } };
const sfx = (t, k, g = 1) => SFX.push([+t.toFixed(3), k, g]);
const shot = (a, b, meter, f) => SHOTS.push({ a, b, meter, f });
// a person rotated about their middle (tumbling, rolling, lying down)
function tumble(c, p, x, y, h, rot, pose = {}) { c.save(); c.translate(x, y); c.rotate(rot); person(c, u, { ...p, x: 0, y: h * 0.5, h, pose: { ...pose } }); c.restore(); }
const flail = (t, k = 1, s = 0) => ({ armL: [2.2 + Math.sin(t * 17 + s) * 0.7 * k, 0.5 + Math.sin(t * 13 + s) * 0.4], armR: [2.0 + Math.cos(t * 15 + s) * 0.7 * k, 0.6], legL: [0.5 + Math.sin(t * 16 + s) * 0.5 * k, 0.3], legR: [-0.4 + Math.cos(t * 14 + s) * 0.5 * k, 0.4] });
function papers(c, t, x, y, n, spread, seed = 3) { const r = rng(seed); for (let i = 0; i < n; i++) { const a = r() * 6.28, d = spread * (0.3 + r() * 0.7), px = x + Math.cos(a) * d + Math.sin(t * 2 + i) * 30, py = y + Math.sin(a) * d * 0.6 + ((t * 120 + i * 40) % 300) - 150;
  c.save(); c.translate(px, py); c.rotate(Math.sin(t * 3 + i) * 0.8); c.beginPath(); c.rect(-30, -22, 60, 44); fillStroke(c, u, '#f6f1e6', LINE.inner); c.restore(); } }
function plaster(c, x, y, s) { c.save(); c.translate(x, y); for (const a of [0.6, -0.6]) { c.save(); c.rotate(a); c.beginPath(); c.roundRect(-s, -s * 0.28, s * 2, s * 0.56, s * 0.2); fillStroke(c, u, '#f3dcc0', LINE.inner); c.restore(); } c.restore(); }
function stars(c, x, y, t, r = 70) { for (let i = 0; i < 4; i++) { const a = t * 5 + i * 1.57; c.save(); c.translate(x + Math.cos(a) * r, y + Math.sin(a) * r * 0.35); c.beginPath(); for (let k = 0; k < 10; k++) { const rr = k % 2 ? 9 : 22, b = k * Math.PI / 5; c.lineTo(Math.cos(b) * rr, Math.sin(b) * rr); } c.closePath(); fillStroke(c, u, PAL.mustard, LINE.inner); c.restore(); } }

// ------------------------------------------------------------------ the hook (also the loop): mid-fall, the camera falls with them
function fall(c, t, lt, total) {
  const k = clamp(lt / total), camY = lerp(260, 1460, ease.io(k));           // camera slides down the wall with the men
  c.save(); c.translate(0, -camY); c.drawImage(WALL, 0, 0);
  windowFrame(c, u, 540, 560, 260, 360, 1, t);
  for (let i = 0; i < 4; i++) { const nx = 470 + i * 45, lean = Math.sin(t * 5 + i) * 0.1; person(c, u, { ...NOBLE(i), x: nx, y: 900, h: 300, expr: i % 2 ? 'laughing' : 'furious', pose: { lean, armL: [2.4, 0.3], armR: [2.6, 0.2] } }); }
  c.beginPath(); c.rect(400, 870, 280, 40); fillStroke(c, u, '#c9bda4');      // sill in front of the nobles
  c.restore();
  // the three men fall WITH the camera, so they stay near the frame while the wall streaks past
  const order = [[MARTINIC, 330, 760, 0.0], [SLAVATA, 700, 980, 0.9], [FABRICIUS, 470, 1250, 1.9]];
  for (const [p, x, y, s] of order) { const rot = t * (1.4 + s * 0.3) + s, bob = Math.sin(t * 3 + s) * 30;
    tumble(c, { ...p, expr: 'gasp', gaze: [0, 0.6] }, x + Math.sin(t * 1.5 + s) * 40, y + bob, 520, rot, flail(t, 1, s)); }
  papers(c, t, 760, 600, 7, 260, 5); speedLines(c, u, 0, 0, W, H, t * 4, 1);
}

function buildShots() {
  const tPrague = T('prague'), tProt = T('protestant'), tThey = T('they', 13.5), tSo = T('so'), tVerd = T('verdict'), tGuilty = T('guilty'), tPun = T('punishment'), tWin = T('window', 23);
  const tOut = T('out', 25), tThen1 = T('then', 26), tThen2 = T('then', 27.5), tIt = T('it', 29), tAnd = T('and', 31.5), tSurv = T('survived'), tCath = T('catholics'), tProts = T('protestants'), tDung = T('dung');
  const tOne = T('one', 40), tRolled = T('rolled'), tEither = T('either'), tRebel = T('rebelled'), tWar = T('war', 48), tAndSec = T('and', 49), tNoble = T('noble'), tTitle = T('title'), tVon = T('von'), tOf = T('of', 55), tBec = T('because');
  END = WORDS[WORDS.length - 1].e + 1.0;

  // 1 HOOK: mid-air from frame 0. Three men tumbling past a castle wall, nobles cheering from the window above.
  shot(0, T('and'), 1, (c, t, lt) => fall(c, t, lt, T('and')));
  sfx(0.02, 'whoosh', 1.0); sfx(0.6, 'whoosh', 0.6); sfx(1.6, 'boing', 0.3);

  // 2 IMPACT -> THE WAR, from far away: Prague from across the river; three little puffs at the castle, then a brawl cloud
  //   balloons over the whole city ("thirty-year war"). At "Prague" the film rewinds (the cloud sucks back in) and we push
  //   in to the castle: the same picture becomes the establishing shot.
  shot(T('and'), tProt, 2, (c, t, lt) => {
    const rew = seg(t, tPrague - 0.2, tPrague + 0.6), push = ease.io(seg(t, tPrague + 0.4, tProt));
    const z = lerp(1, 2.3, push); c.save(); c.translate(540, 960); c.scale(z, z); c.translate(-lerp(800, 640, push), -lerp(960, 640, push));
    c.drawImage(CITY, 0, 0); c.restore();
    const k = seg(t, T('and') + 0.05, T('war', 5) + 0.5) * (1 - rew);
    for (let i = 0; i < 3; i++) dust(c, 380 + i * 30, 700, clamp(seg(t, T('and') + i * 0.12, T('and') + 0.9 + i * 0.12) * (1 - push)), i + 2, 6, 40);
    if (k > 0) { const cr = 80 + 520 * ease.out(k), cx = 560, cy = 760 - 120 * k; const r = rng(3);    // the brawl cloud with pikes, swords and boots poking out
      for (let i = 0; i < 16; i++) { const a = i / 16 * 6.28 + Math.sin(t * 7 + i) * 0.1, rr = cr * (0.75 + 0.25 * Math.sin(t * 11 + i * 3)); c.beginPath(); c.arc(cx + Math.cos(a) * rr * 0.75, cy + Math.sin(a) * rr * 0.55, cr * 0.38, 0, 7); fillStroke(c, u, '#efe6d6'); }
      c.beginPath(); c.ellipse(cx, cy, cr * 0.8, cr * 0.6, 0, 0, 7); c.fillStyle = '#efe6d6'; c.fill();
      for (let i = 0; i < 7; i++) { const a = r() * 6.28 + t * 0.6, L = cr * (0.7 + r() * 0.3); c.save(); c.translate(cx + Math.cos(a) * L * 0.8, cy + Math.sin(a) * L * 0.6); c.rotate(a + 1.57);
        if (i % 3 === 0) { c.beginPath(); c.rect(-5, 0, 10, 160); fillStroke(c, u, '#8a6a46', LINE.inner); c.beginPath(); c.moveTo(-18, 0); c.lineTo(0, -46); c.lineTo(18, 0); c.closePath(); fillStroke(c, u, '#c7ccd3', LINE.inner); }
        else if (i % 3 === 1) { c.beginPath(); c.rect(-6, -10, 12, 150); fillStroke(c, u, '#d7dce2', LINE.inner); c.beginPath(); c.rect(-26, 120, 52, 12); fillStroke(c, u, '#c9a24a', LINE.inner); }
        else { c.beginPath(); c.roundRect(-30, -10, 60, 34, 12); fillStroke(c, u, '#3a2a1e', LINE.inner); } c.restore(); }
      for (let i = 0; i < 5; i++) burst(c, u, cx + Math.cos(i * 2.4 + t * 3) * cr * 0.5, cy + Math.sin(i * 1.7 + t * 4) * cr * 0.35, 40, ((t * 2 + i * 0.2) % 1), PAL.mustard, 8);
      if (rew > 0 && rew < 1) { c.save(); c.globalAlpha = 0.85; c.font = '900 120px "Inter", sans-serif'; c.fillStyle = '#fff6df'; c.strokeStyle = INK; c.lineWidth = 14; c.textAlign = 'center'; c.strokeText('◀◀', 540, 300); c.fillText('◀◀', 540, 300); c.restore(); } }
    if (t > T('war', 5) - 0.1 && rew < 0.5) stampText(c, u, 540, 1260, '1618–1648', seg(t, T('war', 5), T('war', 5) + 0.5), PAL.coral, -0.08);
    tag(c, 'PRAGUE CASTLE', '23 MAY 1618', seg(t, tPrague + 0.6, tPrague + 0.9), 1250);
  });
  sfx(T('and') + 0.02, 'thump', 1.0); sfx(T('and') + 0.14, 'thump', 0.8); sfx(T('and') + 0.26, 'thump', 0.7); sfx(T('thirty-year') - 0.1, 'cheer', 0.5); sfx(T('war', 5), 'stamp', 0.8);
  sfx(tPrague - 0.2, 'rewind', 0.8);

  // 3 STORM IN: we sit behind the regents' table, low, the two regents' backs in the foreground. The far doors burst;
  //   the nobles charge in, in profile, led by Thurn, steam rising.
  shot(tProt, tThey, 3, (c, t, lt) => {
    const cam = lerp(60, 160, ease.io(seg(t, tProt, tThey))); c.drawImage(ROOM, -cam, 0);
    const dk = ease.out(seg(t, tProt + 0.2, tProt + 0.6));                    // the double doors fly open
    c.save(); c.translate(320 - cam, 640); c.beginPath(); c.rect(-10, -10, 340, 600); fillStroke(c, u, '#3a2a1e');
    for (const sd of [-1, 1]) { c.save(); c.translate(160 + sd * 160, 0); c.scale(-sd * Math.cos(dk * 1.35), 1); c.beginPath(); c.rect(0, 0, 160, 580); fillStroke(c, u, '#7a5534'); c.beginPath(); c.rect(20, 30, 120, 220); stroke(c, u, LINE.inner); c.beginPath(); c.rect(20, 300, 120, 240); stroke(c, u, LINE.inner); c.restore(); }
    c.restore(); if (dk > 0 && dk < 1) { const [sx, sy] = shake(t, 10 * (1 - dk), 40); c.translate(sx, sy); }
    for (let i = 4; i >= 0; i--) { const ent = seg(t, tProt + 0.35 + i * 0.22, tProt + 1.6 + i * 0.22), x = lerp(480 - cam, 520 + i * 110 - cam * 0.5, ease.out(ent)); if (ent <= 0) continue;
      const w = run(t * 2 + i * 0.3, 1 - ent * 0.6), p = i === 0 ? THURN : NOBLE(i);
      person(c, u, { ...p, turn: 0.85, x: x + 140, y: 1240 - w.bob, h: i === 0 ? 560 : 500, expr: t > T('furious') - 0.1 ? 'rage' : 'furious', pose: { ...w, lean: 0.15, armL: [-2.6 + Math.sin(t * 8 + i) * 0.3, 0.2], armR: [1.2, 0.4] } });
      c.save(); c.translate(x + 140 - 40, 1240 - (i === 0 ? 560 : 500) * 0.55); c.rotate(-0.4 + Math.sin(t * 8 + i) * 0.3); c.beginPath(); c.rect(-5, -170, 10, 150); fillStroke(c, u, '#d7dce2', LINE.inner); c.beginPath(); c.rect(-24, -24, 48, 10); fillStroke(c, u, '#c9a24a', LINE.inner); c.restore(); }
    // foreground: the regents seen from behind, turning their heads in alarm; the table edge
    regentsTable(c, u, 540, 1420, 1240);
    const look = ease.out(seg(t, tProt + 0.3, tProt + 0.7));
    person(c, u, { ...MARTINIC, back: look < 0.5, turn: look >= 0.5 ? 0.55 : 0, flip: true, expr: 'gasp', x: 260, y: 1960, h: 900, pose: { lean: -0.08 * look } });
    person(c, u, { ...SLAVATA, back: look < 0.5, turn: look >= 0.5 ? 0.5 : 0, flip: true, expr: 'shocked', x: 820, y: 1980, h: 880, pose: { armL: [1.8 * look, 0.6], armR: [1.4 * look, 0.8] } });
    if (t > T('furious') - 0.1) badge(c, 'COUNT THURN · PROTESTANT LEADER', 540, 470, '#7a2a2a');
  });
  sfx(tProt + 0.2, 'bang', 0.7); sfx(tProt + 0.5, 'cheer', 0.6); sfx(T('furious'), 'drum', 0.6);

  // 4 THE ACCUSATION: over Thurn's shoulder. He jabs a finger; the Letter of Majesty unrolls from his other hand
  //   (the story's key object); the regents shrink behind the table, the secretary peeks from behind them.
  shot(tThey, tSo, 4, (c, t, lt) => {
    c.drawImage(ROOM, -420, -120, 1600 * 1.08, 1920 * 1.08);
    const shrink = ease.out(seg(t, T('catholic') - 0.2, T('faith')));
    person(c, u, { ...FABRICIUS, expr: 'sheepish', x: 740, y: 1290 + Math.sin(t * 3) * 10, h: 420, gaze: [0.6, 0], pose: { armL: [0.8, 1.6], armR: [0.6, 1.8] } });
    person(c, u, { ...MARTINIC, turn: 0.45, expr: shrink > 0.5 ? 'sheepish' : 'smug', x: 560, y: 1330 + shrink * 40, h: 560 - shrink * 40, gaze: [-0.6, 0], pose: { lean: 0.1 * shrink, armL: [0.5, 1.5], armR: [0.3, 1.2] } });
    person(c, u, { ...SLAVATA, turn: 0.45, expr: shrink > 0.3 ? 'shocked' : 'smug', x: 900, y: 1330 + shrink * 50, h: 540 - shrink * 50, gaze: [-0.6, 0], pose: { armL: [1.6 * shrink, 1.2], armR: [1.2 * shrink, 1.4] } });
    regentsTable(c, u, 700, 1180, 900);
    const jab = Math.max(0, Math.sin((t - tThey) * 9)) * seg(t, T('accused') - 0.1, T('accused') + 0.2) * (1 - seg(t, T('royal') - 0.3, T('royal')));
    person(c, u, { ...THURN, back: true, x: 110, y: 2100, h: 1300, pose: { lean: -0.06 + jab * 0.05, armL: [-1.7 - jab * 0.2, -0.1], armR: [1.4, 0.4] } });
    const op = ease.out(seg(t, T('royal') - 0.1, T('promise') + 0.4)); if (op > 0) scroll(c, u, 470, 900 - op * 120, 360, op, 'LETTER OF\nMAJESTY 1609', -0.08);
    if (t > T('catholic') - 0.1 && t < T('royal') - 0.1) badge(c, 'REGENTS MARTINIC & SLAVATA · CATHOLIC', 540, 470, '#1d1b24');
    if (t >= T('royal') - 0.1) badge(c, 'IT PROTECTED PROTESTANT WORSHIP', 540, 470, PAL.teal);
  });
  sfx(T('accused'), 'whoosh', 0.4); sfx(T('royal') - 0.1, 'rip', 0.3); sfx(T('promise'), 'ding', 0.4);

  // 5 THE TRIAL, right there: side view down the table. The nobles become judges in a row; Thurn pounds a sword hilt;
  //   "Verdict": everyone leans in, one long beat; "GUILTY": the stamp slams, the regents clutch each other.
  shot(tSo, tPun, 5, (c, t, lt) => {
    c.drawImage(ROOM, -520, 0); const lean = ease.io(seg(t, tVerd, tVerd + 0.6)) * (1 - seg(t, tGuilty, tGuilty + 0.2)), slam = seg(t, tGuilty - 0.05, tGuilty + 0.4);
    for (let i = 0; i < 4; i++) person(c, u, { ...(i === 0 ? THURN : NOBLE(i)), turn: 1, x: 120 + i * 150, y: 1360, h: 520, expr: slam > 0 ? 'proud' : lean > 0.3 ? 'deadpan' : 'furious', pose: { lean: 0.25 * lean, armL: [-0.6, 1.2], armR: [0.6, 1.4] } });
    const pound = Math.abs(Math.sin((t - tSo) * 10)) * seg(t, T('trial') - 0.2, T('trial') + 0.1) * (1 - seg(t, tVerd - 0.2, tVerd));
    c.save(); c.translate(560, 1230 - pound * 60); c.beginPath(); c.rect(-10, 0, 20, 120); fillStroke(c, u, '#d7dce2', LINE.inner); c.beginPath(); c.rect(-40, -10, 80, 18); fillStroke(c, u, '#c9a24a', LINE.inner); c.beginPath(); c.arc(0, -26, 16, 0, 7); fillStroke(c, u, '#c9a24a', LINE.inner); c.restore();
    c.beginPath(); c.roundRect(0, 1330, 640, 60, 8); fillStroke(c, u, '#2f6b4a');
    const hug = ease.back(clamp(slam * 2));
    person(c, u, { ...MARTINIC, turn: 0.9, flip: true, x: 790 - hug * 30, y: 1500, h: 560, expr: slam > 0 ? 'gasp' : lean > 0.3 ? 'sheepish' : 'smug', pose: { lean: -0.05 - hug * 0.1, armL: [1.4 * hug, 0.6], armR: [1.8 * hug, 0.4] } });
    person(c, u, { ...SLAVATA, turn: 0.6, flip: true, x: 930 - hug * 60, y: 1510, h: 540, expr: slam > 0 ? 'crying' : 'shocked', pose: { lean: -hug * 0.15, armL: [2.0 * hug, 0.4], armR: [1.6 * hug, 0.6] } });
    person(c, u, { ...FABRICIUS, turn: 0.7, flip: true, x: 1010, y: 1580, h: 380, expr: slam > 0 ? 'gasp' : 'sheepish', pose: { armL: [0.6, 1.6], armR: [0.6, 1.6] } });
    if (slam > 0) papers(c, t - tGuilty, 1000, 1300, 5, 140, 9);
    if (slam > 0) { stampText(c, u, 540, 820, 'GUILTY', slam, PAL.coral, -0.1); const [sx, sy] = shake(t, 14 * (1 - slam), 50); c.translate(sx, sy); }
  });
  sfx(T('trial'), 'thump', 0.6); sfx(T('trial') + 0.16, 'thump', 0.6); sfx(T('trial') + 0.32, 'thump', 0.6); sfx(tVerd, 'tick', 0.3); sfx(tGuilty - 0.02, 'stamp', 1.0);

  // 6 "PUNISHMENT: THE WINDOW": a whip pan; every head turns. A noble opens the casements like a butler, with a bow.
  shot(tPun, tOut, 6, (c, t, lt) => {
    const whip = ease.io(seg(t, tPun, tPun + 0.35)); c.drawImage(ROOM, -lerp(0, 200, whip), 0);
    if (whip < 1) { c.save(); c.globalAlpha = 0.5 * (1 - Math.abs(whip - 0.5) * 2); speedLines(c, u, 0, 0, W, H, t * 6, -1); c.restore(); }
    const open = ease.out(seg(t, tWin - 0.15, tWin + 0.5)); windowFrame(c, u, 640, 420, 300, 560, open, t);
    if (open > 0) { c.save(); c.globalAlpha = 0.25 * open; c.fillStyle = '#fff6c8'; c.beginPath(); c.moveTo(490, 420); c.lineTo(790, 420); c.lineTo(1080, 1920); c.lineTo(200, 1920); c.closePath(); c.fill(); c.restore(); }
    const bow = seg(t, tWin + 0.2, tWin + 0.6);
    person(c, u, { ...NOBLE(2), turn: 0.6, flip: true, x: 930, y: 1300, h: 600, expr: 'smug', pose: { lean: -0.35 * bow, armL: [-1.4, 0.3], armR: [0.4, 1.5] } });
    for (let i = 0; i < 3; i++) { const lookK = seg(t, tPun + 0.25 + i * 0.1, tPun + 0.5 + i * 0.1); person(c, u, { ...[MARTINIC, SLAVATA, FABRICIUS][i], back: lookK > 0.5, turn: lookK > 0.5 ? 0 : 0.5, x: 170 + i * 230, y: 1900, h: [880, 840, 640][i], expr: 'gasp' }); }
    if (t > tWin - 0.1) motes(c, t, 20, 'rgba(255,250,210,0.8)');
  });
  sfx(tPun, 'whoosh', 0.6); sfx(tWin - 0.1, 'creak', 0.8); sfx(tWin + 0.3, 'harp', 0.3);

  // 7 OUT THEY GO: outside, under the window. Each exit has its own body: Martinic stiff as a plank, Slavata flailing,
  //   the secretary clutching his papers (which keep falling after him).
  shot(tOut, tIt, 7, (c, t, lt) => {
    c.save(); c.translate(0, -180); c.drawImage(WALL, 0, 0); windowFrame(c, u, 540, 560, 260, 360, 1, t);
    for (let i = 0; i < 3; i++) person(c, u, { ...NOBLE(i), x: 470 + i * 70, y: 900, h: 300, expr: 'furious', pose: { armL: [2.0, 0.3], armR: [2.2, 0.4] } });
    c.beginPath(); c.rect(400, 870, 280, 40); fillStroke(c, u, '#c9bda4'); c.restore();
    const ts = [tOut + 0.2, tThen1 + 0.2, tThen2 + 0.3];
    FALLERS.forEach((p, i) => { const k = t - ts[i]; if (k < 0) return; const x = 540 + [-140, 160, -20][i] * clamp(k * 2), y = 760 + 900 * k * k + 120 * k, rot = [k * 0.8, k * 4, Math.sin(k * 6) * 0.4][i];
      const pose = i === 0 ? { armL: [0.05, 0], armR: [0.05, 0], legL: [0.02, 0], legR: [-0.02, 0] } : i === 1 ? flail(t, 1.2, 2) : { armL: [-0.8, 2.2], armR: [0.6, 2.0], legL: [0.6, 0.6], legR: [-0.3, 0.8] };
      tumble(c, { ...p, expr: i === 0 ? 'deadpan' : 'gasp' }, x, y, 440, rot, pose); if (i === 2) papers(c, k, x, y - 200, 6, 120, 4); });
    if (t > tThen2 + 0.1) { c.save(); c.globalAlpha = seg(t, tThen2 + 0.1, tThen2 + 0.4); person(c, u, { ...FABRICIUS, x: 640, y: 720, h: 260, expr: 'sheepish', pose: { armL: [-2.6, 0.3], armR: [0.4, 1.6] } }); c.restore(); }
  });
  sfx(tOut + 0.2, 'whoosh', 0.8); sfx(tThen1 + 0.2, 'whoosh', 0.8); sfx(tThen1 + 0.3, 'boing', 0.4); sfx(tThen2 + 0.3, 'whoosh', 0.8); sfx(tThen2 + 0.5, 'pop', 0.5);

  // 8 "ABOUT TWENTY METRES DOWN": the nobles' view, looking straight down the wall over their shoulders. The men shrink.
  shot(tIt, tAnd, 8, (c, t, lt) => {
    const g = c.createLinearGradient(0, 0, 0, H); g.addColorStop(0, '#c9bda4'); g.addColorStop(1, '#8f8572'); c.fillStyle = g; c.fillRect(0, 0, W, H);
    const vp = [540, 1500]; for (let i = 0; i < 14; i++) { const k = i / 14, y = lerp(560, vp[1] - 40, 1 - (1 - k) ** 2.2), half = lerp(560, 120, (y - 560) / (vp[1] - 600)); c.beginPath(); c.moveTo(540 - half, y); c.lineTo(540 + half, y); stroke(c, u, 3, 'rgba(31,35,64,0.25)'); }
    for (const sd of [-1, 1]) { c.beginPath(); c.moveTo(540 + sd * 560, 560); c.lineTo(540 + sd * 120, vp[1] - 40); stroke(c, u, 4, 'rgba(31,35,64,0.35)'); }
    c.beginPath(); c.ellipse(540, vp[1], 260, 90, 0, 0, 7); fillStroke(c, u, '#6a8f3b');                                 // the moat slope, far below
    const d = seg(t, tIt, tAnd); FALLERS.forEach((p, i) => { const s = lerp(0.7, 0.12, ease.out(clamp(d * 1.4 - i * 0.15))); tumble(c, { ...p, expr: 'gasp' }, 540 + [-80, 70, 0][i] * s * 2, lerp(1060, vp[1] - 60, 1 - s / 0.7), 420 * s, t * 3 + i, flail(t, 1, i)); });
    for (let i = 0; i < 3; i++) person(c, u, { ...NOBLE(i), back: true, x: 230 + i * 310, y: 1040, h: 620, pose: { lean: (i - 1) * 0.1, armL: [0.3, 0.2], armR: [0.3, 0.2] } });
    c.beginPath(); c.rect(-20, 780, 1120, 200); fillStroke(c, u, '#c9bda4');                                              // the sill in front of them
    badge(c, 'ABOUT 21 M · ACCOUNTS VARY', 540, 1380, PAL.teal);
  });
  sfx(tIt, 'whoosh', 0.5);

  // 9 "AND ALL THREE... SURVIVED": the slope. A heap of three; a beat; they sit up, dazed, stars; their hats land back on
  //   their heads one by one; up in the window, the nobles' jaws drop.
  shot(tAnd, tCath, 9, (c, t, lt) => {
    c.save(); c.translate(0, -1500); c.drawImage(WALL, 0, 0); c.restore();
    c.save(); c.translate(0, -1500 + 0); c.restore();
    const upK = seg(t, tSurv - 0.1, tSurv + 0.35), up = upK > 0 ? ease.back(upK) : 0;
    FALLERS.forEach((p, i) => { const x = 300 + i * 260, y = 1560 + i * 40;
      if (up <= 0) tumble(c, { ...p, expr: 'deadpan', hat: null }, x, y, 420, 1.5 + i * 0.1, { armL: [1.8, 0.2], armR: [2.6, 0.4], legL: [0.3, 0], legR: [-0.4, 0] });
      else { person(c, u, { ...p, hat: t > tSurv + 0.4 + i * 0.25 ? p.hat : null, expr: i === 1 ? 'gasp' : 'deadpan', x, y: y + 40, h: 440 * (0.85 + 0.15 * up), gaze: [0, -0.4], pose: { legL: [1.3, -1.2], legR: [-1.3, 1.2], armL: [0.9, 0.8], armR: [0.9, 0.8], lean: Math.sin(t * 4 + i) * 0.08 } });
        if (p.hat && t < tSurv + 0.4 + i * 0.25) { const hk = seg(t, tSurv - 0.4 + i * 0.25, tSurv + 0.4 + i * 0.25); c.save(); c.globalAlpha = 1; c.translate(x, lerp(400, y + 40 - 440 * 0.72, ease.in(hk))); c.rotate(Math.sin(hk * 9) * 0.6); c.beginPath(); c.ellipse(0, 0, 70, 16, 0, 0, 7); fillStroke(c, u, '#24202a'); c.restore(); }
        stars(c, x, y + 40 - 440 * 0.78, t + i, 70); } });
    if (up <= 0) dust(c, 560, 1600, seg(t, tAnd, tAnd + 0.9), 7, 9, 120);
    c.save(); c.beginPath(); c.roundRect(700, 180, 300, 300, 20); fillStroke(c, u, '#c9bda4');                         // inset: the window, nobles' faces
    c.beginPath(); c.rect(730, 210, 240, 240); c.fillStyle = '#3a3440'; c.fill(); c.clip();
    for (let i = 0; i < 3; i++) person(c, u, { ...NOBLE(i), x: 770 + i * 80, y: 520, h: 300, expr: up > 0 ? 'gasp' : 'smug', pose: {} }); c.restore();
  });
  sfx(tSurv, 'boing', 0.6); sfx(tSurv + 0.4, 'pop', 0.5); sfx(tSurv + 0.65, 'pop', 0.5); sfx(tSurv + 0.9, 'pop', 0.5);

  // 10-12 THREE EXPLANATIONS, as comic panels sliding over each other (same fall, three endings)
  const panel = (c, t, a, slideFrom = 1) => { const k = ease.out(seg(t, a, a + 0.35)); c.translate((1 - k) * W * slideFrom, 0); };
  shot(tCath, tProts, 7, (c, t, lt) => {                 // MIRACLE: golden light, cherubs catch them softly
    panel(c, t, tCath); const g = c.createRadialGradient(540, 600, 50, 540, 900, 1100); g.addColorStop(0, '#fff4c4'); g.addColorStop(1, '#e8b86a'); c.fillStyle = g; c.fillRect(0, 0, W, H);
    for (let i = 0; i < 12; i++) { c.save(); c.globalAlpha = 0.25; c.translate(540, 300); c.rotate(i * 0.52 + t * 0.1); c.fillStyle = '#fffbe8'; c.beginPath(); c.moveTo(0, 0); c.lineTo(-60, 1600); c.lineTo(60, 1600); c.closePath(); c.fill(); c.restore(); }
    const drift = seg(t, tCath, tProts);
    FALLERS.forEach((p, i) => { const x = 260 + i * 280, y = lerp(700, 1050, drift) + i * 90 + Math.sin(t * 2 + i) * 15;
      person(c, u, { ...p, expr: 'calm', x, y: y + 230, h: 420, pose: { armL: [1.0, 0.4], armR: [1.0, 0.4], legL: [0.2, 0.3], legR: [-0.2, 0.3] } });
      angel(c, u, x - 120, y - 60, 0.9, t + i, false); angel(c, u, x + 120, y - 40, 0.9, t + i + 1, true); });
    motes(c, t, 30, 'rgba(255,255,230,0.9)'); badge(c, 'THE CATHOLIC EXPLANATION', 540, 470, '#c9a24a');
  });
  sfx(tCath, 'whoosh', 0.5); sfx(tCath + 0.2, 'harp', 0.9);
  shot(tProts, tOne, 7, (c, t, lt) => {                  // DUNG: splat, flies, a hat sliding off a brown peak
    panel(c, t, tProts); c.save(); c.translate(0, -1600); c.drawImage(WALL, 0, 0); c.restore();
    dungHeap(c, u, 540, 1640, 900, t);
    const land = tDung - 0.15; FALLERS.forEach((p, i) => { const x = 360 + i * 180, k = t - (land - 0.5 + i * 0.12);
      if (k < 0.5) { if (k > 0) tumble(c, { ...p, expr: 'gasp' }, x, lerp(-300, 1180, (k / 0.5) ** 2), 400, k * 6 + i, flail(t, 1, i)); }
      else { const sink = ease.out(clamp((k - 0.5) * 3)); c.save(); c.beginPath(); c.rect(0, 0, W, 1460 + i * 10); c.clip(); person(c, u, { ...p, expr: i === 2 ? 'sheepish' : 'gasp', x, y: 1480 + sink * 120, h: 440, pose: { armL: [2.6, 0.2], armR: [2.4, 0.3] } }); c.restore(); } });
    if (t > land) { burst(c, u, 540, 1440, 180, seg(t, land, land + 0.4), '#7a5a2e', 14); papers(c, t - land, 560, 1100, 6, 300, 8); }
    badge(c, 'LATER PROTESTANT PAMPHLETS', 540, 470, '#7a2a2a');
  });
  sfx(tProts, 'whoosh', 0.5); sfx(tDung - 0.15, 'splash', 1.0); sfx(tDung + 0.1, 'boing', 0.3);
  shot(tOne, tEither, 7, (c, t, lt) => {                 // THE SLOPE: they bounce off the steep bank and roll down it like logs
    panel(c, t, tOne); c.fillStyle = '#9fcbe0'; c.fillRect(0, 0, W, H);
    c.beginPath(); c.moveTo(0, 520); c.lineTo(160, 520); c.lineTo(1080, 1500); c.lineTo(1080, 1920); c.lineTo(0, 1920); c.closePath(); fillStroke(c, u, '#6a8f3b');
    c.beginPath(); c.rect(0, 0, 160, 520); fillStroke(c, u, '#c9bda4');
    const k = seg(t, tOne + 0.3, tEither); FALLERS.forEach((p, i) => { const kk = clamp(k * 1.25 - i * 0.12), x = lerp(260, 980, kk), y = lerp(640, 1400, kk);
      if (kk > 0) tumble(c, { ...p, expr: 'gasp', hat: null }, x, y - 60, 300, kk * 22, { armL: [0.1, 0], armR: [0.1, 0], legL: [0, 0], legR: [0, 0] });
      if (kk > 0 && kk < 1) dust(c, x - 60, y + 40, (t * 3 + i * 0.3) % 1, i + 1, 4, 40); });
    badge(c, 'A HISTORIAN’S EXPLANATION', 540, 470, PAL.teal);
  });
  sfx(tOne + 0.3, 'thump', 0.7); for (let i = 0; i < 8; i++) sfx(T('rolled') - 1.2 + i * 0.25, 'thump', 0.25);

  // 13 THE WAR: a map of Europe; a spark at Prague on "rebelled", fire spreading across the Empire, dated stamp.
  shot(tEither, tAndSec, 9, (c, t, lt) => {
    const zk = ease.io(seg(t, tEither, tAndSec)), sc = lerp(1.25, 0.95, zk);
    sea(c, u, 0, 0, W, H, t * 3);
    c.save(); c.translate(540, 960); c.scale(sc, sc); c.translate(-540, -960);
    const P = projector([-6, 40, 30, 60], 0, 300, 1080, 1300), pr = P([14.42, 50.09]);
    for (const f of EU) { const path = pathOf(f.geometry, P); land(c, u * 0.6, path, '#efe2c2'); coast(c, u * 0.4, path); }
    const spread = ease.out(seg(t, T('europe') - 0.2, tWar + 0.6));
    if (spread > 0) { c.save(); const g = c.createRadialGradient(pr[0], pr[1], 10, pr[0], pr[1], 120 + 330 * spread); g.addColorStop(0, 'rgba(239,91,76,0.55)'); g.addColorStop(1, 'rgba(239,91,76,0)'); c.fillStyle = g; c.fillRect(0, 0, W, H); c.restore(); }
    const r = rng(12); for (let i = 0; i < 26; i++) { const a = r() * 6.28, d = 30 + r() * 300, at = seg(spread, d / 330 - 0.15, d / 330); if (at <= 0) continue; flame(c, u, pr[0] + Math.cos(a) * d * 1.1, pr[1] + Math.sin(a) * d * 0.7, 0.6 * ease.back(at), t, i); }
    pin(c, u, pr[0], pr[1]); if (t > tRebel - 0.2) flame(c, u, pr[0], pr[1] - 30, 1.2 * ease.back(seg(t, tRebel - 0.2, tRebel + 0.2)), t, 99);
    c.font = '900 30px "Inter", sans-serif'; c.fillStyle = INK; c.textAlign = 'center'; c.fillText('PRAGUE', pr[0], pr[1] + 60); c.restore();
    if (t > tWar - 0.1) stampText(c, u, 540, 1320, '1618–1648', seg(t, tWar - 0.1, tWar + 0.4), PAL.coral, -0.06);
  });
  sfx(tRebel - 0.2, 'whoosh', 0.6); sfx(T('europe'), 'thunder', 0.7); sfx(tWar - 0.05, 'stamp', 0.9);

  // 14 THE SECRETARY'S REWARD: a throne room. Bandaged Fabricius kneels in profile; the emperor taps a sword on each shoulder;
  //   the new coat of arms pops (a little falling man); the title; he edges away from the window behind him.
  shot(tAndSec, tBec, 6, (c, t, lt) => {
    c.drawImage(office('throne', '#8a1f2a'), 0, 0); windowFrame(c, u, 860, 300, 180, 320, 0, t);
    const spot = seg(t, tAndSec, tAndSec + 0.4); if (spot < 1) wash(c, '#1f2340', 0.55 * (1 - spot));
    const kneel = ease.out(seg(t, tNoble - 0.6, tNoble - 0.2)), tap = Math.max(0, Math.sin((t - tNoble) * 8)) * seg(t, tNoble - 0.2, tNoble + 0.2) * (1 - seg(t, tTitle - 0.2, tTitle));
    person(c, u, { ...EMPEROR, turn: 0.9, flip: true, x: 760, y: 1520, h: 820, expr: 'proud', pose: { armL: [1.5 + tap * 0.3, 0.2], armR: [0.8, 1.3] } });
    c.save(); c.translate(600, 1520 - 820 * 0.47); c.rotate(-1.4 - tap * 0.3); c.beginPath(); c.rect(-6, 0, 12, 300); fillStroke(c, u, '#d7dce2', LINE.inner); c.restore();
    const slide = ease.io(seg(t, tOf + 0.3, tBec)) * 0;
    const fx = 330 + slide, fh = 560;
    person(c, u, { ...FABRICIUS, turn: 0.9, x: fx, y: 1540, h: fh * (1 - kneel * 0.18), expr: t > tVon ? 'proud' : 'sheepish', gaze: [0.4, -0.3], pose: { lean: 0.15 * kneel, legL: [1.4 * kneel, -1.4 * kneel], legR: [-0.2, 0.2], armL: [-0.5, 1.2], armR: [0.4, 1.4] } });
    plaster(c, fx + 40, 1540 - fh * (1 - kneel * 0.18) * 0.5 - fh * 0.21 * 1.08 * 1.6, 26);
    coatOfArms(c, u, 210, 640, 0.95, ease.back(seg(t, tVon - 0.1, tVon + 0.3)));
    if (t > tTitle - 0.1) scroll(c, u, 560, 230, 300, ease.out(seg(t, tTitle - 0.1, tTitle + 0.5)), t > tVon - 0.1 ? 'VON\nHOHENFALL' : '', 0.06);
    if (t > tOf - 0.1) { c.save(); c.translate(540, 1250); c.rotate(-0.06); c.scale(ease.back(seg(t, tOf - 0.1, tOf + 0.25)), ease.back(seg(t, tOf - 0.1, tOf + 0.25))); c.font = '900 64px "Inter", sans-serif'; c.textAlign = 'center'; c.lineWidth = 14; c.strokeStyle = INK; c.strokeText('= "OF HIGH FALL"', 0, 0); c.fillStyle = PAL.mustard; c.fillText('= "OF HIGH FALL"', 0, 0); c.restore(); }
    if (t > tOf + 0.6) { const peek = seg(t, tOf + 0.6, tOf + 0.9); windowFrame(c, u, 860, 300, 180, 320, ease.out(peek), t); }
    if (t > tVon - 0.1) badge(c, 'REAL TITLE · FILIP FABRICIUS', 540, 1390, '#2c3d6b');
  });
  sfx(tAndSec, 'ding', 0.4); sfx(tNoble - 0.15, 'clink', 0.6); sfx(tNoble + 0.05, 'clink', 0.6); sfx(tVon - 0.05, 'pop', 0.7); sfx(tVon, 'harp', 0.6); sfx(tOf + 0.7, 'creak', 0.6);

  // 15 LOOP: back to the fall
  shot(tBec, END, 9, (c, t, lt) => fall(c, t, lt, END - tBec));
  sfx(tBec, 'whoosh', 0.9); sfx(T('one', 58) + 0.2, 'whoosh', 0.6);
}

export const overlayAt = () => 7.3;   // the push-in to the castle: after the hook, before the doors burst
export function duration() { if (!END) buildShots(); return END; }
export const events = () => { duration(); return { sfx: SFX, music: [[0, 'tense'], [T('prague') + 0.6, 'playful'], [T('verdict'), 'stop'], [T('guilty'), 'hit'], [T('out', 25), 'tense'], [T('and', 31.5), 'stop'], [T('catholics'), 'playful'], [T('either'), 'tense'], [T('and', 49), 'playful'], [T('because'), 'tense']] }; };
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
