// Three.js proof of concept (user, 2026-12-08): 15 s, a character caught by a tornado. Isolated lab code: no channel
// production uses it. Every frame is a pure function of time (window.renderFrame(f)), so frames can be rendered in
// any order or split across runners. Toon shading + outlines, procedural rig, instanced funnel, debris, rain, grass.
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

const qs = new URLSearchParams(location.search);
const W = +(qs.get('w') || 1080), H = +(qs.get('h') || 1920);
const FPS = 30;

// ---------- helpers ----------
let seed = 11;
const rnd = () => { seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed);
  t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
const R = (a, b) => a + (b - a) * rnd();
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const sstep = (a, b, x) => { x = clamp((x - a) / (b - a)); return x * x * (3 - 2 * x); };
const lerp = (a, b, k) => a + (b - a) * k;
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const PI = Math.PI;
const n1 = (x) => Math.sin(x) * 0.6 + Math.sin(x * 2.31 + 1.7) * 0.3 + Math.sin(x * 5.13 + 0.4) * 0.1; // cheap smooth noise

// ---------- renderer ----------
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1); renderer.setSize(W, H);
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
document.body.appendChild(renderer.domElement);
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(50, W / H, 0.05, 900);
const FOG_STORM = new THREE.Color(0x5d6b62), FOG_CALM = new THREE.Color(0xc9b89a);
scene.fog = new THREE.FogExp2(FOG_STORM.clone(), 0.011);

const gm = new THREE.DataTexture(new Uint8Array([90, 90, 90, 255, 170, 170, 170, 255, 255, 255, 255, 255]), 3, 1);
gm.minFilter = gm.magFilter = THREE.NearestFilter; gm.needsUpdate = true;
const toon = (c, o = {}) => new THREE.MeshToonMaterial({ color: c, gradientMap: gm, ...o });
const OUTLINE = new THREE.MeshBasicMaterial({ color: 0x15151c, side: THREE.BackSide });
function mk(geo, mat, { ol = 0.018, cast = true } = {}) {
  const m = new THREE.Mesh(geo, typeof mat === 'number' ? toon(mat) : mat);
  m.castShadow = cast; m.receiveShadow = true;
  if (ol) {
    geo.computeBoundingBox(); const s = new THREE.Vector3(); geo.boundingBox.getSize(s);
    const o = new THREE.Mesh(geo, OUTLINE);
    o.scale.set(1 + 2 * ol / Math.max(s.x, 1e-3), 1 + 2 * ol / Math.max(s.y, 1e-3), 1 + 2 * ol / Math.max(s.z, 1e-3));
    o.castShadow = false; m.add(o);
  }
  return m;
}
const at = (o, x, y, z) => { o.position.set(x, y, z); return o; };
const grp = (parent, x = 0, y = 0, z = 0) => { const g = new THREE.Group(); g.position.set(x, y, z); if (parent) parent.add(g); return g; };

// ---------- sky, light ----------
const skyU = { storm: { value: 1 }, flash: { value: 0 } };
const sky = new THREE.Mesh(new THREE.SphereGeometry(600, 32, 16), new THREE.ShaderMaterial({
  side: THREE.BackSide, depthWrite: false, fog: false, uniforms: skyU,
  vertexShader: 'varying vec3 vP; void main(){ vP = normalize(position); gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }',
  fragmentShader: `varying vec3 vP; uniform float storm, flash;
    void main(){ float h = clamp(vP.y,0.,1.);
      vec3 sTop = vec3(.13,.17,.17), sHor = vec3(.42,.47,.36);
      vec3 cTop = vec3(.35,.55,.85), cHor = vec3(1.,.78,.5);
      vec3 c = mix(mix(cHor,cTop,pow(h,.6)), mix(sHor,sTop,pow(h,.45)), storm);
      c += flash*vec3(.75,.8,1.);
      gl_FragColor = vec4(c,1.); }`
}));
scene.add(sky);
const hemi = new THREE.HemisphereLight(0x9fb3b0, 0x3b3424, 1.5); scene.add(hemi);
const key = new THREE.DirectionalLight(0xdfe8d8, 1.4);
key.castShadow = true; key.shadow.mapSize.set(2048, 2048);
Object.assign(key.shadow.camera, { left: -14, right: 14, top: 14, bottom: -14, near: 1, far: 90 });
key.shadow.bias = -0.0006; scene.add(key, key.target);
const bolt = new THREE.DirectionalLight(0xcfe0ff, 0); bolt.position.set(-10, 40, -30); scene.add(bolt);
const porch = new THREE.PointLight(0xffb060, 6, 14, 1.6); scene.add(porch);

// ---------- ground and grass ----------
const ground = mk(new THREE.PlaneGeometry(900, 900, 1, 1), 0x6d7a3c, { ol: 0, cast: false });
ground.rotation.x = -PI / 2; scene.add(ground);
const road = mk(new THREE.PlaneGeometry(4, 160), 0x8a7350, { ol: 0, cast: false });
road.rotation.x = -PI / 2; road.rotation.z = 0.25; at(road, -7, 0.01, -20); scene.add(road);
const yard = mk(new THREE.CircleGeometry(2.2, 24), 0x7b6545, { ol: 0, cast: false });
yard.rotation.x = -PI / 2; at(yard, 0.6, 0.012, 0.6); scene.add(yard);

const windU = { time: { value: 0 }, wind: { value: 1 }, dir: { value: new THREE.Vector2(0, -1) } };
const blade = new THREE.PlaneGeometry(0.07, 0.32, 1, 3); blade.translate(0, 0.16, 0);
const blade2 = blade.clone().rotateY(PI / 2);
const bladeGeo = new THREE.BufferGeometry();
{ const a = blade.toNonIndexed(), b = blade2.toNonIndexed();
  for (const k of ['position', 'normal', 'uv']) {
    const A = a.attributes[k].array, B = b.attributes[k].array, C = new Float32Array(A.length + B.length);
    C.set(A); C.set(B, A.length); bladeGeo.setAttribute(k, new THREE.BufferAttribute(C, a.attributes[k].itemSize));
  } }
const grassMat = new THREE.MeshLambertMaterial({ color: 0x9aa64a, side: THREE.DoubleSide });
grassMat.onBeforeCompile = (sh) => {
  Object.assign(sh.uniforms, windU);
  sh.vertexShader = 'uniform float time; uniform float wind; uniform vec2 dir; varying float vH;\n' + sh.vertexShader.replace('#include <begin_vertex>', `
    vec3 transformed = position; vH = uv.y;
    vec3 ip = vec3(instanceMatrix[3][0], 0., instanceMatrix[3][2]);
    float ph = ip.x*1.7 + ip.z*1.3;
    float b = wind*(0.55 + 0.35*sin(time*7. + ph) + 0.15*sin(time*17. + ph*2.));
    transformed.xz += dir * b * uv.y*uv.y * 0.5;
    transformed.y -= b*b*uv.y*0.12;`);
  sh.fragmentShader = 'varying float vH;\n' + sh.fragmentShader.replace('#include <color_fragment>',
    '#include <color_fragment>\n diffuseColor.rgb *= mix(0.35, 1.15, vH);');
};
const NG = 26000;
const grass = new THREE.InstancedMesh(bladeGeo, grassMat, NG);
{ const m = new THREE.Matrix4(); let i = 0;
  while (i < NG) { const x = R(-26, 26), z = R(-30, 14);
    if (x > -4 && x < 5 && z > -3.5 && z < 7) continue;   // the action area is a mown lawn: the camera sits low there if (Math.abs((x + 7) - (z + 20) * -0.25) < 2.2 && z < 40) continue;
    const s = R(0.6, 1.2); m.makeScale(s, s * R(0.7, 1.3), s); m.setPosition(x, 0, z); grass.setMatrixAt(i++, m); } }
grass.receiveShadow = true; scene.add(grass);

