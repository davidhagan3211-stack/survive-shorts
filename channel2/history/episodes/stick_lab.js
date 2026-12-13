// STICKMAN LAB (permanent test sheet, not an episode for publication): every V3 move drawn as a multi-exposure motion
// study (ghost poses along the arc + the live pose), the solid hero/clone looks, and a crowd with knockout outlines.
// Render stills only:  node render_video.mjs stick_lab WORDS.json OUT.png --frames 0.6,1.2
// This is how a new capability is reviewed before it is used: cheap stills, no full render, no Claude review pass.
import { episode } from '../engine/episode.js';
import { rng } from '../engine/style.js';
import { stick } from '../engine/stick.js';
import { actor, drawActors, spots, LOOK } from '../engine/stickmove.js';

const HS = 165, GY = 410;
const mk = (x, f) => { const a = actor({ h: HS, x, y: GY, face: 'r' }); a.style = LOOK.hero; f(a); return a; };
const TILES = [
  ['leap: stride, stick landing', mk(40, a => a.run(150, 0.35).leap(430, GY, { apex: 150 }))],
  ['leap: front flip, roll out', mk(40, a => a.leap(260, GY, { apex: 230, flip: 1, land: 'roll' }))],
  ['vault over a crate', mk(30, a => a.run(150, 0.3).vault(260, GY - 90, 420))],
  ['wall kick', mk(60, a => a.run(200, 0.3).wallKick(470, 250, GY, { plantY: GY - 230 }))],
  ['ledge grab + mantle', mk(90, a => a.ledge(330, GY - 210))],
  ['trip, faceplant, get up', mk(40, a => a.run(200, 0.35).trip(330).getUp())],
  ['bonk (recoil, dizzy)', mk(250, a => a.idle(0.1).bonk(1.0))],
];
const props = i => i === 2 ? c => { c.fillStyle = '#c98b4f'; c.fillRect(215, GY - 90, 90, 90); } : i === 3 ? c => { c.fillStyle = '#8d99ae'; c.fillRect(470, 80, 60, GY - 80); } : i === 4 ? c => { c.fillStyle = '#8d99ae'; c.fillRect(330, GY - 210, 200, 210); } : i === 6 ? c => { c.fillStyle = '#8d99ae'; c.fillRect(272, 120, 40, 290); } : null;
const r = rng(4), CROWD = spots(12, 50, 500, GY - 90, GY + 20, r).map(([x, y], i) => { const a = actor({ h: HS * (0.75 + (y - GY + 90) / 400), x, y, face: i % 3 ? 'r' : 'l' }); a.style = LOOK.clone; a.react(i % 2 ? 'cheer' : 'panic', 9, { seed: i }); return a; });
const HERO = actor({ h: HS * 1.15, x: 280, y: GY + 40 }); HERO.style = LOOK.hero; HERO.react('shock', 9);

function tile(c, i, t) {
  const [name, a] = TILES[i], d = a.end();
  c.fillStyle = i % 2 ? '#f4e9dc' : '#efe2d2'; c.fillRect(0, 0, 540, 480); c.fillStyle = '#d9c6b0'; c.fillRect(0, GY, 540, 70);
  props(i)?.(c);
  for (let k = 0; k < 7; k++) { const s = a.at(d * k / 7); stick(c, { h: a.h, t: k, ...a.style, ...s, flip: s.flip, alpha: 0.22, knockout: null, shadow: false }); }
  drawActors(c, stick, (t % (d + 0.4)), [a]);
  c.fillStyle = '#1b1d2a'; c.font = '700 26px Inter, sans-serif'; c.fillText(name, 18, 36);
}
export const { T, setup, duration, events, draw, overlayAt } = episode({
  overlayAt: 99,
  build: ({ shot }) => {
    shot(0, 3, (c, t) => {
      for (let i = 0; i < 8; i++) { c.save(); c.translate((i % 2) * 540, Math.floor(i / 2) * 480); c.beginPath(); c.rect(0, 0, 540, 480); c.clip();
        if (i < 7) tile(c, i, t); else { c.fillStyle = '#2f7d86'; c.fillRect(0, 0, 540, 480); c.fillStyle = '#e2875f'; c.fillRect(0, GY - 40, 540, 120);
          drawActors(c, stick, t, [...CROWD, HERO]); c.fillStyle = '#fff'; c.font = '700 26px Inter, sans-serif'; c.fillText('crowd: spaced spots + knockout, hero', 18, 36); }
        c.restore(); }
    }, { noCaption: true, push: 0, vignette: 0 });
    // 3..10: one tile per second at 2x (top), and the three looks large (bottom): classic line, solid hero, solid clone
    shot(3, 11, (c, t) => { const i = Math.min(6, Math.floor(t - 3)); c.save(); c.scale(2, 2); c.beginPath(); c.rect(0, 0, 540, 480); c.clip(); tile(c, i, 0.3 + (t - 3 - i) * 2); c.restore();
      c.fillStyle = '#2f7d86'; c.fillRect(0, 960, 1080, 960); c.fillStyle = '#e2875f'; c.fillRect(0, 1700, 1080, 220);
      const pose = { lean: 0.3, tilt: -0.1, armL: [-0.9, 0.9], armR: [2.2, 0.6], legL: [0.9, -1.3], legR: [-0.5, -0.4] };
      stick(c, { h: 560, x: 190, y: 1760, pose, expr: 'determined', t, wind: 0.8 });
      stick(c, { h: 560, x: 540, y: 1760, pose, expr: 'determined', t, wind: 0.8, ...LOOK.hero });
      stick(c, { h: 560, x: 890, y: 1760, pose, expr: 'happy', t, wind: 0.8, ...LOOK.clone }); }, { noCaption: true, push: 0, vignette: 0 });
    return 11;
  },
});
