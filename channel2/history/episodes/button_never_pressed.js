// STICKMAN DIVISION proof of concept (private, 2026-12-13): "The Button That Should Never Be Pressed". Wordless,
// ~26.5 s, loops: the last frame is the first. One continuous world (state = f(time)); shots only change the camera.
// Cast: PIP (stickman, orange tuft + scarf: the recurring hero) and THE BIG ONE (a giant stickman, blue tuft).
// Reuses: engine/stick.js (rig, IK, squash, smears), physics.js ballistic/wobble/impactShake, direction.js cameras,
// emotes, debris, smoke, dizzy, motion.js impact frames/focus lines, audio.py SFX + music moods, episode.js scaffold.
import { rng } from '../engine/style.js';
import { clamp, lerp, ease, seg } from '../engine/kit.js';
import { episode } from '../engine/episode.js';
import { camAt, camMove, handheld, kick, emote, debris, smoke, dizzy, impactRings, slowmo } from '../engine/direction.js';
import { impactFrame, focusLines } from '../engine/motion.js';
import { wobble, impactShake } from '../engine/physics.js';
import { cycle } from '../engine/rig.js';
import { stick, smear, speedLines, STICK_INK } from '../engine/stick.js';
import { glow } from '../engine/weather.js';

const TAU = Math.PI * 2, H = 620, LL = H * 0.24, FY = 1560, B = [650, 1140], PX0 = 210, INK = STICK_INK;
const sg = (t, a, b) => clamp((t - a) / (b - a));
const L = (a, b, k) => Array.isArray(a) ? a.map((v, i) => lerp(v, b[i], k)) : lerp(a, b, k);
const mixPose = (a, b, k) => { const o = {}; for (const key of new Set([...Object.keys(a), ...Object.keys(b)])) o[key] = key in a && key in b ? L(a[key], b[key], k) : (k < 0.5 ? a[key] ?? b[key] : b[key] ?? a[key]); return o; };
const STAND = { lean: 0.03, tilt: 0, armL: [0.25, -0.2], armR: [0.12, -0.25] };

