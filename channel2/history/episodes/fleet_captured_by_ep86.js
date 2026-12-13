// The Fleet Captured by Cavalry (1795), ep86. Plan: channel2/stories/fleet_captured_by_ep86/SCRIPT_STORYBOARD.md,
// facts: FACTS_fleet_captured_by_ep86.md. Direction rules: STYLE_GUIDE section 9 (1-20).
import { INK, PAL, LINE, stroke, fillStroke, rng } from '../engine/style.js';
import { person, hat } from '../engine/character.js';
import { sea, land, coast } from '../engine/map.js';
import { clamp, lerp, ease, seg, pop, burst, stampText, dust } from '../engine/kit.js';
import { episode } from '../engine/episode.js';
import { backdrop, camOn, camAt, camMove, handheld, dutch, kick, headOf, act, place, anticip, crowd, emote, debris, smoke, snow, impactRings, freeze, slowmo, crashZoom, duo, blend } from '../engine/direction.js';
import { spring, squash, knockOff, impactFrame, focusLines, steps, motionArcs } from '../engine/motion.js';
import { room, foreground } from '../engine/interiors.js';
import { darkness, pool, shaft, grade, silhouette, castShadow, flicker, depthHaze, fogBand, contact } from '../engine/light.js';
import { horse, tricolour } from '../engine/pastry.js';
import { ridge } from '../engine/sets.js';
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
const badge = (c, text, t, a, b, y = 330, col = PAL.coral) => { if (t < a || t > b) return; const sc = Math.min(1, 1000 / (text.length * 56)); c.save(); c.translate(540, y); c.scale(sc, sc); stampText(c, 1, 0, 0, text, (t - a) / 1.0, col, -0.06); c.restore(); };
const iceSky = ['#9dc4e0', '#cfe3f0', '#f7e1c8', '#fbe9d0'];

// a hussar riding (horse faces right). y = ground under the hooves
function rider(c, x, y, s, t, o = {}) {
  horse(c, 1, x, y, s, { ph: o.still ? 0 : t * (o.speed || 1.9), rear: o.rear || 0, col: o.col, rider: (cc, sx, sy) => person(cc, 1, { ...HUSSAR, ...(o.spec || {}), turn: 0.7, expr: o.expr || 'proud', h: 340 * s, x: sx, y: sy + 110 * s, pose: { armL: [0.9, -0.5], armR: [1.0, -0.2], legL: [1.0, -0.9], legR: [0.8, -0.9], lean: o.lean ?? 0.1 } }) });
}
const dark = (c, x, y, s, t) => horse(c, 1, x, y, s, { ph: t * 1.9, rider: (cc, sx, sy) => person(cc, 1, { ...HUSSAR, turn: 1, h: 430 * s, x: sx, y: sy + 130 * s, pose: { armL: [0.9, -0.5], armR: [1.0, -0.2], legL: [1.0, -0.9], legR: [0.8, -0.9] } }) });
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
  for (const [x, s, yy] of [[220, 400, y + 24], [760, 470, y + 46], [980, 330, y + 12]]) iceShip(c, x, yy, s, t, { seed: x });
}
function cabinSet(c, t, vp, rect, seed = 1) {
  return room(c, { wall: '#7a5a3e', side: '#5d4330', floor: 'boards', floorCol: '#4a3426', ceil: 'beams', ceilCol: '#3a2a1e', wainscot: '#3a2a1e', items: ['shelf', 'window', 'shelf'], left: ['barrels'], right: ['chains'], vp, rect, seed, t, shafts: false });
}

