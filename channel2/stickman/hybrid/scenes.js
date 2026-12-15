// "The Snowplough Driver" key frames (revised script, owner-approved direction 2026-12-14): flat 2D stickman cards
// (simple/stickfig.js) inside the reusable 3D set + vehicle kit (kit.js) on the Three.js lab engine.
import { THREE, V, PI, mk, toon, texMat, canvasTex, createStage, at } from '/lab/threejs/engine/core.js';
import * as KT from './kit.js';
import * as P from './pro.js';
const { K, rbox, cyl, add } = KT;

const W = +new URLSearchParams(location.search).get('w') || 1080, H = +new URLSearchParams(location.search).get('h') || 1920;
const S = createStage(W, H); const { scene, camera, composer } = S;
let tint = 0xffffff;

// ---------- characters: flat 2D cards (role outfits on the approved cast) ----------
export const OUT = {
  driver: { name: 'DRIVER', h: 1.0, hr: 1.05, shirt: '#e8742c', body: 'bean', vest: '#d7f04a', under: '#e8742c', hat: 'cap', hatCol: '#e8742c', hatBadge: '#ffffff', mous: true, hair: 'none' },
  mayor: { name: 'MAYOR', h: 1.08, hr: 1.0, shirt: '#2c3e70', body: 'bean', badge: '#e0b43a', hair: 'tuft', glasses: true },
};
function card(o) {   // {ch, x, z, y, h, pose, expr, face, view, rot, crop (keep the top fraction), tint}
  const cw = 640, chh = 1024, c = document.createElement('canvas'); c.width = cw; c.height = chh; const g = c.getContext('2d');
  if (o.crop) { g.beginPath(); g.rect(0, 0, cw, chh * o.crop); g.clip(); }
  window.StickFig.fig(g, { x: cw / 2, y: 980, H: 860, ch: OUT[o.ch] || o.ch, pose: o.pose || 'stand', expr: o.expr || 'neutral', face: o.face || 1, view: o.view || 'side', shadow: false });
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  const hh = (o.h || 1.75) * chh / 860, ww = hh * cw / chh;
  const m = new THREE.Mesh(new THREE.PlaneGeometry(ww, hh), new THREE.MeshBasicMaterial({ map: t, transparent: true, alphaTest: 0.35, color: o.tint ?? tint, fog: false, toneMapped: false, side: THREE.DoubleSide }));
  m.position.set(o.x, (o.y || 0) + hh / 2 - hh * 44 / chh, o.z);
  m.rotation.y = o.rot ?? Math.atan2(camera.position.x - o.x, camera.position.z - o.z); m.renderOrder = 3; (o.parent || scene).add(m);
  if (o.blob !== false) KT.decal(scene, KT.TX.blob(), o.x, o.z, 1.1, 0.6, (o.y || 0) + 0.04, 0.8);
  return m;
}
let CAM = null;
const cam = (p, look, fov = 50) => { CAM = { p: p.clone(), l: look.clone(), f: fov }; camera.fov = fov; camera.position.copy(p); camera.lookAt(look); camera.updateProjectionMatrix(); };
const place = (o, x, y, z, ry = 0) => { at(o, x, y, z); o.rotation.y = ry; scene.add(o); return o; };
const sign = (text, w, h, bg, fg, font = 900) => new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ toneMapped: false, map: canvasTex('sg' + text, 512, Math.round(512 * h / w), (g, cw, ch) => {
  g.fillStyle = bg; g.fillRect(0, 0, cw, ch); g.fillStyle = fg; g.textAlign = 'center'; g.textBaseline = 'middle'; const lines = text.split('\n');
  lines.forEach((l, i) => { g.font = `${font} ${Math.min(ch / lines.length * 0.6, cw / l.length * 1.6)}px Inter, sans-serif`; g.fillText(l, cw / 2, ch * (i + 0.5) / lines.length); }); }) }));
function snowStreet(o = {}) {   // the reusable snowy residential street along x (houses on the far side at z = o.zh)
  KT.ground(scene, true); KT.road(scene, 220, 9, { snowy: true, ruts: o.ruts, z: o.z ?? 0 });
  const zh = o.zh ?? -15;
  for (let i = 0; i < (o.n ?? 6); i++) place(KT.house({ seed: i + (o.seed || 1), snow: true, smoke: i % 2 === 0, w: 7.5 + (i % 3), floors: 1 + ((i + 1) % 2) }), -30 + i * 12, 0, zh);
  for (let i = 0; i < 7; i++) KT.fence(scene, -33 + i * 12, zh + 5.6, 14, true);
  for (let i = 0; i < 9; i++) KT.pine(scene, -36 + i * 9 + (i % 2) * 3, zh - 9 - (i % 3) * 3, 1.3 + (i % 3) * 0.25, true, i + 30);
  KT.backdrop(scene, { z: zh - 34 });
}

