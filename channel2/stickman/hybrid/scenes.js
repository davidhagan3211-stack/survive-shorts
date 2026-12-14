// Hybrid look test (owner, 2026-12-14): flat 2D stickmen (simple/stickfig.js, drawn to a canvas and shown as
// camera-facing cards) inside toon-shaded 3D environments built with the Three.js lab engine (lab/threejs/engine/core.js).
// Six stills = storyboard frames of the proposed episode "The Snowplough Driver". No animation code here yet.
import { THREE, V, PI, rng, mk, toon, texMat, canvasTex, createStage, at, grp } from '/lab/threejs/engine/core.js';

const W = +new URLSearchParams(location.search).get('w') || 1080, H = +new URLSearchParams(location.search).get('h') || 1920;
const S = createStage(W, H); const { scene, camera, renderer, composer } = S;
const box = (w, h, d) => new THREE.BoxGeometry(w, h, d), cyl = (a, b, h, n = 20) => new THREE.CylinderGeometry(a, b, h, n);
let night = false, tint = 0xffffff;

// ---------- characters: 2D cards ----------
const OUT = {   // role outfits on the approved simple cast (stickfig.js CHARS + outfit fields)
  ray:   { name: 'RAY', h: 1.0, hr: 1.05, shirt: '#e8742c', body: 'bean', vest: '#d7f04a', under: '#e8742c', hat: 'cap', hatCol: '#e8742c', hatBadge: '#ffffff', mous: true, hair: 'none' },
  mayor: { name: 'MAYOR', h: 1.08, hr: 1.0, shirt: '#2c3e70', body: 'bean', tie: null, badge: '#e0b43a', hair: 'tuft', glasses: true },
  kid:   { name: 'KID', h: 0.82, hr: 1.08, shirt: '#3c9a6a', body: 'bean', hat: 'cap', hatCol: '#d94040', hair: 'none' },
  lady:  { name: 'LADY', h: 0.94, hr: 1.02, shirt: '#b5528c', body: 'bean', hair: 'pony', tieCol: '#e0b43a' },
};
function card(o) {   // {ch, x, z, h (metres), pose, expr, face, view, rot (y, optional), crop (0..1 show the top part)}
  const cw = 640, chh = 1024, c = document.createElement('canvas'); c.width = cw; c.height = chh; const g = c.getContext('2d');
  window.StickFig.fig(g, { x: cw / 2, y: 980, H: 860, ch: OUT[o.ch] || o.ch, pose: o.pose || 'stand', expr: o.expr || 'neutral', face: o.face || 1, view: o.view || 'side', shadow: false });
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  const hh = (o.h || 1.75) * chh / 860, ww = hh * cw / chh;
  const m = new THREE.Mesh(new THREE.PlaneGeometry(ww, hh), new THREE.MeshBasicMaterial({ map: t, transparent: true, alphaTest: 0.35, color: o.tint ?? tint, fog: false, toneMapped: false, side: THREE.DoubleSide }));
  const y0 = o.y || 0; m.position.set(o.x, y0 + hh / 2 - hh * 44 / chh, o.z);
  m.rotation.y = o.rot ?? Math.atan2(camera.position.x - o.x, camera.position.z - o.z); m.renderOrder = 2; scene.add(m);
  if (o.blob !== false) { const b = new THREE.Mesh(new THREE.CircleGeometry(0.36, 24), new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: 0.22, depthWrite: false }));
    b.rotation.x = -PI / 2; b.scale.set(1, 0.5, 1); b.position.set(o.x, y0 + 0.012, o.z); scene.add(b); }
  return m;
}

// ---------- props ----------
const glass = () => toon(night ? 0x26344f : 0x8fc3e0, { emissive: night ? 0x0d1424 : 0x000000 });
function wheels(g, xs, z, r = 0.42, w = 0.32) { for (const x of xs) for (const s of [-1, 1]) { const wh = mk(cyl(r, r, w, 18), 0x1d1d22, { ol: 0.015 }); wh.rotation.x = PI / 2; at(wh, x, r, s * z); g.add(wh);
  const hub = mk(cyl(r * 0.45, r * 0.45, w + 0.02, 12), 0xb8bcc4, { ol: 0 }); hub.rotation.x = PI / 2; at(hub, x, r, s * z); g.add(hub); } }
