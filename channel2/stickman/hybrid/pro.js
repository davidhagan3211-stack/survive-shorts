// Realistic set library (owner 2026-12-15): PBR materials, HDRI image-based light, soft shadows and licensed models from
// the permanent asset library (channel2/stickman/assets/catalog.json). Reusable by any episode; the approved 2D
// stickman cards stay as they are. Everything is looked up by library id, never by a file path inside an episode.
import { THREE, V, PI } from '/lab/threejs/engine/core.js';
import { RGBELoader } from 'three/addons/loaders/RGBELoader.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';

const LIB = '/channel2/stickman/assets/lib/';
let CATALOG = null;
export async function catalog() { return CATALOG ||= (await (await fetch('/channel2/stickman/assets/catalog.json')).json()).assets; }
export const has = id => !!(CATALOG && CATALOG[id]);
// every library id a render touches (render.mjs writes them to assets_used.json -> CC BY credits in the description)
export const USED = (window.ASSETS_USED ||= new Set());
const use = id => { USED.add(id); return CATALOG[id]; };

const tl = new THREE.TextureLoader(), texCache = {}, PENDING = [];
export const settle = () => Promise.all(PENDING);   // await before rendering: every texture has loaded
function tex(path, rep, srgb) {
  const k = path + rep; if (texCache[k]) return texCache[k];
  let ok, bad; PENDING.push(new Promise((a, b) => { ok = a; bad = b; })); const t = tl.load(LIB + path, () => ok(), undefined, e => bad(new Error('texture ' + path))); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(rep[0], rep[1]); t.anisotropy = 8;
  if (srgb) t.colorSpace = THREE.SRGBColorSpace; return (texCache[k] = t);
}
// a PBR material from a library material id; o: {rep:[u,v], color (tint), rough, metal, normal (strength), emissive}
export function pbr(id, o = {}) {
  const a = use(id); if (!a) throw new Error('asset not in library: ' + id);
  const f = n => a.files.find(x => x.endsWith('/' + n + '.jpg')), rep = o.rep || [1, 1];
  const m = new THREE.MeshStandardMaterial({ color: o.color ?? 0xffffff, roughness: o.rough ?? 1, metalness: o.metal ?? 0, envMapIntensity: o.env ?? 1 });
  if (f('color')) m.map = tex(f('color'), rep, true);
  if (f('normal')) { m.normalMap = tex(f('normal'), rep); m.normalScale.set(o.normal ?? 1, o.normal ?? 1); }
  if (f('rough')) m.roughnessMap = tex(f('rough'), rep);
  if (f('ao')) { m.aoMap = tex(f('ao'), rep); m.aoMapIntensity = 1; }
  return m;
}
export async function hdri(renderer, scene, id, o = {}) {   // image-based light (and optionally the background) from an HDRI
  const a = use(id); const t = await new RGBELoader().loadAsync(LIB + a.files[0]); t.mapping = THREE.EquirectangularReflectionMapping;
  const pm = new THREE.PMREMGenerator(renderer); const env = pm.fromEquirectangular(t).texture; pm.dispose();
  scene.environment = env; scene.environmentIntensity = o.k ?? 1; if (o.background) { scene.background = t; scene.backgroundIntensity = o.bg ?? 1; }
  return env;
}
const gl = new GLTFLoader(), GLB = {};
export async function model(id, o = {}) {   // a library glTF/GLB, scaled to o.len (longest horizontal side, metres) and sat on y=0
  const a = use(id); const f = a.files.find(x => /\.(glb|gltf)$/.test(x));
  let g = (GLB[f] ||= await gl.loadAsync(LIB + f)).scene.clone(true);
  o.pick ??= a.pick;
  if (o.pick) {   // one vehicle out of a pack, by its node name, with its world transform baked in
    g.updateMatrixWorld(true); const n = g.getObjectByName(o.pick); if (!n) throw new Error(id + ' has no ' + o.pick);
    const keep = new THREE.Group(); n.updateMatrixWorld(true); const c = n.clone(true); c.matrixAutoUpdate = true;
    n.matrixWorld.decompose(c.position, c.quaternion, c.scale); keep.add(c); g = keep; }
  g.traverse(m => { if (m.isMesh) { m.castShadow = true; m.receiveShadow = true; if (m.material) m.material.envMapIntensity = o.env ?? 1; } });
  const wrap = new THREE.Group(); wrap.add(g);
  if (o.align ?? a.align) {   // vehicles laid out at an angle inside a pack: turn so the length runs along z (narrowest x), then flip by the cab glass
    let best = [1e9, 0]; const tmp = new THREE.Box3();
    for (let d = 0; d < 180; d += 1) { g.rotation.y = d * PI / 180; g.updateMatrixWorld(true); tmp.setFromObject(g, true); const w = tmp.max.x - tmp.min.x; if (w < best[0]) best = [w, g.rotation.y]; }
    g.rotation.y = best[1]; g.updateMatrixWorld(true);
    const all = new THREE.Box3().setFromObject(g, true), glass = new THREE.Box3(); g.traverse(m => { if (m.isMesh && /glass|window/i.test(m.material?.name || '')) glass.expandByObject(m, true); });
    const flip = (a.flip ? -1 : 1) * (glass.isEmpty() ? 1 : Math.sign(glass.getCenter(V()).z - all.getCenter(V()).z || 1));
    if (flip < 0) g.rotation.y += PI;
  }
  const b = new THREE.Box3().setFromObject(g, true), s = b.getSize(V());
  if (o.len) g.scale.setScalar(o.len / Math.max(s.x, s.z));
  const b2 = new THREE.Box3().setFromObject(g, true), c = b2.getCenter(V()); g.position.sub(V(c.x, b2.min.y, c.z));
  return wrap;
}

