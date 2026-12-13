// Motion and composition kit 2 (stage 4): stepped "sakuga" timing, spring keyframes, impact frames, manga focus
// lines, motion arcs, multi-plane parallax with depth blur and haze, comic-page panels. Ideas from the study of
// Lemo Opuscar (comic-history, TECHNIQUE.md) and Video ShotCraft (sakuga-timing-shift, depth-layer-moves,
// tension-camera-moves), written from scratch for our Canvas engine. Additions only. Index: engine/CAPABILITIES.md.
import { INK, PAL, LINE, rng, fillStroke, stroke } from './style.js';
import { clamp, lerp, ease } from './kit.js';

const W = 1080, H = 1920, TAU = Math.PI * 2;

// --------------------------------------------------------------- timing
// stepped time: characters "on twos" (fps 12) or "on threes" (fps 10) feel hand-made; keep the camera on real time.
export const steps = (t, fps = 12) => Math.floor(t * fps) / fps;
// "on threes, then on ones": stepped until `at`, smooth after (the switch itself marks the climax)
export const sakuga = (t, at, fps = 10) => t < at ? steps(t, fps) : t;
// spring keyframe: 0 -> 1 from `at`, with overshoot and settle (freq Hz, damp); use for hops, strikes, pops, landings
export function spring(t, at, freq = 3.2, damp = 5.5) { const k = t - at; if (k <= 0) return 0; return 1 - Math.exp(-damp * k) * Math.cos(TAU * freq * k); }
// a held, trembling pose before a strike: returns an offset in px (wind-up) that stops at `at`
export const windup = (t, at, d = 0.5, amp = 6) => (t > at - d && t < at) ? Math.sin(t * 70) * amp * (t - at + d) / d : 0;
// squash and stretch for a body landing or launching: returns [sx, sy] keeping the volume
export function squash(t, at, amt = 0.25, d = 0.35) { const k = t - at; if (k < 0 || k > d) return [1, 1]; const s = amt * Math.exp(-k * 12) * Math.cos(k * 40); return [1 + s, 1 / (1 + s)]; }

// --------------------------------------------------------------- impact grammar
// two-frame impact: the frame turns to ink with focus lines on the subject (a climax marker; at most ~2 per film)
export function impactFrame(c, t, at, x = 540, y = 900, d = 0.07) { if (t < at || t > at + d) return; c.save(); c.setTransform(1, 0, 0, 1, 0, 0); c.globalCompositeOperation = 'difference'; c.fillStyle = '#ffffff'; c.fillRect(0, 0, W, H); c.restore(); focusLines(c, x, y, 1, 7, '#fff'); }
// manga focus lines converging on (x, y): k 0..1 strength, seed changes the pattern every few frames
export function focusLines(c, x, y, k = 1, seed = 3, col = INK) { if (k <= 0) return; const r = rng(seed); c.save(); c.setTransform(1, 0, 0, 1, 0, 0); c.fillStyle = col; c.globalAlpha = 0.85 * clamp(k);
  for (let i = 0; i < 90; i++) { const a = r() * TAU, r0 = 300 + r() * 280, w = 0.006 + r() * 0.012; c.beginPath(); c.moveTo(x + Math.cos(a) * r0, y + Math.sin(a) * r0); c.lineTo(x + Math.cos(a - w) * 2400, y + Math.sin(a - w) * 2400); c.lineTo(x + Math.cos(a + w) * 2400, y + Math.sin(a + w) * 2400); c.closePath(); c.fill(); } c.restore(); }
// motion arcs behind a fast limb or object: a fading arc from angle a0 to a1 around (x, y) radius r
export function motionArcs(c, x, y, r, a0, a1, k = 1, col = '#ffffff') { if (k <= 0) return; for (let i = 0; i < 3; i++) { c.beginPath(); c.arc(x, y, r - i * 18, a0, a1, a1 < a0); stroke(c, 1, 10 - i * 3, `rgba(255,255,255,${0.75 * k - i * 0.2})`); } }
// a hat (or any object) knocked off on impact: returns {x, y, rot} offsets for the object, back on the head after `d`
export function knockOff(t, at, d = 0.9, h = 260) { const k = (t - at) / d; if (k <= 0 || k >= 1) return { x: 0, y: 0, rot: 0 }; return { x: Math.sin(k * Math.PI) * 40, y: -4 * h * k * (1 - k), rot: k * TAU }; }

// --------------------------------------------------------------- multi-plane depth (Disney multiplane principle)
// layers: [{ d: parallax factor (0.3 far, 1 action plane, 1.5 near foreground), draw(c), blur px, haze 0..1, sat 0..1 }]
// cam: { x, y, z } world position the camera looks at (the action plane moves 1:1). Far and near layers get blur and haze
// so the viewer's eye stays on the sharp action plane.
export function layers(c, cam, list, o = {}) {
  for (const L of list) { const d = L.d ?? 1, z = 1 + ((cam.z || 1) - 1) * d;
    c.save(); c.translate(540, H * (o.ay ?? 0.5)); c.scale(z, z); c.translate(-540 - ((cam.x ?? 540) - 540) * d, -H * (o.ay ?? 0.5) - ((cam.y ?? 960) - 960) * d);
    const f = []; if (L.blur) f.push(`blur(${L.blur}px)`); if (L.sat != null) f.push(`saturate(${L.sat})`); if (f.length) c.filter = f.join(' ');
    L.draw(c); c.filter = 'none';
    if (L.haze) { c.setTransform(1, 0, 0, 1, 0, 0); c.fillStyle = `rgba(${o.hazeCol || '226,232,240'},${L.haze})`; c.fillRect(0, 0, W, H); }
    c.restore(); }
}

// --------------------------------------------------------------- comic page panels (parallel scenes, before/after, reaction splits)
// rects: [[x, y, w, h], ...] in screen px; fns[i](c, rect) draws panel i inside its own clip. o: { gutter colour, slant, k (pop in) }
export function panels(c, rects, fns, o = {}) {
  c.save(); c.setTransform(1, 0, 0, 1, 0, 0); c.fillStyle = o.gutter || PAL.paper; c.fillRect(0, 0, W, H); c.restore();
  rects.forEach((r0, i) => { const k = o.k == null ? 1 : clamp(o.k * rects.length - i), s = 0.85 + 0.15 * ease.back(k); if (k <= 0) return;
    const [x, y, w, h] = r0, cx = x + w / 2, cy = y + h / 2;
    c.save(); c.translate(cx, cy); c.scale(s, s); c.rotate((o.tilt || 0) * (i % 2 ? 1 : -1)); c.translate(-cx, -cy);
    c.beginPath(); c.rect(x, y, w, h); c.save(); c.clip(); fns[i](c, r0); c.restore(); c.lineWidth = LINE.main * 1.3; c.strokeStyle = INK; c.strokeRect(x, y, w, h); c.restore(); });
}
// common layouts for 1080x1920 (gutter 24): two rows, three rows, a big top + two small, a diagonal split
export const LAYOUT = {
  two: [[24, 24, 1032, 924], [24, 972, 1032, 924]],
  three: [[24, 24, 1032, 608], [24, 656, 1032, 608], [24, 1288, 1032, 608]],
  bigTop: [[24, 24, 1032, 1100], [24, 1148, 504, 748], [552, 1148, 504, 748]],
  side: [[24, 24, 504, 1872], [552, 24, 504, 1872]],
};
export { lerp, ease };