function lightsOn(g, x, y, z, col, n = 2, s = 0.13) { for (const k of (n === 2 ? [-1, 1] : [0])) { const l = new THREE.Mesh(new THREE.SphereGeometry(s, 12, 8), new THREE.MeshBasicMaterial({ color: col, toneMapped: false })); at(l, x, y, k * z); g.add(l); } }
function car(col, snow = 0) {   // compact hatchback, +x = front
  const g = new THREE.Group();
  g.add(at(mk(box(3.6, 0.75, 1.7), col), 0, 0.75, 0)); g.add(at(mk(box(2.0, 0.62, 1.5), col), -0.25, 1.43, 0));
  for (const s of [-1, 1]) g.add(at(mk(box(1.7, 0.42, 0.02), glass(), { ol: 0 }), -0.25, 1.45, s * 0.76));
  g.add(at(mk(box(0.02, 0.42, 1.3), glass(), { ol: 0 }), 0.76, 1.45, 0));
  wheels(g, [-1.15, 1.15], 0.78, 0.36, 0.26); lightsOn(g, 1.8, 0.85, 0.6, 0xfff3c4); lightsOn(g, -1.8, 0.85, 0.62, 0xff3020, 2, 0.1);
  if (snow) { g.add(at(mk(new THREE.SphereGeometry(1, 16, 10), 0xf4f8ff, { ol: 0.02 }), -0.25, 1.72, 0)).children.at(-1).scale.set(1.15, 0.35 * snow, 0.85);
    const s2 = mk(new THREE.SphereGeometry(1, 16, 10), 0xf4f8ff, { ol: 0.02 }); s2.scale.set(2.3, 0.6 * snow, 1.25); at(s2, 0, 0.55, 0); g.add(s2); }
  return g;
}
function plough(on = true) {   // municipal snowplough: orange cab + dump body, yellow V-blade, amber beacon. +x = front
  const g = new THREE.Group(), O = 0xe8742c, Y = 0xf2c230;
  g.add(at(mk(box(2.4, 1.1, 2.4), O), 2.0, 1.45, 0));                       // hood
  g.add(at(mk(box(1.8, 0.8, 2.5), O), 0.2, 1.7, 0));                         // cab: lower half, pillars, roof (hollow)
  g.add(at(mk(box(1.9, 0.16, 2.6), O), 0.2, 3.0, 0));
  for (const [x, z] of [[1.05, 1.2], [1.05, -1.2], [-0.65, 1.2], [-0.65, -1.2]]) g.add(at(mk(box(0.12, 0.9, 0.12), O, { ol: 0.01 }), x, 2.5, z));
  g.add(at(mk(box(0.12, 0.9, 2.5), O, { ol: 0 }), -0.65, 2.5, 0));
  const gl = new THREE.MeshBasicMaterial({ color: 0x9fc4e8, transparent: true, opacity: 0.18, depthWrite: false });
  for (const s of [-1, 1]) g.add(at(new THREE.Mesh(box(1.6, 0.8, 0.02), gl), 0.2, 2.5, s * 1.22)); g.add(at(new THREE.Mesh(box(0.02, 0.8, 2.3), gl), 1.08, 2.5, 0));
  g.add(at(mk(box(4.2, 1.9, 2.6), 0x9aa2ad), -3.1, 2.3, 0));                // dump body
  g.add(at(mk(box(4.2, 0.18, 2.7), O), -3.1, 3.3, 0));
  g.add(at(mk(box(8.4, 0.35, 2.2), 0x2a2a30), -1.0, 0.95, 0));              // chassis
  wheels(g, [2.4, -2.3, -3.9], 1.1, 0.62, 0.5);
  const bl = mk(box(0.25, 1.25, 4.4), Y, { ol: 0.03 }); bl.rotation.y = 0.28; at(bl, 4.05, 0.85, 0); g.add(bl);   // blade
  for (const k of [-1, 1]) { const st = mk(box(0.25, 0.04, 4.4), 0x1a1a1a, { ol: 0 }); st.rotation.y = 0.28; at(st, 4.17, 0.85 + k * 0.38, 0); g.add(st); }
  lightsOn(g, 3.23, 1.7, 0.85, 0xfff4cf, 2, 0.17);
  const bea = new THREE.Mesh(cyl(0.16, 0.2, 0.26, 12), new THREE.MeshBasicMaterial({ color: on ? 0xffa21a : 0x8a5a20, toneMapped: false })); at(bea, 0.2, 3.13, 0.6); g.add(bea);
  g.add(at(bea.clone(), 0.2, 3.13, -0.6)); g.beacon = bea; return g;
}
function house(wall, roof, snow = 0, lit = false, seed = 1) {   // 8 x 7 m two-storey house, front = +z
  const g = new THREE.Group(), r = rng(seed);
  g.add(at(mk(box(8, 5.4, 7), wall), 0, 2.7, 0));
  const rf = new THREE.Shape([new THREE.Vector2(-4.6, 0), new THREE.Vector2(4.6, 0), new THREE.Vector2(0, 2.9)]);
  const rg = new THREE.ExtrudeGeometry(rf, { depth: 7.8, bevelEnabled: false }); rg.translate(0, 0, -3.9);
  g.add(at(mk(rg, snow ? 0xf2f6fd : roof, { ol: 0.04 }), 0, 5.4, 0));
  const win = (x, y) => { const f = mk(box(1.3, 1.3, 0.1), 0xf4efe4, { ol: 0.02 }); at(f, x, y, 3.52); g.add(f);
    const p = new THREE.Mesh(new THREE.PlaneGeometry(1.06, 1.06), lit ? new THREE.MeshBasicMaterial({ color: r() < 0.8 ? 0xffc768 : 0x30384c, toneMapped: false }) : toon(0x87b8d6)); at(p, x, y, 3.58); g.add(p);
    const m = mk(box(0.07, 1.06, 0.04), 0xf4efe4, { ol: 0 }); at(m, x, y, 3.6); g.add(m); };
  win(-2.3, 1.9); win(2.3, 1.9); win(-2.3, 4.0); win(2.3, 4.0); win(0, 4.0);
  g.add(at(mk(box(1.2, 2.2, 0.12), 0x6b3f2a, { ol: 0.02 }), 0, 1.1, 3.52));
  g.add(at(mk(box(0.6, 1.4, 0.6), 0x8a4e3a), 2.6, 7.2, -1.5));            // chimney
  return g;
}
function tree(x, z, s = 1, col = 0x4f8f3a, snow = 0) {
  const g = new THREE.Group(); g.add(at(mk(cyl(0.18 * s, 0.25 * s, 2.2 * s, 8), 0x6e4a2e), 0, 1.1 * s, 0));
  const r = rng(Math.round(x * 13 + z * 7));
  for (let i = 0; i < 4; i++) { const b = mk(new THREE.IcosahedronGeometry((1.1 + r() * 0.5) * s, 1), snow && i > 1 ? 0xeef3fb : col, { ol: 0.035 });
    at(b, (r() - 0.5) * 1.4 * s, (2.6 + i * 0.45 + r() * 0.3) * s, (r() - 0.5) * 1.4 * s); g.add(b); }
  return at(g, x, 0, z);
}
function pine(x, z, s = 1, snow = 0) {
  const g = new THREE.Group(); g.add(at(mk(cyl(0.15 * s, 0.2 * s, 1.2 * s, 8), 0x5b3c24), 0, 0.6 * s, 0));
  for (let i = 0; i < 3; i++) { g.add(at(mk(new THREE.ConeGeometry((1.6 - i * 0.4) * s, 1.8 * s, 9), 0x2f6b48, { ol: 0.03 }), 0, (1.6 + i * 1.0) * s, 0));
    if (snow) g.add(at(mk(new THREE.ConeGeometry((1.15 - i * 0.32) * s, 0.7 * s, 9), 0xf2f6fd, { ol: 0 }), 0, (2.15 + i * 1.0) * s, 0)); }
  return at(g, x, 0, z);
}
function lamp(x, z, h = 6, glow = night) {
  const g = new THREE.Group(); g.add(at(mk(cyl(0.08, 0.12, h, 8), 0x3a3f48), 0, h / 2, 0)); g.add(at(mk(box(1.2, 0.1, 0.1), 0x3a3f48), 0.55, h, 0));
  const b = new THREE.Mesh(new THREE.SphereGeometry(0.22, 12, 8), new THREE.MeshBasicMaterial({ color: glow ? 0xffd58a : 0xdddddd, toneMapped: false })); at(b, 1.1, h - 0.15, 0); g.add(b);
  if (glow) { const p = new THREE.PointLight(0xffc070, 30, 16, 1.6); at(p, 1.1, h - 0.6, 0); g.add(p);
    const cone = new THREE.Mesh(new THREE.ConeGeometry(2.2, h - 0.3, 24, 1, true), new THREE.MeshBasicMaterial({ color: 0xffd08a, transparent: true, opacity: 0.08, depthWrite: false, side: THREE.DoubleSide }));
    at(cone, 1.1, (h - 0.3) / 2, 0); g.add(cone); }
  return at(g, x, 0, z);
}
function roadTex(snowy) {
  return canvasTex('road' + snowy, 256, 1024, (g, w, h, r) => { g.fillStyle = snowy ? '#cfd6e2' : '#4a4d55'; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 2500; i++) { g.fillStyle = snowy ? (r() < 0.5 ? '#e9eef7' : '#b9c2d2') : (r() < 0.5 ? '#55585f' : '#3f4249'); g.fillRect(r() * w, r() * h, 3, 3); }
    if (snowy) { g.fillStyle = 'rgba(120,130,150,0.35)'; for (const x of [0.3, 0.7]) g.fillRect(w * x - 10, 0, 20, h); }
    else { g.fillStyle = '#f2c230'; g.fillRect(w / 2 - 9, 0, 6, h); g.fillRect(w / 2 + 3, 0, 6, h); g.fillStyle = '#eeeeee'; g.fillRect(6, 0, 6, h); g.fillRect(w - 12, 0, 6, h); } }, [1, 8]);
}
function road(len, wid, snowy, x = 0, z = 0, ry = 0) { const m = new THREE.Mesh(new THREE.PlaneGeometry(wid, len), texMat(roadTex(snowy)));
  m.rotation.x = -PI / 2; m.rotation.z = ry; m.position.set(x, 0.02, z); m.receiveShadow = true; scene.add(m); return m; }
