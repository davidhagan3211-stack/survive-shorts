// Engine core: maths, keyframes, procedural textures, cartoon materials, renderer + post-processing, lighting rig.
// Everything is deterministic (seeded): a frame depends only on its time.
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
export { THREE };

export const PI = Math.PI;
export const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, k) => a + (b - a) * k;
export const sstep = (a, b, x) => { x = clamp((x - a) / (b - a)); return x * x * (3 - 2 * x); };
export const ease = x => x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
export const n1 = x => Math.sin(x) * 0.6 + Math.sin(x * 2.31 + 1.7) * 0.3 + Math.sin(x * 5.13 + 0.4) * 0.1;
export function rng(seed = 1) {
  let s = seed | 0;
  const f = () => { s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  f.range = (a, b) => a + (b - a) * f(); f.pick = a => a[Math.floor(f() * a.length)]; return f;
}
// keys([[t, value], ...], t): smooth interpolation of numbers or arrays; values hold before/after the ends
export function keys(arr, t, mode = 'smooth') {
  if (!arr || !arr.length) return undefined;
  if (t <= arr[0][0]) return arr[0][1];
  for (let i = 0; i < arr.length - 1; i++) {
    const [t0, a] = arr[i], [t1, b] = arr[i + 1];
    if (t < t1) { let k = (t - t0) / (t1 - t0); if (mode === 'smooth') k = k * k * (3 - 2 * k); else if (mode === 'ease') k = ease(k);
      if (mode === 'step') return a;
      return Array.isArray(a) ? a.map((v, j) => typeof v === 'number' ? lerp(v, b[j], k) : (k < 0.5 ? v : b[j])) : typeof a === 'number' ? lerp(a, b, k) : (k < 0.5 ? a : b); }
  }
  return arr[arr.length - 1][1];
}
// piecewise-linear time warp: [[videoT, storyT], ...]
export function warp(arr, t) { if (!arr) return t; return keys(arr, t, 'linear'); }

// ---------- procedural textures (canvas, seeded) ----------
const texCache = new Map();
export function canvasTex(id, w, h, draw, rep = [1, 1]) {
  const key = id + rep.join('x');
  if (texCache.has(key)) return texCache.get(key);
  const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'); draw(g, w, h, rng(hash(id)));
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(...rep); t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 4; texCache.set(key, t); return t;
}
function hash(s) { let h = 2166136261; for (const ch of s) h = Math.imul(h ^ ch.charCodeAt(0), 16777619); return h; }
const shade = (hex, k) => { const c = new THREE.Color(hex); c.multiplyScalar(k); return '#' + c.getHexString(); };
function speckle(g, w, h, r, base, n, amt) { for (let i = 0; i < n; i++) { g.fillStyle = shade(base, 1 + (r() - 0.5) * amt); g.globalAlpha = 0.35; const s = r() * 6 + 2; g.fillRect(r() * w, r() * h, s, s); } g.globalAlpha = 1; }
export const TEX = {
  plaster: (col) => canvasTex('plaster' + col, 256, 256, (g, w, h, r) => { g.fillStyle = col; g.fillRect(0, 0, w, h); speckle(g, w, h, r, col, 900, 0.25);
    for (let i = 0; i < 5; i++) { g.fillStyle = shade(col, 0.88); g.globalAlpha = 0.25; g.beginPath(); g.ellipse(r() * w, h - r() * 40, 30 + r() * 50, 10 + r() * 20, 0, 0, PI * 2); g.fill(); } g.globalAlpha = 1; }),
  brick: (col) => canvasTex('brick' + col, 256, 256, (g, w, h, r) => { g.fillStyle = '#d8cbb8'; g.fillRect(0, 0, w, h);
    for (let y = 0; y < 16; y++) for (let x = -1; x < 8; x++) { g.fillStyle = shade(col, 0.85 + r() * 0.3); g.fillRect(x * 32 + (y % 2) * 16 + 2, y * 16 + 2, 28, 12); } }),
  tiles: (col) => canvasTex('tiles' + col, 256, 256, (g, w, h, r) => { g.fillStyle = shade(col, 0.7); g.fillRect(0, 0, w, h);
    for (let y = 0; y < 10; y++) for (let x = -1; x < 9; x++) { g.fillStyle = shade(col, 0.85 + r() * 0.3); g.beginPath(); g.ellipse(x * 30 + (y % 2) * 15 + 15, y * 26 + 20, 15, 18, 0, 0, PI); g.fill(); } }),
  cobble: () => canvasTex('cobble', 512, 512, (g, w, h, r) => { g.fillStyle = '#6e6458'; g.fillRect(0, 0, w, h);
    for (let y = 0; y < 18; y++) for (let x = 0; x < 14; x++) { g.fillStyle = shade('#a69a88', 0.8 + r() * 0.35); g.beginPath();
      g.ellipse(x * 38 + (y % 2) * 19 + r() * 4, y * 29 + r() * 4, 16 + r() * 3, 12 + r() * 2, r() * 0.4, 0, PI * 2); g.fill();
      g.fillStyle = 'rgba(255,255,255,0.12)'; g.beginPath(); g.ellipse(x * 38 + (y % 2) * 19 - 4, y * 29 - 4, 8, 5, 0, 0, PI * 2); g.fill(); } }, [1, 6]),
  planks: (col = '#9a6b42') => canvasTex('planks' + col, 256, 256, (g, w, h, r) => { for (let i = 0; i < 8; i++) { g.fillStyle = shade(col, 0.85 + r() * 0.3); g.fillRect(0, i * 32, w, 30);
    g.strokeStyle = shade(col, 0.7); g.globalAlpha = 0.4; for (let k = 0; k < 4; k++) { g.beginPath(); g.moveTo(0, i * 32 + 6 + k * 6); g.bezierCurveTo(w * 0.3, i * 32 + r() * 30, w * 0.6, i * 32 + r() * 30, w, i * 32 + 6 + k * 6); g.stroke(); } g.globalAlpha = 1;
    g.fillStyle = '#3a2a1a'; g.fillRect(0, i * 32 + 30, w, 2); g.beginPath(); g.arc(r() * w, i * 32 + 15, 2.5, 0, PI * 2); g.fill(); } }),
  stripes: (a, b) => canvasTex('stripes' + a + b, 128, 128, (g, w, h) => { for (let i = 0; i < 8; i++) { g.fillStyle = i % 2 ? b : a; g.fillRect(i * 16, 0, 16, h); } }),
  grass: () => canvasTex('grass', 256, 256, (g, w, h, r) => { g.fillStyle = '#6f9a3c'; g.fillRect(0, 0, w, h); speckle(g, w, h, r, '#6f9a3c', 1800, 0.35); }, [20, 20]),
  sand: () => canvasTex('sand', 256, 256, (g, w, h, r) => { g.fillStyle = '#e7d3a1'; g.fillRect(0, 0, w, h); speckle(g, w, h, r, '#e7d3a1', 1500, 0.2); }, [12, 12]),
  sea: () => canvasTex('sea', 512, 512, (g, w, h, r) => { const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, '#2f9fc4'); gr.addColorStop(1, '#2789b0'); g.fillStyle = gr; g.fillRect(0, 0, w, h);
    g.strokeStyle = 'rgba(255,255,255,0.55)'; g.lineWidth = 3; for (let i = 0; i < 90; i++) { const x = r() * w, y = r() * h, l = 10 + r() * 30; g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + l / 2, y - 5, x + l, y); g.stroke(); } }, [30, 30]),
  window: () => canvasTex('window', 128, 160, (g, w, h) => { g.fillStyle = '#f2ead8'; g.fillRect(0, 0, w, h); const gr = g.createLinearGradient(0, 0, w, h);
    gr.addColorStop(0, '#9fd4ee'); gr.addColorStop(0.5, '#dff3fb'); gr.addColorStop(1, '#6fb2d6'); g.fillStyle = gr; g.fillRect(10, 10, w - 20, h - 20);
    g.fillStyle = '#f2ead8'; g.fillRect(w / 2 - 4, 10, 8, h - 20); g.fillRect(10, h / 2 - 4, w - 20, 8); g.fillStyle = 'rgba(255,255,255,0.7)'; g.beginPath(); g.moveTo(20, 20); g.lineTo(45, 20); g.lineTo(20, 55); g.fill(); }),
  frosting: (col) => canvasTex('frost' + col, 256, 128, (g, w, h, r) => { g.fillStyle = col; g.fillRect(0, 0, w, h); g.fillStyle = '#fff6fa';
    g.fillRect(0, 0, w, 22); for (let x = 0; x < w; x += 18) { const l = 20 + r() * 40; g.fillRect(x + 3, 0, 12, l); g.beginPath(); g.arc(x + 9, l, 6, 0, PI * 2); g.fill(); }
    for (let i = 0; i < 40; i++) { g.fillStyle = ['#ff5d8f', '#ffd23f', '#5ad1e8', '#8be07a'][i % 4]; g.fillRect(r() * w, 30 + r() * (h - 40), 5, 2.5); } }, [3, 1]),
  sign: (text, bg, fg) => canvasTex('sign' + text, 512, 128, (g, w, h) => { g.fillStyle = bg; g.fillRect(0, 0, w, h); g.strokeStyle = fg; g.lineWidth = 8; g.strokeRect(6, 6, w - 12, h - 12);
    g.fillStyle = fg; g.font = 'bold 64px sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(text, w / 2, h / 2 + 4); }),
};

// ---------- materials ----------
const ramp = (steps) => { const d = new Uint8Array(steps.flatMap(v => [v, v, v, 255])); const t = new THREE.DataTexture(d, steps.length, 1); t.minFilter = t.magFilter = THREE.NearestFilter; t.needsUpdate = true; return t; };
export const RAMP = { char: ramp([95, 170, 225, 255]), soft: ramp([120, 160, 200, 235, 255]) };
export function toon(color, o = {}) { return new THREE.MeshToonMaterial({ color, gradientMap: o.soft ? RAMP.soft : RAMP.char, ...Object.fromEntries(Object.entries(o).filter(([k]) => k !== 'soft')) }); }
export function texMat(map, o = {}) { return new THREE.MeshToonMaterial({ map, gradientMap: RAMP.soft, color: o.color ?? 0xffffff, ...o }); }
export const OUTLINE = new THREE.MeshBasicMaterial({ color: 0x1b1620, side: THREE.BackSide });
// mesh with an inverted-hull outline (ol = world thickness); cast/receive shadows
export function mk(geo, mat, { ol = 0.02, cast = true, recv = true } = {}) {
  const m = new THREE.Mesh(geo, typeof mat === 'number' || typeof mat === 'string' ? toon(mat) : mat);
  m.castShadow = cast; m.receiveShadow = recv;
  if (ol) { geo.computeBoundingBox(); const s = new THREE.Vector3(); geo.boundingBox.getSize(s);
    const o = new THREE.Mesh(geo, OUTLINE); o.scale.set(1 + 2 * ol / Math.max(s.x, 1e-3), 1 + 2 * ol / Math.max(s.y, 1e-3), 1 + 2 * ol / Math.max(s.z, 1e-3)); o.castShadow = false; o.receiveShadow = false; m.add(o); }
  return m;
}
export const at = (o, x, y, z) => { o.position.set(x, y, z); return o; };
export function grp(parent, x = 0, y = 0, z = 0) { const g = new THREE.Group(); g.position.set(x, y, z); if (parent) parent.add(g); return g; }

// ---------- stage: renderer, camera, post ----------
export function createStage(W, H) {
  const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(1); renderer.setSize(W, H); renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.08; document.body.appendChild(renderer.domElement);
  const scene = new THREE.Scene(); const camera = new THREE.PerspectiveCamera(45, W / H, 0.05, 1500);
  scene.fog = new THREE.Fog(0xbfe0ef, 70, 420);
  const composer = new EffectComposer(renderer); composer.setPixelRatio(1); composer.setSize(W, H);
  composer.addPass(new RenderPass(scene, camera));
  const bloom = new UnrealBloomPass(new THREE.Vector2(W, H), 0.25, 0.4, 0.92); composer.addPass(bloom);
  const grade = new ShaderPass({ uniforms: { tDiffuse: { value: null }, frame: { value: 0 }, flash: { value: 0 }, vig: { value: 0.32 } },
    vertexShader: 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: `uniform sampler2D tDiffuse; uniform float frame, flash, vig; varying vec2 vUv;
      float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233)) + frame*0.618)*43758.5453); }
      void main(){ vec4 c = texture2D(tDiffuse, vUv); vec2 d = vUv-0.5; d.x *= 0.6;
        c.rgb *= mix(1.0-vig, 1.0, smoothstep(0.78, 0.25, length(d)));
        c.rgb = mix(c.rgb, c.rgb*vec3(1.05,1.0,0.93), 0.6);             // warm cartoon grade
        c.rgb = (c.rgb-0.5)*1.06+0.5;
        c.rgb += flash + (h(vUv*vec2(1080.,1920.))-0.5)*0.02;
        gl_FragColor = c; }` });
  composer.addPass(grade); composer.addPass(new OutputPass());
  return { renderer, scene, camera, composer, bloom, grade, W, H };
}

// warm sun with soft shadows that follow the action, sky/ground fill, cool rim from behind
export function lightRig(scene) {
  const hemi = new THREE.HemisphereLight(0xcfe8ff, 0x7a6a4a, 1.25); scene.add(hemi);
  const sun = new THREE.DirectionalLight(0xfff0d2, 2.6); sun.castShadow = true; sun.shadow.mapSize.set(4096, 4096);
  Object.assign(sun.shadow.camera, { left: -22, right: 22, top: 22, bottom: -22, near: 1, far: 160 }); sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.02; sun.shadow.radius = 3;
  scene.add(sun, sun.target);
  const rim = new THREE.DirectionalLight(0xbfd8ff, 0.9); scene.add(rim, rim.target);
  return { hemi, sun, rim, follow(p) { sun.target.position.copy(p); sun.position.copy(p).add(V(-30, 55, -25)); rim.target.position.copy(p); rim.position.copy(p).add(V(25, 12, 40)); } };
}
