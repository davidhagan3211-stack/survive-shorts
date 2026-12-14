// node channel2/stickman/simple/cast_sheet.mjs OUT.jpg : the character reference sheet (one still, no video)
import { createRequire } from 'module'; const { chromium } = createRequire(import.meta.url)('playwright');
import fs from 'fs';
const here = new URL('.', import.meta.url).pathname, out = process.argv[2] || here + 'cast_sheet_v2.jpg';
const W = 2400, Hh = 3600;
const draw = (W) => {
  const { fig, head, line, CHARS } = window.StickFig, cv = document.getElementById('c'), c = cv.getContext('2d');
  c.fillStyle = '#faf8f2'; c.fillRect(0, 0, cv.width, cv.height);
  const txt = (s, x, y, px, al = 'center', col = '#151515', wt = 'bold') => { c.fillStyle = col; c.font = `${wt} ${px}px "DejaVu Sans", sans-serif`; c.textAlign = al; c.fillText(s, x, y); };
  const floor = (x0, x1, y) => { c.save(); c.strokeStyle = '#b9b4a8'; c.lineWidth = 4; c.lineCap = 'round'; line(c, [x0, y], [x1, y]); c.restore(); };
  const rule = (y, title) => { c.fillStyle = '#151515'; c.fillRect(60, y, W - 120, 5); txt(title, 60, y + 62, 46, 'left'); };
  txt('MINUTE MAYHEM · STICK CAST', W / 2, 105, 78); txt('character reference sheet v2, for approval · simple stickmen: big round heads, thin line limbs, simple outlined torsos, selective colour', W / 2, 160, 30, 'center', '#555', 'normal');
  const ids = ['sam', 'lou', 'mia', 'gus'];
  const notes = { sam: 'the everyman · nothing extra', lou: 'tall · spiky tuft · red tie', mia: 'small · ponytail · blue hair tie', gus: 'round body · round glasses' };
  // 1. front + side
  rule(210, '1 · THE CAST: front and side');
  ids.forEach((id, i) => { const x0 = 60 + i * 570, y = 900;
    floor(x0 + 30, x0 + 540, y + 4);
    fig(c, { x: x0 + 170, y, H: 520, ch: id, pose: 'front', view: 'front', expr: 'neutral' });
    fig(c, { x: x0 + 410, y, H: 520, ch: id, pose: 'stand', view: 'side', face: 1, expr: 'neutral' });
    txt(CHARS[id].name, x0 + 290, y + 75, 44); txt(CHARS[id].note, x0 + 290, y + 115, 26, 'center', '#555', 'normal');
    txt('front', x0 + 170, y + 150, 22, 'center', '#999', 'normal'); txt('side', x0 + 410, y + 150, 22, 'center', '#999', 'normal'); });
  // 2. expressions
  rule(1100, '2 · EXPRESSIONS');
  const ex = ['happy', 'sad', 'angry', 'confused', 'scared', 'surprised'];
  ex.forEach((e, j) => txt(e, 330 + j * 345, 1215, 30, 'center', '#555', 'normal'));
  ids.forEach((id, i) => { const y = 1340 + i * 205; txt(CHARS[id].name, 80, y + 12, 34, 'left');
    ex.forEach((e, j) => { const x = 330 + j * 345; c.save(); c.strokeStyle = '#151515'; c.lineWidth = 5; c.lineCap = 'round'; line(c, [x, y + 64], [x, y + 98]); c.restore();
      head(c, x, y, 64, id, e, j % 2 ? 0 : 1, 5.5); }); });
  // 3. poses
  rule(2190, '3 · POSES');
  const P = [['standing', 'sam', 'stand', 'neutral'], ['walking', 'lou', 'walk', 'happy'], ['running', 'mia', 'run', 'surprised'], ['sitting', 'gus', 'sit', 'happy'], ['jumping', 'sam', 'jump', 'happy']];
  P.forEach(([lab, id, pose, e], i) => { const x = 280 + i * 460, y = 2690;
    floor(x - 190, x + 190, y + 4);
    if (pose === 'sit') { const J = fig(null, { x, y, H: 380, ch: id, pose, face: 1 }); c.save(); c.strokeStyle = '#151515'; c.lineWidth = 7; c.lineCap = 'round';   // a plain chair
      const sy = J.hip[1] + 30; line(c, [x - 95, sy], [x + 60, sy]); line(c, [x - 85, sy], [x - 85, y]); line(c, [x + 50, sy], [x + 50, y]); line(c, [x - 95, sy], [x - 100, sy - 190]); c.restore(); }
    fig(c, { x, y, H: 380, ch: id, pose, face: 1, expr: e }); txt(lab, x, y + 70, 34); });
  // 4. interactions
  rule(2830, '4 · INTERACTIONS');
  const panels = ['high five', 'a present', 'boo!', 'banana slip'];
  panels.forEach((t, i) => { const x0 = 60 + i * 570; c.save(); c.strokeStyle = '#d8d3c6'; c.lineWidth = 3; c.strokeRect(x0 + 10, 2900, 550, 620); c.restore(); txt(t, x0 + 285, 3500, 32); floor(x0 + 40, x0 + 530, 3404); });
  const G = 3400, HI = 330;
  { // high five
    const m = [345, G - 335]; fig(c, { x: 245, y: G, H: HI, ch: 'sam', pose: { lean: 4, armN: { to: m }, armF: [-12, -6], legN: [10, 2], legF: [-12, -4] }, face: 1, expr: 'happy' });
    fig(c, { x: 440, y: G, H: HI, ch: 'mia', pose: { lean: 4, armN: { to: m }, armF: [-12, -6], legN: [10, 2], legF: [-12, -4] }, face: -1, expr: 'happy' });
    c.save(); c.strokeStyle = '#e8b400'; c.lineWidth = 6; c.lineCap = 'round'; for (let k = 0; k < 8; k++) { const q = k * Math.PI / 4; line(c, [m[0] + Math.cos(q) * 34, m[1] + Math.sin(q) * 34], [m[0] + Math.cos(q) * 56, m[1] + Math.sin(q) * 56]); } c.restore(); }
  { // a present
    const bx = 915, by = G - 205, s = 62; fig(c, { x: 800, y: G, H: HI, ch: 'lou', pose: { lean: 6, armN: { to: [bx - s * 0.55, by + 8] }, armF: { to: [bx - s * 0.5, by - 4] }, legN: [8, 2], legF: [-8, -2] }, face: 1, expr: 'happy' });
    fig(c, { x: 1045, y: G, H: HI, ch: 'gus', pose: { lean: 0, armN: [50, 100], armF: [40, 95], legN: [6, 0], legF: [-6, 0] }, face: -1, expr: 'surprised' });
    c.save(); c.fillStyle = '#d63a3a'; c.strokeStyle = '#151515'; c.lineWidth = 6; c.fillRect(bx - s / 2, by - s / 2, s, s); c.strokeRect(bx - s / 2, by - s / 2, s, s); c.fillStyle = '#fff'; c.fillRect(bx - 5, by - s / 2, 10, s); c.fillRect(bx - s / 2, by - 5, s, 10); c.restore(); }
  { // boo
    fig(c, { x: 1340, y: G, H: HI, ch: 'sam', pose: { lean: 12, armN: [100, 150], armF: [88, 140], legN: [24, 4], legF: [-18, -10] }, face: 1, expr: 'happy' });
    fig(c, { x: 1560, y: G, H: HI * 1.0, ch: 'mia', pose: { lean: -14, armN: [-160, -175], armF: [-145, -168], legN: [-35, -80], legF: [20, -30], air: 0.17 }, face: -1, expr: 'scared' });
    txt('BOO!', 1360, G - 400, 50); }
  { // banana slip
    fig(c, { x: 2020, y: G, H: HI, ch: 'lou', pose: { lean: -6, armN: [-96, -96], armF: [-25, 75], legN: [-8, 0], legF: [8, 0] }, face: -1, expr: 'happy' });
    const J = fig(c, { x: 1830, y: G, H: HI, ch: 'gus', pose: { lean: -62, hip: 0.38, armN: [-150, -175], armF: [165, 140], legN: [128, 150], legF: [104, 120] }, face: 1, expr: 'scared' });
    c.save(); c.fillStyle = '#f2cc2e'; c.strokeStyle = '#151515'; c.lineWidth = 5; c.beginPath(); c.moveTo(1800, G - 4); c.quadraticCurveTo(1850, G - 36, 1900, G - 4); c.quadraticCurveTo(1850, G - 14, 1800, G - 4); c.fill(); c.stroke(); c.restore();
    c.save(); c.strokeStyle = '#9a958a'; c.lineWidth = 4; c.lineCap = 'round'; for (const k of [0, 1]) { c.beginPath(); c.arc(1830, G - 120, 140 + k * 26, Math.PI * 1.05, Math.PI * 1.35); c.stroke(); } c.restore();
    txt('HA HA!', 2075, G - 420, 36); }
  txt('original designs, drawn by our own simple renderer (channel2/stickman/simple/stickfig.js) · characters stay simple; scenery carries the detail · names are working names', W / 2, 3575, 24, 'center', '#888', 'normal');
  window.done = true;
};
const b = await chromium.launch(), p = await b.newPage({ viewport: { width: W, height: Hh } });
await p.setContent(`<body style="margin:0"><canvas id="c" width="${W}" height="${Hh}"></canvas></body>`);
await p.addScriptTag({ content: fs.readFileSync(here + 'stickfig.js', 'utf8') });
await p.evaluate(draw, W);
await p.locator('#c').screenshot({ path: out, type: 'jpeg', quality: 90 });
await b.close(); console.log(out);
