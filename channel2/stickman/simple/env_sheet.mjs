// node channel2/stickman/simple/env_sheet.mjs OUTDIR : the four representative environment compositions (stills only)
// writes OUTDIR/env_<name>.jpg (1080x1920 each) and OUTDIR/env_sheet_v1.jpg (2x2 preview with captions)
import { createRequire } from 'module'; const { chromium } = createRequire(import.meta.url)('playwright');
import fs from 'fs';
const here = new URL('.', import.meta.url).pathname, out = (process.argv[2] || here).replace(/\/?$/, '/');
const names = [['forest', 'Adventure: a grayscale forest trail'], ['nightroom', 'Emotional: a night room, one candle'], ['street', 'Comedy: a city street at night'], ['river', 'Adventure: mountains, jungle, a river']];
const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
for (const [n] of names) {
  await p.setContent('<body style="margin:0"><canvas id="c" width="1080" height="1920"></canvas></body>');
  for (const f of ['stickfig.js', 'scenery.js']) await p.addScriptTag({ content: fs.readFileSync(here + f, 'utf8') });
  await p.evaluate((n) => window.Scenery.SCENES[n](document.getElementById('c').getContext('2d'), 1080, 1920), n);
  await p.locator('#c').screenshot({ path: `${out}env_${n}.jpg`, type: 'jpeg', quality: 90 });
}
// 2x2 preview sheet
const img = (n) => 'data:image/jpeg;base64,' + fs.readFileSync(`${out}env_${n}.jpg`).toString('base64');
await p.setViewportSize({ width: 1700, height: 2900 });
await p.setContent(`<body style="margin:0;background:#faf8f2;font-family:'DejaVu Sans',sans-serif;width:1700px">
<div style="text-align:center;padding:26px 0 10px;font-weight:bold;font-size:52px">MINUTE MAYHEM · ENVIRONMENTS v1</div>
<div style="text-align:center;color:#555;font-size:24px;padding-bottom:18px">for approval · simple stickmen in illustrated grayscale worlds · selective colour · emotional lighting · original artwork</div>
<div style="display:grid;grid-template-columns:780px 780px;gap:40px 50px;justify-content:center">
${names.map(([n, t]) => `<div><img src="${img(n)}" style="width:780px;height:1290px;display:block;border:3px solid #222"><div style="font-size:28px;font-weight:bold;padding-top:10px">${t}</div></div>`).join('')}
</div></body>`);
await p.screenshot({ path: `${out}env_sheet_v1.jpg`, type: 'jpeg', quality: 88, fullPage: true });
await b.close(); console.log('ok', out);
