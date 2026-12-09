import { person } from '../engine/character.js';
import { pnw, drawPnw } from '../engine/pnw.js';
let B; export function setup() { B = pnw('day', {}); } export const duration = () => 2;
const CAST = [{ costume: 'settler', hairStyle: 'wild', hairColor: '#c8552a', bw: 0.78, hy: 1.12 }, { costume: 'naval', hat: 'bicorne', sideburns: '#d8d8d8' },
  { costume: 'redcoat', hat: 'shako', moustache: '#4a3020', skin: 3 }];
export function draw(c, t) {
  drawPnw(c, B, { x: 0, y: 0, z: 1 }, t);
  if (t < 1) CAST.forEach((q, row) => [0, 0.5, 1].forEach((k, i) => person(c, 1, { ...q, x: 200 + i * 340, y: 620 + row * 560, h: 470, turn: k, expr: ['angry', 'smug', 'shocked'][row] })));
  else { person(c, 1, { ...CAST[0], x: 330, y: 1500, h: 900, turn: 1, expr: 'rage', pose: { lean: 0.12, armL: [1.4, 0.2], armR: [1.2, 0.3] } });
    person(c, 1, { ...CAST[2], x: 760, y: 1500, h: 900, turn: 0.6, flip: true, expr: 'gasp', pose: { lean: -0.15, armL: [2.4, 0.6], armR: [2.2, 0.8] } }); }
}