// ---------- farm ----------
function house(x, z, ry) {
  const g = grp(scene, x, 0, z); g.rotation.y = ry;
  g.add(at(mk(new THREE.BoxGeometry(7, 3.2, 5), 0xd9d2bf, { ol: 0.06 }), 0, 1.6, 0));
  const roof = mk(new THREE.CylinderGeometry(0.01, 4.3, 7.6, 3, 1), 0x7a3a2c, { ol: 0.06 });
  roof.rotation.z = PI / 2; roof.scale.set(0.55, 1, 1); at(roof, 0, 4.1, 0); g.add(roof);
  g.add(at(mk(new THREE.BoxGeometry(0.7, 1.6, 0.7), 0x6e5a4f, { ol: 0.04 }), 2, 5, 0.6));
  const win = new THREE.MeshBasicMaterial({ color: 0xffc070 });
  for (const wx of [-2.3, 2.3]) { g.add(at(mk(new THREE.BoxGeometry(1.1, 1.1, 0.1), win, { ol: 0.05, cast: false }), wx, 1.9, 2.52)); }
  g.add(at(mk(new THREE.BoxGeometry(1.0, 2.0, 0.1), 0x4b3a33, { ol: 0.04 }), 0, 1.0, 2.52));
  g.add(at(mk(new THREE.BoxGeometry(7.6, 0.15, 1.8), 0x8b6b4a, { ol: 0.03 }), 0, 2.5, 3.3));
  for (const px of [-3.5, 3.5]) g.add(at(mk(new THREE.BoxGeometry(0.15, 2.5, 0.15), 0xe8e0d0, { ol: 0.03 }), px, 1.25, 4.1));
  const sh = []; for (const wx of [-2.3, 2.3]) { const s = grp(g, wx - 0.6, 1.9, 2.56);
    s.add(at(mk(new THREE.BoxGeometry(0.35, 1.2, 0.06), 0x3f5f6a, { ol: 0.03 }), -0.17, 0, 0)); sh.push(s); }
  return { g, sh, lamp: g.localToWorld(V(0, 2.3, 3.6)) };
}
const farm = house(-9, -7, 0.35);
porch.position.copy(farm.lamp);
{ const g = grp(scene, 11, 0, -16); g.rotation.y = -0.4;
  g.add(at(mk(new THREE.BoxGeometry(8, 5, 10), 0xa4372d, { ol: 0.07 }), 0, 2.5, 0));
  const r = mk(new THREE.CylinderGeometry(0.01, 5.3, 10.6, 4, 1), 0x45403b, { ol: 0.07 }); r.rotation.set(PI / 2, PI / 4, 0);
  r.scale.set(1, 1, 0.45); at(r, 0, 5.9, 0); g.add(r);
  g.add(at(mk(new THREE.BoxGeometry(3, 3.4, 0.1), 0xece3d3, { ol: 0.04 }), 0, 1.7, 5.02));
  g.add(at(mk(new THREE.BoxGeometry(2.4, 2.8, 0.12), 0x8e2c24, { ol: 0.03 }), 0, 1.6, 5.05)); }
{ const s = grp(scene, 17, 0, -24); s.add(at(mk(new THREE.CylinderGeometry(1.8, 1.8, 11, 16), 0xb8bcc0, { ol: 0.06 }), 0, 5.5, 0));
  s.add(at(mk(new THREE.SphereGeometry(1.8, 16, 8, 0, PI * 2, 0, PI / 2), 0x8d9296, { ol: 0.06 }), 0, 11, 0)); }
// windmill
const mill = grp(scene, -15, 0, -18);
{ const tw = mk(new THREE.CylinderGeometry(0.25, 1.3, 9, 4, 1, true), 0x707a80, { ol: 0.05 }); at(tw, 0, 4.5, 0); mill.add(tw); }
const rotor = grp(mill, 0, 9.2, 0.6);
for (let i = 0; i < 12; i++) { const b = mk(new THREE.BoxGeometry(0.28, 1.8, 0.04), 0xd8d8d0, { ol: 0.02 }); const p = grp(rotor);
  p.rotation.z = i * PI / 6; at(b, 0, 1.15, 0); b.rotation.y = 0.4; p.add(b); }
const vane = grp(mill, 0, 9.2, -0.4); vane.add(at(mk(new THREE.BoxGeometry(0.06, 0.9, 1.8), 0xb03a2e, { ol: 0.02 }), 0, 0, -1));
// trees
const trees = [];
function tree(x, z, s) {
  const g = grp(scene, x, 0, z); g.add(at(mk(new THREE.CylinderGeometry(0.18 * s, 0.32 * s, 3 * s, 7), 0x5a4030, { ol: 0.03 }), 0, 1.5 * s, 0));
  const top = grp(g, 0, 3 * s, 0);
  for (let i = 0; i < 5; i++) top.add(at(mk(new THREE.IcosahedronGeometry(R(0.9, 1.4) * s, 0), toon(i % 2 ? 0x4d6b2f : 0x5e7c36, { flatShading: true }), { ol: 0.04 }), R(-0.9, 0.9) * s, R(0, 1.4) * s, R(-0.9, 0.9) * s));
  trees.push({ g, top, ph: R(0, 6) }); }
for (const [x, z, s] of [[-4.5, -3, 1.1], [-13, -2, 1.4], [6.5, -6, 1.2], [-6, 6, 1], [9, 4, 1.3], [-19, -11, 1.6], [4, -24, 1.5], [21, -9, 1.4], [-3, -15, 1.2]]) tree(x, z, s);
// fence along z = 3 and the hero post
const fenceMat = toon(0x8c6a48);
for (let x = -14; x <= 10; x += 2) { if (Math.abs(x) < 2.5) continue;   // the hero post stands alone (the orbit camera passes here)
  scene.add(at(mk(new THREE.BoxGeometry(0.16, 1.15, 0.16), fenceMat, { ol: 0.02 }), x + 0.6, 0.57, 3)); }
for (const y of [0.45, 0.9]) { const r1 = mk(new THREE.BoxGeometry(12.5, 0.1, 0.06), fenceMat, { ol: 0.015 }); at(r1, -6.9, y, 3.05); scene.add(r1);
  const r2 = mk(new THREE.BoxGeometry(9.2, 0.1, 0.06), fenceMat, { ol: 0.015 }); at(r2, 5.6, y, 3.05); scene.add(r2); }
const post = grp(scene, 0.6, 0, 3);
post.add(at(mk(new THREE.BoxGeometry(0.18, 1.3, 0.18), fenceMat, { ol: 0.02 }), 0, 0.5, 0));
post.add(at(mk(new THREE.BoxGeometry(0.6, 0.1, 0.06), fenceMat, { ol: 0.015 }), -0.3, 0.9, 0.05));
post.add(at(mk(new THREE.SphereGeometry(0.16, 8, 6), 0x4a3b2a, { ol: 0 }), 0, -0.1, 0)); // clod of earth
// power poles + wires
const poles = []; for (let i = 0; i < 5; i++) { const x = -22 + i * 11, z = -11 - i * 0.6;
  scene.add(at(mk(new THREE.CylinderGeometry(0.13, 0.17, 8, 6), 0x4e3d2e, { ol: 0.03 }), x, 4, z));
  scene.add(at(mk(new THREE.BoxGeometry(2.2, 0.14, 0.14), 0x4e3d2e, { ol: 0.02 }), x, 7.6, z)); poles.push(V(x, 7.7, z)); }
const wires = []; for (let i = 0; i < 4; i++) for (const off of [-0.9, 0.9]) {
  const geo = new THREE.BufferGeometry().setFromPoints(Array.from({ length: 13 }, () => V()));
  const l = new THREE.Line(geo, new THREE.LineBasicMaterial({ color: 0x111111 })); scene.add(l); wires.push({ l, a: poles[i], b: poles[i + 1], off, ph: R(0, 6) }); }
// hay bales, mailbox, flower
function bale(x, z, ry, up = false) { const b = mk(new THREE.CylinderGeometry(0.65, 0.65, 1.1, 18), 0xd2b25a, { ol: 0.025 });
  if (!up) b.rotation.set(PI / 2, ry, 0, 'YXZ'); at(b, x, up ? 0.55 : 0.65, z); scene.add(b); return b; }
bale(-3, -6, 0.3); bale(-1.6, -6.6, 1.2); bale(5, -3, 0.8); bale(-10, 1, 0.1);
const heroBale = bale(-1.5, -1.5, 0, true);
const mailbox = grp(scene, -5.2, 0, 4.2);
mailbox.add(at(mk(new THREE.BoxGeometry(0.1, 1.1, 0.1), 0x5a4a3a), 0, 0.55, 0));
mailbox.add(at(mk(new THREE.CapsuleGeometry(0.17, 0.35, 4, 8).rotateX(PI / 2), 0x3a5d8a), 0, 1.2, 0));
const flag = grp(mailbox, 0.18, 1.25, 0.1); flag.add(at(mk(new THREE.BoxGeometry(0.03, 0.2, 0.08), 0xd33a2c, { ol: 0.01 }), 0, 0.1, 0));
const flower = grp(scene, 0, 0, 0);
flower.add(at(mk(new THREE.CylinderGeometry(0.015, 0.02, 0.5, 5), 0x3f7a2a, { ol: 0.008 }), 0, 0.25, 0));
for (let i = 0; i < 6; i++) { const p = mk(new THREE.SphereGeometry(0.065, 8, 6), 0xff6fa8, { ol: 0.008 }); p.scale.set(1, 0.45, 0.6);
  at(p, Math.cos(i * PI / 3) * 0.08, 0.52, Math.sin(i * PI / 3) * 0.08); p.rotation.y = -i * PI / 3; flower.add(p); }
