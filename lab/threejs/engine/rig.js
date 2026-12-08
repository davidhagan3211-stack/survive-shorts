// Reusable character rigs: one humanoid skeleton for every person (styles change looks, never the skeleton),
// a face system (eyes with irises + lids, brows, a painted mouth with 11 shapes) driven by expression presets,
// and a seagull rig. Poses come from moves.js; the player sets them every frame.
import { THREE, PI, V, mk, grp, at, toon, lerp, clamp } from './core.js';

export const STYLES = {
  ozzie: { skin: 0xf3c19a, hair: 0x2bb3a6, hairStyle: 'spiky', top: 0xff7a1a, top2: 0xffd23f, pants: 0x3a4f8f, shoes: 0xe8443a, iris: 0x3f7fd9,
           goggles: true, backpack: 0x2f6e4f, scarf: 0xffd23f, head: 0.34, freckles: true, ears: 1.25 },
  vendor: { skin: 0xd9996e, hair: 0x3a2a22, hairStyle: 'bald', top: 0xf3f0e6, pants: 0x4a3b30, shoes: 0x3a2a22, iris: 0x5a3a1a, apron: 0xd8463a,
            mustache: true, head: 0.31, belly: 1.35, hat: 'cap', hatCol: 0xd8463a },
  baker: { skin: 0xf0c6a8, hair: 0xd9d4cf, hairStyle: 'bun', top: 0xffffff, pants: 0x6a6a7a, shoes: 0x333333, iris: 0x4a7a3a, apron: 0xf4d6e4, head: 0.3, glasses: true },
  kid: { skin: 0x9c6b48, hair: 0x1e1a18, hairStyle: 'puffs', top: 0x7ac74f, pants: 0x2d5f9a, shoes: 0xffffff, iris: 0x4a3018, head: 0.33, scale: 0.8 },
  fisher: { skin: 0xe8b896, hair: 0xb8b0a8, hairStyle: 'short', top: 0x2f5d8a, pants: 0x3c3c3c, shoes: 0x5a3b26, iris: 0x2a5a8a, head: 0.31, beard: true, hat: 'beanie', hatCol: 0xc23b2f },
  lady: { skin: 0xf6cfae, hair: 0x9c3f1e, hairStyle: 'long', top: 0xa45ec9, pants: 0x3a3048, shoes: 0x2a2030, iris: 0x2f8f5a, head: 0.31 },
};

// expression presets: mouth shape + openness, brows (raise, tilt: + = worried/inner up, - = angry), lids (0 open .. 1 shut),
// eye scale, pupil size
export const EXPR = {
  neutral: { m: 'smile', o: 0.2, by: 0, bt: 0, lid: 0.12, es: 1, pu: 1 },
  happy: { m: 'smile', o: 0.7, by: 0.02, bt: 0.1, lid: 0.25, es: 1, pu: 1.05 },
  joy: { m: 'grin', o: 1, by: 0.05, bt: 0.15, lid: 0.35, es: 1, pu: 1.1 },
  determined: { m: 'flat', o: 0.4, by: -0.02, bt: -0.35, lid: 0.3, es: 0.95, pu: 0.9 },
  strain: { m: 'grit', o: 1, by: -0.01, bt: -0.45, lid: 0.45, es: 0.9, pu: 0.85 },
  shock: { m: 'O', o: 1, by: 0.07, bt: 0.3, lid: 0, es: 1.3, pu: 0.55 },
  panic: { m: 'scream', o: 1, by: 0.06, bt: 0.55, lid: 0, es: 1.25, pu: 0.5 },
  angry: { m: 'grit', o: 0.8, by: -0.03, bt: -0.6, lid: 0.3, es: 1, pu: 0.8 },
  smug: { m: 'smirk', o: 0.6, by: 0.01, bt: -0.1, lid: 0.45, es: 1, pu: 1 },
  relief: { m: 'smile', o: 0.9, by: 0.04, bt: 0.45, lid: 0.55, es: 1, pu: 1.1 },
  deadpan: { m: 'flat', o: 0.2, by: -0.01, bt: 0, lid: 0.55, es: 1, pu: 0.9 },
  gasp: { m: 'gasp', o: 1, by: 0.06, bt: 0.4, lid: 0, es: 1.2, pu: 0.7 },
  dizzy: { m: 'wavy', o: 0.8, by: 0.03, bt: 0.3, lid: 0.2, es: 1, pu: 0.6 },
  sad: { m: 'frown', o: 0.6, by: 0.02, bt: 0.6, lid: 0.35, es: 1, pu: 1.1 },
  sneaky: { m: 'smirk', o: 0.4, by: -0.02, bt: -0.25, lid: 0.55, es: 0.95, pu: 0.9 },
  delighted: { m: 'grin', o: 1, by: 0.07, bt: 0.25, lid: 0.0, es: 1.2, pu: 1.25 },
  tongue: { m: 'tongue', o: 1, by: 0.03, bt: 0.2, lid: 0.3, es: 1.05, pu: 1 },
};