// ---------- reusable set pieces ----------
const box = (w, h, d, m) => { const x = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); x.castShadow = x.receiveShadow = true; return x; };
const uv2 = g => { g.setAttribute('uv1', g.attributes.uv); return g; };   // aoMap needs a second uv set in older three; harmless in new
function plane(w, d, m, y = 0) { const p = new THREE.Mesh(uv2(new THREE.PlaneGeometry(w, d)), m); p.rotation.x = -PI / 2; p.position.y = y; p.receiveShadow = true; return p; }

// a snowy street along z: asphalt with packed snow, kerbs, snowy pavements, ploughed banks; o: {len, wid, snow 0..1}
export function street(scene, o = {}) {
  const len = o.len || 160, wid = o.wid || 9, g = new THREE.Group();
  g.add(plane(wid, len, pbr(o.road || 'road_asphalt_snow', { rep: [wid / 4, len / 4], rough: 0.85, color: o.roadTint ?? 0xffffff }), 0.0));
  for (const s of [-1, 1]) {
    const kerb = box(0.3, 0.15, len, pbr('sidewalk_concrete', { rep: [0.2, len / 2] })); kerb.position.set(s * (wid / 2 + 0.15), 0.075, 0); g.add(kerb);
    const pav = plane(2.6, len, pbr('snow_ground', { rep: [1, len / 2.6], rough: 0.9 }), 0.15); pav.position.x = s * (wid / 2 + 1.6); g.add(pav);
    const yard = plane(30, len, pbr('snow_ground', { rep: [10, len / 3] }), 0.12); yard.position.x = s * (wid / 2 + 3 + 15); g.add(yard);
    bank(g, s * (wid / 2 - 0.35), len, o.seed || 3);
  }
  scene.add(g); return g;
}
function rng(seed) { let x = seed * 9301 + 49297; return () => ((x = (x * 9301 + 49297) % 233280) / 233280); }
function bank(g, x, len, seed) {   // a ploughed snow bank: lumpy, displaced spheres, with the snow PBR
  const r = rng(seed), m = pbr('snow_ground', { rep: [2, 2], rough: 0.95 });
  for (let z = -len / 2; z < len / 2; z += 1.3) {
    const geo = new THREE.SphereGeometry(1, 16, 10); const p = geo.attributes.position;
    for (let i = 0; i < p.count; i++) { const k = 1 + (r() - 0.5) * 0.18; p.setXYZ(i, p.getX(i) * k, Math.max(0, p.getY(i)) * k, p.getZ(i) * k); }
    geo.computeVertexNormals(); const b = new THREE.Mesh(uv2(geo), m); b.scale.set(0.45 + r() * 0.2, 0.25 + r() * 0.3, 0.9 + r() * 0.5);
    b.position.set(x + (r() - 0.5) * 0.15, 0, z); b.receiveShadow = b.castShadow = true; g.add(b);
  }
}
// a detached two-storey house facing +x or -x (face), brick or wood siding, lit windows, snowy gable roof, porch light
export function house(scene, x, z, o = {}) {
  const g = new THREE.Group(), w = o.w || 8, d = o.d || 7, h = o.h || 5.6, face = o.face || 1;
  const wall = o.wood ? pbr('wood_siding', { rep: [w / 2, h / 2], color: o.color ?? 0xd8d2c4 }) : pbr('brick_red', { rep: [w / 1.5, h / 1.5], color: o.color ?? 0xffffff });
  const body = box(d, h, w, wall); body.position.y = h / 2; g.add(body);
  const roofM = pbr('roof_shingles', { rep: [3, 2], color: 0x8a8a90 }), snowM = pbr('snow_ground', { rep: [2, 2] });
  for (const s of [-1, 1]) {   // two roof slopes + a snow layer on each
    const sl = Math.hypot(d / 2 + 0.4, 2.4), ang = Math.atan2(2.4, d / 2 + 0.4);
    const r = box(sl, 0.18, w + 0.8, roofM); r.position.set(s * (d / 4 + 0.1), h + 1.2, 0); r.rotation.z = -s * ang; g.add(r);
    const sn = box(sl * 0.98, 0.16, w + 0.7, snowM); sn.position.set(s * (d / 4 + 0.1) - s * 0.06 * Math.sin(ang), h + 1.36, 0); sn.rotation.z = -s * ang; g.add(sn);
  }
  const gable = new THREE.Shape([new THREE.Vector2(-d / 2, 0), new THREE.Vector2(d / 2, 0), new THREE.Vector2(0, 2.4)]);
  for (const s of [-1, 1]) { const gm = new THREE.Mesh(new THREE.ShapeGeometry(gable), wall); gm.position.set(0, h, s * w / 2); gm.rotation.y = s > 0 ? 0 : PI; gm.castShadow = true; g.add(gm); }
  const glow = new THREE.MeshStandardMaterial({ color: 0x2a1a0a, emissive: o.lit === false ? 0x101318 : 0xffb35c, emissiveIntensity: 1.6, roughness: 0.3 });
  const frame = new THREE.MeshStandardMaterial({ color: 0xf2efe6, roughness: 0.6 });
  for (const fy of [1.5, 4.2]) for (const fz of [-w / 3, w / 3]) {   // windows on the street side, with frames and a sill of snow
    const fr = box(0.12, 1.5, 1.25, frame); fr.position.set(face * (d / 2 + 0.04), fy, fz); g.add(fr);
    const gl_ = box(0.06, 1.3, 1.05, glow); gl_.position.set(face * (d / 2 + 0.08), fy, fz); g.add(gl_);
    const bar = box(0.08, 1.3, 0.06, frame); bar.position.set(face * (d / 2 + 0.11), fy, fz); g.add(bar);
    const sill = box(0.3, 0.08, 1.35, snowM); sill.position.set(face * (d / 2 + 0.15), fy - 0.78, fz); g.add(sill);
  }
  const door = box(0.12, 2.2, 1.1, new THREE.MeshStandardMaterial({ color: o.door ?? 0x6b2a22, roughness: 0.5 })); door.position.set(face * (d / 2 + 0.05), 1.1, 0); g.add(door);
  if (o.lit !== false) { const pl = new THREE.PointLight(0xffb060, 6, 7, 2); pl.position.set(face * (d / 2 + 0.7), 2.6, 0); g.add(pl);
    for (const fz of [-w / 3, w / 3]) { const sp = new THREE.PointLight(0xffa850, 3.5, 6, 2); sp.position.set(face * (d / 2 + 0.9), 1.5, fz); g.add(sp); } }
  g.position.set(x, 0.12, z); scene.add(g); return g;
}
// a cast-iron street lamp with a warm sodium-like spot light that throws soft shadows, plus a faint light cone in the snow
export function lamp(scene, x, z, o = {}) {
  const g = new THREE.Group(), h = o.h || 6, s = o.side || 1, iron = pbr('metal_painted', { color: 0x2a2d33, rough: 0.6, metal: 0.6 });
  const post = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.12, h, 14), iron); post.position.y = h / 2; post.castShadow = true; g.add(post);
  const arm = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.04, 1.4, 8), iron); arm.rotation.z = PI / 2; arm.position.set(s * 0.7, h - 0.1, 0); g.add(arm);
  const head = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.34, 0.3, 16), iron); head.position.set(s * 1.35, h - 0.2, 0); g.add(head);
  const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.16, 16, 8), new THREE.MeshBasicMaterial({ color: 0xffd9a0 })); bulb.position.set(s * 1.35, h - 0.36, 0); g.add(bulb);
  g.position.set(x, 0.15, z); scene.add(g);
  const sp = new THREE.SpotLight(o.color ?? 0xffd2a0, o.k ?? 110, 22, 0.95, 0.65, 1.6); sp.position.set(x + s * 1.35, h - 0.3, z); sp.target.position.set(x + s * 1.35, 0, z);
  sp.castShadow = o.shadow !== false; sp.shadow.mapSize.set(1024, 1024); sp.shadow.bias = -0.0005; sp.shadow.radius = 4; scene.add(sp, sp.target);
  const cone = new THREE.Mesh(new THREE.ConeGeometry(2.6, h - 0.3, 32, 1, true), new THREE.MeshBasicMaterial({ color: 0xffc890, transparent: true, opacity: o.cone ?? 0.022, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending }));
  cone.position.set(x + s * 1.35, (h - 0.3) / 2, z); scene.add(cone);
  return g;
}
export function headlights(scene, obj, front, o = {}) {   // two warm-white spot lights from a vehicle front, soft shadows
  for (const dz of [-(o.half || 0.8), o.half || 0.8]) {
    const sp = new THREE.SpotLight(0xfff1d6, o.k ?? 160, 40, 0.42, 0.5, 1.4); const p = front.clone().add(V(0, 0, dz)); sp.position.copy(p);
    sp.target.position.copy(p).add(o.dir || V(1, -0.12, 0).multiplyScalar(20)); sp.castShadow = dz < 0; sp.shadow.mapSize.set(1024, 1024); sp.shadow.bias = -0.0005;
    scene.add(sp, sp.target);
  }
}
export function contactShadow(scene, x, z, len, wid, rot = 0, k = 0.7) {   // a soft dark blur under a vehicle (grounds it)
  const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d');
  const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64); gr.addColorStop(0, `rgba(0,0,0,${k})`); gr.addColorStop(0.6, `rgba(0,0,0,${k * 0.5})`); gr.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = gr; g.fillRect(0, 0, 128, 128);
  const m = new THREE.Mesh(new THREE.PlaneGeometry(len, wid), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(c), transparent: true, depthWrite: false }));
  m.rotation.x = -PI / 2; m.rotation.z = rot; m.position.set(x, 0.03, z); scene.add(m); return m;
}
export function snow(scene, cam, n = 2600, spread = 30) {   // falling flakes, lit by the scene, as soft points
  const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d'); const gr = g.createRadialGradient(32, 32, 0, 32, 32, 30);
  gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.5, 'rgba(255,255,255,0.55)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, 64, 64);
  const r = rng(11), pos = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) { pos[i * 3] = cam.position.x + (r() - 0.5) * spread * 2; pos[i * 3 + 1] = r() * 14; pos[i * 3 + 2] = cam.position.z + (r() - 0.5) * spread * 2; }
  const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  const pts = new THREE.Points(geo, new THREE.PointsMaterial({ map: new THREE.CanvasTexture(c), size: 0.09, transparent: true, depthWrite: false, opacity: 0.85, color: 0xdfe6f2 }));
  scene.add(pts); return pts;
}
export function nightSky(scene, o = {}) {   // overcast snowy night: dark blue-grey, a warm town glow near the horizon
  const c = document.createElement('canvas'); c.width = 16; c.height = 512; const g = c.getContext('2d'), gr = g.createLinearGradient(0, 0, 0, 512);
  gr.addColorStop(0, o.top || '#262d3c'); gr.addColorStop(0.3, o.mid || '#3d4458'); gr.addColorStop(0.47, o.glow || '#6b6064'); gr.addColorStop(1, o.glow || '#5a5258');
  g.fillStyle = gr; g.fillRect(0, 0, 16, 512); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  const m = new THREE.Mesh(new THREE.SphereGeometry(600, 32, 16), new THREE.MeshBasicMaterial({ map: t, side: THREE.BackSide, fog: false, toneMapped: false })); scene.add(m);
  scene.fog = new THREE.FogExp2(o.fog ?? 0x2a2e3c, o.density ?? 0.022); return m;
}
// the town's snowplough: the library's municipal truck + a curved steel blade on a push frame + an amber beacon bar.
// Facing: the truck's front points along +z of the returned group (o.ry turns the model inside if a source faces elsewhere).
export async function plowTruck(o = {}) {
  const g = new THREE.Group(), t = await model(o.base || 'veh_garbage_truck', { len: o.len || 8.2, env: 0.8, align: true }); t.rotation.y = o.ry ?? 0; g.add(t);
  const bb = new THREE.Box3().setFromObject(t, true), front = bb.max.z, wid = bb.max.x - bb.min.x;
  const steel = new THREE.MeshStandardMaterial({ color: o.blade ?? 0xf0a01c, roughness: 0.42, metalness: 0.35, side: THREE.DoubleSide });
  const W2 = wid + 0.9, prof = new THREE.Shape(), arc = [];   // mouldboard: an arc profile (concave to the front) extruded across the width
  for (let i = 0; i <= 20; i++) { const an = (240 - i * 6) * PI / 180; arc.push([0.65 + 0.65 * Math.cos(an), 0.56 + 0.65 * Math.sin(an)]); }   // 240..120 deg: concave front
  const pts = arc.map(([z, y]) => new THREE.Vector2(z, y)); prof.moveTo(pts[0].x, pts[0].y); pts.forEach(p => prof.lineTo(p.x, p.y));
  [...pts].reverse().forEach(p => prof.lineTo(p.x - 0.07, p.y)); prof.closePath();
  let bg = new THREE.ExtrudeGeometry(prof, { depth: W2, bevelEnabled: false, curveSegments: 1 }); bg.deleteAttribute('normal'); bg.deleteAttribute('uv'); bg = mergeVertices(bg, 1e-4); bg.computeVertexNormals();
  const blade = new THREE.Mesh(bg, steel);
  blade.rotation.y = -PI / 2; blade.position.set(W2 / 2, 0.1, front + 0.55); blade.castShadow = true;
  const bladeG = new THREE.Group(); bladeG.add(blade); bladeG.rotation.y = o.angle ?? 0.07; g.add(bladeG);
  if (o.tint) t.traverse(m => { if (m.isMesh && !/glass|optic/i.test(m.material.name)) { m.material = m.material.clone(); m.material.color.set(o.tint); } });
  const edge = new THREE.Mesh(new THREE.BoxGeometry(wid + 0.9, 0.1, 0.12), new THREE.MeshStandardMaterial({ color: 0x222222, roughness: 0.5, metalness: 0.8 }));
  edge.position.set(0, 0.06, front + 0.55); edge.rotation.y = 0.18; g.add(edge);
  const frameM = new THREE.MeshStandardMaterial({ color: 0x1c1d20, roughness: 0.6, metalness: 0.6 });
  for (const x of [-0.6, 0.6]) { const arm = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.14, 0.7), frameM); arm.position.set(x, 0.75, front + 0.15); arm.castShadow = true; g.add(arm); }
  const ram = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 0.9, 10), new THREE.MeshStandardMaterial({ color: 0xd8d8d8, roughness: 0.2, metalness: 1 }));
  ram.rotation.x = PI / 2.6; ram.position.set(0, 1.0, front + 0.4); g.add(ram);
  const bar = new THREE.Group(), top = bb.max.y;   // amber beacon bar over the cab
  bar.add(new THREE.Mesh(new THREE.BoxGeometry(1.6, 0.12, 0.3), frameM));
  for (const x of [-0.55, -0.18, 0.18, 0.55]) { const l = new THREE.Mesh(new THREE.BoxGeometry(0.3, 0.16, 0.26), new THREE.MeshStandardMaterial({ color: 0x552200, emissive: 0xff8a10, emissiveIntensity: 3 })); l.position.set(x, 0.12, 0); bar.add(l); }
  bar.position.set(0, (o.barY ?? top - 0.02), front - (o.barBack ?? 1.0)); g.add(bar);
  const beacon = new THREE.PointLight(0xff8f1a, o.beaconK ?? 14, 12, 1.8); beacon.position.set(0, bar.position.y + 0.5, bar.position.z); g.add(beacon);
  g.userData = { front, wid, top };
  return g;
}
// an approved 2D stickman card (simple/stickfig.js) standing in a 3D set; o: {ch, x, y, z, h, pose, expr, face, view, crop, cam}
export function card(scene, o) {
  const cw = 640, chh = 1024, c = document.createElement('canvas'); c.width = cw; c.height = chh; const g = c.getContext('2d');
  if (o.crop) { g.beginPath(); g.rect(0, 0, cw, chh * o.crop); g.clip(); }
  window.StickFig.fig(g, { x: cw / 2, y: 980, H: 860, ch: o.ch, pose: o.pose || 'stand', expr: o.expr || 'neutral', face: o.face || 1, view: o.view || 'front', shadow: false });
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  const hh = (o.h || 1.75) * chh / 860, ww = hh * cw / chh;
  const m = new THREE.Mesh(new THREE.PlaneGeometry(ww, hh), new THREE.MeshBasicMaterial({ map: t, transparent: true, alphaTest: 0.35, color: o.tint ?? 0xffffff, toneMapped: false, side: THREE.DoubleSide }));
  m.position.set(o.x, (o.y || 0) + hh / 2 - hh * 44 / chh, o.z); if (o.cam) m.rotation.y = Math.atan2(o.cam.position.x - o.x, o.cam.position.z - o.z);
  m.renderOrder = 3; scene.add(m); return m;
}
export const OUTFIT = {
  driver: { name: 'DRIVER', h: 1.0, hr: 1.05, shirt: '#e8742c', body: 'bean', vest: '#d7f04a', under: '#e8742c', hat: 'cap', hatCol: '#e8742c', hatBadge: '#ffffff', mous: true, hair: 'none' },
  mayor: { name: 'MAYOR', h: 1.08, hr: 1.0, shirt: '#2c3e70', body: 'bean', badge: '#e0b43a', hair: 'tuft', glasses: true },
};