export const { T, setup, duration, events, draw, overlayAt } = episode({
  key: /^(1795|fleet|frozen|cold|ice|shot|fled|resist|talked|swore|only|cannon|captured|brutal)$/i,
  overlayAt: 19.6,
  build: ({ T, shot, sfx, music, meter, words }) => {
    const E = words.at(-1).e + 1.2;
    const b = { s2: 3.6, s3: T('that') - 0.1, s4: T('dutch') - 0.1, s5: T('sat') - 0.1, s6: T('french', 10) - 0.1, s7: T('old') - 0.15, s8: T('creep') - 0.1, s9: T('legend') - 0.1, s10: T('cavalry'), s11: T('but') - 0.1, s11b: T('nobody') - 0.05, s12: T('the', 29) - 0.1, s12b: T('and', 30) - 0.1, s13: T('so') - 0.1, s13b: T('historians') - 0.1, s13c: T('one') - 0.1, s13d: T('accounts') - 0.1, s14: T('but', 44) - 0.1, s14b: T('it', 45) - 0.1, s14c: T('beaten') - 0.1, s14d: T('cold') - 0.4, s15: T('in', 56) - 0.1 };
    music(0, 'tense'); music(b.s3, 'playful'); music(b.s6, 'mystery'); music(b.s8, 'stop'); music(b.s9, 'playful'); music(b.s11, 'stop'); music(b.s11b, 'hit'); music(b.s12b, 'playful'); music(b.s14, 'playful'); music(b.s14b, 'playful');

    // ---- 1: LOW ANGLE gallop at camera, sailor drops his mug (frame 0 mid-action)
    shot(0, b.s2, (c, t, lt) => {
      ridge(c, -50, 1130, 960, 20, '#d5e5f0', 5); iceGround(c, 990, t, { glitter: 55, seed: 6 });
      iceShip(c, 800, 1010, 520, t, { seed: 2 }); iceShip(c, 120, 1020, 360, t);
      for (let i = 0; i < 14; i++) { const a = -Math.PI * (0.05 + 0.9 * (i / 13)), g = clamp((lt * 1.6 - 0.1) * (0.6 + (i % 3) * 0.25)), L = (260 + (i % 4) * 150) * g; c.beginPath(); c.moveTo(640, 1560); c.lineTo(640 + Math.cos(a) * L * 1.4, 1560 + Math.sin(a) * L * 0.25 + (i % 2) * 14); c.lineTo(640 + Math.cos(a + 0.12) * L * 1.9, 1560 + Math.sin(a) * L * 0.5); stroke(c, 1, 5, '#1f2340'); }
      const hx = 600 + Math.sin(t * 3.8) * 0 + lt * 18, hy = 1470 + Math.abs(Math.sin(t * 7.4)) * -34;
      spray(c, hx + 330, hy + 20, t, { s: 1.4, n: 26 }); spray(c, hx - 290, hy + 20, t, { seed: 3, dir: -0.6, n: 14 });
      rider(c, hx, hy, 2.05, t, { rear: 0.08, expr: 'proud', lean: 0.2 });
      // foreground sailor, back to us: raises a mug, drops it when the horse thunders in
      const drop = seg(lt, 0.7, 1.3), mx = 300 - lt * 8, my = lerp(1190, 1900, drop * drop);
      person(c, 1, { ...SAILOR, back: true, h: 900, ...place(drop > 0 ? { pose: { armR: [1.7 + drop * 0.8, 0.2], armL: [2.2, 0.6], lean: -0.1 * drop }, dx: 0, dy: 0 } : { pose: { armR: [2.6, 1.2], armL: [0.3, -0.3] }, dx: 0, dy: 0 }, 220, 1960) });
      if (lt < 1.7) mug(c, mx - 80, my, 1.4, lt * 5);
      emote(c, 250, 960, '!', seg(lt, 0.95, 1.2));
    }, { bg: (c, t) => backdrop(c, 'dawn', t, { cols: ['#7fa8d6', '#e6b9c9', '#f6c99a', '#ffe3b0'], x: 360, y: 980 }), cam: (lt, t) => handheld(camMove(camAt(560, 1180, 1.0, { ay: 0.5 }), camAt(600, 1020, 1.2, { ay: 0.5 }), lt / 3.6), t, 4), vignette: 0.2,
      over: (c, t) => { if (t < 1.2 || t > 3.5) return; c.save(); c.translate(230, 150); c.scale(0.42, 0.42); stampText(c, 1, 0, 0, 'JANUARY 1795', (t - 1.2) / 0.5, PAL.coral, -0.05); c.restore(); } });
    sfx(0.05, 'drum', 0.7); sfx(0.4, 'skid', 0.5); sfx(1.0, 'clink', 0.8);

    // ---- 2: wide bay, ships frozen in, sailor hacks ice with an oar, gulls skid, horsemen cross far away
    shot(b.s2, b.s3, (c, t, lt) => {
      bayFar(c, t, 900, { glitter: 40 });
      for (const [x, y, s, ph] of [[150, 940, 0.5, 0], [270, 960, 0.5, 0.3], [420, 950, 0.45, 0.6], [560, 965, 0.47, 0.9]]) rider(c, x + lt * 90, y, s, t + ph);
      for (let i = 0; i < 3; i++) gull(c, 200 + i * 300 + (lt * 140 * (i + 1)) % 220, 1260 + i * 70, 0.9, t + i, i % 2 ? -1 : 1);
      for (let i = 0; i < 6; i++) { const sx = ((i * 190 + 80) % 900) + 80, sy = 1000 + (i * 97) % 300; c.beginPath(); c.moveTo(sx, sy); c.lineTo(sx + 130, sy + 26); stroke(c, 1, 3, 'rgba(31,35,64,0.4)'); }
      const sw = Math.sin(t * 6); person(c, 1, { ...SAILOR, back: true, h: 1000, x: 330, y: 1860, pose: { armL: [2.3 + sw * 0.5, 0.6], armR: [2.2 + sw * 0.5, 0.6], lean: 0.12 * sw } });
      c.save(); c.translate(330, 1370); c.rotate(-0.5 + sw * 0.6); c.beginPath(); c.moveTo(0, -380); c.lineTo(0, 380); stroke(c, 1, 22); stroke(c, 1, 12, '#a8793a'); c.beginPath(); c.ellipse(0, 400, 40, 100, 0, 0, TAU); fillStroke(c, 1, '#a8793a', 6); c.restore();
      if (sw > 0.8) debris(c, 420, 1790, 0.3, { n: 6, cols: ['#f4fbff'], spread: 2, seed: Math.floor(t * 3) });
    }, { bg: (c, t) => backdrop(c, 'dawn', t, { cols: iceSky, x: 820, y: 880 }), cam: lt => camMove(camAt(640, 1000, 1.0), camAt(480, 1000, 1.05), lt / 2.7), in: ['cut', 0], over: (c, t) => snow(c, t, 0.5) });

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
      }, { bg: (c, t) => backdrop(c, 'sunburst', t, { cols: ['#8fc3dc', '#cfe6f2'], x: 540, y: 700, spin: 0.05 }), cam: (lt, t) => kick(camMove(camOn(P3, 'face', 0.95, { dy: 40 }), lt < 0.95 ? camOn(P3, 'face', 1.05, { dy: 40 }) : camOn(P3, 'bust', 0.8, { dy: 40 }), lt < 0.95 ? lt / 0.95 : 1), t, b.s3 + 0.95, 20), in: ['whip', 0.3], dir: -1 });
    }
    sfx(b.s3 + 0.02, 'whoosh', 0.6); sfx(b.s3 + 0.97, 'pop', 1); sfx(b.s3 + 1.1, 'clink', 0.9);

    // ---- 4: SHIP-BY-SHIP PAN along the frozen hulls; a sailor counts on his fingers, runs out, borrows a mate's hand (ABOUT 14)
    {
      const D4 = b.s5 - b.s4, cx4 = lt => lerp(560, 2480, ease.io(clamp(lt / D4)));
      shot(b.s4, b.s5, (c, t, lt) => {
        const cx = cx4(lt);
        ridge(c, -200, 3400, 900, 22, '#d5e5f0', 3); iceGround(c, 960, t, { glitter: 50, cracks: 8, seed: 14 });
        iceGround(c, 960, t, { glitter: 0, cracks: 0, top: 'rgba(0,0,0,0)', bot: '#b7d6e8' });
        for (let i = 0; i < 7; i++) iceShip(c, 330 + i * 330 + (i % 2) * 30, 1010 + (i % 2) * 14, 300 + (i % 3) * 30, t, { seed: i + 20 });
        for (let i = 0; i < 7; i++) iceShip(c, 170 + i * 380, 1150 + (i % 2) * 20, 470 + (i % 3) * 40, t, { seed: i + 40, flip: i % 2 === 1 });
        // sailors chipping at the nearest hulls with axes
        for (let i = 0; i < 6; i++) { const sw = Math.sin(t * 7 + i * 1.7); person(c, 1, { ...[SAILOR, TALL, SHORT][i % 3], turn: 0.8, flip: i % 2 === 1, h: 300, x: 330 + i * 430, y: 1330 + (i % 2) * 30, expr: 'neutral', pose: { armR: [2.3 + 0.5 * sw, 0.5], armL: [1.0, 0.3], lean: 0.1 * sw } }); }
        // two foreground sailors, backs to us, glued to the screen: the counter and the mate who lends a hand
        const n = Math.floor(clamp(lt / D4) * 14), fing = (Math.floor(lt * 5) % 2) * 0.2;
        const out = clamp(n - 10);       // after ten fingers: the mate's hand rises
        person(c, 1, { ...SAILOR, back: true, h: 1000, x: cx - 250, y: 2010, pose: { armR: [2.2 + fing, 0.6], armL: [out > 0 ? 2.4 : 0.3, 0.4], lean: 0.04 } });
        if (n < 11) emote(c, cx - 250, 960, '?', seg(lt, 0.2, 0.4) * (n < 10 ? 1 : 0)); else emote(c, cx - 250, 960, 'sweat', 1);
        person(c, 1, { ...TALL, back: true, h: 920, x: cx + 230, y: 2030, pose: { armR: [out > 0 ? 2.5 : 0.3, 0.2], armL: [0.3, -0.2] } });
        snow(c, t, 0.35, { seed: 5 });
      }, { bg: (c, t) => backdrop(c, 'dawn', t, { cols: ['#8fb8d6', '#cfe3f0', '#f7dcc0', '#fff0d6'], x: 700, y: 900 }), cam: lt => camAt(cx4(lt), 1040, 1.0), in: ['whip', 0.3], dir: 1,
        over: (c, t) => badge(c, 'ABOUT 14 WARSHIPS', t, T('about'), T('about') + 2.2, 330, PAL.navy) });
    }
    sfx(b.s4 + 0.03, 'whoosh', 0.6); for (let i = 0; i < 6; i++) sfx(b.s4 + 0.4 + i * 0.35, 'tick', 0.35); sfx(T('about'), 'stamp', 0.5);

    // ---- 5: INSIDE on deck, over-the-shoulder style: a sailor salutes an ice-furred cannon; frozen crew mate; push to the ridge
    shot(b.s5, b.s6, (c, t, lt) => {
      ridge(c, -50, 1130, 700, 24, '#c7d9e8', 8); iceGround(c, 740, t, { glitter: 30, cracks: 4 });
      iceShip(c, 880, 790, 360, t, { seed: 1 });
      // hussar specks arrive on the ridge at the end
      if (lt > 2.0) for (let i = 0; i < 4; i++) { const q = clamp((lt - 2.0 - i * 0.12) / 0.3); c.save(); c.globalAlpha = q; c.translate(180 + i * 120, 690); c.scale(0.18, 0.18); dark(c, 0, 0, 1, t + i); c.restore(); }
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
    }, { bg: (c, t) => backdrop(c, 'dawn', t, { cols: ['#a9bfd9', '#cfe0ee', '#f4e3d0'], x: 800, y: 700 }), cam: (lt, t) => camMove(camAt(540, 1060, 1.0), camAt(500, 880, 1.22), (lt - 1.2) / 1.8), in: ['ink', 0.35], over: (c, t) => snow(c, t, 0.35, { seed: 4 }) });
    sfx(b.s5 + 0.4, 'whoosh', 0.3); sfx(b.s5 + 1.6, 'creak', 0.4);

    // ---- 6: blue dusk; hussars in silhouette on a ridge; one horse stamps and snorts steam
    shot(b.s6, b.s7, (c, t, lt) => {
      ridge(c, -50, 1130, 1010, 28, '#2a3768', 3); ridge(c, -50, 1130, 1130, 20, '#222d57', 6);
      for (const [x, s, ph] of [[170, 0.62, 0], [380, 0.7, 0.3], [600, 0.95, 0.6], [830, 0.66, 0.9], [990, 0.58, 0.2]]) { const y = 1170 + (x === 600 ? 70 : 0); silhouette(c, cc => { horse(cc, 1, x, y, s, { rider: (c2, sx, sy) => person(c2, 1, { ...HUSSAR, turn: 1, h: 430 * s, x: sx, y: sy + 130 * s, pose: { armL: [0.9, -0.5], armR: [1.0, -0.2], legL: [1.0, -0.9], legR: [0.8, -0.9] } }) }); }, '#0f1433'); }
      const sn = seg(lt, 1.0, 1.6); for (let i = 0; i < 4; i++) { const p = clamp(sn * 1.4 - i * 0.2); if (p <= 0) continue; c.beginPath(); c.arc(600 + 230 * 0.95 + p * 120, 1010 - p * 40, 22 + p * 60, 0, TAU); c.fillStyle = `rgba(230,240,255,${0.7 * (1 - p)})`; c.fill(); }
      fogBand(c, 1250, 200, t, '150,170,220', 0.25);
      foreground(c, 'plant', -1, { x: 20, y: 1950, s: 0.9, col: '#0a0e26', t }); foreground(c, 'plant', 1, { x: 30, y: 1950, s: 0.8, col: '#0a0e26', t });
      grade(c, 'night', 0.25);
    }, { bg: (c, t) => backdrop(c, 'night', t, { cols: ['#10163a', '#243070', '#4a5a9a'], x: 220, y: 330 }), cam: lt => camMove(camAt(540, 1000, 1.0), camAt(580, 1060, 1.25), lt / 1.9), in: ['cut', 0] });
    sfx(b.s6 + 1.0, 'thump', 0.5);

    // ---- 7: XCU: gloved hands wrap a cloth sock on a hoof; the horse looks down, unimpressed (LEGEND SAYS)
    shot(b.s7, b.s8, (c, t, lt) => {
      depthHaze(c, 1100, 1900, '200,220,240', 0.15);
      c.fillStyle = '#9fc6dc'; c.fillRect(-100, 1380, 1300, 700);
      iceGround(c, 1380, t, { glitter: 10, cracks: 3, top: '#c9e4f1', bot: '#8fbbd2' });
      const wrap = seg(lt, 0.4, 2.2), lift = seg(lt, 2.5, 3.0) * (1 - seg(lt, 3.1, 3.3));
      horseLeg(c, 430, -60, 540, 1360 - lift * 120, { w: 150, bend: -30, sock: false, hoof: 60 });
      c.beginPath(); c.ellipse(552, 1360 - lift * 120, 120, 56, 0, 0, TAU); fillStroke(c, 1, '#2a2530', 7);
      sock(c, 520, 1150 - lift * 120, 1330 - lift * 120, 200, wrap);
      const gy = 1200 - lift * 120 + Math.sin(lt * 8) * 6;
      if (wrap < 1) { glove(c, 220 + wrap * 60, gy + wrap * 90 + 40, 1.7, 0.1 + Math.sin(lt * 9) * 0.1); glove(c, 900 - wrap * 60, gy + 60 - wrap * 40, 1.7, Math.PI - 0.1 - Math.sin(lt * 9) * 0.1); }
      else { glove(c, 220, gy + 30, 1.7, -0.3 + 0.3 * Math.sin(lt * 6)); glove(c, 900, gy + 30, 1.7, Math.PI + 0.3 - 0.3 * Math.sin(lt * 6)); }
      if (lift > 0) { c.save(); c.translate(540, 1290 - lift * 120); c.rotate(Math.sin(lt * 40) * 0.1 * lift); c.beginPath(); c.moveTo(-100, 40); c.lineTo(-170, 120 + Math.sin(lt * 30) * 12); c.lineTo(-60, 70); fillStroke(c, 1, '#e8dfc8', 4); c.restore(); }
      horseHead(c, 800, 560, 0.95, { lid: 0.62 + 0.1 * seg(lt, 2.4, 2.6), look: 12, snort: seg(lt, 2.6, 3.2), rot: 0.2 });
    }, { bg: (c, t) => backdrop(c, 'night', t, { cols: ['#2a4a78', '#4d7aa8', '#8fb8d6'], x: 160, y: 340 }), cam: (lt, t) => handheld(camMove(camAt(560, 960, 1.0), camAt(500, 1040, 1.12), lt / 3.4), t, 3), in: ['whip', 0.3], dir: 1,
      over: (c, t) => badge(c, 'LEGEND SAYS', t, b.s7 + 0.1, T('cloth') + 0.3, 380, PAL.plum) });
    sfx(b.s7 + 0.6, 'rip', 0.4); sfx(b.s7 + 2.6, 'boing', 0.4);

    // ---- 8: ICE-LEVEL tracking: socked hooves tiptoe in slow motion, the quiet gap (signature shot). overlay here
    shot(b.s8, b.s9, (c, t, lt) => {
      iceGround(c, 1060, t, { glitter: 34, cracks: 7, top: '#d6ecf7', bot: '#a9d0e6', seed: 12 });
      // far ships as dark shapes, a horse behind, then four tiptoeing legs in the foreground
      for (const [x, s] of [[200, 380], [820, 460]]) { c.save(); c.globalAlpha = 0.9; iceShip(c, x, 1090, s, t, { flag: false }); c.restore(); }
      const sl = lt * 0.45;
      const legs = (x0, y0, sc, ph, a) => { for (let i = 0; i < 4; i++) { const pp = (sl * 1.0 + ph + i * 0.25) % 1, lift = Math.max(0, Math.sin(pp * Math.PI * 2)) * 150 * sc, x = x0 + i * 120 * sc + pp * 40 * sc;
        horseLeg(c, x - 10 * sc, y0 - 760 * sc, x + (i % 2 ? 30 : -10) * sc, y0 - lift, { w: 64 * sc, bend: (i % 2 ? 50 : -40) * sc, col: i % 2 ? '#8a5a30' : '#9a6a3c', hoof: 40 * sc }); } };
      legs(150, 1380, 0.6, 0.5, 1);
      legs(80, 1900, 1.15, 0.1, 1);
      
      for (let i = 0; i < 3; i++) { const pp = (sl * 2 + i * 0.33) % 1; c.beginPath(); c.arc(870 + i * 15, 1850 - pp * 160, 6 + pp * 12, 0, TAU); c.fillStyle = `rgba(255,255,255,${0.6 * (1 - pp)})`; c.fill(); }
      snow(c, t, 0.25, { seed: 8 });
    }, { bg: (c, t) => backdrop(c, 'dawn', t, { cols: ['#a9cfe6', '#d8ecf6', '#fbe9d0'], x: 780, y: 760 }), cam: lt => camMove(camAt(420, 1080, 1.0), camAt(660, 1080, 1.05), lt / 2.5), in: ['cut', 0], vignette: 0.12 });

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

    // ---- 10: deck looking out over the rail: nightshirt sailors peer; hussar tips shako; horse nibbles a rope
    shot(b.s10, b.s10 + 1.7, (c, t, lt) => {
      bayFar(c, t, 860, { glitter: 18, seed: 9 });
      iceGround(c, 900, t, { glitter: 0, cracks: 0, top: 'rgba(0,0,0,0)', bot: '#b6d8ea' });
      rider(c, 250, 1230, 1.0, t, { still: true, expr: 'smug', lean: 0.0 });
      // tip of the shako: the hat lifts on the hussar
      const tip = Math.sin(clamp((lt - 0.7) / 0.6) * Math.PI); c.save(); c.translate(250 - 10, 1230 - 310 - 540 * 0.5 + 40); c.restore();
      horse(c, 1, 700, 1250, 1.05, { ph: 0, rider: (cc, sx, sy) => person(cc, 1, { ...HUSSAR, turn: 0.7, expr: 'neutral', h: 430, x: sx, y: sy + 130, pose: { armL: [0.9, -0.5], armR: [2.4 * tip + 1.0, 0.8], legL: [1.0, -0.9], legR: [0.8, -0.9] } }) });
      // a rope hangs from the rail; the horse nibbles it
      c.beginPath(); c.moveTo(930, 1200); c.quadraticCurveTo(900, 1290, 940 + Math.sin(t * 8) * 8, 1380); stroke(c, 1, 14, '#8a6a46');
      for (const [x, e, a] of [[220, 'gasp', 0], [540, 'shocked', 1], [860, 'deadpan', 2]]) person(c, 1, { ...NIGHTSHIRT, skin: [1, 2, 3][a], turn: x < 540 ? 0.6 : x > 540 ? 0.55 : 0.2, flip: x > 540, expr: lt > 1.1 && a === 1 ? 'panic' : e, h: 820, x, y: 1730, pose: { armL: [0.9, 0.3], armR: [1.2 + Math.sin(t * 10 + a) * 0.05, 0.5], lean: 0.1 } });
      rail(c, 1480, { seed: 2 });
      emote(c, 540, 700, '!', seg(lt, 0.35, 0.6) * (lt < 1.4 ? 1 : 0));
      snow(c, t, 0.3, { seed: 2 });
    }, { bg: (c, t) => backdrop(c, 'dawn', t, { cols: ['#8fb8d6', '#cfe3f0', '#f9dcc0', '#fff0d6'], x: 540, y: 880 }), cam: lt => camMove(camAt(540, 1040, 1.0), camAt(500, 1010, 1.07), lt / 1.7), in: ['whip', 0.3], dir: 1 });
    sfx(b.s10 + 0.45, 'pop', 0.6);
    // ---- 10b: XCU: the horse chews the rope, deadpan; a wide-eyed sailor behind
    shot(b.s10 + 1.7, b.s11, (c, t, lt) => {
      person(c, 1, { ...NIGHTSHIRT, skin: 2, turn: 0.3, expr: 'shocked', h: 700, x: 200, y: 1500, pose: { armL: [0.9, 0.3], armR: [1.0, 0.4] } });
      c.beginPath(); c.moveTo(420, -100); c.lineTo(500 + Math.sin(t * 9) * 14, 1000); stroke(c, 1, 34, '#8a6a46');
      horseHead(c, 700, 1000, 1.7, { lid: 0.55, look: -10, snort: 0.2 + 0.2 * Math.sin(t * 9), rot: 0.0 });
      emote(c, 300, 760, '!', seg(lt, 0.2, 0.4));
    }, { bg: (c, t) => backdrop(c, 'dawn', t, { cols: ['#8fb8d6', '#cfe3f0', '#f9dcc0'], x: 540, y: 880 }), cam: lt => camMove(camAt(560, 1000, 1.0), camAt(600, 1020, 1.1), lt / 1.5), in: ['cut', 0], vignette: 0.25 });
    sfx(b.s10 + 2.0, 'tick', 0.4);

    // ---- 11a: HELD BREATH, freeze on deck: a cannon at a horse's nose; hard push to the cannon
    shot(b.s11, b.s11b, (c, t, lt) => {
      bayFar(c, t, 720, { glitter: 0, seed: 3 }); deck(c, 1100, 540, { drifts: [[80, 1180, 250], [1000, 1700, 300]] });
      horseHead(c, 880, 1060, 0.95, { lid: 0.1, look: -6, rot: -0.05 });
      frostCannon(c, 60, 1420, 1.9, { seed: 7, plug: false });
      emote(c, 560, 640, '?', 1);
      darkness(c, [{ x: 540, y: 1100, r: 1000, soft: 0.9 }], 0.25, '#0a1030');
    }, { bg: (c, t) => backdrop(c, 'dawn', t, { cols: iceSky }), cam: lt => camMove(camAt(540, 1040, 1.0), camAt(690, 1220, 1.9), lt / 2.1, ease.io), in: ['cut', 0], time: freeze(0.05), vignette: 0.4 });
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
    meter(b.s11b + 1.2, b.s11b + 2.0, 1);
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
    shot(b.s12b, b.s13, (c, t, lt) => {
      c.fillStyle = '#4a3426'; c.fillRect(-100, 0, 1300, 2000);
      c.fillStyle = '#6a4a32'; c.fillRect(-100, 1100, 1300, 900);
      pool(c, 400, 600, 700, '255,200,120', 0.45 * flicker(t, 2));
      const hold = ease.out(seg(lt, 0, 0.5)), st = seg(lt, 2.0, 2.2);
      c.save(); c.translate(540, 1000 + (1 - hold) * 400); c.rotate(-0.04);
      paper(c, 0, 0, 720, 900, ['IN THE NAME OF', 'THE STATES:', 'DO NOT', 'RESIST'], { fs: 72 }); if (lt > 2.0) { c.save(); c.translate(150, 430); stampText(c, 0.6, 0, 0, 'RECEIVED', Math.min(1, (lt - 2.0) / 0.6), PAL.navy, 0.1); c.restore(); } c.restore();
      person(c, 1, { ...OFFICIAL, hat: 'wig', turn: 0.8, expr: 'sheepish', h: 760, x: 910, y: 1840, pose: { armL: [1.4, 0.4], armR: [1.9, 0.5] } });
      person(c, 1, { ...CLERK, turn: 0.8, flip: true, expr: 'deadpan', h: 700, x: 170, y: 1860, pose: { armR: [1.5 + 0.7 * Math.sin(Math.min(1, st) * Math.PI), 0.2], lean: 0.1 } });
      candleFlame(c, 880, 700, t); foreground(c, 'bottle', -1, { x: 40, y: 1980, s: 0.8, col: '#1a1214' });
    }, { bg: () => {}, cam: lt => camMove(camAt(540, 960, 1.0), camAt(540, 940, 1.12), lt / 3.3), in: ['whip', 0.3], dir: 1, vignette: 0.4, over: (c, t) => badge(c, 'PARAPHRASED ORDER', t, T('not', 33) - 0.2, T('not', 33) + 1.6, 330, PAL.plum) });
    sfx(b.s12b + 0.1, 'whoosh', 0.4); sfx(b.s12b + 2.05, 'stamp', 0.8);

    // ---- 13a: face to face on the ice-bound deck: handshake, steam of breath, tea
    {
      const CP = { ...CAPTAIN, expr: 'calm' }, OF = { ...OFFICER };
      shot(b.s13, b.s13b, (c, t, lt) => {
        bayFar(c, t, 800, { glitter: 10, seed: 15 }); deck(c, 1050, 540, { drifts: [[100, 1130, 260], [980, 1300, 280]] });
        crowd(c, t, { x0: 120, x1: 960, y: 1200, n: 6, h: 360, react: (i) => (i % 2 ? 'gasp' : 'laugh'), seed: 11, spec: i => ({ ...[SAILOR, TALL, SHORT][i % 3], skin: i % 5 }) });
        const hs = seg(lt, 0.3, 0.7);
        const info = duo(c, t, { a: CP, b: OF, kind: 'handshake', k: hs, x: 540, y: 1620, gap: 600, h: 760, ebHandshake: 'smug' });
        breath(c, info.headA.x + 120, info.headA.y + 60, t, 1.4, 1); breath(c, info.headB.x - 110, info.headB.y + 60, t + 0.4, 1.4, -1);
        const sx = lerp(1250, 820, ease.out(seg(lt, 0.6, 1.2))); person(c, 1, { ...SHORT, turn: 0.8, flip: true, expr: 'neutral', h: 520, x: sx, y: 1900, pose: { armR: [1.5, 0.3] } }); teaCup(c, sx - 120, 1520, 1.2, t);
        rail(c, 1860, { seed: 8, col: '#4a3526' });
      }, { bg: (c, t) => backdrop(c, 'dawn', t, { cols: ['#a8c4dc', '#e6d6d0', '#f7cfa6', '#ffe2b0'], x: 700, y: 820 }), cam: lt => camMove(camAt(540, 1050, 1.15, { ay: 0.5 }), camAt(540, 1130, 1.0, { ay: 0.5 }), lt / 2.1), in: ['iris', 0.4], over: (c, t) => snow(c, t, 0.3, { seed: 9 }) });
      sfx(b.s13 + 0.9, 'clink', 0.5);
    }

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
        for (let i = 0; i < 16; i++) { const x = 40 + i * 26, w = i === 14 ? Math.sin(t * 5) * 8 : 0; c.save(); c.translate(x, 842); c.scale(0.06, 0.06); c.fillStyle = '#26315e'; dark(c, 0, 0, 1, 0); c.restore(); if (w) { c.beginPath(); c.moveTo(x, 800); c.lineTo(x + 20 + w, 770); stroke(c, 1, 3); } }
        iceShip(c, 800, 1090, 760, t, { seed: 6 });
        // gangway from the ice up to the deck
        c.save(); c.translate(330, 1300); c.rotate(-0.34); c.beginPath(); c.roundRect(0, -22, 620, 40, 8); fillStroke(c, 1, '#a8793a', 6); c.restore();
        // sailors on deck watch politely
        for (let i = 0; i < 3; i++) person(c, 1, { ...[SAILOR, SHORT, TALL][i], turn: 0.6, flip: true, expr: 'gasp', h: 330, x: 760 + i * 120, y: 1040 + i * 8, pose: { armL: [0.6, 0.2], armR: [0.4, 0.2] } });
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
      }, { bg: (c, t) => backdrop(c, 'dawn', t, { cols: ['#8fb8d6', '#cfe3f0', '#f7dcc0'], x: 300, y: 860 }), cam: lt => camMove(camAt(520, 1030, 1.0), camAt(600, 1100, 1.12), lt / D), in: ['ink', 0.3], vignette: 0.2,
        over: (c, t) => badge(c, 'ACCOUNTS VARY', t, T('accounts'), b.s14 - 0.1, 360, PAL.plum) });
      sfx(b.s13c + 0.2, 'tick', 0.3); sfx(b.s13c + 3.4, 'pop', 0.4); sfx(T('accounts'), 'pop', 0.5);
    }

    // ---- 14a: tricolour hoisted up a frozen mast (low angle), sailors raise right hands (METER)
    shot(b.s14, b.s14b, (c, t, lt) => {
      bayFar(c, t, 740, { glitter: 6, seed: 20 });
      c.beginPath(); c.moveTo(540, -200); c.lineTo(540, 2000); stroke(c, 1, 60); stroke(c, 1, 44, '#7a5a3e');
      for (const s of [-1, 1]) { c.beginPath(); c.moveTo(540 + s * 30, 1500); c.lineTo(540 + s * 600, -100); stroke(c, 1, 10, '#5a4632'); }
      const hoist = ease.io(seg(lt, 0.2, 2.8)), fy = lerp(1500, 220, hoist);
      tricolour(c, 1, 556, fy, 360, t, false);
      icicles(c, 430, 650, 900, 4, 8, 90);
      for (const [x, y, h, sp, f] of [[170, 1970, 1100, SAILOR, false], [940, 1980, 1000, TALL, true], [560, 2060, 900, SHORT, false]]) person(c, 1, { ...sp, back: true, h, x, y, expr: 'neutral', pose: { armR: [2.9 + Math.sin(t * 5 + x) * 0.04, 0.1], armL: [0.2, -0.2] } });
      rail(c, 1700, { seed: 14, col: '#4a3526' });
      c.save(); c.globalAlpha = 0.35; for (let i = 0; i < 9; i++) { c.beginPath(); c.moveTo(540, 700); c.lineTo(540 + Math.cos(i * 0.7) * 2000, 700 + Math.sin(i * 0.7) * 2000); stroke(c, 1, 8, '#fff'); } c.restore();
    }, { bg: (c, t) => backdrop(c, 'sunset', t, { cols: ['#26357a', '#5a4a8a', '#d0563a', '#f2a24a', '#ffd98a'], x: 540, y: 1000 }), cam: lt => camMove(camAt(540, 1200, 1.0, { ay: 0.55 }), camAt(540, 800, 1.15, { ay: 0.5 }), lt / 4.2), in: ['iris', 0.4], over: (c, t) => { c.save(); c.translate(0, 0); c.restore(); } });
    meter(b.s14 + 1.3, b.s14 + 3.3, 7);
    sfx(b.s14 + 0.6, 'chain', 0.5); sfx(b.s14 + 2.8, 'horn', 0.5);

    // ---- 14b: sunburst hero shot: the hussar rides up the gangplank, the horse slides, recovers with dignity (ONLY KNOWN CASE)
    shot(b.s14b, b.s14c, (c, t, lt) => {
      iceShip(c, 930, 1000, 520, t, { seed: 4 });
      c.save(); c.translate(540, 1560); c.rotate(-0.22);
      c.beginPath(); c.roundRect(-780, -30, 1560, 74, 12); fillStroke(c, 1, '#a8793a', 7); for (let i = -7; i < 8; i++) { c.beginPath(); c.moveTo(i * 105, -26); c.lineTo(i * 105, 40); stroke(c, 1, 5, '#6e4a2c'); }
      const wx = lerp(-560, 170, ease.io(seg(lt, 0, 3.2))), slide = Math.sin(seg(lt, 1.0, 2.0) * Math.PI);
      c.save(); c.translate(wx, -30); c.rotate(slide * 0.28 * Math.sin(lt * 18)); const dg = seg(lt, 2.0, 2.6);
      horse(c, 1, 0, 0, 0.95, { ph: slide > 0.05 ? t * 0.9 : t * 1.5, rear: slide * 0.28, rider: (cc, sx, sy) => person(cc, 1, { ...HUSSAR, turn: 0.7, expr: slide > 0.05 ? 'panic' : 'proud', h: 400, x: sx, y: sy + 115, pose: { armL: [1.0, -0.4], armR: [slide > 0.05 ? 2.8 : 1.1, 0.3], legL: [1.0, -0.9], legR: [0.8, -0.9], lean: slide > 0.05 ? -0.2 : 0.15 * dg } }) });
      c.restore(); c.restore();
      if (slide > 0.05) { debris(c, 540, 1500, seg(lt, 1.0, 2.0), { n: 10, cols: ['#fff'], spread: 2.5, seed: 3 }); emote(c, 700, 470, 'sweat', 1); }
    }, { bg: (c, t) => backdrop(c, 'sunburst', t, { cols: ['#f2b33d', '#f8dc8a'], x: 540, y: 820, spin: 0.2 }), cam: lt => camMove(camAt(540, 1150, 1.0, { ay: 0.5 }), camAt(480, 1050, 1.15, { ay: 0.45 }), lt / 4.0), in: ['flash', 0.3], over: (c, t) => badge(c, 'THE ONLY KNOWN CASE', t, T('only', 50) + 0.1, T('fleet', 52) + 0.6, 360, PAL.coral) });
    sfx(b.s14b + 0.1, 'cheer', 0.4); sfx(b.s14b + 1.2, 'skid', 0.7); sfx(b.s14b + 1.5, 'boing', 0.5);

    // ---- 14c: not by cannon: the icy cannon, plug and all
    shot(b.s14c, b.s14d, (c, t, lt) => {
      bayFar(c, t, 760, { glitter: 0, seed: 5 }); deck(c, 1060, 540, {});
      frostCannon(c, 40, 1420, 1.95, { seed: 9, plug: true });
      c.save(); c.translate(560, 1700); c.rotate(0.1); c.beginPath(); c.roundRect(-70, -70, 140, 90, 18); fillStroke(c, 1, '#4a4e59', 5); c.restore();
      const f = ((t - b.s14c) * 3) % 1; for (let i = 0; i < 3; i++) { c.beginPath(); c.arc(900 + i * 20, 1250 - f * 140 - i * 20, 20 + i * 8, 0, TAU); c.fillStyle = 'rgba(255,255,255,0.55)'; c.fill(); }
      c.save(); c.translate(860, 1420); c.scale(1.4, 1.4); c.beginPath(); c.moveTo(0, 0); c.lineTo(0, -60); stroke(c, 1, 6, '#4a3a2a'); c.beginPath(); c.arc(0, -66, 10, 0, TAU); fillStroke(c, 1, '#bfe6f6', 3); c.restore();
    }, { bg: (c, t) => backdrop(c, 'dawn', t, { cols: ['#8fb8d6', '#cfe3f0', '#f4e0cc'] }), cam: lt => camMove(camAt(540, 1050, 1.0), camAt(760, 1200, 1.35), lt / 1.7), in: ['whip', 0.3], dir: -1, vignette: 0.35 });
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
    }, { bg: (c, t) => backdrop(c, 'dawn', t, { cols: ['#4a6a9a', '#a9c4dc', '#f1dcc4'], x: 760, y: 780 }), cam: lt => camMove(camAt(560, 1060, 1.05), camAt(420, 1300, 1.75), lt / 2.1, ease.io), in: ['cut', 0], vignette: 0.3 });
    sfx(b.s14d + 0.2, 'tick', 0.5); sfx(b.s14d + 0.9, 'clink', 0.4);

    // ---- 15: loop: frame-0 gallop in slow motion, socks on, snow curling; the title lands
    shot(b.s15, E, (c, t, lt) => {
      const tt = lt;
      ridge(c, -50, 1130, 960, 20, '#d5e5f0', 5); iceGround(c, 990, t, { glitter: 55, seed: 6 });
      iceShip(c, 800, 1010, 520, t, { seed: 2 }); iceShip(c, 120, 1020, 360, t);
      const sm = slowmo(0.4, 0.22, 99)(lt), hx = 640 + sm * 16, hy = 1470 + Math.abs(Math.sin(sm * 7.4)) * -34;
      spray(c, hx + 330, hy + 20, sm * 0.4, { s: 1.3, n: 22, speed: 1.0 }); spray(c, hx - 290, hy + 20, sm * 0.4, { seed: 3, dir: -0.6, n: 12, speed: 1.0 });
      horse(c, 1, hx, hy, 2.05, { ph: sm * 1.9, rider: (cc, sx, sy) => person(cc, 1, { ...HUSSAR, turn: 0.7, expr: 'proud', h: 430 * 2.05, x: sx, y: sy + 130 * 2.05, pose: { armL: [0.9, -0.5], armR: [1.0, -0.2], legL: [1.0, -0.9], legR: [0.8, -0.9], lean: 0.2 } }) });
      // socks on all four hooves (stylised white cuffs under the fetlocks)
      for (const dx of [-210, -130, 160, 240]) { c.beginPath(); c.ellipse(hx + dx, hy - 16 + Math.sin(sm * 12 + dx) * 8, 30, 22, 0, 0, TAU); fillStroke(c, 1, '#e8dfc8', 4); }
      for (let i = 0; i < 40; i++) { const r = rng(i + 3), x = (r() * 1200 + sm * 120 * (1 + r())) % 1180 - 50, y = (r() * 1900 + t * 50) % 1900; c.beginPath(); c.arc(x + Math.sin(t + i) * 20, y, 3 + r() * 5, 0, TAU); c.fillStyle = 'rgba(255,255,255,0.85)'; c.fill(); }
    }, { bg: (c, t) => backdrop(c, 'dawn', t, { cols: ['#7fa8d6', '#e6b9c9', '#f6c99a', '#ffe3b0'], x: 360, y: 980 }), cam: lt => camMove(camAt(600, 1120, 1.18, { ay: 0.5 }), camAt(560, 1000, 1.0, { ay: 0.5 }), lt / 6), in: ['iris', 0.5], over: (c, t) => { const k = seg(t, T('captured', 60) - 0.1, T('captured', 60) + 0.5); if (k > 0) stampText(c, 1.0, 540, 340, '1795', k, PAL.coral, -0.05); } });
    sfx(b.s15 + 0.3, 'drum', 0.4); sfx(T('captured', 60), 'stamp', 0.8);
    return E;
  },
});

function candleFlame(c, x, y, t) {
  c.beginPath(); c.roundRect(x - 18, y, 36, 130, 8); fillStroke(c, 1, '#fffaf0', 5);
  c.beginPath(); c.ellipse(x, y - 18 + Math.sin(t * 15) * 3, 13, 26, 0, 0, TAU); fillStroke(c, 1, '#f6b43d', 4); pool(c, x, y - 10, 280, '255,200,120', 0.4);
}
