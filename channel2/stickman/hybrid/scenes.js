// "The Robot That Replaced Him" (snowplough v11) shots on the realistic licensed-asset sets (pro.js, owner 2026-12-15):
// PBR materials, HDRI light, library vehicles, the approved 2D stickman cards. render.mjs drives window.shot(name, o)
// (async: builds the set once per shot) + window.frame(t, dur, cap, tag) per frame. Scene names are kept from v1.
// o.view picks a framing inside a set; o.cam [[pos], [look], fov] still overrides it.
import { THREE, V, PI, createStage } from '/lab/threejs/engine/core.js';
import * as P from './pro.js';

const q = new URLSearchParams(location.search), W = +q.get('w') || 1080, H = +q.get('h') || 1920;
const S = createStage(W, H), { scene, camera, composer, renderer, bloom, grade } = S;
let TICK = [], CAM = null, CAMO = null;
const cam = (p, look, fov = 50) => { if (CAMO) [p, look, fov] = [V(...CAMO[0]), V(...CAMO[1]), CAMO[2] ?? fov];
  CAM = { p: p.clone(), l: look.clone(), f: fov }; camera.fov = fov; camera.near = 0.05; camera.far = 1500; camera.position.copy(p); camera.lookAt(look); camera.updateProjectionMatrix(); };
const add = (o, x, y, z, ry = 0) => { o.position.set(x, y, z); o.rotation.y = ry; scene.add(o); return o; };
const veh = async (id, x, z, ry, len) => { const m = await P.model(id, { len, align: true }); add(m, x, 0, z, ry);
  const b = new THREE.Box3().setFromObject(m, true), sz = b.getSize(V()); P.contactShadow(scene, x, z, sz.x * 1.15, sz.z * 1.1, 0, 0.8); return m; };
const shadowUnder = (m, k = 0.8) => { const b = new THREE.Box3().setFromObject(m, true), c = b.getCenter(V()), sz = b.getSize(V()); return P.contactShadow(scene, c.x, c.z, sz.x * 1.1, sz.z * 1.05, 0, k); };

// ---------- light rigs ----------
async function night(o = {}) {
  renderer.toneMappingExposure = o.exp ?? 1.0; bloom.strength = 0.4; bloom.threshold = 0.8; grade.uniforms.vig.value = 0.42;
  P.nightSky(scene, { density: o.fog ?? 0.022 }); await P.hdri(renderer, scene, 'hdri_night_street', { k: o.env ?? 0.35 });
  scene.add(new THREE.HemisphereLight(0x3a4a70, 0x101218, o.hemi ?? 0.45));
  const moon = new THREE.DirectionalLight(0x8fa8d8, 0.4); moon.position.set(-20, 30, -40); scene.add(moon);
}
async function day(kind, o = {}) {
  renderer.toneMappingExposure = o.exp ?? 1.0; bloom.strength = 0.2; bloom.threshold = 0.9; grade.uniforms.vig.value = 0.3;
  await P.hdri(renderer, scene, kind === 'sunrise' ? 'hdri_sunrise' : 'hdri_snow_day', { k: o.env ?? 0.8 });
  P.skyDome(scene, { kind, sun: o.sunDisc }); scene.fog = new THREE.Fog(o.fogCol ?? (kind === 'sunrise' ? 0xf0c8a8 : 0xcfe0ee), 40, 220);
  return P.sun(scene, kind === 'sunrise' ? 0xffc890 : 0xfff2dc, o.k ?? (kind === 'sunrise' ? 2.4 : 2.8), o.dir || (kind === 'sunrise' ? V(-30, 9, -22) : V(25, 40, 18)), o.at || V(), o.box ?? 22);
}