const SHAPES = ['smile', 'grin', 'O', 'scream', 'flat', 'frown', 'wavy', 'smirk', 'tongue', 'gasp', 'grit'];
function drawMouth(g, w, h, shape, o) {
  g.clearRect(0, 0, w, h); const cx = w / 2, cy = h / 2; g.lineCap = 'round'; g.lineJoin = 'round';
  const ink = '#2a1414', dark = '#5a1620', tongue = '#ff7a8a', teeth = '#fffdf6';
  g.strokeStyle = ink; g.lineWidth = 9;
  const blob = (rx, ry, oy = 0) => { g.fillStyle = dark; g.beginPath(); g.ellipse(cx, cy + oy, rx, ry, 0, 0, PI * 2); g.fill(); g.stroke(); };
  if (shape === 'smile') { g.beginPath(); g.arc(cx, cy - 30, 55, 0.25 * PI, 0.75 * PI); g.stroke(); if (o > 0.6) { g.fillStyle = dark; g.beginPath(); g.arc(cx, cy - 22, 48, 0.2 * PI, 0.8 * PI); g.closePath(); g.fill(); g.stroke(); } }
  else if (shape === 'grin' || shape === 'grit') {
    const ry = shape === 'grit' ? 20 : 34 * (0.6 + 0.4 * o); g.fillStyle = dark; g.beginPath();
    if (shape === 'grin') { g.moveTo(cx - 70, cy - 12); g.quadraticCurveTo(cx, cy - 22, cx + 70, cy - 12); g.quadraticCurveTo(cx, cy + ry * 2, cx - 70, cy - 12); }
    else g.roundRect(cx - 62, cy - ry, 124, ry * 2, 14);
    g.fill(); g.save(); g.clip(); g.fillStyle = teeth; g.fillRect(cx - 80, cy - 40, 160, shape === 'grit' ? 80 : 22);
    g.strokeStyle = '#c9c0b0'; g.lineWidth = 3; for (let x = -45; x <= 45; x += 22) { g.beginPath(); g.moveTo(cx + x, cy - 40); g.lineTo(cx + x, cy + (shape === 'grit' ? 40 : 10)); g.stroke(); }
    if (shape === 'grit') { g.beginPath(); g.moveTo(cx - 62, cy); g.lineTo(cx + 62, cy); g.stroke(); }
    if (shape === 'grin') { g.fillStyle = tongue; g.beginPath(); g.ellipse(cx, cy + ry * 1.2, 30, 16, 0, 0, PI * 2); g.fill(); }
    g.restore(); g.strokeStyle = ink; g.lineWidth = 9; g.beginPath();
    if (shape === 'grin') { g.moveTo(cx - 70, cy - 12); g.quadraticCurveTo(cx, cy - 22, cx + 70, cy - 12); g.quadraticCurveTo(cx, cy + ry * 2, cx - 70, cy - 12); } else g.roundRect(cx - 62, cy - ry, 124, ry * 2, 14);
    g.stroke(); }
  else if (shape === 'O' || shape === 'gasp') { const r = shape === 'O' ? 22 + 16 * o : 14 + 8 * o; blob(r * 0.85, r * 1.15); g.fillStyle = tongue; g.beginPath(); g.ellipse(cx, cy + r * 0.6, r * 0.5, r * 0.3, 0, 0, PI * 2); g.fill(); }
  else if (shape === 'scream') { const ry = 30 + 22 * o; g.fillStyle = dark; g.beginPath(); g.moveTo(cx - 55, cy - ry * 0.6); g.quadraticCurveTo(cx, cy - ry * 0.9, cx + 55, cy - ry * 0.6);
    g.quadraticCurveTo(cx + 40, cy + ry, cx, cy + ry); g.quadraticCurveTo(cx - 40, cy + ry, cx - 55, cy - ry * 0.6); g.fill(); g.save(); g.clip();
    g.fillStyle = teeth; g.fillRect(cx - 60, cy - ry, 120, ry * 0.45); g.fillStyle = tongue; g.beginPath(); g.ellipse(cx, cy + ry * 0.8, 30, 18, 0, 0, PI * 2); g.fill(); g.restore(); g.stroke(); }
  else if (shape === 'flat') { g.beginPath(); g.moveTo(cx - 40, cy); g.lineTo(cx + 40, cy + 2); g.stroke(); }
  else if (shape === 'frown') { g.beginPath(); g.arc(cx, cy + 40, 45, 1.25 * PI, 1.75 * PI); g.stroke(); }
  else if (shape === 'wavy') { g.beginPath(); for (let x = -60; x <= 60; x += 4) g.lineTo(cx + x, cy + Math.sin(x / 9) * 9); g.stroke(); }
  else if (shape === 'smirk') { g.beginPath(); g.moveTo(cx - 45, cy + 8); g.quadraticCurveTo(cx + 10, cy + 14, cx + 50, cy - 14); g.stroke(); }
  else if (shape === 'tongue') { g.beginPath(); g.arc(cx, cy - 25, 50, 0.2 * PI, 0.8 * PI); g.stroke(); g.fillStyle = tongue; g.beginPath(); g.ellipse(cx + 12, cy + 30, 20, 26, 0.2, 0, PI * 2); g.fill(); g.stroke(); }
}

