// ONE still-frame comparison test (owner 2026-12-15): a snowy night street built from the licensed asset library
// (pro.js), the plough from the library when its licensed model is present, else the old kit plough as a stand-in.
import { THREE, V, PI, createStage } from '/lab/threejs/engine/core.js';
import * as P from './pro.js';
import * as KT from './kit.js';
const q = new URLSearchParams(location.search), W = +q.get('w') || 1080, H = +q.get('h') || 1920;
const S = createStage(W, H), { scene, camera, composer, renderer, bloom, grade } = S;
window.SCENE_NAMES = ['street_night'];
window.renderScene = async (name) => {
  if (name.startsWith('model:')) return lookAtModel(name.slice(6));
  await P.catalog(); renderer.toneMappingExposure = 0.95; bloom.strength = 0.35; bloom.threshold = 0.82; grade.uniforms.vig.value = 0.42;
  P.nightSky(scene);
  await P.hdri(renderer, scene, 'hdri_night_street', { k: 0.35 });
  scene.add(new THREE.HemisphereLight(0x3a4a70, 0x101218, 0.35));
  const moon = new THREE.DirectionalLight(0x8fa8d8, 0.35); moon.position.set(-20, 30, -40); scene.add(moon);
  camera.fov = 48; camera.position.set(-2.2, 1.5, 6); camera.lookAt(-0.2, 2.6, -12); camera.updateProjectionMatrix();
  P.street(scene, { len: 180, wid: 9, road: 'snow_ground', roadTint: 0xe9eef6 });
  for (let i = 0; i < 6; i++) { const z = 8 - i * 14;
    P.house(scene, -12.2, z, { face: 1, wood: i % 2 === 0, color: [0xc9d3dc, 0xffffff, 0xe0d6c4][i % 3], lit: i !== 2 });
    P.house(scene, 12.2, z - 6, { face: -1, wood: i % 2 === 1, color: [0xffffff, 0xb9c6b0, 0xffffff][i % 3], lit: i !== 1 }); }
  for (let i = 0; i < 6; i++) { P.lamp(scene, -6.2, -4 - i * 18, { side: 1, shadow: i < 3 }); P.lamp(scene, 6.2, -13 - i * 18, { side: -1, shadow: i < 2 }); }
  let truck; const px = -0.2, pz = -11;
  truck = await P.plowTruck({ ry: +(q.get('ry') || 0) });
  truck.position.set(px, 0, pz); scene.add(truck); P.contactShadow(scene, px, pz, 3.6, 10, 0, 0.75);
  P.headlights(scene, truck, V(px, 1.4, pz + truck.userData.front - 0.1), { half: 0.85, dir: V(0, -2.5, 20) });
  P.card(scene, { ch: P.OUTFIT.driver, x: px + 0.5, y: 0.95, z: pz + truck.userData.front - 1.15, h: 1.95, crop: 0.62, expr: 'happy', cam: camera, tint: 0xd8d0c8 });
  P.snow(scene, camera, 3000, 12); P.snow(scene, camera, 1200, 40);
  await P.settle(); composer.render(); return true;
};
async function lookAtModel(id) {   // candidate check: one library model, 3/4 view, overcast daylight, on snow
  await P.catalog(); while (scene.children.length) scene.remove(scene.children[0]);
  renderer.toneMappingExposure = 1.0; scene.background = new THREE.Color(0xc9d2dc); scene.fog = null;
  await P.hdri(renderer, scene, 'hdri_overcast', { k: 1.0 });
  const sun = new THREE.DirectionalLight(0xffffff, 1.5); sun.position.set(-8, 14, 10); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, { left: -12, right: 12, top: 12, bottom: -12 }); scene.add(sun);
  const gr = new THREE.Mesh(new THREE.PlaneGeometry(80, 80), P.pbr('snow_ground', { rep: [20, 20] })); gr.rotation.x = -PI / 2; gr.receiveShadow = true; scene.add(gr);
  const [mid, pick] = id.split('#'); const m = mid === 'plow' ? await P.plowTruck({ ry: +(q.get('ry') || 0) }) : await P.model(mid, { len: 9, pick }); scene.add(m);
  const b = new THREE.Box3().setFromObject(m), c = b.getCenter(V()), sz = b.getSize(V()), r = Math.max(sz.x, sz.y, sz.z);
  camera.fov = 35; const az = +(q.get('az') ?? 0.51), dd = r * 1.84; camera.position.set(c.x + dd * Math.sin(az), c.y + r * 0.45, c.z + dd * Math.cos(az)); camera.lookAt(c); camera.near = 0.05; camera.updateProjectionMatrix();
  await P.settle(); composer.render(); return true;
}
window.ready = true;