// ---------------------------------------------------------------- PIP: where he is and what he does at time t
function pipA(t) {   // the opening (and the loop's last beat): crouched sneak, finger creeping toward the button
  const near = ease.io(sg(t, 0, 1.0)), back = ease.out(sg(t, 1.5, 1.85)), jab = ease.in(sg(t, 1.85, 1.95)), tr = t > 1.0 && t < 1.5 ? Math.sin(t * 60) * 3 : 0;
  let tg = L([B[0] - 135, B[1] - 34], [B[0] - 58, B[1] - 24], near); tg = L(tg, [B[0] - 200, B[1] - 50], back); tg = L(tg, [B[0] - 2, B[1] - 12], jab);
  return { x: PX0, y: FY, feet: [-120, 95], hipH: LL * 1.38 + 8 * Math.sin(t * 2.4), pose: { lean: 0.55 - back * 0.12 + jab * 0.15, tilt: -0.18, armL: [-0.5, 0.9] },
    reachR: [tg[0], tg[1] + tr], point: true, expr: t < 1.0 ? 'curious' : t < 1.5 ? 'sly' : 'determined', gaze: t > 1.0 && t < 1.5 ? [-0.2, 0.5] : [0.7, 0.1], wind: 0.08 };
}
function pip(t) {
  if (t < 2.05) return pipA(t);
  if (t < 3.0) {      // stands up, proud of himself; looks around; then up at the ceiling hatch
    const k = ease.out(sg(t, 2.05, 2.4)), up = ease.out(sg(t, 2.55, 2.75)), a = pipA(2.04);
    return { x: lerp(PX0, 360, k), y: FY, feet: [lerp(-120, -60, k), lerp(95, 55, k)], hipH: lerp(a.hipH, LL * 1.9, k), pose: mixPose({ ...a.pose, armR: [1.3, -0.4] }, { ...STAND, tilt: -0.45 * up, armR: [0.3 + up * 1.2, 0.4] }, k),
      expr: up > 0.3 ? 'shock' : 'smug', gaze: up > 0.3 ? [0.2, -1] : [0.6, 0], wind: 0.1 };
  }
  if (t < 4.6) {      // SPLASH: squashed by a bucket of water, then the deadpan look at us
    const w = wobble(t, 3.0, 0.3, 14, 6), sq = t < 3.2 ? [1.25, 0.72] : [1 - w * 0.5, 1 + w];
    return { x: 360, y: FY, feet: [-60, 55], hipH: LL * (t < 3.25 ? 1.55 : 1.85), pose: { lean: 0.02, tilt: t < 3.3 ? -0.1 : 0.05, armL: [0.05, 0], armR: [0.02, 0] }, sq, wet: 1, expr: t < 3.35 ? 'pain' : 'deadpan', gaze: [-0.25, 0.35], wind: 0, t };
  }
  if (t < 5.4) {      // shakes himself dry like a dog
    const s = Math.sin(t * 46) * (1 - sg(t, 5.1, 5.4));
    return { x: 360, y: FY, feet: [-60, 55], hipH: LL * 1.8, pose: { lean: 0.12 * s, tilt: 0.45 * s, armL: [0.6 + 0.4 * s, -0.4], armR: [0.6 - 0.4 * s, -0.4] }, wet: lerp(1, 0.2, sg(t, 4.6, 5.4)), expr: 'pain', wind: Math.abs(s), t };
  }
  if (t < 6.05) {     // squints at the button and marches up to it
    const k = sg(t, 5.5, 6.0), cy = cycle('walk', t, 2.2, 0.8);
    return { x: lerp(360, 440, ease.io(k)), y: FY, pose: k > 0 && k < 1 ? { ...cy.pose, lean: 0.1 } : { ...STAND, lean: 0.08 }, wet: 0.2, expr: 'squint', gaze: [0.8, 0.1], wind: 0.15, t };
  }
  if (t < 6.45) {     // second press: a quick jab
    const j = ease.in(sg(t, 6.15, 6.3));
    return { x: 440, y: FY, feet: [-50, 60], hipH: LL * 1.86, pose: { ...STAND, lean: 0.12 + j * 0.1, armL: [-0.5, -0.4] }, reachR: L([B[0] - 120, B[1] - 60], [B[0] + 2, B[1] - 12], j), point: true, expr: 'determined', gaze: [0.8, 0.2] };
  }
  if (t < 8.06) {     // LAUNCH plate: up into the ceiling, stuck, peel off, fall flat
    const hip0 = FY - LL * 1.9, hit = 6.85, rel = 7.3;
    let hy, rot = 0, sq = [1, 1], pose, expr;
    if (t < hit) { const tt = t - 6.45; hy = Math.max(520, hip0 - 2600 * tt + 1600 * tt * tt); rot = -0.4 * sg(t, 6.45, hit); sq = [0.82, 1.3]; pose = { lean: 0, tilt: -0.1, armL: [2.9, 0], armR: [2.9, 0], legL: [0.1, 0], legR: [-0.1, 0] }; expr = 'shock'; }
    else if (t < rel) { hy = 520; sq = [1.22, 0.86]; pose = { lean: 0, tilt: 0, armL: [2.6, 0.2], armR: [-2.6, -0.2], legL: [0.5, 0], legR: [-0.5, 0] }; expr = 'pain'; }
    else { const tt = t - rel; hy = 520 + 1600 * tt * tt; rot = Math.PI / 2 * ease.in(sg(t, rel, 8.0)); pose = { lean: 0, tilt: 0, armL: [2.4, 0.3], armR: [2.2, 0.2], legL: [0.3, 0.2], legR: [-0.2, 0.3] }; expr = 'scared'; }
    hy = Math.min(hy, FY - 40);
    return { x: 470, y: FY, air: [470, hy], rot, sq, pose, expr, wind: 0.9, t, shadowY: FY };
  }
  if (t < 9.9) {      // lying flat, dizzy; then gets up
    const up = ease.io(sg(t, 9.2, 9.9)), b = wobble(t, 8.06, 0.25, 16, 7);
    return { x: 470, y: FY, air: [470, lerp(FY - 40, FY - LL * 1.4, up)], rot: Math.PI / 2 * (1 - up), sq: [1 + b, 1 - b], pose: mixPose({ lean: 0, tilt: 0, armL: [2.4, 0.3], armR: [2.2, 0.2], legL: [0.3, 0.2], legR: [-0.2, 0.3] }, { lean: 0.4, tilt: 0, armL: [0.8, 0.3], armR: [0.9, 0.3], legL: [1.2, -1.7], legR: [0.3, -1.2] }, up),
      expr: up > 0.6 ? 'deadpan' : 'dazed', wind: 0, t, shadowY: FY };
  }
  if (t < 10.5) {     // stands, cracks his knuckles; IDEA
    const k = ease.out(sg(t, 9.9, 10.1)), cr = Math.sin(t * 30) * 0.15 * (t > 10.1 && t < 10.35 ? 1 : 0);
    return { x: 470, y: FY, feet: [-60, 55], hipH: lerp(LL * 1.4, LL * 1.88, k), pose: { lean: 0.1, tilt: 0, armL: [1.5 + cr, 1.2], armR: [1.4 - cr, 1.2] }, expr: t > 10.35 ? 'sly' : 'angry', gaze: t > 10.35 ? [1, 0.2] : [0.5, 0], t };
  }
  if (t < 11.0) {     // walks to the broom by the crate
    const k = sg(t, 10.5, 11.0), cy = cycle('walk', t, 2.4, 0.9);
    return { x: lerp(470, 930, ease.io(k)), y: FY, pose: { ...cy.pose, lean: 0.12 }, expr: 'sly', gaze: [0.8, 0], wind: 0.3, t };
  }
  if (t < 13.25) {    // broom: crouched behind the crate (facing left), pokes the button from a safe distance
    const g = ease.out(sg(t, 11.0, 11.5)), dn = ease.io(sg(t, 11.5, 12.0)), poke = ease.in(sg(t, 12.25, 12.4)) * (1 - ease.out(sg(t, 12.5, 12.8)));
    const bx = lerp(B[0] + 40, B[0] + 2, poke);
    return { x: 930, y: FY, flip: true, feet: [-110, 90], hipH: lerp(LL * 1.88, LL * 1.3, dn), pose: { lean: lerp(0.1, 0.35, dn), tilt: -0.1, armL: [1.2, 0.3], armR: [1.3, 0.2] },
      reachR: [lerp(930 - 120, 930 - 150, g), lerp(1250, 1300, dn)], reachL: [lerp(930 - 60, 930 - 80, g), lerp(1290, 1330, dn)], broom: { tip: [bx, B[1] - 14] , k: g },
      expr: t < 12.5 ? 'sly' : 'smug', gaze: [0.9, t < 12.5 ? 0.3 : -0.2], t };
  }
  if (t < 14.9) return { offstage: true };          // punched into the camera (drawn in screen space)
  if (t < 16.4) {     // climbs back into frame (front), glares; glove waves goodbye and retracts; steam
    const k = ease.out(sg(t, 14.9, 15.4));
    return { x: 300, y: 1860, h: 760, feet: [-70, 60], hipH: lerp(LL * 0.6, LL * 1.88, k) * 760 / H, pose: { lean: 0.2 - 0.1 * k, tilt: 0, armL: [0.6, -1.6], armR: [0.6, -1.6] }, expr: t < 15.5 ? 'pain' : 'furious', gaze: [0.9, -0.2], t, steam: t > 15.5 };
  }
  if (t < 17.55) {    // CHARGE: runs at the button, leaps, slams both fists down
    const run = sg(t, 16.4, 17.05), cy = cycle('run', t, 3.2, 1.1), x = lerp(120, 470, ease.in(run));
    if (t < 17.05) return { x, y: FY, pose: { ...cy.pose, lean: 0.35 }, expr: 'furious', gaze: [1, 0], wind: 1, t, run: true };
    const k = sg(t, 17.05, 17.55), hy = lerp(FY - LL * 1.9, FY - LL * 1.4, k) - Math.sin(k * Math.PI) * 330;
    return { x: lerp(470, 520, k), y: FY, air: [lerp(470, 520, k), hy], pose: { lean: 0.2 + 0.3 * k, tilt: 0.1, armL: [lerp(3.0, 1.4, k), 0.2], armR: [lerp(3.0, 1.4, k), 0.2], legL: [1.3, -1.6], legR: [0.5, -1.4] },
      reachR: k > 0.75 ? [B[0] - 18, B[1] - 26] : undefined, reachL: k > 0.75 ? [B[0] - 30, B[1] - 20] : undefined, expr: 'furious', gaze: [1, 0.5], wind: 1, t };
  }
  if (t < 19.8) {     // SLAM ... nothing. Silence. Looks around. Smug; dusts his hands
    const st = ease.out(sg(t, 18.6, 19.0)), sq = wobble(t, 17.55, 0.3, 18, 7);
    const look = t > 18.1 && t < 18.6 ? (t < 18.35 ? [-1, 0] : [1, 0]) : [0.8, 0.3];
    return { x: 520, y: FY, feet: [-100, 70], hipH: lerp(LL * 1.35, LL * 1.88, st), sq: [1 + sq * 0.6, 1 - sq], pose: { lean: lerp(0.5, 0.05, st), tilt: 0, armL: [lerp(1.3, 1.6, st) + (t > 19.2 ? Math.sin(t * 26) * 0.25 : 0), lerp(0.2, 1.2, st)], armR: [lerp(1.3, 1.6, st) - (t > 19.2 ? Math.sin(t * 26) * 0.25 : 0), lerp(0.2, 1.2, st)] },
      reachR: st < 0.05 ? [B[0] - 18, B[1] - 26] : undefined, reachL: st < 0.05 ? [B[0] - 30, B[1] - 20] : undefined, expr: t < 18.6 ? 'deadpan' : t < 19.1 ? 'curious' : 'smug', gaze: look, t };
  }
  if (t < 21.0) {     // walks away (facing left)... then the rumble: freezes, looks up
    const k = sg(t, 19.8, 20.6), cy = cycle('walk', t, 2.0, 0.8), up = ease.out(sg(t, 20.65, 20.85));
    return { x: lerp(520, 400, k), y: FY, flip: true, pose: t < 20.6 ? { ...cy.pose, lean: 0.02, tilt: 0.05 } : { ...STAND, tilt: -0.5 * up, armL: [0.6, -0.5], armR: [0.7, -0.4] }, expr: t < 20.6 ? 'smug' : 'scared', gaze: t < 20.6 ? [0.6, 0] : [0.2, -1], t };
  }
  if (t < 23.0) return { x: 400, y: FY, flip: true, feet: [-60, 55], hipH: LL * 1.86, pose: { ...STAND, tilt: -0.5, armL: [0.6, -0.5], armR: [0.7, -0.4] }, expr: 'scared', gaze: [0.2, -1], t };
  if (t < 24.8) {     // PANCAKE, then springs back, dazed
    const w = t < 23.4 ? 0 : wobble(t, 23.4, 0.45, 13, 5), flat = t < 23.4;
    return { x: 400, y: FY, feet: [-60, 55], hipH: LL * 1.86, sq: flat ? [1.8, 0.22] : [1 - w * 0.6, 1 + w], pose: { ...STAND, tilt: Math.sin(t * 9) * 0.25 * (t > 23.9 ? 1 : 0) }, expr: flat ? 'pain' : 'dazed', t };
  }
  {                   // notices the button again... and the loop closes on the opening pose
    const k = ease.io(sg(t, 25.0, 26.4)), a = pipA(0), cur = { x: 400, y: FY, feet: [-60, 55], hipH: LL * 1.86, pose: { ...STAND, tilt: -0.05 }, reachR: [470, 1320] };
    return { x: lerp(cur.x, a.x, k), y: FY, feet: L(cur.feet, a.feet, k), hipH: lerp(cur.hipH, a.hipH, k), pose: mixPose(cur.pose, a.pose, k), reachR: L(cur.reachR, a.reachR, k), point: k > 0.5,
      expr: t < 25.0 ? 'curious' : k < 0.6 ? 'curious' : 'curious', gaze: [0.7, 0.1], wind: 0.08, t, flip: false };
  }
}