// one character, built from a style; returns joints + face controls
export function makeCharacter(scene, styleName) {
  const S = STYLES[styleName]; const root = new THREE.Group(); scene.add(root);
  const J = {}; const sc = S.scale || 1; root.userData.scale = sc;
  const body = grp(root); body.scale.setScalar(sc); J.body = body;               // squash & stretch lives on body
  const C = (c) => toon(c);
  J.hips = grp(body, 0, 0.56, 0);
  { const p = mk(new THREE.SphereGeometry(0.2, 14, 10), C(S.pants)); p.scale.set(1, 0.78, 0.85); J.hips.add(p); }
  J.spine = grp(J.hips, 0, 0.03, 0);
  const torso = mk(new THREE.CapsuleGeometry(0.21, 0.2, 6, 16), C(S.top), { ol: 0.018 }); at(torso, 0, 0.26, 0); torso.scale.set(1, 1, (S.belly || 1) * 0.92); J.spine.add(torso);
  if (S.top2) { const z = mk(new THREE.BoxGeometry(0.05, 0.34, 0.02), C(S.top2), { ol: 0 }); at(z, 0, 0.27, 0.2 * (S.belly || 1)); J.spine.add(z); }
  if (S.apron) { const a = mk(new THREE.CylinderGeometry(0.235 * (S.belly || 1), 0.27 * (S.belly || 1), 0.42, 18, 1, true, -1.1, 2.2), C(S.apron), { ol: 0.01 }); at(a, 0, 0.12, 0); a.material.side = THREE.DoubleSide; J.spine.add(a); }
  if (S.backpack) { const b = mk(new THREE.BoxGeometry(0.34, 0.38, 0.2), C(S.backpack), { ol: 0.018 }); at(b, 0, 0.3, -0.25); J.spine.add(b);
    J.spine.add(at(mk(new THREE.BoxGeometry(0.26, 0.12, 0.06), C(0xffd23f), { ol: 0.01 }), 0, 0.2, -0.36)); }
  if (S.scarf) { const s = mk(new THREE.TorusGeometry(0.16, 0.055, 8, 16).rotateX(PI / 2), C(S.scarf), { ol: 0.012 }); at(s, 0, 0.48, 0); J.spine.add(s);
    J.scarfTail = grp(J.spine, 0.1, 0.46, -0.14); const tail = mk(new THREE.BoxGeometry(0.1, 0.03, 0.34), C(S.scarf), { ol: 0.01 }); at(tail, 0, 0, -0.17); J.scarfTail.add(tail); }
  J.neck = grp(J.spine, 0, 0.5, 0); J.head = grp(J.neck, 0, 0.05, 0);
  const R = S.head, HC = R * 0.95; const skin = C(S.skin);
  const headM = mk(new THREE.SphereGeometry(R, 28, 20), skin, { ol: 0.016 }); at(headM, 0, HC, 0); headM.scale.set(1, 0.97, 0.95); J.head.add(headM);
  for (const s of [-1, 1]) { const e = mk(new THREE.SphereGeometry(0.075, 10, 8), skin, { ol: 0.01 }); e.scale.set(0.6 * (S.ears || 1), S.ears || 1, 0.9); at(e, s * R * 0.98, HC, -0.02); J.head.add(e); }
  J.head.add(at(mk(new THREE.SphereGeometry(R * 0.17, 12, 8), toon(new THREE.Color(S.skin).multiplyScalar(0.93)), { ol: 0.01 }), 0, HC - R * 0.08, R * 0.95));
  // eyes
  const F = { eyes: [] };
  for (const s of [-1, 1]) {
    const eye = grp(J.head, s * R * 0.36, HC + R * 0.16, R * 0.8);
    const white = mk(new THREE.SphereGeometry(R * 0.27, 16, 12), new THREE.MeshToonMaterial({ color: 0xfbfbf6, gradientMap: null, emissive: 0x202020 }), { ol: 0.012, cast: false });
    white.scale.set(0.9, 1.1, 0.55); eye.add(white);
    const look = grp(eye, 0, 0, R * 0.12);
    const iris = mk(new THREE.CircleGeometry(R * 0.135, 20), new THREE.MeshBasicMaterial({ color: S.iris }), { ol: 0, cast: false }); look.add(iris);
    const pupil = mk(new THREE.CircleGeometry(R * 0.075, 16), new THREE.MeshBasicMaterial({ color: 0x0d0a10 }), { ol: 0, cast: false }); pupil.position.z = 0.001; look.add(pupil);
    const glint = mk(new THREE.CircleGeometry(R * 0.035, 10), new THREE.MeshBasicMaterial({ color: 0xffffff }), { ol: 0, cast: false }); at(glint, R * 0.045, R * 0.05, 0.002); look.add(glint);
    const lid = grp(eye); const lm = mk(new THREE.SphereGeometry(R * 0.285, 16, 10, 0, PI * 2, 0, PI / 2), skin, { ol: 0.008, cast: false }); lm.scale.set(0.92, 1.12, 0.6); lid.add(lm);
    const brow = grp(J.head, s * R * 0.36, HC + R * 0.5, R * 0.84); brow.add(mk(new THREE.BoxGeometry(R * 0.42, R * 0.09, R * 0.08), toon(S.hairStyle === 'bald' ? 0x3a2a22 : S.hair), { ol: 0.008, cast: false }));
    F.eyes.push({ s, eye, white, look, pupil, iris, lid, brow });
  }
  // painted mouth on a patch that follows the head's curvature
  const mc = document.createElement('canvas'); mc.width = 256; mc.height = 128; const mtex = new THREE.CanvasTexture(mc); mtex.colorSpace = THREE.SRGBColorSpace;
  const patch = new THREE.Mesh(new THREE.SphereGeometry(R * 1.005, 24, 12, PI / 2 - 0.62, 1.24, PI / 2 + 0.05, 0.5), new THREE.MeshBasicMaterial({ map: mtex, transparent: true, depthWrite: false }));
  patch.position.set(0, HC, 0); patch.scale.copy(headM.scale); patch.renderOrder = 2; J.head.add(patch);
  F.mouth = { g: mc.getContext('2d'), tex: mtex, key: '' };
  if (S.freckles) for (const s of [-1, 1]) for (let i = 0; i < 3; i++) { const f = new THREE.Mesh(new THREE.CircleGeometry(0.009, 6), new THREE.MeshBasicMaterial({ color: 0xc8784a }));
    const a = PI / 2 + s * (0.42 + i * 0.07), b = PI / 2 + 0.06 + (i % 2) * 0.05; f.position.set(Math.cos(a) * R * 1.0, HC - R * 0.05 + (i % 2) * 0.02, Math.sin(a) * R * 0.95); f.lookAt(f.position.clone().multiplyScalar(2)); J.head.add(f); void b; }
  for (const s of [-1, 1]) { const c = new THREE.Mesh(new THREE.CircleGeometry(R * 0.13, 14), new THREE.MeshBasicMaterial({ color: 0xff8f8f, transparent: true, opacity: 0.45 }));
    const a = PI / 2 + s * 0.55; c.position.set(Math.cos(a) * R * 0.99, HC - R * 0.12, Math.sin(a) * R * 0.92); c.lookAt(c.position.clone().multiplyScalar(2).setY(c.position.y)); J.head.add(c); }
  // hair
  const hairM = toon(S.hair);
  if (S.hairStyle === 'spiky') for (let i = 0; i < 13; i++) { const a = (i / 13) * PI * 2; const c = mk(new THREE.ConeGeometry(R * 0.2, R * 0.6, 6), hairM, { ol: 0.01 });
    const up = 0.55 + 0.35 * Math.sin(i * 2.3); at(c, Math.cos(a) * R * 0.55, HC + R * (0.62 + up * 0.2), Math.sin(a) * R * 0.5 - R * 0.1); c.rotation.set(Math.sin(a) * 0.9 - 0.2, 0, -Math.cos(a) * 0.9); J.head.add(c); }
  if (S.hairStyle === 'spiky') { const cap = mk(new THREE.SphereGeometry(R * 1.03, 20, 12, 0, PI * 2, 0, PI * 0.42), hairM, { ol: 0.012 }); at(cap, 0, HC + R * 0.04, -R * 0.06); cap.rotation.x = -0.25; J.head.add(cap); }
  if (S.hairStyle === 'short') { const cap = mk(new THREE.SphereGeometry(R * 1.03, 20, 12, 0, PI * 2, 0, PI * 0.45), hairM, { ol: 0.012 }); at(cap, 0, HC, -R * 0.05); cap.rotation.x = -0.3; J.head.add(cap); }
  if (S.hairStyle === 'bun') { J.head.add(at(mk(new THREE.SphereGeometry(R * 1.03, 20, 12, 0, PI * 2, 0, PI * 0.5), hairM, { ol: 0.012 }), 0, HC, -R * 0.04)); J.head.add(at(mk(new THREE.SphereGeometry(R * 0.4, 14, 10), hairM, { ol: 0.012 }), 0, HC + R * 0.95, -R * 0.35)); }
  if (S.hairStyle === 'puffs') for (const s of [-1, 1]) J.head.add(at(mk(new THREE.SphereGeometry(R * 0.45, 14, 10), hairM, { ol: 0.012 }), s * R * 0.85, HC + R * 0.7, -R * 0.1));
  if (S.hairStyle === 'puffs') J.head.add(at(mk(new THREE.SphereGeometry(R * 1.02, 20, 12, 0, PI * 2, 0, PI * 0.42), hairM, { ol: 0.012 }), 0, HC + R * 0.02, -R * 0.05));
  if (S.hairStyle === 'long') { J.head.add(at(mk(new THREE.SphereGeometry(R * 1.05, 20, 14, 0, PI * 2, 0, PI * 0.55), hairM, { ol: 0.012 }), 0, HC, -R * 0.06));
    const back = mk(new THREE.CapsuleGeometry(R * 0.75, R * 0.9, 6, 14), hairM, { ol: 0.012 }); at(back, 0, HC - R * 0.6, -R * 0.45); back.scale.z = 0.55; J.head.add(back); }
  if (S.mustache) for (const s of [-1, 1]) { const m = mk(new THREE.CapsuleGeometry(R * 0.09, R * 0.35, 4, 8), toon(0x2a1a14), { ol: 0.008 }); m.rotation.z = PI / 2 + s * 0.35; at(m, s * R * 0.2, HC - R * 0.22, R * 0.93); J.head.add(m); }
  if (S.beard) { const b = mk(new THREE.SphereGeometry(R * 0.75, 16, 10, 0, PI * 2, PI * 0.55, PI * 0.45), toon(S.hair), { ol: 0.012 }); at(b, 0, HC - R * 0.05, R * 0.15); J.head.add(b); }
  if (S.glasses) for (const s of [-1, 1]) { const g = mk(new THREE.TorusGeometry(R * 0.26, R * 0.03, 6, 18), toon(0x2a2a2a), { ol: 0 }); at(g, s * R * 0.36, HC + R * 0.16, R * 0.95); J.head.add(g); }
  if (S.goggles) { const strap = mk(new THREE.TorusGeometry(R * 1.0, R * 0.07, 6, 30), toon(0x3a3a3a), { ol: 0.008 }); strap.rotation.x = PI / 2 - 0.35; at(strap, 0, HC + R * 0.45, 0); J.head.add(strap);
    for (const s of [-1, 1]) { const lens = grp(J.head, s * R * 0.3, HC + R * 0.78, R * 0.72); lens.rotation.x = -0.6;
      lens.add(mk(new THREE.CylinderGeometry(R * 0.2, R * 0.2, R * 0.14, 16).rotateX(PI / 2), toon(0xb0b8c0), { ol: 0.01 }));
      lens.add(at(new THREE.Mesh(new THREE.CircleGeometry(R * 0.16, 16), new THREE.MeshBasicMaterial({ color: 0x8fe3ff })), 0, 0, R * 0.075)); } }
  if (S.hat === 'cap') { const h = grp(J.head, 0, HC + R * 0.55, 0); h.add(mk(new THREE.SphereGeometry(R * 0.92, 18, 10, 0, PI * 2, 0, PI / 2), toon(S.hatCol), { ol: 0.012 }));
    const brim = mk(new THREE.CylinderGeometry(R * 0.55, R * 0.55, 0.02, 16, 1, false, -PI / 2, PI), toon(S.hatCol), { ol: 0.008 }); at(brim, 0, 0.0, R * 0.55); h.add(brim); }
  if (S.hat === 'beanie') { const h = mk(new THREE.SphereGeometry(R * 1.03, 18, 10, 0, PI * 2, 0, PI * 0.45), toon(S.hatCol), { ol: 0.012 }); at(h, 0, HC + R * 0.05, 0); J.head.add(h);
    J.head.add(at(mk(new THREE.SphereGeometry(R * 0.16, 10, 8), toon(0xffffff), { ol: 0.008 }), 0, HC + R * 1.05, 0)); }
  J.headTop = grp(J.head, 0, HC + R * 1.05, 0);
  // arms: mitten hands with a thumb (open/fist via scale)
  for (const [s, n] of [[1, 'L'], [-1, 'R']]) {
    const sh = grp(J.spine, s * 0.27, 0.44, 0);
    sh.add(at(mk(new THREE.CapsuleGeometry(0.072, 0.15, 4, 10), C(S.top), { ol: 0.014 }), 0, -0.12, 0));
    const el = grp(sh, 0, -0.25, 0); el.add(at(mk(new THREE.CapsuleGeometry(0.066, 0.13, 4, 10), C(S.top), { ol: 0.014 }), 0, -0.1, 0));
    const hand = grp(el, 0, -0.25, 0); const palm = mk(new THREE.SphereGeometry(0.085, 12, 10), skin, { ol: 0.012 }); palm.scale.set(1, 1.1, 0.7); hand.add(palm);
    const th = grp(hand, s * 0.06, 0.02, 0.03); th.add(at(mk(new THREE.CapsuleGeometry(0.028, 0.05, 3, 6), skin, { ol: 0.008 }), 0, -0.03, 0)); th.rotation.z = s * 0.6;
    J['sh' + n] = sh; J['el' + n] = el; J['hand' + n] = hand; J['thumb' + n] = th;
  }
  for (const [s, n] of [[1, 'L'], [-1, 'R']]) {
    const hp = grp(J.hips, s * 0.1, -0.05, 0); hp.add(at(mk(new THREE.CapsuleGeometry(0.085, 0.13, 4, 10), C(S.pants), { ol: 0.014 }), 0, -0.13, 0));
    const kn = grp(hp, 0, -0.26, 0); kn.add(at(mk(new THREE.CapsuleGeometry(0.078, 0.12, 4, 10), C(S.pants), { ol: 0.014 }), 0, -0.1, 0));
    const ft = grp(kn, 0, -0.24, 0); const shoe = mk(new THREE.CapsuleGeometry(0.08, 0.13, 4, 10).rotateX(PI / 2), C(S.shoes), { ol: 0.014 }); at(shoe, 0, -0.01, 0.05); ft.add(shoe);
    ft.add(at(mk(new THREE.BoxGeometry(0.17, 0.035, 0.27), C(0xf6f2ea), { ol: 0.008 }), 0, -0.07, 0.05));
    J['hip' + n] = hp; J['kn' + n] = kn; J['ft' + n] = ft;
  }
  const shadow = new THREE.Mesh(new THREE.CircleGeometry(0.42 * sc, 20), new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: 0.22, depthWrite: false }));
  shadow.rotation.x = -PI / 2; scene.add(shadow);
  const ch = { root, J, F, S, shadow, name: styleName };
  ch.setFace = (f) => setFace(ch, f); return ch;
}