function ground(col, size = 600) { const m = new THREE.Mesh(new THREE.PlaneGeometry(size, size), toon(col, { soft: true })); m.rotation.x = -PI / 2; m.receiveShadow = true; scene.add(m); return m; }
function snowfall(n, spread, top, size = 0.09, seed = 3) {
  const r = rng(seed), p = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) { p[i * 3] = (r() - 0.5) * spread + camera.position.x; p[i * 3 + 1] = r() * top; p[i * 3 + 2] = camera.position.z - r() * spread; }
  const tex = canvasTex('flake', 64, 64, (g) => { const gr = g.createRadialGradient(32, 32, 0, 32, 32, 30); gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.5, 'rgba(255,255,255,0.8)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, 64, 64); });
  const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(p, 3));
  scene.add(new THREE.Points(geo, new THREE.PointsMaterial({ size, map: tex, transparent: true, depthWrite: false, color: 0xffffff })));
}
function sky(top, mid, bot, o = {}) {
  const t = canvasTex('sky' + top + mid + bot + JSON.stringify(o), 512, 1024, (g, w, h, r) => {
    const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, top); gr.addColorStop(0.42, mid); gr.addColorStop(0.5, bot); gr.addColorStop(1, bot); g.fillStyle = gr; g.fillRect(0, 0, w, h);
    if (o.stars) for (let i = 0; i < 220; i++) { g.fillStyle = `rgba(255,255,255,${0.3 + r() * 0.7})`; g.fillRect(r() * w, r() * h * 0.42, 1.5, 1.5); }
    if (o.clouds) for (let i = 0; i < 14; i++) { const x = r() * w, y = h * (0.12 + r() * 0.3), s = 20 + r() * 30; g.fillStyle = o.clouds; g.globalAlpha = 0.85;
      for (let k = 0; k < 5; k++) { g.beginPath(); g.ellipse(x + (k - 2) * s * 0.8, y + Math.abs(k - 2) * s * 0.18, s, s * 0.6, 0, 0, 7); g.fill(); } g.globalAlpha = 1; }
    if (o.sun) { const [sx, sy, sc] = o.sun; const gg = g.createRadialGradient(sx * w, sy * h, 0, sx * w, sy * h, 140); gg.addColorStop(0, sc); gg.addColorStop(0.2, sc); gg.addColorStop(1, 'rgba(255,200,120,0)'); g.fillStyle = gg; g.fillRect(0, 0, w, h); }
  });
  t.repeat.set(1, 1); const m = new THREE.Mesh(new THREE.SphereGeometry(900, 32, 16), new THREE.MeshBasicMaterial({ map: t, side: THREE.BackSide, fog: false, toneMapped: false }));
  at(m, camera.position.x, 0, camera.position.z); scene.add(m);
}
function lights(o) {   // {hemi:[sky, ground, k], sun:[col, k, dir], fog:[col, near, far], shadow}
  const h = new THREE.HemisphereLight(o.hemi[0], o.hemi[1], o.hemi[2]); scene.add(h);
  if (o.sun) { const s = new THREE.DirectionalLight(o.sun[0], o.sun[1]); s.position.copy(o.sun[2]); s.target.position.copy(o.at || V()); s.castShadow = true;
    s.shadow.mapSize.set(2048, 2048); Object.assign(s.shadow.camera, { left: -40, right: 40, top: 40, bottom: -40, near: 1, far: 300 }); s.shadow.bias = -0.0005; s.shadow.normalBias = 0.03; scene.add(s, s.target); }
  scene.fog = o.fog ? new THREE.Fog(o.fog[0], o.fog[1], o.fog[2]) : null;
}
function cam(p, look, fov = 50) { camera.fov = fov; camera.position.copy(p); camera.lookAt(look); camera.updateProjectionMatrix(); }
function snowGround() { ground(0xe9eef7); }
function spot(x, y, z, tx, ty, tz, col = 0xfff1cf, k = 80, beamOn = true) { const s = new THREE.SpotLight(col, k, 45, 0.45, 0.6, 1.2); s.position.set(x, y, z); s.target.position.set(tx, ty, tz); scene.add(s, s.target);
  const beam = new THREE.Mesh(new THREE.ConeGeometry(3.2, 18, 24, 1, true), new THREE.MeshBasicMaterial({ color: col, transparent: true, opacity: 0.03, depthWrite: false, side: THREE.DoubleSide }));
  if (!beamOn) return; const d = V(tx - x, ty - y, tz - z).normalize(); beam.position.set(x, y, z).addScaledVector(d, 9); beam.quaternion.setFromUnitVectors(V(0, -1, 0), d.clone().negate()); scene.add(beam); }

