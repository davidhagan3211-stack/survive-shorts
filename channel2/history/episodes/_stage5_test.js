// Asset test for rig.js, physics.js, weather.js, life.js, sync.js (not an episode).
import { episode } from '../engine/episode.js';
import { view, TURNAROUND, perform, GESTURES, cycle, BODY, lookAt } from '../engine/rig.js';
import { ballistic, chain, shatter, collapse, slip, swing, rope, impactShake } from '../engine/physics.js';
import { flashAt, lightning, storm, waves, wavesY, bigWave, splash, flame, embers, glow, torch, blaze, birds, gust, dustKick } from '../engine/weather.js';
import { bgLife, stall, bunting } from '../engine/life.js';
import { accent } from '../engine/sync.js';
import { backdrop, place, act } from '../engine/direction.js';
import { darkness, grade } from '../engine/light.js';
import { person, hat } from '../engine/character.js';
import { sky, hills } from '../engine/kit.js';
import { INK, fillStroke } from '../engine/style.js';

const HERO = { costume: 'naval', hat: 'bicorne', skin: 1, h: 380, expr: 'smug' };
const ship = (c, x, y, rot, s = 1) => { c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s);
  c.beginPath(); c.moveTo(-260, -40); c.lineTo(260, -40); c.lineTo(200, 60); c.lineTo(-210, 60); c.closePath(); fillStroke(c, 1, '#5a3d2a');
  c.fillStyle = INK; c.fillRect(-12, -420, 18, 390); c.beginPath(); c.moveTo(0, -400); c.quadraticCurveTo(150, -260, 0, -90); c.closePath(); fillStroke(c, 1, '#e9e0c8'); c.restore(); };