// ---------------------------------------------------------------- the room (one-point perspective box: depth, not a flat side view)
const BW = [170, 520, 910, 1240];                // back wall x0, y0, x1, y1
const FRONT = [-700, -300, 1780, 2100];          // the (virtual) front opening
function room(c, t, o = {}) {
  const [x0, y0, x1, y1] = BW, [X0, Y0, X1, Y1] = FRONT;
  const quad = (pts, col) => { c.beginPath(); c.moveTo(...pts[0]); for (const p of pts.slice(1)) c.lineTo(...p); c.closePath(); c.fillStyle = col; c.fill(); };
  quad([[X0, Y0], [X1, Y0], [x1, y0], [x0, y0]], '#dcd6c8');               // ceiling
  quad([[X0, Y0], [x0, y0], [x0, y1], [X0, Y1]], '#e4ded0');               // left wall
  quad([[X1, Y0], [x1, y0], [x1, y1], [X1, Y1]], '#d6cfbf');               // right wall
  quad([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], '#efe9dc');               // back wall
  quad([[x0, y1], [x1, y1], [X1, Y1], [X0, Y1]], '#b9b3a8');               // floor
  c.strokeStyle = 'rgba(27,29,42,0.16)'; c.lineWidth = 3;                  // floor tiles in perspective
  for (let i = 0; i <= 10; i++) { const u = i / 10; c.beginPath(); c.moveTo(lerp(x0, x1, u), y1); c.lineTo(lerp(X0, X1, u), Y1); c.stroke(); }
  for (let j = 1; j < 7; j++) { const v = Math.pow(j / 7, 1.6), y = lerp(y1, Y1, v); c.beginPath(); c.moveTo(lerp(x0, X0, v), y); c.lineTo(lerp(x1, X1, v), y); c.stroke(); }
  c.strokeStyle = 'rgba(27,29,42,0.45)'; c.lineWidth = 5; c.beginPath(); c.moveTo(x0, y0); c.lineTo(x0, y1); c.lineTo(x1, y1); c.lineTo(x1, y0); c.closePath();
  c.moveTo(x0, y0); c.lineTo(X0, Y0); c.moveTo(x1, y0); c.lineTo(X1, Y0); c.moveTo(x0, y1); c.lineTo(X0, Y1); c.moveTo(x1, y1); c.lineTo(X1, Y1); c.stroke();
  // wall clock (second hand ticks), the warning pictogram over the pedestal, a plant, a poster
  const cx = 300, cy = 690; c.beginPath(); c.arc(cx, cy, 62, 0, TAU); c.fillStyle = '#fffdf7'; c.fill(); c.lineWidth = 8; c.strokeStyle = INK; c.stroke();
  const sec = Math.floor(t) * TAU / 60; c.lineWidth = 6; c.beginPath(); c.moveTo(cx, cy); c.lineTo(cx + Math.sin(1.1) * 30, cy - Math.cos(1.1) * 30); c.moveTo(cx, cy); c.lineTo(cx + Math.sin(4.0) * 44, cy - Math.cos(4.0) * 44); c.stroke();
  c.lineWidth = 3; c.strokeStyle = '#d8403a'; c.beginPath(); c.moveTo(cx, cy); c.lineTo(cx + Math.sin(sec) * 52, cy - Math.cos(sec) * 52); c.stroke();
  sign(c, 650, 760, 1);
  c.save(); c.translate(820, 1240); c.beginPath(); c.moveTo(-40, 0); c.lineTo(-30, -90); c.lineTo(30, -90); c.lineTo(40, 0); c.closePath(); c.fillStyle = '#b5653a'; c.fill(); c.lineWidth = 5; c.strokeStyle = INK; c.stroke();
  for (let i = 0; i < 6; i++) { c.save(); c.translate(0, -90); c.rotate(-1.1 + i * 0.44 + Math.sin(t * 1.3 + i) * 0.04); c.beginPath(); c.ellipse(0, -70, 22, 70, 0, 0, TAU); c.fillStyle = '#4f8a5b'; c.fill(); c.stroke(); c.restore(); } c.restore();
  // ceiling hatch above Pip's first spot (opens for the bucket)
  const hk = ease.out(sg(t, 2.42, 2.6)) * (1 - sg(t, 3.6, 3.9)); c.save(); c.translate(360, 230);
  c.beginPath(); c.ellipse(0, 0, 120, 26, 0, 0, TAU); c.fillStyle = hk > 0 ? '#2b2d3a' : '#cfc8b8'; c.fill(); c.lineWidth = 5; c.strokeStyle = INK; c.stroke();
  if (hk > 0) { c.save(); c.translate(-120, 0); c.rotate(hk * 1.4); c.beginPath(); c.ellipse(120, 0, 120, 26, 0, 0, TAU); c.fillStyle = '#cfc8b8'; c.fill(); c.stroke(); c.restore(); } c.restore();
  // the launch plate under Pip's second spot
  const pl = t > 6.45 && t < 6.75 ? Math.sin(sg(t, 6.45, 6.75) * Math.PI) : 0; c.save(); c.translate(470, FY + 6);
  c.beginPath(); c.ellipse(0, 0, 150, 30, 0, 0, TAU); c.lineWidth = 4; c.strokeStyle = 'rgba(27,29,42,0.35)'; c.stroke();
  if (pl > 0) { c.beginPath(); c.ellipse(0, -pl * 140, 150, 30, 0, 0, TAU); c.fillStyle = '#9d978c'; c.fill(); c.lineWidth = 5; c.strokeStyle = INK; c.stroke(); for (let i = -2; i <= 2; i++) { c.beginPath(); c.moveTo(i * 40, 0); c.lineTo(i * 40 + 20, -pl * 70); c.lineTo(i * 40, -pl * 140); c.stroke(); } }
  c.restore();
}
function sign(c, x, y, s) {   // pictogram: a finger, a button, and the circle-slash (no words: international)
  c.save(); c.translate(x, y); c.scale(s, s); c.beginPath(); c.roundRect(-110, -110, 220, 220, 22); c.fillStyle = '#fffdf7'; c.fill(); c.lineWidth = 8; c.strokeStyle = INK; c.stroke();
  c.beginPath(); c.ellipse(0, 40, 50, 22, 0, 0, TAU); c.fillStyle = '#e0362f'; c.fill(); c.lineWidth = 6; c.stroke();
  c.beginPath(); c.moveTo(0, 10); c.lineTo(0, -70); c.lineWidth = 16; c.lineCap = 'round'; c.stroke();
  c.beginPath(); c.arc(0, -10, 88, 0, TAU); c.moveTo(-62, -72); c.lineTo(62, 52); c.lineWidth = 16; c.strokeStyle = '#e0362f'; c.stroke(); c.restore();
}
function lamp(c, t) {         // hanging lamp, swings after every big impact; a soft cone of light
  const sw = 0.05 * Math.sin(t * 1.6) + 0.35 * Math.exp(-Math.max(0, t - 8.06) * 1.2) * Math.sin((t - 8.06) * 5) * (t > 8.06 ? 1 : 0)
    + 0.3 * Math.exp(-Math.max(0, t - 17.55) * 1.2) * Math.sin((t - 17.55) * 5) * (t > 17.55 ? 1 : 0) + 0.4 * Math.exp(-Math.max(0, t - 20.6) * 1.0) * Math.sin((t - 20.6) * 7) * (t > 20.6 ? 1 : 0);
  const ax = 560, ay = 80, Lc = 260, lx = ax + Math.sin(sw) * Lc, ly = ay + Math.cos(sw) * Lc;
  c.save(); c.globalCompositeOperation = 'screen'; const g = c.createLinearGradient(lx, ly, lx, FY); g.addColorStop(0, 'rgba(255,236,190,0.45)'); g.addColorStop(1, 'rgba(255,236,190,0)');
  c.beginPath(); c.moveTo(lx - 50, ly + 30); c.lineTo(lx + 50, ly + 30); c.lineTo(lx + 420 + sw * 600, FY + 40); c.lineTo(lx - 420 + sw * 600, FY + 40); c.closePath(); c.fillStyle = g; c.fill(); c.restore();
  c.beginPath(); c.moveTo(ax, ay - 400); c.lineTo(lx, ly); c.lineWidth = 5; c.strokeStyle = INK; c.stroke();
  c.save(); c.translate(lx, ly); c.rotate(-sw); c.beginPath(); c.moveTo(-70, 40); c.lineTo(-30, -6); c.lineTo(30, -6); c.lineTo(70, 40); c.closePath(); c.fillStyle = '#3f6f8f'; c.fill(); c.lineWidth = 6; c.stroke();
  c.beginPath(); c.arc(0, 40, 22, 0, Math.PI); c.fillStyle = '#fff3c8'; c.fill(); c.restore();
}
function pedestal(c, t) {
  const press = (t > 1.95 && t < 2.2) || (t > 6.3 && t < 6.5) || (t > 12.38 && t < 12.6) || (t > 17.5 && t < 18.0) ? 1 : 0, gl = 0.5 + 0.5 * Math.sin(t * 4);
  const [x, y] = B; c.save();
  c.beginPath(); c.ellipse(x, FY - 60, 120, 22, 0, 0, TAU); c.fillStyle = 'rgba(20,20,30,0.25)'; c.fill();
  c.beginPath(); c.moveTo(x - 70, y + 40); c.lineTo(x + 70, y + 40); c.lineTo(x + 90, FY - 60); c.lineTo(x - 90, FY - 60); c.closePath(); c.fillStyle = '#5b6070'; c.fill(); c.lineWidth = 7; c.strokeStyle = INK; c.stroke();
  c.fillStyle = 'rgba(255,255,255,0.12)'; c.fillRect(x - 60, y + 50, 26, FY - 120 - y);
  // the side hatch the boxing glove comes out of
  const gh = ease.out(sg(t, 12.85, 12.95)) * (1 - sg(t, 15.9, 16.1)); c.beginPath(); c.rect(x + 20, y + 120, 60, 70); c.fillStyle = gh > 0 ? '#1d1f2a' : '#4c5160'; c.fill(); c.lineWidth = 5; c.stroke();
  c.beginPath(); c.roundRect(x - 95, y + 10, 190, 40, 10); c.fillStyle = '#3f4452'; c.fill(); c.lineWidth = 7; c.stroke();
  c.restore();
  glow(c, t, x, y - 10, 170, '255,80,60', 0.35 + 0.2 * gl);
  c.beginPath(); c.ellipse(x, y + 12, 62, 22, 0, 0, TAU); c.fillStyle = '#8a1d1a'; c.fill(); c.lineWidth = 6; c.strokeStyle = INK; c.stroke();
  const dy = press * 16; c.beginPath(); c.ellipse(x, y - 4 + dy, 56, 22, 0, Math.PI, TAU); c.lineTo(x + 56, y + 10); c.ellipse(x, y + 10, 56, 18, 0, 0, Math.PI); c.closePath(); c.fillStyle = '#e0362f'; c.fill(); c.stroke();
  c.beginPath(); c.ellipse(x - 18, y - 12 + dy, 16, 6, -0.2, 0, TAU); c.fillStyle = 'rgba(255,255,255,0.7)'; c.fill();
}
function glove(c, t, target) {  // accordion arm + boxing glove out of the pedestal's hatch
  const out = ease.out(sg(t, 12.95, 13.25)) * (1 - ease.in(sg(t, 15.6, 15.95))); if (out <= 0) return;
  const ax = B[0] + 50, ay = B[1] + 155, ex = lerp(ax, target[0], out), ey = lerp(ay, target[1], out) - Math.sin(out * Math.PI) * 160, n = 7;
  c.beginPath(); c.moveTo(ax, ay); for (let i = 1; i <= n; i++) { const q = i / n, px = lerp(ax, ex, q), py = lerp(ay, ey, q) - Math.sin(q * Math.PI) * 40 * out; c.lineTo(px + (i % 2 ? -18 : 18), py + (i % 2 ? 18 : -18)); }
  c.lineWidth = 10; c.strokeStyle = '#7d8294'; c.stroke(); c.lineWidth = 3; c.strokeStyle = INK; c.stroke();
  const wave = t > 14.9 && t < 15.6 ? Math.sin(t * 16) * 0.5 : 0;
  c.save(); c.translate(ex, ey); c.rotate(-0.2 + wave); c.beginPath(); c.ellipse(0, 0, 78, 64, 0, 0, TAU); c.fillStyle = '#d83a33'; c.fill(); c.lineWidth = 7; c.strokeStyle = INK; c.stroke();
  c.beginPath(); c.ellipse(-30, -40, 30, 22, -0.5, 0, TAU); c.fill(); c.stroke(); c.beginPath(); c.rect(-90, -26, 30, 52); c.fillStyle = '#fffdf7'; c.fill(); c.stroke(); c.restore();
}
function crate(c, t) { const x = 790, y = FY + 20; c.beginPath(); c.rect(x - 95, y - 210, 190, 210); c.fillStyle = '#b98a52'; c.fill(); c.lineWidth = 7; c.strokeStyle = INK; c.stroke();
  c.lineWidth = 5; c.beginPath(); c.moveTo(x - 95, y - 210); c.lineTo(x + 95, y); c.moveTo(x - 95, y - 105); c.lineTo(x + 95, y - 105); c.stroke(); }