flower.add(at(mk(new THREE.SphereGeometry(0.05, 8, 6), 0xffd23a, { ol: 0.008 }), 0, 0.53, 0));
for (const s of [-1, 1]) { const l = mk(new THREE.SphereGeometry(0.06, 6, 4), 0x4f8f32, { ol: 0.006 }); l.scale.set(1.6, 0.3, 0.6); at(l, s * 0.07, 0.2, 0); l.rotation.z = s * 0.5; flower.add(l); }
// watering can
const can = new THREE.Group();
can.add(at(mk(new THREE.CylinderGeometry(0.11, 0.12, 0.22, 12), 0x5d9db8, { ol: 0.01 }), 0, 0, 0));
const spout = mk(new THREE.CylinderGeometry(0.015, 0.025, 0.3, 6), 0x5d9db8, { ol: 0.008 }); spout.rotation.z = -1.0; at(spout, 0.2, 0.05, 0); can.add(spout);
can.add(at(mk(new THREE.TorusGeometry(0.08, 0.015, 5, 10, PI), 0x4a7f96, { ol: 0.006 }), 0, 0.11, 0));
scene.add(can);
// water drops from the spout
const drops = new THREE.InstancedMesh(new THREE.SphereGeometry(0.012, 5, 4), new THREE.MeshBasicMaterial({ color: 0xbfe6ff }), 24); scene.add(drops);

// ---------- the character ("Gus", original PoC character) ----------
const SKIN = 0xf1b58e, COAT = 0xf2c230, JEAN = 0x3d5f9a, BOOT = 0x5a3b26;
function makeGus() {
  const root = new THREE.Group(); scene.add(root);
  const J = {};
  J.hips = grp(root, 0, 0.6, 0);
  { const pel = mk(new THREE.SphereGeometry(0.19, 12, 8), JEAN); pel.scale.set(1, 0.75, 0.82); J.hips.add(pel); }
  J.spine = grp(J.hips, 0, 0.02, 0);
  J.spine.add(at(mk(new THREE.CapsuleGeometry(0.2, 0.22, 6, 14), COAT), 0, 0.27, 0));
  J.spine.add(at(mk(new THREE.CylinderGeometry(0.2, 0.26, 0.16, 14), COAT), 0, 0.1, 0));
  for (const y of [0.18, 0.3, 0.42]) J.spine.add(at(mk(new THREE.SphereGeometry(0.025, 6, 4), 0x40301a, { ol: 0 }), 0, y, 0.205));
  J.neck = grp(J.spine, 0, 0.5, 0);
  J.head = grp(J.neck, 0, 0.06, 0);
  const H0 = 0.27;
  J.head.add(at(mk(new THREE.SphereGeometry(0.3, 20, 14), SKIN), 0, H0, 0));
  const F = {};
  for (const s of [-1, 1]) {
    J.head.add(at(mk(new THREE.SphereGeometry(0.07, 8, 6), SKIN, { ol: 0.01 }), s * 0.3, H0, 0));
    const eye = grp(J.head, s * 0.11, H0 + 0.05, 0.24);
    const white = mk(new THREE.SphereGeometry(0.085, 14, 10), new THREE.MeshBasicMaterial({ color: 0xe6e6e0 }), { ol: 0.012, cast: false });
    white.scale.set(1, 1.15, 0.6); eye.add(white);
    const pup = grp(eye, 0, 0, 0.045);
    pup.add(mk(new THREE.SphereGeometry(0.042, 10, 8), new THREE.MeshBasicMaterial({ color: 0x15151a }), { ol: 0, cast: false }));
    pup.add(at(mk(new THREE.SphereGeometry(0.012, 6, 4), new THREE.MeshBasicMaterial({ color: 0xffffff }), { ol: 0, cast: false }), 0.014, 0.016, 0.03));
    const lid = grp(eye, 0, 0, 0); // eyelid = skin cap that closes
    const lidM = mk(new THREE.SphereGeometry(0.09, 14, 8, 0, PI * 2, 0, PI / 2), SKIN, { ol: 0.008, cast: false }); lidM.scale.set(1.02, 1.2, 0.7); lid.add(lidM);
    const brow = grp(J.head, s * 0.11, H0 + 0.17, 0.26);
    brow.add(mk(new THREE.BoxGeometry(0.13, 0.032, 0.03), 0x4a2a14, { ol: 0.006, cast: false }));
    F[s < 0 ? 'R' : 'L'] = { eye, white, pup, lid, brow };
  }
  J.head.add(at(mk(new THREE.SphereGeometry(0.052, 8, 6), 0xe59a74, { ol: 0.008 }), 0, H0 - 0.03, 0.3));
  for (const s of [-1, 1]) { const c = mk(new THREE.CircleGeometry(0.04, 10), new THREE.MeshBasicMaterial({ color: 0xf08a8a, transparent: true, opacity: 0.6 }), { ol: 0, cast: false });
    at(c, s * 0.19, H0 - 0.06, 0.255); c.rotation.y = s * 0.6; J.head.add(c); }
  const mouth = grp(J.head, 0, H0 - 0.13, 0.27);
  F.smile = mk(new THREE.TorusGeometry(0.06, 0.014, 6, 12, PI), new THREE.MeshBasicMaterial({ color: 0x3a1a12 }), { ol: 0, cast: false }); F.smile.rotation.z = PI; mouth.add(F.smile);
  F.O = grp(mouth); { const o = mk(new THREE.SphereGeometry(0.06, 12, 8), new THREE.MeshBasicMaterial({ color: 0x5a1010 }), { ol: 0.01, cast: false }); o.scale.set(1, 1.25, 0.35); F.O.add(o);
    F.O.add(at(mk(new THREE.SphereGeometry(0.03, 8, 6), new THREE.MeshBasicMaterial({ color: 0xe0606a }), { ol: 0, cast: false }), 0, -0.035, 0.012)); }
  F.grit = grp(mouth); { const g = mk(new THREE.BoxGeometry(0.13, 0.05, 0.03), toon(0xe9e4d6), { ol: 0.012, cast: false }); F.grit.add(g);
    const dk = new THREE.MeshBasicMaterial({ color: 0x3a2a22 });
    F.grit.add(at(mk(new THREE.BoxGeometry(0.13, 0.005, 0.032), dk, { ol: 0, cast: false }), 0, 0, 0.001));
    for (const x of [-0.045, -0.015, 0.015, 0.045]) F.grit.add(at(mk(new THREE.BoxGeometry(0.004, 0.05, 0.032), dk, { ol: 0, cast: false }), x, 0, 0.001)); }
  // hair tufts
  for (let i = 0; i < 7; i++) { const c = mk(new THREE.ConeGeometry(0.06, 0.16, 5), 0xd2682a, { ol: 0.008 }); const a = -PI * 0.15 + i * PI * 0.22;
    at(c, Math.sin(a) * 0.27, H0 + 0.1, Math.cos(a) * -0.2); c.rotation.set(-0.9 * Math.cos(a), 0, 0.9 * Math.sin(a)); J.head.add(c); }
  J.hatAnchor = grp(J.head, 0, H0 + 0.24, -0.02); J.hatAnchor.rotation.x = -0.12;
  // scarf (chain)
  J.scarf = []; { let p = grp(J.spine, 0, 0.48, -0.05);
    p.add(mk(new THREE.TorusGeometry(0.17, 0.05, 6, 14).rotateX(PI / 2), 0xd8382f, { ol: 0.01 }));
    p = grp(p, 0.08, 0, -0.16);
    for (let i = 0; i < 6; i++) { const s = grp(p, 0, 0, i ? -0.13 : 0); s.add(at(mk(new THREE.BoxGeometry(0.11, 0.035, 0.14), 0xd8382f, { ol: 0.008 }), 0, 0, -0.065)); J.scarf.push(s); p = s; } }
  // arms
  for (const [s, n] of [[1, 'L'], [-1, 'R']]) {
    const sh = grp(J.spine, s * 0.26, 0.44, 0);
    sh.add(at(mk(new THREE.CapsuleGeometry(0.075, 0.15, 4, 10), COAT), 0, -0.12, 0));
    const el = grp(sh, 0, -0.25, 0);
    el.add(at(mk(new THREE.CapsuleGeometry(0.068, 0.13, 4, 10), COAT), 0, -0.1, 0));
    const hand = grp(el, 0, -0.24, 0);
    hand.add(mk(new THREE.SphereGeometry(0.075, 10, 8), SKIN));
    hand.add(at(mk(new THREE.CapsuleGeometry(0.025, 0.05, 3, 6), SKIN, { ol: 0.006 }), s * 0.065, 0.02, 0.03));
    J['sh' + n] = sh; J['el' + n] = el; J['hand' + n] = hand;
  }
  // legs
  for (const [s, n] of [[1, 'L'], [-1, 'R']]) {
    const hp = grp(J.hips, s * 0.1, -0.05, 0);
    hp.add(at(mk(new THREE.CapsuleGeometry(0.085, 0.14, 4, 10), JEAN), 0, -0.13, 0));
    const kn = grp(hp, 0, -0.27, 0);
    kn.add(at(mk(new THREE.CapsuleGeometry(0.078, 0.13, 4, 10), JEAN), 0, -0.1, 0));
    const ft = grp(kn, 0, -0.25, 0);
    ft.add(at(mk(new THREE.BoxGeometry(0.15, 0.11, 0.24), BOOT, { ol: 0.012 }), 0, -0.02, 0.04));
    J['hip' + n] = hp; J['kn' + n] = kn; J['ft' + n] = ft;
  }
  return { root, J, F };
}
const gus = makeGus();
const hat = new THREE.Group(); scene.add(hat);
hat.add(at(mk(new THREE.CylinderGeometry(0.2, 0.27, 0.2, 16), COAT), 0, 0.08, 0));
hat.add(at(mk(new THREE.CylinderGeometry(0.42, 0.42, 0.03, 20), COAT), 0, -0.01, -0.04));
hat.traverse(o => { if (o.isMesh) o.castShadow = false; });   // keep his face lit

