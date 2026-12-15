// ONE still-frame comparison test (owner 2026-12-15): a snowy night street built from the licensed asset library
// (pro.js), the plough from the library when its licensed model is present, else the old kit plough as a stand-in.
import { THREE, V, PI, createStage } from '/lab/threejs/engine/core.js';
import * as P from './pro.js';
import * as KT from './kit.js';
const q = new URLSearchParams(location.search), W = +q.get('w') || 1080, H = +q.get('h') || 1920;
const S = createStage(W, H), { scene, camera, composer, renderer, bloom, grade } = S;
window.SCENE_NAMES = ['street_night'];
window.renderScene = async () => {
  await P.catalog(); renderer.toneMappingExposure = 0.95; bloom.strength = 0.35; bloom.threshold = 0.82; grade.uniforms.vig.value = 0.42;
  P.nightSky(scene);
  await P.hdri(renderer, scene, 'hdri_night_street', { k: 0.35 });
  scene.add(new THREE.HemisphereLight(0x3a4a70, 0x101218, 0.35));
  const moon = new THREE.DirectionalLight(0x8fa8d8, 0.35); moon.position.set(-20, 30, -40); scene.add(moon);
  camera.fov = 52; camera.position.set(-2.2, 1.6, 14); camera.lookAt(0.4, 2.6, -8); camera.updateProjectionMatrix();
  P.street(scene, { len: 180, wid: 9 });
  for (let i = 0; i < 6; i++) { const z = 8 - i * 14;
    P.house(scene, -12.2, z, { face: 1, wood: i % 2 === 0, color: [0xc9d3dc, 0xffffff, 0xe0d6c4][i % 3], lit: i !== 2 });
    P.house(scene, 12.2, z - 6, { face: -1, wood: i % 2 === 1, color: [0xffffff, 0xb9c6b0, 0xffffff][i % 3], lit: i !== 1 }); }
  for (let i = 0; i < 6; i++) { P.lamp(scene, -6.2, 6 - i * 18, { side: 1, shadow: i < 3 }); P.lamp(scene, 6.2, -3 - i * 18, { side: -1, shadow: i < 2 }); }
  let truck; const px = 1.6, pz = -6;
  if (P.has('snowplough_truck')) { truck = await P.model('snowplough_truck', { len: 9.5, env: 0.6 }); truck.rotation.y = q.get('ry') ? +q.get('ry') : 0; }
  else { truck = KT.plough(); truck.rotation.y = -PI / 2; }
  truck.position.set(px, 0, pz); scene.add(truck); P.contactShadow(scene, px, pz, 3.6, 10, 0, 0.75);
  P.headlights(scene, truck, V(px, 1.5, pz + 4.6), { half: 0.85, dir: V(0, -2.5, 20) });
  const beacon = new THREE.PointLight(0xff9a1a, 18, 14, 1.8); beacon.position.set(px, 4.0, pz + 1.5); scene.add(beacon);
  P.snow(scene, camera, 3200, 26);
  await P.settle(); composer.render(); return true;
};
window.ready = true;