function broomAt(c, a, b) { c.beginPath(); c.moveTo(a[0], a[1]); c.lineTo(b[0], b[1]); c.lineWidth = 12; c.strokeStyle = '#8a5a2e'; c.stroke(); c.lineWidth = 3; c.strokeStyle = INK; c.stroke();
  const ang = Math.atan2(b[1] - a[1], b[0] - a[0]); c.save(); c.translate(b[0], b[1]); c.rotate(ang); c.beginPath(); c.moveTo(0, -14); c.lineTo(70, -38); c.lineTo(70, 38); c.lineTo(0, 14); c.closePath(); c.fillStyle = '#e2c16a'; c.fill(); c.lineWidth = 5; c.stroke(); c.restore(); }

// one frame of the world inside the room
function world(c, t) {
  room(c, t); lamp(c, t);
  const P = pip(t);
  if (t < 10.9 || t > 16.4) { if (t < 11.0) broomAt(c, [990, 1270], [940, FY + 10]); }       // broom leaning by the crate until he takes it
  pedestal(c, t);
  // bucket + water
  if (t > 2.55 && t < 3.4) { const tip = ease.out(sg(t, 2.55, 2.75)); c.save(); c.translate(360, 240); c.rotate(tip * 2.4); c.beginPath(); c.moveTo(-50, 0); c.lineTo(50, 0); c.lineTo(38, 90); c.lineTo(-38, 90); c.closePath(); c.fillStyle = '#9aa3ad'; c.fill(); c.lineWidth = 6; c.strokeStyle = INK; c.stroke(); c.restore(); }
  if (t > 2.72 && t < 3.15) { const k = sg(t, 2.72, 3.0), top = 270, bot = lerp(300, FY - LL * 1.9 - H * 0.3, k); c.beginPath(); c.moveTo(330, top); c.quadraticCurveTo(300, (top + bot) / 2, 290, bot); c.lineTo(430, bot); c.quadraticCurveTo(420, (top + bot) / 2, 390, top); c.closePath(); c.fillStyle = 'rgba(90,160,230,0.75)'; c.fill(); }
  if (t > 3.0) { const pk = clamp((t - 3.0) / 0.4); c.beginPath(); c.ellipse(360, FY + 8, 120 + 90 * pk, 22 + 8 * pk, 0, 0, TAU); c.fillStyle = 'rgba(90,160,230,0.35)'; c.fill(); }
  debris(c, 360, FY - 300, sg(t, 3.0, 3.8), { n: 18, cols: ['#7fb8ea', '#a9d2f2'], spread: 2.8, seed: 4, size: 12 });
  if (t > 4.6 && t < 5.4) for (let i = 0; i < 3; i++) debris(c, 360, 1150, ((t - 4.6) * 2.2 + i / 3) % 1, { n: 10, cols: ['#7fb8ea'], spread: 3.6, seed: 8 + i, size: 9 });
  if (t > 8.06 && t < 8.9) { debris(c, 470, FY, sg(t, 8.06, 8.8), { n: 14, cols: ['#d8d2c4', '#b9b3a8'], seed: 6, size: 16 }); impactRings(c, 470, FY, sg(t, 8.06, 8.6), '#fff'); }
  if (t > 6.82 && t < 7.4) debris(c, 470, 230, sg(t, 6.85, 7.4), { n: 10, cols: ['#cfc8b8'], seed: 9, size: 14, grav: 2600 });
  if (t > 12.85 && t < 16.0) glove(c, t, [800, 1140]);
  if (!P.offstage) {
    const draw = (q, extra = {}) => stick(c, { h: H, t, ...q, ...extra });
    if (P.broom) { const J = stick(c, { h: H, ...P, dryRun: true }); if (P.broom.k > 0.5) broomAt(c, J.handR, P.broom.tip); }
    if (t > 16.4 && t < 17.55) smear(c, i => draw(pip(t - i * 0.03), { shadow: false }), 2, 0.14);
    if (t > 6.45 && t < 6.85 || t > 7.3 && t < 8.06) smear(c, i => draw(pip(t - i * 0.03), { shadow: false }), 2, 0.12);
    const J = draw(P);
    if (t > 10.9 && t < 16.4) crate(c, t);
    if (P.run) speedLines(c, J.hip[0] - 60, J.hip[1] - 60, 1, 260, 6, Math.floor(t * 12));
    if (t > 16.4 && t < 17.05) debris(c, J.footL[0], FY, ((t - 16.4) * 3) % 1, { n: 5, cols: ['#d8d2c4'], seed: Math.floor(t * 3), size: 12, spread: 1.4 });
    if (P.steam) { smoke(c, J.head.x - 30, J.head.y - J.head.r, t, { n: 5, size: 50, rise: 220, rgb: '255,255,255', speed: 1.2 }); emote(c, J.head.x + 90, J.head.y - 80, 'anger', 1, 1.1); }
    if (t > 8.06 && t < 9.4) dizzy(c, J.head.x, J.head.y - J.head.r * 1.4, t, 70);
    if (t > 10.35 && t < 10.9) emote(c, J.head.x + 20, J.head.y - J.head.r * 2.2, 'idea', sg(t, 10.35, 10.5), 1.1);
    if (t > 2.6 && t < 2.95) emote(c, J.head.x + 10, J.head.y - J.head.r * 2.3, '!', sg(t, 2.6, 2.7), 0.8);
    if (t > 18.6 && t < 19.05) emote(c, J.head.x + 10, J.head.y - J.head.r * 2.3, '?', sg(t, 18.6, 18.7), 0.8);
    if (t > 24.8 && t < 25.3) emote(c, J.head.x + 10, J.head.y - J.head.r * 2.3, '!', sg(t, 24.8, 24.9), 0.7);
    if (t > 20.6 && t < 23.0) for (let i = 0; i < 3; i++) debris(c, 300 + i * 260, 260, ((t - 20.6) * 1.3 + i * 0.3) % 1, { n: 6, cols: ['#cfc8b8', '#b9b3a8'], seed: 20 + i, size: 10, spread: 1.0, grav: 1400 });
  }
}