// ---------- the six key frames ----------
const SCENES = {
  // 1 HOOK (0-3.4 s, frame 0 = thumbnail): the morning after the blizzard, the mayor waist-deep in the buried street
  buried() {
    K.night = true; tint = 0xd8e0f6;
    cam(V(1.0, 0.7, 11.5), V(0.3, 2.4, 0), 54); KT.sky(scene, camera, '#0a1230', '#243766', '#46598c', { stars: true, moon: [-60, 70, -300, 12, 0xf4f1e2] });
    KT.lightRig(scene, { hemi: [0x8fa6de, 0x2a3350, 1.25], sun: [0xbcd0ff, 0.9, V(-30, 45, 20)], at: V(0, 0, 0), fog: [0x3c4d7c, 25, 120], box: 26 });
    snowStreet({ ruts: false, zh: -15 });
    for (const [x, c, b] of [[-8, 0xc0392b, 1], [-1.5, 0x2f6fb3, 0.75], [5, 0xe0b43a, 1.05], [11, 0x3c9a6a, 0.9]]) place(KT.car(c, { snow: 3, buried: b }), x, 0, -2.4, 0);
    KT.berm(scene, -20, 20, 2.6, 1.0, 3); KT.berm(scene, -20, 20, -6.2, 1.2, 4);
    KT.streetLamp(scene, -6.5, 3.4, { side: 1 }); KT.streetLamp(scene, 9, 3.4, { side: -1 });
    card({ ch: 'mayor', x: 0.4, z: 6.0, h: 1.9, y: -0.6, pose: { lean: 0, armN: [150, 172], armF: [-150, -172], legN: [6, 1], legF: [-6, -1] }, expr: 'scared', view: 'front', blob: false });
    KT.snowCap(scene, 0.4, 0, 6.05, 1.5, 0.75, 1.1, 77);
    KT.snowfall(scene, camera, { far: 3000, spread: 26 });
    return { cap: ['FIRED TO SAVE', '$40,000', 'A YEAR'], tag: 'A fictional story' };
  },
  // 2 (3.4-6.5 s): city hall, autumn: the budget chart, the robot poster, the driver holding his cap
  office() {
    K.night = false; tint = 0xfff3e6;
    cam(V(0.1, 1.6, 4.4), V(0.05, 1.75, -1), 58); scene.background = new THREE.Color(0x2a2a2a);
    KT.lightRig(scene, { hemi: [0xfff2dc, 0x6a4a30, 1.35], sun: [0xffe2b0, 1.5, V(6, 9, 8)], at: V(0, 0, 0), box: 8 });
    const fl = new THREE.Mesh(new THREE.PlaneGeometry(14, 14), texMat(canvasTex('fl2', 256, 256, (g, w) => { for (let i = 0; i < 8; i++) { g.fillStyle = ['#a8693a', '#b5743f', '#9c6235'][i % 3]; g.fillRect(0, i * 32, w, 30); g.fillStyle = '#5a3a20'; g.fillRect(0, i * 32 + 30, w, 2); } }, [5, 5])));
    fl.rotation.x = -PI / 2; fl.receiveShadow = true; scene.add(fl);
    const wall = (x, z, ry, col) => { const m = mk(new THREE.BoxGeometry(14, 6, 0.2), col, { ol: 0 }); at(m, x, 3, z); m.rotation.y = ry; scene.add(m);
      const wa = mk(new THREE.BoxGeometry(14, 1.0, 0.24), 0x3d5c42, { ol: 0 }); at(wa, x, 0.5, z); wa.rotation.y = ry; scene.add(wa);
      const rail = mk(new THREE.BoxGeometry(14, 0.08, 0.3), 0x2c4430, { ol: 0 }); at(rail, x, 1.02, z); rail.rotation.y = ry; scene.add(rail); };
    wall(0, -2.5, 0, 0x5d8a62); wall(-4.2, 0, PI / 2, 0x527c57); wall(4.6, 0, PI / 2, 0x527c57);
    const chart = new THREE.Mesh(new THREE.PlaneGeometry(2.0, 1.45), new THREE.MeshBasicMaterial({ toneMapped: false, map: canvasTex('chart2', 520, 377, (g, w, h) => { g.fillStyle = '#fbf7ec'; g.fillRect(0, 0, w, h);
      g.strokeStyle = '#333'; g.lineWidth = 8; g.strokeRect(4, 4, w - 8, h - 8); g.fillStyle = '#222'; g.font = '900 38px Inter, sans-serif'; g.textAlign = 'center'; g.fillText('SNOW BUDGET', w / 2, 56);
      [0.7, 0.72, 0.68, 0.7, 0.22].forEach((k, i) => { g.fillStyle = i === 4 ? '#d94040' : '#4a9a55'; g.fillRect(48 + i * 92, h - 26 - k * 230, 62, k * 230); });
      g.fillStyle = '#d94040'; g.font = '900 34px Inter, sans-serif'; g.fillText('-$40,000/yr', 340, 112); }) }));
    at(chart, -1.55, 2.6, -2.38); scene.add(chart);
    const poster = new THREE.Mesh(new THREE.PlaneGeometry(1.1, 1.5), new THREE.MeshBasicMaterial({ toneMapped: false, map: canvasTex('poster', 300, 410, (g, w, h) => { g.fillStyle = '#1f4fa8'; g.fillRect(0, 0, w, h);
      g.fillStyle = '#fff'; g.font = '900 40px Inter, sans-serif'; g.textAlign = 'center'; g.fillText('ROBOT', w / 2, 60); g.fillText('PLOUGH', w / 2, 104);
      g.fillStyle = '#f1f3f6'; g.fillRect(60, 170, 180, 90); g.fillStyle = '#2d6fd6'; g.fillRect(230, 200, 30, 70); g.fillStyle = '#222'; for (const x of [90, 210]) { g.beginPath(); g.arc(x, 270, 26, 0, 7); g.fill(); }
      g.fillStyle = '#ffd21f'; g.font = '900 36px Inter, sans-serif'; g.fillText('NO WAGES', w / 2, 350); g.fillText('NO SICK DAYS', w / 2, 392); }) }));
    at(poster, 0.55, 2.55, -2.38); scene.add(poster);
    const win = new THREE.Mesh(new THREE.PlaneGeometry(1.6, 2.0), new THREE.MeshBasicMaterial({ toneMapped: false, map: canvasTex('win2', 256, 320, (g, w, h) => { const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, '#9cc6ea'); gr.addColorStop(1, '#e6f1f8'); g.fillStyle = gr; g.fillRect(0, 0, w, h);
      for (let i = 0; i < 6; i++) { g.fillStyle = ['#c9604f', '#5d93cf', '#e2bf58'][i % 3]; g.fillRect(i * 46, h * 0.58 - (i % 3) * 24, 40, h); g.fillStyle = '#8a5a3a'; g.beginPath(); g.moveTo(i * 46 - 4, h * 0.58 - (i % 3) * 24); g.lineTo(i * 46 + 20, h * 0.5 - (i % 3) * 24); g.lineTo(i * 46 + 44, h * 0.58 - (i % 3) * 24); g.fill(); }
      g.fillStyle = '#d98f4e'; for (let i = 0; i < 30; i++) g.fillRect((i * 37) % w, h * 0.85 + (i * 13) % 30, 6, 4); g.strokeStyle = '#f4efe4'; g.lineWidth = 16; g.strokeRect(0, 0, w, h); g.beginPath(); g.moveTo(w / 2, 0); g.lineTo(w / 2, h); g.moveTo(0, h / 2); g.lineTo(w, h / 2); g.stroke(); }) }));
    at(win, 2.35, 2.6, -2.38); scene.add(win);
    for (const [x, y, c] of [[-2.9, 3.0, 0xb98a50], [-2.9, 2.2, 0x6a8fb5]]) { const f = mk(rbox(0.6, 0.45, 0.05, 0.02), 0x3a2a1a, { ol: 0.01 }); at(f, x, y, -2.37); scene.add(f); const p = new THREE.Mesh(new THREE.PlaneGeometry(0.48, 0.34), toon(c)); at(p, x, y, -2.34); scene.add(p); }
    scene.add(at(mk(rbox(0.8, 1.6, 0.6, 0.03), 0x7c8590), -3.4, 0.8, -1.9)); for (let i = 0; i < 3; i++) scene.add(at(mk(rbox(0.6, 0.04, 0.02, 0.01), 0x4a525c, { ol: 0 }), -3.4, 0.4 + i * 0.5, -1.59));
    scene.add(at(mk(cyl(0.22, 0.16, 0.45, 14), 0xb5603a), 3.6, 0.23, -1.6)); for (let i = 0; i < 6; i++) scene.add(at(mk(new THREE.IcosahedronGeometry(0.28, 1), 0x3f8a4a), 3.6 + Math.cos(i) * 0.2, 0.7 + i * 0.12, -1.6 + Math.sin(i * 2) * 0.2));
    scene.add(at(mk(rbox(2.6, 0.12, 1.2, 0.03), 0x8a5230), 0.9, 0.95, -0.6)); scene.add(at(mk(rbox(2.4, 0.85, 0.08, 0.02), 0x7a4628), 0.9, 0.48, -0.05));
    scene.add(at(mk(rbox(0.5, 0.04, 0.38, 0.01), 0xf6f1e4), 0.5, 1.03, -0.55));
    scene.add(at(mk(cyl(0.03, 0.03, 0.4, 8), 0xc9a24a), 0.0, 1.2, -0.75)); const shade = mk(new THREE.CylinderGeometry(0.1, 0.22, 0.16, 16, 1, false, 0, PI), 0x2e7a46); shade.rotation.z = PI / 2; scene.add(at(shade, 0.0, 1.42, -0.75));
    const nm = sign('MAYOR', 0.58, 0.14, '#d9c27a', '#3a2a10', 800); at(nm, 1.6, 1.09, -0.135); scene.add(nm); scene.add(at(mk(rbox(0.6, 0.16, 0.12, 0.02), 0xd9c27a), 1.6, 1.09, -0.2));
    card({ ch: 'mayor', x: 1.0, z: -1.15, h: 1.9, pose: { lean: 0, armN: [-100, -168], armF: [-10, -4], legN: [6, 1], legF: [-6, -1] }, expr: 'happy', face: -1, view: 'side', blob: false });
    card({ ch: 'driver', x: -0.75, z: 0.55, h: 1.8, pose: { lean: 4, armN: [20, 70], armF: [16, 64], legN: [5, 1], legF: [-5, -1] }, expr: 'sad', face: 1, view: 'side' });
    return { cap: ['A', 'ROBOT', 'INSTEAD'] };
  },
  // 3 (12-16 s): overhead of the crossroads as the blizzard hits: the robot stopped sideways, everything queued behind it
  overhead(o = {}) {
    K.night = true; tint = 0xe2e7f8;
    cam(V(-5, 38, 19), V(-4, 0, 2.5), 46); KT.sky(scene, camera, '#1b2546', '#4b4f7e', '#8f7fa0');
    KT.lightRig(scene, { hemi: [0xc8cff2, 0x4a4a6a, 1.35], sun: [0xffc090, 1.5, V(-40, 30, -10)], at: V(0, 0, 0), fog: [0x5a5a86, 50, 150], box: 40 });
    KT.ground(scene, true); KT.road(scene, 200, 9, { snowy: true }); KT.road(scene, 200, 9, { snowy: true, rot: PI / 2 });
    let k = 0; for (const [x, z] of [[-14, -14], [14, -14], [-14, 14], [14, 14], [-28, -14], [28, 14], [-28, 14], [28, -14], [-14, -30], [14, 30], [-14, 30], [14, -30]]) {
      place(KT.house({ seed: k + 3, snow: true, smoke: k % 3 === 0 }), x, 0, z, (k++ % 2) * PI / 2); }
    for (let i = 0; i < 16; i++) KT.pine(scene, -40 + (i * 37) % 80, -40 + (i * 23) % 80, 1.2, true, i + 50);
    const rb = place(KT.robot({ snow: false }), 0.5, 0, 0.5, 0.95); rb.scale.setScalar(1.6);
    if (o.wiggle) KT.TICK.push(t => { rb.rotation.y = 0.95 + Math.sin(t * 9) * 0.06 * Math.max(0, 1 - t / 2.2); });
    place(KT.bus({ snow: true }), -14, 0, -2.2, 0); place(KT.car(0x2c3e70, { snow: 1.5 }), -24, 0, -2.2, 0); place(KT.car(0xc0392b, { snow: 1.5 }), -30, 0, -2.2, 0);
    place(KT.ambulance({ snow: true }), 2.2, 0, 12, -PI / 2); place(KT.car(0xe0b43a, { snow: 1.5 }), 2.2, 0, 20, -PI / 2);
    for (const [x, z, s] of [[-6, -6, 1], [6, 6, -1], [-6, 6, 1], [6, -6, -1]]) KT.streetLamp(scene, x, z, { side: s, k: 16 });
    KT.snowfall(scene, camera, { far: 2200, spread: 50, depth: 50, near: 60 });
    return { cap: ['STOPPED', 'SIDEWAYS', ''] };
  },
  // 4 (24-28 s): inside the old plough, driving back into the buried town at night (first-person)
  cab() {
    K.night = true; tint = 0xffffff;
    cam(V(-0.35, 2.42, 0.85), V(-0.2, 1.8, -6), 64); KT.sky(scene, camera, '#070d22', '#18244a', '#2d3a64', { stars: true });
    KT.lightRig(scene, { hemi: [0x6f86c0, 0x1a2036, 0.85], fog: [0x1b2442, 30, 130] });
    KT.ground(scene, true); KT.road(scene, 400, 9, { snowy: true, rot: PI / 2, z: -150 });
    for (let i = 0; i < 8; i++) place(KT.car([0xc0392b, 0x2f6fb3, 0xe0b43a, 0x3c9a6a][i % 4], { snow: 3, buried: 0.9 }), (i % 2 ? 5.6 : -5.6), 0, -14 - i * 9, PI / 2);
    for (let i = 0; i < 6; i++) { KT.streetLamp(scene, i % 2 ? 7.5 : -7.5, -12 - i * 13, { side: i % 2 ? -1 : 1, k: 18 });
      place(KT.house({ seed: i + 20, snow: true, porch: true }), i % 2 ? 17 : -17, 0, -14 - i * 13, i % 2 ? -PI / 2 : PI / 2); }

    KT.headBeam(scene, V(-0.95, 1.4, -2.9), V(-0.6, 0, -24), { k: 70, cone: false }); KT.headBeam(scene, V(0.95, 1.4, -2.9), V(0.6, 0, -24), { k: 70, cone: false });
    const fillIn = new THREE.PointLight(0x9fb4e0, 4, 3.5, 1.2); fillIn.position.set(-0.3, 2.6, 0.6); scene.add(fillIn);
    // hood + amber glow
    scene.add(at(mk(rbox(2.4, 0.12, 1.9, 0.06), 0xe56f22, { ol: 0.01 }), 0, 1.92, -2.35));
    const amber = new THREE.PointLight(0xffa21a, 6, 5, 1.2); amber.position.set(0, 3.3, -0.6); scene.add(amber);
    const dash = mk(rbox(3.4, 0.5, 1.1, 0.12), 0x30343c, { ol: 0.01 }); at(dash, 0, 1.6, -1.0); scene.add(dash);
    const clus = mk(rbox(1.0, 0.36, 0.42, 0.08), 0x26292f, { ol: 0.01 }); at(clus, -0.48, 1.93, -0.78); scene.add(clus);
    const gauges = new THREE.Mesh(new THREE.PlaneGeometry(0.86, 0.28), new THREE.MeshBasicMaterial({ toneMapped: false, map: canvasTex('gauges', 430, 140, (g, w, h) => { g.fillStyle = '#0c0d10'; g.fillRect(0, 0, w, h);
      for (const [cx, col, a] of [[75, '#ffb03a', 0.9], [355, '#ffffff', 0.3]]) { g.strokeStyle = col; g.lineWidth = 5; g.beginPath(); g.arc(cx, 76, 52, PI * 0.8, PI * 2.2); g.stroke();
        for (let i = 0; i <= 8; i++) { const q = PI * 0.8 + i / 8 * PI * 1.4; g.beginPath(); g.moveTo(cx + Math.cos(q) * 44, 76 + Math.sin(q) * 44); g.lineTo(cx + Math.cos(q) * 52, 76 + Math.sin(q) * 52); g.stroke(); }
        g.strokeStyle = '#ff5a2a'; g.lineWidth = 4; const q = PI * 0.8 + a * PI * 1.4; g.beginPath(); g.moveTo(cx, 76); g.lineTo(cx + Math.cos(q) * 46, 76 + Math.sin(q) * 46); g.stroke(); }
      g.fillStyle = '#123a5a'; g.fillRect(150, 22, 130, 96); g.fillStyle = '#7fd8ff'; g.font = '700 22px Inter, sans-serif'; g.textAlign = 'center'; g.fillText('-14°C', 215, 60); g.fillText('04:12', 215, 96); }) }));
    gauges.position.set(-0.48, 1.95, -0.565); gauges.lookAt(camera.position); scene.add(gauges);
    const nav = new THREE.Mesh(new THREE.PlaneGeometry(0.5, 0.32), new THREE.MeshBasicMaterial({ toneMapped: false, map: canvasTex('nav', 250, 160, (g, w, h) => { g.fillStyle = '#0d2236'; g.fillRect(0, 0, w, h); g.strokeStyle = '#2f6a96'; g.lineWidth = 3;
      for (let i = 0; i < 6; i++) { g.beginPath(); g.moveTo(0, i * 30 + 10); g.lineTo(w, i * 30 + 25); g.stroke(); } g.strokeStyle = '#4ff0a0'; g.lineWidth = 7; g.beginPath(); g.moveTo(w / 2, h); g.lineTo(w / 2, 40); g.lineTo(w - 40, 20); g.stroke(); g.fillStyle = '#ffffff'; g.beginPath(); g.arc(w / 2, h - 20, 9, 0, 7); g.fill(); }) }));
    nav.position.set(0.42, 1.92, -0.72); nav.lookAt(camera.position); scene.add(nav);
    for (const x of [0.9, 1.25]) { const v = mk(rbox(0.26, 0.12, 0.06, 0.03), 0x15171b, { ol: 0.005 }); at(v, x, 1.83, -0.5); scene.add(v); }
    for (const s of [-1, 1]) { const p = mk(rbox(0.14, 1.9, 0.14, 0.05), 0x2a2d33, { ol: 0.005 }); p.rotation.z = s * -0.08; p.rotation.x = -0.25; at(p, s * 1.62, 2.75, -1.5); scene.add(p); }
    scene.add(at(mk(rbox(3.6, 0.12, 2.2, 0.04), 0x24272d, { ol: 0 }), 0, 3.6, -0.3));
    const mir = mk(rbox(0.5, 0.16, 0.06, 0.04), 0x1a1c20, { ol: 0.005 }); at(mir, 0.15, 3.35, -1.25); scene.add(mir);
    const wheel = mk(new THREE.TorusGeometry(0.4, 0.05, 12, 40), 0x2c2f35, { ol: 0.006 }); wheel.rotation.x = -1.0; at(wheel, -0.45, 1.86, -0.18); scene.add(wheel);
    for (const a of [0, 2.1, 4.2]) { const sp = mk(rbox(0.36, 0.05, 0.03, 0.01), 0x3a3e45, { ol: 0 }); sp.rotation.set(-1.0, 0, a); at(sp, -0.45 + Math.cos(a) * 0.17, 1.86 + Math.sin(a) * 0.08, -0.18 - Math.sin(a) * 0.05); scene.add(sp); }
    const hub = mk(cyl(0.1, 0.1, 0.06, 16), 0x3a3e45, { ol: 0.004 }); hub.rotation.x = PI / 2 - 1.0; at(hub, -0.45, 1.86, -0.18); scene.add(hub);
    for (const [x, y] of [[-0.82, 1.98], [-0.08, 1.98]]) { const h = new THREE.Mesh(new THREE.SphereGeometry(0.07, 14, 10), new THREE.MeshBasicMaterial({ color: 0x161616 })); h.scale.set(1, 0.8, 1); at(h, x, y, -0.12); scene.add(h);
      const arm = new THREE.Mesh(cyl(0.012, 0.012, 0.7, 6), new THREE.MeshBasicMaterial({ color: 0x161616 })); arm.rotation.x = 1.15; at(arm, x * 1.1, 1.82, 0.2); scene.add(arm); }
    for (const x of [-0.75, 0.6]) { const wp = mk(rbox(1.0, 0.03, 0.03, 0.01), 0x111111, { ol: 0 }); wp.rotation.z = 0.12; at(wp, x, 2.06, -1.62); scene.add(wp); }
    const frost = new THREE.Mesh(new THREE.PlaneGeometry(3.4, 1.4), new THREE.MeshBasicMaterial({ transparent: true, depthWrite: false, toneMapped: false, map: canvasTex('frost', 512, 256, (g, w, h) => { const gr = g.createRadialGradient(w / 2, h * 0.45, h * 0.35, w / 2, h * 0.45, w * 0.62);
      gr.addColorStop(0, 'rgba(230,240,255,0)'); gr.addColorStop(1, 'rgba(230,240,255,0.55)'); g.fillStyle = gr; g.fillRect(0, 0, w, h); }) }));
    KT.snowfall(scene, camera, { far: 1800, spread: 14, depth: 30, near: 40 });
    return { cap: ['HIS PRICE:', '$120,000', ''] };
  },
  // 5 (28-31 s): the old plough clears the town: snow thrown off the blade, a cleared lane and banks behind it
  plough(o = {}) {
    K.night = !o.dawn; tint = o.dawn ? 0xfff0e4 : 0xe8ecff;
    cam(V(12.5, 2.0, 11), V(0.8, 2.0, -0.5), 46);
    if (o.dawn) { KT.sky(scene, camera, '#4a64a8', '#f0a070', '#ffd59a', { clouds: '#f6b38e', sun: [-200, 14, -160, 12, 0xfff2c8] });
      KT.lightRig(scene, { hemi: [0xffe0c8, 0x5a6a8a, 1.25], sun: [0xffb878, 2.2, V(-40, 9, -20)], at: V(0, 0, 0), fog: [0xe8b090, 30, 140], box: 22 }); }
    else { KT.sky(scene, camera, '#0b1230', '#273a6e', '#46588a', { stars: true, moon: [120, 80, -260, 10, 0xf4f1e2] });
      KT.lightRig(scene, { hemi: [0x8ea6dd, 0x2a3350, 1.0], sun: [0xbcd0ff, 0.9, V(-20, 40, 25)], at: V(0, 0, 0), fog: [0x33406a, 26, 120], box: 22 }); }
    const rig = new THREE.Group(); scene.add(rig); const sp = o.speed ?? 1.6; KT.TICK.push(t => { rig.position.x = t * sp; });
    snowStreet({ ruts: false, zh: -17, seed: 4 });
    const clear = new THREE.Mesh(new THREE.PlaneGeometry(40, 4.2), texMat(KT.TX.road(false))); clear.rotation.x = -PI / 2; clear.position.set(-18, 0.03, 0); scene.add(clear);
    KT.berm(scene, -40, 0, 2.6, 0.8, 11); KT.berm(scene, -40, 0, -2.6, 0.8, 12);
    const p = KT.plough({ snowLoad: true }); at(p, -1.0, 0, 0); rig.add(p);
    for (let i = 0; i < 6; i++) KT.snowCap(rig, 5.0 + i * 0.4, 0, -0.6 + i * 0.5, 1.3, 1.0 - i * 0.08, 1.1, 90 + i);
    KT.spray(rig, V(5.3, 0.9, 1.4), V(1, 0, 0), { side: 1, n: 700, height: 1.1, size: 0.06 });
    KT.headBeam(rig, V(3.2, 1.98, 0.95), V(20, 0, 2.5), { k: 90, op: 0.28 }); KT.headBeam(rig, V(3.2, 1.98, -0.95), V(20, 0, -2.5), { k: 90, op: 0.28 });
    const am = new THREE.PointLight(0xffa21a, 30, 14, 1.4); am.position.set(0, 3.9, 0); rig.add(am);
    for (const x of [-12, 12]) KT.streetLamp(scene, x, 3.6, { side: x < 0 ? 1 : -1, k: 18 });
    card({ ch: 'driver', x: 0.12, z: 1.27, y: 1.48, h: 1.7, pose: { lean: 6, armN: [70, 95], armF: [64, 90], legN: [80, 4], legF: [76, 0] }, expr: 'happy', face: 1, view: 'side', crop: 0.5, blob: false, rot: 0, parent: rig });
    KT.snowfall(scene, camera, { far: o.dawn ? 900 : 2200, spread: 26 });
    return { cap: ['EVERY ROAD', 'CLEAR', 'BY SUNRISE'] };
  },
  // 6 PAYOFF (33-37 s): sunrise at his house: the robot he bought for $50, with his mailbox bolted on top
  payoff(o = {}) {
    K.night = false; tint = 0xfff0e0;
    cam(V(4.6, 1.7, 8.6), V(0.4, 1.7, 0), 48); KT.sky(scene, camera, '#3d5fa8', '#f39a5c', '#ffd08a', { clouds: '#f6b38e', sun: [-60, 22, -240, 14, 0xfff2c8] });
    KT.lightRig(scene, { hemi: [0xffe2c4, 0x5a6a8a, 1.3], sun: [0xffb878, 2.6, V(-40, 9, -20)], at: V(0, 0, 0), fog: [0xf0b890, 35, 150], box: 18 });
    KT.ground(scene, true); KT.road(scene, 220, 9, { snowy: false, z: 7 }); KT.berm(scene, -30, -5, 2.9, 0.9, 21); KT.berm(scene, 6, 30, 2.9, 0.9, 22);
    place(KT.house({ seed: 2, wall: '#c9604f', snow: true, smoke: true, w: 8 }), -1.5, 0, -7);
    if (!o.clear) { KT.fence(scene, -7, 1.2, 15, true); KT.fence(scene, 2.6, 1.2, 15, true); }
    for (const [x, z, s] of [[-12, -8, 1.4], [9, -10, 1.6], [12, -6, 1.2]]) KT.pine(scene, x, z, s, true, x + 70); KT.bareTree(scene, 6, -3, 1.2, 5);
    KT.backdrop(scene, { z: -40, hill: 0xf1d6c4 });
    if (o.clear) {   // NEW ENDING (owner 2026-12-14): the robot he bought now clears HIS driveway, for free
      const r = place(KT.robot({ snow: false }), o.still ? 1.0 : -1.6, 0, 1.9, 0);
      const nw = sign('NO WAGES', 1.5, 0.32, '#2d6fd6', '#ffffff'); at(nw, -0.1, 1.07, 1.045); r.add(nw);
      KT.snowCap(r, 2.75, 0, 0, 1.0, 0.55, 1.1, 95); KT.spray(r, V(2.5, 0.6, -0.9), V(1, 0, 0), { side: -1, n: 420, height: 0.8, size: 0.05 });
      const lane = new THREE.Mesh(new THREE.PlaneGeometry(12, 2.2), texMat(KT.TX.road(false))); lane.rotation.x = -PI / 2; lane.position.set(-8.5, 0.03, 1.9); r.add(lane); lane.position.set(-6.2, 0.03, 0);
      if (!o.still) KT.TICK.push(t => { r.position.x = -1.6 + t * 0.9; });
      card({ ch: 'driver', x: 2.3, z: 4.4, h: 1.8, pose: { lean: -3, armN: [150, 160], armF: [-10, -4], legN: [6, 1], legF: [-6, -1] }, expr: 'happy', face: -1, view: 'side' });
      return { cap: ['NOW IT CLEARS', 'HIS DRIVEWAY', ''] };
    }
    const r = place(KT.robot({ snow: false }), 1.6, 0, 0.1, -0.35);
    const nw = sign('NO WAGES', 1.5, 0.32, '#2d6fd6', '#ffffff'); at(nw, -0.1, 1.07, 1.045); r.add(nw);
    const post = mk(cyl(0.05, 0.05, 1.0, 8), 0x4a3424, { ol: 0.008 }); at(post, 1.4, 2.1, 0.1); scene.add(post);
    const mb = mk(rbox(0.7, 0.42, 0.42, 0.18), 0xd62a2a, { ol: 0.015 }); at(mb, 1.4, 2.78, 0.1); scene.add(mb);
    const flag = mk(rbox(0.06, 0.34, 0.04, 0.01), 0xffd21f, { ol: 0.006 }); at(flag, 1.7, 3.05, 0.34); scene.add(flag);
    const n = sign('No. 12', 0.4, 0.14, '#ffffff', '#222', 800); at(n, 1.4, 2.78, 0.32); scene.add(n);
    card({ ch: 'driver', x: -0.4, z: 2.4, h: 1.8, pose: { lean: -3, armN: [150, 160], armF: [-10, -4], legN: [6, 1], legF: [-6, -1] }, expr: 'happy', face: 1, view: 'side' });
    return { cap: ['IT HOLDS HIS', 'MAILBOX', 'NOW'] };
  },
  // ---------- demo shots (approved storyboard SNOWPLOUGH.md) ----------
  october(o = {}) {   // sunny autumn street: the robot plough on a test drive, leaves on the road
    K.night = false; tint = 0xfff4e6;
    cam(V(-0.5, 1.8, 13.5), V(0.5, 1.4, 0), 46); KT.sky(scene, camera, '#3f86d8', '#8cc0ee', '#d8ecfa', { clouds: '#ffffff', sun: [80, 90, -200, 10, 0xfff6d8] });
    KT.lightRig(scene, { hemi: [0xfff2dc, 0x7a6a50, 1.35], sun: [0xffe8c0, 2.4, V(30, 40, 20)], at: V(0, 0, 0), fog: [0xcfe2f2, 45, 160], box: 24 });
    KT.ground(scene, false); KT.road(scene, 220, 9, { snowy: false });
    for (let i = 0; i < 6; i++) place(KT.house({ seed: i + 7, snow: false, w: 7.5 + (i % 3), floors: 1 + (i % 2) }), -30 + i * 12, 0, -15);
    for (let i = 0; i < 7; i++) KT.fence(scene, -33 + i * 12, -9.4, 14, false);
    for (let i = 0; i < 8; i++) KT.bareTree(scene, -28 + i * 8, -7.5 - (i % 2) * 1.5, 1.2, i + 3);
    KT.backdrop(scene, { z: -48, hill: 0x8fbf6a });
    const lv = new THREE.Group(); scene.add(lv); for (let i = 0; i < 160; i++) { const r = (i * 9301 + 49297) % 233280 / 233280;
      const l = new THREE.Mesh(new THREE.PlaneGeometry(0.16, 0.1), toon([0xd9822b, 0xc0392b, 0xe0b43a][i % 3])); l.rotation.set(-PI / 2, 0, r * 6); l.position.set(-14 + (i * 37 % 280) / 10, 0.04, -4.5 + (i * 53 % 90) / 10); lv.add(l); }
    const rb = place(KT.robot({ snow: false }), -3, 0, 1.2, 0); KT.TICK.push(t => { rb.position.x = -3 + t * 2.2; });
    return { cap: ['', 'OCTOBER', ''] };
  },
  blizzard(o = {}) {   // the blizzard hits the street at night: wind-driven heavy snow, the robot crawling on
    K.night = true; tint = 0xd8e0f6;
    cam(V(-2, 2.2, 13), V(1, 2.0, 0), 50); KT.sky(scene, camera, '#0a1028', '#1d2a52', '#3a4876');
    KT.lightRig(scene, { hemi: [0x8fa6de, 0x2a3350, 1.1], sun: [0xbcd0ff, 0.7, V(-30, 45, 20)], at: V(0, 0, 0), fog: [0x56648e, 20, 95], box: 26 });
    snowStreet({ ruts: true, zh: -14, seed: 9 }); KT.streetLamp(scene, -6.5, 3.4, { side: 1 }); KT.streetLamp(scene, 9, 3.4, { side: -1 });
    const rb = place(KT.robot({ snow: true }), -4, 0, 0.8, 0); KT.TICK.push(t => { rb.position.x = -4 + t * 1.6; });
    KT.headBeam(rb, V(1.7, 1.15, 0.5), V(14, 0, 0.8), { k: 50, cone: false });
    KT.snowfall(scene, camera, { far: 4200, spread: 30, near: 120, wind: 2.5, fall: 2.0 });
    if (o.shake) KT.TICK.push(t => { camera.position.x += Math.sin(t * 23) * 0.03; camera.position.y += Math.sin(t * 31) * 0.02; });
    return { cap: ['', 'BLIZZARD', ''] };
  },
  bedside(o = {}) {   // 4 a.m.: his dark bedroom, the phone lights up and buzzes on the nightstand
    K.night = true; tint = 0xc4d0f0;
    cam(V(0.35, 1.75, 4.2), V(0.45, 0.9, -0.1), 56); scene.background = new THREE.Color(0x05070e);
    KT.lightRig(scene, { hemi: [0x4a5a90, 0x10131e, 1.15], box: 6 }); const moon = new THREE.PointLight(0x9fb4ff, 6, 8, 1.2); moon.position.set(1.6, 2.4, -0.6); scene.add(moon);
    const fl = new THREE.Mesh(new THREE.PlaneGeometry(12, 12), toon(0x2a2430)); fl.rotation.x = -PI / 2; scene.add(fl);
    const wl = mk(new THREE.BoxGeometry(12, 5, 0.2), 0x1e2a44, { ol: 0 }); at(wl, 0, 2.5, -1.6); scene.add(wl);
    const win = new THREE.Mesh(new THREE.PlaneGeometry(1.4, 1.5), new THREE.MeshBasicMaterial({ toneMapped: false, map: canvasTex('bwin', 200, 220, (g, w, h) => { g.fillStyle = '#1a2a55'; g.fillRect(0, 0, w, h);
      g.fillStyle = '#c8d4f0'; for (let i = 0; i < 160; i++) g.fillRect((i * 53) % w, (i * 97) % h, 3, 3); g.strokeStyle = '#3a3040'; g.lineWidth = 14; g.strokeRect(0, 0, w, h); g.beginPath(); g.moveTo(w / 2, 0); g.lineTo(w / 2, h); g.stroke(); }) }));
    at(win, 1.6, 2.4, -1.48); scene.add(win);
    scene.add(at(mk(rbox(2.4, 0.5, 2.0, 0.1), 0x3a3550), 1.4, 0.3, 0.2)); scene.add(at(mk(rbox(2.3, 0.22, 1.9, 0.1), 0x5d6fa8), 1.4, 0.64, 0.25));
    scene.add(at(mk(rbox(0.8, 0.25, 0.5, 0.1), 0xe8e4dc), 0.6, 0.85, -0.5)); scene.add(at(mk(rbox(2.4, 1.2, 0.14, 0.05), 0x3a2a24), 1.4, 0.9, -0.82));
    scene.add(at(mk(rbox(0.7, 0.62, 0.55, 0.04), 0x4a3428), -0.6, 0.31, -0.2));
    const clk = sign('4:00', 0.34, 0.16, '#0a0a0a', '#ff3a2a', 800); at(clk, -0.78, 0.72, -0.25); clk.rotation.y = 0.25; scene.add(clk);
    const ph = new THREE.Group(); at(ph, -0.42, 0.64, -0.12); scene.add(ph);
    const body = mk(rbox(0.16, 0.02, 0.3, 0.01), 0x111111, { ol: 0.004 }); ph.add(body);
    const scr = new THREE.Mesh(new THREE.PlaneGeometry(0.14, 0.27), new THREE.MeshBasicMaterial({ toneMapped: false, map: canvasTex('call', 140, 270, (g, w, h) => { const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, '#2a8cff'); gr.addColorStop(1, '#0a3a8a'); g.fillStyle = gr; g.fillRect(0, 0, w, h);
      g.fillStyle = '#fff'; g.textAlign = 'center'; g.font = '900 24px Inter, sans-serif'; g.fillText('MAYOR', w / 2, 70); g.font = '700 14px Inter, sans-serif'; g.fillText('calling...', w / 2, 96);
      g.fillStyle = '#2ecc71'; g.beginPath(); g.arc(w / 2, 220, 22, 0, 7); g.fill(); }) }));
    scr.rotation.x = -PI / 2; scr.position.y = 0.012; ph.add(scr);
    const gl = new THREE.PointLight(0x6aa8ff, 5, 4, 1.3); gl.position.set(-0.42, 0.9, -0.1); scene.add(gl);
    KT.TICK.push(t => { const on = (t % 1.0) < 0.55; ph.position.x = -0.42 + (on ? Math.sin(t * 90) * 0.008 : 0); ph.rotation.y = on ? Math.sin(t * 70) * 0.05 : 0; gl.intensity = 4 + Math.sin(t * 6) * 1.2; });
    card({ ch: 'driver', x: 1.25, z: 0.3, y: 0.62, h: 1.45, pose: { lean: -3, armN: [40, 100], armF: [-8, -3], legN: [90, 4], legF: [86, 0] }, expr: o.up ? 'happy' : 'surprised', face: -1, view: 'side', blob: false, rot: 0 });
    return { cap: ['', '4 A.M.', ''] };
  },
  sold(o = {}) {   // the day after: the robot parked at the depot with a SOLD sign; the driver pays $50
    K.night = false; tint = 0xfff3e6;
    cam(V(3.2, 2.0, 14), V(0.8, 1.5, 0.3), 44); KT.sky(scene, camera, '#5d8fd6', '#a8c8ec', '#e8f0f8', { clouds: '#ffffff', sun: [-90, 60, -200, 10, 0xfff6d8] });
    KT.lightRig(scene, { hemi: [0xf4f6ff, 0x6a7a9a, 1.3], sun: [0xfff0d8, 2.2, V(-30, 30, 20)], at: V(0, 0, 0), fog: [0xdfe8f4, 40, 150], box: 20 });
    KT.ground(scene, true); KT.road(scene, 220, 9, { snowy: false, z: 7.5 }); KT.berm(scene, -30, 30, 4.6, 0.6, 31);
    const dep = mk(rbox(16, 5, 6, 0.1), 0x8a9098, { ol: 0.01 }); at(dep, -2, 2.5, -7); scene.add(dep);
    const dsign = sign('TOWN DEPOT', 4.2, 0.7, '#1f4fa8', '#ffffff'); at(dsign, -2, 4.4, -3.98); scene.add(dsign);
    for (const x of [-7, 3]) scene.add(at(mk(rbox(3.4, 3.6, 0.1, 0.02), 0x5a6068, { ol: 0.006 }), x, 1.8, -3.95));
    KT.snowCap(scene, -2, 5.0, -7, 8, 0.4, 3.0, 41); KT.backdrop(scene, { z: -40 }); for (let i = 0; i < 5; i++) KT.pine(scene, -20 + i * 10, -14, 1.4, true, i + 60);
    place(KT.robot({ snow: false }), -0.6, 0, -0.3, 0.25);
    const sd = sign(o.signText || 'SOLD', 1.4, 0.6, '#d62a2a', '#ffffff'); at(sd, -0.3, 2.45, 0.85); sd.rotation.y = 0.25; scene.add(sd);
    if (o.tag !== false) { const tg = sign(o.tagText || '$50', o.tagText ? 1.3 : 0.7, 0.4, '#ffd21f', '#1a1a1a'); at(tg, 0.75, 2.45, 0.62); tg.rotation.y = 0.25; scene.add(tg); }
    card({ ch: 'mayor', x: 2.9, z: 1.8, h: 1.9, pose: o.pay ? { lean: 0, armN: [62, 80], armF: [-10, -4], legN: [6, 1], legF: [-6, -1] } : 'stand', expr: 'sad', face: -1, view: 'side' });
    if (o.pay) { card({ ch: 'driver', x: 1.55, z: 1.8, h: 1.8, pose: { lean: 2, armN: [66, 84], armF: [-10, -4], legN: [6, 1], legF: [-6, -1] }, expr: 'happy', face: 1, view: 'side' });
      const note = sign(o.note || '$50', 0.36, 0.18, '#7fbf6a', '#1d4a1a', 800); at(note, 2.22, 1.62, 1.95); scene.add(note); KT.TICK.push(t => { note.position.y = 1.62 + Math.sin(t * 3) * 0.02; }); }
    return { cap: ['THE TOWN', 'SOLD', 'THE ROBOT'] };
  }

};

