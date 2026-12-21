// Face textures for the thin-3D stickmen (rig3d): the APPROVED face drawing (simple/stickfig.js face(), unchanged)
// on a transparent square, one PNG per character + expression. The square spans the head's front view: centre =
// head centre, half-width = head radius (rig.py projects it onto the front of the 3D head).
//   node faces.mjs <out dir>          -> <out>/<CHAR>_<expr>.png
import { createRequire } from 'node:module';
import fs from 'node:fs'; import path from 'node:path';
const { chromium } = createRequire(import.meta.url)('playwright');
const here = path.dirname(new URL(import.meta.url).pathname);
const FIG = fs.readFileSync(path.resolve(here, '../simple/stickfig.js'), 'utf8');
const out = process.argv[2] || 'faces'; fs.mkdirSync(out, { recursive: true });
const CAST = JSON.parse(fs.readFileSync(path.join(here, 'cast.json'), 'utf8'));
const EXPR = ['neutral', 'happy', 'sad', 'angry', 'confused', 'scared', 'surprised', 'worried', 'tired', 'relief', 'blink'];
const S = 512;
const browser = await chromium.launch(); const page = await browser.newPage();
await page.setContent(`<canvas id=c width=${S} height=${S}></canvas>`); await page.addScriptTag({ content: FIG });
for (const [name, ch] of Object.entries(CAST)) for (const e of EXPR) {
  const png = await page.evaluate(([ch, e, S]) => {
    const c = document.getElementById('c').getContext('2d'); c.clearRect(0, 0, S, S);
    const u = S / 2, w = u * 0.0807 / (ch.hr || 1);          // = head() line width relative to the head radius
    c.save(); c.translate(S / 2, S / 2); c.lineCap = 'round'; c.lineJoin = 'round'; c.strokeStyle = StickFig.INK;
    if (e === 'blink') {                                       // closed eyes: two short arcs, neutral mouth
      StickFig.face(c, u, 'tired', 0, w, ch);
    } else StickFig.face(c, u, e, 0, w, ch);
    c.restore(); return document.getElementById('c').toDataURL('image/png');
  }, [ch, e, S]);
  fs.writeFileSync(path.join(out, `${name}_${e}.png`), Buffer.from(png.split(',')[1], 'base64'));
}
await browser.close(); console.log('faces ->', out);
