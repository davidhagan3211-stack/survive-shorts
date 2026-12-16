// Anchor stills for the director-pack proof: node proof.mjs <out dir> scene[:t[:dur]] ... (no voice needed)
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright');
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path';
const here = path.dirname(new URL(import.meta.url).pathname), root = path.resolve(here, '../../../../..');
const [out, ...list] = process.argv.slice(2); fs.mkdirSync(out, { recursive: true });
const W = +(process.env.W || 1080), H = +(process.env.H || 1920);
const types = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript' };
const srv = http.createServer((q, r) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0]));
  if (!f.startsWith(root) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'content-type': types[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r); });
await new Promise(ok => srv.listen(0, ok));
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: W, height: H } });
page.on('pageerror', e => console.log('page error:', e.message)); page.on('console', m => { if (m.type() === 'error') console.log('page:', m.text()); });
const rel = path.relative(root, here);
await page.goto(`http://localhost:${srv.address().port}/channel2/stickman/hybrid/hybrid.html?w=${W}&h=${H}&ep=${encodeURIComponent(rel)}`);
await page.waitForFunction(() => window.ready === true, null, { timeout: 120000 });
for (const s of list) { const [n, t = '1.2', d = '2.5'] = s.split(':'); const t0 = Date.now();
  try { await page.evaluate(n => window.shot(n, {}), n); for (let k = 0; k <= +t * 10; k++) await page.evaluate(([tt, dd]) => window.frame(tt, dd, null, null), [k / 10, +d]);
    await page.screenshot({ path: path.join(out, `${n}_${t}.jpg`), type: 'jpeg', quality: 88 }); console.log(n, t, ((Date.now() - t0) / 1000).toFixed(1) + ' s'); }
  catch (e) { console.log('FAIL', n, e.message.split('\n')[0]); } }
await browser.close(); srv.close();
