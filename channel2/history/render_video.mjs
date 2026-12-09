// Render an episode with headless Chromium (pre-installed Playwright) and ffmpeg. No GPU, no paid service.
//   node render_video.mjs EP WORDS.json OUT.mp4 [--fps 30] [--workers 3]      -> silent 1080x1920 H.264
//   node render_video.mjs EP WORDS.json SHEET.jpg --sheet [--every 0.5] [--cols 8]   -> contact sheet (scaled frames)
import http from 'http'; import fs from 'fs'; import path from 'path'; import os from 'os'; import { spawn, execFileSync } from 'child_process';
import { createRequire } from 'module'; const { chromium } = createRequire(import.meta.url)('playwright');
const root = path.dirname(new URL(import.meta.url).pathname), [ep, words, out] = process.argv.slice(2);
const opt = (k, d) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : d; }, flag = k => process.argv.includes('--' + k);
const types = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json' };
const srv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]);
  const f = u === '/words.json' ? path.resolve(words) : path.join(root, u);
  if (!fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'Content-Type': types[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r); }).listen(0);
const url = `http://127.0.0.1:${srv.address().port}/player.html?ep=${ep}&words=/words.json`;
const b = await chromium.launch();
async function page() { const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  p.on('pageerror', e => console.log('error:', e.message)); p.on('console', m => m.type() === 'error' && console.log('page:', m.text()));
  await p.goto(url); await p.waitForFunction(() => document.title === 'ready', null, { timeout: 60000 }); return p; }
const p0 = await page(), dur = await p0.evaluate(() => window.duration), fps = +opt('fps', 30), N = Math.ceil(dur * fps);
console.log(`duration ${dur.toFixed(2)} s, ${N} frames`);
if (opt('events')) {                                   // --events OUT.json -> the episode's SFX + music cues for audio.py
  fs.writeFileSync(opt('events'), JSON.stringify({ ...(await p0.evaluate(() => window.events())), duration: dur, overlay_at: await p0.evaluate(() => window.overlayAt()) })); console.log('wrote', opt('events'));
} else if (opt('frames')) {                                    // --frames 1.0,5.3,... -> one strip of half-size stills
  const ts = opt('frames').split(',').map(Number), tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'fr'));
  for (const [i, t] of ts.entries()) fs.writeFileSync(path.join(tmp, `f${i}.jpg`), Buffer.from((await p0.evaluate(([t]) => window.frame(t, 0.5, 0.9), [t])).split(',')[1], 'base64'));
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', ...ts.flatMap((_, i) => ['-i', path.join(tmp, `f${i}.jpg`)]), '-filter_complex', ts.length > 1 ? `hstack=${ts.length}` : 'null', out]);
  console.log('wrote', out);
} else if (flag('sheet')) {                                     // contact sheet: frames every --every s, tiled
  const every = +opt('every', 0.5), cols = +opt('cols', 8), sc = 0.2, tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'sheet'));
  const times = []; for (let t = 0.02; t < dur; t += every) times.push(t);
  for (const [i, t] of times.entries()) fs.writeFileSync(path.join(tmp, `f${String(i).padStart(4, '0')}.jpg`), Buffer.from((await p0.evaluate(([t, s]) => window.frame(t, s, 0.85), [t, sc])).split(',')[1], 'base64'));
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', path.join(tmp, 'f%04d.jpg'), '-vf', `drawtext=text='%{n}':x=6:y=6:fontsize=20:fontcolor=white:box=1:boxcolor=black,tile=${cols}x${Math.ceil(times.length / cols)}:padding=4`, '-frames:v', '1', out]);
  console.log('wrote', out, `(frame n = ${every} s * n)`);
} else {
  const workers = +opt('workers', 3), per = Math.ceil(N / workers), parts = [];
  const job = async (k, p) => { const a = k * per, z = Math.min(N, a + per), part = out.replace(/\.mp4$/, `.part${k}.mp4`); parts[k] = part;
    const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', part], { stdio: ['pipe', 'inherit', 'inherit'] });
    for (let f = a; f < z; f++) { const d = await p.evaluate(t => window.frame(t, 1, 0.93), f / fps);
      if (!ff.stdin.write(Buffer.from(d.split(',')[1], 'base64'))) await new Promise(r => ff.stdin.once('drain', r));
      if ((f - a) % 150 === 0) console.log(`worker ${k}: ${f - a}/${z - a}`); }
    ff.stdin.end(); await new Promise(r => ff.on('close', r)); };
  const pages = [p0]; for (let k = 1; k < workers; k++) pages.push(await page());
  await Promise.all(pages.map((p, k) => job(k, p)));
  const list = out + '.txt'; fs.writeFileSync(list, parts.map(x => `file '${path.resolve(x)}'`).join('\n'));
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', list, '-c', 'copy', out]); parts.forEach(x => fs.unlinkSync(x)); fs.unlinkSync(list);
  console.log('wrote', out);
}
await b.close(); srv.close();
