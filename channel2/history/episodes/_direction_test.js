// Asset test for engine/episode.js + engine/direction.js (not an episode). Frames: 1, 3.5, 6, 8.5, 11, 13.5, 16
import { episode } from '../engine/episode.js';
import { freeze, crashZoom, backdrop, camOn, camAt, camMove, handheld, kick, act, place, POSES, crowd, emote, confetti, debris, smoke, rain, impactRings, dizzy } from '../engine/direction.js';
import { person } from '../engine/character.js';
const GEN = { costume: 'bluecoat', hat: 'bicorne', skin: 2, x: 540, y: 1500, h: 900, sideburns: '#2c2230' };
const ep = episode({ key: /^(war|cake)$/i, overlayAt: 16, build: ({ shot, sfx, meter }) => {
  shot(0, 2.5, (c, t) => person(c, 1, { ...GEN, turn: 0.5, expr: 'rage', ...place(act('shout', t), 540, 1500) }),
    { bg: (c, t) => backdrop(c, 'sunset', t), cam: lt => camMove(camOn(GEN, 'bust', 0.8), camOn(GEN, 'face', 0.62), lt / 2.5) });
  shot(2.5, 5, (c, t, lt) => { crowd(c, t, { x0: 80, x1: 1000, y: 1750, n: 6, rows: 2, h: 620, react: 'gasp', seed: 4 }); emote(c, 540, 700, '!', lt / 0.3); },
    { bg: (c, t) => backdrop(c, 'night', t), in: ['whip', 0.35] });
  shot(5, 7.5, (c, t) => { crowd(c, t, { x0: 100, x1: 980, y: 1800, n: 5, h: 700, react: 'cheer', seed: 7 }); }, { bg: (c, t) => backdrop(c, 'sunburst', t, { cols: ['#c8323a', '#e8705a'] }), over: (c, t) => confetti(c, t), in: ['flash', 0.3] });
  shot(7.5, 10, (c, t) => { person(c, 1, { ...GEN, flip: true, turn: 1, expr: 'smug', ...place(act('point', t), 760, 1550) }); person(c, 1, { costume: 'farmer', hat: 'toque', skin: 0, turn: 0.8, expr: 'sheepish', bw: 1.3, ...place(act('cower', t), 330, 1550), h: 700 }); emote(c, 330, 760, 'sweat', 1); },
    { bg: (c, t) => backdrop(c, 'flag', t, { cols: ['#2f6b4a', '#f4efe4', '#c8323a'] }), in: ['ink', 0.4], cam: lt => handheld(camAt(540, 1050, 1.05), lt) });
  shot(10, 12.5, (c, t, lt) => { smoke(c, 300, 1300, t); debris(c, 600, 1400, (t - 10.4) / 1.2); impactRings(c, 600, 1450, (t - 10.4) / 0.8); person(c, 1, { ...GEN, expr: 'panic', turn: 0.5, h: 700, ...place(act('flail', t), 600, 1600) }); dizzy(c, 600, 900, t); },
    { bg: (c, t) => backdrop(c, 'storm', t, { flash: 10.3 }), over: (c, t) => rain(c, t), cam: (lt, t) => kick(crashZoom(camAt(540, 1100, 1), camAt(600, 1200, 1.6), lt, 0.6), t, 10.4), time: freeze(1.6) });
  shot(12.5, 17, (c, t) => POSES.forEach((n, i) => person(c, 1, { costume: ['farmer', 'bluecoat', 'clerk17', 'doublet'][i % 4], skin: i % 5, expr: 'neutral', h: 300, ...place(act(n, t, i), 120 + (i % 5) * 210, 520 + Math.floor(i / 5) * 400) })),
    { bg: (c, t) => backdrop(c, 'spotlight', t, { cols: ['#cfc7b4'] }), in: ['iris', 0.4], noCaption: true });
  meter(5.2, 7.2, 6); sfx(2.5, 'whoosh');
  return 17; } });
export const { T, setup, duration, events, draw, overlayAt } = ep;
