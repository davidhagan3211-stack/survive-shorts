// Character design sheet for the hybrid format: node channel2/stickman/hybrid/cast.mjs -> hybrid/cast_hybrid.jpg
import { createRequire } from 'node:module'; import fs from 'node:fs'; import path from 'node:path';
const { chromium } = createRequire(import.meta.url)('playwright');
const here = path.dirname(new URL(import.meta.url).pathname), W = 1800, H = 1500;
const OUT = {
  ray:   { name: 'RAY · plough driver', h: 1.0, hr: 1.05, shirt: '#e8742c', body: 'bean', vest: '#d7f04a', under: '#e8742c', hat: 'cap', hatCol: '#e8742c', hatBadge: '#ffffff', mous: true, hair: 'none' },
  mayor: { name: 'MAYOR · the boss', h: 1.08, hr: 1.0, shirt: '#2c3e70', body: 'bean', badge: '#e0b43a', hair: 'tuft', glasses: true },
  kid:   { name: 'KID · neighbour', h: 0.82, hr: 1.08, shirt: '#3c9a6a', body: 'bean', hat: 'cap', hatCol: '#d94040', hair: 'none' },
  lady:  { name: 'DOT · reporter', h: 0.94, hr: 1.02, shirt: '#b5528c', body: 'bean', hair: 'pony', tieCol: '#e0b43a' },
};
const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: W, height: H } });
await p.setContent(`<canvas id=c width=${W} height=${H}></canvas>`); await p.addScriptTag({ path: path.join(here, '../simple/stickfig.js') });
await p.evaluate(([OUT, W, H]) => {
  const c = document.getElementById('c').getContext('2d'), F = window.StickFig;
  const g = c.createLinearGradient(0, 0, 0, H); g.addColorStop(0, '#8fd0f5'); g.addColorStop(0.62, '#d8f0fb'); g.addColorStop(0.62, '#7cc06a'); g.addColorStop(1, '#5aa04c'); c.fillStyle = g; c.fillRect(0, 0, W, H);
  c.fillStyle = '#111'; c.font = '900 54px "Inter Display", Inter, sans-serif'; c.fillText('MINUTE MAYHEM · hybrid cast proposal', 40, 70);
  c.font = '600 26px Inter, sans-serif'; c.fillText('simple 2D stickmen · role clothing · big white heads · drawn flat, placed into 3D worlds', 40, 110);
  Object.entries(OUT).forEach(([k, o], i) => { const x = 140 + i * 430;
    F.fig(c, { x: x, y: 820, H: 560, ch: o, pose: 'front', expr: 'happy', view: 'front' });
    F.fig(c, { x: x + 190, y: 820, H: 420, ch: o, pose: 'walk', expr: 'neutral', view: 'side' });
    c.fillStyle = '#111'; c.font = '800 30px Inter, sans-serif'; c.textAlign = 'center'; c.fillText(o.name, x + 90, 880); c.textAlign = 'left'; });
  const ex = ['neutral', 'happy', 'sad', 'angry', 'confused', 'scared', 'surprised'];
  c.fillStyle = '#ffffffcc'; c.fillRect(30, 920, W - 60, 540);
  ['ray', 'mayor'].forEach((k, r) => ex.forEach((e, i) => { const x = 150 + i * 240, y = 1040 + r * 250;
    F.head(c, x, y, 78, OUT[k], e, 0, 6); c.fillStyle = '#333'; c.font = '600 24px Inter, sans-serif'; c.textAlign = 'center'; c.fillText(e, x, y + 118); c.textAlign = 'left'; }));
}, [OUT, W, H]);
await p.screenshot({ path: path.join(here, 'cast_hybrid.jpg'), type: 'jpeg', quality: 88 }); await b.close();
