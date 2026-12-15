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
  o.cutout ??= a.cutout; o.drop ??= a.drop;   // drop: a regex of material names to remove (ground patches baked into a source)
  if (o.drop) { const rx = new RegExp(o.drop, 'i'), dead = []; g.traverse(m => { if (m.isMesh && rx.test(m.material?.name || '')) dead.push(m); }); dead.forEach(m => m.parent.remove(m)); }   // foliage cards: alpha-tested (sharp, sorted, shadowed) instead of blended
  g.traverse(m => { if (m.isMesh) { m.castShadow = true; m.receiveShadow = true; if (m.material) { m.material.envMapIntensity = o.env ?? 1;
    if (o.cutout && m.material.map) { m.material = m.material.clone(); m.material.transparent = false; m.material.alphaTest = o.cutout; m.material.depthWrite = true; m.material.side = THREE.DoubleSide; } } } });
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

// a street along z: asphalt (or packed snow), kerbs, pavements, yards, ploughed banks.
// o: {len, wid, road, roadTint, snow (false = autumn: no banks, lawns), yard (tint), gap: [z0, z1] (a crossing: no kerb/bank there), rot, x, z}
export function street(scene, o = {}) {
  const len = o.len || 160, wid = o.wid || 9, g = new THREE.Group(), snowy = o.snow !== false;
  const road = plane(wid, len, pbr(o.road || 'road_asphalt_snow', { rep: [wid / 4, len / 4], rough: 0.85, color: o.roadTint ?? 0xffffff }), o.roadY ?? 0.0); g.add(road);
  const gap = o.gap, segs = gap ? [[-len / 2, gap[0]], [gap[1], len / 2]] : [[-len / 2, len / 2]];
  const lawn = snowy ? pbr('snow_ground', { rep: [1, 1], rough: 0.9 }) : pbr('snow_ground', { rep: [1, 1], rough: 0.95, color: o.yard ?? 0x6f8f45, normal: 0.6 });
  for (const s of [-1, 1]) for (const [z0, z1] of segs) {
    const L = z1 - z0, zc = (z0 + z1) / 2;
    const kerb = box(0.3, 0.15, L, pbr('sidewalk_concrete', { rep: [0.2, L / 2] })); kerb.position.set(s * (wid / 2 + 0.15), 0.075, zc); g.add(kerb);
    const pav = plane(2.6, L, pbr(snowy ? 'snow_ground' : 'sidewalk_concrete', { rep: [1, L / 2.6], rough: 0.9 }), 0.15); pav.position.set(s * (wid / 2 + 1.6), 0.15, zc); g.add(pav);
    const yard = plane(30, L, lawn.clone(), 0.12); yard.material.map = yard.material.map?.clone(); if (yard.material.map) { yard.material.map.repeat.set(10, L / 3); yard.material.map.needsUpdate = true; }
    yard.position.set(s * (wid / 2 + 3 + 15), 0.12, zc); g.add(yard);
    if (snowy && o.banks !== false) bank(g, s * (wid / 2 - 0.35), L, (o.seed || 3) + (z0 > 0 ? 7 : 0), z0);
  }
  if (o.rot) g.rotation.y = o.rot; g.position.set(o.x || 0, 0, o.z || 0);
  scene.add(g); return g;
}
function rng(seed) { let x = seed * 9301 + 49297; return () => ((x = (x * 9301 + 49297) % 233280) / 233280); }
function bank(g, x, len, seed, z0 = -len / 2) {   // a ploughed snow bank: lumpy, displaced spheres, with the snow PBR
  const r = rng(seed), m = pbr('snow_ground', { rep: [2, 2], rough: 0.95 });
  for (let z = z0 + 0.6; z < z0 + len - 0.6; z += 1.3) {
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
  if (o.porch) {   // a wooden porch deck with steps, posts and a small roof in front of the door
    const wood = pbr('wood_floor', { rep: [1.5, 1], rough: 0.7, color: 0xcdb49a }), trim = new THREE.MeshStandardMaterial({ color: 0xf2efe6, roughness: 0.6 }), pd = 2.2, pw = 3.6, ph = 0.5;
    const deck = box(pd, ph, pw, wood); deck.position.set(face * (d / 2 + pd / 2), ph / 2, 0); g.add(deck);
    for (let i = 1; i <= 2; i++) { const st = box(0.36, ph * i / 3, 1.4, wood); st.position.set(face * (d / 2 + pd + 0.18 + (2 - i) * 0.36), ph * i / 6, 0); g.add(st); }
    for (const zz of [-pw / 2 + 0.12, pw / 2 - 0.12].filter(zz => !(o.posts === 'pz' && zz < 0))) { const po = box(0.14, 2.3, 0.14, trim); po.position.set(face * (d / 2 + pd - 0.12), ph + 1.15, zz); g.add(po); }
    const pr = box(pd + 0.3, 0.12, pw + 0.4, roofM); pr.position.set(face * (d / 2 + pd / 2), ph + 2.35, 0); pr.rotation.z = face * 0.12; g.add(pr);
    const ps = box(pd + 0.25, 0.1, pw + 0.35, snowM); ps.position.set(face * (d / 2 + pd / 2), ph + 2.45, 0); ps.rotation.z = face * 0.12; g.add(ps);
    const rail = box(0.06, 0.06, pw, trim); rail.position.set(face * (d / 2 + pd - 0.12), ph + 0.85, 0); g.add(rail); rail.visible = false;
    g.userData.porch = V(x + face * (d / 2 + pd / 2), 0.12 + ph, z); g.userData.porchEdge = V(x + face * (d / 2 + pd), 0.12 + ph, z);
  }
  g.position.set(x, 0.12, z); scene.add(g); return g;
}
// a driveway (asphalt, part ploughed): from (x0, z) to (x1, z), width w; o.snow 0..1 leaves a thin snow sheet over the unploughed part
export function driveway(scene, x0, x1, z, w, o = {}) {
  const L = Math.abs(x1 - x0), p = plane(L, w, pbr('road_asphalt', { rep: [L / 3, w / 3], rough: 0.8, color: 0xb8b8b8 }), 0.13);
  p.position.set((x0 + x1) / 2, 0.13, z); scene.add(p); return p;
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
    const sp = new THREE.SpotLight(0xfff1d6, o.k ?? 160, 40, 0.42, 0.5, 1.4); const p = front.clone().add(o.lateral === 'x' ? V(dz, 0, 0) : V(0, 0, dz));   // lateral: the axis across the vehicle sp.position.copy(p);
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
// falling flakes around a point (the camera), soft sprites; returns points with tick(t): fall + o.wind drift, wrapping in a box
export function snow(scene, cam, n = 2600, spread = 30, o = {}) {
  const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d'); const gr = g.createRadialGradient(32, 32, 0, 32, 32, 30);
  gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.5, 'rgba(255,255,255,0.55)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, 64, 64);
  const r = rng(o.seed ?? 11), base = new Float32Array(n * 3), pos = new Float32Array(n * 3), cx = (o.at || cam.position).x, cz = (o.at || cam.position).z, H = o.h ?? 14;
  for (let i = 0; i < n; i++) { base[i * 3] = (r() - 0.5) * spread * 2; base[i * 3 + 1] = r() * H; base[i * 3 + 2] = (r() - 0.5) * spread * 2; }
  pos.set(base); const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  const pts = new THREE.Points(geo, new THREE.PointsMaterial({ map: new THREE.CanvasTexture(c), size: o.size ?? 0.09, transparent: true, depthWrite: false, opacity: o.opacity ?? 0.85, color: o.color ?? 0xdfe6f2 }));
  pts.position.set(cx, 0, cz); pts.frustumCulled = false; scene.add(pts);
  const fall = o.fall ?? 1.2, wind = o.wind || [0, 0], S = spread * 2, wrap = (v, m) => ((v % m) + m) % m;
  pts.tick = t => { for (let i = 0; i < n; i++) { const w = Math.sin(t * 1.3 + i) * 0.15;
    pos[i * 3] = wrap(base[i * 3] + spread + wind[0] * t + w, S) - spread; pos[i * 3 + 1] = wrap(base[i * 3 + 1] - fall * t, H); pos[i * 3 + 2] = wrap(base[i * 3 + 2] + spread + wind[1] * t, S) - spread; }
    geo.attributes.position.needsUpdate = true; };
  return pts;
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
  const bladeG = blade(g, wid, front, { color: o.blade ?? 0xf0a01c, angle: o.angle });
  if (o.tint) t.traverse(m => { if (m.isMesh && !/glass|optic/i.test(m.material.name)) { m.material = m.material.clone(); m.material.color.set(o.tint); } });
  const frameM = new THREE.MeshStandardMaterial({ color: 0x1c1d20, roughness: 0.6, metalness: 0.6 });
  const bar = new THREE.Group(), top = bb.max.y;   // amber beacon bar over the cab
  bar.add(new THREE.Mesh(new THREE.BoxGeometry(1.6, 0.12, 0.3), frameM));
  for (const x of [-0.55, -0.18, 0.18, 0.55]) { const l = new THREE.Mesh(new THREE.BoxGeometry(0.3, 0.16, 0.26), new THREE.MeshStandardMaterial({ color: 0x552200, emissive: 0xff8a10, emissiveIntensity: 3 })); l.position.set(x, 0.12, 0); bar.add(l); }
  bar.position.set(0, (o.barY ?? top - 0.02), front - (o.barBack ?? 1.0)); g.add(bar);
  const beacon = new THREE.PointLight(0xff8f1a, o.beaconK ?? 14, 12, 1.8); beacon.position.set(0, bar.position.y + 0.5, bar.position.z); g.add(beacon);
  g.userData = { front, wid, top, seat: V(0.5, 0.95, front - 1.15) };
  return g;
}
// a curved steel plough blade on a push frame across the front of a vehicle (front = its front z, wid = its width)
export function blade(g, wid, front, o = {}) {
  const steel = new THREE.MeshStandardMaterial({ color: o.color ?? 0xf0a01c, roughness: 0.42, metalness: 0.35, side: THREE.DoubleSide });
  const W2 = wid + 0.9, prof = new THREE.Shape(), arc = [], k = o.scale ?? 1;   // mouldboard: an arc profile (concave to the front) extruded across the width
  for (let i = 0; i <= 20; i++) { const an = (240 - i * 6) * PI / 180; arc.push([(0.65 + 0.65 * Math.cos(an)) * k, (0.56 + 0.65 * Math.sin(an)) * k]); }
  const pts = arc.map(([z, y]) => new THREE.Vector2(z, y)); prof.moveTo(pts[0].x, pts[0].y); pts.forEach(p => prof.lineTo(p.x, p.y));
  [...pts].reverse().forEach(p => prof.lineTo(p.x - 0.07, p.y)); prof.closePath();
  let bg = new THREE.ExtrudeGeometry(prof, { depth: W2, bevelEnabled: false, curveSegments: 1 }); bg.deleteAttribute('normal'); bg.deleteAttribute('uv'); bg = mergeVertices(bg, 1e-4); bg.computeVertexNormals();
  const m = new THREE.Mesh(bg, steel); m.rotation.y = -PI / 2; m.position.set(W2 / 2, 0.1, front + 0.55 * k); m.castShadow = true;
  const bladeG = new THREE.Group(); bladeG.add(m); bladeG.rotation.y = o.angle ?? 0.07; g.add(bladeG);
  const edge = new THREE.Mesh(new THREE.BoxGeometry(W2, 0.1, 0.12), new THREE.MeshStandardMaterial({ color: 0x222222, roughness: 0.5, metalness: 0.8 }));
  edge.position.set(0, 0.06, front + 0.55 * k); edge.rotation.y = 0.18; g.add(edge);
  const frameM = new THREE.MeshStandardMaterial({ color: 0x1c1d20, roughness: 0.6, metalness: 0.6 });
  for (const x of [-0.6, 0.6]) { const arm = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.14, 0.7), frameM); arm.position.set(x, 0.75 * k, front + 0.15); arm.castShadow = true; g.add(arm); }
  const ram = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 0.9, 10), new THREE.MeshStandardMaterial({ color: 0xd8d8d8, roughness: 0.2, metalness: 1 }));
  ram.rotation.x = PI / 2.6; ram.position.set(0, 1.0 * k, front + 0.4); g.add(ram);
  return bladeG;
}
// recolour a model's texture pixels: every strongly red pixel becomes the target hue (keeps shading + decals readable)
function recolour(root, rx, to) {
  root.traverse(m => { if (!m.isMesh || !rx.test(m.material?.name || '') || !m.material.map) return;
    const src = m.material.map, img = src.image, c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
    const g = c.getContext('2d'); g.drawImage(img, 0, 0); const d = g.getImageData(0, 0, c.width, c.height), p = d.data, T = new THREE.Color(to);
    for (let i = 0; i < p.length; i += 4) { const r = p[i], gg = p[i + 1], b = p[i + 2];
      if (r > 90 && r > gg * 1.6 && r > b * 1.6) { const v = r / 255; p[i] = T.r * 255 * v; p[i + 1] = T.g * 255 * v; p[i + 2] = T.b * 255 * v; } }
    g.putImageData(d, 0, 0); const t = new THREE.CanvasTexture(c); t.flipY = src.flipY; t.colorSpace = src.colorSpace; t.wrapS = src.wrapS; t.wrapT = src.wrapT; t.anisotropy = 8;
    m.material = m.material.clone(); m.material.map = t; });
}
// an LED display panel (canvas) that can be re-drawn: screen.show('ERROR') / show('AUTO')
export function display(w, h, o = {}) {
  const c = document.createElement('canvas'); c.width = 512; c.height = Math.round(512 * h / w); const g = c.getContext('2d'), t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  const mat = new THREE.MeshBasicMaterial({ map: t, toneMapped: false, side: THREE.DoubleSide }), m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), mat);
  m.show = (txt) => { const err = /ERR/.test(txt), col = err ? '#ff2a1a' : (o.ok || '#3fd0ff');
    g.fillStyle = '#07090c'; g.fillRect(0, 0, c.width, c.height); g.strokeStyle = '#2a2f36'; g.lineWidth = 14; g.strokeRect(0, 0, c.width, c.height);
    g.fillStyle = col; g.shadowColor = col; g.shadowBlur = 18; g.textAlign = 'center'; g.textBaseline = 'middle';
    const fs = Math.min(c.height * 0.62, c.width * 1.5 / Math.max(4, txt.length)); g.font = `900 ${fs}px Inter, sans-serif`;
    g.fillText((err ? '⚠ ' : '') + txt, c.width / 2, c.height / 2 + fs * 0.04); g.shadowBlur = 0;
    t.needsUpdate = true; m.userData.err = err; };
  m.show(o.text || 'AUTO'); return m;
}
// the town's ROBOT plough (reusable): the library road-service truck recoloured white/blue, a lidar dome, a sensor bar,
// side + front LED displays (ERROR / AUTO), a blue blade, an empty cab. Front along +z. o: {text, len, snow}
export async function robotPlough(o = {}) {
  const g = new THREE.Group(), t = await model('veh_rdservtruck', { len: o.len || 7.0, env: 0.9, align: true }); g.add(t);
  recolour(t, /cervicetruck/, o.color ?? 0x1f5fd0);
  t.traverse(m => { if (m.isMesh && /decals/.test(m.material?.name || '')) m.visible = false; });   // the source truck's own lettering is replaced below
  const bb = new THREE.Box3().setFromObject(t, true), front = bb.max.z, back = bb.min.z, wid = bb.max.x - bb.min.x, top = bb.max.y;
  // the cab roof sits ~60% up the length; measure its height from the mesh near the front
  const white = new THREE.MeshStandardMaterial({ color: 0xf4f6f8, roughness: 0.35, metalness: 0.1 }), dark = new THREE.MeshStandardMaterial({ color: 0x15181d, roughness: 0.3, metalness: 0.5 });
  const cabZ = front - (front - back) * 0.3; t.updateMatrixWorld(true);
  const hit = new THREE.Raycaster(V(0, top + 2, cabZ), V(0, -1, 0)).intersectObject(t, true)[0], roofY = o.roofY ?? (hit ? hit.point.y : top * 0.9);   // the cab roof, measured
  const bar = new THREE.Mesh(new THREE.BoxGeometry(wid * 0.82, 0.14, 0.32), dark); bar.position.set(0, roofY + 0.07, cabZ); g.add(bar);   // sensor bar
  for (const x of [-0.5, 0.5]) { const ft = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.1, 0.5), dark); ft.position.set(x * wid * 0.6, roofY + 0.02, cabZ - 0.1); g.add(ft); }
  for (let i = 0; i < 6; i++) { const e = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.07, 0.02), new THREE.MeshBasicMaterial({ color: 0x3fd0ff, toneMapped: false })); e.position.set((i - 2.5) * wid * 0.13, roofY + 0.07, cabZ + 0.17); g.add(e); }
  const post = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.16, 0.22, 20), white); post.position.set(0, roofY + 0.25, cabZ - 0.1); g.add(post);
  const dome = new THREE.Mesh(new THREE.CylinderGeometry(0.26, 0.26, 0.24, 28), dark); dome.position.set(0, roofY + 0.48, cabZ - 0.1); g.add(dome);   // spinning lidar
  const cap = new THREE.Mesh(new THREE.SphereGeometry(0.26, 24, 10, 0, PI * 2, 0, PI / 2), white); cap.position.set(0, roofY + 0.6, cabZ - 0.1); g.add(cap);
  const ring = new THREE.Mesh(new THREE.TorusGeometry(0.265, 0.025, 8, 32), new THREE.MeshBasicMaterial({ color: 0x3fd0ff, toneMapped: false })); ring.rotation.x = PI / 2; ring.position.set(0, roofY + 0.48, cabZ - 0.1); g.add(ring);
  // the display board over the load bed: readable from both sides and from behind
  const bw = (front - back) * 0.42, bh = 0.62, bz = back + (front - back) * 0.3, by = top + 0.42;
  const board = new THREE.Mesh(new THREE.BoxGeometry(0.16, bh + 0.12, bw + 0.12), dark); board.position.set(0, by, bz); g.add(board);
  const scr = [];
  for (const s of [-1, 1]) { const d = display(bw, bh, { text: o.text }); d.position.set(s * 0.085, by, bz); d.rotation.y = s * PI / 2; g.add(d); scr.push(d); }
  for (const k of [-0.3, 0.3]) { const leg = new THREE.Mesh(new THREE.BoxGeometry(0.06, by - bh / 2 - top + 0.3, 0.08), dark); leg.position.set(0, (top + by - bh / 2) / 2 - 0.15, bz + k * bw); g.add(leg); }   // posts hidden behind the screens
  // fictional town livery on both sides of the load bed (no real place or brand)
  const liv = o.livery ?? ['TOWN OF ELMWOOD', 'ROBOT PLOUGH'];
  for (const sd of [-1, 1]) { const lz = back + (front - back) * 0.27, rc = new THREE.Raycaster(V(sd * (wid + 1), 1.0, lz), V(-sd, 0, 0)).intersectObject(t, true)[0];
    const px = rc ? rc.point.x : sd * wid / 2;
    const lp = panel((front - back) * 0.3, 0.46, (g, w, h) => { g.fillStyle = '#f4f6f8'; g.beginPath(); g.roundRect(0, 0, w, h, h * 0.12); g.fill(); g.strokeStyle = '#163f99'; g.lineWidth = h * 0.05; g.stroke();
      g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = '#163f99';
      g.font = `900 ${h * 0.4}px Inter, sans-serif`; g.fillText(liv[0], w / 2, h * 0.3, w * 0.96); g.font = `800 ${h * 0.28}px Inter, sans-serif`; g.fillText(liv[1], w / 2, h * 0.75, w * 0.9); }, { px: 600 });
    lp.position.set(px + sd * 0.035, 1.12, lz); lp.rotation.y = sd * PI / 2; g.add(lp); }
  const fd = display(wid * 0.62, 0.26, { text: o.text }); fd.position.set(0, roofY + 0.07, cabZ + 0.34); fd.scale.setScalar(1); g.add(fd); scr.push(fd); fd.position.y = roofY - 0.22; fd.position.z = front - (front - back) * 0.18;
  fd.visible = !!o.frontScreen;
  const bl = blade(g, wid, front, { color: o.blade ?? 0x1f5fd0, angle: o.angle ?? 0.1, scale: 0.85 });
  const beacon = new THREE.PointLight(0x3fd0ff, 0, 10, 1.8); beacon.position.set(0, roofY + 0.8, cabZ); g.add(beacon);
  g.userData = { front, back, wid, top, roofY, cabZ, screens: scr, blade: bl,
    show(txt) { scr.forEach(d => d.show(txt)); beacon.color.set(/ERR/.test(txt) ? 0xff2a1a : 0x3fd0ff); },
    tick(t) { dome.rotation.y = t * 6; const err = scr[0].userData.err; beacon.intensity = err ? (Math.sin(t * 9) > 0 ? 9 : 1.5) : 2; } };
  g.userData.show(o.text || 'AUTO');
  return g;
}
// emergency light bar + flashing red/white/blue point lights on a vehicle group (front along +z): returns tick(t)
export function flashers(g, o = {}) {
  const sp = g.position.clone(), sr = g.rotation.clone(), par = g.parent; if (par) par.remove(g); g.position.set(0, 0, 0); g.rotation.set(0, 0, 0); g.updateMatrixWorld(true);
  const bb = new THREE.Box3().setFromObject(g, true); g.position.copy(sp); g.rotation.copy(sr); if (par) par.add(g);
  const top = o.y ?? bb.max.y, w = bb.max.x - bb.min.x, fz = o.z ?? bb.max.z - 0.4, rz = bb.min.z + 0.3, L = [];
  const cols = o.colors || [0xff1a1a, 0xffffff, 0xff1a1a, 0x2a6aff];
  const spots = [[-w * 0.38, top, fz], [w * 0.38, top, fz], [-w * 0.38, top, rz], [w * 0.38, top, rz], ...(o.extra || [])];
  spots.forEach(([x, y, z], i) => { const col = cols[i % cols.length];
    const mesh = new THREE.Mesh(new THREE.BoxGeometry(0.28, 0.14, 0.16), new THREE.MeshBasicMaterial({ color: col, toneMapped: false })); mesh.position.set(x, y - 0.02, z); mesh.visible = o.meshes !== false; g.add(mesh);
    const pl = new THREE.PointLight(col, 0, o.range ?? 14, 1.6); pl.position.set(x * 1.3, y + 0.3, z); g.add(pl); L.push([mesh, pl, i, col]); });
  return t => L.forEach(([m, pl, i]) => { const on = Math.sin(t * 13 + (i % 2) * PI) > 0; pl.intensity = on ? (o.k ?? 26) : 0; m.material.color.setScalar(0).set(on ? L[i][3] : 0x220000); });
}
// a tow chain from a to b (world points), sagging; o.links per metre
export function chain(scene, a, b, o = {}) {
  const g = new THREE.Group(), d = b.clone().sub(a), n = Math.max(4, Math.round(d.length() * (o.per ?? 9))), mat = new THREE.MeshStandardMaterial({ color: o.color ?? 0x8a8d92, roughness: 0.35, metalness: 0.9, emissive: o.glow ?? 0x000000 });
  const k = o.size ?? 1, geo = new THREE.TorusGeometry(0.05 * k, 0.014 * k, 6, 12);   // o.size: link scale (2 = a heavy tow chain)
  for (let i = 0; i <= n; i++) { const u = i / n, p = a.clone().lerp(b, u); p.y -= (o.sag ?? 0.25) * 4 * u * (1 - u);
    const l = new THREE.Mesh(geo, mat); l.position.copy(p); l.lookAt(b.x, p.y, b.z); l.rotateY(PI / 2); if (i % 2) l.rotateX(PI / 2); l.scale.set(1.5, 1, 1); l.castShadow = true; g.add(l); }
  scene.add(g); return g;
}
// a tree from the library (tree_fall: autumn leaves; bare: the leaf cards dropped = a winter tree), with snow on it if o.snow
export async function tree(scene, x, z, o = {}) {
  const t = await model('tree_fall', { len: o.len ?? 6, drop: o.bare ? 'Material_0' : undefined, cutout: 0.5 }); t.position.set(x, o.y ?? 0.12, z); t.rotation.y = o.ry ?? 0;
  if (o.tint) t.traverse(m => { if (m.isMesh) { m.material = m.material.clone(); m.material.color.multiply(new THREE.Color(o.tint)); } });
  scene.add(t); return t;
}
// a sky dome from colour stops (top -> horizon); kind presets: day, sunrise
export function skyDome(scene, o = {}) {
  const P = { day: ['#3a7bd5', '#7fb3ea', '#cfe3f5'], sunrise: ['#33508f', '#e88f6a', '#ffd39a'] }[o.kind || 'day'], [a, b, c2] = o.stops || P;
  const c = document.createElement('canvas'); c.width = 16; c.height = 512; const g = c.getContext('2d'), gr = g.createLinearGradient(0, 0, 0, 512);
  gr.addColorStop(0, a); gr.addColorStop(0.32, b); gr.addColorStop(0.5, c2); gr.addColorStop(1, c2); g.fillStyle = gr; g.fillRect(0, 0, 16, 512);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  const m = new THREE.Mesh(new THREE.SphereGeometry(600, 32, 16), new THREE.MeshBasicMaterial({ map: t, side: THREE.BackSide, fog: false, toneMapped: false })); scene.add(m);
  if (o.sun) { const s = new THREE.Mesh(new THREE.CircleGeometry(o.sun[3] || 14, 32), new THREE.MeshBasicMaterial({ color: o.sun[4] ?? 0xfff2c8, fog: false, toneMapped: false })); s.position.set(o.sun[0], o.sun[1], o.sun[2]); s.lookAt(0, 0, 0); scene.add(s); }
  return m;
}
// a sun (directional, soft shadows over the box around `at`)
export function sun(scene, col, k, dir, at = V(), box = 20) {
  const s = new THREE.DirectionalLight(col, k); s.position.copy(at).add(dir); s.target.position.copy(at); s.castShadow = true; s.shadow.mapSize.set(2048, 2048);
  Object.assign(s.shadow.camera, { left: -box, right: box, top: box, bottom: -box, near: 1, far: 200 }); s.shadow.bias = -0.0004; s.shadow.normalBias = 0.03; s.shadow.radius = 4;
  scene.add(s, s.target); return s;
}
// a canvas-drawn flat sign / poster / chart (always fully readable: draw(g, w, h) fills the canvas); o: {px (pixels per metre), lit}
export function panel(w, h, draw, o = {}) {
  const px = o.px ?? 400, c = document.createElement('canvas'); c.width = Math.round(w * px); c.height = Math.round(h * px); draw(c.getContext('2d'), c.width, c.height);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), o.lit ? new THREE.MeshBasicMaterial({ map: t, toneMapped: false, transparent: !!o.transparent }) : new THREE.MeshStandardMaterial({ map: t, roughness: 0.8, transparent: !!o.transparent, alphaTest: o.transparent ? 0.1 : 0 }));
  m.receiveShadow = true; return m;
}
// a room shell (interiors): floor + three walls + ceiling, PBR; o: {w, d, h, wall, floor, wallTint}
export function room(scene, o = {}) {
  const w = o.w || 8, d = o.d || 6, h = o.h || 3, g = new THREE.Group();
  g.add(plane(w, d, pbr(o.floor || 'wood_floor', { rep: [w / 2, d / 2], rough: 0.6, color: o.floorTint ?? 0xffffff })));
  const wm = pbr(o.wall || 'plaster_wall', { rep: [w / 3, h / 3], color: o.wallTint ?? 0xffffff });
  const back = new THREE.Mesh(uv2(new THREE.PlaneGeometry(w, h)), wm); back.position.set(0, h / 2, -d / 2); back.receiveShadow = true; g.add(back);
  for (const s of [-1, 1]) { const sw = new THREE.Mesh(uv2(new THREE.PlaneGeometry(d, h)), wm); sw.rotation.y = -s * PI / 2; sw.position.set(s * w / 2, h / 2, 0); sw.receiveShadow = true; g.add(sw); }
  const ceil = new THREE.Mesh(new THREE.PlaneGeometry(w, d), new THREE.MeshStandardMaterial({ color: o.ceil ?? 0xf2efe8, roughness: 0.9 })); ceil.rotation.x = PI / 2; ceil.position.y = h; g.add(ceil);
  const skirt = new THREE.MeshStandardMaterial({ color: o.trim ?? 0xf4f1ea, roughness: 0.5 });
  const sk = box(w, 0.12, 0.03, skirt); sk.position.set(0, 0.06, -d / 2 + 0.015); g.add(sk);
  scene.add(g); return g;
}
export async function prop(scene, id, x, y, z, o = {}) {   // a library prop at real size (o.len = longest side) or its native size (o.scale)
  const m = await model(id, { len: o.len }); if (o.scale) m.scale.setScalar(o.scale); m.position.set(x, y, z); m.rotation.y = o.ry ?? 0; scene.add(m); return m;
}
// an approved 2D stickman card (simple/stickfig.js) standing in a 3D set; o: {ch, x, y, z, h, pose, expr, face, view, crop, cam}
// o.prop: 'phone' (held in the near hand, screen out), 'phoneEar' (near hand up at the ear), 'mug' (steaming), 'point' (near arm out)
export function card(scene, o) {
  const cw = 640, chh = 1024, c = document.createElement('canvas'); c.width = cw; c.height = chh; const g = c.getContext('2d');
  if (o.crop) { g.beginPath(); g.rect(0, 0, cw, chh * o.crop); g.clip(); }
  const F = window.StickFig, base = { x: cw / 2, y: 980, H: 860, ch: o.ch, expr: o.expr || 'neutral', face: o.face || 1, view: o.view || 'front', shadow: false };
  let pose = o.pose || 'stand'; pose = typeof pose === 'string' ? { ...F.POSES?.[pose] } : { ...pose };
  if (!pose.armN) pose = { lean: 0, armN: [10, 4], armF: [-8, -3], legN: [6, 1], legF: [-6, -1], ...pose };
  const side = (o.view || 'front') === 'front' ? 1 : (o.face || 1);
  if (o.prop === 'phoneEar') { const J = F.fig(null, { ...base, pose }); pose.armN = { to: [J.head[0] + side * J.r * 0.95, J.head[1] + J.r * 0.25] }; }
  if (o.prop === 'point') pose.armN = [100, 96];
  if (o.point) { if (o.propHand === 'F') pose.armN = [98, 92]; else pose.armF = [-96, -92]; }   // the free arm points out
  const J = F.fig(g, { ...base, pose }), hand = o.propHand === 'F' ? J.handF : J.handN, hx = hand[0], hy = hand[1], u = J.H;
  if (o.prop === 'phone' || o.prop === 'phoneEar') {   // a dark phone with a lit screen
    g.save(); g.translate(hx + side * u * 0.01, hy - u * 0.035); if (o.prop === 'phoneEar') g.rotate(side * -0.25);
    g.fillStyle = '#16181c'; g.beginPath(); g.roundRect(-u * 0.025, -u * 0.05, u * 0.05, u * 0.1, u * 0.008); g.fill();
    g.fillStyle = '#7fc8ff'; g.fillRect(-u * 0.019, -u * 0.042, u * 0.038, u * 0.08); g.restore(); }
  if (o.prop === 'mug') {   // a red mug with steam
    g.save(); g.translate(hx + side * u * 0.03, hy - u * 0.01); g.lineWidth = u * 0.009; g.strokeStyle = '#16181c';
    g.fillStyle = '#c8322a'; g.beginPath(); g.roundRect(-u * 0.032, -u * 0.06, u * 0.064, u * 0.07, u * 0.008); g.fill(); g.stroke();
    g.beginPath(); g.arc(side * u * 0.04, -u * 0.025, u * 0.017, -1.3, 1.3); if (side < 0) { g.beginPath(); g.arc(-u * 0.04, -u * 0.025, u * 0.017, PI - 1.3, PI + 1.3); } g.stroke();
    g.strokeStyle = 'rgba(255,255,255,0.85)'; g.lineWidth = u * 0.006; for (const dx of [-0.012, 0.012]) { g.beginPath(); g.moveTo(dx * u, -u * 0.07);
      g.bezierCurveTo(dx * u + u * 0.015, -u * 0.09, dx * u - u * 0.015, -u * 0.11, dx * u, -u * 0.13); g.stroke(); } g.restore(); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  const hh = (o.h || 1.75) * chh / 860, ww = hh * cw / chh;
  const m = new THREE.Mesh(new THREE.PlaneGeometry(ww, hh), new THREE.MeshBasicMaterial({ map: t, transparent: true, alphaTest: 0.35, color: o.tint ?? 0xffffff, toneMapped: false, side: THREE.DoubleSide, fog: o.fog ?? false }));
  m.position.set(o.x, (o.y || 0) + hh / 2 - hh * 44 / chh, o.z); if (o.cam) m.rotation.y = Math.atan2(o.cam.position.x - o.x, o.cam.position.z - o.z); if (o.ry != null) m.rotation.y = o.ry;
  m.renderOrder = 3; scene.add(m);
  if (o.shadow !== false && !o.crop) contactShadow(scene, o.x, o.z, 0.9, 0.5, 0, 0.55).position.y = (o.y || 0) + 0.02;
  return m;
}
// seat a card in a vehicle's cab (vehicle.userData.seat, local coords), facing the camera; o: card options (h, crop, expr ...)
export function seat(veh, cam, o = {}) {
  veh.updateMatrixWorld(true); const s = (o.at || veh.userData.seat).clone(), w = veh.localToWorld(s.clone());
  const m = card(veh, { ch: OUTFIT.driver, h: 1.7, crop: 0.6, shadow: false, ...o, x: s.x, y: s.y, z: s.z });
  m.rotation.y = Math.atan2(cam.position.x - w.x, cam.position.z - w.z) - veh.rotation.y; return m;
}
export const OUTFIT = {
  driver: { name: 'DRIVER', h: 1.0, hr: 1.05, shirt: '#e8742c', body: 'bean', vest: '#d7f04a', under: '#e8742c', hat: 'cap', hatCol: '#e8742c', hatBadge: '#ffffff', mous: true, hair: 'none' },
  mayor: { name: 'MAYOR', h: 1.08, hr: 1.0, shirt: '#2c3e70', body: 'bean', badge: '#e0b43a', hair: 'tuft', glasses: true },
};