// the giant world outside (the reveal): the room is a window in the side of a giant red button
function outside(c, t, press) {
  c.save(); c.fillStyle = '#f4efe3'; c.fillRect(-6000, -9000, 16000, 20000);
  c.fillStyle = '#e4ddcc'; c.fillRect(-6000, 5200, 16000, 6000); c.strokeStyle = 'rgba(27,29,42,0.35)'; c.lineWidth = 14; c.beginPath(); c.moveTo(-6000, 5200); c.lineTo(10000, 5200); c.stroke();
  // pedestal + the giant button (squashes when pressed)
  c.beginPath(); c.moveTo(-1400, 2600); c.lineTo(2480, 2600); c.lineTo(2900, 5200); c.lineTo(-1820, 5200); c.closePath(); c.fillStyle = '#5b6070'; c.fill(); c.lineWidth = 40; c.strokeStyle = INK; c.stroke();
  sign(c, 540, 3900, 6);
  c.save(); c.translate(0, 2600); c.scale(1, 1 - 0.32 * press); c.translate(0, -2600);
  c.beginPath(); c.moveTo(-1250, 2600); c.lineTo(-1250, -600); c.bezierCurveTo(-1250, -1700, 2330, -1700, 2330, -600); c.lineTo(2330, 2600); c.closePath(); c.fillStyle = '#e0362f'; c.fill(); c.lineWidth = 44; c.strokeStyle = INK; c.stroke();
  c.beginPath(); c.ellipse(-700, -700, 220, 600, 0.2, 0, TAU); c.fillStyle = 'rgba(255,255,255,0.35)'; c.fill();
  c.restore(); c.restore();
}