// ---------- the six storyboard stills ----------
const SCENES = {
  // 1 HOOK (0-3 s): the morning after: a whole street buried, the mayor waist-deep. Night-blue dawn, falling snow.
  buried() {
    night = true; tint = 0xc9d4f0;
    cam(V(1.0, 0.55, 10.4), V(0.3, 2.2, 0), 54); sky('#0d1630', '#2f3f6e', '#56668f', { stars: false, clouds: '#3a4a74' });
    lights({ hemi: [0x8ea6dd, 0x2a3350, 1.4], sun: [0xbcd0ff, 1.1, V(-20, 40, 25)], fog: [0x4a5a84, 18, 95] }); snowGround();
    road(200, 9, true, 0, -4, PI / 2);
    for (let i = 0; i < 5; i++) { const h = house([0xe0a35e, 0x5f9bd8, 0xd9705f, 0x86bd5c, 0xe3c35a][i], 0x6b4b3a, 1, true, i + 2); at(h, -22 + i * 12, 0, -16); h.rotation.y = 0; scene.add(h); }
    for (const [x, c] of [[-6, 0xc0392b], [2, 0x2f6fb3], [9, 0xe0b43a]]) { const cr = car(c, 2.2); at(cr, x, -0.35, -2.2); scene.add(cr); }
    for (let i = 0; i < 9; i++) { const d = mk(new THREE.SphereGeometry(1, 14, 8), 0xf0f4fc, { ol: 0 }); d.scale.set(3 + (i % 3), 0.9, 2); at(d, -14 + i * 4, 0, 2 + (i % 2) * 1.5); scene.add(d); }
    for (const x of [-12, 6]) scene.add(lamp(x, 1.5, 6));
    scene.add(pine(-16, -8, 1.3, 1), pine(14, -9, 1.5, 1), pine(19, -4, 1.1, 1));
    card({ ch: 'mayor', x: 0.4, z: 6.2, h: 1.85, y: -0.55, pose: { lean: 0, armN: [150, 170], armF: [-150, -170], legN: [6, 1], legF: [-6, -1] }, expr: 'scared', view: 'front' });
    const sd = mk(new THREE.SphereGeometry(1, 16, 10), 0xf0f4fc, { ol: 0 }); sd.scale.set(1.8, 0.75, 1.2); at(sd, 0.4, 0, 6.3); scene.add(sd);
    snowfall(2600, 40, 14, 0.11);
    return { cap: ['THE DAY AFTER', 'THEY FIRED', 'HIM'] };
  },
  // 2 SET-UP (3-8 s): city hall. The mayor points at the budget chart; Ray (snowplough driver, 22 years) holds his cap.
  office() {
    night = false; tint = 0xfff3e6;
    cam(V(0.1, 1.6, 4.4), V(0.05, 1.75, -1), 58); scene.background = new THREE.Color(0x2a2a2a);
    lights({ hemi: [0xfff2dc, 0x6a4a30, 1.5], sun: [0xffe2b0, 1.4, V(6, 9, 8)], at: V(0, 0, 0) });
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(14, 14), texMat(canvasTex('fl', 256, 256, (g, w, h, r) => { for (let i = 0; i < 8; i++) { g.fillStyle = ['#a8693a', '#b5743f', '#9c6235'][i % 3]; g.fillRect(0, i * 32, w, 30); g.fillStyle = '#5a3a20'; g.fillRect(0, i * 32 + 30, w, 2); } }, [4, 4])));
    floor.rotation.x = -PI / 2; floor.receiveShadow = true; scene.add(floor);
    const wall = (x, z, ry, col) => { const m = mk(box(14, 6, 0.2), col, { ol: 0 }); at(m, x, 3, z); m.rotation.y = ry; scene.add(m); };
    wall(0, -2.5, 0, 0x5d8a62); wall(-4.2, 0, PI / 2, 0x527c57); wall(4.6, 0, PI / 2, 0x527c57);
    const chart = new THREE.Mesh(new THREE.PlaneGeometry(2.6, 1.8), new THREE.MeshBasicMaterial({ map: canvasTex('chart', 520, 360, (g, w, h) => { g.fillStyle = '#fbf7ec'; g.fillRect(0, 0, w, h);
      g.strokeStyle = '#333'; g.lineWidth = 6; g.strokeRect(3, 3, w - 6, h - 6); g.fillStyle = '#222'; g.font = 'bold 34px Inter, sans-serif'; g.textAlign = 'center'; g.fillText('SNOW BUDGET', w / 2, 52);
      const v = [0.75, 0.7, 0.74, 0.68, 0.12]; v.forEach((k, i) => { g.fillStyle = i === 4 ? '#d94040' : '#4a9a55'; g.fillRect(50 + i * 92, h - 30 - k * 250, 64, k * 250); });
      g.fillStyle = '#d94040'; g.font = 'bold 30px Inter, sans-serif'; g.fillText('-$40,000', 416, h - 70); }) , toneMapped: false }));
    at(chart, -0.9, 2.75, -2.38); scene.add(chart);
    const win = new THREE.Mesh(new THREE.PlaneGeometry(1.8, 2.0), new THREE.MeshBasicMaterial({ map: canvasTex('win', 256, 300, (g, w, h) => { const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, '#7fb6e6'); gr.addColorStop(1, '#d9ecf7'); g.fillStyle = gr; g.fillRect(0, 0, w, h);
      g.fillStyle = '#9fb7c9'; for (let i = 0; i < 6; i++) g.fillRect(i * 46, h * 0.55 - (i % 3) * 30, 40, h); g.strokeStyle = '#f4efe4'; g.lineWidth = 16; g.strokeRect(0, 0, w, h); g.beginPath(); g.moveTo(w / 2, 0); g.lineTo(w / 2, h); g.moveTo(0, h / 2); g.lineTo(w, h / 2); g.stroke(); }), toneMapped: false }));
    at(win, 2.3, 2.7, -2.38); scene.add(win);
    scene.add(at(mk(box(2.6, 0.12, 1.2), 0x8a5230), 0.9, 0.95, -0.6)); scene.add(at(mk(box(2.4, 0.85, 0.08), 0x7a4628), 0.9, 0.48, -0.05));
    scene.add(at(mk(box(0.5, 0.06, 0.38), 0xf6f1e4), 0.5, 1.03, -0.55)); scene.add(at(mk(box(0.6, 0.16, 0.12), 0xd9c27a), 1.6, 1.09, -0.2));
    const nm = new THREE.Mesh(new THREE.PlaneGeometry(0.58, 0.14), new THREE.MeshBasicMaterial({ map: canvasTex('nm', 256, 64, (g, w, h) => { g.fillStyle = '#d9c27a'; g.fillRect(0, 0, w, h); g.fillStyle = '#3a2a10'; g.font = 'bold 34px Inter, sans-serif'; g.textAlign = 'center'; g.fillText('MAYOR', w / 2, 46); }), toneMapped: false }));
    at(nm, 1.6, 1.09, -0.135); scene.add(nm);
    card({ ch: 'mayor', x: 1.0, z: -1.15, h: 1.9, pose: { lean: 0, armN: [80, 160], armF: [-10, -4], legN: [6, 1], legF: [-6, -1] }, expr: 'neutral', face: -1, view: 'side', blob: false });
    card({ ch: 'ray', x: -0.75, z: 0.55, h: 1.8, pose: { lean: 4, armN: [20, 70], armF: [16, 64], legN: [5, 1], legF: [-5, -1] }, expr: 'sad', face: 1, view: 'side' });
    return { cap: ['REPLACED BY A', 'ROBOT', ''] };
  },
  // 3 THE STORM ARRIVES (14-18 s): overhead of the town at dusk, the new robot plough stuck sideways at the crossroads.
  overhead() {
    night = true; tint = 0xd5dcf5;
    cam(V(-26, 46, 30), V(0, 0, 0), 42); sky('#1b2546', '#4b4f7e', '#8f7fa0');
    lights({ hemi: [0xc0c8f0, 0x4a4a6a, 1.5], sun: [0xffc090, 1.6, V(-40, 30, -10)], fog: [0x5a5a86, 50, 160] }); snowGround();
    road(160, 9, true, 0, 0, 0); road(160, 9, true, 0, 0, PI / 2);
    let k = 0; for (const [x, z] of [[-14, -14], [14, -14], [-14, 14], [14, 14], [-30, -14], [30, 14], [-30, 14], [30, -14], [-14, -32], [14, 32]]) { const h = house([0xe0a35e, 0x5f9bd8, 0xd9705f, 0x86bd5c][k % 4], 0, 1, true, k + 5); h.scale.setScalar(0.9); at(h, x, 0, z); h.rotation.y = (k++ % 2) * PI / 2; scene.add(h); }
    for (let i = 0; i < 14; i++) scene.add(pine(-40 + (i * 37) % 80, -40 + (i * 23) % 80 + (i % 2) * 6, 1.2, 1));
    const bot = new THREE.Group(); bot.add(at(mk(box(4.2, 1.4, 2.2), 0x9aa2ad), 0, 1.0, 0)); bot.add(at(mk(box(0.2, 1.0, 3.2), 0x3c6fd6), 2.2, 0.6, 0));
    const scr = new THREE.Mesh(new THREE.PlaneGeometry(1.4, 0.6), new THREE.MeshBasicMaterial({ color: 0xff3030, toneMapped: false })); scr.rotation.x = -PI / 2; at(scr, 0, 1.72, 0); bot.add(scr);
    wheels(bot, [-1.3, 1.3], 1.15, 0.4, 0.3); bot.scale.setScalar(1.5); bot.rotation.y = 0.9; at(bot, 1, 0, 1); scene.add(bot);
    for (const [x, z, c, r] of [[-7, 2, 0xc0392b, 0.3], [6, -3, 0x2f6fb3, -1.3], [2, 9, 0xe0b43a, 1.6], [-2, -9, 0x3c9a6a, 1.4]]) { const cr = car(c, 1.3); cr.rotation.y = r; at(cr, x, 0, z); scene.add(cr); }
    for (const [x, z] of [[-5, -5], [5, 5], [-5, 5]]) scene.add(lamp(x, z, 6));
    snowfall(1800, 70, 40, 0.22, 7);
    return { cap: ['THEN THE', 'BLIZZARD', 'HIT'] };
  },
  // 4 THE CALL (20-24 s): inside Ray's old plough cab, first-person: wipers, dashboard, the buried road ahead in the headlights.
  cab() {
    night = true; tint = 0xffffff;
    cam(V(-0.35, 2.4, 0.9), V(-0.2, 1.75, -6), 64); sky('#0a1024', '#1d2a50', '#33406a');
    lights({ hemi: [0x6f86c0, 0x1a2036, 0.9], fog: [0x1e2846, 30, 140] }); snowGround(); road(300, 9, true, 0, -100, 0);
    for (let i = 0; i < 6; i++) { const cr = car([0xc0392b, 0x2f6fb3, 0xe0b43a][i % 3], 2.4); cr.rotation.y = PI / 2; at(cr, (i % 2 ? 5.5 : -5.5), -0.3, -14 - i * 9); scene.add(cr); }
    for (let i = 0; i < 5; i++) scene.add(lamp(i % 2 ? 7 : -7, -12 - i * 14, 6));
    spot(-0.9, 1.4, -2.4, -0.5, 0, -18, 0xfff1cf, 30, false); spot(0.9, 1.4, -2.4, 0.5, 0, -18, 0xfff1cf, 30, false);
    const dl = new THREE.PointLight(0xffb070, 14, 5, 1.2); at(dl, -0.3, 2.7, 0.9); scene.add(dl);
    const dash = mk(box(3.4, 0.5, 1.0), 0x59606e, { ol: 0.01 }); at(dash, 0, 1.55, -0.95); scene.add(dash);
    const frame = (x, y, w, h) => scene.add(at(mk(box(w, h, 0.12), 0xe8742c, { ol: 0.01 }), x, y, -1.45));
    frame(-1.62, 2.3, 0.22, 2.0); frame(1.62, 2.3, 0.22, 2.0); frame(0, 3.3, 3.4, 0.14);
    for (const x of [-0.7, 0.55]) { const wp = mk(box(1.0, 0.03, 0.03), 0x111111, { ol: 0 }); wp.rotation.z = 0.25; at(wp, x, 1.68, -1.42); scene.add(wp); }
    for (const [x, c] of [[-0.75, 0xff9a2a], [-0.3, 0x5ad1e8]]) { const g = mk(cyl(0.13, 0.13, 0.04, 20), 0x111111, { ol: 0.005 }); g.rotation.x = PI / 2 - 0.4; at(g, x, 1.83, -0.62); scene.add(g);
      const n = new THREE.Mesh(new THREE.CircleGeometry(0.1, 20), new THREE.MeshBasicMaterial({ color: c, toneMapped: false })); n.rotation.x = -0.4; at(n, x, 1.85, -0.58); scene.add(n); }
    const wheel = mk(new THREE.TorusGeometry(0.42, 0.05, 10, 32), 0x4a4a52, { ol: 0.008 }); wheel.rotation.x = -0.95; at(wheel, -0.5, 1.75, -0.2); scene.add(wheel);
    // Ray's mitten hands on the wheel (the approved ink style)
    for (const x of [-0.88, -0.12]) { const h = new THREE.Mesh(new THREE.SphereGeometry(0.075, 14, 10), new THREE.MeshBasicMaterial({ color: 0x161616 })); h.scale.set(1, 0.75, 1); at(h, x, 1.8, -0.16); scene.add(h);
      const arm = new THREE.Mesh(cyl(0.012, 0.012, 0.6, 6), new THREE.MeshBasicMaterial({ color: 0x161616 })); arm.rotation.x = 1.0; at(arm, x * 1.05, 1.62, 0.12); scene.add(arm); }
    const ph = new THREE.Mesh(new THREE.PlaneGeometry(0.28, 0.5), new THREE.MeshBasicMaterial({ map: canvasTex('phone', 140, 250, (g, w, h) => { g.fillStyle = '#111'; g.fillRect(0, 0, w, h); g.fillStyle = '#e8f3ff'; g.fillRect(8, 16, w - 16, h - 32);
      g.fillStyle = '#222'; g.font = 'bold 22px Inter, sans-serif'; g.textAlign = 'center'; g.fillText('MAYOR', w / 2, 70); g.fillText('calling…', w / 2, 100); g.fillStyle = '#2fb35a'; g.beginPath(); g.arc(w / 2, 190, 26, 0, 7); g.fill(); }), toneMapped: false }));
    ph.scale.setScalar(0.9); at(ph, -0.02, 2.05, -0.85); ph.lookAt(camera.position); scene.add(ph);
    snowfall(1500, 30, 10, 0.07, 9);
    return { cap: ['4 A.M. HIS', 'PHONE', 'RANG'] };
  },
  // 5 RESCUE (24-28 s): low angle, the orange plough bursting through a drift, beacon on, snow spray, Ray in the cab.
  plough() {
    night = true; tint = 0xe8ecff;
    cam(V(3.4, 2.7, 5.0), V(-0.2, 2.2, 0), 52); sky('#0b1230', '#273a6e', '#46588a', { stars: true });
    lights({ hemi: [0x8ea6dd, 0x2a3350, 1.1], sun: [0xbcd0ff, 1.0, V(-20, 40, 25)], fog: [0x33406a, 22, 110] }); snowGround(); road(200, 10, true, 0, 0, PI / 2);
    const p = plough(); at(p, -1.5, 0, 0); scene.add(p); spot(2.2, 1.7, 0.8, 18, 0, 3, 0xfff1cf, 80, false); spot(2.2, 1.7, -0.8, 18, 0, -3, 0xfff1cf, 80, false);
    const glow = new THREE.PointLight(0xffa21a, 25, 12, 1.5); at(glow, -1.3, 3.6, 0); scene.add(glow);
    for (let i = 0; i < 7; i++) { const d = mk(new THREE.SphereGeometry(1, 14, 8), 0xf0f4fc, { ol: 0 }); d.scale.set(1.6 + (i % 3) * 0.5, 1.1, 1.4); at(d, 5 + i * 2.2, 0.1, -3.5 - i * 0.9); scene.add(d); }
    const r = rng(4), pos = []; for (let i = 0; i < 600; i++) { const a = r() * PI, s = r(); pos.push(2.8 + s * 1.6, 0.3 + Math.sin(a) * (0.4 + s * 2.2), -(2.3 + s * 4) * (0.6 + r() * 0.6)); }
    const sp = new THREE.BufferGeometry(); sp.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); scene.add(new THREE.Points(sp, new THREE.PointsMaterial({ color: 0xffffff, size: 0.07, transparent: true, opacity: 0.9 })));
    for (const x of [-12, 12]) scene.add(lamp(x, -6, 6)); scene.add(pine(-10, -12, 1.6, 1), pine(-3, -14, 1.3, 1), pine(16, -10, 1.4, 1));
    card({ ch: 'ray', x: -1.15, z: 0.35, y: 1.3, h: 1.75, pose: { lean: 8, armN: [70, 95], armF: [64, 90], legN: [80, 4], legF: [76, 0] }, expr: 'angry', face: 1, view: 'side', blob: false });
    snowfall(1400, 40, 14, 0.1, 11);
    return { cap: ['HE CLEARED THE', 'WHOLE TOWN', ''] };
  },
  // 6 PAYOFF (28-33 s): sunrise over the cleared street; Ray hands the mayor his new invoice; the plough steams behind.
  payoff() {
    night = false; tint = 0xfff0e0;
    cam(V(0, 1.3, 8.2), V(0, 2.0, 0), 50); sky('#3d5fa8', '#f39a5c', '#ffd08a', { clouds: '#f6b38e' });
    lights({ hemi: [0xffe2c4, 0x5a6a8a, 1.4], sun: [0xffc58a, 2.4, V(30, 12, -20)], fog: [0xf0b890, 30, 140] }); snowGround(); road(200, 9, false, 0, -1, PI / 2);
    const p = plough(false); p.rotation.y = PI * 0.1; at(p, -5, 0, -5); scene.add(p);
    for (let i = 0; i < 4; i++) { const h = house([0xe0a35e, 0x5f9bd8, 0xd9705f, 0x86bd5c][i], 0, 1, false, i + 9); at(h, -22 + i * 13, 0, -30); scene.add(h); }
    const sun = new THREE.Mesh(new THREE.CircleGeometry(16, 40), new THREE.MeshBasicMaterial({ color: 0xfff0c0, toneMapped: false, fog: false })); at(sun, -40, 45, -250); sun.lookAt(camera.position); scene.add(sun);
    scene.add(pine(9, -9, 1.6, 1), pine(13, -6, 1.2, 1), tree(-14, -8, 1.3, 0x4f8f3a, 1));
    card({ ch: 'ray', x: -0.95, z: 2.4, h: 1.8, pose: { lean: 0, armN: [96, 92], armF: [-8, -3], legN: [6, 1], legF: [-6, -1] }, expr: 'happy', face: 1, view: 'side' });
    card({ ch: 'mayor', x: 0.95, z: 2.4, h: 1.9, pose: { lean: -6, armN: [40, 120], armF: [-10, -4], legN: [6, 1], legF: [-6, -1] }, expr: 'surprised', face: -1, view: 'side' });
    const inv = new THREE.Mesh(new THREE.PlaneGeometry(0.5, 0.68), new THREE.MeshBasicMaterial({ map: canvasTex('inv', 280, 380, (g, w, h) => { g.fillStyle = '#fffdf6'; g.fillRect(0, 0, w, h); g.strokeStyle = '#222'; g.lineWidth = 6; g.strokeRect(3, 3, w - 6, h - 6);
      g.fillStyle = '#222'; g.font = 'bold 40px Inter, sans-serif'; g.textAlign = 'center'; g.fillText('INVOICE', w / 2, 62); g.fillStyle = '#888'; for (let i = 0; i < 4; i++) g.fillRect(30, 100 + i * 34, w - 60, 10);
      g.fillStyle = '#d94040'; g.font = '900 52px Inter, sans-serif'; g.fillText('$120,000', w / 2, 330); }), toneMapped: false, side: THREE.DoubleSide }));
    at(inv, -0.12, 1.3, 2.5); inv.rotation.y = 0; scene.add(inv);
    return { cap: ['HIS NEW PRICE?', 'TRIPLE', ''] };
  },
};

