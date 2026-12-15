// Renders the hybrid storyboard stills: node channel2/stickman/hybrid/stills.mjs [--w 1080 --h 1920] [--only name]
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright');
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { execFileSync } from 'node:child_process';
const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : d; };
const W = +arg('w', 1080), H = +arg('h', 1920), only = arg('only', ''), PAGE = arg('page', 'hybrid.html');
const here = path.dirname(new URL(import.meta.url).pathname), root = path.resolve(here, '../../..'), out = path.join(here, 'stills');
const types = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript' };
const srv = http.createServer((q, r) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0]));
  if (!f.startsWith(root) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'content-type': types[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r); });
await new Promise(ok => srv.listen(0, ok));
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: W, height: H } });
page.on('console', m => { if (m.type() === 'error') console.log('page:', m.text()); }); page.on('pageerror', e => console.log('page error:', e.message));
await page.goto(`http://localhost:${srv.address().port}/channel2/stickman/hybrid/${PAGE}?w=${W}&h=${H}${arg("q", "")}`);
await page.waitForFunction(() => window.ready === true, null, { timeout: 120000 });
const names = only ? only.split(',') : await page.evaluate(() => window.SCENE_NAMES);
fs.mkdirSync(out, { recursive: true }); const files = [];
for (const [i, n] of names.entries()) { const t0 = Date.now(); await page.evaluate(n => window.renderScene(n), n); await page.waitForTimeout(+arg('wait', 0));
  const f = path.join(out, `${i + 1}_${n}.jpg`); await page.screenshot({ path: f, type: 'jpeg', quality: 90 }); files.push(f);
  console.log(n, ((Date.now() - t0) / 1000).toFixed(1) + ' s'); }
await browser.close(); srv.close();
if (!only && files.length === 6) execFileSync('ffmpeg', ['-v', 'error', '-y', ...files.flatMap(f => ['-i', f]), '-filter_complex',
  files.map((_, i) => `[${i}]scale=540:960[s${i}]`).join(';') + ';' + files.map((_, i) => `[s${i}]`).join('') + 'xstack=inputs=6:layout=0_0|540_0|1080_0|0_960|540_960|1080_960', path.join(out, 'storyboard_sheet.jpg')]);
