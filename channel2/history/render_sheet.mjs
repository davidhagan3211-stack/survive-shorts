// Renders sheet.html to a PNG with the pre-installed Playwright (no GPU). Usage: node render_sheet.mjs OUT.png
import http from 'http'; import fs from 'fs'; import path from 'path'; import { createRequire } from 'module'; const { chromium } = createRequire(import.meta.url)('playwright');
const root = path.dirname(new URL(import.meta.url).pathname), out = process.argv[2] || 'sheet.png';
const types = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json' };
const srv = http.createServer((q, r) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0]));
  if (!f.startsWith(root) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'Content-Type': types[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r); }).listen(0);
const port = srv.address().port, b = await chromium.launch(), p = await b.newPage({ viewport: { width: 2160, height: 3240 } });
p.on('console', m => console.log('page:', m.text())); p.on('pageerror', e => console.log('error:', e.message));
await p.goto(`http://127.0.0.1:${port}/sheet.html`); await p.waitForFunction(() => document.title === 'done', null, { timeout: 30000 });
await (await p.$('canvas')).screenshot({ path: out }); await b.close(); srv.close(); console.log('wrote', out);
