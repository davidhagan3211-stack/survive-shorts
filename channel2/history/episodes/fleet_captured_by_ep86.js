// The Fleet Captured by Cavalry (1795), ep86. Plan: channel2/stories/fleet_captured_by_ep86/SCRIPT_STORYBOARD.md,
// facts: FACTS_fleet_captured_by_ep86.md. Direction rules: STYLE_GUIDE section 9 (1-21).
// v3 (owner redo, 2026-12-13): rigged horses (animals.js), towering frozen ships + cracking ice + rail reactions
// (naval.js), readable night, Dutch flag kept, no meter, one label at a time, 'So the captain talked' cut (unsupported).
import { INK, PAL, LINE, stroke, fillStroke, rng } from '../engine/style.js';
import { person, hat } from '../engine/character.js';
import { sea, land, coast } from '../engine/map.js';
import { clamp, lerp, ease, seg, pop, burst, stampText, dust } from '../engine/kit.js';
import { episode } from '../engine/episode.js';
import { backdrop, camOn, camAt, camMove, handheld, dutch, kick, headOf, act, place, anticip, crowd, emote, debris, smoke, snow, impactRings, freeze, slowmo, crashZoom, duo, blend } from '../engine/direction.js';
import { spring, squash, knockOff, impactFrame, focusLines, steps, motionArcs } from '../engine/motion.js';
import { room, foreground } from '../engine/interiors.js';
import { darkness, pool, shaft, grade, silhouette, castShadow, flicker, depthHaze, fogBand, contact } from '../engine/light.js';
import { BODY } from '../engine/rig.js';
import { ridge } from '../engine/sets.js';
import { steed, hoofSpray } from '../engine/animals.js';
import { manOfWar, iceField, railCrew } from '../engine/naval.js';
import { glow } from '../engine/weather.js';
import { sky } from '../engine/kit.js';
import { iceGround, icicles, iceShip, dutchFlag, deck, rail, frostCannon, frostFur, mug, teaCup, sock, horseHead, horseLeg, glove, paper, gull, spray, breath } from '../engine/fleet.js';

const TAU = Math.PI * 2;
// ---------------------------------------------------------------- cast (distinct silhouettes)
const HUSSAR = { costume: 'bluecoat', hat: 'shako', skin: 1, tint: { torso: '#2c3d6b', sleeve: '#2c3d6b', legs: '#c8323a', sash: '#c8323a', buttons: '#e2b84a' }, moustache: '#3a2a1e' };
const CAPTAIN = { costume: 'naval', hat: 'bicorne', skin: 0, belly: 1.15, bw: 1.2, sideburns: '#9a9a9a', tint: { sash: '#e8803a' } };
const SAILOR = { costume: 'farmer', hat: 'coif', skin: 2, tint: { torso: '#f4efe4', sleeve: '#f4efe4', legs: '#2b3a5a', overalls: null } };
const TALL = { ...SAILOR, skin: 1, bw: 0.8, hy: 1.1, tint: { torso: '#cfd8e6', sleeve: '#cfd8e6', legs: '#3a4a6a', overalls: null } };
const SHORT = { ...SAILOR, skin: 3, bw: 1.25, belly: 1.0, tint: { torso: '#e8d9b0', sleeve: '#e8d9b0', legs: '#2b3a5a', overalls: null } };
const NIGHTSHIRT = { costume: 'farmer', hat: 'coif', tint: { torso: '#f6f2ea', sleeve: '#f6f2ea', legs: '#f6f2ea', shoes: '#f6f2ea', overalls: null } };
const OFFICER = { costume: 'bluecoat', hat: 'bicorne', skin: 1, tint: { torso: '#7d8190', sleeve: '#7d8190', legs: '#d9d4c6', sash: '#c8323a' }, moustache: '#3a2a1e' };
const OFFICIAL = { costume: 'noble', hat: 'wig', skin: 0, bw: 0.85, hy: 1.12, tint: { torso: '#5a3e6a', sleeve: '#5a3e6a' } };
const CLERK = { costume: 'clerk17', skin: 2, bw: 0.8, hr: 1.05, tint: { torso: '#6b5a45' } };
const HISTORIAN = { costume: 'roman', hat: 'hair', skin: 1, hairCol: 0, tint: { torso: '#7b3f78', skirt: true, sash: '#e8a33d' } };

const PP = (spec, extra) => ({ ...spec, ...extra });
const badge = (c, text, t, a, b, y = 330, col = PAL.coral) => { if (t < a || t > b) return; const sc = Math.min(0.72, 780 / (text.length * 62)), k = (t - a) / 1.0; c.save(); c.translate(540, y); c.scale(sc, sc);
  if (k > 0.25) { c.font = '900 90px "Inter", sans-serif'; const w = c.measureText(text).width + 70; c.save(); c.rotate(-0.06); c.beginPath(); c.roundRect(-w / 2 - 10, -80, w + 20, 160, 22); c.fillStyle = 'rgba(251,246,234,0.94)'; c.fill(); c.restore(); }
  stampText(c, 1, 0, 0, text, k, col, -0.06); c.restore(); };
const iceSky = ['#9dc4e0', '#cfe3f0', '#f7e1c8', '#fbe9d0'];
// winter skies (owner: no repeated radial backdrops): overcast, snowfall, pale morning, golden; clouds drift
function winterSky(c, t, kind = 'overcast') {
  const S = { overcast: ['#8e9db2', '#dfe5ec'], snow: ['#a3afc0', '#eef1f5'], morning: ['#9cc0dc', '#f4e6d4'], golden: ['#7e8fb8', '#f7c98a'], steel: ['#6f8098', '#c9d4e0'], dusk: ['#4f5f92', '#d4b3bd'], pale: ['#b6c7d9', '#f3f5f7'] }[kind];
  sky(c, -400, -400, 1900, 2800, S[0], S[1]); const r = rng(kind.length * 7);
  c.fillStyle = kind === 'golden' ? 'rgba(255,226,180,0.35)' : 'rgba(255,255,255,0.28)';
  for (let i = 0; i < 7; i++) { const x = ((r() * 1600 + t * (8 + r() * 10)) % 1700) - 300, y = 80 + r() * 700; c.beginPath(); c.ellipse(x, y, 260 + r() * 200, 40 + r() * 30, 0, 0, TAU); c.fill(); }
}
// the hussar in the saddle of a rigged horse (animals.js steed)
const seat = (spec, expr, pose) => (cc, sx, sy) => person(cc, 1, { ...HUSSAR, ...spec, h: 430, turn: 0.75, expr, x: sx, y: sy + 105, pose: { lean: 0.12, legL: [1.25, -1.3], legR: [1.15, -1.2], armR: [1.4, 1.0], armL: [1.2, 1.2], ...(pose || {}) } });
function mount(c, t, x, y, s, o = {}) { steed(c, t, x, y, s, { gait: 'gallop', expr: 'determined', shabraque: '#26357a', breath: true, ...o, rider: o.noRider ? undefined : seat(o.spec, o.rexpr || 'proud', o.rpose) }); }
// frozen men-of-war in a row (depth: far ones smaller and hazier)
function fleetRow(c, t, y, n, x0, dx, L, seed = 1) { for (let i = 0; i < n; i++) manOfWar(c, t, x0 + i * dx + (i % 2) * dx * 0.2, y + (i % 2) * 10, L * (0.85 + (i % 3) * 0.1), { winter: true, frozen: true, flag: 'dutch', seed: seed + i }); }

function frost(c, p, a = 1) {      // frost on a person's head: pale blotches and rime
  const h = headOf(p), r = h.r; c.save(); c.globalAlpha = a;
  for (const [dx, dy, rr] of [[-0.6, 0.35, 0.14], [0.6, 0.38, 0.13], [-0.3, 0.8, 0.1], [0.35, 0.78, 0.1]]) { c.beginPath(); c.arc(h.x + dx * r, h.y + dy * r, rr * r, 0, TAU); c.fillStyle = 'rgba(244,251,255,0.7)'; c.fill(); }
  c.restore();
}
function iceMan(c, spec, x, y, h, t) {  // a sailor frozen solid: blue tint, rime, icicles
  person(c, 1, { ...spec, turn: 0.5, expr: 'deadpan', h, x, y, pose: { armL: [0.5, -1.6], armR: [0.5, -1.6] } });
  c.save(); c.globalAlpha = 0.45; c.fillStyle = '#bfe6f6'; c.beginPath(); c.roundRect(x - h * 0.28, y - h * 1.02, h * 0.56, h * 1.04, h * 0.2); c.fill(); c.restore();
  icicles(c, x - h * 0.2, x + h * 0.2, y - h * 0.5, 4, 3, h * 0.12);
}