// ---------- the main crossroads (night): main street along z, cross street along x ----------
async function crossroads(o = {}) {
  const road = { road: 'snow_ground', roadTint: 0xe8edf5 };   // unploughed: the robot froze, so the roads stay white
  P.street(scene, { len: 170, wid: 10, gap: [-6.5, 6.5], seed: 3, ...road });
  P.street(scene, { len: 170, wid: 10, gap: [-6.5, 6.5], rot: PI / 2, seed: 8, ...road });
  const lit = o.lit ?? [0, 1, 2, 3];
  for (const [i, [x, z, f, wood, col]] of [[-14, -15, 1, 1, 0xc9d3dc], [14, -17, -1, 0, 0xffffff], [-14, 15, 1, 0, 0xffffff], [14, 16, -1, 1, 0xb9c6b0],
    [-14, 31, 1, 1, 0xe0d6c4], [14, 33, -1, 0, 0xffffff], [-14, -31, 1, 0, 0xffffff], [14, -33, -1, 1, 0xc9d3dc]].entries())
    if (!(o.skipHouses || []).includes(i)) P.house(scene, x, z, { face: f, wood: !!wood, color: col, lit: lit.includes(i) ? undefined : false });
  for (const [x, z, s] of [[-6.6, -8, 1], [6.6, 8, -1], [6.6, -8, -1], [-6.6, 8, 1], [-6.6, 26, 1], [6.6, -26, -1]].filter((_, i) => !(o.skipLamps || []).includes(i))) P.lamp(scene, x, z, { side: s, shadow: Math.abs(z) < 10, color: 0xfff0e2, k: 95 });
  for (const [x, z] of [[-24, -9], [22, -12], [-30, 10], [36, 15]]) await P.tree(scene, x, z, { bare: true, len: 7, ry: x, tint: 0x8a8580 });
}
async function robotAt(x, z, ry, text = 'ERROR', o = {}) {
  const r = await P.robotPlough({ text, ...o }); add(r, x, 0, z, ry); shadowUnder(r, 0.85); TICK.push(t => r.userData.tick(t)); return r;
}
async function ambulance(x, z, ry, o = {}) {
  const a = await veh('veh_ambulance_us', x, z, ry, 6.6); const fl = P.flashers(a, { k: o.k ?? 8, range: 9, meshes: false, colors: [0xff1a1a, 0x2a6aff] }); TICK.push(fl);
  if (o.lights !== false) P.headlights(a, a, V(0, 0.9, 3.3), { k: 60, half: 0.7, dir: V(0, -1.6, 20), lateral: 'x' });
  return a;
}
const blizzard = (n = 3200, sp = 16, wind = [-3.5, 0], at) => { const a = P.snow(scene, camera, n, sp, { fall: 2.6, wind, at, size: 0.1 }), b = P.snow(scene, camera, 1500, 45, { fall: 2.2, wind, at, seed: 5 }); TICK.push(a.tick, b.tick); };