// f: {expr, mix:{expr,k}, look:[x,y], blink:0..1, squint}
export function setFace(ch, f) {
  const a = EXPR[f.expr] || EXPR.neutral, b = f.mix ? EXPR[f.mix.expr] : null, k = b ? f.mix.k : 0;
  const v = (n) => b ? lerp(a[n], b[n], k) : a[n];
  const R = ch.S.head;
  for (const e of ch.F.eyes) {
    const es = v('es'); e.white.scale.set(0.9 * es, 1.1 * es, 0.55); e.look.position.z = R * 0.12 * (0.6 + 0.4 * es);
    const lk = f.look || [0, 0]; e.look.position.x = clamp(lk[0], -1, 1) * R * 0.09; e.look.position.y = clamp(lk[1], -1, 1) * R * 0.09;
    const pu = v('pu'); e.pupil.scale.setScalar(pu); e.iris.scale.setScalar(0.85 + 0.15 * es);
    const lid = clamp(Math.max(v('lid'), f.blink || 0)); e.lid.rotation.x = lerp(-PI * 0.62, 0.05, lid); e.lid.scale.setScalar(es);
    e.brow.position.y = R * 0.95 + R * 0.5 * es - R * 0.5 + v('by') * 1.6 + (es - 1) * R * 0.3; e.brow.rotation.z = e.s * v('bt');
  }
  const shape = (b && k > 0.5) ? b.m : a.m, open = v('o');
  const key = shape + Math.round(open * 10); const M = ch.F.mouth;
  if (key !== M.key) { drawMouth(M.g, 256, 128, shape, open); M.tex.needsUpdate = true; M.key = key; }
}