const ep = episode({ overlayAt: 16, build: ({ shot }) => {
  shot(0, 3, (c, t, lt) => { backdrop(c, 'spotlight', t); TURNAROUND.forEach((y, i) => person(c, 1, { ...HERO, ...view(y), x: 150 + (i % 4) * 260, y: i < 4 ? 860 : 1560, gaze: [0.3, 0] })); });
  shot(3, 6, (c, t, lt) => { backdrop(c, 'sunset', t); hills(c, 1, -100, 1500, 1300, '#6a8f3b', 30, 3);
    const a = perform(t, 3.3, GESTURES.doubleTake), b = perform(t, 3.3, GESTURES.triumph), sl = slip(t, 4.2, { h: 520, dir: -1 });
    person(c, 1, { ...HERO, h: 520, turn: 0.5, x: 230 + a.dx, y: 1700 + a.dy, pose: a.pose, expr: a.expr });
    person(c, 1, { costume: 'clerk17', skin: 2, h: 520, turn: 0.3, flip: true, x: 560 + b.dx, y: 1700 + b.dy, pose: b.pose, expr: b.expr });
    person(c, 1, { costume: 'farmer', skin: 0, hat: 'cap', h: 520, turn: 0.8, flip: true, x: 880 + sl.dx, y: 1700 + sl.dy, pose: { lean: sl.lean, legL: [1.0 * (t > 4.2), 0], armL: [2.5, 0.3], armR: [2.2, 0.2] }, expr: t > 4.2 ? 'panic' : 'calm' });
    c.beginPath(); c.ellipse(880, 1712, 40, 12, 0, 0, 7); fillStroke(c, 1, '#ffd65a'); });
  shot(6, 9, (c, t, lt) => { const sh = impactShake(t, [6.4, 7.4], 18); c.translate(sh[0], sh[1]); sky(c, 0, 0, 1080, 1920, '#cfe0ea', '#f6e9cf'); c.fillStyle = '#a48a6a'; c.fillRect(0, 1500, 1080, 420);
    collapse(c, t, 6.4, [80, 900, 360, 600], { rows: 6, cols: 4, floor: 1500 }); shatter(c, t, 7.4, 760, 1200, { kind: 'glass', n: 22, floor: 1520 }); shatter(c, t, 7.4, 760, 1200, { kind: 'paper', n: 10, seed: 4, floor: 1520 });
    const hb = ballistic(t, { t0: 6.2, x0: 600, y0: 700, vx: 260, vy: -900, floor: 1500 }); c.save(); c.translate(hb.x, hb.y - 20); c.rotate(hb.rot); hat(c, 1, 70, 'tophat', '#222'); c.restore();
    chain(t, 7.0, 6, { gap: 0.15, dur: 0.5 }).forEach((d, i) => { c.save(); c.translate(560 + i * 80, 1500); c.rotate(d.a); c.beginPath(); c.rect(-12, -150, 24, 150); fillStroke(c, 1, '#f4ecd6'); c.restore(); });
    c.save(); c.translate(900, 300); c.rotate(swing(t, 6.4, 0.5)); rope(c, [0, 0], [0, 300], t, { sag: 0, sway: 0 }); c.beginPath(); c.rect(-90, 300, 180, 90); fillStroke(c, 1, '#b4473a'); c.restore(); });
  shot(9, 12, (c, t, lt) => { const f = flashAt(t, [9.6, 10.9]); backdrop(c, 'storm', t); lightning(c, t, [9.6, 10.9], 700, 0, 1000);
    const o = { y: 1150, amp: 40, chop: 1, cols: ['#3d5d78', '#2f4f6a', '#25445d', '#1c3a52'] }; const sx = 450; waves(c, t, { ...o, to: 1 }); ship(c, sx, wavesY(t, sx, o) + 20, Math.sin(t * 1.7) * 0.18, 1.1);
    waves(c, t, { ...o, from: 1 }); bigWave(c, 980, 1750, Math.min(1, Math.max(0, (t - 9.8) / 1.6)), { s: 0.8 }); splash(c, t, 10.2, 300, 1300, { size: 1.3 }); storm(c, t, { ground: 1920 });
    if (f) { c.fillStyle = `rgba(235,240,255,${f * 0.5})`; c.fillRect(0, 0, 1080, 1920); } });
  shot(12, 15, (c, t, lt) => { backdrop(c, 'night', t); c.fillStyle = '#3a2f3a'; for (let i = 0; i < 4; i++) { c.beginPath(); c.moveTo(i * 280 - 20, 1500); c.lineTo(i * 280 - 20, 1050); c.lineTo(i * 280 + 110, 900); c.lineTo(i * 280 + 240, 1050); c.lineTo(i * 280 + 240, 1500); c.closePath(); fillStroke(c, 1, '#4a3a3a'); }
    c.fillStyle = '#2a2430'; c.fillRect(0, 1500, 1080, 420); blaze(c, t, [[280, 980], [380, 920], [480, 990]], { size: 200, wind: 0.4 });
    const run = cycle('run', t, 2.4, 1, 1); person(c, 1, { costume: 'farmer', skin: 1, h: 560, turn: 1, flip: true, expr: 'panic', pose: run.pose, x: 900 - (t - 12) * 120, y: 1780 + run.dy }); dustKick(c, t, 900 - (t - 12) * 120, 1780, { dir: -1 });
    torch(c, t, 160, 1600, 1.2, { wind: 0.3 });
    darkness(c, [{ x: 380, y: 930, r: 520 }, { x: 160, y: 1450, r: 300 }, { x: 900 - (t - 12) * 120, y: 1500, r: 260 }], 0.72); glow(c, t, 380, 950, 600); glow(c, t, 160, 1460, 300); });
  shot(15, 18, (c, t, lt) => { sky(c, 0, 0, 1080, 1920, '#8fc0e0', '#f6e3c0'); birds(c, t, { y: 200, scatterAt: 16.5 }); c.fillStyle = '#d9c7a0'; c.fillRect(0, 1250, 1080, 670);
    c.fillStyle = '#c9a77a'; for (let i = 0; i < 4; i++) { c.beginPath(); c.rect(i * 280 - 10, 500, 260, 760); fillStroke(c, 1, ['#d8b48a', '#c9a07a', '#e0c39a', '#b98d68'][i]); }
    bunting(c, t, [0, 620], [1080, 600]); stall(c, t, 250, 1330, { goods: 'fruit' }); stall(c, t, 800, 1330, { goods: 'cloth', col: ['#3e5aa8', '#f4ecd6'] });
    bgLife(c, t, { y: 1420, n: 9, h: 300, seed: 8, kinds: ['walk', 'walk', 'chat', 'carry', 'kid', 'dog', 'sweep', 'idle'], react: { at: 16.5, look: 540 } });
    const a = perform(t, 16.4, GESTURES.take); person(c, 1, { ...HERO, h: 640, turn: 0.4, x: 540 + a.dx, y: 1850 + a.dy, pose: a.pose, expr: a.expr, gaze: lookAt({ x: 540, y: 1850, h: 640 }, [540, 300]) });
    gust(c, t, { n: 10 }); });
  return 18;
} });
export const { T, setup, duration, events, draw, overlayAt } = ep;
