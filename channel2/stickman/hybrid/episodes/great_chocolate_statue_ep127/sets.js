// The Great Chocolate Statue Heist: this episode's sets (night fair, rusty van + cab + cargo, chocolate knight, barn,
// helicopter, thermal view). Everything is built from primitives + library PBR/HDRI; cards are the approved stickmen.
export function scenes({ THREE, V, PI, P, S, scene, camera, renderer, composer, bloom, grade, cam, add, veh, shadowUnder,
                         night, day, blizzard, tick }) {
  const Mt = (c, o = {}) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.7, ...o });
  const Bs = c => new THREE.MeshBasicMaterial({ color: c, toneMapped: false });
  const mesh = (g, m, x = 0, y = 0, z = 0, par = scene) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); o.castShadow = o.receiveShadow = true; par.add(o); return o; };
  const Bx = (w, h, d) => new THREE.BoxGeometry(w, h, d), Cy = (a, b, h, s = 24) => new THREE.CylinderGeometry(a, b, h, s), Sp = r => new THREE.SphereGeometry(r, 24, 16);
  const rnd = (() => { let x = 7; return () => ((x = (x * 9301 + 49297) % 233280) / 233280); })();
  const THIEF = { name: 'THIEF', h: 1.0, hr: 1.05, shirt: '#c9302c', body: 'bean', vest: '#2a2d33', under: '#c9302c', hat: 'beanie', hatCol: '#16181c', hair: 'none' };
  const COLD = 0xa8b6d4, WARM = 0xe6d8c8;
  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));

  const ground = (col = 0xdde5f0, size = 400) => { const p = mesh(new THREE.PlaneGeometry(size, size), P.pbr('snow_ground', { rep: [size / 6, size / 6], rough: 0.9, color: col }), 0, 0, 0); p.rotation.x = -PI / 2; p.castShadow = false; return p; };
  const glow = (x, y, z, col, k = 20, d = 12) => { const l = new THREE.PointLight(col, k, d, 1.6); l.position.set(x, y, z); scene.add(l); return l; };
  const stripes = (a, b) => { const c = document.createElement('canvas'); c.width = 128; c.height = 8; const g = c.getContext('2d'); for (let i = 0; i < 8; i++) { g.fillStyle = i % 2 ? b : a; g.fillRect(i * 16, 0, 16, 8); }
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = THREE.RepeatWrapping; t.repeat.set(2, 1); return t; };
  const rustTex = () => { const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d'); g.fillStyle = '#8a6a58'; g.fillRect(0, 0, 256, 256);
    for (let i = 0; i < 70; i++) { g.fillStyle = `rgba(${130 + rnd() * 40},${70 + rnd() * 30},30,${0.25 + rnd() * 0.4})`; g.beginPath(); g.ellipse(rnd() * 256, rnd() * 256, 4 + rnd() * 22, 3 + rnd() * 12, rnd() * 3, 0, 7); g.fill(); }
    for (let i = 0; i < 30; i++) { g.fillStyle = 'rgba(110,60,30,0.35)'; g.fillRect(rnd() * 256, rnd() * 256, 2, 20 + rnd() * 60); }
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; };

  // ---------- the fair: striped tents, snow caps, strings of warm lights ----------
  function fair(x0, z0, k = 1, o = {}) {
    const g = new THREE.Group(); g.position.set(x0, 0, z0); g.scale.setScalar(k); scene.add(g);
    const cols = [['#d8352c', '#f4f1ea'], ['#1f7a8c', '#f4f1ea'], ['#e8a21c', '#f4f1ea'], ['#7a3a9a', '#f4f1ea']];
    [[-7, 0], [0, -4], [7.5, -1], [-3, -9], [4, -10]].forEach(([x, z], i) => {
      const [a, b] = cols[i % 4], st = stripes(a, b), r = 2.4 + (i % 2) * 0.5;
      mesh(Cy(r, r, 2.2), new THREE.MeshStandardMaterial({ map: st, roughness: 0.85 }), x, 1.1, z, g);
      const roof = mesh(new THREE.ConeGeometry(r + 0.3, 1.9, 24), new THREE.MeshStandardMaterial({ map: st, roughness: 0.85 }), x, 3.15, z, g);
      mesh(new THREE.ConeGeometry(r * 0.55, 0.7, 24), Mt(0xf2f6ff, { roughness: 0.95 }), x, 3.85, z, g);
      mesh(Cy(r + 0.45, r + 0.5, 0.12), Mt(0xf2f6ff, { roughness: 0.95 }), x, 2.25, z, g);     // snow on the eaves
      mesh(Cy(0.04, 0.04, 0.7), Mt(0x333333), x, 4.45, z, g);
    });
    const poles = [[-9, 3], [-3, 3.5], [3, 3.5], [9, 3]];
    poles.forEach(([x, z]) => mesh(Cy(0.07, 0.09, 4.2), Mt(0x3a2c22), x, 2.1, z, g));
    for (let s = 0; s < poles.length - 1; s++) { const [xa, za] = poles[s], [xb, zb] = poles[s + 1];
      for (let i = 0; i <= 12; i++) { const u = i / 12, x = xa + (xb - xa) * u, z = za + (zb - za) * u, y = 4.1 - Math.sin(u * PI) * 0.7;
        mesh(Sp(0.1), Bs([0xffd27a, 0xffb0a0, 0xfff0c0][i % 3]), x, y, z, g); }
      glow(x0 + (xa + xb) / 2 * k, 3.4 * k, z0 + 3 * k, 0xffc680, o.k ?? 26, 14 * k); }
    return g;
  }
  const falling = (n = 2600, sp = 14, wind = [-1.2, 0.3], at) => blizzard(n, sp, wind, at);

  // ---------- the rusty van (front = +z): hollow cargo (open rear), cab, wheels, lights ----------
  function van(o = {}) {
    const g = new THREE.Group(), body = Mt(0x9a8478, { roughness: 0.75, metalness: 0.2, map: rustTex() }), dark = Mt(0x1b1d22, { roughness: 0.8 });
    mesh(Bx(2.0, 0.5, 5.0), dark, 0, 0.5, 0, g);
    mesh(Bx(2.0, 0.07, 3.2), body, 0, 0.78, -0.9, g);                                    // cargo floor
    for (const s of [-1, 1]) mesh(Bx(0.07, 1.7, 3.2), body, s * 0.965, 1.65, -0.9, g);
    mesh(Bx(2.0, 0.07, 3.2), body, 0, 2.5, -0.9, g); mesh(Bx(2.0, 1.7, 0.07), body, 0, 1.65, 0.7, g);
    mesh(Bx(2.0, 0.95, 2.4), body, 0, 1.22, 1.3, g);                                      // cab + bonnet
    mesh(Bx(1.96, 0.85, 1.25), body, 0, 2.1, 1.05, g);
    const gl = mesh(new THREE.PlaneGeometry(1.7, 0.7), Mt(0x0e1218, { roughness: 0.1, metalness: 0.6 }), 0, 2.05, 1.69, g);
    for (const s of [-1, 1]) { mesh(Bx(0.03, 0.55, 0.7), Mt(0x0e1218, { roughness: 0.1 }), s * 0.99, 2.12, 1.05, g);
      mesh(Sp(0.14), Bs(0xfff2cc), s * 0.7, 1.15, 2.52, g); const tl = mesh(Bx(0.14, 0.3, 0.06), Bs(0xff2a1a), s * 0.9, 1.0, -2.5, g); tl.castShadow = false;
      for (const z of [-1.35, 1.7]) { const w = mesh(Cy(0.4, 0.4, 0.26, 20), Mt(0x101114), s * 1.0, 0.4, z, g); w.rotation.z = PI / 2; const h = mesh(Cy(0.2, 0.2, 0.28, 12), Mt(0x888a90, { metalness: 0.7 }), s * 1.0, 0.4, z, g); h.rotation.z = PI / 2; } }
    mesh(Bx(2.1, 0.18, 0.2), Mt(0x4a4a50, { metalness: 0.6 }), 0, 0.62, 2.55, g);
    // rear doors (hinged at the rear corners): o.open = angle in radians
    g.userData.doors = [-1, 1].map(s => { const piv = new THREE.Group(); piv.position.set(s * 0.98, 1.65, -2.5); g.add(piv);
      const d = mesh(Bx(0.98, 1.7, 0.06), body, -s * 0.49, 0, 0, piv); piv.rotation.y = s * (o.open ?? 0); return piv; });
    g.userData.front = 2.5; return g;
  }
  const placeVan = (x, z, ry, o = {}) => { const v = van(o); v.position.set(x, 0, z); v.rotation.y = ry; scene.add(v); v.userData.sh = P.contactShadow(scene, x, z, 6.2, 3, ry + PI / 2, 0.8); return v; };

  // ---------- the chocolate knight (facing +z): torso/arms/head groups so it can sag and lose its head ----------
  function knight(o = {}) {
    const g = new THREE.Group(); g.scale.setScalar(o.s ?? 0.78); const mat = new THREE.MeshPhysicalMaterial({ color: 0x5e3419, roughness: o.rough ?? 0.2, metalness: 0.05, clearcoat: o.coat ?? 1, clearcoatRoughness: 0.1, emissive: 0x1a0c05, emissiveIntensity: 0.3 });
    const milk = new THREE.MeshPhysicalMaterial({ color: 0x7a4a2a, roughness: 0.25, clearcoat: 0.9, emissive: 0x1a0c05, emissiveIntensity: 0.3 });
    for (const s of [-1, 1]) { mesh(Cy(0.14, 0.12, 0.95), mat, s * 0.17, 0.48, 0, g); mesh(Bx(0.26, 0.1, 0.4), mat, s * 0.17, 0.05, 0.08, g); }
    mesh(Bx(0.62, 0.26, 0.34), mat, 0, 1.0, 0, g);
    const up = new THREE.Group(); up.position.y = 1.1; g.add(up);
    const torso = mesh(Cy(0.34, 0.27, 0.85), mat, 0, 0.42, 0, up); mesh(Sp(0.33), mat, 0, 0.55, 0.06, up).scale.set(1, 0.9, 0.8);
    for (const s of [-1, 1]) { mesh(Sp(0.18), milk, s * 0.4, 0.82, 0, up); const arm = new THREE.Group(); arm.position.set(s * 0.4, 0.8, 0); up.add(arm);
      mesh(Cy(0.09, 0.08, 0.8), mat, 0, -0.4, 0, arm); mesh(Sp(0.1), mat, 0, -0.84, 0, arm); arm.userData.s = s; (up.userData.arms ||= []).push(arm); }
    const sw = new THREE.Group(); sw.position.set(0.4, -0.05, 0.12); up.add(sw); mesh(Bx(0.07, 1.25, 0.03), Mt(0x9aa0a8, { metalness: 0.9, roughness: 0.3 }), 0, 0.4, 0, sw); mesh(Bx(0.3, 0.05, 0.05), milk, 0, -0.2, 0, sw);
    const head = new THREE.Group(); head.position.set(0, 1.07, 0); up.add(head);
    mesh(Sp(0.2), mat, 0, 0, 0, head).scale.set(1, 1.15, 1.05); mesh(Bx(0.26, 0.04, 0.05), Mt(0x120805), 0, 0.02, 0.2, head); mesh(Bx(0.04, 0.2, 0.05), Mt(0x120805), 0, -0.06, 0.2, head);
    mesh(Cy(0.04, 0.07, 0.3, 8), milk, 0, 0.3, -0.04, head); mesh(Bx(0.3, 0.05, 0.06), milk, 0, 0.12, 0.17, head);
    const shield = mesh(Bx(0.42, 0.62, 0.07), milk, -0.5, -0.3, 0.15, up); shield.rotation.z = 0.1; mesh(Bx(0.08, 0.5, 0.09), mat, -0.5, -0.3, 0.17, up); mesh(Bx(0.3, 0.08, 0.09), mat, -0.5, -0.2, 0.17, up);
    g.userData = { up, torso, head, mat, arms: up.userData.arms };
    g.userData.sag = s => { up.position.y = 1.1 - 0.22 * s; up.scale.set(1 + 0.22 * s, 1 - 0.22 * s, 1 + 0.2 * s); up.rotation.z = 0.12 * s; for (const a of up.userData.arms) a.rotation.z = a.userData.s * -0.35 * s; head.rotation.z = -0.25 * s; };
    return g;
  }
  const beads = (kn, n, camPos) => { const out = []; for (let i = 0; i < n; i++) { const a = -1.1 + rnd() * 2.2, y = 1.2 + rnd() * 0.9, b = mesh(Sp(0.035 + rnd() * 0.03), Mt(0x5a2e16, { roughness: 0.05 }), Math.sin(a) * 0.33, y, Math.cos(a) * 0.33, kn); out.push({ b, y0: y, sp: 0.1 + rnd() * 0.2, ph: rnd() }); } return out; };

  // ---------- a van cab (camera looks along -z, dash at the front): returns the dash parts ----------
  async function cab(o = {}) {
    await night({ exp: 1.3, hemi: 0.5 }); ground(0xcfd8e6);
    const shell = Mt(0x2a2c31, { roughness: 0.9 }), dashM = Mt(0x24262b, { roughness: 0.55 });
    mesh(Bx(2, 0.06, 2.6), Mt(0x1a1b1e), 0, 0.4, 0.2); mesh(Bx(2, 0.06, 2.6), shell, 0, 1.95, 0.2);
    for (const s of [-1, 1]) mesh(Bx(0.06, 1.6, 2.6), shell, s * 1.0, 1.2, 0.2);
    mesh(Bx(2, 1.3, 0.06), shell, 0, 1.05, 1.5);
    mesh(Bx(1.96, 0.55, 0.75), dashM, 0, 0.82, -0.55);
    mesh(Bx(1.96, 0.1, 0.5), dashM, 0, 1.12, -0.7).rotation.x = -0.25;
    for (const s of [-1, 1]) mesh(Bx(0.07, 0.8, 0.07), shell, s * 0.95, 1.4, -0.9).rotation.x = 0.4;
    mesh(Bx(2, 0.07, 0.07), shell, 0, 1.68, -1.0);
    const wheel = mesh(new THREE.TorusGeometry(0.19, 0.025, 10, 28), Mt(0x111214), -0.3, 1.02, -0.1); wheel.rotation.x = 1.0;
    mesh(Bx(0.5, 0.7, 0.2), Mt(0x5a4a3a), 0.45, 0.75, 0.9); mesh(Bx(0.55, 0.5, 0.5), Mt(0x5a4a3a), -0.45, 0.6, 0.85); mesh(Bx(0.5, 0.75, 0.15), Mt(0x5a4a3a), -0.45, 1.0, 1.2);
    // outside: the lamp posts slide past; the dark snowy road ahead
    const posts = []; for (let i = 0; i < 6; i++) { const p = new THREE.Group(); mesh(Cy(0.07, 0.09, 6), Mt(0x222), 0, 3, 0, p); mesh(Sp(0.2), Bs(0xffd9a0), 0.2, 6, 0, p); p.position.set(3.4, 0, -6 - i * 14); scene.add(p); posts.push(p); }
    const road = mesh(new THREE.PlaneGeometry(6, 200), Mt(0x2c2f36, { roughness: 0.9 }), 0, 0.02, -60); road.rotation.x = -PI / 2;
    tick(t => posts.forEach((p, i) => { p.position.z = -6 - ((i * 14 + t * 11) % 84) + 6; }));
    glow(0.1, 1.15, 0.5, 0xffb070, (o.warm ?? 10) * 0.35, 4);
    if (o.streak) { const st = []; for (let i = 0; i < 70; i++) st.push({ m: mesh(Bx(0.012, 0.012, 0.9 + rnd() * 0.8), Bs(0xf2f6ff), (rnd() - 0.5) * 3.4, 0.7 + rnd() * 1.4, -1 - rnd() * 7), z: -1 - rnd() * 7, v: 18 + rnd() * 14 }); st.forEach(s => s.m.castShadow = false);
      tick(t => st.forEach(s => { s.m.position.z = -8 + ((s.z + 8 + t * s.v) % 8.5); })); }
    // the heater dial (jammed on HOT) and the vents
    const dial = P.panel(0.46, 0.46, (g, w, h) => { g.fillStyle = '#111317'; g.fillRect(0, 0, w, h); g.strokeStyle = '#3a3d44'; g.lineWidth = w * 0.04; g.strokeRect(0, 0, w, h);
      const cx = w / 2, cy = h * 0.58, r = w * 0.36; for (let i = 0; i < 9; i++) { const a = PI * (1.1 + i * 0.1); g.strokeStyle = i > 5 ? '#ff3a22' : '#58a6ff'; g.lineWidth = w * 0.035; g.beginPath(); g.arc(cx, cy, r, a, a + 0.08); g.stroke(); }
      g.strokeStyle = '#f4f1ea'; g.lineWidth = w * 0.04; g.beginPath(); g.moveTo(cx, cy); g.lineTo(cx + Math.cos(PI * 1.88) * r * 0.95, cy + Math.sin(PI * 1.88) * r * 0.95); g.stroke();
      g.fillStyle = '#ff3a22'; g.beginPath(); g.arc(cx, cy, w * 0.07, 0, 7); g.fill(); }, { lit: true, px: 500 });
    dial.position.set(0.2, 0.9, -0.17); scene.add(dial);
    const vents = []; for (const x of [-0.75, 0.0, 0.85]) { const v = new THREE.Group(); v.position.set(x, 1.14, -0.52); scene.add(v);
      mesh(Bx(0.3, 0.12, 0.05), Mt(0x0c0d0f), 0, 0, 0, v); for (let i = 0; i < 4; i++) mesh(Bx(0.28, 0.008, 0.03), Mt(0x2e3036), 0, -0.04 + i * 0.027, 0.03, v); vents.push(v); }
    const rpiv = new THREE.Group(); rpiv.position.set(0, -0.05, 0.05); vents[1].add(rpiv); const rib = mesh(Bx(0.035, 0.3, 0.004), Bs(0xff3a8a), 0, -0.15, 0, rpiv);
    const digits = (txt, col) => P.panel(0.34, 0.17, (g, w, h) => { g.fillStyle = '#07090c'; g.fillRect(0, 0, w, h); g.strokeStyle = '#2a2f36'; g.lineWidth = 8; g.strokeRect(0, 0, w, h);
      g.fillStyle = col; g.shadowColor = col; g.shadowBlur = 14; g.textAlign = 'center'; g.textBaseline = 'middle'; g.font = `900 ${h * 0.7}px Inter, sans-serif`; g.fillText(txt, w / 2, h * 0.54); }, { lit: true, px: 500 });
    return { wheel, dial, vents, rpiv, digits };
  }
  const driver = (o = {}) => P.card(scene, { ch: THIEF, x: -0.3, y: 0.1, z: 0.0, h: 1.75, crop: 0.7, shadow: false, cam: camera, tint: o.tint ?? 0xd4d0cc, ...o });
  const sweat = (x, y, z, n = 8) => { const ds = []; for (let i = 0; i < n; i++) ds.push({ m: mesh(Sp(0.018), Bs(0x9fd8ff), x, y, z), ph: i / n, dx: (rnd() - 0.5) * 0.35 }); tick(t => ds.forEach(d => { const u = (t * 0.9 + d.ph) % 1; d.m.position.set(x + d.dx, y + 0.1 - u * 0.4, z + 0.05); })); };

  // ---------- the barn: exterior and frosty interior ----------
  function barnShell(w = 9, h = 4.6, len = 11) {
    const wood = P.pbr('wood_siding', { rep: [4, 2], color: 0x8a3b2c, rough: 0.9 }), g = new THREE.Group();
    for (const s of [-1, 1]) mesh(Bx(0.2, h, len), wood, s * w / 2, h / 2, 0, g);
    mesh(Bx(w, h, 0.2), wood, 0, h / 2, -len / 2, g);
    for (const s of [-1, 1]) mesh(Bx((w - 3.6) / 2, h, 0.2), wood, s * (3.6 / 2 + (w - 3.6) / 4), h / 2, len / 2, g);
    mesh(Bx(3.6, h - 3.4, 0.2), wood, 0, 3.4 + (h - 3.4) / 2, len / 2, g);
    const roofM = Mt(0x3c3f46, { roughness: 0.8 }), snowM = Mt(0xf4f8ff, { roughness: 0.95 });
    for (const s of [-1, 1]) { const r = mesh(Bx(w * 0.62, 0.18, len + 0.8), roofM, s * w * 0.27, h + 1.05, 0, g); r.rotation.z = -s * 0.5;
      const sn = mesh(Bx(w * 0.62, 0.22, len + 0.9), snowM, s * w * 0.27, h + 1.2, 0, g); sn.rotation.z = -s * 0.5; }
    mesh(new THREE.CylinderGeometry(0.01, 0.01, 0.01), roofM, 0, 0, 0, g);
    const tri = new THREE.Shape(); tri.moveTo(-w / 2, h); tri.lineTo(w / 2, h); tri.lineTo(0, h + 2.3); const tg = new THREE.ShapeGeometry(tri);
    for (const z of [-len / 2 + 0.1, len / 2 - 0.1]) mesh(tg, wood, 0, 0, z, g);
    const doors = [-1, 1].map(s => { const piv = new THREE.Group(); piv.position.set(s * 1.8, 0, len / 2 + 0.05); g.add(piv); mesh(Bx(1.8, 3.4, 0.12), Mt(0x6b2a1f, { roughness: 0.9 }), -s * 0.9, 1.7, 0, piv);
      mesh(Bx(1.8, 0.1, 0.14), Mt(0x1a1a1a), -s * 0.9, 1.7, 0, piv); return piv; });
    g.userData.doors = doors; scene.add(g); return g;
  }
  async function barnInterior(o = {}) {
    await night({ exp: 1.5, hemi: 0.8, fog: 0.004 }); scene.fog = null;
    const wood = P.pbr('wood_siding', { rep: [4, 2], color: 0x8e99a8, rough: 0.9 }), floor = P.pbr('wood_floor', { rep: [3, 3], color: 0x6a7480, rough: 0.8 });
    const W = 9, L = 11, H = 4.6; const fl = mesh(new THREE.PlaneGeometry(W, L), floor, 0, 0, 0); fl.rotation.x = -PI / 2;
    for (const s of [-1, 1]) { const w = mesh(new THREE.PlaneGeometry(L, H), wood, s * W / 2, H / 2, 0); w.rotation.y = -s * PI / 2; }
    const bk = mesh(new THREE.PlaneGeometry(W, H), wood, 0, H / 2, -L / 2); const fr = mesh(new THREE.PlaneGeometry(W, H), wood, 0, H / 2, L / 2); fr.rotation.y = PI;
    const ro = mesh(new THREE.PlaneGeometry(W, L), Mt(0x30343c), 0, H + 0.3, 0); ro.rotation.x = PI / 2;
    const frost = Mt(0xa9b8d0, { roughness: 0.6, emissive: 0x2a3a58, emissiveIntensity: 0.12 });
    for (const z of [-4, -1.5, 1, 3.5]) { mesh(Bx(W, 0.28, 0.28), frost, 0, H - 0.5, z); for (const s of [-1, 1]) mesh(Bx(0.3, H, 0.3), frost, s * (W / 2 - 0.2), H / 2, z); }
    for (let i = 0; i < 14; i++) mesh(Bx(0.5 + rnd(), 0.04, 0.16), Mt(0x8a98b0, { emissive: 0x000000 }), (rnd() - 0.5) * 7, 0.04, (rnd() - 0.5) * 9);   // frost on the floor
    mesh(Bx(1.2, 0.8, 0.8), Mt(0xcbd4e0, { emissive: 0x2a3550 }), 3.4, 0.4, -3.6); mesh(Bx(0.9, 0.7, 0.9), Mt(0xcbd4e0, { emissive: 0x2a3550 }), 3.8, 0.35, -2.5);
    const cold = new THREE.PointLight(0x9fc0ff, 55, 18, 1.5); cold.position.set(0, 4.0, 0); scene.add(cold);
    return { W, L, H };
  }
  const steamAt = (x, y, z, n = 26, k = 1) => { const ps = []; for (let i = 0; i < n; i++) { const m = mesh(Sp(0.1), new THREE.MeshBasicMaterial({ color: 0xf2f6ff, transparent: true, opacity: 0.3, depthWrite: false }), x, y, z); m.castShadow = false; ps.push({ m, ph: i / n, dx: (rnd() - 0.5) * 0.6 * k, dz: (rnd() - 0.5) * 0.6 * k }); }
    tick(t => ps.forEach(p => { const u = (t * 0.45 + p.ph) % 1; p.m.position.set(x + p.dx * u * 2, y + u * 1.6, z + p.dz * u * 2); p.m.scale.setScalar(0.6 + u * 2.6); p.m.material.opacity = 0.34 * (1 - u); })); };

  // ---------- the plain police helicopter (no emblems), nose +z ----------
  function heli(o = {}) {
    const g = new THREE.Group(), hull = Mt(0x2b3140, { roughness: 0.4, metalness: 0.5 });
    mesh(Sp(1), hull, 0, 0, 0, g).scale.set(0.95, 0.9, 1.9); mesh(Sp(0.7), Mt(0x0e1218, { roughness: 0.05, metalness: 0.7 }), 0, 0.15, 1.0, g).scale.set(1.1, 0.9, 1.2);
    mesh(Bx(0.28, 0.3, 3.4), hull, 0, 0.2, -2.8, g); mesh(Bx(0.07, 0.9, 0.5), hull, 0, 0.8, -4.3, g);
    mesh(Cy(0.07, 0.07, 0.4), Mt(0x888), 0, 1.05, 0, g);
    const rot = new THREE.Group(); rot.position.y = 1.25; g.add(rot); for (let i = 0; i < 2; i++) { const b = mesh(Bx(7.2, 0.025, 0.2), Mt(0x15171b), 0, 0, 0, rot); b.rotation.y = i * PI / 2; }
    const disc = mesh(new THREE.CircleGeometry(3.6, 32), new THREE.MeshBasicMaterial({ color: 0xaab4c4, transparent: true, opacity: 0.1, depthWrite: false, side: THREE.DoubleSide }), 0, 1.25, 0, g); disc.rotation.x = -PI / 2; disc.castShadow = false;
    for (const s of [-1, 1]) { const sk = mesh(Cy(0.04, 0.04, 2.6, 8), Mt(0x15171b), s * 0.8, -1.05, 0.1, g); sk.rotation.x = PI / 2; mesh(Cy(0.03, 0.03, 0.55), Mt(0x15171b), s * 0.7, -0.78, 0.7, g); mesh(Cy(0.03, 0.03, 0.55), Mt(0x15171b), s * 0.7, -0.78, -0.5, g); }
    const lamp = mesh(Sp(0.18), Bs(0xffffff), 0, -0.9, 1.2, g); const blink = mesh(Sp(0.07), Bs(0xff2a1a), 0, 0.95, -4.3, g);
    g.userData.spin = t => { rot.rotation.y = t * 38; blink.visible = (t * 2) % 1 < 0.5; };
    // the searchlight: a spot light + a faint visible cone, aimed by g.userData.aim(vec)
    const sp = new THREE.SpotLight(0xf4f8ff, o.k ?? 5000, 90, 0.17, 0.5, 1.2); sp.position.set(0, -0.9, 1.2); g.add(sp); const tg = new THREE.Object3D(); g.add(tg); sp.target = tg; sp.castShadow = false;
    const cone = new THREE.Mesh(new THREE.ConeGeometry(1, 1, 24, 1, true), new THREE.MeshBasicMaterial({ color: 0xdfeaff, transparent: true, opacity: 0.1, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending })); cone.castShadow = false; scene.add(cone);
    g.userData.aim = p => { g.updateMatrixWorld(true); const a = g.localToWorld(V(0, -0.9, 1.2)), d = p.clone().sub(a), L = d.length(); tg.position.copy(g.worldToLocal(p.clone()));
      cone.scale.set(L * 0.17, L, L * 0.17); cone.position.copy(a).addScaledVector(d, 0.5); cone.quaternion.setFromUnitVectors(V(0, -1, 0), d.normalize()); };
    g.userData.sp = sp; g.userData.cone = cone; scene.add(g); return g;
  }

  return {
    // 1: the snowy night fair; the thief heaves the chocolate knight into the open van (frame 0 / thumbnail)
    async fair_load(o = {}) {
      cam(o.view === 'face' ? V(1.6, 2.7, 4.6) : V(-2.0, 1.3, 7.6), o.view === 'face' ? V(-0.4, 2.3, 1.2) : V(-0.3, 1.5, 0), o.view === 'face' ? 38 : 54);
      await night({ exp: 1.45, hemi: 0.7, fog: 0.012 }); ground(0xd6dfee); fair(0, -9, 1.0, { k: 34 });
      const v = placeVan(1.4, 0.2, PI + 0.55, { open: 1.7 });
      const k = knight({ s: 0.95 }); k.position.set(-0.4, 0.6, 1.3); k.rotation.set(0.35, 0.9, 0.1); scene.add(k); k.userData.sag(0);
      glow(-1.5, 3, 3, 0xffd9a0, 40, 12);
      const th = P.card(scene, { ch: THIEF, x: -1.7, y: 0, z: 2.8, h: 2.6, view: 'side', face: 1, expr: 'angry', pose: { lean: 24, armN: [70, 60], armF: [64, 56], legN: [30, 8], legF: [-24, -40] }, cam: camera, tint: 0xc4cce0 });
      tick((t, d) => { th.position.x = -1.7 + Math.sin(t * 6) * 0.04; k.rotation.z = 0.1 + Math.sin(t * 6) * 0.03; });
      falling(3200, 16, [-1.2, 0.2]);
    },
    // 2: the frosted thermometer on a fair post reads -10; the thief taps it, smug
    async cold_post(o = {}) {
      cam(V(0.15, 1.3, 4.4), V(0.0, 1.15, 0), 44);
      await night({ exp: 1.5, hemi: 0.8, fog: 0.01 }); ground(0xd6dfee); fair(-1, -12, 1.2, { k: 40 });
      mesh(Bx(0.16, 3.0, 0.16), Mt(0x4a3326, { roughness: 0.9 }), -0.55, 1.5, 0); mesh(Bx(0.3, 0.1, 0.3), Mt(0xeef3ff), -0.55, 3.03, 0);
      const th = P.panel(0.5, 1.5, (g, w, h) => { g.fillStyle = '#a9bad0'; g.beginPath(); g.roundRect(0, 0, w, h, w * 0.18); g.fill(); g.strokeStyle = '#4a6a92'; g.lineWidth = w * 0.04; g.stroke();
        g.fillStyle = '#c8d8ee'; g.fillRect(w * 0.42, h * 0.08, w * 0.16, h * 0.62); g.fillStyle = '#2a6ad0'; g.fillRect(w * 0.44, h * 0.5, w * 0.12, h * 0.2); g.beginPath(); g.arc(w / 2, h * 0.74, w * 0.16, 0, 7); g.fill();
        g.fillStyle = '#4a6a92'; for (let i = 0; i < 9; i++) g.fillRect(w * 0.6, h * (0.1 + i * 0.065), w * (i % 2 ? 0.1 : 0.17), 4);
        g.fillStyle = '#17325e'; g.textAlign = 'center'; g.font = `900 ${w * 0.3}px Inter, sans-serif`; g.fillText('-10°', w / 2, h * 0.93);
        g.fillStyle = 'rgba(255,255,255,0.55)'; for (let i = 0; i < 40; i++) g.fillRect(rnd() * w, rnd() * h, 3 + rnd() * 6, 2); }, { lit: true, px: 520 });
      th.position.set(-0.45, 1.6, 0.1); scene.add(th);
      const man = P.card(scene, { ch: THIEF, x: 0.5, y: 0, z: 0.45, h: 2.6, view: 'front', expr: 'happy', pose: { lean: 0, armN: [-92, -100], armF: [-8, -3], legN: [6, 1], legF: [-6, -1] }, cam: camera, tint: 0xc4cce0 });
      tick((t, d) => { man.position.y = 0.05 * Math.abs(Math.sin(t * 7)) * (t > d * 0.4 ? 1 : 0); });
      falling(2200, 8, [-0.8, 0.2]);
    },
    // 3: the van cab: the heater dial jammed on HOT; the thief slaps it, angry
    async cab_dial(o = {}) {
      cam(V(0.3, 1.35, 1.5), V(-0.1, 1.05, -0.35), 66);
      const c = await cab({ warm: 14 });
      const th = driver({ expr: 'angry', pose: { lean: 4, armN: [58, 76], armF: [-70, -60], legN: [90, 4], legF: [86, 0] } });
      tick((t, d) => { th.position.x = -0.3 + (Math.floor(t * 4) % 2 ? 0.06 : 0) * (t < d * 0.9 ? 1 : 0); c.dial.position.y = 0.9 + Math.sin(t * 22) * 0.004; camera.position.x += Math.sin(t * 25) * 0.012; });
      falling(1800, 3, [0, 9], V(0, 1, -2));
    },
    // 4: engine off: dash dark, vents still blasting (a ribbon flutters), the thief stares, jaw dropped
    async cab_vent(o = {}) {
      cam(V(0.55, 1.35, 1.45), V(-0.2, 1.1, -0.45), 66);
      const c = await cab({ warm: 3 });
      const th = driver({ expr: 'surprised', pose: { lean: 0, armN: [20, 16], armF: [-20, -14], legN: [90, 4], legF: [86, 0] } });
      steamAt(-0.0, 1.2, -0.35, 14, 0.4); steamAt(0.85, 1.2, -0.35, 12, 0.4);
      tick((t, d) => { c.rpiv.rotation.z = Math.sin(t * 16) * 0.55; c.rpiv.rotation.x = Math.sin(t * 11) * 0.3; });
      falling(1500, 3, [0, 9], V(0, 1, -2));
    },
    // 5: back on the road: the dash thermometer shows 40°; the thief, drenched in sweat, fans himself with his beanie
    async cab_hot(o = {}) {
      cam(V(0.35, 1.35, 1.45), V(-0.15, 1.1, -0.4), 66);
      const c = await cab({ warm: 22, streak: true });
      const d40 = c.digits('40°', '#ff7a1a'); d40.position.set(0.0, 1.05, -0.48); d40.rotation.x = -0.15; d40.scale.setScalar(1.5); scene.add(d40);
      const th = driver({ expr: 'scared', tint: 0xe8d6c4, pose: { lean: -4, armN: [80, 100], armF: [-70, -50], legN: [90, 4], legF: [86, 0] } });
      sweat(-0.3, 1.45, 0.1, 10);
      tick((t, d) => { th.rotation.z = Math.sin(t * 12) * 0.02; });
      falling(1800, 3, [0, 11], V(0, 1, -2));
    },
    // 6: the snowy country road: the van pulls away; far behind, over the fair lights, the helicopter sweeps its searchlight
    async road_chase(o = {}) {
      cam(V(-3.2, 2.4, 19), V(-1, 3.2, -14), 60);
      await night({ exp: 1.5, hemi: 0.7, fog: 0.011 }); ground(0xd6dfee, 600);
      P.street(scene, { len: 300, wid: 7, rot: PI / 2, seed: 4, road: 'road_asphalt_snow', banks: true });
      for (const [x, z] of [[14, -10], [-8, -20], [24, 8], [-22, -34]]) await P.tree(scene, x, z, { bare: true, len: 7, ry: x, tint: 0x8a8580 });
      for (const [x, z] of [[-9, 12], [5, 14], [10, 4], [-14, 3]]) await P.tree(scene, x, z, { bare: true, len: 6, ry: x, tint: 0x8a8580 });
      fair(-12, -52, 1.0, { k: 45 });
      const vn = placeVan(-6, 0, PI / 2); const hl = new THREE.SpotLight(0xfff1d6, 140, 40, 0.5, 0.5, 1.3); hl.position.set(0, 1.2, 2.5); const ht = new THREE.Object3D(); ht.position.set(0, 0, 14); vn.add(hl, ht); hl.target = ht;
      const h = heli({ k: 9000 }); h.position.set(-10, 13, -42); h.rotation.y = 0.8; h.scale.setScalar(1.5);
      tick((t, d) => { vn.position.x = vn.userData.sh.position.x = -6 + t * 3.8; h.userData.spin(t); h.position.x = -10 + t * 1.6; h.userData.aim(V(-12 + Math.sin(t * 1.4) * 8, 0, -50)); });
      falling(2600, 20, [-1, 0.3]);
    },
    // 7: inside the cargo area: the knight glistens, beads of chocolate run down its armour onto the metal floor
    async cargo(o = {}) {
      const head = o.view === 'head';
      cam(head ? V(0.6, 0.9, 1.6) : V(0.5, 1.3, 1.65), head ? V(0.1, 0.8, -0.5) : V(0.0, 1.0, 0), head ? 62 : 66);
      renderer.toneMappingExposure = 1.7; bloom.strength = 0.2; bloom.threshold = 0.85; grade.uniforms.vig.value = 0.45; scene.background = new THREE.Color(0x0b0d12);
      scene.environment = null; scene.add(new THREE.HemisphereLight(0xd0d8e8, 0x70604c, 1.8));
      const metal = P.pbr('metal_painted', { rep: [2, 3], color: 0xd0d8dc, rough: 0.8 });
      const fl = mesh(new THREE.PlaneGeometry(2, 3.4), metal, 0, 0, 0); fl.rotation.x = -PI / 2;
      for (const s of [-1, 1]) { const w = mesh(new THREE.PlaneGeometry(3.4, 2.05), P.pbr('metal_painted', { rep: [3, 2], color: 0xd4c4a8, rough: 0.85 }), s, 1.025, 0); w.rotation.y = -s * PI / 2; }
      const bk = mesh(new THREE.PlaneGeometry(2, 2.05), P.pbr('metal_painted', { rep: [2, 2], color: 0xc8d0d4, rough: 0.9 }), 0, 1.025, -1.7); const ce = mesh(new THREE.PlaneGeometry(2, 3.4), Mt(0x6a7276), 0, 2.05, 0); ce.rotation.x = PI / 2;
      mesh(Bx(0.02, 1.6, 0.01), Bs(0xfff0c8), 0.0, 1.0, -1.68);                       // the crack of light between the rear doors
      const lamp = new THREE.PointLight(0xffe2b0, 12, 8, 1.5); lamp.position.set(0.3, 1.9, 0.9); scene.add(lamp);
      tick(t => { lamp.intensity = 11 + Math.sin(t * 3.1) * 2; });
      const k = knight(); k.position.set(0, 0, head ? -0.2 : 0); k.rotation.y = head ? 0.4 : 0.25; scene.add(k); k.userData.sag(head ? 1 : 0.35); const up = k.userData.up;
      const puddle = mesh(new THREE.CircleGeometry(0.5, 32), Mt(0x6a3a1e, { roughness: 0.05 }), 0, 0.012, 0.15); puddle.rotation.x = -PI / 2; puddle.receiveShadow = false;
      if (!head) { const bs = beads(up, 30); const dr = []; for (let i = 0; i < 6; i++) dr.push(mesh(Sp(0.045), Mt(0x5a2e16, { roughness: 0.05 }), (rnd() - 0.5) * 0.5, 1, 0.3 + (rnd() - 0.5) * 0.4));
        tick((t, d) => { bs.forEach(b => { b.b.position.y = b.y0 - ((t * b.sp + b.ph) % 1) * 0.35; b.b.scale.setScalar(0.8 + ((t * b.sp + b.ph) % 1)); });
          dr.forEach((m, i) => { const u = (t * 0.9 + i / 6) % 1; m.position.y = 1.0 * (1 - u * u); m.visible = m.position.y > 0.03; });
          puddle.scale.setScalar(0.6 + t * 0.5); k.userData.sag(0.1 + 0.4 * clamp(t / d)); }); }
      else { const hd = k.userData.head; const hp = new THREE.Group(); scene.add(hp); k.userData.up.remove(hd); hp.add(hd); hd.position.set(0, 0, 0); hd.rotation.set(0, 0, 0);
        const sx = 0.1; hp.scale.setScalar(1.3);
        tick((t, d) => { const u = clamp((t - d * 0.3) / (d * 0.55)), uu = u * u;
          hp.position.set(sx + 0.55 * u, Math.max(0.17, 1.4 - 1.25 * uu * 1.1), -0.2 - 1.2 * u * u); hp.rotation.set(-u * 9, 0, -u * 2.2 + (1 - clamp(t / (d * 0.3))) * 0.1);
          k.userData.sag(0.8 + 0.2 * clamp(t / (d * 0.4))); if (u < 0.02) hp.rotation.z = Math.sin(t * 20) * 0.03; }); }
    },
    // 9: the snow-covered barn from overhead: the van slides in through the doors; the thief hauls them shut
    async barn_out(o = {}) {
      cam(V(-6, 17, 24), V(0, 0.5, 5), 52);
      await night({ exp: 1.5, hemi: 0.8, fog: 0.012 }); ground(0xe2e9f4, 500);
      const b = barnShell(); b.position.set(0, 0, -4);
      for (const [x, z] of [[-14, -6], [15, -2], [-16, 12], [19, 14]]) await P.tree(scene, x, z, { bare: true, len: 7, ry: x, tint: 0x8a8580 });
      for (let i = 0; i < 12; i++) { mesh(Bx(0.1, 1.2, 0.1), Mt(0x4a3326), -9 + i * 1.7, 0.6, 14); mesh(Bx(1.7, 0.08, 0.06), Mt(0x4a3326), -9 + i * 1.7 + 0.85, 0.9, 14); }
      const v = placeVan(0, 30, PI, {}); const vl = new THREE.SpotLight(0xfff1d6, 200, 40, 0.5, 0.5, 1.3); vl.position.set(0, 1.2, -2.5); const vt = new THREE.Object3D(); vt.position.set(0, 0, -14); v.add(vl, vt); vl.target = vt;
      const th = P.card(scene, { ch: THIEF, x: 3.3, y: 0, z: 2.3, h: 2.6, view: 'front', expr: 'happy', pose: { lean: -8, armN: [60, 30], armF: [-60, -30], legN: [18, 6], legF: [-18, -6] }, cam: camera, tint: 0xc4cce0 });
      glow(0, 2.4, 8, 0xffc680, 40, 16);
      tick((t, d) => { const u = clamp(t / (d * 0.62)), e = u * u * (3 - 2 * u); v.position.z = v.userData.sh.position.z = 30 - e * 28; const c = clamp((t - d * 0.6) / (d * 0.32));
        b.userData.doors[0].rotation.y = -1.7 * (1 - c); b.userData.doors[1].rotation.y = 1.7 * (1 - c); th.position.x = 3.3 - c * 1.3; });
      falling(3200, 24, [-1.5, 0.3], V(0, 0, 8));
    },
    // 10: frost on every beam: the thief drags the headless, sagging knight from the van (vents blasting) to an icy corner
    async barn_frost(o = {}) {
      cam(V(1.3, 1.7, 5.2), V(0.4, 1.2, -0.5), 56);
      const B = await barnInterior(); const v = placeVan(-2.6, -1.6, PI / 2 + 0.1, { open: 1.2 }); glow(-2.0, 1.5, -0.2, 0xff9a50, 40, 8);
      steamAt(-3.2, 1.9, -0.4, 22, 1); steamAt(-2.6, 1.9, -1.0, 16, 1);
      const k = knight(); k.position.set(0.3, 0, -0.2); k.rotation.y = -0.4; scene.add(k); k.userData.sag(1); k.userData.head.visible = false;
      const th = P.card(scene, { ch: THIEF, x: 1.3, y: 0, z: 0.7, h: 2.6, view: 'front', expr: 'angry', pose: { lean: 18, armN: [-60, -40], armF: [-70, -52], legN: [20, 4], legF: [-16, -30] }, cam: camera, tint: 0xd4d6e0 });
      steamAt(1.3, 1.62, 0.15, 10, 0.2);
      tick((t, d) => { const u = clamp(t / d); k.position.x = -0.3 + 1.3 * u; th.position.x = 0.95 + 1.3 * u + 0.05 * Math.sin(t * 7); k.rotation.y = -0.4 + 0.3 * u; });
    },
    // 11: close on the knight's shoulder: the chocolate turns dull and hard, frost crystals growing
    async knight_set(o = {}) {
      cam(V(0.75, 1.55, 1.5), V(0.1, 1.25, 0), 44);
      const B = await barnInterior(); renderer.toneMappingExposure = 0.8; const k = knight({ rough: 0.2 }); k.position.set(0, 0, 0); k.rotation.y = 0.1; scene.add(k); k.userData.sag(1); k.userData.head.visible = false;
      const crystals = []; for (let i = 0; i < 70; i++) { const a = -1.4 + rnd() * 2.6, y = 1.1 + rnd() * 0.4, sx = i < 35 ? 0.31 : -0.31, m = mesh(new THREE.ConeGeometry(0.006 + rnd() * 0.008, 0.03 + rnd() * 0.05, 5), Mt(0xf2f8ff, { emissive: 0x304060, roughness: 0.2 }), sx + Math.sin(a) * 0.14, y, Math.cos(a) * 0.14 + 0.05); m.scale.setScalar(0.001); crystals.push({ m, at: rnd() * 0.7 }); }
      const mat = k.userData.mat; const c0 = new THREE.Color(0x5e3419), c1 = new THREE.Color(0x6e5a54);
      tick((t, d) => { const u = clamp(t / d); mat.color.copy(c0).lerp(c1, u); mat.roughness = 0.22 + 0.7 * u; mat.clearcoat = 1 - u; crystals.forEach(c => c.m.scale.setScalar(clamp((u - c.at) / 0.3) || 0.001)); });
      steamAt(0.9, 1.9, 0.9, 6, 0.1);
    },
    // 12: the thief wipes his brow, thumbs up, the knight's head tucked under his other arm, big grin
    async saved_grin(o = {}) {
      cam(V(0.2, 1.3, 4.3), V(0.0, 1.05, 0), 44);
      const B = await barnInterior(); glow(-1.6, 1.8, -1.4, 0xff9a50, 26, 7);
      const th = P.card(scene, { ch: THIEF, x: 0.1, y: 0, z: 0, h: 2.6, view: 'front', expr: 'happy', pose: { lean: 0, armN: [150, 120], armF: [-24, 30], legN: [6, 1], legF: [-6, -1] }, cam: camera, tint: 0xe2dcd6 });
      const hd = knight().userData.head; scene.add(hd); hd.parent.remove(hd); scene.add(hd); hd.position.set(-0.55, 0.8, 0.25); hd.scale.setScalar(0.95);
      const kn = knight(); kn.position.set(2.4, 0, -2.5); scene.add(kn); kn.userData.sag(1); kn.userData.head.visible = false;
      tick((t, d) => { th.position.y = 0.02 * Math.abs(Math.sin(t * 6)); hd.position.y = 0.8 + th.position.y; });
      steamAt(0.15, 1.7, 0.2, 8, 0.15);
    },
    // 13: the barnyard looking up: the helicopter passes low over the barn roof, its searchlight sweeping past and missing
    async yard_up(o = {}) {
      cam(V(2.0, 0.9, 12), V(0.4, 7.5, 0), 62);
      await night({ exp: 1.5, hemi: 0.8, fog: 0.014 }); ground(0xe2e9f4, 500);
      const b = barnShell(); b.position.set(-1.0, 0, -4); b.rotation.y = 0.0;
      const h = heli({ k: 12000 }); h.scale.setScalar(1.3); h.rotation.y = PI / 2;
      for (const [x, z] of [[-12, 8], [12, 4]]) await P.tree(scene, x, z, { bare: true, len: 7, ry: x, tint: 0x8a8580 });
      const sn = []; for (let i = 0; i < 50; i++) sn.push({ m: mesh(Sp(0.07), Bs(0xf2f6ff), -3 + rnd() * 6, 7 + rnd() * 2, -4 + (rnd() - 0.5) * 8), ph: rnd(), v: 1 + rnd() * 2 });
      tick((t, d) => { const u = clamp(t / d); h.position.set(14 - 26 * u, 13, 2); h.userData.spin(t); h.userData.aim(V(12 - 34 * u + 4, 0, 6));
        sn.forEach(s => { const q = (t * 0.7 + s.ph) % 1; s.m.position.x = -3 + (s.m.position.x + 3 - q * 0) + 0; s.m.position.y = 7 + q * 5 * s.v; s.m.position.x += -0.12; }); });
      falling(3000, 16, [-5, 0], V(0, 0, 8));
    },
    // 14/15: the helicopter's heat camera: everything cold blue/purple; then one barn blazing white and orange
    async thermal(o = {}) {
      const hot = o.hot !== false && o.view === 'lock';
      cam(o.view === 'lock' ? V(-2, 22, 24) : V(-26, 36, 26), o.view === 'lock' ? V(-2, 1, 0) : V(-26, 0, 8), o.view === 'lock' ? 62 : 66);
      renderer.toneMappingExposure = 1.0; bloom.strength = 0.5; bloom.threshold = 0.85; grade.uniforms.vig.value = 0.5; scene.background = new THREE.Color(0x2a1a7a);
      const B = (c, w, h, d, x, y, z) => mesh(Bx(w, h, d), Bs(c), x, y, z);
      const cold = [0x1c2a9a, 0x4a1e9a, 0x2438b0, 0x5a2aa8, 0x1a2080, 0x3c1c8c];
      for (let i = 0; i < 9; i++) for (let j = 0; j < 6; j++) { const f = B(cold[(i * 3 + j * 5) % 6], 14, 0.05, 11, -62 + i * 14.4, 0, -22 + j * 11.6); f.castShadow = false; }
      for (let i = 0; i < 9; i++) B(0x6a8aff, 0.9, 1.2, 70, -60 + i * 14.4 + 7, 0.1, 10);    // hedges
      const rd = B(0x0c0a40, 200, 0.06, 6, 0, 0.12, 14); for (let i = 0; i < 40; i++) B(0x8a6af0, 0.8, 0.07, 0.4, -90 + i * 4.8, 0.2, 14);
      for (const [x, z] of [[-52, 4], [-44, 4], [-36, 20], [-28, 5], [-14, 21], [-6, 4], [10, 21], [18, 5], [24, 4], [-46, 22]]) { B(0x6a4ad0, 5, 2.4, 4, x, 1.2, z); B(0x9a6ae0, 5.4, 0.4, 4.4, x, 2.6, z); B(0x9a6ae0, 3.2, 1.0, 4.2, x, 3.1, z); }
      for (let i = 0; i < 26; i++) { const m = mesh(Sp(1.1 + rnd()), Bs(0x3a2090), -60 + rnd() * 120, 1, -20 + rnd() * 40); m.castShadow = false; }
      const barn = B(hot ? 0xffffff : 0x5a3cb8, 7, 3.6, 9, -2, 1.8, 0); const roof = B(hot ? 0xffd070 : 0x8a5ad8, 7.4, 0.4, 9.4, -2, 3.8, 0);
      { const tr = new THREE.Shape(); tr.moveTo(-3.7, 0); tr.lineTo(3.7, 0); tr.lineTo(0, 2.6); const gb = mesh(new THREE.ShapeGeometry(tr), Bs(hot ? 0xffb060 : 0x8a5ad8), -2, 3.8, 4.55); gb.castShadow = false; }
      if (hot) { mesh(Bx(2.6, 2.6, 0.05), Bs(0xff5a10), -2, 1.4, 4.56).castShadow = false; mesh(Bx(1.8, 1.5, 0.06), Bs(0xfff0c0), -2, 1.1, 4.6).castShadow = false; mesh(Bx(1.1, 0.7, 0.07), Bs(0xff2a08), -2, 1.65, 4.64).castShadow = false; }
      if (hot) { const spot = new THREE.Mesh(new THREE.PlaneGeometry(14, 14), new THREE.MeshBasicMaterial({ color: 0xff7a18, transparent: true, opacity: 0.4, blending: THREE.AdditiveBlending, depthWrite: false })); spot.rotation.x = -PI / 2; spot.position.set(-2, 0.3, 0); scene.add(spot);
        const vv = B(0xff3a10, 2.1, 0.1, 5, -2, 4.05, 0); }
      // the camera overlay (brackets + crosshair + scanlines) glued in front of the camera
      const hud = P.panel(1.5, 2.6, (g, w, h) => { g.strokeStyle = 'rgba(210,230,255,0.85)'; g.lineWidth = 7; const m = w * 0.06, L = w * 0.12;
        for (const [x, y, sx, sy] of [[m, m, 1, 1], [w - m, m, -1, 1], [m, h - m, 1, -1], [w - m, h - m, -1, -1]]) { g.beginPath(); g.moveTo(x, y + sy * L); g.lineTo(x, y); g.lineTo(x + sx * L, y); g.stroke(); }
        g.beginPath(); g.moveTo(w / 2 - 28, h / 2); g.lineTo(w / 2 + 28, h / 2); g.moveTo(w / 2, h / 2 - 28); g.lineTo(w / 2, h / 2 + 28); g.stroke();
        g.fillStyle = 'rgba(0,0,0,0.12)'; for (let y = 0; y < h; y += 8) g.fillRect(0, y, w, 3); }, { px: 400, transparent: true, lit: true });
      hud.material.depthTest = false; hud.renderOrder = 10; scene.add(hud);
      tick(() => { const d = V(); camera.getWorldDirection(d); hud.position.copy(camera.position).addScaledVector(d, 1.9); hud.quaternion.copy(camera.quaternion); const hh = 2 * 1.9 * Math.tan(camera.fov * PI / 360); hud.scale.set(hh * 0.5625 / 1.5, hh / 2.6, 1); });
    },
    // 16: real view again: the searchlight slams onto the barn; through a crack in the door the thief peers up, the knight's head in his arms
    async door_crack(o = {}) {
      cam(V(0.1, 1.5, 3.8), V(0.0, 1.4, -0.4), 42);
      renderer.toneMappingExposure = 1.2; bloom.strength = 0.5; bloom.threshold = 0.7; grade.uniforms.vig.value = 0.55; scene.background = new THREE.Color(0x1a2236);
      scene.add(new THREE.HemisphereLight(0x9aaacc, 0x3a3c48, 1.6)); const fl = new THREE.PointLight(0xe8f0ff, 14, 6, 1.4); fl.position.set(0.2, 1.9, 1.8); scene.add(fl);
      const wood = P.pbr('wood_siding', { rep: [2, 2], color: 0x5c4a46, rough: 0.9 });
      const dr = mesh(new THREE.PlaneGeometry(4, 4), wood, 0, 2, -1.1);
      for (const x of [-1.15, 1.2]) mesh(Bx(0.07, 3.6, 0.04), Bs(0xf6faff), x, 2.0, -1.06);        // light pouring through the cracks
      const crack = mesh(Bx(0.1, 1.5, 0.05), Bs(0xffffff), 0.25, 1.9, -1.04);
      for (const x of [-1.15, 1.2, 0.25]) { const cn = new THREE.SpotLight(0xe8f2ff, 90, 8, 0.7, 0.8, 1.2); cn.position.set(x, 2, -1.0); const t = new THREE.Object3D(); t.position.set(x * 0.6, 0.6, 3); scene.add(cn, t); cn.target = t; }
      mesh(Bx(0.2, 0.2, 3.2), Mt(0x3b2d28), 0, 3.6, -1.0).rotation.y = 0; mesh(Bx(4, 0.2, 0.2), Mt(0x3b2d28), 0, 0.2, -1.0);
      const th = P.card(scene, { ch: THIEF, x: 0.25, y: 0, z: 0.2, h: 2.6, view: 'front', expr: 'surprised', pose: { lean: 0, armN: [34, 70], armF: [-36, -72], legN: [6, 1], legF: [-6, -1] }, crop: 0.75, cam: camera, tint: 0xd8d2cc, shadow: false });
      const hd = knight().userData.head; scene.add(hd); hd.parent.remove(hd); scene.add(hd); hd.position.set(-0.75, 0.9, 0.6); hd.scale.setScalar(1.4);
      const flash = new THREE.PointLight(0xf0f6ff, 0, 7, 1.4); flash.position.set(0.3, 1.9, 0.5); scene.add(flash);
      tick((t, d) => { const u = clamp(t / 0.35); flash.intensity = 10 * u * (0.9 + 0.1 * Math.sin(t * 50)); th.position.x = 0.25 + Math.sin(t * 30) * 0.004 * (t < 0.6 ? 1 : 0); });
    },
  };
}
