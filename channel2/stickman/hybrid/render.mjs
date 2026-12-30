// Hybrid episode renderer (Minute Mayhem, 2026-12-14): shots.json (SHOTSCRIPT) + words.json (narration timing) -> frames
// -> out/silent.mp4, out/cover.jpg, out/sheet.png, out/timeline.json. Characters = 2D cards, sets = pro.js (no per-episode code).
//   node channel2/stickman/hybrid/render.mjs <episode dir> <out dir> [--fps 30] [--w 1080 --h 1920] [--pages 3] [--sheet-only] [--shots 0,3 (sheet: only these)]
//        [--words <words.json> (default <episode dir>/words.json)] [--strict (a page error or unknown scene = exit 1)]
//   An episode's own sets (<episode dir>/sets.js, see scenes.js) are loaded when present. Writes out/assets_used.json.
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright');
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { execFileSync } from 'node:child_process';
const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : d; };
const [epDir, out] = process.argv.slice(2).filter((a, i, A) => !a.startsWith('--') && !(A[i - 1] || '').startsWith('--'));
const FPS = +arg('fps', 30), W = +arg('w', 1080), H = +arg('h', 1920), PAGES = +arg('pages', 3), SHEET_ONLY = process.argv.includes('--sheet-only'), STRICT = process.argv.includes('--strict');
const here = path.dirname(new URL(import.meta.url).pathname), root = path.resolve(here, '../../..');
const ep = JSON.parse(fs.readFileSync(path.join(epDir, 'shots.json'), 'utf8'));
const words = JSON.parse(fs.readFileSync(arg('words', path.join(epDir, 'words.json')), 'utf8'));
fs.mkdirSync(out, { recursive: true });

// ---------- timeline from the narration's word times ----------
const norm = s => s.toLowerCase().replace(/[^a-z0-9]/g, '');
const toks = words.map(w => norm(w.w));
let from = 0;
function anchor(phrase, ordered = true) {
  const p = phrase.split(/\s+/).map(norm).filter(Boolean);
  for (let i = ordered ? from : 0; i <= toks.length - p.length; i++) if (p.every((t, j) => toks[i + j] === t)) { if (ordered) from = i; return i; }
  throw new Error(`anchor not found in the narration: "${phrase}"`);
}
const vEnd = words[words.length - 1].e, END = +(vEnd + (ep.hold_end_s ?? 1.5)).toFixed(3);
const at = i => i === 0 ? 0 : Math.max(0, words[i].s - 0.06);
from = 0; const shots = ep.shots.map(s => ({ ...s, t0: at(anchor(s.at)) }));
shots.forEach((s, i) => { s.t1 = i + 1 < shots.length ? shots[i + 1].t0 : END; s.dur = +(s.t1 - s.t0).toFixed(3); });
from = 0; const caps = ep.caps.map(c => ({ ...c, t0: at(anchor(c.at)) }));
caps.forEach((c, i) => { c.t1 = i + 1 < caps.length ? caps[i + 1].t0 : END; });
const time = a => a === 'END' ? END : words[anchor(a, false)].s;
const sfx = (ep.sfx || []).map(x => x.at ? { ...x, t: +(time(x.at) + (x.offset || 0)).toFixed(3) } : { ...x, t: +time(x.from).toFixed(3), t_end: +time(x.to).toFixed(3) });
const bad = shots.filter(s => s.dur < 0.6 || s.dur > 6); if (bad.length) console.log('warning: shot lengths', bad.map(s => `${s.at}: ${s.dur}s`).join(', '));
fs.writeFileSync(path.join(out, 'timeline.json'), JSON.stringify({ end: END, voice_end: vEnd, fps: FPS,
  voice_first: [2.0, 1.3],                       // audio.py: the narrator levelled, effects dip while he speaks (owner 2026-12-30)
  shots: shots.map(s => ({ at: s.at, scene: s.scene, t0: s.t0, t1: s.t1, desc: s.desc })), caps: caps.map(c => ({ cap: c.cap, t0: c.t0, t1: c.t1 })), sfx }, null, 1));
console.log(`timeline: ${shots.length} shots, ${caps.length} captions, ${END.toFixed(1)} s (voice ${vEnd.toFixed(1)} s); longest shot ${Math.max(...shots.map(s => s.dur)).toFixed(2)} s`);

// ---------- browser ----------
const types = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript' };
const srv = http.createServer((q, r) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0]));
  if (!f.startsWith(root) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'content-type': types[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r); });
