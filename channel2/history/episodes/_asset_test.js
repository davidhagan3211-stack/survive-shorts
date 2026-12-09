import { person } from '../engine/character.js';
import { emu2, emuHeadCU, emuTop } from '../engine/cast.js';
import { wheatbelt, drawWheatbelt, wheatBand, gumTree, motes } from '../engine/sets.js';
let B; export function setup() { B = wheatbelt('wb'); } export const duration = () => 4;
export function draw(c, t) { const cam = { x: 300 + t * 60, y: 0, z: 1 };
  drawWheatbelt(c, B, cam, t, [900, 1120, 300]);
  if (t < 2) { person(c, 1, { costume: 'soldier', hat: 'slouch', skin: 1, moustache: '#5b3a29', expr: 'shocked', x: 230, y: 1500, h: 700, pose: { armL: [2.4, 0.5], armR: [1.0, 1.2] } });
    person(c, 1, { costume: 'soldier', hat: 'slouch', skin: 3, back: true, x: 520, y: 1520, h: 700 });
    ['run', 'walk', 'stand', 'peck'].forEach((g, i) => emu2(c, 1, { x: 700 + (i % 2) * 260, y: 1350 + Math.floor(i / 2) * 420, h: 380, gait: g, ph: t * 2 + i * 0.25, expr: i ? 'smug' : 'laughing', seed: i }));
    wheatBand(c, -20, 1100, 1900, 260, t, 0.1, 5); }
  else { emuHeadCU(c, 1, 560, 820, 250, 'deadpan'); for (let i = 0; i < 6; i++) emuTop(c, 1, 200 + i * 130, 1500 + (i % 2) * 90, 120, -0.3, t * 3 + i * 0.2); }
  motes(c, t);
}