// ---------- the cow (debris gag) ----------
const cow = new THREE.Group(); scene.add(cow);
const COWW = 0xf3f0ea;
cow.add(mk(new THREE.BoxGeometry(1.1, 0.6, 0.6), COWW, { ol: 0.025 }));
for (const [x, y, z, r] of [[0.25, 0.15, 0.31, 0.14], [-0.3, -0.05, 0.31, 0.12], [-0.1, 0.31, 0.1, 0.13], [0.35, -0.1, -0.31, 0.15]]) {
  const sp = mk(new THREE.SphereGeometry(r, 8, 6), 0x222222, { ol: 0, cast: false }); sp.scale.set(1, 0.8, 0.15); at(sp, x, y, z); if (Math.abs(y) > 0.3) sp.scale.set(1, 0.15, 0.8); cow.add(sp); }
const cowHead = grp(cow, 0.62, 0.18, 0);
cowHead.add(mk(new THREE.BoxGeometry(0.34, 0.36, 0.34), COWW, { ol: 0.02 }));
cowHead.add(at(mk(new THREE.BoxGeometry(0.16, 0.2, 0.3), 0xf0a0a8, { ol: 0.015 }), 0.2, -0.08, 0));
const cowEyes = [];
for (const s of [-1, 1]) { const e = grp(cowHead, 0.12, 0.08, s * 0.17);
  e.add(mk(new THREE.SphereGeometry(0.06, 10, 8), new THREE.MeshBasicMaterial({ color: 0xffffff }), { ol: 0.01, cast: false }));
  const p = grp(e, 0, 0, s * 0.04); p.add(mk(new THREE.SphereGeometry(0.03, 8, 6), new THREE.MeshBasicMaterial({ color: 0x111111 }), { ol: 0, cast: false })); cowEyes.push(p);
  cowHead.add(at(mk(new THREE.ConeGeometry(0.035, 0.14, 6), 0xe8dcc0, { ol: 0.008 }), -0.05, 0.24, s * 0.13)); }
const cowLegs = []; for (const [x, z] of [[0.38, 0.2], [0.38, -0.2], [-0.38, 0.2], [-0.38, -0.2]]) { const l = grp(cow, x, -0.25, z);
  l.add(at(mk(new THREE.CylinderGeometry(0.06, 0.06, 0.45, 6), COWW, { ol: 0.012 }), 0, -0.2, 0)); l.add(at(mk(new THREE.CylinderGeometry(0.07, 0.07, 0.08, 6), 0x333333, { ol: 0 }), 0, -0.45, 0)); cowLegs.push(l); }
const cowTail = grp(cow, -0.55, 0.2, 0); cowTail.add(at(mk(new THREE.CylinderGeometry(0.02, 0.02, 0.5, 4), COWW, { ol: 0.006 }), 0, -0.25, 0));

// ---------- tornado ----------
const TOP = 52;
const puffGeo = new THREE.IcosahedronGeometry(1, 1);
const funnelMat = toon(0x58615f, { flatShading: true });
const NP = 1500;
const puffs = new THREE.InstancedMesh(puffGeo, funnelMat, NP); puffs.castShadow = false; scene.add(puffs);
const pdata = []; const pcol = new THREE.Color();
for (let i = 0; i < NP; i++) { const h = Math.pow(rnd(), 1.15) * TOP; pdata.push({ h, a: R(0, PI * 2), r: R(0.75, 1.1), s: R(0.8, 1.25), sp: R(0.85, 1.15) });
  pcol.setHSL(0.36, 0.05, R(0.2, 0.42) + h / TOP * 0.08); puffs.setColorAt(i, pcol); }
const NB = 520; const base = new THREE.InstancedMesh(puffGeo, toon(0x7c6f58, { flatShading: true }), NB); scene.add(base);
const bdata = []; for (let i = 0; i < NB; i++) { bdata.push({ a: R(0, PI * 2), r: R(2.5, 9), h: R(0, 3.5), s: R(0.5, 1.6), sp: R(0.6, 1.4) });
  pcol.setHSL(0.1, 0.12, R(0.28, 0.48)); base.setColorAt(i, pcol); }
const NC = 420; const ceil = new THREE.InstancedMesh(puffGeo, toon(0x3e4744, { flatShading: true }), NC); scene.add(ceil);
const cdata = []; for (let i = 0; i < NC; i++) { cdata.push({ a: R(0, PI * 2), r: Math.sqrt(rnd()) * 130 + 10, h: TOP + R(-2, 8), s: R(5, 11) });
  pcol.setHSL(0.38, 0.06, R(0.16, 0.3)); ceil.setColorAt(i, pcol); }
const core = new THREE.Mesh(new THREE.CylinderGeometry(14, 1.4, TOP, 20, 8, true), toon(0x3a4140, { side: THREE.DoubleSide })); scene.add(core);
const coreBase = core.geometry.attributes.position.array.slice();
function funnelR(h) { return 1.9 + Math.pow(h / TOP, 1.7) * 15; }
function tornadoPos(t) {
  if (t < 13.4) { const k = sstep(0, 12.6, t); return V(lerp(7, 2.6, k) + n1(t * 0.7) * 0.8, 0, lerp(-36, -13, k)); }
  return V(26 + (t - 13.4) * 3, 0, -78);
}
function axis(h, t, P) { const k = h / TOP; return V(P.x + Math.sin(h * 0.07 + t * 0.9) * 3.2 * k + k * k * 6, P.y + h, P.z + Math.cos(h * 0.05 + t * 0.6) * 2 * k); }

// ---------- debris ----------
const DEB = [];
const debMats = [0x8c6a48, 0x6e5a4f, 0x7a3a2c, 0xd2b25a, 0x9a9a92, 0x5a6b7a];
for (let i = 0; i < 70; i++) { const k = i % 5; let g;
  if (k === 0) g = new THREE.BoxGeometry(R(0.8, 2.2), 0.12, 0.25);
  else if (k === 1) g = new THREE.BoxGeometry(0.5, 0.05, 0.4);
  else if (k === 2) g = new THREE.TetrahedronGeometry(R(0.3, 0.6));
  else if (k === 3) g = new THREE.BoxGeometry(0.4, 0.4, 0.4);
  else g = new THREE.TorusGeometry(0.35, 0.13, 6, 10);
  const m = mk(g, toon(k === 4 ? 0x222222 : debMats[i % debMats.length], { flatShading: true }), { ol: 0.02 }); scene.add(m);
  DEB.push({ m, h: R(0.5, 34), a: R(0, PI * 2), dr: R(1.5, 7), w: R(1.1, 2.0), rx: R(-4, 4), ry: R(-4, 4), climb: R(0.6, 2.2) }); }
// scripted fly-bys: [mesh, t0, t1, from, to, spin]
function prop(kind) { const g = new THREE.Group(); scene.add(g);
  if (kind === 'roof') { g.add(mk(new THREE.BoxGeometry(4, 0.12, 2.6), 0x45403b, { ol: 0.04 })); g.add(at(mk(new THREE.BoxGeometry(4, 0.13, 0.2), 0xa4372d, { ol: 0.02 }), 0, 0, 1.2)); }
  if (kind === 'plank') g.add(mk(new THREE.BoxGeometry(1.6, 0.1, 0.22), 0x9c7a55, { ol: 0.015 }));
  if (kind === 'chair') { const c = 0x5aa0c8; g.add(mk(new THREE.BoxGeometry(0.55, 0.06, 0.5), c, { ol: 0.012 })); g.add(at(mk(new THREE.BoxGeometry(0.55, 0.6, 0.06), c, { ol: 0.012 }), 0, 0.3, -0.25));
    for (const [x, z] of [[0.25, 0.22], [-0.25, 0.22], [0.25, -0.22], [-0.25, -0.22]]) g.add(at(mk(new THREE.CylinderGeometry(0.02, 0.02, 0.45, 5), 0xdddddd, { ol: 0.006 }), x, -0.22, z)); }
  if (kind === 'bucket') g.add(mk(new THREE.CylinderGeometry(0.2, 0.15, 0.3, 10), 0xb0b4b8, { ol: 0.012 }));
  if (kind === 'tire') g.add(mk(new THREE.TorusGeometry(0.35, 0.14, 8, 14), 0x1e1e1e, { ol: 0.012 }));
  if (kind === 'gnome') { g.add(mk(new THREE.ConeGeometry(0.14, 0.35, 8), 0xd33a2c, { ol: 0.01 })); g.add(at(mk(new THREE.SphereGeometry(0.12, 8, 6), 0xffffff, { ol: 0.01 }), 0, -0.2, 0)); }
  return g; }