export const { T, setup, duration, events, draw, overlayAt } = episode({
  overlayAt: 99,
  build: ({ shot, sfx, music }) => {
    const E = 26.5, R = [-80, -140, 1160, 2060];                      // the room's window when seen from outside
    const inRoom = (c, t, press = 0) => { c.save(); c.translate(0, 2600); c.scale(1, 1 - 0.32 * press); c.translate(0, -2600); c.beginPath(); c.rect(R[0], R[1], R[2] - R[0], R[3] - R[1]); c.clip(); world(c, t); c.restore();
      c.save(); c.translate(0, 2600); c.scale(1, 1 - 0.32 * press); c.translate(0, -2600); c.lineWidth = 40; c.strokeStyle = INK; c.strokeRect(R[0], R[1], R[2] - R[0], R[3] - R[1]); c.restore(); };
    const head = t => stick(null, { h: H, ...pip(t), dryRun: true }).head;
    const OPEN = camAt(470, 1180, 1.3, { ay: 0.5 });
    const S = (a, b, cam, o = {}) => shot(a, b, (c, t, lt) => { (o.fn || world)(c, t, lt); }, { cam, vignette: 0.18, noCaption: true, push: 0, ...o });
    S(0, 2.05, (lt, t) => handheld(camMove(OPEN, camAt(600, 1150, 2.0, { ay: 0.5 }), sg(lt, 1.35, 1.92)), t, 3), { in: ['cut', 0] });
    S(2.05, 3.35, (lt, t) => kick(camAt(540, 1000, 0.95, { ay: 0.5 }), t, 3.0, 18), { in: ['cut', 0] });
    S(3.35, 4.6, (lt, t) => { const hd = head(3.6); return camMove(camAt(hd.x + 10, hd.y + 70, 2.4), camAt(hd.x + 10, hd.y + 60, 2.7), lt / 1.25); });
    S(4.6, 6.45, (lt, t) => handheld(camAt(500, 1180, 1.15, { ay: 0.5 }), t, 4));
    S(6.45, 8.45, (lt, t) => { const c0 = camAt(540, lerp(1000, 900, sg(t, 6.45, 6.85)) + lerp(0, 100, sg(t, 7.3, 8.06)), 0.95, { ay: 0.5 }); return kick(kick(c0, t, 6.85, 26), t, 8.06, 34); });
    S(8.45, 11.0, (lt, t) => camMove(camAt(470, 1250, 1.25, { ay: 0.5 }), camAt(720, 1220, 1.1, { ay: 0.5 }), sg(t, 10.4, 11.0)), { in: ['cut', 0] });
    S(11.0, 13.25, (lt, t) => camMove(camAt(780, 1260, 1.1, { ay: 0.52, rot: -0.03 }), camAt(760, 1220, 1.18, { ay: 0.52, rot: -0.05 }), lt / 2.25));
    shot(13.25, 14.9, (c, t, lt) => world(c, t), { cam: (lt, t) => kick(camAt(760, 1220, 1.18, { ay: 0.52 }), t, 13.25, 40), noCaption: true, push: 0, vignette: 0.25,
      over: (c, t) => {        // Pip flies at the lens, splats flat on the glass, slides down with a squeak
        impactFrame(c, t, 13.25, 720, 900, 0.06);
        const f = sg(t, 13.25, 13.62), sc = lerp(0.9, 3.3, ease.in(f)), slide = ease.in(sg(t, 13.9, 14.85));
        if (t < 13.62) { const x = lerp(860, 540, f), y = lerp(960, 820, f); smear(c, i => stick(c, { h: H * lerp(0.9, 3.3, ease.in(clamp(f - i * 0.06))), x, y: y + 600, air: [x, y], rot: -f * 5 + i * 0.2, pose: { armL: [2.4, 0.3], armR: [2.6, 0.2], legL: [0.4, 0.2], legR: [-0.3, 0.3] }, expr: 'shock', shadow: false, t }), 1, 0.15);
          stick(c, { h: H * sc, x, y: y + 600, air: [x, y], rot: -f * 5, pose: { armL: [2.4, 0.3], armR: [2.6, 0.2], legL: [0.4, 0.2], legR: [-0.3, 0.3] }, expr: 'shock', shadow: false, t }); }
        else { const y = lerp(760, 2300, slide), w = wobble(t, 13.62, 0.2, 20, 8);
          c.save(); c.globalAlpha = 0.18; c.fillStyle = '#fffdf7'; c.fillRect(470, 700, 140, Math.max(0, y - 700)); c.restore();
          stick(c, { h: H * 3.3, x: 540, y: y + 800, air: [540, y + 120], sq: [1.35 + w, 0.8 - w], pose: { lean: 0, tilt: 0, armL: [2.4, 0.2], armR: [-2.4, -0.2], legL: [0.6, 0], legR: [-0.6, 0] }, expr: 'pain', headSq: [1.25, 0.9], shadow: false, t });
          c.save(); c.globalAlpha = 0.25; c.fillStyle = '#ffffff'; c.beginPath(); c.moveTo(0, 0); c.lineTo(260, 0); c.lineTo(0, 600); c.closePath(); c.fill(); c.restore(); }
      } });
    S(14.9, 16.4, (lt, t) => camAt(540, 1200, 1.0, { ay: 0.5 }), { in: ['cut', 0] });
    S(16.4, 17.45, (lt, t) => { const x = pip(t).x; return camAt(lerp(380, x + 160, 0.8), 1260, 1.2, { ay: 0.52, rot: -0.06 }); });
    S(17.45, 18.15, (lt, t) => camMove(camAt(600, 1200, 1.4, { ay: 0.5 }), camAt(610, 1180, 1.75, { ay: 0.5 }), lt / 0.3, ease.in), { time: slowmo(0, 0.35, 0.3),
      over: (c, t) => { impactFrame(c, t, 17.6, 600, 900, 0.06); if (t > 17.6 && t < 17.9) focusLines(c, 600, 980, 1 - sg(t, 17.6, 17.9), Math.floor(t * 20)); } });
    S(18.15, 20.6, (lt, t) => camAt(540, 1180, 1.05, { ay: 0.5 }), { in: ['cut', 0] });
    S(20.6, 21.05, (lt, t) => { const hd = head(20.8); const s = impactShake(t, [20.6], 12); return camAt(hd.x + s[0], hd.y + 90 + s[1], 2.3); });
    shot(21.05, 23.0, (c, t, lt) => { const press = t > 22.55 ? Math.sin(sg(t, 22.55, 23.0) * Math.PI * 0.5) : 0; outside(c, t, press); inRoom(c, t, press);
      // THE BIG ONE: a giant stickman (blue tuft) leans in from the right and presses the button with one finger
      const reach = ease.io(sg(t, 21.9, 22.6)), fy = lerp(-4200, -1350 + press * 500, reach);
      stick(c, { h: 11000, x: 6200, y: 5200, flip: true, scarf: '#3a7bd5', pose: { lean: 0.35, tilt: 0.2, armL: [0.4, -0.3] }, reachR: [700, fy], point: true, expr: reach > 0.9 ? 'smug' : 'curious', gaze: [0.6, 0.6], t, lw: 0.03, shadow: false });
    }, { cam: (lt, t) => { const k = ease.io(sg(t, 21.05, 22.3)), c0 = camMove(camAt(540, 1180, 1.0, { ay: 0.5 }), camAt(1700, 900, 0.16, { ay: 0.5 }), k); return kick(c0, t, 22.9, 60); }, noCaption: true, push: 0, vignette: 0.15 });
    S(23.0, E, (lt, t) => camMove(camAt(540, 1180, 1.0, { ay: 0.5 }), OPEN, sg(t, 25.0, 26.4)), { in: ['cut', 0],
      fn: (c, t) => { const s = t < 23.4 ? 0.5 : 1 - 0.5 * Math.exp(-(t - 23.4) * 6) * Math.cos((t - 23.4) * 16); c.save(); c.translate(0, FY); c.scale(1, s); c.translate(0, -FY); world(c, t); c.restore(); } });

    // sound: every action has its sound; silence is a beat too
    music(0, 'mystery'); music(2.2, 'playful'); music(13.25, 'hit'); music(14.0, 'playful'); music(16.4, 'tense'); music(17.6, 'hit'); music(17.9, 'stop'); music(20.6, 'tense'); music(22.95, 'hit'); music(23.5, 'playful'); music(25.0, 'mystery');
    sfx(0.4, 'tick', 0.25); sfx(1.05, 'tick', 0.3); sfx(1.6, 'whoosh', 0.25); sfx(1.95, 'clonk', 0.9); sfx(1.97, 'pop', 0.6);
    sfx(2.3, 'ding', 0.6); sfx(2.45, 'creak', 0.6); sfx(2.6, 'clink', 0.5); sfx(2.98, 'splash', 1.0); sfx(3.5, 'tick', 0.2); sfx(4.6, 'rip', 0.35); sfx(4.8, 'splash', 0.35);
    sfx(6.3, 'clonk', 0.9); sfx(6.45, 'boing', 1.0); sfx(6.5, 'whoosh', 0.6); sfx(6.85, 'thump', 0.9); sfx(7.3, 'pop', 0.6); sfx(7.35, 'whoosh', 0.5); sfx(8.06, 'bang', 0.8); sfx(8.1, 'thump', 0.8); sfx(8.4, 'birds', 0.35);
    sfx(10.15, 'tick', 0.5); sfx(10.25, 'tick', 0.5); sfx(10.38, 'ding', 0.5); sfx(11.1, 'clink', 0.3); sfx(12.4, 'clonk', 0.8); sfx(12.85, 'clonk', 0.6); sfx(12.95, 'whoosh', 0.8); sfx(13.25, 'bang', 1.0); sfx(13.62, 'stamp', 0.9); sfx(13.95, 'skid', 0.8);
    sfx(15.1, 'boing', 0.35); sfx(15.6, 'whoosh', 0.5); sfx(15.6, 'creak', 0.3); for (let i = 0; i < 6; i++) sfx(16.45 + i * 0.12, 'tick', 0.3); sfx(17.05, 'whoosh', 0.7); sfx(17.6, 'bang', 1.0); sfx(17.6, 'stamp', 1.0);
    for (const s of [18.2, 19.2, 20.2]) sfx(s, 'tick', 0.6); sfx(20.6, 'thunder', 0.9); sfx(21.1, 'whoosh', 0.5); sfx(22.9, 'stamp', 1.0); sfx(22.95, 'boing', 0.9); sfx(23.4, 'boing', 0.7); sfx(24.8, 'ding', 0.4); sfx(26.0, 'tick', 0.2);
    return E;
  },
});
