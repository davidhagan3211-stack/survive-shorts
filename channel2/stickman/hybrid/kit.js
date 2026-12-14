// Reusable hybrid set + vehicle kit (Minute Mayhem, 2026-12-14). Built once, placed by scene/shot code.
// Everything is toon-shaded 3D from the Three.js lab engine; characters stay flat 2D cards (stickfig.js).
// Vehicles face +x. Units: metres. All builders return a THREE.Group.
import { THREE, V, PI, rng, mk, toon, texMat, canvasTex, at } from '/lab/threejs/engine/core.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

export const K = { night: false };
export const TICK = [];   // per-frame animators f(t seconds into the shot), cleared by the shot builder
export const rbox = (w, h, d, r = 0.08) => new RoundedBoxGeometry(w, h, d, 3, Math.min(r, w / 2 - 0.001, h / 2 - 0.001, d / 2 - 0.001));
export const cyl = (a, b, h, n = 20) => new THREE.CylinderGeometry(a, b, h, n);
const basic = (color, o = {}) => new THREE.MeshBasicMaterial({ color, toneMapped: false, ...o });
const glow = (color) => basic(color);
const OL = 0.014;
export function add(g, m, x = 0, y = 0, z = 0) { m.position.set(x, y, z); g.add(m); return m; }

// side-profile extrusion: pts [[x,y]...] (x along the vehicle), width along z, centred
export function profile(pts, width, color, bevel = 0.06, ol = OL) {
  const s = new THREE.Shape(pts.map(([x, y]) => new THREE.Vector2(x, y)));
  const geo = new THREE.ExtrudeGeometry(s, { depth: width - 2 * bevel, bevelEnabled: true, bevelThickness: bevel, bevelSize: bevel, bevelSegments: 3, curveSegments: 6 });
  geo.translate(0, 0, -(width - 2 * bevel) / 2); return mk(geo, color, { ol });
}
export function glassQuad(g, p0, p1, width, mat) {   // a windscreen between side-profile points p0 -> p1, spanning z
  const a = V(p0[0], p0[1], 0), b = V(p1[0], p1[1], 0), y = b.clone().sub(a), len = y.length(); y.normalize();
  const x = V(0, 0, 1), z = V().crossVectors(x, y), m = new THREE.Mesh(new THREE.PlaneGeometry(width, len), mat);
  m.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, z)); m.position.copy(a.add(b).multiplyScalar(0.5)); m.material.side = THREE.DoubleSide; g.add(m); return m;
}
function sideGlass(g, pts, z, mat) {   // window polygon on a vehicle side at +-z
  const geo = new THREE.ShapeGeometry(new THREE.Shape(pts.map(([x, y]) => new THREE.Vector2(x, y))));
  for (const s of [-1, 1]) { const m = new THREE.Mesh(geo, mat); m.position.z = s * z; if (s < 0) m.rotation.y = PI; if (s < 0) m.scale.x = -1; g.add(m); }
}
export const glassMat = () => K.night ? toon(0x1e2a44, { emissive: 0x0b1222 }) : toon(0x7fb4d8, { emissive: 0x10202c });