const FLY = [
  [prop('roof'), 0.4, 2.6, V(-14, 9, -14), V(12, 13, -22), 2.2],
  [prop('plank'), 1.5, 2.3, V(-5, 1.8, 1.2), V(3, 2.2, -4), 9],
  [prop('bucket'), 2.7, 3.6, V(-2.5, 1.6, -2.6), V(3.5, 2.3, -2.2), 7],
  [prop('chair'), 5.3, 6.6, V(-4, 1.0, 6.5), V(3.2, 2.6, -6), 5],
  [prop('tire'), 6.6, 7.8, V(4.2, 0.6, 5), V(-3, 2.4, -5), 6],
  [prop('plank'), 8.4, 9.2, V(-3, 2.5, 5), V(4, 1.5, -3), 10],
  [prop('gnome'), 10.6, 11.5, V(3.5, 0.6, 4.5), V(-2.5, 2.6, -3), 8],
  [prop('plank'), 12.0, 12.9, V(-4, 4, -2), V(6, 9, -12), 9],
];
// rain
const NR = 2600; const rainGeo = new THREE.BufferGeometry(); const rainPos = new Float32Array(NR * 6);
rainGeo.setAttribute('position', new THREE.BufferAttribute(rainPos, 3));
const rain = new THREE.LineSegments(rainGeo, new THREE.LineBasicMaterial({ color: 0xc8d4d0, transparent: true, opacity: 0.38, fog: false })); rain.frustumCulled = false; scene.add(rain);
const rainSeed = Array.from({ length: NR }, () => [R(-12, 12), R(0, 14), R(-12, 12), R(0.8, 1.2)]);
// leaves and dust near camera
const NL = 260; const leaves = new THREE.InstancedMesh(new THREE.PlaneGeometry(0.09, 0.05), new THREE.MeshLambertMaterial({ color: 0x6f7f2a, side: THREE.DoubleSide }), NL); scene.add(leaves);
const ldat = Array.from({ length: NL }, () => ({ o: V(R(-9, 9), R(0.1, 5), R(-9, 9)), sp: R(5, 11), ph: R(0, 6) }));
for (let i = 0; i < NL; i++) { pcol.setHSL(R(0.12, 0.24), 0.5, R(0.25, 0.45)); leaves.setColorAt(i, pcol); }
// lightning bolt
const boltG = new THREE.Group(); scene.add(boltG);
{ let p = V(0, 0, 0); for (let i = 0; i < 14; i++) { const q = p.clone().add(V(R(-2.5, 2.5), -3.2, R(-1.5, 1.5))); const d = q.clone().sub(p);
  const seg = new THREE.Mesh(new THREE.BoxGeometry(0.35, d.length(), 0.35), new THREE.MeshBasicMaterial({ color: 0xeef4ff, fog: false }));
  seg.position.copy(p).add(q).multiplyScalar(0.5); seg.quaternion.setFromUnitVectors(V(0, 1, 0), d.clone().normalize()); boltG.add(seg); p = q; } }
// sun rays for the ending
const rays = new THREE.Group(); scene.add(rays);
for (let i = 0; i < 5; i++) { const c = new THREE.Mesh(new THREE.CylinderGeometry(0.6 + i * 0.3, 4 + i, 70, 16, 1, true), new THREE.MeshBasicMaterial({ color: 0xffd9a0, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide, fog: false }));
  c.position.set(-14 + i * 7, 30, -30 + i * 4); c.rotation.set(0.25, 0, -0.35 + i * 0.05); rays.add(c); }

