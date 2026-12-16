// Stick Happens ep001 "You Wake Up on a Sinking Cruise Ship" (owner's director pack, 2026-12-16): this episode's sets.
// Original fictional ship, no brand. Built from primitives + the library's CC0 Poly Haven PBR materials/HDRIs/props;
// sea, rain, wave and underwater are procedural shaders. People are the approved 2D stickmen (simple/stickfig.js),
// redrawn per frame for movement (actor()). Shot authority: DIRECTOR_BIBLE.md section 4 (panel numbers in comments).
export function scenes({ THREE, V, PI, P, S, scene, camera, renderer, composer, bloom, grade, cam, add, tick }) {
  const F = window.StickFig;
  const Mt = (c, o = {}) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.6, ...o });
  const Bs = (c, o = {}) => new THREE.MeshBasicMaterial({ color: c, toneMapped: false, ...o });
  const mesh = (g, m, x = 0, y = 0, z = 0, par = scene) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); o.castShadow = o.receiveShadow = true; par.add(o); return o; };
  const Bx = (w, h, d) => new THREE.BoxGeometry(w, h, d), Cy = (a, b, h, s = 32) => new THREE.CylinderGeometry(a, b, h, s);
  const rnd = (s => () => ((s = (s * 16807) % 2147483647) / 2147483647))(11);
  const ease = u => { u = Math.min(1, Math.max(0, u)); return u * u * (3 - 2 * u); };
  const ctex = (w, h, draw, o = {}) => { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h);
    const t = new THREE.CanvasTexture(c); t.colorSpace = o.linear ? THREE.NoColorSpace : THREE.SRGBColorSpace; t.anisotropy = 8;
    if (o.rep) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(...o.rep); } return t; };
  const light = (Ty, col, k, x, y, z, d = 10, par = scene) => { const l = new Ty(col, k, d, 1.6); l.position.set(x, y, z); par.add(l); return l; };

  // ---------- cast (bible section 3; approved proportions, role clothing only) ----------
  const TEAL = '#17a398', ORANGE = '#f27a1a', NAVY = '#1f2a4a';
  const HERO = { name: 'HERO', h: 1.0, hr: 1.05, shirt: TEAL, body: 'bean', hair: 'none' };
  const HERO_VEST = { ...HERO, vest: ORANGE, under: TEAL };
  const OFF_A = { name: 'OFFICER A', h: 1.04, hr: 1.0, shirt: NAVY, body: 'bean', vest: ORANGE, under: NAVY, hat: 'cap', hatCol: NAVY, hatBadge: '#e0b43a', hair: 'none' };
  const OFF_B = { name: 'OFFICER B', h: 1.02, hr: 1.0, shirt: '#f2c522', body: 'bean', vest: '#f2c522', under: NAVY, hat: 'cap', hatCol: NAVY, hatBadge: '#e0b43a', hair: 'none' };
  const KID = { name: 'CHILD', h: 0.66, hr: 1.22, shirt: '#f5c518', body: 'bean', hair: 'none' };
  const KID_VEST = { ...KID, vest: ORANGE, under: '#f5c518' };
  const PAX = ['#c0392b', '#7d5ba6', '#3d6db3', '#5f8a3a', '#b5528c', '#d98a2b', '#4a4f57'].map((c, i) => ({ name: 'PAX', h: 0.92 + (i % 3) * 0.06, hr: 1.0, shirt: c, body: 'bean', hair: ['none', 'tuft', 'pony', 'none', 'pony', 'tuft', 'none'][i], tieCol: '#e0b43a' }));

  // a stickman card that can be redrawn every frame: o = {ch, x, y, z, h, pose, expr, view, face, back (blank back of head),
  // clip [top, bottom] (canvas fractions kept), extra(g, J, s) (blanket, mug...), tint, ry, fog}
  function actor(o) {
    const cw = 640, chh = 1024, c = document.createElement('canvas'); c.width = cw; c.height = chh; const g = c.getContext('2d');
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
    const hh = (o.h || 1.75) * chh / 860, ww = hh * cw / chh;
    const m = new THREE.Mesh(new THREE.PlaneGeometry(ww, hh), new THREE.MeshBasicMaterial({ map: t, transparent: true, alphaTest: 0.35, color: o.tint ?? 0xffffff, toneMapped: false, side: THREE.DoubleSide, fog: o.fog ?? false }));
    m.renderOrder = 3; scene.add(m); let key = '';
    const place = () => { m.position.set(o.x, (o.y || 0) + hh / 2 - hh * 44 / chh, o.z); m.rotation.y = o.ry ?? Math.atan2(camera.position.x - o.x, camera.position.z - o.z); };
    const draw = () => { const k = JSON.stringify([o.pose, o.expr, o.view, o.face, o.back, o.clip, o.extraKey]); if (k === key) return; key = k;
      g.clearRect(0, 0, cw, chh); g.save(); if (o.clip) { g.beginPath(); g.rect(0, chh * o.clip[0], cw, chh * (o.clip[1] - o.clip[0])); g.clip(); }
      const pose = typeof o.pose === 'string' ? { ...F.POSES[o.pose] } : { ...(o.pose || F.POSES.stand) };
      const J = F.fig(g, { x: cw / 2, y: 980, H: 860, ch: o.ch, expr: o.expr || 'neutral', face: o.face || 1, view: o.view || 'front', shadow: false, pose });
      if (o.back) { g.fillStyle = '#fff'; g.strokeStyle = '#161616'; g.lineWidth = 860 * 0.011 * 1.1; g.beginPath(); g.arc(J.head[0], J.head[1], J.r, 0, 7); g.fill(); g.stroke(); }
      if (o.extra) o.extra(g, J, o); g.restore(); t.needsUpdate = true; };
    draw(); place();
    return { m, o, set(st) { Object.assign(o, st); draw(); place(); } };
  }
  const groundBlob = (x, z, w = 0.9, d = 0.45, y = 0.02, k = 0.5) => { const s = P.contactShadow(scene, x, z, w, d, 0, k); s.position.y = y; return s; };
  // pose helpers (degrees from straight down; + = toward the facing side)
  const lerpPose = (a, b, u) => { const r = {}; for (const k of Object.keys(a)) r[k] = Array.isArray(a[k]) ? a[k].map((v, i) => v + (b[k][i] - v) * u) : (typeof a[k] === 'number' ? a[k] + (b[k] - a[k]) * u : a[k]); return r; };
  const runCycle = (ph, k = 1) => { const s = Math.sin(ph), c = Math.cos(ph);
    return { lean: 10 * k, armN: [50 * s * k, 50 * s * k + 70], armF: [-50 * s * k, -50 * s * k + 70], legN: [40 * s * k, 40 * s * k - 50 * Math.max(0, -c) * k], legF: [-40 * s * k, -40 * s * k - 50 * Math.max(0, c) * k] }; };
  const frontRun = (ph) => { const s = Math.sin(ph); return { lean: 0, armN: [30 + 25 * s, 80 + 30 * s], armF: [-30 + 25 * s, -80 + 30 * s], legN: [10 + 6 * s, 10 - 40 * Math.max(0, s)], legF: [-10 + 6 * s, -10 - 40 * Math.max(0, -s)], hip: 0.4 + 0.02 * Math.abs(s) }; };

  // ---------- extras drawn on a card ----------
  const blanket = (g, J) => { const u = J.H, n = J.neck, hp = J.hip; g.save(); g.fillStyle = '#8f9499'; g.strokeStyle = '#161616'; g.lineWidth = 0.011 * 860;
    g.beginPath(); g.moveTo(n[0] - 0.13 * u, n[1] + 0.02 * u); g.quadraticCurveTo(n[0], n[1] - 0.06 * u, n[0] + 0.13 * u, n[1] + 0.02 * u);
    g.quadraticCurveTo(hp[0] + 0.2 * u, hp[1] - 0.05 * u, hp[0] + 0.17 * u, hp[1] + 0.2 * u); g.lineTo(hp[0] - 0.17 * u, hp[1] + 0.2 * u);
    g.quadraticCurveTo(hp[0] - 0.2 * u, hp[1] - 0.05 * u, n[0] - 0.13 * u, n[1] + 0.02 * u); g.closePath(); g.fill(); g.stroke();
    g.strokeStyle = 'rgba(40,44,48,0.55)'; g.lineWidth = 4; for (const dx of [-0.08, 0.03, 0.1]) { g.beginPath(); g.moveTo(n[0] + dx * u, n[1] + 0.1 * u); g.quadraticCurveTo(n[0] + (dx + 0.03) * u, hp[1] - 0.05 * u, n[0] + (dx - 0.01) * u, hp[1] + 0.15 * u); g.stroke(); }
    g.restore(); };
  const mug = (g, J, side = 1) => { const u = J.H, x = J.neck[0] + side * 0.02 * u, y = J.neck[1] + 0.2 * u; g.save(); g.fillStyle = '#f2efe6'; g.strokeStyle = '#161616'; g.lineWidth = 7;
    g.beginPath(); g.roundRect(x - 0.035 * u, y - 0.045 * u, 0.07 * u, 0.075 * u, 6); g.fill(); g.stroke();
    g.fillStyle = '#161616'; for (const dx of [-0.05, 0.05]) { g.beginPath(); g.ellipse(x + dx * u, y, 0.026 * u, 0.019 * u, 0, 0, 7); g.fill(); }   // mitten hands on the mug
    g.strokeStyle = 'rgba(255,255,255,0.9)'; g.lineWidth = 5; for (const dx of [-0.012, 0.014]) { g.beginPath(); g.moveTo(x + dx * u, y - 0.06 * u); g.bezierCurveTo(x + dx * u + 0.02 * u, y - 0.09 * u, x + dx * u - 0.02 * u, y - 0.12 * u, x + dx * u, y - 0.15 * u); g.stroke(); }
    g.restore(); };
  const sweat = (g, J, o) => { const u = J.r; g.fillStyle = '#5aa9e6'; const x = J.head[0] + (o.face || 1) * -0.85 * u, y = J.head[1] - 0.45 * u;
    g.beginPath(); g.moveTo(x, y - 0.16 * u); g.quadraticCurveTo(x + 0.11 * u, y, x, y + 0.08 * u); g.quadraticCurveTo(x - 0.11 * u, y, x, y - 0.16 * u); g.fill(); };
  const alarmTicks = (g, J, o) => { g.save(); g.strokeStyle = '#161616'; g.lineWidth = 9; g.lineCap = 'round'; const d = o.face || 1;
    for (const a of [-50, -75, -100]) { const q = (a + (d < 0 ? -30 : 0)) * PI / 180, r = J.r; g.beginPath(); g.moveTo(J.head[0] + d * Math.cos(q) * r * 1.25, J.head[1] + Math.sin(q) * r * 1.25); g.lineTo(J.head[0] + d * Math.cos(q) * r * 1.55, J.head[1] + Math.sin(q) * r * 1.55); g.stroke(); } g.restore(); };

  // ---------- procedural sea (displaced, lit by the scene; foam on crests) ----------
  const NOISE = `float hsh(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
    float vn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(hsh(i), hsh(i+vec2(1,0)), f.x), mix(hsh(i+vec2(0,1)), hsh(i+vec2(1,1)), f.x), f.y); }
    float fbm(vec2 p){ float a = 0.5, s = 0.; for (int i = 0; i < 5; i++) { s += a*vn(p); p = p*2.03 + 1.7; a *= 0.5; } return s; }`;
  const WAVES = `uniform float uT, uA, uK; varying float vH; varying vec3 vWP;
    float wv(vec2 p, vec2 d, float k, float a, float s){ float x = 0.5 + 0.5*sin(dot(normalize(d), p)*k*uK + uT*s); return a*(2.*x*x - 1.); }
    float waveH(vec2 p){ return uA*(wv(p, vec2(1., .35), .045, 1., .7) + wv(p, vec2(.6, -1.), .09, .55, 1.1) + wv(p, vec2(-.4, 1.), .17, .28, 1.6) + wv(p, vec2(1., 1.), .31, .13, 2.3) + wv(p, vec2(-1., .2), .6, .05, 3.1)); }`;
  function ocean(o = {}) {
    const size = o.size ?? 600, seg = o.seg ?? 320, geo = new THREE.PlaneGeometry(size, size, seg, seg); geo.rotateX(-PI / 2);
    const m = new THREE.MeshStandardMaterial({ color: o.col ?? 0x0a2633, roughness: o.rough ?? 0.14, metalness: 0.0, envMapIntensity: o.env ?? 1.2 });
    const U = { uT: { value: 0 }, uA: { value: o.amp ?? 1.6 }, uK: { value: o.k ?? 1 }, uF: { value: o.foam ?? 0.7 }, uFC: { value: new THREE.Color(o.foamCol ?? 0xd8e4ea) } };
    m.onBeforeCompile = sh => { Object.assign(sh.uniforms, U);
      sh.vertexShader = WAVES + '\n' + sh.vertexShader
        .replace('#include <beginnormal_vertex>', `vec3 _wp = (modelMatrix * vec4(position, 1.)).xyz; float _e = 0.6; float _h = waveH(_wp.xz);
          vec3 objectNormal = normalize(vec3(-(waveH(_wp.xz + vec2(_e, 0.)) - waveH(_wp.xz - vec2(_e, 0.)))/(2.*_e), 1., -(waveH(_wp.xz + vec2(0., _e)) - waveH(_wp.xz - vec2(0., _e)))/(2.*_e)));`)
        .replace('#include <begin_vertex>', `vec3 transformed = position + vec3(0., _h, 0.); vH = _h; vWP = _wp + vec3(0., _h, 0.);`);
      sh.fragmentShader = 'uniform float uT, uA, uF; uniform vec3 uFC; varying float vH; varying vec3 vWP;\n' + NOISE + '\n' + sh.fragmentShader
        .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
          { vec2 q = vWP.xz*0.9 + vec2(uT*0.4, uT*0.25); float e = 0.15; float a = fbm(q), b = fbm(q + vec2(e, 0.)), c = fbm(q + vec2(0., e));
            normal = normalize(normal + (vec3((a - b), 0., (a - c)) / e) * 0.35 * vec3(1., 0., 1.)); }`)
        .replace('#include <color_fragment>', `#include <color_fragment>
          float _f = smoothstep(0.45*uA, 1.15*uA, vH + (fbm(vWP.xz*0.35 + uT*0.15) - 0.5)*0.9*uA); float _s = smoothstep(0.55, 0.85, fbm(vWP.xz*1.7 - uT*0.2));
          diffuseColor.rgb = mix(diffuseColor.rgb, uFC, clamp(_f*uF + _s*_f*0.5 + smoothstep(0.7, 0.9, fbm(vWP.xz*0.9 + 3.))*0.25*uF, 0., 1.));`)
        .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
          roughnessFactor = mix(roughnessFactor, 0.85, clamp(_f*uF, 0., 1.));`); };
    m.customProgramCacheKey = () => 'ocean1';
    const w = new THREE.Mesh(geo, m); w.position.set(o.x ?? 0, o.y ?? 0, o.z ?? 0); w.receiveShadow = true; scene.add(w);
    // the same height in JS (bobbing boats, foam bursts) — keep in step with WAVES
    const wv = (x, z, d, k, a, s, t) => { const L = Math.hypot(d[0], d[1]), v = 0.5 + 0.5 * Math.sin((d[0] / L * x + d[1] / L * z) * k * U.uK.value + t * s); return a * (2 * v * v - 1); };
    w.heightAt = (x, z, t) => U.uA.value * (wv(x, z, [1, .35], .045, 1, .7, t) + wv(x, z, [.6, -1], .09, .55, 1.1, t) + wv(x, z, [-.4, 1], .17, .28, 1.6, t) + wv(x, z, [1, 1], .31, .13, 2.3, t) + wv(x, z, [-1, .2], .6, .05, 3.1, t)) + w.position.y;
    w.U = U; tick(t => { U.uT.value = (o.t0 ?? 0) + t; }); return w;
  }
  // shallow flood water indoors: a flat sheet with moving ripples (normal map), dark tint, mirror-like
  const RIPPLE = ctex(256, 256, (g, w, h) => { const img = g.createImageData(w, h); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const f = (a, b) => Math.sin((x * a + y * b) * 2 * PI / w); const dx = 0.5 * f(3, 1) + 0.3 * f(-2, 5) + 0.2 * f(7, -4), dy = 0.5 * f(1, 3) + 0.3 * f(5, -2) + 0.2 * f(-4, 7);
    const i = (y * w + x) * 4; img.data[i] = 128 + dx * 60; img.data[i + 1] = 128 + dy * 60; img.data[i + 2] = 255; img.data[i + 3] = 255; } g.putImageData(img, 0, 0); }, { linear: true, rep: [6, 6] });
  function flood(w, d, y, o = {}) {
    const n = RIPPLE.clone(); n.needsUpdate = true; n.repeat.set(w / (o.scale ?? 1.4), d / (o.scale ?? 1.4));
    const m = new THREE.MeshStandardMaterial({ color: o.col ?? 0x123c44, roughness: 0.05, metalness: 0.1, transparent: true, opacity: o.opacity ?? 0.78, normalMap: n, normalScale: new THREE.Vector2(0.35, 0.35), envMapIntensity: o.env ?? 1.4, depthWrite: true });
    const p = new THREE.Mesh(new THREE.PlaneGeometry(w, d), m); p.rotation.x = -PI / 2; p.position.set(o.x ?? 0, y, o.z ?? 0); p.receiveShadow = true; p.renderOrder = 2; scene.add(p);
    tick(t => { n.offset.set(t * (o.flow?.[0] ?? 0.05), t * (o.flow?.[1] ?? 0.12)); }); return p;
  }
  // rain streaks around a point: thin lines falling with the wind
  function rain(at, n = 2500, spread = 18, o = {}) {
    const H = o.h ?? 16, pos = new Float32Array(n * 6), base = new Float32Array(n * 3), len = o.len ?? 0.7, wind = o.wind ?? [-3, 0], fall = o.fall ?? 22;
    for (let i = 0; i < n; i++) { base[i * 3] = (rnd() - 0.5) * spread * 2; base[i * 3 + 1] = rnd() * H; base[i * 3 + 2] = (rnd() - 0.5) * spread * 2; }
    const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    const l = new THREE.LineSegments(geo, new THREE.LineBasicMaterial({ color: o.col ?? 0xbfd0dc, transparent: true, opacity: o.opacity ?? 0.38, fog: false, depthWrite: false }));
    l.position.copy(at); l.frustumCulled = false; scene.add(l); const S2 = spread * 2, wrap = (v, m) => ((v % m) + m) % m, dl = [wind[0] / fall * len, len, wind[1] / fall * len];
    const f = t => { for (let i = 0; i < n; i++) { const x = wrap(base[i * 3] + spread + wind[0] * t, S2) - spread, y = wrap(base[i * 3 + 1] - fall * t, H), z = wrap(base[i * 3 + 2] + spread + wind[1] * t, S2) - spread;
      pos.set([x, y, z, x - dl[0], y + dl[1], z - dl[2]], i * 6); } geo.attributes.position.needsUpdate = true; };
    f(0); tick(f); return l;
  }
  // soft white spray / droplets (points) bursting from a point; o: {n, at, dir, spread, t0, life, size}
  const SOFT = ctex(64, 64, (g) => { const r = g.createRadialGradient(32, 32, 0, 32, 32, 31); r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(0.45, 'rgba(255,255,255,0.6)'); r.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = r; g.fillRect(0, 0, 64, 64); });
  function burst(o) {
    const n = o.n ?? 600, pos = new Float32Array(n * 3), vel = []; for (let i = 0; i < n; i++) { const a = rnd() * 2 * PI, s = (0.3 + rnd()) * (o.speed ?? 6);
      vel.push([Math.cos(a) * s * (o.spread ?? 0.5) + (o.dir?.[0] ?? 0) * s, (0.6 + rnd() * 0.8) * s * (o.up ?? 1), Math.sin(a) * s * (o.spread ?? 0.5) + (o.dir?.[2] ?? 0) * s, rnd() * (o.stagger ?? 0.3)]); }
    const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    const mat = new THREE.PointsMaterial({ map: SOFT, size: o.size ?? 0.5, transparent: true, depthWrite: false, opacity: 0, color: o.col ?? 0xe8f0f4, fog: o.fog ?? true });
    const pts = new THREE.Points(geo, mat); pts.position.copy(o.at); pts.frustumCulled = false; scene.add(pts);
    tick(t => { const u = t - (o.t0 ?? 0); mat.opacity = u < 0 ? 0 : Math.max(0, 0.9 * (1 - u / (o.life ?? 2.2)));
      for (let i = 0; i < n; i++) { const [vx, vy, vz, d] = vel[i], s = Math.max(0, u - d); pos[i * 3] = vx * s; pos[i * 3 + 1] = vy * s - 4.9 * s * s; pos[i * 3 + 2] = vz * s; }
      geo.attributes.position.needsUpdate = true; }); return pts;
  }
  function stormSky(o = {}) {
    const t = ctex(1024, 512, (g, w, h) => { const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, o.top || '#0b1119'); gr.addColorStop(0.42, o.mid || '#1d2b38'); gr.addColorStop(0.5, o.hor || '#3a4a58'); gr.addColorStop(1, '#0d151c'); g.fillStyle = gr; g.fillRect(0, 0, w, h);
      for (let i = 0; i < 260; i++) { const x = rnd() * w, y = h * (0.08 + rnd() * 0.4), r = 30 + rnd() * 120, a = 0.04 + rnd() * 0.08, c = rnd() < 0.5 ? '120,140,160' : '20,28,38';
        const rg = g.createRadialGradient(x, y, 0, x, y, r); rg.addColorStop(0, `rgba(${c},${a})`); rg.addColorStop(1, `rgba(${c},0)`); g.fillStyle = rg; g.beginPath(); g.ellipse(x, y, r * 1.8, r * 0.6, 0, 0, 7); g.fill(); } });
    const m = new THREE.Mesh(new THREE.SphereGeometry(900, 48, 24), new THREE.MeshBasicMaterial({ map: t, side: THREE.BackSide, fog: false, toneMapped: false, color: o.k ?? 0xffffff })); scene.add(m);
    scene.fog = new THREE.FogExp2(o.fog ?? 0x1a2630, o.density ?? 0.006); return m;
  }
  function dawnSky() {
    const t = ctex(1024, 512, (g, w, h) => { const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, '#3b3f78'); gr.addColorStop(0.28, '#8c6a9c'); gr.addColorStop(0.42, '#f09a6a'); gr.addColorStop(0.5, '#ffd49a'); gr.addColorStop(1, '#2a3550'); g.fillStyle = gr; g.fillRect(0, 0, w, h);
      for (let i = 0; i < 140; i++) { const x = rnd() * w, y = h * (0.1 + rnd() * 0.34), r = 20 + rnd() * 80, warm = y > h * 0.3; g.fillStyle = warm ? `rgba(255,${150 + rnd() * 60},${110 + rnd() * 40},${0.25 + rnd() * 0.3})` : `rgba(${110 + rnd() * 40},${90 + rnd() * 30},${150 + rnd() * 30},${0.25 + rnd() * 0.3})`;
        g.beginPath(); g.ellipse(x, y, r * 2.2, r * 0.35, 0, 0, 7); g.fill(); } });
    const m = new THREE.Mesh(new THREE.SphereGeometry(900, 48, 24), new THREE.MeshBasicMaterial({ map: t, side: THREE.BackSide, fog: false, toneMapped: false })); scene.add(m);
    const s = new THREE.Mesh(new THREE.CircleGeometry(30, 48), Bs(0xfff1c8, { fog: false })); s.position.set(-300, 8, -800); s.lookAt(0, 0, 0); scene.add(s);
    scene.fog = new THREE.Fog(0xe8b08a, 120, 900); return m;
  }

  // ---------- the cruise ship (original, fictional): bow at +x; o: {roll, pitch, lit} ----------
  function windowsTex(cols, rows, o = {}) { return ctex(cols * 24, rows * 40, (g, w, h) => { g.clearRect(0, 0, w, h);
    for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) { const on = rnd() < (o.lit ?? 0.72), x = c * 24 + 4, y = r * 40 + 8;
      g.fillStyle = on ? `rgb(255,${190 + rnd() * 40},${110 + rnd() * 50})` : '#1d2630'; g.fillRect(x, y, 16, o.tall ? 26 : 18);
      if (o.balcony) { g.fillStyle = 'rgba(200,210,220,0.85)'; g.fillRect(c * 24, r * 40 + 30, 24, 3); } } }); }
  function cruiseShip(o = {}) {
    const L = 120, B = 18, Hh = 11, g = new THREE.Group(); scene.add(g);
    const plan = (l, b, bow = 0.22) => { const s = new THREE.Shape(); s.moveTo(-l / 2 + b / 2, -b / 2); s.lineTo(l / 2 - l * bow, -b / 2); s.quadraticCurveTo(l / 2 - l * bow * 0.25, -b / 2, l / 2, 0);
      s.quadraticCurveTo(l / 2 - l * bow * 0.25, b / 2, l / 2 - l * bow, b / 2); s.lineTo(-l / 2 + b / 2, b / 2); s.absarc(-l / 2 + b / 2, 0, b / 2, PI / 2, PI * 1.5, false); return s; };
    const slab = (l, b, h, y, m, bow) => { const e = new THREE.ExtrudeGeometry(plan(l, b, bow), { depth: h, bevelEnabled: false, curveSegments: 16 }); e.rotateX(-PI / 2); const x = mesh(e, m, 0, y, 0, g); return x; };
    const white = Mt(0xeef1f3, { roughness: 0.35, envMapIntensity: 0.6 }), navy = Mt(0x1b2740, { roughness: 0.5 });
    slab(L, B, Hh, -6, white); slab(L * 1.002, B * 1.01, 2.2, -6, navy);
    const hullP = windowsTex(60, 2, { lit: 0.35 }); for (const s of [-1, 1]) { const p = mesh(new THREE.PlaneGeometry(L * 0.62, 1.8), new THREE.MeshBasicMaterial({ map: hullP, transparent: true, toneMapped: false }), -4, 1.2, s * (B / 2 + 0.03), g); p.rotation.y = s > 0 ? 0 : PI; }
    const decks = [[0.86, 0.96, 3], [0.8, 0.94, 3], [0.74, 0.9, 3], [0.62, 0.84, 3], [0.42, 0.7, 2.6]]; let y = Hh - 6;
    decks.forEach(([kl, kb, h], i) => { const l = L * kl, b = B * kb, x0 = -L * (1 - kl) * 0.35; const d = slab(l, b, h, y, white, 0.16); d.position.x = x0;
      const wt = windowsTex(Math.round(l * 0.55), 2, { lit: o.lit ?? 0.72, balcony: i < 3, tall: true });
      for (const s of [-1, 1]) { const p = mesh(new THREE.PlaneGeometry(l * 0.72, h * 0.82), new THREE.MeshBasicMaterial({ map: wt, transparent: true, toneMapped: false }), x0 - l * 0.08, y + h * 0.5, s * (b / 2 + 0.03), g); p.rotation.y = s > 0 ? 0 : PI; p.castShadow = false; }
      if (i === 4) { const br = mesh(new THREE.PlaneGeometry(b * 0.8, 1.2), Mt(0x101820, { roughness: 0.05, metalness: 0.6 }), x0 + l / 2 - l * 0.1, y + h * 0.55, 0, g); br.rotation.y = PI / 2; }
      y += h; });
    // lifeboats along deck 1, funnel, mast + radar dome
    for (const s of [-1, 1]) for (let i = 0; i < 8; i++) { const b = mesh(new THREE.CapsuleGeometry(0.9, 4.2, 6, 12), Mt(0xf26a1b, { roughness: 0.45 }), -38 + i * 9, Hh - 6 + 4.6, s * (B / 2 + 0.4), g); b.rotation.z = PI / 2; }
    const fun = mesh(Cy(2.6, 3.4, 7, 24), white, -L * 0.3, y + 3.2, 0, g); fun.scale.z = 0.6; mesh(Cy(2.62, 2.62, 1.2, 24), navy, -L * 0.3, y + 6.2, 0, g).scale.z = 0.6;
    mesh(Cy(0.15, 0.15, 6, 8), white, 8, y + 3, 0, g); mesh(new THREE.SphereGeometry(1.3, 20, 14), white, 4, y + 1.4, 0, g);
    // deck lights (warm points along the hull glow on the water)
    for (const x of [-40, 0, 40]) light(THREE.PointLight, 0xffc98a, 120, x, Hh - 4, B / 2 + 4, 40, g);
    g.rotation.set(o.roll ?? 0.09, 0, o.pitch ?? -0.025); g.position.y = o.y ?? -1.5; return g;
  }

  // ---------- cabin interior pieces ----------
  const CARPET = ctex(256, 256, (g, w, h) => { g.fillStyle = '#2b2f5a'; g.fillRect(0, 0, w, h); g.strokeStyle = 'rgba(214,170,90,0.55)'; g.lineWidth = 5;
    for (let i = -1; i < 3; i++) { g.beginPath(); g.moveTo(i * 128 + 64, 0); g.lineTo(i * 128 + 128, 64); g.lineTo(i * 128 + 64, 128); g.lineTo(i * 128, 64); g.closePath(); g.stroke();
      g.beginPath(); g.moveTo(i * 128 + 64, 128); g.lineTo(i * 128 + 128, 192); g.lineTo(i * 128 + 64, 256); g.lineTo(i * 128, 192); g.closePath(); g.stroke(); }
    for (let i = 0; i < 3000; i++) { g.fillStyle = `rgba(${rnd() < 0.5 ? '0,0,0' : '255,255,255'},0.05)`; g.fillRect(rnd() * w, rnd() * h, 2, 2); } }, { rep: [3, 3] });
  const carpetMat = (rep = [3, 3], tint = 0xffffff) => { const t = CARPET.clone(); t.needsUpdate = true; t.repeat.set(...rep); return new THREE.MeshStandardMaterial({ map: t, roughness: 0.9, color: tint }); };
  const panelWood = (rep) => P.pbr('wood_floor', { rep, rough: 0.45, color: 0xb07a50 });
  function porthole(par, x, y, z, r = 0.32, o = {}) {   // brass ring + bolts, glass, and the moving underwater view behind it
    const g = new THREE.Group(); g.position.set(x, y, z); if (o.ry) g.rotation.y = o.ry; par.add(g);
    const brass = Mt(0xc8963c, { roughness: 0.28, metalness: 1.0 });
    mesh(new THREE.TorusGeometry(r * 1.08, r * 0.13, 16, 48), brass, 0, 0, 0.02, g);
    mesh(new THREE.TorusGeometry(r * 1.3, r * 0.07, 12, 48), brass, 0, 0, 0.0, g);
    for (let i = 0; i < 10; i++) { const a = i / 10 * 2 * PI; mesh(new THREE.SphereGeometry(r * 0.045, 8, 6), brass, Math.cos(a) * r * 1.3, Math.sin(a) * r * 1.3, 0.06, g); }
    const sea = new THREE.ShaderMaterial({ uniforms: { uT: { value: 0 }, uFlow: { value: o.flow ?? 0.6 } }, vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }',
      fragmentShader: `uniform float uT, uFlow; varying vec2 vUv; ${NOISE}
        void main(){ vec2 p = vUv; float t = uT;
          vec3 deep = vec3(0.01, 0.07, 0.11), mid = vec3(0.03, 0.27, 0.36), top = vec3(0.16, 0.52, 0.6);
          vec3 c = mix(deep, mid, smoothstep(0.0, 0.85, p.y)); c = mix(c, top, smoothstep(0.75, 1.05, p.y) * 0.6);
          float rays = 0.0; for (int i = 0; i < 4; i++) { float fi = float(i); rays += smoothstep(0.035, 0.0, abs(fract(p.x*1.3 + p.y*0.35 + fi*0.27 + sin(t*0.4 + fi)*0.05) - 0.5)) * (0.35 + 0.15*sin(t + fi)); }
          c += vec3(0.25, 0.55, 0.6) * rays * smoothstep(0.1, 1.0, p.y) * 0.35;
          float flow = fbm(vec2(p.x*3. - t*uFlow*1.6, p.y*5. + sin(p.x*4. + t)*0.2)); c += vec3(0.05, 0.16, 0.18) * (flow - 0.45);
          float caus = pow(abs(sin(fbm(p*7. + vec2(t*0.6, -t*0.3))*12.)), 8.); c += vec3(0.1, 0.3, 0.32) * caus * smoothstep(0.3, 1.0, p.y) * 0.6;
          for (int i = 0; i < 14; i++) { float fi = float(i); vec2 b = vec2(fract(hsh(vec2(fi, 1.)) - t*uFlow*(0.18 + 0.1*hsh(vec2(fi, 3.)))), fract(hsh(vec2(fi, 2.)) + t*(0.12 + 0.2*hsh(vec2(fi, 5.)))));
            float r = 0.012 + 0.03*hsh(vec2(fi, 4.)); float d = length(p - b); c += vec3(0.55, 0.8, 0.85) * (smoothstep(r, r*0.75, d) - smoothstep(r*0.75, r*0.5, d)) * 0.7 + vec3(0.9) * smoothstep(r*0.4, 0., length(p - b - vec2(-r*0.35, r*0.35))) * 0.5; }
          for (int i = 0; i < 40; i++) { float fi = float(i); vec2 b = vec2(fract(hsh(vec2(fi, 7.)) - t*uFlow*0.5*(0.5 + hsh(vec2(fi, 8.)))), hsh(vec2(fi, 9.)));
            c += vec3(0.4, 0.6, 0.6) * smoothstep(0.004, 0.0, length(p - b)) * 0.6; }
          gl_FragColor = vec4(c, 1.); }`, toneMapped: false });
    const v = mesh(new THREE.CircleGeometry(r * 1.05, 48), sea, 0, 0, -0.04, g); v.castShadow = false;
    const glass = mesh(new THREE.CircleGeometry(r * 1.05, 48), new THREE.MeshStandardMaterial({ color: 0xbfd8e0, roughness: 0.02, metalness: 0.9, transparent: true, opacity: 0.14, envMapIntensity: 2 }), 0, 0, 0.03, g); glass.castShadow = false;
    const glow = light(THREE.PointLight, 0x2f9fb0, o.glow ?? 1.2, 0, 0, 0.4, 3, g);
    tick(t => { sea.uniforms.uT.value = 3 + t; glow.intensity = (o.glow ?? 1.2) * (0.85 + 0.15 * Math.sin(t * 2.3)); }); return g;
  }
  function bedside(par, x, z) {   // table + warm lamp (the key light of the cabin)
    const wood = panelWood([1, 1]); mesh(Bx(0.5, 0.55, 0.45), wood, x, 0.275, z, par);
    mesh(Cy(0.06, 0.09, 0.32, 16), Mt(0xc8963c, { metalness: 1, roughness: 0.3 }), x, 0.71, z, par);
    const sh = mesh(Cy(0.13, 0.2, 0.22, 24, true), new THREE.MeshStandardMaterial({ color: 0xffe3b0, emissive: 0xffb860, emissiveIntensity: 1.6, side: THREE.DoubleSide, roughness: 0.9 }), x, 0.96, z, par);
    const l = new THREE.PointLight(0xffb86a, 9, 9, 1.6); l.position.set(x, 0.95, z + 0.05); l.castShadow = true; l.shadow.mapSize.set(1024, 1024); l.shadow.bias = -0.002; par.add(l); return { sh, l };
  }
  function cabinShell(o = {}) {   // the hero's cabin: carpet, wood-panelled walls with cream upper walls, ceiling; open at the front
    const w = o.w ?? 4.2, d = o.d ?? 4.6, h = 2.55, g = new THREE.Group(); scene.add(g);
    const fl = mesh(new THREE.PlaneGeometry(w, d), carpetMat([w / 1.2, d / 1.2]), 0, 0, 0, g); fl.rotation.x = -PI / 2;
    const cream = P.pbr('plaster_wall', { rep: [w / 2, 1], color: 0xf0e2c6 }), wood = panelWood([w / 1.5, 1]);
    const wall = (W, X, Z, ry) => { const lo = mesh(new THREE.PlaneGeometry(W, 1.0), wood, X, 0.5, Z, g); lo.rotation.y = ry; const hi = mesh(new THREE.PlaneGeometry(W, h - 1.0), cream, X, 1.0 + (h - 1.0) / 2, Z, g); hi.rotation.y = ry;
      const rail = mesh(Bx(W, 0.05, 0.04), Mt(0x6b4226, { roughness: 0.4 }), X, 1.0, Z, g); rail.rotation.y = ry; return lo; };
    wall(w, 0, -d / 2, 0); wall(d, -w / 2, 0, PI / 2); wall(d, w / 2, 0, -PI / 2);
    const ceil = mesh(new THREE.PlaneGeometry(w, d), Mt(0xece6da, { roughness: 0.9 }), 0, h, 0, g); ceil.rotation.x = PI / 2;
    return { g, w, d, h };
  }
  function bed(par, x, z, o = {}) {   // headboard against the back wall, white linen
    const wood = panelWood([1, 1]), linen = Mt(0xf4f2ee, { roughness: 0.85 });
    mesh(Bx(1.5, 0.32, 2.0), wood, x, 0.16, z, par);
    const duv = mesh(new THREE.BoxGeometry(1.56, 0.24, 1.6, 8, 2, 8), linen, x, 0.44, z + 0.18, par);
    const p = duv.geometry.attributes.position; for (let i = 0; i < p.count; i++) { const yy = p.getY(i); if (yy > 0) p.setY(i, yy + Math.sin(p.getX(i) * 6) * 0.025 + Math.cos(p.getZ(i) * 5) * 0.03); } duv.geometry.computeVertexNormals();
    duv.rotation.z = o.mess ?? 0.03;
    for (const dx of [-0.36, 0.36]) { const pl = mesh(new THREE.SphereGeometry(0.3, 20, 12), linen, x + dx, 0.5, z - 0.75, par); pl.scale.set(1.0, 0.36, 0.55); }
    mesh(Bx(1.62, 1.0, 0.1), Mt(0x5a3a28, { roughness: 0.7 }), x, 0.8, z - 1.02, par);
  }
  function picture(par, x, y, z, ry = 0) {   // a framed seascape (painted in canvas: our own art, no text)
    const t = ctex(320, 220, (g, w, h) => { const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, '#2c4a6e'); gr.addColorStop(0.55, '#d9a46a'); gr.addColorStop(0.6, '#264d63'); gr.addColorStop(1, '#173445'); g.fillStyle = gr; g.fillRect(0, 0, w, h);
      g.fillStyle = 'rgba(255,230,180,0.8)'; g.beginPath(); g.arc(w * 0.7, h * 0.52, 16, 0, 7); g.fill(); for (let i = 0; i < 40; i++) { g.fillStyle = 'rgba(255,255,255,0.25)'; g.fillRect(rnd() * w, h * 0.62 + rnd() * h * 0.35, 14, 2); } });
    const f = mesh(Bx(0.74, 0.54, 0.04), Mt(0xb08840, { metalness: 0.8, roughness: 0.35 }), x, y, z, par); f.rotation.y = ry;
    const p = mesh(new THREE.PlaneGeometry(0.64, 0.44), new THREE.MeshStandardMaterial({ map: t, roughness: 0.6 }), 0, 0, 0.025, f); p.castShadow = false;
  }
  function door(par, x, z, o = {}) {   // a cabin door with a lever handle; o.gap: open gap under it (water comes through)
    const g = new THREE.Group(); g.position.set(x, 0, z); g.rotation.y = o.ry ?? 0; par.add(g);
    const wood = P.pbr('wood_floor', { rep: [0.6, 1.4], rough: 0.4, color: 0x8a5a38 });
    mesh(Bx(0.92, 2.05, 0.05), wood, 0, 1.025 + (o.lift ?? 0.03), 0, g);
    for (const yy of [0.55, 1.45]) mesh(Bx(0.7, 0.62, 0.012), Mt(0x7a4c2e, { roughness: 0.5 }), 0, yy, 0.03, g);
    const brass = Mt(0xc8963c, { metalness: 1, roughness: 0.25 }); mesh(Bx(0.06, 0.2, 0.02), brass, 0.36, 1.02, 0.04, g); mesh(Bx(0.16, 0.035, 0.035), brass, 0.31, 1.06, 0.07, g);
    const fr = Mt(0x5a3a28, { roughness: 0.5 }); mesh(Bx(0.06, 2.12, 0.1), fr, -0.49, 1.06, 0, g); mesh(Bx(0.06, 2.12, 0.1), fr, 0.49, 1.06, 0, g); mesh(Bx(1.04, 0.06, 0.1), fr, 0, 2.12, 0, g);
    return g;
  }
  // water sheeting under a door: a thin glossy tongue with moving streaks + a spreading pool
  function underDoor(x, z, o = {}) {
    const st = ctex(128, 256, (g, w, h) => { g.fillStyle = '#5a8a94'; g.fillRect(0, 0, w, h); for (let i = 0; i < 90; i++) { g.fillStyle = `rgba(230,245,250,${0.15 + rnd() * 0.5})`; g.fillRect(rnd() * w, rnd() * h, 1 + rnd() * 3, 10 + rnd() * 50); } }, { rep: [4, 1] });
    const sheet = mesh(new THREE.PlaneGeometry(0.86, 0.5, 1, 1), new THREE.MeshStandardMaterial({ map: st, transparent: true, opacity: 0.85, roughness: 0.05, metalness: 0.2, envMapIntensity: 2 }), x, 0.012, z + 0.25); sheet.rotation.x = -PI / 2;
    const pool = flood(1, 1, 0.01, { x, z: z + 0.3, scale: 0.6, opacity: 0.8, col: 0x1d4a52, flow: [0, 0.4] });
    tick(t => { st.offset.y = -t * 1.4; const u = ease((t + (o.t0 ?? 0)) / (o.grow ?? 3)); pool.scale.set(1.2 + u * 2.6, 0.5 + u * 3.2, 1); pool.position.z = z + 0.25 + u * 1.5; });
    return { sheet, pool };
  }

  // ---------- light rigs ----------
  async function stormLight(o = {}) {
    renderer.toneMappingExposure = o.exp ?? 1.05; bloom.strength = o.bloom ?? 0.55; bloom.threshold = 0.72; grade.uniforms.vig.value = 0.45;
    await P.hdri(renderer, scene, 'hdri_night_street', { k: o.env ?? 0.5 });
    scene.add(new THREE.HemisphereLight(0x5a7890, 0x0a1418, o.hemi ?? 0.7));
    const m = new THREE.DirectionalLight(0x9fb8d0, o.moon ?? 0.9); m.position.set(-60, 80, 40); scene.add(m); return m;
  }
  async function cabinLight(o = {}) {
    renderer.toneMappingExposure = o.exp ?? 1.0; bloom.strength = 0.45; bloom.threshold = 0.78; grade.uniforms.vig.value = 0.42;
    await P.hdri(renderer, scene, 'hdri_night_street', { k: o.env ?? 0.35 }); scene.background = new THREE.Color(0x05080b); scene.fog = null;
    scene.add(new THREE.HemisphereLight(0xffe2c0, 0x1a2a30, o.hemi ?? 0.35));
  }
  async function dawnLight(o = {}) {
    renderer.toneMappingExposure = o.exp ?? 1.0; bloom.strength = 0.35; bloom.threshold = 0.85; grade.uniforms.vig.value = 0.3;
    await P.hdri(renderer, scene, 'hdri_sunrise', { k: o.env ?? 0.9 }); dawnSky();
    scene.add(new THREE.HemisphereLight(0xffd8b0, 0x40506a, 0.6));
    return P.sun(scene, 0xffc890, o.k ?? 2.6, V(-30, 9, -60), o.at || V(), 12);
  }

  const shake = (k = 0.03, f = 13) => tick(t => { camera.position.x += Math.sin(t * f) * k; camera.position.y += Math.sin(t * f * 1.3 + 1) * k * 0.7; });

  // ======================================================== scenes ========================================================
  return {
    // 01 (0-2.5 s) "You wake up on a cruise ship": tight over-the-shoulder on the submerged porthole; frame 0 already underwater
    async porthole(o = {}) {
      await cabinLight({ hemi: 0.25 }); const sh = cabinShell({ w: 3.2, d: 3 });
      porthole(scene, 0.15, 1.35, -1.49, 0.34, { glow: 2.2, flow: 0.7 }); picture(scene, -1.0, 1.6, -1.48);
      const lamp = light(THREE.PointLight, 0xffb46a, 2.5, -1.4, 1.2, 0.4, 6);   // the bedside lamp behind the camera, warm on the hero
      // the hero: big head and shoulder in the left foreground, side view facing the glass, mitten hand up near it
      const pose0 = { lean: 6, armN: [150, 172], armF: [-10, -4], legN: [6, 1], legF: [-6, -1] }, pose1 = { lean: 12, armN: [128, 160], armF: [-10, -4], legN: [6, 1], legF: [-6, -1] };
      const hero = actor({ ch: HERO, x: -0.42, y: -0.55, z: -0.62, h: 2.1, view: 'side', face: 1, expr: 'surprised', pose: pose0, clip: [0, 0.48], ry: 0.32 });
      // the hero's faint reflection in the glass
      const refl = actor({ ch: HERO, x: 0.3, y: 0.5, z: -1.44, h: 1.3, view: 'front', expr: 'scared', clip: [0, 0.3], ry: 0, tint: 0x7ab0bc });
      refl.m.material.opacity = 0.16; refl.m.material.alphaTest = 0.02; refl.m.material.depthWrite = false;
      cam(V(-0.62, 1.42, 0.35), V(0.05, 1.3, -1.5), 42);
      tick((t, dur) => { const u = ease(t / 0.7); hero.set({ pose: lerpPose(pose0, pose1, u), expr: t < 0.35 ? 'neutral' : 'surprised' }); hero.m.position.x = -0.42 + 0.1 * u; });
    },
    // 02 (2.5-4.5 s) "But your cabin window is underwater": the giant listing ship on the stormy sea, warm windows vs blue waves
    async exterior(o = {}) {
      await stormLight({ env: 0.35, moon: 0.7, hemi: 0.55 }); stormSky();
      const sea = ocean({ amp: o.amp ?? 1.9, col: 0x07202b, foam: 0.75 }); const ship = cruiseShip({ roll: 0.1, pitch: -0.035, y: -2.2 });
      ship.position.set(10, -2.2, -40); ship.rotation.y = -0.55;
      burst({ at: V(55, -1, -10), n: 500, speed: 5, spread: 0.8, up: 0.8, size: 1.2, t0: 0.3, life: 2.4, stagger: 1.2, dir: [0, 0, 0.3] });
      rain(V(-20, 0, 30), 3000, 24, { h: 26, opacity: 0.32, wind: [-6, 2] });
      cam(V(-38, 4.5, 62), V(16, 9, -36), 50);
      tick(t => { ship.rotation.x = 0.1 + Math.sin(t * 0.7) * 0.012; ship.position.y = -2.2 + Math.sin(t * 0.6) * 0.25; });
    },
    // 03 (4.5-7 s) "The floor is freezing": cabin wide, heeled room, wet carpet, the hero springs from the bed into the water, lamp swings
    async cabin(o = {}) {
      await cabinLight({ hemi: 0.3 }); const sh = cabinShell(); sh.g.rotation.z = 0.06;   // the ship heels; the water stays level
      bed(sh.g, -1.15, -0.95); const bs = bedside(sh.g, -1.82, -1.95); porthole(sh.g, 1.05, 1.45, -2.29, 0.3, { glow: 1.6 }); picture(sh.g, -1.15, 1.75, -2.27);
      porthole(sh.g, 2.09, 1.45, -0.6, 0.28, { ry: -PI / 2, glow: 1.0 });
      flood(4.6, 4.8, 0.09, { opacity: 0.72 });
      const ceilL = light(THREE.PointLight, 0xffd6a0, 2.2, 0, 2.3, 0, 7); scene.add(new THREE.AmbientLight(0x30404a, 0.4));
      const swing = sh.g.children.find(c => c.isMesh) ; void swing;
      const P0 = { lean: -4, armN: [30, 82], armF: [24, 76], legN: [90, 4], legF: [86, 0] }, P1 = { lean: 10, armN: [70, 120], armF: [-60, -20], legN: [40, -10], legF: [-20, -60], air: 0.18 },
        P2 = { lean: 6, armN: [60, 100], armF: [-50, -80], legN: [14, 2], legF: [-30, -55] };
      const hero = actor({ ch: HERO, x: -0.6, y: 0.4, z: -0.6, h: 1.75, view: 'side', face: 1, expr: 'scared', pose: P0 });
      const spl = burst({ at: V(-0.05, 0.1, -0.5), n: 220, speed: 2.4, spread: 0.9, up: 0.9, size: 0.06, t0: 0.75, life: 1.0, stagger: 0.15, fog: false });
      cam(V(1.25, 1.35, 2.35), V(-0.45, 0.85, -0.9), 58);
      tick((t, dur) => { const a = ease(t / 0.7), b = ease((t - 0.7) / 0.5);
        hero.set({ pose: t < 0.7 ? lerpPose(P0, P1, a) : lerpPose(P1, P2, b), expr: t < 0.75 ? 'surprised' : 'scared', x: -0.6 + 0.55 * ease(t / 1.2), y: t < 0.7 ? 0.4 + 0.15 * Math.sin(a * PI) : Math.max(0.0, 0.4 * (1 - b)) });
        bs.l.position.x = -1.82 + Math.sin(t * 2.2) * 0.05; bs.sh.rotation.z = Math.sin(t * 2.2) * 0.08; });
    },
    // 04 (7-9.5 s) "Water is pouring beneath your door": floor-level macro, water sheets under the door around the hero's shoe
    async door(o = {}) {
      await cabinLight({ hemi: 0.4 }); const sh = cabinShell({ w: 3.4, d: 3.4 }); door(scene, 0.15, -1.68, { lift: 0.05 });
      underDoor(0.15, -1.66, { grow: 2.4 });
      light(THREE.PointLight, 0xffb86a, 3.5, -1.2, 1.0, 0.8, 6); const corridorGlow = light(THREE.PointLight, 0xff3a2a, 2.5, 0.15, 0.06, -1.9, 2.0);   // red alarm light leaking under the door
      tick(t => { corridorGlow.intensity = 2.5 * (0.6 + 0.4 * Math.abs(Math.sin(t * 3.1))); });
      burst({ at: V(0.15, 0.02, -1.4), n: 180, speed: 1.2, spread: 1.4, up: 0.6, size: 0.03, t0: 0, life: 3, stagger: 2.5, fog: false });
      // the hero's leg + shoe in the near foreground (side view, stepping back)
      const leg = actor({ ch: HERO, x: -0.38, y: 0, z: -0.1, h: 1.75, view: 'side', face: 1, expr: 'scared', pose: { lean: 0, armN: [10, 4], armF: [-8, -3], legN: [-14, -10], legF: [12, 4] }, clip: [0.62, 1.0], ry: 0.25 });
      cam(V(-0.05, 0.26, 0.85), V(0.15, 0.22, -1.6), 50);
      tick(t => { const u = ease((t - 0.4) / 0.6); leg.set({ pose: { lean: 0, armN: [10, 4], armF: [-8, -3], legN: [-14 - 18 * u, -10 - 25 * u], legF: [12, 4] } }); });
    },
    // 05 (9.5-12.5 s) "You step into the corridor. Everyone is running": shoulder height, red accents on wet carpet, varied strides
    async corridor(o = {}) {
      await cabinLight({ hemi: 0.2, exp: 1.05 }); bloom.strength = 0.6;
      const len = 36, w = 2.3, h = 2.5, g = new THREE.Group(); scene.add(g);
      const fl = mesh(new THREE.PlaneGeometry(w, len), carpetMat([w / 1.2, len / 1.2], 0xa04040), 0, 0, -len / 2 + 2, g); fl.rotation.x = -PI / 2;
      const cream = P.pbr('plaster_wall', { rep: [len / 2, 1], color: 0xe8d8bc }), wood = panelWood([len / 1.5, 1]);
      for (const s of [-1, 1]) { const lo = mesh(new THREE.PlaneGeometry(len, 1.0), wood, s * w / 2, 0.5, -len / 2 + 2, g); lo.rotation.y = -s * PI / 2;
        const hi = mesh(new THREE.PlaneGeometry(len, h - 1), cream, s * w / 2, 1 + (h - 1) / 2, -len / 2 + 2, g); hi.rotation.y = -s * PI / 2;
        for (let i = 0; i < 9; i++) { const z = 0.5 - i * 4 - (s > 0 ? 2 : 0); door(g, s * (w / 2 - 0.03), z, { ry: -s * PI / 2 }); } }
      const ceil = mesh(new THREE.PlaneGeometry(w, len), Mt(0xe9e2d6, { roughness: 0.9 }), 0, h, -len / 2 + 2, g); ceil.rotation.x = PI / 2;
      for (let i = 0; i < 9; i++) mesh(Bx(0.5, 0.02, 0.5), Bs(0xfff0d8), 0, h - 0.01, 1 - i * 4, g);
      const reds = []; for (let i = 0; i < 6; i++) { const s = i % 2 ? 1 : -1, z = -0.5 - i * 4.2;
        mesh(new THREE.SphereGeometry(0.09, 16, 10), Bs(0xff2a1a), s * (w / 2 - 0.08), 1.95, z, g); reds.push(light(THREE.PointLight, 0xff2a18, 5, s * (w / 2 - 0.3), 1.9, z, 6, g)); }
      light(THREE.PointLight, 0xffe2b8, 1.5, 0, 2.3, 0, 8, g); light(THREE.PointLight, 0xffe2b8, 1.0, 0, 2.3, -10, 8, g);
      flood(w, len, 0.04, { z: -len / 2 + 2, opacity: 0.6, col: 0x1a2a30, scale: 0.9 });
      // passengers running toward us (varied strides, staggered), hero's head + shoulder in the near left (back of head)
      const run = []; const lanes = [-0.55, 0.45, -0.1, 0.6, -0.6, 0.15, 0.4];
      PAX.forEach((ch, i) => { const a = actor({ ch, x: lanes[i], y: 0, z: -6 - i * 2.3, h: 1.7, view: 'front', expr: ['scared', 'surprised', 'scared', 'worried', 'scared', 'surprised', 'worried'][i], pose: frontRun(i) });
        run.push([a, 2.6 + (i % 3) * 0.5, i * 1.3]); });
      const kidRun = actor({ ch: { ...KID, shirt: '#d9822b' }, x: -0.2, y: 0, z: -9, h: 1.7, view: 'front', expr: 'scared', pose: frontRun(0) }); run.push([kidRun, 2.4, 0.4]);
      const hero = actor({ ch: HERO, x: -0.78, y: 0.25, z: 1.25, h: 1.75, view: 'front', back: true, extra: sweat, face: -1, pose: 'stand', clip: [0, 0.46] });
      cam(V(-0.25, 1.55, 2.6), V(0.0, 1.2, -12), 52);
      tick(t => { reds.forEach((l, i) => { l.intensity = 5 * (0.45 + 0.55 * Math.abs(Math.sin(t * 3 + i * 0.4))); });
        for (const [a, sp, ph] of run) a.set({ z: a.o.z0 ??= a.o.z, pose: frontRun(t * 9 + ph) }), a.m.position.z = a.o.z0 + sp * t; });
    },
    // 09 (19.5-22 s) "You're almost upstairs when you hear someone crying": landing, the hero looks down; child + Officer A visible below
    async landing(o = {}) {
      await cabinLight({ hemi: 0.35, exp: 1.05, env: 0.45 }); bloom.strength = 0.55;
      const g = new THREE.Group(); scene.add(g);
      // atrium: flooded lower floor (y = 0 water at 1.0), balcony ring at y = 4.5, columns, chandelier, grand stair into the water
      const marble = P.pbr('plaster_wall', { rep: [6, 6], color: 0xf1ebe0, rough: 0.25 }), brass = Mt(0xc8963c, { metalness: 1, roughness: 0.25 });
      const floor = mesh(new THREE.CircleGeometry(14, 48), marble, 0, 0, 0, g); floor.rotation.x = -PI / 2;
      const wallR = mesh(Cy(14, 14, 12, 64, true), new THREE.MeshStandardMaterial({ color: 0xd9c8a8, roughness: 0.7, side: THREE.BackSide }), 0, 6, 0, g);
      const ring = new THREE.Shape(); ring.absarc(0, 0, 14, 0, 2 * PI); const hole = new THREE.Path(); hole.absarc(0, 0, 8.5, 0, 2 * PI, true); ring.holes.push(hole);
      const bal = mesh(new THREE.ExtrudeGeometry(ring, { depth: 0.4, bevelEnabled: false, curveSegments: 64 }), Mt(0xf3efe8, { roughness: 0.4 }), 0, 4.5, 0, g); bal.rotation.x = -PI / 2;
      const rail = mesh(new THREE.TorusGeometry(8.55, 0.05, 8, 128), brass, 0, 5.55, 0, g); rail.rotation.x = PI / 2;
      const glassRing = mesh(Cy(8.55, 8.55, 1.0, 96, true), new THREE.MeshStandardMaterial({ color: 0x9fc4c8, transparent: true, opacity: 0.12, roughness: 0.05, side: THREE.DoubleSide }), 0, 5.0, 0, g); glassRing.castShadow = false;
      for (let i = 0; i < 12; i++) { const a = i / 12 * 2 * PI; mesh(Cy(0.35, 0.35, 12, 24), marble, Math.cos(a) * 8.2, 6, Math.sin(a) * 8.2, g); mesh(Cy(0.45, 0.35, 0.4, 24), brass, Math.cos(a) * 8.2, 4.2, Math.sin(a) * 8.2, g); }
      for (let i = 0; i < 12; i++) mesh(Bx(4.0, 0.22, 0.42), Mt(0x6b2a2a, { roughness: 0.8 }), -3.5, 0.11 + i * 0.36, -4.5 - i * 0.42, g);   // grand stair
      // chandelier (dimmed) + red alarm sconces
      const ch = new THREE.Group(); ch.position.set(0, 9.5, 0); g.add(ch); for (let i = 0; i < 80; i++) { const a = rnd() * 2 * PI, r = rnd() * 1.6, yy = -rnd() * 2.2 * (1 - r / 2); mesh(new THREE.SphereGeometry(0.06, 8, 6), Bs(0xffe2a8), Math.cos(a) * r, yy, Math.sin(a) * r, ch).castShadow = false; }
      const chL = light(THREE.PointLight, 0xffcf8a, 40, 0, 8.2, 0, 30, g);
      const reds = []; for (let i = 0; i < 4; i++) { const a = PI * 0.25 + i * PI * 0.5; mesh(new THREE.SphereGeometry(0.14, 12, 8), Bs(0xff2a18), Math.cos(a) * 13.8, 3.2, Math.sin(a) * 13.8, g); reds.push(light(THREE.PointLight, 0xff2a18, 30, Math.cos(a) * 12.5, 3.2, Math.sin(a) * 12.5, 16, g)); }
      const water = ocean({ size: 30, seg: 160, amp: 0.12, k: 6, col: 0x0c3a42, foam: 0.5, rough: 0.06 }); water.position.y = 1.15; water.renderOrder = 2;
      water.material.transparent = true; water.material.opacity = 0.9;
      for (const [x, z, ry] of [[1.5, 3.5, 0.6], [-2.5, 2, 2.2], [3.5, -1.0, 1.2]]) { const c = await P.prop(scene, 'ph_dining_chair_02', x, 0.95, z, { len: 0.6, ry }); c.rotation.z = 0.4; tick(t => { c.position.y = 0.95 + Math.sin(t * 1.4 + x) * 0.05; }); }
      for (const a of [0.9, 2.4, 4.2]) await P.prop(scene, 'ph_anthurium_botany_01', Math.cos(a) * 12.4, 4.9, Math.sin(a) * 12.4, { len: 1.2 });
      // Officer A waist-deep reaching for the child, who clings to a column; seen from the landing above
      const col = [Math.cos(PI * 0.5 + 0.35) * 4.8, Math.sin(PI * 0.5 + 0.35) * 4.8]; mesh(Cy(0.3, 0.3, 4.4, 24), marble, col[0], 2.2, col[1], g);
      const kid = actor({ ch: KID, x: col[0] + 0.45, y: 0.75, z: col[1] + 0.2, h: 1.7, view: 'side', face: -1, expr: 'scared', pose: { lean: -6, armN: [120, 150], armF: [100, 130], legN: [10, 2], legF: [-8, -2] } });
      const off = actor({ ch: OFF_A, x: col[0] + 1.6, y: 0.1, z: col[1] + 0.4, h: 1.85, view: 'side', face: -1, expr: 'worried', pose: { lean: 14, armN: [95, 92], armF: [30, 50], legN: [10, 2], legF: [-8, -2] } });
      // the hero on the landing at the rail, near camera, looking down
      const hero = actor({ ch: HERO, x: -3.6, y: 4.9, z: 8.2, h: 1.75, view: 'side', face: 1, expr: 'scared', pose: { lean: 8, armN: [60, 30], armF: [40, 20], legN: [6, 1], legF: [-6, -1] }, extra: sweat });
      cam(V(-6.2, 6.6, 11.0), V(col[0] + 0.6, 0.6, col[1]), 50);
      tick(t => { reds.forEach((l, i) => { l.intensity = 30 * (0.4 + 0.6 * Math.abs(Math.sin(t * 2.6 + i))); });
        const u = ease((t - 0.6) / 0.8); hero.set({ expr: t < 0.6 ? 'scared' : 'worried', extra: t < 0.6 ? sweat : null, pose: { lean: 8 + 14 * u, armN: [60 + 20 * u, 30 + 30 * u], armF: [40, 20], legN: [6, 1], legF: [-6, -1] } });
        kid.set({ pose: { lean: -6, armN: [120 + 8 * Math.sin(t * 5), 150], armF: [100, 130 + 10 * Math.sin(t * 5 + 1)], legN: [10, 2], legF: [-8, -2] } });
        off.set({ pose: { lean: 14 + 4 * Math.sin(t * 2), armN: [95 + 6 * Math.sin(t * 2), 92], armF: [30, 50], legN: [10, 2], legF: [-8, -2] } }); });
    },
    // 14 (32.5-35 s) "and a massive wave crashes against the ship": wide from the safe deck side, white-capped wave against the hull
    async wave(o = {}) {
      await stormLight({ env: 0.45, moon: 1.0, hemi: 0.8, bloom: 0.5 }); stormSky({ fog: 0x22303a, density: 0.004 });
      const sea = ocean({ amp: 2.4, col: 0x08222c, foam: 0.85, y: -14 });
      // deck: teak planks along x, the ship's side wall with lit windows behind, white rail toward the sea (+z)
      const deck = mesh(new THREE.PlaneGeometry(60, 7), P.pbr('wood_floor', { rep: [30, 3], rough: 0.12, color: 0x9a7a5a }), 0, 0, 0); deck.rotation.x = -PI / 2;
      const wallM = P.pbr('metal_painted', { rep: [20, 2], color: 0xe8ecef, rough: 0.4 }); mesh(Bx(60, 6, 0.3), wallM, 0, 3, -3.6);
      const wt = windowsTex(40, 1, { lit: 0.8, tall: true }); const wp = mesh(new THREE.PlaneGeometry(56, 2.0), new THREE.MeshBasicMaterial({ map: wt, transparent: true, toneMapped: false }), 0, 1.9, -3.44); wp.castShadow = false;
      for (let i = 0; i < 8; i++) light(THREE.PointLight, 0xffc98a, 3, -21 + i * 6, 2.6, -2.8, 6);
      for (let i = 0; i < 6; i++) { const b = mesh(new THREE.CapsuleGeometry(0.9, 4.0, 6, 12), Mt(0xf26a1b, { roughness: 0.45 }), -18 + i * 7, 5.0, -1.8); b.rotation.z = PI / 2; }
      const rm = Mt(0xf2f4f6, { roughness: 0.3, metalness: 0.4 }); for (let i = 0; i < 31; i++) mesh(Cy(0.03, 0.03, 1.1, 8), rm, -30 + i * 2, 0.55, 3.3);
      mesh(Bx(60, 0.08, 0.12), Mt(0x8a5a38, { roughness: 0.3 }), 0, 1.12, 3.3); for (const y of [0.4, 0.75]) mesh(Cy(0.015, 0.015, 60, 6), rm, 0, y, 3.3).rotation.z = PI / 2;
      const chair = mesh(Bx(0.7, 0.05, 1.5), Mt(0x2c4f8a, { roughness: 0.7 }), 9, 0.35, 1.0); chair.rotation.x = 0.4;
      // the wave: a curling sheet rising from the sea and breaking against the hull below the rail
      const W = 60, geo = new THREE.PlaneGeometry(W, 1, 120, 40), base = geo.attributes.position.array.slice();
      const foamT = ctex(512, 256, (g, w, h) => { const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, '#f4fafc'); gr.addColorStop(0.25, '#cfe6ea'); gr.addColorStop(0.5, '#2f6e78'); gr.addColorStop(1, '#0a2a34'); g.fillStyle = gr; g.fillRect(0, 0, w, h);
        for (let i = 0; i < 900; i++) { g.fillStyle = `rgba(240,250,252,${0.1 + rnd() * 0.45})`; g.beginPath(); g.ellipse(rnd() * w, Math.pow(rnd(), 1.6) * h * 0.9, 4 + rnd() * 18, 1.5 + rnd() * 5, 0, 0, 7); g.fill(); } }, { rep: [6, 1] });
      const wave = mesh(geo, new THREE.MeshStandardMaterial({ map: foamT, roughness: 0.35, side: THREE.DoubleSide, envMapIntensity: 1.2, transparent: true, opacity: 0.97 }), 0, 0, 0);
      const crest = (u, v) => { // u: rise 0..1, v: 0 bottom..1 top of the sheet -> [y, z]
        const H = -14 + u * 22, z0 = 26 - u * 14, ang = v * (PI * 0.5 + u * PI * 0.55), r = 6 + u * 4;
        return [-14 + Math.sin(ang) * r * (H + 14) / r * 0.9 * v + (H + 14) * v * 0.15, z0 - (1 - Math.cos(ang)) * r * u - v * 2]; };
      const setWave = (u, t) => { const p = geo.attributes.position; for (let i = 0; i < p.count; i++) { const x = base[i * 3], v = base[i * 3 + 1] + 0.5;
        const lip = Math.sin(x * 0.15 + t * 0.8) * 0.8 + Math.sin(x * 0.4) * 0.4; const [yy, zz] = crest(u, v); p.setXYZ(i, x, yy + lip * v, zz + lip * 0.5 * v); }
        p.needsUpdate = true; geo.computeVertexNormals(); };
      const hit = 1.05; burst({ at: V(-2, 0, 5), n: 900, speed: 9, spread: 0.6, up: 1.1, size: 0.9, t0: hit, life: 2.0, stagger: 0.25, dir: [0, 0, -0.35] });
      burst({ at: V(6, -1, 6), n: 600, speed: 7, spread: 0.8, up: 1.0, size: 0.7, t0: hit + 0.15, life: 1.8, stagger: 0.3, dir: [0, 0, -0.3] });
      rain(V(0, 0, 4), 3000, 16, { h: 18, opacity: 0.35, wind: [-7, -3] });
      // hero at the rail in the orange life vest: flinches as the wave hits
      const Pa = { lean: 4, armN: [40, 20], armF: [30, 15], legN: [8, 2], legF: [-8, -2] }, Pb = { lean: -14, armN: [150, 100], armF: [120, 170], legN: [14, 2], legF: [-20, -10] };
      const hero = actor({ ch: HERO_VEST, x: -2.6, y: 0, z: 2.6, h: 1.75, view: 'side', face: 1, expr: 'scared', pose: Pa });
      const deckLamp = light(THREE.SpotLight, 0xffe0b0, 60, -4, 5.4, -2.5, 16); deckLamp.angle = 0.7; deckLamp.penumbra = 0.6; deckLamp.target.position.set(-2.6, 0, 2.6); scene.add(deckLamp.target); deckLamp.castShadow = true;
      cam(V(-7.2, 2.2, -1.2), V(2.5, 3.2, 12), 56);
      shake(0, 13); tick(t => { const u = ease(t / hit); setWave(t < hit ? u : 1 + (t - hit) * 0.4, t); wave.material.opacity = t < hit + 0.3 ? 0.97 : Math.max(0, 0.97 - (t - hit - 0.3) * 0.9);
        const k = t > hit ? 0.05 * Math.exp(-(t - hit) * 2.5) : 0; camera.position.x += Math.sin(t * 40) * k; camera.position.y += Math.cos(t * 33) * k;
        hero.set({ pose: t < hit - 0.1 ? Pa : lerpPose(Pa, Pb, ease((t - hit + 0.1) / 0.25)), expr: t < hit - 0.1 ? 'worried' : 'scared' }); });
      setWave(0, 0);
    },
    // 17 (40-42.5 s) "Minutes later, you're aboard a rescue boat": waterline wide, orange craft afloat, people seated, ship far behind
    async lifeboat(o = {}) {
      await stormLight({ env: 0.4, moon: 0.8, hemi: 0.7 }); stormSky({ fog: 0x1d2a34, density: 0.005 });
      const sea = ocean({ amp: 1.3, col: 0x0a2430, foam: 0.65 });
      const ship = cruiseShip({ roll: 0.16, pitch: -0.05, lit: 0.5 }); ship.position.set(-30, -3.0, -190); ship.rotation.y = 0.35;
      // the boat: orange hull, white rubbing strake, canopy roof on posts so the seated passengers read, amber beacon
      const boat = new THREE.Group(); scene.add(boat); const OR = Mt(0xf26a1b, { roughness: 0.4 }), WH = Mt(0xf4f4f0, { roughness: 0.4 });
      const s = new THREE.Shape(); s.moveTo(-4.2, -1.5); s.lineTo(2.8, -1.5); s.quadraticCurveTo(4.6, -1.3, 5.0, 0); s.quadraticCurveTo(4.6, 1.3, 2.8, 1.5); s.lineTo(-4.2, 1.5); s.quadraticCurveTo(-4.8, 1.5, -4.8, 0); s.quadraticCurveTo(-4.8, -1.5, -4.2, -1.5);
      const hullG = new THREE.ExtrudeGeometry(s, { depth: 1.5, bevelEnabled: true, bevelSize: 0.15, bevelThickness: 0.2, curveSegments: 20 }); hullG.rotateX(-PI / 2); mesh(hullG, OR, 0, -0.6, 0, boat);
      const strake = new THREE.ExtrudeGeometry(s, { depth: 0.12, bevelEnabled: false, curveSegments: 20 }); strake.rotateX(-PI / 2); const st = mesh(strake, WH, 0, 0.55, 0, boat); st.scale.set(1.03, 1, 1.06);
      const roof = mesh(new THREE.CylinderGeometry(1.55, 1.55, 6.4, 24, 1, false, -PI / 2, PI), OR, -0.6, 1.8, 0, boat); roof.rotation.z = PI / 2; roof.scale.set(0.45, 1, 1);
      for (const x of [-3.6, -1.2, 1.2, 2.6]) for (const z of [-1.35, 1.35]) mesh(Cy(0.05, 0.05, 1.3, 8), WH, x, 1.2, z, boat);
      mesh(Bx(1.0, 1.4, 2.6), OR, 3.2, 1.25, 0, boat); const helm = mesh(new THREE.PlaneGeometry(0.9, 0.6), Mt(0x101820, { roughness: 0.05, metalness: 0.7 }), 3.71, 1.55, 0, boat); helm.rotation.y = PI / 2;
      const bea = mesh(Cy(0.12, 0.14, 0.22, 16), Bs(0xffb020), 3.2, 2.08, 0, boat); const beaL = light(THREE.PointLight, 0xffa020, 12, 3.2, 2.3, 0, 14, boat);
      const cabinL = light(THREE.PointLight, 0xffd8a0, 6, -0.6, 1.6, 0, 6, boat);
      // passengers in vests (seated, heads above the gunwale), the hero among them, Officer B at the helm
      const seated = { lean: -2, armN: [30, 82], armF: [24, 76], legN: [90, 4], legF: [86, 0] }, cast = [];
      [[-3.4, PAX[0]], [-2.5, PAX[2]], [-1.5, HERO_VEST], [-0.5, PAX[4]], [0.5, PAX[1]], [1.5, PAX[5]]].forEach(([x, ch], i) => {
        cast.push(actor({ ch: ch === HERO_VEST ? ch : { ...ch, vest: ORANGE, under: ch.shirt }, x, y: 0.35, z: 1.0, h: 1.5, view: 'front', expr: ch === HERO_VEST ? 'worried' : ['tired', 'sad', 'worried', 'tired', 'neutral', 'worried'][i], pose: seated, clip: [0, 0.62], ry: 0, fog: false })); });
      cast.forEach(c => boat.add(c.m));
      const helmsman = actor({ ch: OFF_B, x: 3.0, y: 0.3, z: 0.95, h: 1.7, view: 'side', face: 1, expr: 'neutral', pose: { lean: 4, armN: [80, 90], armF: [70, 85], legN: [6, 1], legF: [-6, -1] }, clip: [0, 0.6], ry: 0 }); boat.add(helmsman.m);
      boat.position.set(2, 0, 6); boat.rotation.y = -0.25;
      rain(V(0, 0, 14), 2600, 16, { h: 16, opacity: 0.34, wind: [-5, 1] });
      burst({ at: V(6, 0.2, 8), n: 300, speed: 3, spread: 1, up: 0.6, size: 0.4, t0: 0, life: 3, stagger: 2.5 });
      cam(V(-6.5, 1.6, 22), V(1.5, 1.2, 3), 46);
      tick(t => { const h = sea.heightAt(boat.position.x, boat.position.z, t), hf = sea.heightAt(boat.position.x + 3, boat.position.z, t), hs = sea.heightAt(boat.position.x, boat.position.z + 1.5, t);
        boat.position.y = h + 0.1; boat.rotation.z = Math.atan2(hf - h, 3) * 0.8; boat.rotation.x = -Math.atan2(hs - h, 1.5) * 0.6; beaL.intensity = 12 * (0.5 + 0.5 * Math.abs(Math.sin(t * 4))); });
    },
    // 21 (50-52.5 s) "Alive.": reverse reveal of the child (orange vest over yellow) with Officer A on the dawn rescue deck
    async reunion(o = {}) {
      const sun = await dawnLight({ k: 2.4, at: V(0, 0, 0) });
      const sea = ocean({ amp: 0.35, col: 0x2a3e58, foam: 0.25, foamCol: 0xffe2c0, y: -6, rough: 0.08 });
      const deck = mesh(new THREE.PlaneGeometry(14, 8), P.pbr('metal_painted', { rep: [6, 4], color: 0x6c747c, rough: 0.18 }), 0, 0, 0); deck.rotation.x = -PI / 2;
      const wall = mesh(Bx(14, 3.2, 0.25), P.pbr('metal_painted', { rep: [6, 2], color: 0xe6e8ea, rough: 0.35 }), 0, 1.6, -3.6);
      for (let i = 0; i < 7; i++) mesh(Bx(0.06, 3.2, 0.12), Mt(0xd6d9dc, { roughness: 0.4 }), -6 + i * 2, 1.6, -3.42);
      const rm = Mt(0xf2f2ee, { roughness: 0.3, metalness: 0.3 }); for (let i = 0; i < 8; i++) mesh(Cy(0.035, 0.035, 1.1, 8), rm, -7 + i * 2, 0.55, 3.6); mesh(Cy(0.04, 0.04, 14, 8), rm, 0, 1.1, 3.6).rotation.z = PI / 2;
      // cage lamp, life ring, coiled rope, yellow equipment box
      const cage = new THREE.Group(); cage.position.set(-2.2, 2.6, -3.4); scene.add(cage); mesh(new THREE.SphereGeometry(0.16, 16, 12), Bs(0xffd890), 0, 0, 0.12, cage); for (let i = 0; i < 6; i++) { const b = mesh(new THREE.TorusGeometry(0.17, 0.012, 6, 24, PI), Mt(0x3a3a3a), 0, 0, 0.12, cage); b.rotation.y = i * PI / 6; }
      light(THREE.PointLight, 0xffcf80, 3, -2.2, 2.6, -3.0, 6);
      const ringT = ctex(256, 16, (g, w, h) => { for (let i = 0; i < 8; i++) { g.fillStyle = i % 2 ? '#f4f2ee' : '#e8541c'; g.fillRect(i * 32, 0, 32, h); } });
      const ring = mesh(new THREE.TorusGeometry(0.42, 0.1, 16, 48), new THREE.MeshStandardMaterial({ map: ringT, roughness: 0.5 }), 3.4, 1.9, -3.35);
      for (let i = 0; i < 5; i++) { const r = mesh(new THREE.TorusGeometry(0.4 - i * 0.04, 0.035, 8, 32), Mt(0xa8875a, { roughness: 0.9 }), -4.6, 0.04 + i * 0.07, -2.6); r.rotation.x = PI / 2; }
      mesh(Bx(1.0, 0.6, 0.6), Mt(0xf0c020, { roughness: 0.5 }), 4.6, 0.3, -2.9);
      // Officer A + the child (orange vest over yellow): the child lifts a hand, the officer nods, hand on the child's shoulder
      const kid = actor({ ch: KID_VEST, x: 0.9, y: 0, z: -0.6, h: 1.75, view: 'front', expr: 'happy', pose: 'stand' });
      const off = actor({ ch: OFF_A, x: 1.75, y: 0, z: -0.9, h: 1.85, view: 'front', expr: 'happy', pose: { lean: -3, armN: [10, 4], armF: [-40, -70], legN: [7, 2], legF: [-7, -2] } });
      groundBlob(0.9, -0.6); groundBlob(1.75, -0.9);
      // the hero, back of the head, grey blanket, in the near left foreground (out of focus feel: soft tint)
      const hero = actor({ ch: HERO_VEST, x: -0.85, y: 0.2, z: 2.6, h: 1.75, view: 'front', back: true, pose: { lean: 0, armN: [20, 60], armF: [-20, -60], legN: [90, 4], legF: [86, 0] }, extra: (g, J) => blanket(g, J), clip: [0, 0.6], tint: 0xd8c8b8 });
      cam(V(-1.4, 1.55, 4.6), V(1.2, 1.05, -1.0), 44);
      tick(t => { const u = ease((t - 0.5) / 0.5);
        kid.set({ pose: { lean: 0, armN: [10 + 140 * u, 4 + 150 * u + 10 * Math.sin(t * 6) * u], armF: [-8, -3], legN: [6, 1], legF: [-6, -1] } });
        off.set({ expr: t > 0.9 ? 'happy' : 'neutral' }); off.m.position.y = 0.0 + (t > 0.9 && t < 1.3 ? -0.02 * Math.sin((t - 0.9) * PI / 0.4) : 0); });
    },
  };
}
