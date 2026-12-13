// The episode scaffold every Minute Mayhem episode used to copy (~100 lines): word timing T(), caption chunks,
// the shot list, SFX/music cues, the draw loop (camera, push-in, transitions, vignette, captions, grain) and the
// Mayhem Meter ONLY on the beats the episode names (STYLE_GUIDE rule 13). Addition only: older episodes keep their own.
//
//   import { episode } from '../engine/episode.js';
//   const ep = episode({ key: /^(1838|pastries)$/i, overlayAt: 18.4, build });
//   export const { T, setup, duration, events, draw, overlayAt } = ep;
//   function build({ T, shot, sfx, music, meter, words }) {   // returns the end time (s)
//     shot(0, T('fleet'), (c, t, lt, k) => { ... }, { cam: lt => camOn(SANTA, 'face', 0.5), in: ['whip', 0.3] });
//     meter(T('war'), T('war') + 2, 6);  sfx(T('bang'), 'bang');  music(0, 'playful');  return words.at(-1).e + 1.2;
//   }
import { PAL, rng, caption, mayhemMeter } from './style.js';
import { clamp, ease, vignette, wash } from './kit.js';
import { cached } from './sets.js';
import { applyCam, transition } from './direction.js';

const W = 1080, H = 1920;
const norm = w => w.toLowerCase().replace(/[^a-z0-9-]/g, '');

export function episode(cfg) {
  let WORDS = [], CAPS = [], GRAIN, END = 0;
  const SHOTS = [], SFX = [], MUSIC = [], METER = [];
  const T = (w, after = 0) => { const x = WORDS.find(k => k.s >= after - 1e-3 && norm(k.w) === w); if (!x) throw new Error('no word ' + w + ' after ' + after); return x.s; };
  const api = {
    T,
    shot: (a, b, f, o = {}) => SHOTS.push({ a, b, f, o }),
    sfx: (t, k, g = 1) => SFX.push([+t.toFixed(3), k, g]),
    music: (t, mood) => MUSIC.push([+t.toFixed(3), mood]),
    meter: (a, b, level) => METER.push({ a, b, level }),           // 2-4 short beats per episode, never frame 0
  };
  const duration = () => { if (!END) { END = cfg.build({ ...api, words: WORDS }); SHOTS.sort((x, y) => x.a - y.a); } return END; };
  function setup(data) {
    WORDS = data.words;
    GRAIN = cached('grain', W, H, g => { const img = g.createImageData(W, H), r = rng(11); for (let i = 0; i < img.data.length; i += 4) { const v = r() * 255; img.data[i] = img.data[i + 1] = img.data[i + 2] = v; img.data[i + 3] = 12; } g.putImageData(img, 0, 0); });
    let cur = []; const flush = () => { if (cur.length) CAPS.push({ s: cur[0].s, words: cur.map(x => x.w.replace(/[^\w,'-]/g, '').toUpperCase()) }); cur = []; };
    WORDS.forEach(x => { cur.push(x); if (x.end || x.comma || cur.length === 3 || (cur.length === 2 && x.w.length > 8)) flush(); }); flush();
    CAPS.forEach((cp, i) => cp.e = i + 1 < CAPS.length ? Math.min(CAPS[i + 1].s, cp.s + 2.2) : cp.s + 1.2);
    if (cfg.setup) cfg.setup(data);
  }
  function draw(c, t) {
    duration();
    const s = SHOTS.find(x => t >= x.a && t < x.b) || SHOTS[SHOTS.length - 1], lt = t - s.a, k = clamp(lt / Math.max(0.01, s.b - s.a)), o = s.o;
    c.save(); c.fillStyle = PAL.paper; c.fillRect(0, 0, W, H);
    if (o.bg) o.bg(c, t, lt, k);                                    // screen-space backdrop (skies, sunbursts): not zoomed
    const push = o.push ?? 0.04, z = 1 + push * (1 - ease.out(clamp(lt / 0.4)));
    c.translate(540, 960); c.scale(z, z); c.translate(-540, -960);
    const [tk, td] = o.in || ['cut', 0], tp = td ? clamp(lt / td) : 1;
    if (tk === 'whip' && tp < 1) c.translate((o.dir || 1) * W * 0.9 * (1 - ease.out(tp)), 0);
    if (o.cam) applyCam(c, o.cam(lt, t, k));
    const tt = o.time ? s.a + o.time(lt) : t;                        // time remap: freeze frames, slow motion (direction.js)
    s.f(c, tt, tt - s.a, k);
    c.restore();
    if (tp < 1) transition(c, tk, tp, o);
    if (o.over) o.over(c, t, lt, k);                                // screen-space overlays (rain, confetti) above the world
    if (o.vignette !== 0) vignette(c, o.vignette ?? 0.3);
    if (!o.noCaption) { const cp = CAPS.find(x => t >= x.s && t < x.e);
      if (cp) { const key = cfg.key ? cp.words.map((w, i) => cfg.key.test(w.replace(/,/g, '')) ? i : -1).filter(i => i >= 0) : [];
        caption(c, 1, 540, cfg.captionY || 1640, cp.words.join(' '), key, 0.85 + 0.15 * ease.back(clamp((t - cp.s) / 0.18))); } }
    const m = METER.find(x => t >= x.a && t < x.b);
    if (m && t > 0.5) { const mk = Math.min(1, (t - m.a) / 0.25, (m.b - t) / 0.25); c.save(); c.globalAlpha = clamp(mk); mayhemMeter(c, 1, 190, 175, m.level); c.restore(); }
    if (lt < 0.05 && s.a > 0 && tk === 'cut') wash(c, '#fff6df', 0.25);
    if (GRAIN) c.drawImage(GRAIN, 0, 0);
  }
  return { T, setup, duration, draw, events: () => { duration(); return { sfx: SFX, music: MUSIC.length ? MUSIC : [[0, 'playful']] }; },
           overlayAt: () => cfg.overlayAt, shots: () => { duration(); return SHOTS.map(x => [x.a, x.b, (x.o.in || ['cut'])[0]]); } };
}
