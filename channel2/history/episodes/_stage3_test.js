// Asset test for light.js, interiors.js and duo()/blend() (not an episode). Frames: 1, 4, 7, 10
import { episode } from '../engine/episode.js';
import { camAt, camMove, duo, act, place, emote, crowd } from '../engine/direction.js';
import { room, ROOMS, foreground } from '../engine/interiors.js';
import { darkness, pool, castShadow, silhouette, rimLit, grade, flicker, contact, fogBand } from '../engine/light.js';
import { person } from '../engine/character.js';
import { crate } from '../engine/kit.js';
const OFF1 = { costume: 'naval', hat: 'bicorne', skin: 1, moustache: '#5b3a29' }, OFF2 = { costume: 'hbc', tint: { torso: '#4a4a56', sleeve: '#4a4a56' }, skin: 0, hairStyle: 'bald', bw: 1.2 };
const brief = (c, x, y) => { c.beginPath(); c.roundRect(x - 60, y - 40, 120, 80, 10); c.fillStyle = '#5a3a24'; c.fill(); c.lineWidth = 6; c.strokeStyle = '#1f2340'; c.stroke(); };
const ep = episode({ overlayAt: 16, build: ({ shot }) => {
  shot(0, 3, (c, t, lt, k) => { room(c, { ...ROOMS.office1940, vp: [330, 880], rect: [120, 600, 700, 1220], seed: 2, t, night: true });
      const draw = cx => duo(cx, t, { a: OFF1, b: OFF2, kind: 'handover', k, x: 560, y: 1640, h: 760, prop: brief });
      castShadow(c, draw, 560, 1640, { wall: true, scale: 1.5, dx: -260, dy: -120, a: 0.3 }); draw(c);
      darkness(c, [{ x: 420, y: 760, r: 900, soft: 0.8 }], 0.55); pool(c, 420, 720, 500, '255,214,150', 0.35); grade(c, 'noir', 0.3); foreground(c, 'typewriter', 1, { y: 1900, s: 1.3 }); },
    { cam: lt => camMove(camAt(540, 1100, 1), camAt(500, 1120, 1.12), lt / 3) });
  shot(3, 6, (c, t, lt, k) => { const R = room(c, { ...ROOMS.palace, vp: [700, 800], rect: [380, 520, 1000, 1180], seed: 5, t });
      crowd(c, t, { x0: 420, x1: 980, y: R.floorY(0.15), n: 6, h: 480, react: 'gasp', seed: 3 });
      duo(c, t, { a: { costume: 'emperor', hat: 'crown', skin: 0, belly: 1.5 }, b: { costume: 'noble17', hat: 'plumed', skin: 2 }, kind: 'argue', x: 520, y: 1700, h: 820 }); grade(c, 'golden', 0.18); foreground(c, 'curtainEdge', -1, { t, col: '#5a1a22' }); } , { in: ['whip', 0.3] });
  shot(6, 9, (c, t, lt, k) => { room(c, { ...ROOMS.tavern, vp: [540, 860], seed: 9, t }); const f = flicker(t);
      const p = { costume: 'farmer', hat: 'straw', skin: 3, turn: 0.6, expr: 'scheming', h: 760, ...place(act('think', t), 380, 1660) };
      rimLit(c, cx => person(cx, 1, p), 12, '#ffcf8a'); contact(c, 380, 1665, 200);
      darkness(c, [{ x: 540, y: 1150, r: 1100 * f, soft: 0.85 }], 0.6, '#1a0e10'); pool(c, 540, 1150, 700 * f, '255,170,90', 0.45); grade(c, 'candle', 0.25); foreground(c, 'bottle', 1, { y: 1950, s: 1.4 }); }, { in: ['flash', 0.25] });
  shot(9, 13, (c, t, lt, k) => { room(c, { ...ROOMS.cell, vp: [540, 900], seed: 4, t, night: true, doorOpen: true });
      silhouette(c, cx => person(cx, 1, { costume: 'bluecoat', hat: 'shako', h: 640, x: 760, y: 1400, pose: act('idle').pose }), '#0b0a12');
      person(c, 1, { costume: 'farmer', skin: 1, turn: 0.5, expr: 'panic', h: 600, ...place(act('cower', t), 330, 1700) }); emote(c, 330, 950, '!', (lt - 1) / 0.3);
      darkness(c, [{ x: 540, y: 560, r: 700, soft: 0.9 }, { x: 760, y: 1200, r: 400 }], 0.75); grade(c, 'cold', 0.3); fogBand(c, 1750, 200, t); }, { in: ['iris', 0.5], cam: lt => camMove(camAt(540, 1100, 1), camAt(450, 1250, 1.35), lt / 4) });
  return 13; } });
export const { T, setup, duration, events, draw, overlayAt } = ep;
