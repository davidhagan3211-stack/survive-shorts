// Renders tornado.html frame by frame in headless Chromium (software WebGL, no GPU) and encodes an MP4 with ffmpeg.
//   node render.mjs [--out out/tornado.mp4] [--w 1080 --h 1920] [--frames 0-449] [--every 1] [--stills dir]
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright');   // the pre-installed (global) Playwright
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { spawn } from 'node:child_process';
const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : d; };
const W = +arg('w', 1080), H = +arg('h', 1920), every = +arg('every', 1), out = arg('out', 'out/tornado.mp4'), stills = arg('stills', '');
const root = path.dirname(new URL(import.meta.url).pathname);
const types = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript' };
const srv = http.createServer((q, r) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0]));
  if (!f.startsWith(root) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'content-type': types[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r); });
await new Promise(ok => srv.listen(0, ok));
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: W, height: H } });
page.on('console', m => { if (m.type() === 'error') console.log('page:', m.text()); }); page.on('pageerror', e => console.log('page error:', e.message));
await page.goto(`http://localhost:${srv.address().port}/tornado.html?w=${W}&h=${H}`);
await page.waitForFunction(() => window.ready === true, null, { timeout: 120000 });
const total = await page.evaluate(() => window.FRAMES);
const [a, b] = (arg('frames', `0-${total - 1}`)).split('-').map(Number);
fs.mkdirSync(path.dirname(path.resolve(out)), { recursive: true }); if (stills) fs.mkdirSync(stills, { recursive: true });
const ff = stills ? null : spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(30 / every), '-i', '-',
  '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p', '-r', '30', '-movflags', '+faststart', out], { stdio: ['pipe', 'inherit', 'inherit'] });
const t0 = Date.now(); let n = 0;
for (let f = a; f <= b; f += every) {
  const url = await page.evaluate(f => window.renderFrame(f), f);
  const buf = Buffer.from(url.split(',')[1], 'base64');
  if (stills) fs.writeFileSync(path.join(stills, `f${String(f).padStart(4, '0')}.jpg`), buf);
  else if (!ff.stdin.write(buf)) await new Promise(ok => ff.stdin.once('drain', ok));
  n++; if (n % 30 === 0) console.log(`frame ${f}  ${((Date.now() - t0) / n / 1000).toFixed(2)} s/frame`);
}
if (ff) { ff.stdin.end(); await new Promise(ok => ff.on('close', ok)); }
const secs = (Date.now() - t0) / 1000;
console.log(JSON.stringify({ frames: n, seconds: +secs.toFixed(1), per_frame: +(secs / n).toFixed(3), w: W, h: H }));
await browser.close(); srv.close();