// ---------- captions (reference style: heavy white words, black outline, one keyword in yellow) ----------
function caption(c, tag, cy = 0.7) {
  const o = document.getElementById('cap'); o.width = W; o.height = H; const g = o.getContext('2d'); g.clearRect(0, 0, W, H);
  if (!c) c = ['', '', '']; const [a, k, b] = c;
  const fs = Math.round(W * 0.078); g.font = `900 ${fs}px "Inter Display", Inter, sans-serif`; g.textBaseline = 'middle'; g.lineJoin = 'round';
  const lines = [[[a, '#ffffff']], [[k, '#ffd21f'], [b, '#ffffff']].filter(w => w[0])];
  lines.forEach((ln, i) => { const sp = g.measureText(' ').width, tot = ln.reduce((s, w) => s + g.measureText(w[0]).width, 0) + sp * (ln.length - 1); let x = (W - tot) / 2; const y = H * cy + i * fs * 1.12;
    for (const [t, col] of ln) { g.lineWidth = fs * 0.22; g.strokeStyle = '#111'; g.strokeText(t, x, y); g.fillStyle = col; g.fillText(t, x, y); x += g.measureText(t).width + sp; } });
  if (tag) { const f2 = Math.round(W * 0.03); g.font = `700 ${f2}px Inter, sans-serif`; g.fillStyle = 'rgba(0,0,0,0.45)'; const tw = g.measureText(tag).width; g.fillRect(W * 0.04, H * 0.035, tw + f2, f2 * 1.7); g.fillStyle = '#fff'; g.fillText(tag, W * 0.04 + f2 / 2, H * 0.035 + f2 * 0.85); }
}
window.renderScene = (name) => {
  while (scene.children.length) scene.remove(scene.children[0]); scene.background = null; scene.fog = null;
  const r = SCENES[name](); composer.render(); caption(r.cap, r.tag); return true;
};
window.SCENE_NAMES = Object.keys(SCENES).filter(n => !['october', 'blizzard', 'bedside', 'sold'].includes(n));
// ---------- animated shots (render.mjs): build once per shot, then one call per frame ----------
let SHOT = null;
window.shot = async (name, o = {}) => {   // async: a scene may load library models/HDRIs (pro.js); old sync scenes work as before
  while (scene.children.length) scene.remove(scene.children[0]); scene.background = null; scene.fog = null; scene.environment = null; KT.TICK.length = 0;
  if (!SCENES[name]) throw new Error('unknown scene: ' + name);
  await P.catalog(); await SCENES[name](o); await P.settle(); if (o.cam) cam(V(...o.cam[0]), V(...o.cam[1]), o.cam[2] ?? CAM.f);
  SHOT = { o, c0: { p: CAM.p.clone(), l: CAM.l.clone(), f: CAM.f } }; return true;
};
window.frame = (t, dur, cap, tag) => {
  const { o, c0 } = SHOT, u = Math.min(1, t / Math.max(dur, 0.01)), e = u * u * (3 - 2 * u), mv = o.move || { push: 0.08 };
  const p = c0.p.clone(), l = c0.l.clone(), d = l.clone().sub(p), side = V().crossVectors(d, V(0, 1, 0)).normalize();
  if (mv.push) p.addScaledVector(d, mv.push * e);
  if (mv.pan) { p.addScaledVector(side, mv.pan * e); l.addScaledVector(side, mv.pan * e); }
  if (mv.rise) { p.y += mv.rise * e; }
  if (mv.orbit) { const r = p.clone().sub(l), a = mv.orbit * e; p.set(l.x + r.x * Math.cos(a) - r.z * Math.sin(a), p.y, l.z + r.x * Math.sin(a) + r.z * Math.cos(a)); }
  if (mv.track) { p.x += mv.track * t; l.x += mv.track * t; }
  camera.position.copy(p); camera.lookAt(l); camera.fov = c0.f * (1 - (mv.zoom || 0) * e); camera.updateProjectionMatrix();
  for (const f of KT.TICK) f(t);
  composer.render(); caption(cap, tag, o.capY); return true;
};
// ---------- per-episode sets (studio productions, 2026-12-15): <episode dir>/sets.js exports scenes(ctx) -> {name(o = {}) {...}}
// using the same interface as SCENES above; reusable set pieces belong in pro.js. ?ep=<episode dir relative to the repo>
const EP = new URLSearchParams(location.search).get('ep');
if (EP) { const m = await import('/' + EP.replace(/^\/+/, '') + '/sets.js');
  Object.assign(SCENES, m.scenes({ THREE, V, PI, mk, toon, texMat, canvasTex, S, scene, camera, composer, renderer: S.renderer, KT, P, card, cam, place, sign, snowStreet, setTint: c => { tint = c; } })); }
window.ready = true;