// ---------- post-processing ----------
const composer = new EffectComposer(renderer); composer.setPixelRatio(1); composer.setSize(W, H);
composer.addPass(new RenderPass(scene, camera));
const bloom = new UnrealBloomPass(new THREE.Vector2(W, H), 0.35, 0.45, 0.97); composer.addPass(bloom);
const grade = new ShaderPass({ uniforms: { tDiffuse: { value: null }, frame: { value: 0 }, warm: { value: 0 } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
  fragmentShader: `uniform sampler2D tDiffuse; uniform float frame, warm; varying vec2 vUv;
    float hash(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233)) + frame*0.618)*43758.5453); }
    void main(){ vec4 c = texture2D(tDiffuse, vUv);
      vec2 d = vUv-0.5; d.x *= 0.62; float v = smoothstep(0.75, 0.2, length(d));
      c.rgb = mix(c.rgb*0.6, c.rgb, v);
      c.rgb = mix(c.rgb, c.rgb*vec3(1.08,1.0,0.86), warm);
      c.rgb += (hash(vUv*vec2(1080.,1920.))-0.5)*0.035;
      gl_FragColor = c; }` });
composer.addPass(grade); composer.addPass(new OutputPass());

// ---------- direction ----------
// beats: 0 water (0-2.6) | 1 notice (2.6-4.6) | 2 run (4.6-8.0) | 3 flag (8.0-11.6) | 4 fly (11.6-13.4) | 5 land (13.4-15)
const CUTS = [0, 2.6, 4.6, 8.0, 11.6, 13.4, 15.01];
const LIGHTNING = [0.35, 3.42, 6.9, 10.15, 13.2];
function flashAt(t) { let f = 0; for (const l of LIGHTNING) { const d = t - l; if (d >= 0 && d < 0.6) f = Math.max(f, Math.exp(-d * 9) * (d > 0.12 && d < 0.2 ? 0.3 : 1) + (d > 0.18 ? Math.exp(-(d - 0.18) * 12) * 0.7 : 0)); } return f; }
function windAt(t) { return t < 13.4 ? lerp(0.6, 1.35, sstep(0, 12, t)) : 0.12; }
const GRIP = V(0.6, 1.12, 3.0);
const POSES = {};
const Z = [0, 0, 0];
function basePose() { return { spine: [0, 0, 0], neck: [0, 0, 0], head: [0, 0, 0], shL: [0, 0, 0.15], elL: [0, 0, 0], shR: [0, 0, -0.15], elR: [0, 0, 0], hipL: [0, 0, 0], knL: [0, 0, 0], hipR: [0, 0, 0], knR: [0, 0, 0], ftL: [0, 0, 0], ftR: [0, 0, 0] }; }
function face(o) { return Object.assign({ open: 1, lid: 0, browY: 0, browTilt: 0, pupil: 0.95, look: [0, 0], mouth: 'smile', mo: 1 }, o); }
// each beat returns {p: pose, f: face, root: {pos, rot|quat}}
function beatWater(u, t) {
  const p = basePose(); const hum = Math.sin(t * 5);
  p.spine = [0.18, 0.05, hum * 0.04]; p.neck = [0.15, 0, 0]; p.head = [0.12 + hum * 0.03, 0.05, -hum * 0.06];
  p.shR = [-1.05, 0, -0.15]; p.elR = [-0.55, 0, 0]; p.shL = [0.1, 0, 0.55]; p.elL = [-1.9, 0.3, 0];
  p.hipL = [0.05, 0, 0.05]; p.hipR = [-0.08, 0, -0.05]; p.knR = [0.15, 0, 0];
  return { p, f: face({ lid: 0.55, mouth: 'smile', look: [0, -0.4], browY: 0.01 }), root: { pos: V(0.75, 0, 0.25), rot: [0, -PI / 2 + 0.25, 0] } };
}
function beatNotice(u, t) {
  const r = beatWater(0, t); const p = r.p;
  const turn = sstep(0.3, 0.41, u);                       // head snaps toward the tornado
  const shock = sstep(0.39, 0.44, u);
  p.head = [lerp(p.head[0], -0.2, turn), lerp(0.05, -1.05, turn), lerp(p.head[2], 0.08, turn)]; p.neck = [lerp(0.15, -0.1, turn), lerp(0, -0.35, turn), 0];
  p.spine = [lerp(0.18, -0.12, shock), lerp(0.05, -0.25, turn), 0];
  const grab = sstep(1.3, 1.5, u * 2);                     // reaches up for the hat as it flies
  p.shL = [lerp(0.1, -2.6, grab), 0, lerp(0.55, 0.3, grab)]; p.elL = [lerp(-1.9, -0.3, grab), 0, 0];
  p.shR = [lerp(-1.05, -0.6, shock), 0, -0.3]; p.elR = [lerp(-0.55, -0.2, shock), 0, 0];
  const tr = shock * 0.03; p.spine[2] += Math.sin(t * 70) * tr; p.head[2] += Math.sin(t * 61) * tr;
  const dart = sstep(0.19, 0.25, u);
  const f = face({ lid: lerp(0.55, 0, sstep(0.12, 0.17, u)), look: [lerp(0, -0.9, dart) * (1 - turn * 0.8), lerp(-0.4, 0.1, dart)],
    open: lerp(1, 1.3, shock), pupil: lerp(0.95, 0.55, shock), browY: lerp(0.01, 0.07, shock), browTilt: lerp(0, 0.35, shock),
    mouth: shock > 0.4 ? 'O' : 'smile', mo: lerp(0.4, 1.4, shock) });
  return { p, f, root: r.root };
}
function runCycle(t, speed, lean) {
  const p = basePose(); const ph = t * speed;
  const s = Math.sin(ph), c = Math.cos(ph);
  p.hipL = [-0.9 * s - 0.1, 0, 0.04]; p.hipR = [0.9 * s - 0.1, 0, -0.04];
  p.knL = [0.6 + 0.7 * Math.max(0, c), 0, 0]; p.knR = [0.6 + 0.7 * Math.max(0, -c), 0, 0];
  p.shL = [0.95 * s, 0, 0.3]; p.shR = [-0.95 * s, 0, -0.3]; p.elL = [-1.2, 0, 0]; p.elR = [-1.2, 0, 0];
  p.spine = [lean, Math.sin(ph) * 0.15, 0]; p.head = [-0.35, -Math.sin(ph) * 0.1, 0];
  return p;
}
function beatRun(u, t) {
  const lt = t - CUTS[2];
  const p = runCycle(t, 19, 0.55);
  const zz = 0.35 + lt * 0.62 + Math.sin(lt * 4) * 0.06;    // churning legs, little progress (the tornado pulls back)
  const lunge = sstep(2.95, 3.4, lt);
  if (lunge > 0) { p.shL = [lerp(p.shL[0], -2.2, lunge), 0, 0.1]; p.shR = [lerp(p.shR[0], -2.2, lunge), 0, -0.1]; p.elL = [lerp(-1.2, -0.2, lunge), 0, 0]; p.elR = [lerp(-1.2, -0.2, lunge), 0, 0]; p.spine[0] = lerp(0.55, 0.8, lunge); }
  const bob = Math.abs(Math.sin(t * 19)) * 0.07;
  const z = lerp(zz, 2.35, lunge);
  const f = face({ mouth: 'O', mo: 1.2 + Math.sin(t * 13) * 0.2, open: 1.25, pupil: 0.6, browY: 0.05, browTilt: 0.45, look: [0, 0.2] });
  return { p, f, root: { pos: V(0.62, bob, z), rot: [0, -0.05 + Math.sin(t * 9.5) * 0.05, 0] } };
}
const flagBasis = new THREE.Matrix4().makeBasis(V(0, 1, 0), V(0, 0, 1), V(1, 0, 0));
function beatFlag(u, t) {
  const lt = t - CUTS[3];
  const p = basePose();
  p.shL = [-3.05, 0, 0.12]; p.shR = [-3.05, 0, -0.12]; p.elL = [-0.05, 0, 0]; p.elR = [-0.05, 0, 0];
  const k1 = Math.sin(t * 14), k2 = Math.sin(t * 14 + 1.8);
  p.hipL = [-0.5 * k1, 0, 0.25]; p.knL = [0.5 + 0.5 * k1, 0, 0]; p.hipR = [-0.5 * k2, 0, -0.25]; p.knR = [0.5 + 0.5 * k2, 0, 0];
  p.spine = [Math.sin(t * 9) * 0.15, 0, 0];
  const cowLook = sstep(1.25, 1.6, lt) * (1 - sstep(2.9, 3.2, lt));
  p.head = [-0.2, lerp(0.3, -0.9, cowLook), 0];
  const creak = sstep(3.25, 3.4, lt);
  const f = face({ mouth: creak > 0.5 ? 'O' : (cowLook > 0.5 ? 'flat' : 'grit'), mo: 1 + creak * 0.4, open: lerp(lerp(0.85, 1.0, cowLook), 1.35, creak), lid: cowLook > 0.3 ? 0.35 : 0,
    browY: lerp(-0.02, 0.07, creak), browTilt: lerp(-0.35, 0.35, Math.max(creak, cowLook * 0.5)), pupil: lerp(0.95, 0.55, creak), look: [lerp(0, -0.7, cowLook), 0] });
  // the body streams from the grip toward the funnel, flapping like a flag
  const flap = new THREE.Quaternion().setFromAxisAngle(V(1, 0, 0), Math.sin(t * 10.5) * 0.32 + Math.sin(t * 23) * 0.06 - 0.12);
  const twist = new THREE.Quaternion().setFromAxisAngle(V(0, 1, 0), Math.sin(t * 6.3) * 0.18);
  const q = new THREE.Quaternion().setFromRotationMatrix(flagBasis).premultiply(flap).premultiply(twist);
  // gripping point when arms are up: about 1.72 above the root
  const pos = GRIP.clone().sub(V(0, 1.72, 0).applyQuaternion(q));
  return { p, f, root: { pos, quat: q } };
}
function flyPath(t) {
  const lt = t - CUTS[4]; const k = sstep(0, 1.8, lt);
  const C = tornadoPos(t); const ang = 1.4 + lt * 1.6; const rad = lerp(10, 8.5, k);
  const target = V(C.x + Math.cos(ang) * rad + 2, 2 + lt * 6.5, C.z + Math.sin(ang) * rad);
  const e = sstep(0, 0.9, lt);
  return GRIP.clone().lerp(target, e * e);
}
function beatFly(u, t) {
  const lt = t - CUTS[4];
  const p = basePose();
  p.shL = [-2.6 + Math.sin(t * 17) * 0.9, 0, 0.6 + Math.sin(t * 13) * 0.4]; p.shR = [-2.4 + Math.sin(t * 15 + 1) * 0.9, 0, -0.6 - Math.sin(t * 11) * 0.4];
  p.elL = [-0.6 + Math.sin(t * 19) * 0.5, 0, 0]; p.elR = [-0.6 + Math.sin(t * 21) * 0.5, 0, 0];
  p.hipL = [-1.1 * Math.sin(t * 16), 0, 0.3]; p.hipR = [1.1 * Math.sin(t * 16), 0, -0.3]; p.knL = [0.9 + 0.5 * Math.sin(t * 16), 0, 0]; p.knR = [0.9 - 0.5 * Math.sin(t * 16), 0, 0];
  const pos = flyPath(t); const rot = [lt * 3.1 - 1.4, lt * 4.3, Math.sin(lt * 5) * 0.8];
  const f = face({ mouth: 'O', mo: 1.5, open: 1.35, pupil: 0.45, browY: 0.08, browTilt: 0.4, look: [Math.cos(t * 25) * 0.6, Math.sin(t * 25) * 0.6] });
  return { p, f, root: { pos: pos.sub(V(0, 1.0, 0)), rot } };
}
function beatLand(u, t) {
  const lt = t - CUTS[5];
  const p = basePose();
  const fall = clamp((lt - 0.45) / 0.3);
  const k1 = Math.sin(t * 15), k2 = Math.sin(t * 15 + 2);
  const landed = fall >= 1;
  p.hipL = [landed ? 0.3 * k1 : -0.4, 0, 0.35]; p.hipR = [landed ? 0.3 * k2 : 0.4, 0, -0.35]; p.knL = [landed ? 0.7 + 0.6 * k1 : 0.3, 0, 0]; p.knR = [landed ? 0.7 + 0.6 * k2 : 0.3, 0, 0];
  p.shL = [-2.9, 0, 0.2]; p.shR = [-2.9, 0, -0.2];
  const B = heroBale.position;
  const y = landed ? 2.05 - Math.exp(-(lt - 0.75) * 9) * Math.sin((lt - 0.75) * 30) * 0.12 : lerp(10, 2.05, fall * fall);
  return { p, f: face({ mouth: 'O' }), root: { pos: V(B.x, y, B.z), rot: [PI, 0.4, Math.sin(t * 3) * 0.05] } };
}
const BEATS = [beatWater, beatNotice, beatRun, beatFlag, beatFly, beatLand];
function beatIndex(t) { for (let i = 0; i < CUTS.length - 1; i++) if (t < CUTS[i + 1]) return i; return BEATS.length - 1; }
function evalBeat(i, t) { return BEATS[i]((t - CUTS[i]) / (CUTS[i + 1] - CUTS[i]), t); }

const tmpE = new THREE.Euler();
function applyPose(r) {
  const J = gus.J;
  for (const k of Object.keys(r.p)) { const a = r.p[k]; if (J[k]) J[k].rotation.set(a[0], a[1], a[2]); }
  if (r.root.quat) gus.root.quaternion.copy(r.root.quat); else gus.root.rotation.set(...r.root.rot, 'YXZ');
  gus.root.position.copy(r.root.pos);
  const F = gus.F, f = r.f;
  for (const [s, e] of [[1, F.L], [-1, F.R]]) {
    e.white.scale.set(f.open, 1.15 * f.open, 0.6);
    e.pup.position.set(f.look[0] * 0.035, f.look[1] * 0.035, 0.045 * f.open); e.pup.scale.setScalar(f.pupil);
    e.lid.rotation.x = lerp(-PI * 0.5, 0.1, f.lid); e.lid.visible = f.lid > 0.02;
    e.brow.position.y = 0.27 + 0.17 + f.browY; e.brow.rotation.z = s * f.browTilt;
  }
  F.smile.visible = f.mouth === 'smile' || f.mouth === 'flat'; F.smile.scale.set(1, f.mouth === 'flat' ? 0.15 : 1, 1);
  F.O.visible = f.mouth === 'O'; F.O.scale.setScalar(f.mo);
  F.grit.visible = f.mouth === 'grit';
}

// ---------- cameras ----------
const shake = (t, amt) => V(n1(t * 23) * amt, n1(t * 19 + 3) * amt, n1(t * 29 + 7) * amt * 0.5);
function cameraAt(t, gusHead) {
  const i = beatIndex(t), lt = t - CUTS[i];
  let pos, look, fov = 50, sh = 0.02;
  if (i === 0) { const k = sstep(0, 2.6, lt); pos = V(lerp(-0.6, -0.35, k), lerp(0.45, 0.5, k), lerp(2.85, 2.35, k)); look = V(lerp(1.3, 1.0, k), lerp(2.4, 2.0, k), -8); fov = 58; sh = 0.015; }
  else if (i === 1) { const k = sstep(0, 2, lt); pos = gusHead.clone().add(V(lerp(-1.25, -0.95, k), lerp(-0.12, -0.02, k), lerp(-1.45, -1.15, k)));
    look = gusHead.clone().add(V(0.05, -0.12, 0));
    if (lt > 1.3) { const w = sstep(1.3, 1.75, lt); look.lerp(hat.position, w * 0.6); pos.y += w * 0.15; } fov = 42; sh = lt > 0.85 ? 0.03 : 0.006; }
  else if (i === 2) { const z = gus.root.position.z; pos = V(lerp(1.3, 1.05, lt / 3.4), lerp(1.55, 1.45, lt / 3.4), z + lerp(3.4, 2.9, lt / 3.4)); look = V(0.5, 1.55, z - 6); fov = 60; sh = 0.035; }
  else if (i === 3) { const ph = lerp(-0.25, 1.05, sstep(0, 3.6, lt)); pos = V(0.5 + Math.cos(ph) * 2.7, 0.8 + lt * 0.12, 2.2 + Math.sin(ph) * 2.7); look = V(0.55, 1.15, 2.15); fov = 52; sh = 0.035; }
  else if (i === 4) { const g = gus.root.position; const a = 0.6 + lt * 0.8; const C = tornadoPos(t); const out = V(g.x - C.x, 0, g.z - C.z).normalize(); const side = V(-out.z, 0, out.x);
    pos = g.clone().add(out.multiplyScalar(3.6)).add(side.multiplyScalar(Math.sin(a) * 1.2)).add(V(0, -0.8 - lt * 0.4, 0)); look = g.clone(); fov = 56; sh = 0.06; }
  else { const k = sstep(0, 1.6, lt); pos = V(lerp(0.9, 0.7, k), lerp(0.55, 0.7, k), lerp(2.6, 2.2, k)); look = V(-0.6, lerp(1.1, 1.3, k), -1.1); fov = 50; sh = 0.002; }
  pos.add(shake(t, sh)); camera.position.copy(pos); camera.fov = fov; camera.updateProjectionMatrix(); camera.lookAt(look);
}

// ---------- per-frame update ----------
const m4 = new THREE.Matrix4(), q4 = new THREE.Quaternion(), s4 = new THREE.Vector3(), p4 = new THREE.Vector3(), e4 = new THREE.Euler();
function update(t) {
  const calm = sstep(13.4, 13.5, t);
  const wind = windAt(t), fl = flashAt(t);
  windU.time.value = t; windU.wind.value = wind;
  const C = tornadoPos(t);
  // sky / fog / light
  skyU.storm.value = 1 - calm * 0.75; skyU.flash.value = fl * 0.9;
  scene.fog.color.copy(FOG_STORM).lerp(FOG_CALM, calm * 0.8).lerp(new THREE.Color(0xc8d0e0), fl * 0.5);
  scene.fog.density = lerp(0.011, 0.006, calm);
  hemi.intensity = lerp(1.5, 2.0, calm) + fl * 2.2;
  key.color.set(calm > 0.5 ? 0xffd2a0 : 0xdfe8d8); key.intensity = lerp(1.3, 2.6, calm);
  bolt.intensity = fl * 4;
  porch.intensity = calm > 0.5 ? 0 : 6 * (0.75 + 0.25 * Math.sin(t * 37) * Math.sin(t * 13));
  grade.uniforms.frame.value = Math.round(t * FPS); grade.uniforms.warm.value = calm * 0.8;
  bloom.strength = 0.33 + fl * 0.5 + calm * 0.15;
  rays.children.forEach((c, i) => c.material.opacity = calm * 0.07 * (0.8 + 0.2 * Math.sin(t * 2 + i)));
  // lightning bolt next to the funnel
  boltG.visible = fl > 0.25 && t < 13.4; const li = LIGHTNING.reduce((a, l, i) => t >= l ? i : a, 0);
  boltG.position.set(C.x + [-14, 12, -9, 16, -12][li], 45, C.z + [-6, -8, -4, -12, -6][li]);
  // funnel
  const fade = t < 13.4 ? 1 : 0.55;
  for (let i = 0; i < NP; i++) { const d = pdata[i];
    const hh = t < 13.4 ? d.h : 10 + d.h * 0.85;
    const a = d.a + t * (2.6 - hh / TOP * 1.6) * d.sp; const A = axis(hh, t, C); const r = funnelR(hh) * d.r * fade;
    p4.set(A.x + Math.cos(a) * r, A.y, A.z + Math.sin(a) * r); const s = (0.9 + r * 0.33) * d.s * (t < 13.4 ? 1 : 0.6);
    e4.set(a, a * 0.7, 0); q4.setFromEuler(e4); s4.set(s, s * 0.8, s); m4.compose(p4, q4, s4); puffs.setMatrixAt(i, m4); }
  puffs.instanceMatrix.needsUpdate = true;
  for (let i = 0; i < NB; i++) { const d = bdata[i]; const a = d.a + t * 1.6 * d.sp; const r = d.r * (t < 13.4 ? 1 : 0);
    p4.set(C.x + Math.cos(a) * r, d.h + Math.sin(t * 3 + d.a) * 0.4, C.z + Math.sin(a) * r); const s = d.s * (t < 13.4 ? 1 : 0.001);
    q4.setFromEuler(e4.set(a, a, 0)); s4.set(s, s * 0.7, s); m4.compose(p4, q4, s4); base.setMatrixAt(i, m4); }
  base.instanceMatrix.needsUpdate = true;
  for (let i = 0; i < NC; i++) { const d = cdata[i]; const a = d.a + t * 0.12;
    p4.set(C.x + Math.cos(a) * d.r, d.h, C.z + Math.sin(a) * d.r); s4.set(d.s, d.s * 0.45, d.s); q4.identity(); m4.compose(p4, q4, s4); ceil.setMatrixAt(i, m4); }
  ceil.instanceMatrix.needsUpdate = true; ceil.material.color.set(calm > 0.5 ? 0x8a8070 : 0xffffff);
  { const P = core.geometry.attributes.position; const arr = P.array;
    for (let i = 0; i < arr.length; i += 3) { const y0 = coreBase[i + 1] + TOP / 2; const k = y0 / TOP; const A = axis(y0, t, C);
      const r = funnelR(y0) * 0.72 * fade; const ang = Math.atan2(coreBase[i + 2], coreBase[i]) + t;
      arr[i] = A.x + Math.cos(ang) * r; arr[i + 1] = A.y + (t < 13.4 ? 0 : 10); arr[i + 2] = A.z + Math.sin(ang) * r; }
    P.needsUpdate = true; core.geometry.computeVertexNormals(); core.geometry.computeBoundingSphere(); }
  // debris around the funnel
  for (const d of DEB) { const h = ((d.h + t * d.climb) % 36) + 0.5; const a = d.a + t * d.w; const A = axis(h, t, C); const r = funnelR(h) + d.dr;
    d.m.position.set(A.x + Math.cos(a) * r, A.y, A.z + Math.sin(a) * r); d.m.rotation.set(t * d.rx, t * d.ry, 0); d.m.visible = t < 13.4; }
  for (const [g, t0, t1, a, b, sp] of FLY) { const k = (t - t0) / (t1 - t0); g.visible = k >= 0 && k <= 1;
    if (g.visible) { g.position.lerpVectors(a, b, k); g.position.y += Math.sin(k * PI) * 1.2; g.rotation.set(t * sp, t * sp * 0.7, t * sp * 0.3); } }
  // windmill, trees, shutters, wires, mailbox flag
  rotor.rotation.z = -t * (t < 13.4 ? 14 : 1.2); vane.rotation.y = Math.sin(t * 3) * 0.3;
  for (const tr of trees) { const b = wind * 0.12 + Math.sin(t * 6 + tr.ph) * 0.05 * wind; tr.g.rotation.set(-b, 0, Math.sin(t * 4.3 + tr.ph) * 0.03 * wind); tr.top.rotation.set(-b * 0.8, Math.sin(t * 9 + tr.ph) * 0.1 * wind, 0); }
  farm.sh.forEach((s, i) => s.rotation.y = t < 13.4 ? -1.2 - Math.abs(Math.sin(t * 7 + i * 2)) * 1.4 : -2.4);
  for (const w of wires) { const pts = w.l.geometry.attributes.position; for (let i = 0; i < 13; i++) { const k = i / 12;
    pts.setXYZ(i, lerp(w.a.x, w.b.x, k) + w.off, lerp(w.a.y, w.b.y, k) - Math.sin(k * PI) * (0.6 + 0.2 * wind), lerp(w.a.z, w.b.z, k) - Math.sin(k * PI) * Math.sin(t * 5 + w.ph) * 0.5 * wind); }
    pts.needsUpdate = true; }
  flag.rotation.x = Math.sin(t * 20) * 0.3 * wind;
  // rain (slanted toward the funnel), leaves
  const cp = camera.position;
  for (let i = 0; i < NR; i++) { const [x, y0, z, sp] = rainSeed[i]; const fall = (y0 - t * 16 * sp) % 14; const y = (fall + 14) % 14;
    const px = cp.x + x + (t * 3 * sp) % 1, pz = cp.z + z, py = y - 1; const dx = 0.08 * wind, dz = -0.35 * wind;
    rainPos.set([px, py, pz, px + dx, py + 0.55, pz - dz], i * 6); }
  rainGeo.attributes.position.needsUpdate = true; rain.visible = t < 13.4;
  for (let i = 0; i < NL; i++) { const d = ldat[i]; const zz = ((d.o.z - t * d.sp) % 18 + 18) % 18 - 9;
    p4.set(cp.x + d.o.x + Math.sin(t * 3 + d.ph) * 0.8, d.o.y + Math.sin(t * 5 + d.ph) * 0.6, cp.z + zz);
    q4.setFromEuler(e4.set(t * 9 + d.ph, t * 7, d.ph)); s4.setScalar(t < 13.4 ? 1 : 0.001); m4.compose(p4, q4, s4); leaves.setMatrixAt(i, m4); }
  leaves.instanceMatrix.needsUpdate = true;
  // character
  const i = beatIndex(t); let r = evalBeat(i, t);
  if (i > 0 && t - CUTS[i] < 0.2 && i !== 3 && i !== 4 && i !== 5 && i !== 1) {   // blend the run start from the previous pose
    const prev = evalBeat(i - 1, CUTS[i] - 0.001), k = sstep(0, 0.2, t - CUTS[i]);
    for (const j of Object.keys(r.p)) r.p[j] = r.p[j].map((v, n) => lerp(prev.p[j][n], v, k)); }
  applyPose(r);
  // scarf flutter (streams toward the funnel)
  gus.J.scarf.forEach((s, n) => { s.rotation.set(Math.sin(t * 16 - n * 0.9) * 0.35 * wind, Math.sin(t * 12 - n * 1.1) * 0.3 * wind + (n ? 0 : 0.3), 0); });
  gus.root.updateMatrixWorld(true);
  // hat: on the head until 3.9 s, flies into the storm, floats back down at the end onto the boot
  const HAT_OFF = CUTS[1] + 1.32;
  if (t < HAT_OFF) { gus.J.hatAnchor.getWorldPosition(hat.position); gus.J.hatAnchor.getWorldQuaternion(hat.quaternion); hat.visible = true; }
  else if (t < 13.4) { const lt = t - HAT_OFF; const p0 = V(0.75, 1.62, 0.25);
    hat.position.set(p0.x + lt * 1.2 + Math.sin(lt * 6) * 0.3, p0.y + lt * 3.2 + lt * lt * 1.5, p0.z - lt * 2.4 - lt * lt); hat.rotation.set(lt * 7, lt * 11, lt * 5); hat.visible = true; }
  else { const lt = t - 13.4; const foot = new THREE.Vector3(); gus.J.ftL.getWorldPosition(foot); foot.y += 0.12;
    const k = sstep(0.6, 1.45, lt); const start = V(foot.x - 1.2, 5.5, foot.z + 0.4);
    hat.position.lerpVectors(start, foot, k); hat.position.x += Math.sin(lt * 5) * 0.5 * (1 - k); hat.rotation.set(Math.sin(lt * 5) * 0.5 * (1 - k), lt, Math.sin(lt * 4) * 0.4 * (1 - k)); hat.visible = lt > 0.5; }
  // watering can: in the hand until 4.0 s, then lands upright by the flower (and stays there)
  const CAN_DROP = CUTS[1] + 1.4;
  if (t < CAN_DROP) { gus.J.handR.getWorldPosition(can.position); can.position.y -= 0.12; can.rotation.set(0, -PI / 2 + 0.25 + PI, beatIndex(t) === 0 ? -0.45 : -0.1); }
  else { const k = clamp((t - CAN_DROP) / 0.35); can.position.set(0.35, lerp(0.75, 0.11, k * k), 0.3); can.rotation.set(0, 1.2, 0); }
  // water drops while watering
  for (let n = 0; n < 24; n++) { if (t < CUTS[1] + 0.5) { const sp = can.localToWorld(V(0.33, 0.12, 0)); const k = ((t * 2.2 + n / 24) % 1);
      p4.set(sp.x - k * 0.25 + Math.sin(n) * 0.02, sp.y - k * k * 0.9, sp.z + Math.cos(n * 3) * 0.02); s4.setScalar(1); } else s4.setScalar(0.0001);
    m4.compose(p4, q4.identity(), s4); drops.setMatrixAt(n, m4); }
  drops.instanceMatrix.needsUpdate = true;
  // fence post: in the ground, rips out at 11.8 s and flies with Gus (he never lets go)
  if (t < 11.75) { post.position.set(0.6, 0, 3); post.rotation.set(0, 0, 0); if (t > 11.3) post.rotation.x = Math.sin(t * 60) * 0.04 * sstep(11.3, 11.7, t); }
  else if (t < 13.4) { const g = new THREE.Vector3(); gus.J.handL.getWorldPosition(g); post.position.copy(g).add(V(0, -0.95, 0)); post.rotation.set(t * 3, t * 2, 0); }
  else post.visible = false;
  // the cow drifts past during the flag beat and stares at Gus
  { const k = (t - 9.0) / 2.4; cow.visible = k >= 0 && k <= 1.15;
    if (cow.visible) { cow.position.set(lerp(-4.2, 4.5, k), 1.25 + Math.sin(k * PI) * 0.7, lerp(0.2, -0.6, k)); cow.rotation.set(Math.sin(t * 1.3) * 0.25, PI + 0.3 - k * 0.6, Math.sin(t * 0.9) * 0.4 + 0.5);
      const gp = new THREE.Vector3(); gus.J.head.getWorldPosition(gp); cowHead.lookAt(gp); cowHead.rotateY(-PI / 2);
      cowEyes.forEach(e => e.position.y = 0); cowLegs.forEach((l, n) => l.rotation.x = Math.sin(t * 8 + n) * 0.5); cowTail.rotation.x = Math.sin(t * 12) * 0.8; } }
  // hero bale squash on impact
  const imp = t - (CUTS[5] + 0.75); heroBale.scale.set(1, imp > 0 ? 1 - Math.exp(-imp * 8) * 0.25 : 1, 1);
  // shadow follows the action
  const focus = gus.root.position; key.target.position.set(focus.x, 0, focus.z); key.position.set(focus.x - 12, 22, focus.z + 10);
  // camera
  const hp = new THREE.Vector3(); gus.J.head.getWorldPosition(hp); hp.y += 0.27;
  cameraAt(t, hp);
}

window.renderFrame = (f) => { update(f / FPS); composer.render(); return renderer.domElement.toDataURL('image/jpeg', 0.95); };
window.FRAMES = Math.round(15 * FPS);
window.ready = true;
