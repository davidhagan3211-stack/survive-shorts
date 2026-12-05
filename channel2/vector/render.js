// node render.js in.svg out.png W H  -- renders an SVG with the preinstalled Chromium
const { chromium } = require('playwright');
const fs = require('fs');
(async () => {
  const [inp, out, w, h] = process.argv.slice(2);
  const b = await chromium.launch();
  const pg = await b.newPage({ viewport: { width: +w, height: +h }, deviceScaleFactor: 1 });
  await pg.setContent(`<html><body style="margin:0;background:#000">${fs.readFileSync(inp, 'utf8')}</body></html>`);
  await pg.screenshot({ path: out, clip: { x: 0, y: 0, width: +w, height: +h } });
  await b.close();
})();