// ---------------------------------------------------------------- sets
function bayFar(c, t, y = 980, o = {}) {
  ridge(c, -50, 1130, y - 30, 22, '#cfe0ec', 3); iceGround(c, y, t, { glitter: o.glitter ?? 26, cracks: 6, seed: o.seed || 4 });
  for (const [x, s, yy] of [[980, 420, y + 12], [180, 520, y + 24], [700, 640, y + 46]]) manOfWar(c, t, x, yy, s, { winter: true, frozen: true, flag: 'dutch', seed: x });
}
function cabinSet(c, t, vp, rect, seed = 1) {
  return room(c, { wall: '#7a5a3e', side: '#5d4330', floor: 'boards', floorCol: '#4a3426', ceil: 'beams', ceilCol: '#3a2a1e', wainscot: '#3a2a1e', items: ['shelf', 'window', 'shelf'], left: ['barrels'], right: ['chains'], vp, rect, seed, t, shafts: false });
}

export const { T, setup, duration, events, draw, overlayAt } = episode({
  key: /^(1795|fleet|frozen|cold|ice|shot|fled|resist|talked|swore|only|cannon|captured|brutal)$/i,
  overlayAt: 19.6,
  build: ({ T, shot, sfx, music, meter, words }) => {
    const E = words.at(-1).e + 1.2;
    const b = { s2: 3.6, s3: T('that') - 0.1, s4: T('dutch') - 0.1, s5: T('sat') - 0.1, s6: T('french', 10) - 0.1, s7: T('old') - 0.15, s8: T('creep') - 0.1, s9: T('legend') - 0.1, s10: T('cavalry'), s11: T('but') - 0.1, s11b: T('nobody') - 0.05, s12: T('the', 29) - 0.1, s12b: T('and', 30) - 0.1, s13b: T('historians') - 0.1, s13c: T('one') - 0.1, s13d: T('accounts') - 0.1, s14: T('but', 43) - 0.1, s14b: T('it', 45) - 0.1, s14c: T('beaten') - 0.1, s14d: T('cold') - 0.4, s15: T('in', 54) - 0.1 };
    music(0, 'tense'); music(b.s3, 'playful'); music(b.s6, 'mystery'); music(b.s8, 'stop'); music(b.s9, 'playful'); music(b.s11, 'stop'); music(b.s11b, 'hit'); music(b.s12b, 'playful'); music(b.s14, 'playful'); music(b.s14b, 'playful');

    // ---- 1: LOW ANGLE: a hussar gallops at us over ice that cracks under the hooves; frozen men-of-war tower behind;
    //         sailors at the rail of the nearest ship gape, one drops his mug (frame 0 mid-action)
    shot(0, b.s2, (c, t, lt) => {
      manOfWar(c, t, 860, 1150, 1250, { winter: true, frozen: true, flag: 'dutch', seed: 2, crew: (cc, o) => railCrew(cc, t, o.rail[0] + 140, o.rail[0] + 560, o.deckY - 10, { n: 4, s: 0.95, snow: true, seed: 6,
        react: i => [{ expr: 'gasp', pose: 'point', look: [-0.6, 0.6] }, { expr: 'shocked', pose: 'lean', look: [-0.8, 0.5] }, { expr: 'panic', pose: 'shout', look: [-0.6, 0.4] }, { expr: 'deadpan', pose: 'scope', turn: 0.5 }][i] }) });
      manOfWar(c, t, 90, 1080, 820, { winter: true, frozen: true, flag: 'dutch', seed: 5 });
      depthHaze(c, 700, 1200, '236,240,246', 0.25);
      const gx = 330 + lt * 70, hit = [0.55, 1.35, 2.15];
      iceField(c, t, { y0: 1150, seed: 6, drifts: 6, cracks: hit.map((h, i) => ({ x: gx + 120 + i * 50, y: 1800, at: h, len: 420 + i * 60, seed: 3 + i })) });
      hoofSpray(c, t, gx - 60, 1800, { dir: 1, n: 16 });
      mount(c, t, gx, 1810, 1.45, { rexpr: 'furious', rpose: { armR: [2.7, 0.3] } });
      const drop = seg(lt, 0.8, 1.5); if (lt < 2.2) mug(c, 560 - lt * 20, lerp(1010, 1600, drop * drop), 0.9, lt * 6);
      snow(c, t, 0.7);
    }, { bg: (c, t) => backdrop(c, 'dawn', t, { cols: ['#7fa8d6', '#c9cde0', '#eac6b6', '#f6dcc0'], x: 300, y: 1000 }), cam: (lt, t) => handheld(camMove(camAt(560, 1180, 1.0, { ay: 0.5 }), camAt(600, 1260, 1.12, { ay: 0.52 }), lt / 3.6), t, 4), vignette: 0.2,
      over: (c, t) => { if (t < 1.2 || t > 3.5) return; c.save(); c.translate(220, 150); c.scale(0.38, 0.38); stampText(c, 1, 0, 0, 'JANUARY 1795', (t - 1.2) / 0.5, PAL.coral, -0.05); c.restore(); } });
    sfx(0.05, 'drum', 0.7); sfx(0.55, 'skid', 0.6); sfx(1.0, 'clink', 0.8); sfx(1.35, 'skid', 0.5);

    // ---- 2: wide bay: the frozen fleet; a squadron gallops across the ice far off; a sailor hacks ice with an oar
    shot(b.s2, b.s3, (c, t, lt) => {
      iceField(c, t, { y0: 900, seed: 21, drifts: 8 });
      fleetRow(c, t, 930, 4, 130, 290, 300, 30);
      manOfWar(c, t, 800, 1060, 640, { winter: true, frozen: true, flag: 'dutch', seed: 8 });
      depthHaze(c, 860, 1120, '226,232,242', 0.3);
      for (const [x, y, s, ph] of [[560, 1190, 0.34, 0], [700, 1215, 0.36, 0.3], [830, 1200, 0.33, 0.6], [960, 1225, 0.35, 0.9]]) { mount(c, t + ph, x + lt * 110, y, s, { seed: ph * 10 }); hoofSpray(c, t + ph, x + lt * 110 - 90 * s, y, { dir: 1, n: 6, seed: x }); }
      for (let i = 0; i < 3; i++) gull(c, 200 + i * 300 + (lt * 140 * (i + 1)) % 220, 1320 + i * 70, 0.9, t + i, i % 2 ? -1 : 1);
      const sw = Math.sin(t * 6); person(c, 1, { ...SAILOR, back: true, h: 1000, x: 330, y: 1860, pose: { armL: [2.3 + sw * 0.5, 0.6], armR: [2.2 + sw * 0.5, 0.6], lean: 0.12 * sw } });
      c.save(); c.translate(330, 1370); c.rotate(-0.5 + sw * 0.6); c.beginPath(); c.moveTo(0, -380); c.lineTo(0, 380); stroke(c, 1, 22); stroke(c, 1, 12, '#a8793a'); c.beginPath(); c.ellipse(0, 400, 40, 100, 0, 0, TAU); fillStroke(c, 1, '#a8793a', 6); c.restore();
      if (sw > 0.8) debris(c, 420, 1790, 0.3, { n: 6, cols: ['#f4fbff'], spread: 2, seed: Math.floor(t * 3) });
    }, { bg: (c, t) => winterSky(c, t, 'morning'), cam: lt => camMove(camAt(640, 1000, 1.0), camAt(480, 1000, 1.05), lt / 2.7), in: ['cut', 0], over: (c, t) => snow(c, t, 0.5) });

    // ---- 3: XCU frost-furred sailor sneezes, the icicle snaps (crash zoom out)
    {
      const P3 = PP(SAILOR, { turn: 0, h: 1000, x: 540, y: 1560 });
      shot(b.s3, b.s4, (c, t, lt) => {
        const sn = seg(lt, 0.95, 1.1), ex = lt > 0.95 && lt < 1.6;
        const p = { ...P3, expr: lt < 0.95 ? 'disgusted' : ex ? 'shout' : 'sheepish', gaze: lt < 0.95 ? [0, 1.2] : [0, 0], pose: { armL: [0.5, -1.6], armR: [0.5, -1.6], tilt: lt < 0.95 ? Math.sin(lt * 40) * 0.02 : ex ? 0.18 * spring(lt, 0.95, 4, 8) : 0.02, lean: ex ? 0.12 : 0 }, x: 540 + (lt < 0.95 ? Math.sin(lt * 50) * 4 : 0), hat: 'coif' };
        person(c, 1, p); frost(c, p, 1);
        const h = headOf(p), fall = seg(lt, 0.95, 1.5);
        c.save(); c.translate(h.x + 4, h.y + h.r * 0.2 + fall * fall * 700); c.rotate(fall * 3); c.beginPath(); c.moveTo(-16, 0); c.lineTo(16, 0); c.lineTo(2, 120 * (1 - (fall > 0 ? 0.5 : 0))); c.closePath(); fillStroke(c, 1, '#e6f5fb', 5); c.restore();
        if (lt < 0.95) { breath(c, h.x + 60, h.y + h.r * 0.7, t, 2.2, 1); }
        if (ex) { debris(c, h.x + 50, h.y + h.r * 0.7, (lt - 0.95) / 0.7, { n: 14, cols: ['#fff', '#dff3fb'], spread: 3, seed: 4, size: 14 }); focusLines(c, h.x, h.y, 0.25, 3); }
        emote(c, h.x + 330, h.y - 240, '?', seg(lt, 0.1, 0.3) * (lt < 0.9 ? 1 : 0));
      }, { bg: (c, t) => winterSky(c, t, 'snow'), cam: (lt, t) => kick(camMove(camOn(P3, 'face', 0.95, { dy: 40 }), lt < 0.95 ? camOn(P3, 'face', 1.05, { dy: 40 }) : camOn(P3, 'bust', 0.8, { dy: 40 }), lt < 0.95 ? lt / 0.95 : 1), t, b.s3 + 0.95, 20), in: ['whip', 0.3], dir: -1 });
    }
    sfx(b.s3 + 0.02, 'whoosh', 0.6); sfx(b.s3 + 0.97, 'pop', 1); sfx(b.s3 + 1.1, 'clink', 0.9);

    // ---- 4: SHIP-BY-SHIP PAN along the frozen hulls; a sailor counts on his fingers, runs out, borrows a mate's hand (ABOUT 14)
    {
      const D4 = b.s5 - b.s4, cx4 = lt => lerp(560, 2480, ease.io(clamp(lt / D4)));
      shot(b.s4, b.s5, (c, t, lt) => {
        const cx = cx4(lt);
        ridge(c, -200, 3400, 900, 22, '#d5e5f0', 3); iceGround(c, 960, t, { glitter: 50, cracks: 8, seed: 14 });
        iceGround(c, 960, t, { glitter: 0, cracks: 0, top: 'rgba(0,0,0,0)', bot: '#b7d6e8' });
        fleetRow(c, t, 1000, 8, 300, 330, 360, 20); depthHaze(c, 880, 1060, '226,232,242', 0.25);
        fleetRow(c, t, 1170, 7, 170, 390, 560, 40);
        // sailors chipping at the nearest hulls with axes
        for (let i = 0; i < 6; i++) { const sw = Math.sin(t * 7 + i * 1.7); person(c, 1, { ...[SAILOR, TALL, SHORT][i % 3], turn: 0.8, flip: i % 2 === 1, h: 300, x: 330 + i * 430, y: 1330 + (i % 2) * 30, expr: 'neutral', pose: { armR: [2.3 + 0.5 * sw, 0.5], armL: [1.0, 0.3], lean: 0.1 * sw } }); }
        // two foreground sailors, backs to us, glued to the screen: the counter and the mate who lends a hand
        const n = Math.floor(clamp(lt / D4) * 14), fing = (Math.floor(lt * 5) % 2) * 0.2;
        const out = clamp(n - 10);       // after ten fingers: the mate's hand rises
        person(c, 1, { ...SAILOR, back: true, h: 1000, x: cx - 250, y: 2010, pose: { armR: [2.2 + fing, 0.6], armL: [out > 0 ? 2.4 : 0.3, 0.4], lean: 0.04 } });
        if (n < 11) emote(c, cx - 250, 960, '?', seg(lt, 0.2, 0.4) * (n < 10 ? 1 : 0)); else emote(c, cx - 250, 960, 'sweat', 1);
        person(c, 1, { ...TALL, back: true, h: 920, x: cx + 230, y: 2030, pose: { armR: [out > 0 ? 2.5 : 0.3, 0.2], armL: [0.3, -0.2] } });
        snow(c, t, 0.35, { seed: 5 });
      }, { bg: (c, t) => winterSky(c, t, 'overcast'), cam: lt => camAt(cx4(lt), 1040, 1.0), in: ['whip', 0.3], dir: 1,
        over: (c, t) => badge(c, 'ABOUT 14 WARSHIPS', t, T('about'), T('about') + 2.2, 330, PAL.navy) });
    }
    sfx(b.s4 + 0.03, 'whoosh', 0.6); for (let i = 0; i < 6; i++) sfx(b.s4 + 0.4 + i * 0.35, 'tick', 0.35); sfx(T('about'), 'stamp', 0.5);

    // ---- 5: INSIDE on deck, over-the-shoulder style: a sailor salutes an ice-furred cannon; frozen crew mate; push to the ridge
    shot(b.s5, b.s6, (c, t, lt) => {
      ridge(c, -50, 1130, 700, 24, '#c7d9e8', 8); iceGround(c, 740, t, { glitter: 30, cracks: 4 });
      manOfWar(c, t, 880, 800, 420, { winter: true, frozen: true, flag: 'dutch', seed: 1 });
      // hussar specks arrive on the ridge at the end
      if (lt > 2.0) for (let i = 0; i < 4; i++) { const q = clamp((lt - 2.0 - i * 0.12) / 0.3); c.save(); c.globalAlpha = q; mount(c, t + i, 180 + i * 120, 700, 0.14, { gait: 'walk', breath: false }); c.restore(); }
      deck(c, 1150, 540, { drifts: [[60, 1230, 240], [1020, 1500, 300]] });
      // frozen rigging: stiff ropes and a stiff flag
      for (const [x1, y1, x2, y2] of [[-40, 1150, 400, -300], [1120, 1150, 760, -300], [20, 1100, 500, 100]]) { c.beginPath(); c.moveTo(x1, y1); c.lineTo(x2, y2); stroke(c, 1, 14, '#5a4632'); c.beginPath(); c.moveTo(x1, y1); c.lineTo(x2, y2); stroke(c, 1, 6, '#e6f5fb'); }
      c.beginPath(); c.moveTo(580, -400); c.lineTo(580, 1150); stroke(c, 1, 36); stroke(c, 1, 22, '#7a5a3e'); dutchFlag(c, 1, 586, 120, 330, t, false, true);
      icicles(c, 0, 1080, 0, 14, 11, 160);
      const bk = iceMan(c, TALL, 930, 1500, 640, t);
      // the cannon, then the salute (profile, facing right), with a breath cloud
      frostCannon(c, 560, 1450, 1.35, { seed: 5 });
      const sal = anticip(lt, 0.4, 0.3);
      person(c, 1, { ...SHORT, turn: 1, expr: lt < 1.5 ? 'proud' : 'sheepish', h: 860, x: 230, y: 1590, ...place({ pose: { armR: [2.5 + 0.0, 2.0], armL: [0.2, -0.2], lean: 0.04 + 0.04 * Math.sin(t * 25) * (lt > 1.6 ? 1 : 0) }, dx: 0, dy: 0 }, 230, 1590) });
      breath(c, 320, 1060, t, 1.5, 1);
      if (lt > 1.6) emote(c, 250, 800, 'sweat', seg(lt, 1.6, 1.8));
      c.beginPath(); c.arc(330, 1370, 1, 0, 1);
    }, { bg: (c, t) => winterSky(c, t, 'steel'), cam: (lt, t) => camMove(camAt(540, 1060, 1.0), camAt(500, 880, 1.22), (lt - 1.2) / 1.8), in: ['ink', 0.35], over: (c, t) => snow(c, t, 0.35, { seed: 4 }) });
    sfx(b.s5 + 0.4, 'whoosh', 0.3); sfx(b.s5 + 1.6, 'creak', 0.4);

    // ---- 6: moonlit ridge (readable night: lit snow, moon, lanterns): hussars walk in, one horse snorts steam
    shot(b.s6, b.s7, (c, t, lt) => {
      glow(c, t, 820, 420, 620, '220,230,255', 0.35);
      iceField(c, t, { y0: 1080, seed: 31, drifts: 6, far: '#8798c8', mid: '#a3b5dc', near: '#c9d6ee', shoreCol: '#47578f' });
      for (const [x, L, sd] of [[160, 300, 1], [470, 360, 2], [860, 320, 3]]) { manOfWar(c, t, x, 1095, L, { winter: true, frozen: true, flag: 'dutch', seed: sd }); glow(c, t + sd, x + L * 0.55, 1095 - L * 0.22, 90, '255,190,110', 0.55); }
      ridge(c, -50, 1130, 1330, 26, '#b9c6e4', 4);
      for (const [x, y, s, ph] of [[150, 1500, 0.55, 0.2], [880, 1520, 0.6, 0.7], [360, 1700, 0.8, 0.5]]) mount(c, t + ph, x + lt * 30, y, s, { gait: 'walk', expr: 'sneaky', rexpr: 'scheming', seed: ph * 10 });
      const sn = seg(lt, 0.9, 1.4);
      mount(c, t, 640 + lt * 20, 1880, 1.0, { gait: sn > 0 && sn < 1 ? 'stand' : 'walk', expr: sn > 0 && sn < 1 ? 'smug' : 'sneaky', rexpr: 'scheming', rpose: { armR: [2.4, 2.3] } });
      for (let i = 0; i < 4; i++) { const p = clamp(sn * 1.4 - i * 0.2); if (p <= 0 || p >= 1) continue; c.beginPath(); c.arc(640 + 300 + p * 140, 1500 - p * 60, 22 + p * 60, 0, TAU); c.fillStyle = `rgba(240,246,255,${0.8 * (1 - p)})`; c.fill(); }
      pool(c, 560, 1500, 700, '200,215,255', 0.25);
      fogBand(c, 1200, 200, t, '180,195,235', 0.2);
      snow(c, t, 0.4, { seed: 13 });
    }, { bg: (c, t) => backdrop(c, 'night', t, { cols: ['#1d2a5e', '#36498e', '#7387c2'], x: 820, y: 330 }), cam: lt => camMove(camAt(540, 1060, 1.0), camAt(600, 1180, 1.15), lt / 1.9), in: ['cut', 0] });
    sfx(b.s6 + 1.0, 'thump', 0.5);

    // ---- 7: the legend: a hussar kneels and wraps a cloth sock on a hoof; the horse looks down, unimpressed (LEGEND SAYS)
    shot(b.s7, b.s8, (c, t, lt) => {
      iceField(c, t, { y0: 1150, seed: 41, drifts: 5 });
      fleetRow(c, t, 1170, 3, 140, 360, 330, 50); depthHaze(c, 1000, 1250, '214,206,222', 0.3);
      const wrap = seg(lt, 0.4, 2.0), done = lt > 2.2, lift = seg(lt, 2.4, 2.8) * (1 - seg(lt, 2.9, 3.1)), HX = 600, HY = 1720, S = 1.3;
      steed(c, t, HX, HY, S, { gait: 'stand', expr: done ? (lift > 0 ? 'confused' : 'smug') : 'confused', gaze: [0.6, 0.9], headTilt: 0.25, neck: 0.25, socks: done, breath: true, shabraque: '#26357a' });
      const fx = HX - 50 * S, fy = HY;
      if (!done) { sock(c, fx, fy - 110, fy + 4, 70, wrap); }
      const kp = place(BODY.crouch, fx - 150, HY + (done ? 10 : 50));
      person(c, 1, { ...HUSSAR, turn: 0.8, expr: done ? 'proud' : 'deadpan', h: 560, ...kp, pose: { ...kp.pose, lean: done ? 0.05 : 0.45, armL: done ? [2.6, 0.4] : [0.75 + Math.sin(lt * 9) * 0.15, 0.2], armR: done ? [0.9, 0.3] : [0.65 - Math.sin(lt * 9) * 0.15, 0.3] } });
      if (done && lt < 2.5) emote(c, fx, fy - 260, '!', seg(lt, 2.2, 2.35), 0.8);
      snow(c, t, 0.35, { seed: 14 });
    }, { bg: (c, t) => winterSky(c, t, 'dusk'), cam: (lt, t) => handheld(camMove(camAt(560, 1300, 1.0), camAt(520, 1450, 1.18), lt / 3.4), t, 2), in: ['whip', 0.3], dir: 1,
      over: (c, t) => badge(c, 'LEGEND SAYS', t, b.s7 + 0.1, T('cloth') + 0.3, 300, PAL.plum) });
    sfx(b.s7 + 0.6, 'rip', 0.4); sfx(b.s7 + 2.2, 'pop', 0.5);

    // ---- 8: the signature shot: socked horses tiptoe in slow motion past the frozen fleet, riders shushing
    shot(b.s8, b.s9, (c, t, lt) => {
      iceField(c, t, { y0: 1040, seed: 12, drifts: 6 });
      fleetRow(c, t, 1060, 4, 120, 300, 420, 60); depthHaze(c, 900, 1120, '210,214,232', 0.3);
      const sl = t * 0.45;
      for (const [x, y, s, ph] of [[220, 1330, 0.55, 0.4], [700, 1420, 0.65, 0.1], [380, 1880, 1.05, 0.7]]) mount(c, sl + ph, x + lt * 45, y, s, { gait: 'tiptoe', socks: true, expr: 'sneaky', rexpr: 'scheming', rpose: { armR: [2.4, 2.3], lean: 0.2 }, seed: ph * 10 });
      for (let i = 0; i < 3; i++) { const pp = (lt * 0.9 + i * 0.33) % 1; c.beginPath(); c.arc(980 + i * 15, 1790 - pp * 160, 6 + pp * 12, 0, TAU); c.fillStyle = `rgba(255,255,255,${0.6 * (1 - pp)})`; c.fill(); }
      snow(c, t, 0.25, { seed: 8 });
    }, { bg: (c, t) => winterSky(c, t, 'dusk'), cam: lt => camMove(camAt(460, 1160, 1.0, { ay: 0.55 }), camAt(640, 1180, 1.06, { ay: 0.55 }), lt / 2.5), in: ['cut', 0], vignette: 0.12 });

    // ---- 9: captain's cabin (perspective room), lantern; KNOCK-KNOCK, he bolts upright (LEGEND SAYS)
    {
      const vp = [540, 940], rect = [150, 640, 930, 1400];
      shot(b.s9, b.s10, (c, t, lt) => {
        const R = cabinSet(c, t, vp, rect, 4);
        // porthole in the back wall with frost; the fist knocks from outside
        c.beginPath(); c.arc(540, 800, 130, 0, TAU); fillStroke(c, 1, '#7ab0d0', 12);
        const kn = (lt > 1.0 && lt < 1.12) || (lt > 1.32 && lt < 1.44);
        c.save(); c.beginPath(); c.arc(540, 800, 118, 0, TAU); c.clip(); c.fillStyle = '#c9e4f1'; c.fillRect(380, 650, 320, 300);
        glove(c, 560 + (kn ? 40 : 0), 800, 1.3, Math.PI * 0.95); c.restore();
        icicles(c, 440, 640, 700, 5, 6, 40); c.beginPath(); c.arc(540, 800, 130, 0, TAU); stroke(c, 1, 12, '#5a4632');
        const up = spring(lt, 1.55, 2.2, 6), ang = lerp(-1.5, 0, clamp(up));
        // bunk and captain lying, pivoting to upright
        c.beginPath(); c.roundRect(250, 1250, 640, 120, 18); fillStroke(c, 1, '#6a4a32', 7);
        c.save(); c.translate(400, 1240); c.rotate(ang * 0.0); c.restore();
        c.save(); c.translate(860, 1360); c.rotate(lt < 1.55 ? -1.5 : ang); c.translate(-860, -1360);
        person(c, 1, { ...CAPTAIN, hat: 'coif', turn: 1, expr: lt < 1.5 ? 'proud' : 'gasp', h: 640, x: 860, y: 1360, flip: true, pose: { armL: [0.3, -0.2], armR: [lt < 1.55 ? 0.3 : 2.6, 0.4] } }); c.restore();
        c.beginPath(); c.roundRect(250, 1330, 640, 60, 10); fillStroke(c, 1, '#c8323a', 6);
        if (lt < 1.5) emote(c, 700, 1000, 'zzz', 1, 1.0); else emote(c, 620, 700, '!', seg(lt, 1.55, 1.75), 1.0);
        pool(c, 540, 700 + Math.sin(t * 3) * 3, 560 * flicker(t), '255,200,120', 0.55); c.beginPath(); c.moveTo(540, 620); c.lineTo(540, 700); stroke(c, 1, 4); c.beginPath(); c.roundRect(510, 700, 60, 70, 14); fillStroke(c, 1, '#e8a33d', 5);
        darkness(c, [{ x: 540, y: 900, r: 1100, soft: 0.8 }], 0.28, '#14102a'); grade(c, 'candle', 0.2);
        foreground(c, 'lampShade', -1, { x: 30, y: 1750, s: 0.7, col: '#120f1c' });
      }, { bg: () => {}, cam: (lt, t) => lt > 1.5 ? kick(camAt(540, 960, 1.04), t, b.s9 + 1.55, 14) : camMove(camAt(540, 980, 1.0), camAt(540, 940, 1.1), lt / 1.5), in: ['whip', 0.3], dir: -1, vignette: 0.4, over: (c, t) => badge(c, 'LEGEND SAYS', t, 22.7, T('cavalry') - 0.1, 400, PAL.plum) });
      sfx(b.s9 + 1.0, 'clonk', 0.8); sfx(b.s9 + 1.32, 'clonk', 0.8); sfx(b.s9 + 1.55, 'boing', 0.6);
    }

    // ---- 10: looking up a towering hull: sailors in nightcaps gape over the rail; a hussar tips his shako; a horse nibbles a rope
    shot(b.s10, b.s11, (c, t, lt) => {
      iceField(c, t, { y0: 960, seed: 51, drifts: 6 });
      manOfWar(c, t, 600, 1290, 1500, { winter: true, frozen: true, flag: 'dutch', seed: 9, crew: (cc, o) => railCrew(cc, t, o.rail[0] + 120, o.rail[0] + 900, o.deckY - 10, { n: 5, s: 1.15, snow: true, seed: 3, cols: ['#f6f2ea', '#efe9dc', '#f6f2ea', '#e9e2d2', '#f6f2ea'], hats: ['round', null, 'round', null, 'round'],
        react: i => [{ expr: 'gasp', pose: 'point', look: [0.2, 0.8] }, { expr: 'shocked', pose: 'lean', look: [0, 0.9] }, { expr: lt > 0.8 ? 'panic' : 'deadpan', pose: 'scratch', look: [0.1, 0.8] }, { expr: 'gasp', pose: 'shout', look: [-0.2, 0.8] }, { expr: 'deadpan', pose: 'scope', look: [0, 0.8] }][i] }) });
      const tip = Math.sin(clamp((lt - 0.5) / 0.7) * Math.PI);
      mount(c, t, 280, 1860, 1.0, { gait: 'stand', expr: 'smug', rexpr: 'smug', rpose: { armR: [1.4 + 1.3 * tip, 1.0 - 0.6 * tip] } });
      const sway = Math.sin(t * 8) * 8;
      c.beginPath(); c.moveTo(1000, 1080); c.quadraticCurveTo(1010 + sway, 1300, 990 + sway, 1515); stroke(c, 1, 14, '#8a6a46');
      steed(c, t, 760, 1830, 1.0, { gait: 'stand', expr: 'happy', neck: 0.25, headTilt: 0.2, shabraque: '#26357a', breath: true });
      emote(c, 600, 640, '!', seg(lt, 0.35, 0.6) * (lt < 1.6 ? 1 : 0));
      snow(c, t, 0.3, { seed: 2 });
    }, { bg: (c, t) => winterSky(c, t, 'morning'), cam: lt => camMove(camAt(560, 1080, 1.0, { ay: 0.5 }), camAt(560, 1160, 1.06, { ay: 0.5 }), lt / 2.1), in: ['whip', 0.3], dir: 1 });
    sfx(b.s10 + 0.45, 'pop', 0.6); sfx(b.s10 + 1.2, 'tick', 0.4);

    // ---- 11a: HELD BREATH, freeze on deck: a cannon at a horse's nose; hard push to the cannon
    shot(b.s11, b.s11b, (c, t, lt) => {
      bayFar(c, t, 720, { glitter: 0, seed: 3 }); deck(c, 1100, 540, { drifts: [[80, 1180, 250], [1000, 1700, 300]] });
      c.save(); c.translate(1260, 0); c.scale(-1, 1); steed(c, t, 0, 2050, 2.1, { gait: 'stand', expr: 'confused', gaze: [0.8, 0.2], neck: 0.15, shabraque: '#26357a' }); c.restore();
      frostCannon(c, 60, 1420, 1.9, { seed: 7, plug: false });
      emote(c, 560, 640, '?', 1);
      darkness(c, [{ x: 540, y: 1100, r: 1000, soft: 0.9 }], 0.2, '#0a1030');
    }, { bg: (c, t) => winterSky(c, t, 'overcast'), cam: lt => camMove(camAt(540, 1040, 1.0), camAt(690, 1220, 1.9), lt / 2.1, ease.io), in: ['cut', 0], time: freeze(0.05), vignette: 0.4 });
    sfx(b.s11 + 0.02, 'rewind', 0.5);

    // ---- 11b: XCU cannon mouth, icicle plug; a Dutch hand puts a hat over it. SHOTS FIRED: 0
    shot(b.s11b, b.s12, (c, t, lt) => {
      c.fillStyle = '#4b3526'; c.fillRect(-100, 0, 1300, 2000);
      c.save(); c.translate(560, 900); c.beginPath(); c.arc(0, 0, 420, 0, TAU); fillStroke(c, 1, '#3b3e47', 12); c.beginPath(); c.arc(0, 0, 330, 0, TAU); fillStroke(c, 1, '#4a4e59', 8);
      c.beginPath(); c.arc(0, 0, 220, 0, TAU); fillStroke(c, 1, '#0d0e14', 8);
      c.beginPath(); c.moveTo(-210, -60); c.lineTo(190, -30); c.lineTo(120, 70); c.lineTo(-30, 190); c.lineTo(-150, 90); c.closePath(); fillStroke(c, 1, '#dff3fb', 7);
      frostFur(c, -420, -330, 840, 300, 3, 22); frostFur(c, -420, 250, 840, 300, 4, 22); c.restore();
      icicles(c, 220, 880, 640, 6, 12, 120);
      const hd = seg(lt, 0.8, 1.4), hx = lerp(1300, 560, ease.out(hd)), hy = lerp(300, 780, ease.in(hd)) - 30 * Math.sin(hd * Math.PI);
      glove(c, hx + 150, hy - 120, 1.5, -0.2, '#e0b890');
      c.save(); c.translate(hx, hy); c.rotate(lerp(0.3, -0.05, hd)); hat(c, 1, 130, 'bicorne', '#222'); c.restore();
      if (lt > 1.4) { impactRings(c, 560, 950, (lt - 1.4) / 0.6); emote(c, 760, 600, 'sweat', seg(lt, 1.5, 1.7)); }
    }, { bg: () => {}, cam: lt => camMove(camAt(560, 940, 1.0), camAt(560, 940, 1.1), lt / 1.8), in: ['flash', 0.25], flashCol: '#dff3fb', over: (c, t) => { if (t > b.s11b + 1.3 && t < b.s12 + 0.3) stampText(c, 1, 540, 380, 'SHOTS FIRED: 0', Math.min(1, (t - b.s11b - 1.3) / 0.6), PAL.coral, -0.05); } });
    sfx(b.s11b + 0.05, 'ding', 0.4); sfx(b.s11b + 1.35, 'clonk', 0.8); sfx(b.s11b + 1.4, 'stamp', 0.6);

    // ---- 12a: council room (perspective), the official flees with a suitcase, his wig falls off
    {
      const vp = [560, 880], rect = [230, 600, 850, 1260];
      shot(b.s12, b.s12b, (c, t, lt) => {
        const R = room(c, { wall: '#c9b48a', side: '#b8a278', floor: 'tiles', floorCol: '#e8e0cc', floorCol2: '#3a3a48', ceil: 'beams', ceilCol: '#8a6a4a', wainscot: '#8a2f3a', items: ['curtain', 'window', 'curtain'], left: ['portrait'], right: ['door'], doorOpen: true, vp, rect, seed: 6, t });
        // the back door (open, dark) on the right
        const q = seg(lt, 0.2, 1.7), d = lerp(0.75, 0.04, ease.in(q)), fy = R.floorY(d), sc = R.scaleAt(d) / R.scaleAt(0.75);
        const px = lerp(380, 700, ease.io(q)), kn = knockOff(lt, 0.9, 1.0, 360);
        castShadow(c, cc => person(cc, 1, { ...OFFICIAL, hat: null, back: true, h: 700 * sc, x: px, y: fy }), px, fy, { dir: -1, len: 0.4, a: 0.3 });
        person(c, 1, { ...OFFICIAL, hat: lt < 0.9 ? 'wig' : null, back: true, expr: 'panic', h: 700 * sc, x: px, y: fy, pose: { armR: [0.5, 0.2], armL: [2.2, 1.4], legL: [Math.sin(lt * 18) * 0.6, 0.3], legR: [-Math.sin(lt * 18) * 0.6, 0.3], lean: 0.12 } });
        const hh = headOf({ ...OFFICIAL, h: 700 * sc, x: px, y: fy });
        if (lt >= 0.9) { c.save(); c.translate(hh.x + kn.x * sc - (lt - 0.9) * 90, hh.y + (lt < 1.9 ? kn.y * sc : 0) + (lt > 1.9 ? 0 : 0)); c.rotate(kn.rot * 0.6); hat(c, 1, hh.r, 'wig', '#fff'); c.restore(); }
        c.save(); c.translate(px - 80 * sc, fy - 350 * sc); c.beginPath(); c.roundRect(-70 * sc, 0, 140 * sc, 100 * sc, 10); fillStroke(c, 1, '#7a4a2a', 6); c.restore();
        // background life: clerks at a desk, a dog scratching
        for (const [x, e] of [[360, 'neutral'], [470, 'gasp']]) person(c, 1, { ...CLERK, turn: 0.4, flip: x > 400, expr: e, h: 250, x, y: R.floorY(0.18), pose: { armR: [1.2 + Math.sin(t * 8 + x) * 0.3, 0.5] } });
        c.save(); c.translate(660, R.floorY(0.3)); c.beginPath(); c.ellipse(0, -26, 54, 28, 0, 0, TAU); fillStroke(c, 1, '#8a6a46', 5); c.beginPath(); c.arc(-52, -48, 22, 0, TAU); fillStroke(c, 1, '#8a6a46', 5); c.beginPath(); c.moveTo(-60 + Math.sin(t * 20) * 14, -30); c.lineTo(-30, 10); stroke(c, 1, 6, '#8a6a46'); c.restore();
        // clerk in the foreground, back to the camera, watching
        person(c, 1, { ...CLERK, back: true, h: 900, x: 110, y: 2100, expr: 'shocked', pose: { armL: [0.5, -0.4], armR: [2.1, 1.0] } });
        pool(c, 700, 820, 600, '255,214,150', 0.35); if (lt > 1.9) emote(c, 540, 460, '?', seg(lt, 1.9, 2.1));
        grade(c, 'candle', 0.15);
      }, { bg: () => {}, cam: (lt, t) => camMove(camAt(540, 1000, 1.0), camAt(640, 880, 1.25), lt / 2.1), in: ['ink', 0.3], vignette: 0.35, over: () => {} });
      sfx(b.s12 + 0.25, 'whoosh', 0.4); sfx(b.s12 + 1.0, 'boing', 0.5);
    }

    // ---- 12b: the order on paper; the clerk stamps; DO NOT RESIST (PARAPHRASED ORDER)
    shot(b.s12b, b.s13b, (c, t, lt) => {
      c.fillStyle = '#4a3426'; c.fillRect(-100, 0, 1300, 2000);
      c.fillStyle = '#6a4a32'; c.fillRect(-100, 1100, 1300, 900);
      pool(c, 400, 600, 700, '255,200,120', 0.45 * flicker(t, 2));
      const hold = ease.out(seg(lt, 0, 0.5)), st = seg(lt, 2.0, 2.2);
      c.save(); c.translate(540, 1000 + (1 - hold) * 400); c.rotate(-0.04);
      paper(c, 0, 0, 720, 900, ['IN THE NAME OF', 'THE STATES:', 'DO NOT', 'RESIST'], { fs: 72 }); if (lt > 2.0) { const k = Math.min(1, (lt - 2.0) / 0.25); c.save(); c.translate(220, 340); c.scale(k, k); c.beginPath(); c.arc(0, 0, 70, 0, TAU); fillStroke(c, 1, '#a8232e', 6); c.beginPath(); c.arc(0, 0, 44, 0, TAU); stroke(c, 1, 5, '#7a1820'); c.restore(); } c.restore();
      person(c, 1, { ...OFFICIAL, hat: 'wig', turn: 0.8, expr: 'sheepish', h: 760, x: 910, y: 1840, pose: { armL: [1.4, 0.4], armR: [1.9, 0.5] } });
      person(c, 1, { ...CLERK, turn: 0.8, flip: true, expr: 'deadpan', h: 700, x: 170, y: 1860, pose: { armR: [1.5 + 0.7 * Math.sin(Math.min(1, st) * Math.PI), 0.2], lean: 0.1 } });
      candleFlame(c, 880, 700, t); foreground(c, 'bottle', -1, { x: 40, y: 1980, s: 0.8, col: '#1a1214' });
    }, { bg: () => {}, cam: lt => camMove(camAt(540, 960, 1.0), camAt(540, 940, 1.12), lt / (b.s13b - b.s12b)), in: ['whip', 0.3], dir: 1, vignette: 0.4, over: (c, t) => badge(c, 'PARAPHRASED ORDER', t, T('not', 33) - 0.2, T('not', 33) + 1.6, 330, PAL.plum) });
    sfx(b.s12b + 0.1, 'whoosh', 0.4); sfx(b.s12b + 2.05, 'stamp', 0.8);

    // ---- 13b: historians argue (study room, two sides of the desk)
    {
      const vp = [540, 860], rect = [240, 620, 840, 1250];
      shot(b.s13b, b.s13c, (c, t, lt) => {
        room(c, { wall: '#6b4a5a', side: '#5d4050', floor: 'carpet', floorCol: '#7a2f3a', ceil: 'plain', ceilCol: '#3e2e36', wainscot: '#3a2a22', items: ['shelf', 'window', 'shelf'], left: ['shelf'], right: ['clock'], lamp: true, vp, rect, seed: 5, t });
        duo(c, t, { a: HISTORIAN, b: { ...HISTORIAN, tint: { torso: '#2a9d8f', sash: '#e8a33d' }, skin: 3, hairCol: 4 }, kind: 'argue', x: 540, y: 1630, gap: 460, h: 880, seed: 3 });
        paper(c, 540 + Math.sin(t * 3) * 6, 1000 + (lt * 40) % 6, 360, 260, ['1795?'], { fs: 90, rot: -0.1 });
        pool(c, 540, 700, 600, '255,214,150', 0.35); foreground(c, 'chairBack', -1, { x: 60, y: 1900, s: 1.0 }); grade(c, 'candle', 0.12);
      }, { bg: () => {}, cam: lt => camMove(camAt(540, 1040, 1.1), camAt(560, 1020, 1.0), lt / 1.8), in: ['whip', 0.3], dir: -1, vignette: 0.35 });
      sfx(b.s13b + 0.3, 'whoosh', 0.3);
    }

    // ---- 13c: a few hussars sneak across the ice and walk up a ship's gangway, hats raised; the army waits far behind (ACCOUNTS VARY)
    {
      const D = b.s14 - b.s13c;
      shot(b.s13c, b.s14, (c, t, lt) => {
        ridge(c, -50, 1130, 800, 22, '#d5e5f0', 9); iceGround(c, 880, t, { glitter: 30, cracks: 4, seed: 33 });
        // the army waits: a tiny dark line of horsemen far behind, one horse waving them on
        for (let i = 0; i < 12; i++) mount(c, t + i * 0.3, 40 + i * 34, 860 + (i % 2) * 6, 0.075, { gait: 'stand', breath: false });
        manOfWar(c, t, 1000, 1210, 820, { winter: true, frozen: true, flag: 'dutch', seed: 6, crew: (cc, o) => railCrew(cc, t, o.rail[0] + 60, o.rail[0] + 420, o.deckY - 8, { n: 3, s: 0.8, snow: true, seed: 12, react: i => ({ expr: ['gasp', 'shocked', 'deadpan'][i], pose: ['lean', 'point', 'scope'][i], look: [-0.7, 0.4] }) }) });
        // gangway from the ice up to the deck
        c.save(); c.translate(330, 1300); c.rotate(-0.34); c.beginPath(); c.roundRect(0, -22, 620, 40, 8); fillStroke(c, 1, '#a8793a', 6); c.restore();
        // sailors on deck watch politely
        // three hussars sneak in a row, then climb
        for (let i = 0; i < 3; i++) {
          const q = clamp((lt - i * 0.35) / (D - 1.2)), ix = lerp(-120, 330, ease.out(clamp(q * 1.6))), climb = clamp((q - 0.6) / 0.4);
          const x = ix + climb * 560 * 0.94 * 0.9, y = lerp(1340 + i * 18, 1250 - 0.34 * 0 + 0, 0) - climb * 330 + i * 6 * (1 - climb), s = 0.9 - i * 0.04;
          castShadow(c, cc => person(cc, 1, { ...HUSSAR, turn: 1, h: 400 * s, x, y }), x, y + 4, { dir: -1, len: 0.3, a: 0.2 });
          const tip = lt > D - 1.5 ? Math.sin(clamp((lt - (D - 1.5) - i * 0.15) / 0.5) * Math.PI) : 0;
          person(c, 1, { ...HUSSAR, turn: 1, expr: climb > 0 ? 'smug' : 'sheepish', h: 400 * s, x, y, ...place(act('sneak', t * 1.2 + i, i), x, y), pose: { ...act('sneak', t * 1.2 + i, i).pose, ...(tip > 0 ? { armR: [2.7 * tip + 0.3, 0.6] } : {}) } });
          if (i === 0 && lt > 0.3 && lt < 1.4) emote(c, x, y - 440, '?', 1, 0.8);
        }
        snow(c, t, 0.3, { seed: 12 });
      }, { bg: (c, t) => winterSky(c, t, 'pale'), cam: lt => camMove(camAt(520, 1030, 1.0), camAt(600, 1100, 1.12), lt / D), in: ['ink', 0.3], vignette: 0.2,
        over: (c, t) => badge(c, 'ACCOUNTS VARY', t, T('accounts'), b.s14 - 0.1, 360, PAL.plum) });
      sfx(b.s13c + 0.2, 'tick', 0.3); sfx(b.s13c + 3.4, 'pop', 0.4); sfx(T('accounts'), 'pop', 0.5);
    }

    // ---- 14a: days later, on deck at sunset: the crews face us and raise right hands while a French officer reads the
    //          orders; the Dutch flag stays up (FACTS: the flag was kept)
    shot(b.s14, b.s14b, (c, t, lt) => {
      bayFar(c, t, 860, { glitter: 6, seed: 20 });
      c.beginPath(); c.moveTo(640, -200); c.lineTo(640, 1400); stroke(c, 1, 50); stroke(c, 1, 34, '#7a5a3e');
      for (const s of [-1, 1]) { c.beginPath(); c.moveTo(640 + s * 30, 1300); c.lineTo(640 + s * 520, -100); stroke(c, 1, 8, '#5a4632'); }
      dutchFlag(c, 1, 646, 180, 300, t, false, false);
      deck(c, 1300, 540, { drifts: [[60, 1380, 220], [900, 1420, 260]] });
      const crew = [[380, SAILOR, 0.25], [560, TALL, 0.45], [740, SHORT, 0.65], [910, SAILOR, 0.85], [230, SHORT, 1.05]];
      for (const [x, sp, d] of crew) { const up = ease.out(seg(lt, 1.0 + d, 1.4 + d)); person(c, 1, { ...sp, skin: Math.round(x / 200) % 4, turn: 0, h: 560, x, y: 1560, expr: up > 0.5 ? 'deadpan' : 'neutral', pose: { armR: [lerp(0.2, 2.9, up), 0.1], armL: [0.2, -0.2] } }); }
      const paperUp = ease.out(seg(lt, 0.1, 0.6));
      person(c, 1, { ...OFFICER, hat: 'bicorne', turn: 0.7, expr: 'proud', h: 960, x: 170, y: 2050, pose: { armL: [1.4 * paperUp, 0.6], armR: [1.5 * paperUp, 0.5], lean: -0.04 } });
      if (paperUp > 0.2) { c.save(); c.translate(330, 1320 - 30 * paperUp); c.rotate(-0.12); c.beginPath(); c.roundRect(-70, -110, 150, 210, 8); fillStroke(c, 1, '#f4ecd6', 5); for (let i = 0; i < 6; i++) { c.beginPath(); c.moveTo(-45, -70 + i * 30); c.lineTo(50, -70 + i * 30); stroke(c, 1, 3, 'rgba(31,35,64,0.5)'); } c.restore(); }
      rail(c, 1700, { seed: 14, col: '#4a3526' });
      snow(c, t, 0.3, { seed: 15 });
    }, { bg: (c, t) => backdrop(c, 'sunset', t, { cols: ['#26357a', '#5a4a8a', '#d0563a', '#f2a24a', '#ffd98a'], x: 540, y: 1000 }), cam: lt => camMove(camAt(540, 1180, 1.0, { ay: 0.55 }), camAt(560, 1100, 1.08, { ay: 0.5 }), lt / 4.2), in: ['iris', 0.4] });
    sfx(b.s14 + 0.3, 'whoosh', 0.3); sfx(b.s14 + 1.3, 'pop', 0.3); sfx(b.s14 + 2.8, 'horn', 0.4);

    // ---- 14b: sunburst hero shot: the hussar rides up the gangplank, the horse slides, recovers with dignity (ONLY KNOWN CASE)
    shot(b.s14b, b.s14c, (c, t, lt) => {
      manOfWar(c, t, 930, 1010, 620, { winter: true, frozen: true, flag: 'dutch', seed: 4 });
      c.save(); c.translate(540, 1560); c.rotate(-0.22);
      c.beginPath(); c.roundRect(-780, -30, 1560, 74, 12); fillStroke(c, 1, '#a8793a', 7); for (let i = -7; i < 8; i++) { c.beginPath(); c.moveTo(i * 105, -26); c.lineTo(i * 105, 40); stroke(c, 1, 5, '#6e4a2c'); }
      const wx = lerp(-560, 170, ease.io(seg(lt, 0, 3.2))), slide = Math.sin(seg(lt, 1.0, 2.0) * Math.PI);
      c.save(); c.translate(wx, -30); c.rotate(slide * 0.28 * Math.sin(lt * 18)); const dg = seg(lt, 2.0, 2.6);
      mount(c, t, 0, 0, 0.8, { gait: slide > 0.05 ? 'stand' : 'walk', expr: slide > 0.05 ? 'panic' : 'smug', rear: slide * 0.28, sweat: slide > 0.05, rexpr: slide > 0.05 ? 'panic' : 'proud', rpose: { armR: [slide > 0.05 ? 2.8 : 1.4, 0.3], lean: slide > 0.05 ? -0.2 : 0.12 + 0.1 * dg } });
      c.restore(); c.restore();
      if (slide > 0.05) { debris(c, 540, 1500, seg(lt, 1.0, 2.0), { n: 10, cols: ['#fff'], spread: 2.5, seed: 3 }); emote(c, 700, 470, 'sweat', 1); }
    }, { bg: (c, t) => winterSky(c, t, 'golden'), cam: lt => camMove(camAt(540, 1150, 1.0, { ay: 0.5 }), camAt(480, 1050, 1.15, { ay: 0.45 }), lt / 4.0), in: ['flash', 0.3], over: (c, t) => badge(c, 'THE ONLY KNOWN CASE', t, T('only', 47) + 0.1, T('fleet', 50) + 0.6, 360, PAL.coral) });
    sfx(b.s14b + 0.1, 'cheer', 0.4); sfx(b.s14b + 1.2, 'skid', 0.7); sfx(b.s14b + 1.5, 'boing', 0.5);

    // ---- 14c: not by cannon: the icy cannon, plug and all
    shot(b.s14c, b.s14d, (c, t, lt) => {
      bayFar(c, t, 760, { glitter: 0, seed: 5 }); deck(c, 1060, 540, {});
      frostCannon(c, 40, 1420, 1.95, { seed: 9, plug: true });
      c.save(); c.translate(560, 1700); c.rotate(0.1); c.beginPath(); c.roundRect(-70, -70, 140, 90, 18); fillStroke(c, 1, '#4a4e59', 5); c.restore();
      const f = ((t - b.s14c) * 3) % 1; for (let i = 0; i < 3; i++) { c.beginPath(); c.arc(900 + i * 20, 1250 - f * 140 - i * 20, 20 + i * 8, 0, TAU); c.fillStyle = 'rgba(255,255,255,0.55)'; c.fill(); }
      c.save(); c.translate(860, 1420); c.scale(1.4, 1.4); c.beginPath(); c.moveTo(0, 0); c.lineTo(0, -60); stroke(c, 1, 6, '#4a3a2a'); c.beginPath(); c.arc(0, -66, 10, 0, TAU); fillStroke(c, 1, '#bfe6f6', 3); c.restore();
    }, { bg: (c, t) => winterSky(c, t, 'snow'), cam: lt => camMove(camAt(540, 1050, 1.0), camAt(760, 1200, 1.35), lt / 1.7), in: ['whip', 0.3], dir: -1, vignette: 0.35 });
    sfx(b.s14c + 0.6, 'tick', 0.5);

    // ---- 14d: by cold: a cannon frozen solid, growing an icicle beard and a frosty hat (new gag, no face repeat)
    shot(b.s14d, b.s15, (c, t, lt) => {
      const shiver = Math.sin(t * 60) * 3 * (lt < 1.6 ? 1 : 0), grow = ease.out(seg(lt, 0.2, 1.8));
      bayFar(c, t, 800, { glitter: 0, seed: 7 }); deck(c, 1180, 540, { drifts: [[40, 1260, 240]] });
      c.save(); c.translate(shiver, 0);
      frostCannon(c, 120, 1360, 1.7, { seed: 11, plug: false });
      // the beard: a long fringe of icicles under the muzzle, growing; a tiny hat on top of the barrel
      c.save(); c.translate(120, 1360); c.scale(1.7, 1.7); c.rotate(-0.06);
      for (let i = 0; i < 7; i++) { const x = 205 + i * 9, L = (30 + (i % 3) * 22) * grow + 4; c.beginPath(); c.moveTo(x - 6, 48); c.lineTo(x + 6, 48); c.lineTo(x, 48 + L); c.closePath(); fillStroke(c, 1, '#e6f5fb', 3); }
      c.save(); c.translate(120, -52); c.rotate(-0.12); hat(c, 1, 46, 'bicorne', '#222'); c.restore();
      c.restore();
      // the touch-hole shows a droplet that freezes
      c.save(); c.translate(120 + 1.7 * 5, 1360 - 1.7 * 88); c.beginPath(); c.arc(0, 0, 9 + 4 * seg(lt, 0.6, 1.6), 0, TAU); fillStroke(c, 1, '#bfe6f6', 3); c.restore();
      c.restore();
      // snow gathers on the barrel; a tiny sailor tiptoes past with a shawl
      const wx = lerp(1250, -200, seg(lt, 0.3, 3.2));
      person(c, 1, { ...SHORT, turn: 1, flip: true, expr: 'sheepish', h: 360, x: wx, y: 1700, pose: { armL: [0.9, -1.4], armR: [0.9, -1.4], lean: 0.06 } });
      snow(c, t, 0.7, { seed: 22 });
    }, { bg: (c, t) => winterSky(c, t, 'steel'), cam: lt => camMove(camAt(560, 1060, 1.05), camAt(420, 1300, 1.75), lt / 2.1, ease.io), in: ['cut', 0], vignette: 0.3 });
    sfx(b.s14d + 0.2, 'tick', 0.5); sfx(b.s14d + 0.9, 'clink', 0.4);

    // ---- 15: loop: the frame-0 gallop in slow motion, socks on, snow curling past towering ships; the year lands
    shot(b.s15, E, (c, t, lt) => {
      iceField(c, t, { y0: 1000, seed: 6, drifts: 7 });
      manOfWar(c, t, 820, 1040, 900, { winter: true, frozen: true, flag: 'dutch', seed: 2, crew: (cc, o) => railCrew(cc, t, o.rail[0] + 100, o.rail[0] + 460, o.deckY - 8, { n: 3, s: 0.85, snow: true, seed: 21, react: i => ({ expr: ['gasp', 'shocked', 'gasp'][i], pose: ['point', 'lean', 'shout'][i], look: [-0.6, 0.6] }) }) });
      manOfWar(c, t, 100, 1020, 520, { winter: true, frozen: true, flag: 'dutch', seed: 7 });
      depthHaze(c, 900, 1150, '236,228,232', 0.25);
      const sm = slowmo(0.4, 0.22, 99)(lt), hx = 470 + sm * 30, hy = 1800;
      hoofSpray(c, sm, hx - 150, hy, { dir: 1, n: 18, seed: 5 });
      mount(c, sm * 0.9, hx, hy, 1.45, { socks: true, expr: 'determined', rexpr: 'proud', rpose: { lean: 0.2 } });
      for (let i = 0; i < 40; i++) { const r = rng(i + 3), x = (r() * 1200 + sm * 120 * (1 + r())) % 1180 - 50, y = (r() * 1900 + t * 50) % 1900; c.beginPath(); c.arc(x + Math.sin(t + i) * 20, y, 3 + r() * 5, 0, TAU); c.fillStyle = 'rgba(255,255,255,0.85)'; c.fill(); }
    }, { bg: (c, t) => backdrop(c, 'dawn', t, { cols: ['#7fa8d6', '#e6b9c9', '#f6c99a', '#ffe3b0'], x: 360, y: 980 }), cam: lt => camMove(camAt(560, 1160, 1.12, { ay: 0.5 }), camAt(540, 1060, 1.0, { ay: 0.5 }), lt / 6), in: ['iris', 0.5], over: (c, t) => { const k = seg(t, T('captured', 58) - 0.1, T('captured', 58) + 0.5); if (k > 0) { c.save(); c.translate(840, 260); c.scale(0.7, 0.7); stampText(c, 1.0, 0, 0, '1795', k, PAL.coral, -0.05); c.restore(); } } });
    sfx(b.s15 + 0.3, 'drum', 0.4); sfx(T('captured', 58), 'stamp', 0.8);
    return E;
  },
});

function candleFlame(c, x, y, t) {
  c.beginPath(); c.roundRect(x - 18, y, 36, 130, 8); fillStroke(c, 1, '#fffaf0', 5);
  c.beginPath(); c.ellipse(x, y - 18 + Math.sin(t * 15) * 3, 13, 26, 0, 0, TAU); fillStroke(c, 1, '#f6b43d', 4); pool(c, x, y - 10, 280, '255,200,120', 0.4);
}