// ---------- caption overlay (reference style: heavy white words, black outline, one keyword highlighted) ----------
function caption(c, [a, k, b]) {
  const o = document.getElementById('cap'); o.width = W; o.height = H; const g = o.getContext('2d'); g.clearRect(0, 0, W, H);
  const fs = Math.round(W * 0.078); g.font = `900 ${fs}px "Inter Display", Inter, sans-serif`; g.textBaseline = 'middle'; g.lineJoin = 'round';
  const words = [[a, '#ffffff'], [k, '#ffd21f'], [b, '#ffffff']].filter(w => w[0]), lines = [[words[0]], words.slice(1)];
  lines.forEach((ln, i) => { const tot = ln.reduce((s, w) => s + g.measureText(w[0] + ' ').width, 0); let x = (W - tot) / 2; const y = H * 0.70 + i * fs * 1.12;
    for (const [t, col] of ln) { g.lineWidth = fs * 0.22; g.strokeStyle = '#111'; g.strokeText(t, x, y); g.fillStyle = col; g.fillText(t, x, y); x += g.measureText(t + ' ').width; } });
}
window.renderScene = (name) => {
  while (scene.children.length) scene.remove(scene.children[0]); scene.background = null; scene.fog = null;
  const r = SCENES[name](); composer.render(); caption(null, r.cap); return true;
};
window.SCENE_NAMES = Object.keys(SCENES); window.ready = true;
