// Asset test for motion.js + mapfx.js (not an episode).
import { episode } from '../engine/episode.js';
import { steps, sakuga, spring, squash, impactFrame, focusLines, motionArcs, knockOff, layers, panels, LAYOUT } from '../engine/motion.js';
import { ringOf, centerOf, patch, slapFX, cutLine, token, plantFlag } from '../engine/mapfx.js';
import { projector, pathOf, sea, land, coast } from '../engine/map.js';
import { act, place, backdrop, duo } from '../engine/direction.js';
import { room, ROOMS } from '../engine/interiors.js';
import { person, hat } from '../engine/character.js';
import { hills, sky } from '../engine/kit.js';
import { cloud } from '../engine/sets.js';
let LANDS = [], P;
const byName = n => LANDS.find(f => f.properties.name === n);
const ep = episode({ overlayAt: 16, setup: d => { LANDS = window.topojson.feature(d.world, d.world.objects.countries).features; P = projector([-12, 35, 20, 56], 40, 300, 1000, 1300); }, build: ({ shot }) => {
  shot(0, 4, (c, t, lt) => { sea(c, 1, 0, 0, 1080, 1920, t); for (const f of LANDS) { const pa = pathOf(f.geometry, P); land(c, 1, pa); coast(c, 1, pa); }
      const fr = byName('France'), ring = ringOf(fr.geometry, P), pa = pathOf(fr.geometry, P);
      if (lt < 1.4) cutLine(c, ring, lt / 1.2, { t }); else patch(c, pa, ring, lt < 2.2 ? 'lift' : 'slap', lt < 2.2 ? (lt - 1.4) / 0.6 : (lt - 2.2) / 1, { col: '#6e93d6', dashed: true });
      const [cx, cy] = centerOf(ring); slapFX(c, cx, cy, (lt - 2.55) / 0.6); plantFlag(c, cx + 40, cy + 60, (lt - 3) / 0.8, ['#26357a', '#f4efe4', '#ef5b4c'], { t, s: 0.8 });
      token(c, [P([-3, 51]), P([0, 50]), P([2.3, 48.8])], lt / 2.5, { hops: 3, s: 0.9 }); });
  shot(4, 7, (c, t, lt) => layers(c, { x: 540 + lt * 120, y: 960, z: 1 }, [
      { d: 0.3, draw: c => { sky(c, -200, 0, 1500, 1920, '#9fc4e0', '#f6e3c0'); cloud(c, 1, 300, 300, 1.2); cloud(c, 1, 800, 420, 0.9); hills(c, 1, -300, 1100, 2000, '#8fae7a', 80, 2); }, blur: 4, haze: 0.15 },
      { d: 1, draw: c => { hills(c, 1, -300, 1450, 2200, '#6a8f3b', 40, 5); const st = steps(t, 12); person(c, 1, { costume: 'redcoat', hat: 'tophat', skin: 1, turn: 1, expr: 'panic', h: 600, ...place(act('flail', st), 540 + lt * 120, 1600) }); } },
      { d: 1.6, draw: c => { c.fillStyle = '#2f4a2a'; for (let i = 0; i < 6; i++) { c.beginPath(); c.ellipse(i * 400 - 200, 1950, 260, 300, 0, 0, 7); c.fill(); } }, blur: 6 } ]), { in: ['whip', 0.3] });
  shot(7, 10, (c, t, lt) => { const s = spring(t, 7.6), [sx, sy] = squash(t, 8.4); room(c, { ...ROOMS.study, seed: 2, t });
      const kh = knockOff(t, 8.4); c.save(); c.translate(380, 1650); c.scale(sx, sy); c.translate(-380, -1650);
      person(c, 1, { costume: 'clerk17', skin: 2, turn: 0.8, expr: t > 8.4 ? 'shocked' : 'smug', h: 700, ...place(act('recoil', t), 380, 1650) }); c.restore();
      c.save(); c.translate(380 + kh.x, 900 + kh.y); c.rotate(kh.rot); hat(c, 1, 120, 'tophat', '#2c2230'); c.restore();
      person(c, 1, { costume: 'noble17', skin: 0, flip: true, turn: 0.9, expr: 'rage', h: 720, ...place(act('shout', t), 760 - 140 * s, 1650) });
      motionArcs(c, 640, 1150, 160, -1.2, 0.2, 1 - (t - 8.2) / 0.4); focusLines(c, 450, 1150, t > 8.35 && t < 8.9 ? 0.6 : 0, Math.floor(t * 12)); impactFrame(c, t, 8.4, 420, 1100); });
  shot(10, 13, (c, t, lt) => panels(c, LAYOUT.three, [
      (c, r) => { backdrop(c, 'sunset', t); person(c, 1, { costume: 'naval', hat: 'bicorne', skin: 1, turn: 0.7, expr: 'smug', h: 900, ...place(act('point', t), 360, 1100) }); },
      (c, r) => { backdrop(c, 'night', t); person(c, 1, { costume: 'bluecoat', hat: 'shako', skin: 3, flip: true, turn: 0.7, expr: 'gasp', h: 900, ...place(act('recoil', t), 700, 1700) }); },
      (c, r) => { backdrop(c, 'storm', t, { flash: 11.5 }); person(c, 1, { costume: 'farmer', skin: 2, expr: 'panic', h: 800, ...place(act('flail', t), 540, 2300) }); } ], { k: lt / 0.8 }));
  return 13; } });
export const { T, setup, duration, events, draw, overlayAt } = ep;
export const WORLD = '50m';