// ---------- scenes ----------
const SCENES = {
  // the frozen robot at the crossroads, the queue behind it (hook, back doors, midnight, 3 a.m.)
  async overhead(o = {}) {
    const v = o.view || 'hook';
    if (v === 'hook') cam(V(-2.0, 2.4, 26), V(0.9, 1.8, 4), 46);
    if (v === 'doors') cam(V(o.cx ?? 4.3, o.cy ?? 2.3, o.cz ?? 19.4), V(2.4, o.ly ?? 1.0, 13.8), 46);
    if (v === 'wide') cam(V(8, 8.5, 27), V(0.5, 1, 5), 46);
    if (v === '3am') cam(V(7.8, 1.6, 21), V(-0.8, 2.0, 4), 44);
    await night(); await crossroads();
    await robotAt(0, 0, PI / 2 - 0.22);
    const amb = v !== 'wide';
    if (amb) await ambulance(2.4, 10.6, PI);
    await veh('veh_citybus', 2.4, amb ? 26 : 11.5, PI, 12);
    await veh('veh_citybus', 15.5, -2.4, -PI / 2, 12);
    if (v === 'wide') { await veh('veh_taxi', 2.4, 22, PI, 4.6); await veh('veh_school_bus', 2.4, 31, PI, 11); }
    else await veh('veh_taxi', 2.4, 34.5, PI, 4.6);
    blizzard(3200, 16, [-3, 0]);
  },
  // the first blizzard: the robot drives up the main street (drive), then freezes sideways at the crossroads (freeze)
  async blizzard(o = {}) {
    const v = o.view || 'drive';
    if (v === 'drive') cam(V(3.4, 1.8, 3), V(-1.6, 1.7, -12), 46); else cam(V(6, 2.2, 12.5), V(0, 1.7, 0), 44);
    await night({ fog: 0.03, exp: 1.25, hemi: 0.6 }); await crossroads();
    if (v === 'drive') { const r = await robotAt(-2.4, -15, 0, 'AUTO'); P.headlights(r, r, V(0, 1.0, r.userData.front), { k: 90, dir: V(0, -1.6, 20), lateral: 'x' });
      TICK.push(t => { r.position.z = -15 + t * 2.4; }); }
    else { const r = await robotAt(-1.2, -1.5, 0, 'AUTO');
      TICK.push((t, d) => { const u = Math.min(1, t / (d * 0.4)), e = u * u * (3 - 2 * u); r.rotation.y = e * (PI / 2 - 0.22); r.position.set(-1.2 + e * 1.2, 0, -1.5 + e * 1.5);
        r.userData.show(t > d * 0.45 ? 'ERROR' : 'AUTO'); }); }
    blizzard(9000, 12, [-6, 0]);
    if (o.shake) TICK.push(t => { camera.position.x += Math.sin(t * 23) * 0.03; camera.position.y += Math.sin(t * 31) * 0.02; });
  },
  // outside at 3 a.m.: the mayor on the pavement in the blizzard, on the phone, nodding yes; the jam behind him
  async buried(o = {}) {
    cam(V(9.8, 1.55, 16.2), V(6.2, 1.45, 8.6), 42);
    await night({ hemi: 0.55 }); await crossroads({ skipLamps: [1] });
    await robotAt(0, 0, PI / 2 - 0.22); await ambulance(2.4, 10.6, PI);
    P.card(scene, { ch: P.OUTFIT.mayor, x: 7.6, y: 0.15, z: 11.5, h: 1.75, expr: o.expr || 'happy', prop: 'phoneEar', cam: camera, tint: 0xe4e8f4 });
    blizzard(2600, 10, [-2.5, 0]);
  },
  // the tow (night): the old plough drags the frozen robot off the crossroads on a chain; the ambulance drives through
  // dawn: the last street at sunrise, the old plough clearing it, snow banks, the town open
  async plough(o = {}) {
    if (o.dawn) return dawnStreet(o);
    // side-on: the tow line along the cross street (z = -2.4), the robot's ERROR board facing the camera
    cam(V(o.cx ?? 8.6, o.cy ?? 2.6, o.cz ?? 15.4), V(o.lx ?? 8.6, 1.6, -2.4), o.cf ?? 66);
    await night({ hemi: 0.75, exp: 1.35 }); await crossroads({ skipLamps: [1], skipHouses: [3] });
    const fill = new THREE.DirectionalLight(0xc8d4ff, 0.9); fill.position.set(8, 6, 20); fill.target.position.set(8, 0, -2.4); scene.add(fill, fill.target);
    const r = await robotAt(6.0, -2.4, PI / 2); const t0 = r.position.x;
    const gapX = 6.0 + r.userData.front + (o.gap ?? 2.3) + 4.1; const pl = await P.plowTruck(); add(pl, gapX, 0, -2.4, PI / 2); const sh = shadowUnder(pl, 0.85);
    P.seat(pl, camera, { expr: 'happy', face: 1, view: 'side' });
    P.headlights(pl, pl, V(0, 1.3, pl.userData.front), { half: 0.85, dir: V(0, -2.2, 20), lateral: 'x' });
    const tail = V(pl.position.x - 4.1 - 0.35, 0.8, -2.4), nose = V(6.0 + r.userData.front + 0.75, 0.75, -2.4), ch = P.chain(scene, nose, tail, { sag: 0.18, size: 2.4, color: 0xe4e8ee, glow: 0x3a3c40 });
    const work = new THREE.PointLight(0xfff2e0, 14, 8, 1.6); work.position.set(tail.x + 0.6, 2.4, -1.4); ch.add(work);   // the plough's rear work lamp on the hitch
    const steel = new THREE.MeshStandardMaterial({ color: 0x2a2c30, roughness: 0.5, metalness: 0.7 }), hook = new THREE.MeshStandardMaterial({ color: 0xffc21a, roughness: 0.4, metalness: 0.4 });
    const hitch = new THREE.Mesh(new THREE.BoxGeometry(0.6, 0.18, 0.3), steel); hitch.position.set(tail.x + 0.25, 0.8, -2.4); ch.add(hitch);   // the plough's rear hitch
    const eye = new THREE.Mesh(new THREE.TorusGeometry(0.12, 0.035, 8, 16), hook); eye.position.set(nose.x - 0.05, 0.75, -2.4); eye.rotation.y = PI / 2; ch.add(eye);   // the robot's yellow tow eye
    // the ambulance, lights on, passes in front of the tow in the near lane (view 'pass'); out of shot otherwise
    const amb = await ambulance(40, 2.6, -PI / 2);
    TICK.push((t, d) => { const dx = t * 1.1, u = Math.min(1, t / Math.max(d, 0.01)); r.position.x = t0 + dx; pl.position.x = gapX + dx; ch.position.x = dx; sh.position.x = pl.position.x;
      amb.position.x = o.view === 'pass' ? 24 - u * 30 : 60; });
    blizzard(2000, 14, [-1.5, 0]);
  },
  // sunny autumn (flashback): the shiny new robot plough on a test drive down a straight street
  async october(o = {}) {
    cam(V(5.2, 1.45, 9), V(-1.2, 1.7, -8), 46);
    await day('day', { at: V(0, 0, -4), box: 26 });
    P.street(scene, { len: 170, wid: 9, snow: false, road: 'road_asphalt' });
    for (const [i, z] of [-34, -18, -2, 14].entries()) { P.house(scene, -13.5, z, { face: 1, wood: i % 2 === 0, color: [0xd8d2c4, 0xffffff][i % 2], lit: false });
      P.house(scene, 13.5, z - 8, { face: -1, wood: i % 2 === 1, color: [0xffffff, 0xc9d3dc][i % 2], lit: false }); }
    for (const z of [-30, -14, 2, 18]) { await P.tree(scene, -8.2, z, { len: 6.5, ry: z }); await P.tree(scene, 8.2, z - 6, { len: 6.5, ry: -z }); }
    leaves(-4.5, 4.5, -40, 20, 420);
    const r = await robotAt(-2.2, -14, 0, 'AUTO');
    TICK.push(t => { r.position.z = -14 + t * 2.4; });
  },
  // the mayor's office (autumn): ROBOT PLOUGH $500,000 poster, SNOW BUDGET chart; the driver leaves, the mayor beams
  async office(o = {}) {
    const v = o.view || 'room';
    if (v === 'room') cam(V(0.15, 1.5, 3.6), V(-0.05, 1.5, -3), 58); else cam(V(2.65, 1.6, 0.55), V(2.65, 1.6, -3), 44);
    renderer.toneMappingExposure = 1.0; bloom.strength = 0.15; bloom.threshold = 0.92; grade.uniforms.vig.value = 0.32;
    scene.background = new THREE.Color(0x202020); await P.hdri(renderer, scene, 'hdri_overcast', { k: 0.55 });
    P.room(scene, { w: 7, d: 6, h: 3.2, wallTint: 0xdfe6d6 });
    const win = P.panel(1.5, 1.7, (g, w, h) => { const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, '#7fb2e6'); gr.addColorStop(0.6, '#d6e8f6'); g.fillStyle = gr; g.fillRect(0, 0, w, h);
      for (let i = 0; i < 7; i++) { g.fillStyle = ['#d9822b', '#c0392b', '#e0b43a'][i % 3]; g.beginPath(); g.arc(i * w / 6, h * 0.82, w * 0.12, 0, 7); g.fill(); }
      g.fillStyle = '#7a8a6a'; g.fillRect(0, h * 0.9, w, h); g.strokeStyle = '#f4f1ea'; g.lineWidth = w * 0.05; g.strokeRect(0, 0, w, h); g.beginPath(); g.moveTo(w / 2, 0); g.lineTo(w / 2, h); g.moveTo(0, h * 0.45); g.lineTo(w, h * 0.45); g.stroke(); }, { lit: true, px: 200 });
    win.rotation.y = PI / 2; win.position.set(-3.48, 1.7, -1.2); scene.add(win);
    const s = P.sun(scene, 0xffe6c0, 2.2, V(-8, 6, 3), V(0, 0, -1.5), 6); scene.add(new THREE.HemisphereLight(0xfff4e6, 0x6a5040, 0.5));
    const fill = new THREE.PointLight(0xfff0dc, 6, 9, 1.4); fill.position.set(0.5, 2.8, 1.5); scene.add(fill);
    const poster = P.panel(1.1, 1.5, (g, w, h) => { g.fillStyle = '#1f4fa8'; g.fillRect(0, 0, w, h); g.fillStyle = '#ffffff'; g.textAlign = 'center';
      g.font = `900 ${w * 0.16}px Inter, sans-serif`; g.fillText('ROBOT', w / 2, h * 0.14); g.fillText('PLOUGH', w / 2, h * 0.255);
      g.fillStyle = '#eef2f6'; g.fillRect(w * 0.16, h * 0.36, w * 0.56, h * 0.17); g.fillStyle = '#2d6fd6'; g.fillRect(w * 0.66, h * 0.42, w * 0.16, h * 0.13); g.fillRect(w * 0.08, h * 0.5, w * 0.12, h * 0.04);
      g.fillStyle = '#16181c'; for (const x of [0.28, 0.6]) { g.beginPath(); g.arc(w * x, h * 0.55, w * 0.07, 0, 7); g.fill(); }
      g.fillStyle = '#3fd0ff'; g.fillRect(w * 0.4, h * 0.335, w * 0.1, h * 0.03);
      g.fillStyle = '#ffd21f'; g.font = `900 ${w * 0.17}px Inter, sans-serif`; g.fillText('$500,000', w / 2, h * 0.76);
      g.fillStyle = '#ffffff'; g.font = `800 ${w * 0.075}px Inter, sans-serif`; g.fillText('NO WAGES', w / 2, h * 0.86); g.fillText('NO SICK DAYS', w / 2, h * 0.94); }, { px: 500 });
    poster.position.set(-1.1, 1.72, -2.98); scene.add(poster);
    const chart = P.panel(1.3, 0.95, (g, w, h) => { g.fillStyle = '#fbf7ec'; g.fillRect(0, 0, w, h); g.strokeStyle = '#333'; g.lineWidth = w * 0.012; g.strokeRect(w * 0.01, w * 0.01, w * 0.98, h - w * 0.02);
      g.fillStyle = '#222'; g.textAlign = 'center'; g.font = `900 ${w * 0.085}px Inter, sans-serif`; g.fillText('SNOW BUDGET', w / 2, h * 0.16);
      [0.5, 0.52, 0.49, 0.51, 0.16].forEach((k, i) => { g.fillStyle = i === 4 ? '#d94040' : '#4a9a55'; g.fillRect(w * (0.1 + i * 0.17), h * (0.92 - k), w * 0.11, h * k); });
      g.strokeStyle = '#333'; g.lineWidth = w * 0.006; g.beginPath(); g.moveTo(w * 0.06, h * 0.92); g.lineTo(w * 0.95, h * 0.92); g.stroke();
      g.fillStyle = '#d94040'; g.font = `900 ${w * 0.08}px Inter, sans-serif`; g.textAlign = 'right'; g.fillText('-$40,000/yr', w * 0.95, h * 0.3); }, { px: 500 });
    chart.position.set(2.65, 1.62, -2.98); scene.add(chart);
    const desk = await P.prop(scene, 'ph_woodentable_01', 0.85, 0, -1.75, { len: 1.6 });
    await P.prop(scene, 'ph_desk_lamp_arm_01', 1.35, desk.position.y + new THREE.Box3().setFromObject(desk).max.y, -1.85, { len: 0.45, ry: -0.6 });
    await P.prop(scene, 'ph_calathea_orbifolia_01', -2.9, 0, -2.5, { len: 0.8 });
    await P.prop(scene, 'ph_armchair_01', 1.0, 0, -2.6, { len: 0.9, ry: 0 });
    const top = new THREE.Box3().setFromObject(desk).max.y;
    const nm = P.panel(0.5, 0.12, (g, w, h) => { g.fillStyle = '#d9c27a'; g.fillRect(0, 0, w, h); g.fillStyle = '#3a2a10'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.font = `800 ${h * 0.6}px Inter, sans-serif`; g.fillText('MAYOR', w / 2, h / 2); });
    nm.position.set(0.6, top + 0.07, -1.25); nm.rotation.x = -0.25; scene.add(nm);
    P.card(scene, { ch: P.OUTFIT.mayor, x: 1.05, z: -2.25, h: 1.75, expr: 'happy', cam: camera, shadow: false });
    P.card(scene, { ch: P.OUTFIT.driver, x: 0.0, z: -0.9, h: 1.75, pose: 'walk', expr: 'sad', face: -1, view: 'side', cam: camera });
  },
  // 3 a.m., his dark bedroom (readable): the phone buzzes on the nightstand (MAYOR calling); up: he answers, smiling
  async bedside(o = {}) {
    if (o.up) cam(V(-0.35, 1.25, 1.75), V(-0.05, 1.05, -0.9), 46); else cam(V(-0.6, 1.55, 2.6), V(-0.25, 0.85, -1.0), 52);
    renderer.toneMappingExposure = 1.15; bloom.strength = 0.45; bloom.threshold = 0.7; grade.uniforms.vig.value = 0.45;
    scene.background = new THREE.Color(0x05070e); await P.hdri(renderer, scene, 'hdri_night_street', { k: 0.25 });
    P.room(scene, { w: 5.5, d: 4.4, h: 2.6, wallTint: 0x8a9ac0, floorTint: 0x9a8a80, ceil: 0x3a4058 });
    scene.add(new THREE.HemisphereLight(0x7088c8, 0x1a1a28, 0.7));
    const win = P.panel(1.1, 1.2, (g, w, h) => { g.fillStyle = '#1b2c5c'; g.fillRect(0, 0, w, h); g.fillStyle = '#dfe8ff'; for (let i = 0; i < 260; i++) g.fillRect((i * 53) % w, (i * 97) % h, 2.5, 2.5);
      g.fillStyle = '#c8d4f0'; g.fillRect(0, h * 0.84, w, h); g.strokeStyle = '#e8e4dc'; g.lineWidth = w * 0.06; g.strokeRect(0, 0, w, h); g.beginPath(); g.moveTo(w / 2, 0); g.lineTo(w / 2, h); g.stroke(); }, { lit: true, px: 200 });
    win.position.set(1.4, 1.55, -2.18); scene.add(win);
    const moon = new THREE.SpotLight(0xa8bcff, 40, 12, 0.6, 0.6, 1.2); moon.position.set(1.6, 2.4, -2.6); moon.target.position.set(0.3, 0.4, 0.4); moon.castShadow = true; scene.add(moon, moon.target);
    const bed = await P.prop(scene, 'ph_gothicbed_01', 0.65, 0, -0.95, { len: 2.3, ry: PI / 2 });
    const bb = new THREE.Box3().setFromObject(bed); bed.position.z += -2.2 - bb.min.z + 0.02;
    const bt = new THREE.Box3().setFromObject(bed), mat = o.mattress ?? 0.62;
    const wood = P.pbr('wood_floor', { rep: [0.6, 0.6], color: 0x9a6a48, rough: 0.6 });
    const ns = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.55, 0.42), wood); ns.position.set(bt.min.x - 0.38, 0.275, -1.75); ns.castShadow = ns.receiveShadow = true; scene.add(ns);
    const clk = P.panel(0.2, 0.09, (g, w, h) => { g.fillStyle = '#0a0a0a'; g.fillRect(0, 0, w, h); g.fillStyle = '#ff3a2a'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.font = `800 ${h * 0.75}px Inter, sans-serif`; g.fillText('3:00', w / 2, h / 2); }, { lit: true });
    clk.position.set(ns.position.x - 0.12, 0.6, -1.58); clk.rotation.y = 0.35; scene.add(clk);
    const phone = new THREE.Group(); phone.position.set(ns.position.x + 0.1, 0.56, -1.62); phone.rotation.set(-0.5, 0.25, 0); phone.scale.setScalar(1.5); scene.add(phone);
    phone.add(new THREE.Mesh(new THREE.BoxGeometry(0.085, 0.165, 0.012), new THREE.MeshStandardMaterial({ color: 0x111111, roughness: 0.3 })));
    const scr = P.panel(0.075, 0.15, (g, w, h) => { const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, '#2a8cff'); gr.addColorStop(1, '#0a3a8a'); g.fillStyle = gr; g.fillRect(0, 0, w, h);
      g.fillStyle = '#fff'; g.textAlign = 'center'; g.font = `900 ${w * 0.22}px Inter, sans-serif`; g.fillText('MAYOR', w / 2, h * 0.3); g.font = `700 ${w * 0.12}px Inter, sans-serif`; g.fillText('calling...', w / 2, h * 0.4);
      g.fillStyle = '#2ecc71'; g.beginPath(); g.arc(w / 2, h * 0.82, w * 0.13, 0, 7); g.fill(); }, { lit: true, px: 2400 });
    scr.position.z = 0.0065; phone.add(scr); phone.position.y += 0.08;
    const gl = new THREE.PointLight(0x6aa8ff, 3, 3, 1.3); gl.position.set(ns.position.x + 0.1, 0.9, -1.4); scene.add(gl);
    phone.visible = false; if (!o.up) gl.position.set(bt.min.x + 0.7, 1.05, (bt.min.z + bt.max.z) / 2 + 0.35);
    if (!o.up) TICK.push(t => { const on = (t % 1.0) < 0.55; phone.position.x = ns.position.x + 0.1 + (on ? Math.sin(t * 90) * 0.006 : 0); gl.intensity = on ? 4 : 2.5; });
    const nx = ns.position.x, nz = ns.position.z;
    if (!o.up) cam(V(nx + 1.5, 1.5, nz + 5.0), V(nx + 0.75, 0.95, nz + 0.1), 50); else cam(V(bt.min.x + 1.65, 1.35, bt.max.z + 4.9), V(bt.min.x + 1.25, 1.0, bt.max.z), 46);
    if (o.up) { phone.visible = false; P.card(scene, { ch: P.OUTFIT.driver, x: bt.min.x + 0.75, y: 0.17, z: bt.max.z + 0.12, h: 1.75, pose: 'sit', expr: 'happy', prop: 'phoneEar', view: 'front', cam: camera, tint: 0xd8e0f6, shadow: false }); }
    else P.card(scene, { ch: P.OUTFIT.driver, x: bt.min.x + 0.55, y: mat - 0.85, z: (bt.min.z + bt.max.z) / 2, h: 1.75, pose: { lean: -3, armN: [40, 100], armF: [-30, -60], legN: [6, 1], legF: [-6, -1] }, expr: 'surprised', view: 'front', crop: 0.62, prop: 'phone', cam: camera, tint: 0xd0daf4, shadow: false });
  },
  // sunrise at his red house: the robot ploughs HIS driveway; still: he stands on the porch with a mug, pointing it on
  async payoff(o = {}) {
    if (o.still) cam(V(-5.5, 1.75, -5.0), V(-4.2, 1.4, 3.0), 54); else cam(V(11, 2.6, 10.5), V(-4, 1.6, 3.6), 46);
    await day('sunrise', { at: V(-4, 0, 3), box: 18, dir: V(14, 9, 26), sunDisc: [200, 30, 520, 18] });
    P.street(scene, { len: 170, wid: 9, x: 9, road: 'road_asphalt_snow', banks: true });
    const h = P.house(scene, -11, 0, { face: 1, wood: true, color: 0xc0392b, porch: true, posts: 'pz', lit: false, door: 0xf2efe6 });
    P.house(scene, -12, -20, { face: 1, wood: false, color: 0xffffff, lit: false }); P.house(scene, -12, 20, { face: 1, wood: true, color: 0xd8d2c4, lit: false });
    await P.tree(scene, -2.5, -10.5, { bare: true, len: 7, tint: 0x8a8580 }); await P.tree(scene, 22, -12, { bare: true, len: 8, tint: 0x8a8580 });
    const dz = 4.7, x0 = -7.5, x1 = 4.3; P.driveway(scene, x0, x1, dz, 3.6);
    const r = await robotAt(o.rx ?? (o.still ? -2.0 : -3.4), dz, PI / 2, 'READY', o.still ? { len: 6.2 } : {}); const rx0 = r.position.x;
    const sheet = new THREE.Mesh(new THREE.PlaneGeometry(1, 3.6), P.pbr('snow_ground', { rep: [1, 1.4] })); sheet.rotation.x = -PI / 2; sheet.position.set(0, 0.15, dz); sheet.receiveShadow = true; scene.add(sheet);
    const pile = new THREE.Mesh(new THREE.SphereGeometry(1, 20, 10, 0, PI * 2, 0, PI / 2), P.pbr('snow_ground', { rep: [1, 1] })); pile.scale.set(0.5, 0.45, 2.0); pile.castShadow = pile.receiveShadow = true; scene.add(pile);
    const upd = x => { const f = x + r.userData.front + 0.65; sheet.scale.x = Math.max(0.01, x1 - f); sheet.position.x = (f + x1) / 2; pile.position.set(f + 0.1, 0.12, dz); };
    upd(rx0); { const spray = P.snow(scene, camera, 900, 1.0, { at: V(0, 0, 0), h: 1.4, fall: 1.4, wind: [1, 4], size: 0.07, color: 0xffffff, seed: 4 });
      TICK.push(t => { r.position.x = rx0 + t * (o.still ? 0.6 : 0.9); upd(r.position.x); spray.position.set(r.position.x + r.userData.front + 0.6, 0.2, dz + 2.2); spray.tick(t); }); }
    const pe = h.userData.porchEdge;
    P.card(scene, { ch: P.OUTFIT.driver, x: pe.x - (o.dx ?? 0.4), y: pe.y, z: pe.z + (o.dz ?? 1.0), h: 1.75, expr: 'happy', prop: 'mug', point: !!o.still, view: 'front', cam: camera });
  },
};
// the dawn street (shot "by sunrise"): the old plough finishing the last street, spray off the blade, banks, sun low
async function dawnStreet(o) {
  cam(V(3.6, 2.1, 23), V(0.9, 1.9, 9), 44);
  await day('sunrise', { at: V(0, 0, 12), box: 24, dir: V(-30, 8, -20), sunDisc: [-300, 26, -480, 20] });
  P.street(scene, { len: 170, wid: 9, seed: 5 });
  for (const [i, z] of [-20, -4, 12, 28, 44].entries()) { P.house(scene, -13.5, z, { face: 1, wood: i % 2 === 0, color: [0xc9d3dc, 0xffffff, 0xe0d6c4][i % 3], lit: false });
    P.house(scene, 13.5, z + 7, { face: -1, wood: i % 2 === 1, color: [0xffffff, 0xb9c6b0][i % 2], lit: false }); }
  for (const z of [-12, 20, 36]) await P.tree(scene, -8.4, z, { bare: true, len: 7, ry: z, tint: 0x8a8580 });
  const pl = await P.plowTruck(); add(pl, 1.9, 0, 4, 0); const sh = shadowUnder(pl, 0.8); P.seat(pl, camera, { expr: 'happy', view: 'front' });
  P.headlights(pl, pl, V(0, 1.3, pl.userData.front), { half: 0.85, k: 60, dir: V(0, -2.2, 20), lateral: 'x' });
  const ahead = new THREE.Mesh(new THREE.PlaneGeometry(8.6, 60), P.pbr('snow_ground', { rep: [3, 20] })); ahead.rotation.x = -PI / 2; ahead.receiveShadow = true; scene.add(ahead);
  const spray = P.snow(scene, camera, 900, 1.2, { at: V(0, 0, 0), h: 1.6, fall: 1.5, wind: [4, 1], size: 0.07, color: 0xffffff, seed: 9 });
  TICK.push(t => { const z = 4 + t * 2.4; pl.position.z = z; sh.position.z = z; const f = z + pl.userData.front + 0.9; ahead.position.set(0, 0.06, f + 30); spray.position.set(5.4, 0.2, f - 0.4); spray.tick(t); });
  TICK.push(P.snow(scene, camera, 700, 30, { fall: 0.8, size: 0.06 }).tick);
}
function leaves(x0, x1, z0, z1, n) {   // autumn leaves on the road and lawns
  const cols = [0xd9822b, 0xc0392b, 0xe0b43a, 0x9a5a2a], r = (i => () => ((i = (i * 9301 + 49297) % 233280) / 233280))(7);
  const geo = new THREE.PlaneGeometry(0.14, 0.09), mats = cols.map(c => new THREE.MeshStandardMaterial({ color: c, roughness: 0.8, side: THREE.DoubleSide }));
  for (let i = 0; i < n; i++) { const l = new THREE.Mesh(geo, mats[i % 4]); l.rotation.set(-PI / 2, 0, r() * 6); const side = r() < 0.5;
    l.position.set(side ? x0 + r() * (x1 - x0) : (r() < 0.5 ? -1 : 1) * (5.5 + r() * 6), side ? 0.012 : 0.135, z0 + r() * (z1 - z0)); l.receiveShadow = true; scene.add(l); }
}