await new Promise(ok => srv.listen(0, ok));
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const ERRORS = [], USED = new Set(), rel = path.relative(root, path.resolve(epDir));
const EPQ = fs.existsSync(path.join(epDir, 'sets.js')) ? '&ep=' + encodeURIComponent(rel) : '';
const collect = async page => (await page.evaluate(() => [...(window.ASSETS_USED || [])])).forEach(x => USED.add(x));
async function newPage() {
  const page = await browser.newPage({ viewport: { width: W, height: H } });
  page.on('pageerror', e => { console.log('page error:', e.message); ERRORS.push(e.message); }); page.on('console', m => { if (m.type() === 'error') console.log('page:', m.text()); });
  await page.goto(`http://localhost:${srv.address().port}/channel2/stickman/hybrid/hybrid.html?w=${W}&h=${H}${EPQ}`);
  await page.waitForFunction(() => window.ready === true, null, { timeout: 120000 }); return page;
}
const shotAt = t => shots.findIndex(s => t >= s.t0 && t < s.t1);
const capAt = t => caps.find(c => t >= c.t0 && t < c.t1);
async function draw(page, cur, t, file, capOverride) {
  const si = Math.max(0, shotAt(t)), s = shots[si];
  if (cur.si !== si) { await page.evaluate(([n, o]) => window.shot(n, o), [s.scene, { ...(s.opts || {}), cam: s.cam, move: s.move }]); cur.si = si; }
  const c = capOverride ? { cap: capOverride, tag: true } : capAt(t);
  await page.evaluate(([tt, d, cap, tag]) => window.frame(tt, d, cap, tag), [t - s.t0, s.dur, c ? c.cap : null, c && c.tag ? ep.fiction : null]);
  await page.screenshot({ path: file, type: 'jpeg', quality: 90 });
}

// cover (frame-0 thumbnail with the full hook caption) + review sheet (the middle of every shot)
{ const page = await newPage(), cur = {};
  const cv = ep.cover || { shot: 0, t: 0.8 }; if (!arg('shots', '')) await draw(page, cur, shots[cv.shot].t0 + cv.t, path.join(out, 'cover.jpg'), cv.cap);
  const sd = path.join(out, 'sheet'); fs.mkdirSync(sd, { recursive: true }); const files = [];
  const pick = arg('shots', '') ? arg('shots', '').split(',').map(Number) : null;
  for (const [i, s] of shots.entries()) { if (pick && !pick.includes(i)) continue; const f = path.join(sd, `${String(i).padStart(2, '0')}.jpg`); await draw(page, cur, (s.t0 + s.t1) / 2, f); files.push(f); }
  const cols = 5, rows = Math.ceil(files.length / cols), tw = 270, th = 480;
  if (files.length > 1) execFileSync('ffmpeg', ['-v', 'error', '-y', ...files.flatMap(f => ['-i', f]), '-filter_complex',
    files.map((_, i) => `[${i}]scale=${tw}:${th}[s${i}]`).join(';') + ';' + files.map((_, i) => `[s${i}]`).join('') +
    `xstack=inputs=${files.length}:layout=` + files.map((_, i) => `${(i % cols) * tw}_${Math.floor(i / cols) * th}`).join('|') + `:fill=black`, path.join(out, 'sheet.png')]);
  console.log(`cover + sheet (${files.length} shots, ${cols}x${rows})`); await collect(page); await page.close(); }

if (!SHEET_ONLY) {
  const N = Math.ceil(END * FPS), fd = path.join(out, 'frames'); fs.mkdirSync(fd, { recursive: true });
  const t0 = Date.now(), per = Math.ceil(N / PAGES); let done = 0;
  await Promise.all([...Array(PAGES)].map(async (_, k) => { const page = await newPage(), cur = {};
    for (let f = k * per; f < Math.min(N, (k + 1) * per); f++) { await draw(page, cur, f / FPS, path.join(fd, `${String(f).padStart(5, '0')}.jpg`));
      if (++done % 150 === 0) console.log(`frames ${done}/${N} (${((Date.now() - t0) / done).toFixed(0)} ms/frame)`); } await collect(page); await page.close(); }));
  execFileSync('ffmpeg', ['-v', 'error', '-y', '-framerate', String(FPS), '-i', path.join(fd, '%05d.jpg'), '-c:v', 'libx264', '-preset', 'medium', '-crf', '18',
    '-pix_fmt', 'yuv420p', '-movflags', '+faststart', path.join(out, 'silent.mp4')]);
  console.log(`silent.mp4: ${N} frames in ${((Date.now() - t0) / 60000).toFixed(1)} min`);
}
fs.writeFileSync(path.join(out, 'assets_used.json'), JSON.stringify([...USED].sort(), null, 1));
await browser.close(); srv.close();
if (STRICT && ERRORS.length) { console.log(`STRICT: ${ERRORS.length} page error(s): the scenes must render without errors`); process.exit(1); }
