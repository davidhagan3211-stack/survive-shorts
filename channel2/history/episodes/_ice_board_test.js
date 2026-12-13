// Asset test for naval.js + animals.js against the owner's ep86 board (not an episode): dramatic opening, immersive
// frozen fleet, crew reactions at the rail, physical comedy with expressive horses.
import { episode } from '../engine/episode.js';
import { manOfWar, iceField, railCrew, shipFlag } from '../engine/naval.js';
import { steed, hoofSpray } from '../engine/animals.js';
import { perform, GESTURES } from '../engine/rig.js';
import { snow } from '../engine/direction.js';
import { depthHaze } from '../engine/light.js';
import { person } from '../engine/character.js';
import { sky } from '../engine/kit.js';
import { INK, fillStroke } from '../engine/style.js';

const HUSSAR = { costume: 'bluecoat', hat: 'shako', skin: 1, moustache: '#3a2a1e', tint: { torso: '#2c3d6b', sleeve: '#2c3d6b', legs: '#c8323a', buttons: '#e2b84a' } };
const rider = (spec, expr, armUp) => (c, sx, sy) => person(c, 1, { ...spec, h: 430, turn: 0.75, expr, x: sx, y: sy + 105, pose: { lean: 0.15, legL: [1.25, -1.3], legR: [1.15, -1.2], armR: armUp ? [2.7, 0.3] : [1.4, 1.0], armL: [1.2, 1.2] } });
const winterSky = (c, top = '#8f9fb4', bot = '#e9edf1') => { sky(c, -300, -300, 1700, 2600, top, bot); };
const town = (c, y, s = 1) => { c.fillStyle = '#9aa6b6'; for (let i = 0; i < 9; i++) { const x = 60 + i * 120; c.fillRect(x, y - (40 + (i * 37) % 60) * s, 90, 200); }
  c.beginPath(); c.moveTo(520, y - 60); c.lineTo(545, y - 260 * s); c.lineTo(570, y - 60); c.closePath(); c.fill(); };

const ep = episode({ overlayAt: 16, build: ({ shot }) => {
  // 1 dramatic opening: low camera, rider galloping over cracking ice, men-of-war towering behind
  shot(0, 4, (c, t, lt) => { winterSky(c); town(c, 1000);
    manOfWar(c, t, 820, 1080, 1100, { winter: true, frozen: true, flag: 'dutch', seed: 2 }); manOfWar(c, t, 180, 1010, 760, { winter: true, frozen: true, flag: 'dutch', seed: 5 });
    depthHaze(c, 0, 1100, '233,237,241', 0.3);
    const gx = 300 + lt * 90; iceField(c, t, { y0: 1080, seed: 4, cracks: [{ x: gx + 40, y: 1760, at: 0.6, len: 420 }, { x: gx + 260, y: 1770, at: 1.4, len: 380, seed: 3 }] });
    hoofSpray(c, t, gx - 60, 1760, { dir: 1 }); steed(c, t, gx, 1770, 1.25, { gait: 'gallop', expr: 'determined', breath: true, shabraque: '#26357a', rider: rider(HUSSAR, 'furious', true) });
    snow(c, t, 0.8); });
  // 2 immersive: a frozen ship close, rigging, icicles, town spire, people on the ice
  shot(4, 8, (c, t, lt) => { winterSky(c, '#a7b3c3', '#eef1f4'); town(c, 1180, 1.2); depthHaze(c, 600, 1300, '238,241,244', 0.4);
    iceField(c, t, { y0: 1200, seed: 9 }); manOfWar(c, t, 600, 1420, 1500, { winter: true, frozen: true, flag: 'dutch', seed: 7, list: -0.03 });
    for (let i = 0; i < 4; i++) person(c, 1, { costume: 'farmer', hat: 'round', skin: i, h: 150, turn: 0.6, flip: i % 2 === 1, expr: 'neutral', x: 120 + i * 260, y: 1600 + (i % 2) * 60 });
    snow(c, t, 1); });
  // 3 crew reactions: sailors at the snowy rail, puzzled, as cavalry trots up the ice below
  shot(8, 12, (c, t, lt) => { winterSky(c); iceField(c, t, { y0: 820, seed: 12 });
    for (let i = 0; i < 5; i++) steed(c, t + i * 0.3, 160 + i * 190 - lt * 20, 1180 + (i % 2) * 40, 0.42, { gait: 'trot', expr: 'smug', socks: true, seed: i, rider: rider(HUSSAR, 'smug', i === 2) });
    c.fillStyle = '#6b4a32'; c.beginPath(); c.rect(-20, 1500, 1120, 440); fillStroke(c, 1, '#6b4a32');
    railCrew(c, t, 60, 1020, 1500, { n: 5, s: 1.9, snow: true, seed: 4, react: (i) => [{ expr: 'shocked', pose: 'point', look: [0.2, 0.8] }, { expr: 'disgusted', pose: 'scratch', look: [0, 0.9] }, { expr: 'gasp', pose: 'scope', turn: 0.5 }, { expr: 'panic', pose: 'shout', look: [-0.3, 0.7] }, { expr: 'deadpan', pose: 'lean', look: [0, 1] }][i] });
    snow(c, t, 0.6); });
  // 4 physical comedy: horses tiptoe in cloth socks, one slips
  shot(12, 16, (c, t, lt) => { winterSky(c, '#7a8aa8', '#dfe6ee'); iceField(c, t, { y0: 1000, seed: 2, cracks: [{ x: 760, y: 1800, at: 14.2, len: 300 }] });
    manOfWar(c, t, 900, 1000, 600, { winter: true, frozen: true, flag: 'dutch', seed: 1 });
    steed(c, t, 230 + lt * 30, 1500, 0.62, { gait: 'tiptoe', expr: 'sneaky', socks: true, gaze: [0.8, -0.2], rider: rider(HUSSAR, 'scheming') });
    const slip = Math.max(0, Math.min(1, (t - 14.2) / 0.4)); c.save(); c.translate(700, 1800); c.rotate(-slip * 0.35); c.translate(-700, -1800);
    steed(c, t, 700, 1800, 0.8, { gait: t < 14.2 ? 'tiptoe' : 'stand', expr: t < 14.2 ? 'calm' : 'panic', socks: true, sweat: t > 14.2, gaze: [0, -0.6], rear: slip * 0.3, rider: rider(HUSSAR, t < 14.2 ? 'calm' : 'panic', t > 14.2) }); c.restore(); });
  return 16;
} });
export const { T, setup, duration, events, draw, overlayAt } = ep;