// ---------- captions (heavy white words, black outline, one keyword in yellow) ----------
function caption(c, tag, cy = 0.7) {
  const o = document.getElementById('cap'); o.width = W; o.height = H; const g = o.getContext('2d'); g.clearRect(0, 0, W, H);
  if (!c) c = ['', '', '']; const [a, k, b] = c;
  const fs = Math.round(W * 0.078); g.font = `900 ${fs}px "Inter Display", Inter, sans-serif`; g.textBaseline = 'middle'; g.lineJoin = 'round';
  const lines = [[[a, '#ffffff']], [[k, '#ffd21f'], [b, '#ffffff']].filter(w => w[0])];
  lines.forEach((ln, i) => { const sp = g.measureText(' ').width, tot = ln.reduce((s, w) => s + g.measureText(w[0]).width, 0) + sp * (ln.length - 1); let x = (W - tot) / 2; const y = H * cy + i * fs * 1.12;
    for (const [t, col] of ln) { g.lineWidth = fs * 0.22; g.strokeStyle = '#111'; g.strokeText(t, x, y); g.fillStyle = col; g.fillText(t, x, y); x += g.measureText(t).width + sp; } });
  if (tag) { const f2 = Math.round(W * 0.03); g.font = `700 ${f2}px Inter, sans-serif`; g.fillStyle = 'rgba(0,0,0,0.45)'; const tw = g.measureText(tag).width; g.fillRect(W * 0.04, H * 0.035, tw + f2, f2 * 1.7); g.fillStyle = '#fff'; g.fillText(tag, W * 0.04 + f2 / 2, H * 0.035 + f2 * 0.85); }
}
function clear() {
  while (scene.children.length) scene.remove(scene.children[0]);
  scene.background = null; scene.fog = null; scene.environment = null; TICK = [];
}
// ---------- animated shots (render.mjs): build once per shot, then one call per frame ----------
let SHOT = null;
window.shot = async (name, o = {}) => {
  if (!SCENES[name]) throw new Error('unknown scene: ' + name);
  clear(); await P.catalog(); CAMO = o.cam || null;
  await SCENES[name](o); await P.settle();
  SHOT = { o, c0: { p: CAM.p.clone(), l: CAM.l.clone(), f: CAM.f } }; return true;
};
window.frame = (t, dur, cap, tag) => {
  const { o, c0 } = SHOT, u = Math.min(1, t / Math.max(dur, 0.01)), e = u * u * (3 - 2 * u), mv = o.move || { push: 0.08 };
  const p = c0.p.clone(), l = c0.l.clone(), d = l.clone().sub(p), side = V().crossVectors(d, V(0, 1, 0)).normalize();
  if (mv.push) p.addScaledVector(d, mv.push * e);
  if (mv.pan) { p.addScaledVector(side, mv.pan * e); l.addScaledVector(side, mv.pan * e); }
  if (mv.rise) { p.y += mv.rise * e; }
  if (mv.orbit) { const r = p.clone().sub(l), a = mv.orbit * e; p.set(l.x + r.x * Math.cos(a) - r.z * Math.sin(a), p.y, l.z + r.x * Math.sin(a) + r.z * Math.cos(a)); }
  if (mv.track) { const dir = mv.dir ? V(...mv.dir) : V(1, 0, 0); p.addScaledVector(dir, mv.track * t); l.addScaledVector(dir, mv.track * t); }
  camera.position.copy(p); camera.lookAt(l); camera.fov = c0.f * (1 - (mv.zoom || 0) * e); camera.updateProjectionMatrix();
  for (const f of TICK) f(t, dur);
  grade.uniforms.frame.value = Math.round(t * 30);
  composer.render(); caption(cap, tag, o.capY); return true;
};
// stills.mjs: one scene by name ("scene" or "scene:view"), its middle state
window.SCENE_NAMES = ['overhead', 'blizzard', 'buried', 'plough', 'october', 'office', 'bedside', 'payoff'];
window.renderScene = async (name) => { const [n, view] = name.split(':'); await window.shot(n, view ? { view, dawn: view === 'dawn', up: view === 'up', still: view === 'still' } : {}); return window.frame(1.2, 2.4, null, null); };
// ---------- per-episode sets (studio productions, 2026-12-15): <episode dir>/sets.js exports scenes(ctx) returning
// {name(o = {}) {...}, ...} with the same interface as SCENES above (build the set, call cam(); a shot's o.cam overrides
// it). Reusable set pieces belong in pro.js. Loaded by render.mjs with ?ep=<episode dir relative to the repo>.
const EP = q.get('ep');
if (EP) { const m = await import('/' + EP.replace(/^\/+/, '') + '/sets.js');
  Object.assign(SCENES, m.scenes({ THREE, V, PI, P, S, scene, camera, renderer, composer, bloom, grade, cam, add, veh, shadowUnder,
    night, day, blizzard, tick: f => TICK.push(f) })); }
window.ready = true;