// a seagull: body, wings (flap), head (look), beak (open), legs, optional party hat
export function makeGull(scene, o = {}) {
  const root = new THREE.Group(); scene.add(root); const J = {}; const s = o.scale || 1; const body = grp(root); body.scale.setScalar(s); J.body = body;
  const white = toon(0xfafafa), grey = toon(0x9aa3ad), yel = toon(0xffc12e);
  const b = mk(new THREE.SphereGeometry(0.3, 16, 12), white, { ol: 0.015 }); b.scale.set(0.8, 0.75, 1.35); at(b, 0, 0.45, 0); body.add(b);
  J.tail = grp(body, 0, 0.5, -0.35); J.tail.add(at(mk(new THREE.ConeGeometry(0.14, 0.3, 4).rotateX(-PI / 2), grey, { ol: 0.01 }), 0, 0, -0.12));
  J.head = grp(body, 0, 0.72, 0.3); J.head.add(mk(new THREE.SphereGeometry(0.17, 14, 12), white, { ol: 0.014 }));
  J.eyes = [];
  for (const sd of [-1, 1]) { const e = grp(J.head, sd * 0.1, 0.05, 0.1); e.add(mk(new THREE.SphereGeometry(0.055, 10, 8), toon(0xffffff), { ol: 0.008, cast: false }));
    const p = grp(e, 0, 0, 0.035); p.add(new THREE.Mesh(new THREE.SphereGeometry(0.028, 8, 6), new THREE.MeshBasicMaterial({ color: 0x111111 }))); J.eyes.push(p);
    const brow = mk(new THREE.BoxGeometry(0.09, 0.02, 0.02), toon(0x555555), { ol: 0, cast: false }); at(brow, sd * 0.1, 0.13, 0.12); brow.rotation.z = sd * -0.35; J.head.add(brow); }
  J.beakTop = grp(J.head, 0, -0.01, 0.13); J.beakTop.add(at(mk(new THREE.ConeGeometry(0.05, 0.22, 6).rotateX(PI / 2), yel, { ol: 0.008 }), 0, 0, 0.1));
  J.beakTop.add(at(mk(new THREE.SphereGeometry(0.022, 6, 4), toon(0xe8402f), { ol: 0 }), 0, -0.03, 0.15));
  J.beakLow = grp(J.head, 0, -0.04, 0.13); J.beakLow.add(at(mk(new THREE.ConeGeometry(0.04, 0.17, 6).rotateX(PI / 2), yel, { ol: 0.008 }), 0, 0, 0.08));
  for (const [sd, n] of [[1, 'L'], [-1, 'R']]) { const w = grp(body, sd * 0.2, 0.55, 0.05); const inner = grp(w); const seg = mk(new THREE.BoxGeometry(0.5, 0.04, 0.32), grey, { ol: 0.01 }); at(seg, sd * 0.25, 0, 0); inner.add(seg);
    const tip = grp(inner, sd * 0.5, 0, 0); tip.add(at(mk(new THREE.BoxGeometry(0.45, 0.03, 0.24), toon(0x3a3f48), { ol: 0.008 }), sd * 0.22, 0, -0.03)); J['wing' + n] = inner; J['tip' + n] = tip; }
  for (const sd of [-1, 1]) { const l = grp(body, sd * 0.08, 0.25, 0); l.add(at(mk(new THREE.CylinderGeometry(0.018, 0.018, 0.25, 5), yel, { ol: 0.006 }), 0, -0.12, 0)); l.add(at(mk(new THREE.BoxGeometry(0.1, 0.02, 0.12), yel, { ol: 0.006 }), 0, -0.25, 0.03)); J['leg' + sd] = l; }
  if (o.hat) { const h = grp(J.head, 0, 0.15, 0); h.add(at(mk(new THREE.ConeGeometry(0.09, 0.24, 12), toon(0xff4f9a), { ol: 0.01 }), 0, 0.12, 0)); h.add(at(mk(new THREE.SphereGeometry(0.035, 8, 6), toon(0xffe14a), { ol: 0.006 }), 0, 0.25, 0)); h.rotation.z = 0.25; J.hat = h; }
  const g = { root, J, kind: 'gull' };
  g.set = ({ flap = 0, beak = 0, look = [0, 0], tuck = 0, t = 0 }) => {
    const f = Math.sin(t * 18) * flap; J.wingL.rotation.z = lerp(0.25, f * 0.9 + 0.15, Math.min(1, flap * 3)) * (1 - tuck); J.wingR.rotation.z = -J.wingL.rotation.z;
    J.tipL.rotation.z = Math.sin(t * 18 - 0.8) * flap * 0.6; J.tipR.rotation.z = -J.tipL.rotation.z;
    if (tuck > 0) { J.wingL.rotation.y = -tuck * 1.3; J.wingR.rotation.y = tuck * 1.3; } else { J.wingL.rotation.y = 0; J.wingR.rotation.y = 0; }
    J.beakLow.rotation.x = beak * 0.6; J.head.rotation.set(-look[1] * 0.6, look[0] * 0.9, 0);
    J.eyes.forEach(p => p.position.set(look[0] * 0.02, look[1] * 0.02, 0.035));
    J['leg-1'].rotation.x = flap > 0.3 ? 0.9 : 0; J['leg1'].rotation.x = flap > 0.3 ? 0.9 : 0;
  };
  return g;
}