// ---------- textures ----------
export const TX = {
  tread: () => canvasTex('tread', 128, 64, (g, w, h) => { g.fillStyle = '#1c1c20'; g.fillRect(0, 0, w, h); g.fillStyle = '#2c2c32'; for (let x = 0; x < w; x += 16) { g.fillRect(x, 0, 7, h * 0.45); g.fillRect(x + 8, h * 0.55, 7, h * 0.45); } }, [6, 1]),
  siding: (col) => canvasTex('siding' + col, 256, 256, (g, w, h, r) => { g.fillStyle = col; g.fillRect(0, 0, w, h);
    for (let y = 0; y < h; y += 16) { g.fillStyle = 'rgba(0,0,0,0.13)'; g.fillRect(0, y + 13, w, 3); g.fillStyle = 'rgba(255,255,255,0.08)'; g.fillRect(0, y, w, 2); } }, [3, 3]),
  shingles: (col) => canvasTex('sh' + col, 256, 256, (g, w, h, r) => { g.fillStyle = col; g.fillRect(0, 0, w, h);
    for (let y = 0; y < h; y += 20) for (let x = -(y % 40 ? 16 : 0); x < w; x += 32) { g.fillStyle = `rgba(0,0,0,${0.08 + r() * 0.12})`; g.fillRect(x, y, 30, 18); } }, [4, 2]),
  snow: () => canvasTex('snowg', 512, 512, (g, w, h, r) => { g.fillStyle = '#eef3fb'; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 260; i++) { g.fillStyle = `rgba(150,170,205,${0.05 + r() * 0.08})`; g.beginPath(); g.ellipse(r() * w, r() * h, 20 + r() * 60, 8 + r() * 20, r() * 3, 0, 7); g.fill(); }
    for (let i = 0; i < 900; i++) { g.fillStyle = 'rgba(255,255,255,0.9)'; g.fillRect(r() * w, r() * h, 1.5, 1.5); } }, [40, 40]),
  road: (snowy, ruts = true) => canvasTex('road2' + snowy + ruts, 512, 1024, (g, w, h, r) => {
    g.fillStyle = '#3c3f46'; g.fillRect(0, 0, w, h); for (let i = 0; i < 6000; i++) { g.fillStyle = r() < 0.5 ? '#474a52' : '#33363c'; g.fillRect(r() * w, r() * h, 2, 2); }
    g.fillStyle = '#d9b43a'; g.fillRect(w / 2 - 10, 0, 7, h); g.fillRect(w / 2 + 3, 0, 7, h);
    g.fillStyle = '#e8e8e8'; g.fillRect(14, 0, 8, h); g.fillRect(w - 22, 0, 8, h);
    if (snowy) { g.fillStyle = 'rgba(236,241,250,0.94)'; g.fillRect(0, 0, w, h);                          // packed snow over everything
      if (ruts) for (const x of [0.2, 0.36, 0.64, 0.8]) { const gr = g.createLinearGradient(w * x - 26, 0, w * x + 26, 0);
        gr.addColorStop(0, 'rgba(60,65,75,0)'); gr.addColorStop(0.5, 'rgba(60,65,75,0.7)'); gr.addColorStop(1, 'rgba(60,65,75,0)'); g.fillStyle = gr; g.fillRect(w * x - 26, 0, 52, h); }
      for (let i = 0; i < 500; i++) { g.fillStyle = `rgba(255,255,255,${r() * 0.5})`; g.fillRect(r() * w, r() * h, 3, 6); } } }, [1, 10]),
  pool: () => canvasTex('pool', 256, 256, (g, w, h) => { const gr = g.createRadialGradient(w / 2, h / 2, 0, w / 2, h / 2, w / 2);
    gr.addColorStop(0, 'rgba(255,214,150,0.85)'); gr.addColorStop(0.45, 'rgba(255,190,120,0.35)'); gr.addColorStop(1, 'rgba(255,180,110,0)'); g.fillStyle = gr; g.fillRect(0, 0, w, h); }),
  beam: () => canvasTex('beam', 64, 256, (g, w, h) => { const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, 'rgba(255,246,220,0.0)'); gr.addColorStop(0.15, 'rgba(255,246,220,0.18)'); gr.addColorStop(1, 'rgba(255,246,220,0.55)'); g.fillStyle = gr; g.fillRect(0, 0, w, h); }),
  blob: () => canvasTex('blob', 128, 128, (g, w, h) => { const gr = g.createRadialGradient(w / 2, h / 2, 0, w / 2, h / 2, w / 2); gr.addColorStop(0, 'rgba(0,0,0,0.55)'); gr.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = gr; g.fillRect(0, 0, w, h); }),
  flake: () => canvasTex('flake2', 64, 64, (g) => { const gr = g.createRadialGradient(32, 32, 0, 32, 32, 30); gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.45, 'rgba(255,255,255,0.75)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, 64, 64); }),
};
export function decal(scene, tex, x, z, sx, sz, y = 0.03, opacity = 1, additive = false) {
  const m = new THREE.Mesh(new THREE.PlaneGeometry(sx, sz), new THREE.MeshBasicMaterial({ map: tex, transparent: true, opacity, depthWrite: false, toneMapped: false, blending: additive ? THREE.AdditiveBlending : THREE.NormalBlending }));
  m.rotation.x = -PI / 2; m.position.set(x, y, z); m.renderOrder = 1; scene.add(m); return m;
}
export function shadowBlob(g, len, wid) { const m = new THREE.Mesh(new THREE.PlaneGeometry(len, wid), new THREE.MeshBasicMaterial({ map: TX.blob(), transparent: true, depthWrite: false }));
  m.rotation.x = -PI / 2; m.position.y = 0.02; g.add(m); }

// ---------- parts ----------
export function wheel(g, x, y, z, r, w, rim = 0xb9bec7, dual = false) {
  const tyre = mk(cyl(r, r, w, 24), texMat(TX.tread(), { color: 0xffffff }), { ol: 0.012 }); tyre.rotation.x = PI / 2; add(g, tyre, x, y, z);
  const s = Math.sign(z) || 1, hub = mk(cyl(r * 0.58, r * 0.58, w + 0.02, 18), rim, { ol: 0 }); hub.rotation.x = PI / 2; add(g, hub, x, y, z + s * 0.005);
  const cap = mk(cyl(r * 0.2, r * 0.2, w + 0.06, 10), 0x55585f, { ol: 0 }); cap.rotation.x = PI / 2; add(g, cap, x, y, z);
  for (let i = 0; i < 6; i++) { const a = i / 6 * 2 * PI, n = mk(cyl(0.03, 0.03, w + 0.04, 6), 0x55585f, { ol: 0 }); n.rotation.x = PI / 2; add(g, n, x + Math.cos(a) * r * 0.38, y + Math.sin(a) * r * 0.38, z); }
  if (dual) wheel(g, x, y, z - s * (w + 0.04), r, w, rim);
}
export function lamp(g, x, y, z, color, r = 0.12, shape = 'disc', facing = 1) {
  const m = shape === 'disc' ? new THREE.Mesh(new THREE.CircleGeometry(r, 20), glow(color)) : new THREE.Mesh(new THREE.PlaneGeometry(r * 2.2, r), glow(color));
  m.rotation.y = facing > 0 ? PI / 2 : -PI / 2; add(g, m, x, y, z); return m;
}
export function snowCap(g, x, y, z, sx, sy, sz, seed = 1) {   // soft snow layer with lumpy edges
  const r = rng(seed), geo = new THREE.SphereGeometry(1, 20, 10, 0, 2 * PI, 0, PI / 2), p = geo.attributes.position;
  for (let i = 0; i < p.count; i++) { const k = 1 + (r() - 0.5) * 0.12; p.setXYZ(i, p.getX(i) * k, p.getY(i) * (0.85 + r() * 0.3), p.getZ(i) * k); }
  geo.computeVertexNormals(); const m = mk(geo, 0xf3f7fe, { ol: 0 }); m.scale.set(sx, sy, sz); add(g, m, x, y, z); return m;
}

// ---------- vehicles ----------
export function car(col, o = {}) {   // hatchback / sedan, length 4.3
  const g = new THREE.Group(), W = 1.78;
  g.add(profile([[-2.15, 0.32], [2.1, 0.32], [2.18, 0.72], [1.95, 0.92], [0.95, 1.0], [0.3, 1.46], [-0.95, 1.5], [-1.75, 1.1], [-2.15, 0.98]], W, col, 0.08));
  const gm = glassMat(); sideGlass(g, [[0.85, 1.03], [0.33, 1.41], [-0.9, 1.44], [-1.6, 1.08]], W / 2 + 0.003, gm);
  glassQuad(g, [0.97, 1.0], [0.32, 1.47], W - 0.2, gm).position.x += 0.012;
  for (const s of [-1, 1]) { const well = new THREE.Mesh(new THREE.CircleGeometry(0.44, 20, 0, PI), basic(0x111114)); for (const x of [-1.3, 1.3]) { const w2 = well.clone(); w2.position.set(x, 0.38, s * (W / 2 + 0.004)); if (s < 0) w2.rotation.y = PI; g.add(w2); } }
  for (const x of [-1.3, 1.3]) for (const s of [-1, 1]) wheel(g, x, 0.36, s * (W / 2 - 0.1), 0.35, 0.24);
  for (const s of [-1, 1]) { lamp(g, 2.15, 0.78, s * 0.62, 0xfff1c8, 0.13, 'rect'); lamp(g, -2.16, 0.86, s * 0.66, o.brake ? 0xff2a1a : 0xb3241a, 0.12, 'rect', -1); }
  add(g, mk(rbox(0.12, 0.22, W - 0.1, 0.05), 0x2a2b30, { ol: 0 }), 2.17, 0.42, 0); add(g, mk(rbox(0.12, 0.22, W - 0.1, 0.05), 0x2a2b30, { ol: 0 }), -2.17, 0.45, 0);
  for (const s of [-1, 1]) add(g, mk(rbox(0.12, 0.1, 0.16, 0.03), col, { ol: 0.008 }), 0.85, 1.08, s * (W / 2 + 0.08));
  shadowBlob(g, 5.2, 2.4);
  if (o.snow) { snowCap(g, -0.35, 1.47, 0, 1.25, 0.3 * o.snow, 0.82, 3); snowCap(g, 1.55, 0.92, 0, 0.6, 0.18 * o.snow, 0.8, 4); snowCap(g, -1.95, 0.96, 0, 0.3, 0.14 * o.snow, 0.8, 5); }
  if (o.buried) { const m = snowCap(g, 0, 0, 0, 2.9, 1.25 * o.buried, 1.6, 6); }
  return g;
}
export function plough(o = {}) {   // municipal snowplough truck: orange cab + hood, grey dump body, curved yellow blade, amber light bar
  const g = new THREE.Group(), O = 0xe56f22, W = 2.5;
  g.add(profile([[0, 1.05], [4.0, 1.05], [4.08, 1.95], [3.9, 2.22], [2.3, 2.38], [2.02, 3.18], [0.05, 3.22]], W, O, 0.1));
  const gm = glassMat();
  sideGlass(g, [[0.35, 2.4], [1.98, 2.42], [1.78, 3.02], [0.35, 3.04]], W / 2 + 0.003, gm);
  glassQuad(g, [2.33, 2.4], [2.06, 3.16], W - 0.3, gm).position.x += 0.012;
  add(g, mk(rbox(0.1, 0.75, 1.7, 0.04), 0x16161a), 4.08, 1.55, 0);                                   // grille
  for (let i = 0; i < 5; i++) add(g, mk(rbox(0.04, 0.05, 1.6, 0.02), 0xc8ccd4, { ol: 0 }), 4.14, 1.27 + i * 0.14, 0);
  add(g, mk(rbox(0.25, 0.32, W + 0.2, 0.06), 0x34363c), 4.18, 1.0, 0);                               // bumper
  for (const s of [-1, 1]) { add(g, mk(rbox(0.12, 0.3, 0.42, 0.05), 0x222226, { ol: 0.008 }), 4.08, 1.98, s * 0.95); g.userData['hl' + s] = lamp(g, 4.15, 1.98, s * 0.95, 0xfff4d6, 0.13); }
  add(g, mk(rbox(0.5, 0.2, 1.9, 0.08), 0x2a2a2e), 1.0, 3.32, 0);                                     // light bar
  for (const z of [-0.65, -0.22, 0.22, 0.65]) add(g, new THREE.Mesh(rbox(0.36, 0.16, 0.34, 0.06), glow(o.beacon === false ? 0x9a6020 : 0xffa21a)), 1.0, 3.44, z);
  for (const s of [-1, 1]) { add(g, mk(cyl(0.025, 0.025, 0.6, 6), 0x222226, { ol: 0 }), 2.1, 2.62, s * 1.5).rotation.x = PI / 2; add(g, mk(rbox(0.1, 0.55, 0.28, 0.04), 0x222226), 2.1, 2.62, s * 1.78); }
  // fenders over the front wheels + steps + fuel tank
  for (const s of [-1, 1]) { const f = mk(new THREE.CylinderGeometry(0.75, 0.75, 0.5, 20, 1, true, PI / 2, PI), O, { ol: 0.01 }); f.rotation.z = PI / 2; f.rotation.y = PI / 2; add(g, f, 3.0, 0.75, s * (W / 2 - 0.12));
    add(g, mk(rbox(0.7, 0.12, 0.3, 0.03), 0x9da2ab), 1.0, 0.75, s * (W / 2 + 0.05)); const tank = mk(cyl(0.32, 0.32, 1.2, 18), 0xc9ced6); tank.rotation.z = PI / 2; add(g, tank, -0.5, 0.95, s * 1.05); }
  add(g, mk(rbox(9.2, 0.35, 1.8, 0.05), 0x232328), -0.6, 0.9, 0);                                     // chassis
  const body = mk(rbox(4.6, 2.0, 2.6, 0.08), 0x8f97a3); add(g, body, -2.75, 2.2, 0);                  // dump body + ribs
  for (let i = 0; i < 6; i++) for (const s of [-1, 1]) add(g, mk(rbox(0.12, 1.9, 0.08, 0.03), 0x7a828e, { ol: 0 }), -4.85 + i * 0.85, 2.2, s * 1.33);
  add(g, mk(rbox(4.7, 0.14, 2.72, 0.04), O), -2.75, 3.22, 0);
  if (o.snowLoad) snowCap(g, -2.75, 3.25, 0, 2.2, 0.35, 1.25, 9);
  for (const s of [-1, 1]) { add(g, mk(rbox(0.06, 0.6, 0.4, 0.02), 0x141416, { ol: 0 }), -4.95, 0.55, s * 1.0); lamp(g, -5.08, 1.45, s * 1.1, 0xff2a1a, 0.11, 'rect', -1); }
  wheel(g, 3.0, 0.62, W / 2 - 0.15, 0.62, 0.42); wheel(g, 3.0, 0.62, -(W / 2 - 0.15), 0.62, 0.42);
  for (const x of [-2.0, -3.4]) { wheel(g, x, 0.62, W / 2 - 0.15, 0.62, 0.38, 0xb9bec7, true); wheel(g, x, 0.62, -(W / 2 - 0.15), 0.62, 0.38, 0xb9bec7, true); }
  // curved blade
  const bg = new THREE.CylinderGeometry(1.15, 1.15, 4.2, 28, 1, true, -0.95, 1.9), blade = mk(bg, toon(0xf2c230, { side: THREE.DoubleSide }), { ol: 0.02 });
  blade.rotation.x = PI / 2; const bh = new THREE.Group(); bh.add(blade); blade.position.set(-0.9, 0, 0);
  const edge = mk(rbox(0.14, 0.14, 4.2, 0.03), 0x1a1a1a, { ol: 0 }); add(bh, edge, 0.05, -0.92, 0);
  for (let i = -2; i <= 2; i++) add(bh, mk(rbox(0.05, 1.6, 0.04, 0.01), 0xd9a91f, { ol: 0 }), -0.82, 0, i * 0.8);
  bh.rotation.y = o.angle ?? 0.32; add(g, bh, 5.25, 0.98, 0);
  for (const s of [-1, 1]) { const arm = mk(rbox(1.0, 0.12, 0.12, 0.03), 0x2a2a2e, { ol: 0 }); add(g, arm, 4.55, 0.9, s * 0.6); }
  shadowBlob(g, 11, 3.6);
  return g;
}
export function robot(o = {}) {   // the autonomous plough: white + blue, lidar dome, sensor bar, error screen
  const g = new THREE.Group();
  g.add(profile([[-1.8, 0.45], [1.6, 0.45], [1.75, 1.05], [1.2, 1.55], [-1.6, 1.6], [-1.8, 1.2]], 2.0, 0xd5dde8, 0.12));
  add(g, mk(rbox(3.0, 0.3, 2.06, 0.04), 0x2d6fd6, { ol: 0 }), -0.1, 0.85, 0); add(g, mk(rbox(3.0, 0.12, 2.06, 0.03), 0xffb21a, { ol: 0 }), -0.1, 1.25, 0);
  add(g, mk(new THREE.SphereGeometry(0.28, 18, 10, 0, 2 * PI, 0, PI / 2), 0x222228), -0.75, 1.7, 0);
  add(g, mk(rbox(0.12, 0.12, 1.4, 0.03), 0x111114, { ol: 0 }), 1.55, 1.15, 0);
  for (const z of [-0.45, 0, 0.45]) lamp(g, 1.62, 1.15, z, 0x6fe3ff, 0.05);
  const scr = new THREE.Mesh(new THREE.PlaneGeometry(1.0, 0.5), new THREE.MeshBasicMaterial({ toneMapped: false, map: canvasTex('err', 256, 128, (c, w, h) => { c.fillStyle = '#c01818'; c.fillRect(0, 0, w, h); c.fillStyle = '#fff'; c.font = '900 50px Inter, sans-serif'; c.textAlign = 'center'; c.fillText('ERROR', w / 2, 66); c.font = '700 22px Inter, sans-serif'; c.fillText('ROUTE NOT FOUND', w / 2, 104); }) }));
  scr.rotation.x = -PI / 2; scr.rotation.z = PI / 2; add(g, scr, 0.35, 1.745, 0);
  const bl = mk(rbox(0.16, 0.7, 2.8, 0.04), 0x2d6fd6); bl.rotation.y = 0.2; add(g, bl, 2.2, 0.5, 0);
  for (const x of [-1.1, 1.0]) for (const s of [-1, 1]) wheel(g, x, 0.42, s * 0.92, 0.42, 0.34, 0x2d6fd6);
  shadowBlob(g, 4.6, 2.8);
  if (o.snow) snowCap(g, -0.2, 1.58, 0, 1.4, 0.25, 0.9, 12);
  return g;
}
export function bus(o = {}) {
  const g = new THREE.Group(), W = 2.55;
  g.add(mk(rbox(11, 2.9, W, 0.25), 0xe8e3d8)); g.children[0].position.y = 1.75;
  add(g, mk(rbox(11.02, 0.35, W + 0.02, 0.1), 0x1f8a5a, { ol: 0 }), 0, 0.75, 0);
  const gm = glassMat(); for (const s of [-1, 1]) add(g, new THREE.Mesh(new THREE.PlaneGeometry(9.6, 1.05), gm), -0.4, 2.3, s * (W / 2 + 0.01)).rotation.y = s < 0 ? PI : 0;
  add(g, new THREE.Mesh(new THREE.PlaneGeometry(W - 0.3, 1.7), gm), 5.51, 2.05, 0).rotation.y = PI / 2;
  const sign = new THREE.Mesh(new THREE.PlaneGeometry(1.8, 0.32), new THREE.MeshBasicMaterial({ toneMapped: false, map: canvasTex('bus', 256, 48, (c, w, h) => { c.fillStyle = '#111'; c.fillRect(0, 0, w, h); c.fillStyle = '#ffb21a'; c.font = '800 30px Inter, sans-serif'; c.textAlign = 'center'; c.fillText('12 CENTRE', w / 2, 35); }) }));
  sign.rotation.y = PI / 2; add(g, sign, 5.52, 3.0, 0);
  for (const x of [-3.6, 3.4]) for (const s of [-1, 1]) wheel(g, x, 0.5, s * (W / 2 - 0.15), 0.5, 0.35);
  for (const s of [-1, 1]) lamp(g, 5.52, 0.9, s * 0.95, 0xfff1c8, 0.14);
  shadowBlob(g, 12.5, 3.6); if (o.snow) snowCap(g, 0, 3.15, 0, 5.2, 0.35, 1.25, 14); return g;
}
export function ambulance(o = {}) {
  const g = new THREE.Group(), W = 2.2;
  g.add(profile([[-3, 0.45], [2.6, 0.45], [2.7, 1.2], [2.3, 1.5], [1.7, 2.3], [-3, 2.8]], W, 0xf6f6f2, 0.1));
  add(g, mk(rbox(5.6, 0.3, W + 0.02, 0.05), 0xd62a2a, { ol: 0 }), -0.2, 1.1, 0);
  sideGlass(g, [[1.65, 1.55], [2.2, 1.55], [1.72, 2.25], [1.2, 2.3], [1.2, 1.55]], W / 2 + 0.003, glassMat());
  for (const z of [-0.6, 0.6]) add(g, new THREE.Mesh(rbox(0.3, 0.2, 0.5, 0.05), glow(z < 0 ? 0x3a7bff : 0xff2a2a)), 1.4, 2.85, z);
  for (const x of [-2.0, 1.7]) for (const s of [-1, 1]) wheel(g, x, 0.42, s * (W / 2 - 0.12), 0.42, 0.3);
  for (const s of [-1, 1]) lamp(g, 2.72, 0.95, s * 0.7, 0xfff1c8, 0.13);
  shadowBlob(g, 6.5, 3); if (o.snow) snowCap(g, -0.6, 2.78, 0, 2.4, 0.3, 1.05, 15); return g;
}

// ---------- buildings + street ----------
const WALLS = ['#d98f4e', '#5d93cf', '#c9604f', '#7fae58', '#e2bf58', '#a678c4', '#4fae9e'];
export function house(o = {}) {   // {wall, roof, snow, lit, seed, porch, w, d, floors}
  const r = rng(o.seed || 1), g = new THREE.Group(), w = o.w || 8, d = o.d || 7, fl = o.floors || 2, H = fl * 2.8;
  const wall = o.wall || WALLS[(o.seed || 1) % WALLS.length];
  add(g, mk(new THREE.BoxGeometry(w, H, d), texMat(TX.siding(wall)), { ol: 0.03 }), 0, H / 2, 0);
  add(g, mk(new THREE.BoxGeometry(w + 0.2, 0.5, d + 0.2), 0x6f6a66, { ol: 0.02 }), 0, 0.25, 0);
  const rh = w * 0.36, rf = new THREE.Shape([new THREE.Vector2(-w / 2 - 0.5, 0), new THREE.Vector2(w / 2 + 0.5, 0), new THREE.Vector2(0, rh)]);
  const rg = new THREE.ExtrudeGeometry(rf, { depth: d + 0.8, bevelEnabled: false }); rg.translate(0, 0, -(d + 0.8) / 2);
  add(g, mk(rg, texMat(TX.shingles(o.roof || '#5a4038')), { ol: 0.035 }), 0, H, 0);
  if (o.snow) { const sl = Math.hypot(w / 2 + 0.5, rh), a = Math.atan2(rh, w / 2 + 0.5);
    for (const s of [-1, 1]) { const sn = mk(rbox(sl + 0.1, 0.32, d + 1.0, 0.14), 0xf3f7fe, { ol: 0.02 }); sn.rotation.z = -s * a; add(g, sn, s * (w / 2 + 0.5) / 2, H + rh / 2 + 0.16, 0);
      for (let i = 0; i < 9; i++) { const ic = mk(new THREE.ConeGeometry(0.05, 0.25 + r() * 0.35, 6), 0xdff0ff, { ol: 0 }); ic.rotation.x = PI; add(g, ic, s * (w / 2 + 0.45), H - 0.15, -d / 2 + 0.4 + i * (d - 0.8) / 8); } } }
  const glowCol = () => r() < 0.82 ? 0xffc46a : 0x2e3650;
  const win = (x, y, z, face) => { const fr = mk(rbox(1.25, 1.45, 0.14, 0.03), 0xf6f1e6, { ol: 0.015 }); add(g, fr, x, y, z); if (face) fr.rotation.y = PI / 2;
    const lit = o.lit !== false && K.night, pane = new THREE.Mesh(new THREE.PlaneGeometry(1.0, 1.2), lit ? glow(glowCol()) : toon(0x8ab9d8, { emissive: 0x1a2a38 }));
    const off = 0.075; if (face) { pane.rotation.y = PI / 2; add(g, pane, x + off, y, z); } else add(g, pane, x, y, z + off);
    for (const [mw, mh] of [[0.06, 1.2], [1.0, 0.06]]) { const mu = mk(new THREE.BoxGeometry(face ? 0.04 : mw, mh, face ? mw : 0.04), 0xf6f1e6, { ol: 0 }); add(g, mu, x + (face ? off + 0.01 : 0), y, z + (face ? 0 : off + 0.01)); }
    if (o.snow) { const sill = mk(rbox(face ? 0.3 : 1.3, 0.1, face ? 1.3 : 0.3, 0.04), 0xf3f7fe, { ol: 0 }); add(g, sill, x + (face ? 0.12 : 0), y - 0.78, z + (face ? 0 : 0.12)); } };
  for (let f = 0; f < fl; f++) for (const x of (w > 7 ? [-w * 0.3, w * 0.3] : [-w * 0.25, w * 0.25])) win(x, 1.5 + f * 2.8, d / 2 + 0.02, false);
  for (let f = 0; f < fl; f++) win(w / 2 + 0.02, 1.5 + f * 2.8, 0, true);
  add(g, mk(rbox(1.15, 2.15, 0.14, 0.04), o.door || 0x7a3e2a, { ol: 0.015 }), 0, 1.1 + 0.25, d / 2 + 0.03);
  if (K.night) add(g, new THREE.Mesh(new THREE.SphereGeometry(0.09, 10, 8), glow(0xffd08a)), 0.85, 2.5, d / 2 + 0.12);
  if (o.porch !== false) { add(g, mk(rbox(3.2, 0.14, 1.6, 0.04), 0x5a4038, { ol: 0.015 }), 0, 2.8, d / 2 + 0.8);
    for (const x of [-1.45, 1.45]) add(g, mk(cyl(0.07, 0.07, 2.5, 8), 0xf6f1e6, { ol: 0.01 }), x, 1.5, d / 2 + 1.5);
    add(g, mk(rbox(2.0, 0.25, 0.9, 0.04), 0x8a8580, { ol: 0.01 }), 0, 0.12, d / 2 + 0.7);
    if (o.snow) snowCap(g, 0, 2.86, d / 2 + 0.8, 1.6, 0.18, 0.82, (o.seed || 1) + 40); }
  add(g, mk(rbox(0.7, 1.6, 0.7, 0.04), 0x8a4a38), w * 0.25, H + rh * 0.55, -d * 0.2);
  if (o.snow) snowCap(g, w * 0.25, H + rh * 0.55 + 0.8, -d * 0.2, 0.42, 0.18, 0.42, (o.seed || 1) + 50);
  if (o.smoke && K.night !== undefined) for (let i = 0; i < 5; i++) { const p = new THREE.Mesh(new THREE.SphereGeometry(0.3 + i * 0.12, 10, 8), new THREE.MeshBasicMaterial({ color: 0xc8cfdc, transparent: true, opacity: 0.32 - i * 0.05, depthWrite: false })); add(g, p, w * 0.25 + i * 0.25, H + rh * 0.55 + 1.2 + i * 0.6, -d * 0.2); }
  shadowBlob(g, w + 3, d + 3);
  return g;
}
export function fence(scene, x0, z, n, snow) { for (let i = 0; i < n; i++) { add(scene, mk(rbox(0.12, 1.0, 0.06, 0.02), 0xf2efe8, { ol: 0.008 }), x0 + i * 0.32, 0.5, z); }
  add(scene, mk(rbox(n * 0.32, 0.08, 0.05, 0.02), 0xf2efe8, { ol: 0 }), x0 + n * 0.16 - 0.16, 0.7, z + 0.04);
  if (snow) add(scene, mk(rbox(n * 0.32, 0.08, 0.14, 0.04), 0xf3f7fe, { ol: 0 }), x0 + n * 0.16 - 0.16, 1.03, z); }
export function streetLamp(scene, x, z, o = {}) {   // curved arm + lantern; at night: a light, a warm pool on the snow and a soft cone
  const g = new THREE.Group(), h = o.h || 5.5, s = o.side || 1;
  add(g, mk(cyl(0.07, 0.11, h, 10), 0x2b2f36, { ol: 0.01 }), 0, h / 2, 0); add(g, mk(cyl(0.16, 0.2, 0.5, 10), 0x2b2f36, { ol: 0.01 }), 0, 0.25, 0);
  const curve = new THREE.CubicBezierCurve3(V(0, h - 0.3, 0), V(0, h + 0.5, 0), V(s * 0.6, h + 0.55, 0), V(s * 1.05, h + 0.3, 0));
  add(g, mk(new THREE.TubeGeometry(curve, 16, 0.045, 6), 0x2b2f36, { ol: 0.008 }));
  add(g, mk(new THREE.ConeGeometry(0.28, 0.32, 12), 0x2b2f36, { ol: 0.01 }), s * 1.05, h + 0.12, 0);
  add(g, new THREE.Mesh(new THREE.SphereGeometry(0.16, 12, 8), glow(K.night ? 0xffd690 : 0xe6e6e6)), s * 1.05, h - 0.05, 0);
  at(g, x, 0, z); scene.add(g);
  if (K.night && o.light !== false) { const p = new THREE.PointLight(0xffb867, o.k || 22, 14, 1.4); p.position.set(x + s * 1.05, h - 0.5, z); scene.add(p);
    decal(scene, TX.pool(), x + s * 1.05, z, 7, 7, 0.035, 0.75, true);
    const cone = new THREE.Mesh(new THREE.ConeGeometry(1.8, h - 0.2, 24, 1, true), new THREE.MeshBasicMaterial({ map: TX.beam(), transparent: true, opacity: 0.35, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, toneMapped: false }));
    cone.position.set(x + s * 1.05, (h - 0.2) / 2, z); scene.add(cone); }
  return g;
}
export function pine(scene, x, z, s = 1, snow = true, seed = 1) { const g = new THREE.Group(), r = rng(seed);
  add(g, mk(cyl(0.14 * s, 0.2 * s, 1.0 * s, 8), 0x5b3c24, { ol: 0.01 }), 0, 0.5 * s, 0);
  for (let i = 0; i < 4; i++) { const rr = (1.7 - i * 0.38) * s; add(g, mk(new THREE.ConeGeometry(rr, 1.5 * s, 10), r() < 0.5 ? 0x2c6646 : 0x27603f, { ol: 0.025 }), 0, (1.3 + i * 0.85) * s, 0);
    if (snow) add(g, mk(new THREE.ConeGeometry(rr * 0.75, 0.55 * s, 10), 0xf2f6fd, { ol: 0 }), 0, (1.62 + i * 0.85) * s, 0); }
  shadowBlob(g, 3.6 * s, 3.6 * s); at(g, x, 0, z); scene.add(g); return g; }
export function bareTree(scene, x, z, s = 1, seed = 1) { const g = new THREE.Group(), r = rng(seed);
  add(g, mk(cyl(0.12 * s, 0.22 * s, 3.2 * s, 8), 0x4a3424, { ol: 0.012 }), 0, 1.6 * s, 0);
  for (let i = 0; i < 7; i++) { const b = mk(cyl(0.03 * s, 0.07 * s, 1.6 * s, 6), 0x4a3424, { ol: 0.008 }), a = r() * 2 * PI; b.rotation.z = 0.7 + r() * 0.4; b.rotation.y = a; add(g, b, Math.cos(a) * 0.3 * s, (2.2 + r() * 1.2) * s, Math.sin(a) * 0.3 * s); }
  at(g, x, 0, z); scene.add(g); return g; }
export function berm(scene, x0, x1, z, h = 0.9, seed = 1) {   // ploughed snow bank along a road edge (x0..x1)
  const r = rng(seed), n = Math.ceil((x1 - x0) / 1.6);
  for (let i = 0; i < n; i++) { const m = mk(new THREE.IcosahedronGeometry(1, 2), 0xeef3fb, { ol: 0 }); m.scale.set(1.3 + r() * 0.6, h * (0.7 + r() * 0.5), 0.9 + r() * 0.4); add(scene, m, x0 + i * 1.6 + r() * 0.5, 0, z + (r() - 0.5) * 0.4); } }
export function road(scene, len, wid, o = {}) {   // along x; kerbs + sidewalks; o.snowy, o.ruts, o.z, o.x, o.rot
  const g = new THREE.Group(), m = new THREE.Mesh(new THREE.PlaneGeometry(wid, len), texMat(TX.road(o.snowy, o.ruts !== false))); m.rotation.x = -PI / 2; m.rotation.z = PI / 2; m.position.y = 0.02; m.receiveShadow = true; g.add(m);
  for (const s of [-1, 1]) { add(g, mk(new THREE.BoxGeometry(len, 0.16, 0.3), o.snowy ? 0xe3e9f3 : 0x9a9a9a, { ol: 0.01 }), 0, 0.08, s * (wid / 2 + 0.15));
    const sw = new THREE.Mesh(new THREE.PlaneGeometry(len, 2.2), o.snowy ? texMat(TX.snow()) : toon(0xb9b6b0)); sw.rotation.x = -PI / 2; sw.position.set(0, 0.16, s * (wid / 2 + 1.4)); sw.receiveShadow = true; g.add(sw); }
  g.position.set(o.x || 0, 0, o.z || 0); g.rotation.y = o.rot || 0; scene.add(g); return g;
}
export function ground(scene, snowy = true, col = 0x7aa35a) { const m = new THREE.Mesh(new THREE.PlaneGeometry(900, 900), snowy ? texMat(TX.snow()) : toon(col, { soft: true })); m.rotation.x = -PI / 2; m.receiveShadow = true; scene.add(m); return m; }
export function backdrop(scene, o = {}) {   // depth: hills, a distant tree line and far houses with lit windows
  const r = rng(o.seed || 7), z0 = o.z ?? -70, col = o.hill || (K.night ? 0x5a6a92 : 0xdfe7f3);
  for (let i = 0; i < 6; i++) { const h = mk(new THREE.SphereGeometry(1, 24, 12, 0, 2 * PI, 0, PI / 2), col, { ol: 0 }); h.scale.set(40 + r() * 40, 12 + r() * 14, 18); add(scene, h, -160 + i * 64 + r() * 20, 0, z0 - 40 - r() * 30); }
  for (let i = 0; i < 40; i++) pine(scene, -90 + i * 4.6 + r() * 2, z0 + r() * 6, 1.4 + r() * 0.8, true, i + 100);
  for (let i = 0; i < (o.houses ?? 8); i++) { const h = house({ seed: 60 + i, snow: true, w: 6 + r() * 3, porch: false, floors: 1 + (i % 2) }); h.scale.setScalar(0.9); at(h, -60 + i * 15 + r() * 4, 0, z0 + 12); scene.add(h); }
}
export function snowfall(scene, cam, o = {}) {   // two layers: near big soft flakes, far fine snow
  const mk1 = (n, spread, depth, size, seed) => { const r = rng(seed), p = new Float32Array(n * 3);
    const f = V(); cam.getWorldDirection(f); const side = V().crossVectors(f, V(0, 1, 0)).normalize();
    for (let i = 0; i < n; i++) { const d = 1.5 + r() * depth, s = (r() - 0.5) * spread * (0.3 + d / depth), u = (r() - 0.4) * spread * 1.4 * (0.3 + d / depth);
      const q = cam.position.clone().addScaledVector(f, d).addScaledVector(side, s); q.y += u; p.set([q.x, q.y, q.z], i * 3); }
    const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(p, 3));
    scene.add(new THREE.Points(geo, new THREE.PointsMaterial({ size, map: TX.flake(), transparent: true, depthWrite: false, color: 0xffffff, opacity: o.opacity ?? 0.95, toneMapped: false })));
    const base = p.slice(), span = spread * 1.4 * 1.3, fall = (o.fall ?? 1.4) * (size > 0.05 ? 1 : 1.6), wind = o.wind ?? 0.5, ph = new Float32Array(n).map(() => r() * 6.28);
    TICK.push(t => { for (let i = 0; i < n; i++) { const k = i * 3; let dy = (t * fall) % span; let y = base[k + 1] - dy; if (y < base[k + 1] - span / 2) y += span;
      p[k] = base[k] + wind * t + Math.sin(t * 1.3 + ph[i]) * 0.15; p[k + 1] = y; } geo.attributes.position.needsUpdate = true; }); };
  mk1(o.far ?? 2600, o.spread ?? 30, o.depth ?? 60, 0.09, 21); mk1(o.near ?? 90, 5, 6, 0.045, 22);
}
export function headBeam(scene, from, to, o = {}) {   // a headlight: spot light + a soft additive cone
  const s = new THREE.SpotLight(0xfff1d6, o.k ?? 60, o.dist ?? 40, o.angle ?? 0.42, 0.55, 1.1); s.position.copy(from); s.target.position.copy(to); scene.add(s, s.target);
  if (o.cone === false) return; const d = to.clone().sub(from), L = Math.min(d.length(), o.len ?? 16); d.normalize();
  const c = new THREE.Mesh(new THREE.ConeGeometry(Math.tan(o.angle ?? 0.42) * L, L, 28, 1, true), new THREE.MeshBasicMaterial({ map: TX.beam(), transparent: true, opacity: o.op ?? 0.32, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, toneMapped: false }));
  c.position.copy(from).addScaledVector(d, L / 2); c.quaternion.setFromUnitVectors(V(0, -1, 0), d); scene.add(c);
}
export function spray(scene, origin, dir, o = {}) {   // snow thrown off a moving blade: an arc of particles + chunks
  const r = rng(o.seed || 5), n = o.n || 900, p = new Float32Array(n * 3), side = V().crossVectors(dir, V(0, 1, 0)).normalize();
  for (let i = 0; i < n; i++) { const t = r(), q = origin.clone().addScaledVector(side, (o.side || 1) * (0.5 + t * 5)).addScaledVector(dir, (r() - 0.3) * 2 + t * 1.5);
    q.y += Math.sin(t * PI) * (1.2 + r() * 1.6) * (o.height || 1) + r() * 0.3; p.set([q.x, q.y, q.z], i * 3); }
  const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(p, 3));
  scene.add(new THREE.Points(geo, new THREE.PointsMaterial({ size: o.size || 0.07, map: TX.flake(), transparent: true, depthWrite: false, toneMapped: false })));
  for (let i = 0; i < 12; i++) { const t = r(), c = mk(new THREE.IcosahedronGeometry(0.06 + r() * 0.1, 0), 0xf3f7fe, { ol: 0 }), q = origin.clone().addScaledVector(side, (o.side || 1) * (0.6 + t * 4)); q.y += Math.sin(t * PI) * 2 * (o.height || 1); c.position.copy(q); scene.add(c); }
}
export function lightRig(scene, o) {   // {hemi:[sky, ground, k], sun:[col, k, pos], at, fog:[col, near, far], box}
  scene.add(new THREE.HemisphereLight(o.hemi[0], o.hemi[1], o.hemi[2]));
  if (o.sun) { const s = new THREE.DirectionalLight(o.sun[0], o.sun[1]); s.position.copy(o.sun[2]); s.target.position.copy(o.at || V()); s.castShadow = true;
    const b = o.box || 22; s.shadow.mapSize.set(4096, 4096); Object.assign(s.shadow.camera, { left: -b, right: b, top: b, bottom: -b, near: 1, far: 260 }); s.shadow.bias = -0.0004; s.shadow.normalBias = 0.03; s.shadow.radius = 2; scene.add(s, s.target); }
  scene.fog = o.fog ? new THREE.Fog(o.fog[0], o.fog[1], o.fog[2]) : null;
}
export function sky(scene, cam, top, mid, bot, o = {}) {
  const t = canvasTex('sky2' + top + mid + bot + JSON.stringify(o), 512, 1024, (g, w, h, r) => {
    const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, top); gr.addColorStop(0.4, mid); gr.addColorStop(0.5, bot); gr.addColorStop(1, bot); g.fillStyle = gr; g.fillRect(0, 0, w, h);
    if (o.stars) for (let i = 0; i < 260; i++) { g.fillStyle = `rgba(255,255,255,${0.25 + r() * 0.6})`; g.fillRect(r() * w, r() * h * 0.38, 1.4, 1.4); }
    if (o.clouds) for (let i = 0; i < 16; i++) { const x = r() * w, y = h * (0.1 + r() * 0.3), s = 16 + r() * 34; g.fillStyle = o.clouds; g.globalAlpha = 0.55 + r() * 0.35;
      for (let k = 0; k < 6; k++) { g.beginPath(); g.ellipse(x + (k - 2.5) * s * 0.75, y + Math.abs(k - 2.5) * s * 0.15, s, s * 0.5, 0, 0, 7); g.fill(); } g.globalAlpha = 1; } });
  const m = new THREE.Mesh(new THREE.SphereGeometry(800, 32, 16), new THREE.MeshBasicMaterial({ map: t, side: THREE.BackSide, fog: false, toneMapped: false })); m.position.set(cam.position.x, 0, cam.position.z); scene.add(m);
  if (o.moon || o.sun) { const [x, y, z, rr, col] = o.moon || o.sun; const d = new THREE.Mesh(new THREE.CircleGeometry(rr, 40), basic(col, { fog: false })); d.position.set(x, y, z); d.lookAt(cam.position); scene.add(d);
    const halo = new THREE.Mesh(new THREE.CircleGeometry(rr * 3.2, 40), new THREE.MeshBasicMaterial({ map: TX.pool(), transparent: true, opacity: 0.55, depthWrite: false, fog: false, toneMapped: false, blending: THREE.AdditiveBlending })); halo.position.set(x, y, z).lerp(cam.position, 0.002); halo.lookAt(cam.position); scene.add(halo); }
}
