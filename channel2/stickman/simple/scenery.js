// scenery.js: illustrated GRAYSCALE environments with selective colour + emotional lighting (owner's art direction 2026-12-14).
// Characters stay simple (stickfig.js); the world carries the detail: layered depth, ink outlines, simple shadows, light pools.
// Plain browser script: window.Scenery = { helpers..., SCENES: { forest, nightroom, street, river } } (each scene: (c, W, H)).
(function () {
  const INK = '#1d1d1d', g = (v, a) => a == null ? `rgb(${v},${v},${v})` : `rgba(${v},${v},${v},${a})`;
  let seed = 11; const R = () => ((seed = (seed * 16807) % 2147483647) / 2147483647); const reseed = (s) => { seed = s; };
  function poly(c, pts, fill, lw = 4, stroke = INK) { c.beginPath(); pts.forEach((p, i) => i ? c.lineTo(p[0], p[1]) : c.moveTo(p[0], p[1])); c.closePath();
    if (fill) { c.fillStyle = fill; c.fill(); } if (lw) { c.lineWidth = lw; c.strokeStyle = stroke; c.lineJoin = 'round'; c.stroke(); } }
  function grad(c, x0, y0, x1, y1, stops) { const gr = c.createLinearGradient(x0, y0, x1, y1); stops.forEach(([k, col]) => gr.addColorStop(k, col)); return gr; }
  function glow(c, x, y, r, col, a = 1) { const gr = c.createRadialGradient(x, y, 0, x, y, r); gr.addColorStop(0, col); gr.addColorStop(1, 'rgba(0,0,0,0)');
    c.save(); c.globalAlpha = a; c.globalCompositeOperation = 'lighter'; c.fillStyle = gr; c.fillRect(x - r, y - r, 2 * r, 2 * r); c.restore(); }
  function dark(c, W, H, x, y, r0, r1, a) {        // darkness everywhere except around one light (emotional lighting)
    const gr = c.createRadialGradient(x, y, r0, x, y, r1); gr.addColorStop(0, 'rgba(8,8,14,0)'); gr.addColorStop(1, `rgba(8,8,14,${a})`); c.fillStyle = gr; c.fillRect(0, 0, W, H); }
  function vignette(c, W, H, a = 0.35) { dark(c, W, H, W / 2, H * 0.5, H * 0.35, H * 0.8, a); }
  // union-outlined blobs: stroke every shape thick, then fill every shape -> one clean ink outline around the cluster
  function blobs(c, circles, fill, lw) { c.save(); c.lineWidth = lw * 2; c.strokeStyle = INK; for (const [x, y, r] of circles) { c.beginPath(); c.arc(x, y, r, 0, 7); c.stroke(); }
    c.fillStyle = fill; for (const [x, y, r] of circles) { c.beginPath(); c.arc(x, y, r, 0, 7); c.fill(); } c.restore(); }
  function tree(c, x, gy, h, shade, lw = 4) {       // broadleaf: trunk + scalloped crown, a few inner leaf strokes
    poly(c, [[x - h * 0.035, gy], [x - h * 0.025, gy - h * 0.55], [x + h * 0.025, gy - h * 0.55], [x + h * 0.04, gy]], g(Math.max(0, shade - 45)), lw);
    const cs = []; for (let i = 0; i < 7; i++) cs.push([x + (R() - 0.5) * h * 0.42, gy - h * (0.62 + R() * 0.3), h * (0.13 + R() * 0.1)]);
    blobs(c, cs, g(shade), lw);
    c.save(); c.strokeStyle = g(Math.max(0, shade - 35)); c.lineWidth = lw * 0.6; c.lineCap = 'round';
    for (let i = 0; i < 6; i++) { const [cx, cy, r] = cs[i % cs.length]; c.beginPath(); c.arc(cx + (R() - 0.5) * r, cy + (R() - 0.3) * r, r * 0.35, 0.2, 2.2); c.stroke(); } c.restore();
  }
  function pine(c, x, gy, h, shade, lw = 3) {
    poly(c, [[x - h * 0.03, gy], [x - h * 0.03, gy - h * 0.2], [x + h * 0.03, gy - h * 0.2], [x + h * 0.03, gy]], g(Math.max(0, shade - 40)), lw);
    const T = [[0.15, 0.55, 0.34], [0.38, 0.75, 0.27], [0.6, 1, 0.19]].map(([b, t, w]) => [[x - h * w, gy - h * b], [x, gy - h * t], [x + h * w, gy - h * b]]);
    c.save(); c.lineWidth = lw * 2; c.strokeStyle = INK; c.lineJoin = 'round'; for (const t of T) { poly(c, t, null, 0); c.stroke(); }
    c.fillStyle = g(shade); for (const t of T) { poly(c, t, null, 0); c.fill(); } c.restore();
  }
  function mountains(c, W, base, peaks, shade, lw, snow) {   // peaks: [x, height, halfWidth]
    for (const [x, h, w] of peaks) { const P = [x, base - h];
      poly(c, [[x - w, base], P, [x + w * 0.15, base]], g(shade), 0); poly(c, [P, [x + w, base], [x + w * 0.15, base]], g(shade - 22), 0);
      c.save(); c.strokeStyle = g(shade - 40); c.lineWidth = lw * 0.6; for (let k = 1; k < 4; k++) { c.beginPath(); c.moveTo(P[0] + w * 0.08 * k, P[1] + h * 0.18 * k); c.lineTo(P[0] + w * 0.22 * k, P[1] + h * 0.26 * k); c.stroke(); } c.restore();
      if (snow) poly(c, [P, [x - w * 0.2, base - h * 0.78], [x - w * 0.08, base - h * 0.83], [x + w * 0.02, base - h * 0.76], [x + w * 0.12, base - h * 0.84], [x + w * 0.2, base - h * 0.8]], g(242), lw * 0.7, g(shade - 50));
      poly(c, [[x - w, base], P, [x + w, base]], null, lw, g(shade - 70)); }
  }
  function grass(c, x0, x1, y0, y1, n, shade, lw = 2.5) { c.save(); c.strokeStyle = g(shade); c.lineWidth = lw; c.lineCap = 'round';
    for (let i = 0; i < n; i++) { const x = x0 + R() * (x1 - x0), y = y0 + R() * (y1 - y0), s = 8 + (y - y0) / (y1 - y0 + 1) * 14;
      c.beginPath(); c.moveTo(x - s * 0.5, y - s); c.lineTo(x, y); c.lineTo(x + s * 0.4, y - s * 1.1); c.moveTo(x, y); c.lineTo(x + s * 0.05, y - s * 1.3); c.stroke(); } c.restore(); }
  function rays(c, W, H, x, y, a = 0.1) { c.save(); c.globalCompositeOperation = 'lighter';
    for (let i = 0; i < 5; i++) { const s = x + (i - 2) * 160; c.fillStyle = `rgba(255,255,240,${a * (0.6 + R() * 0.6)})`; poly(c, [[s, y], [s + 60, y], [s + 560, H], [s + 380, H]], c.fillStyle, 0); } c.restore(); }
  const S = window.StickFig;
  // ------------------------------------------------------------------ the four representative compositions
  const SCENES = {
    // 1. adventure: grayscale forest trail, daylight rays; colour only on the cast (and the map)
    forest(c, W, H) { reseed(21);
      c.fillStyle = grad(c, 0, 0, 0, H, [[0, g(232)], [0.6, g(210)], [1, g(190)]]); c.fillRect(0, 0, W, H);
      mountains(c, W, 980, [[150, 330, 300], [560, 420, 340], [930, 300, 280]], 205, 3, true);
      for (let i = 0; i < 16; i++) pine(c, -40 + i * 75 + R() * 30, 1060 + R() * 20, 260 + R() * 120, 182, 2.5);
      poly(c, [[-20, 1040], [W + 20, 1040], [W + 20, H + 20], [-20, H + 20]], g(176), 0);
      for (let i = 0; i < 7; i++) tree(c, -60 + i * 190 + R() * 60, 1120 + R() * 30, 520 + R() * 140, 150, 3.5);
      poly(c, [[470, 1110], [560, 1110], [760, 1400], [700, 1650], [1000, H + 20], [120, H + 20], [380, 1640], [520, 1380]], g(212), 3, g(150));   // the path
      grass(c, 0, W, 1150, H, 160, 120); for (let i = 0; i < 10; i++) { const x = R() * W, y = 1300 + R() * 600; blobs(c, [[x, y, 14 + R() * 18]], g(185), 3); }
      tree(c, -150, 1980, 1250, 95, 5); tree(c, 1230, 2000, 1300, 105, 5);                                    // big near trees frame the shot
      rays(c, W, H, 520, -40, 0.06);
      S.fig(c, { x: 400, y: 1460, H: 330, ch: 'mia', pose: 'walk', face: 1, expr: 'confused' });
      const J = S.fig(c, { x: 640, y: 1800, H: 620, ch: 'sam', pose: { lean: 3, armN: { to: [760, 1390] }, armF: { to: [700, 1420] }, legN: [24, 6], legF: [-20, -36] }, face: 1, expr: 'happy' });
      c.save(); c.translate(745, 1395); c.rotate(-0.15); poly(c, [[-70, -55], [70, -55], [70, 55], [-70, 55]], '#efe3c4', 4); c.strokeStyle = '#b55b3a'; c.lineWidth = 4; c.setLineDash([10, 8]);
      c.beginPath(); c.moveTo(-50, 30); c.quadraticCurveTo(0, -40, 45, 10); c.stroke(); c.setLineDash([]); c.strokeStyle = g(150); c.lineWidth = 2; c.beginPath(); c.moveTo(-23, -55); c.lineTo(-23, 55); c.moveTo(23, -55); c.lineTo(23, 55); c.stroke(); c.restore();
      vignette(c, W, H, 0.25);
    },
    // 2. emotional night interior: a moonlit room, one candle; warm light on the character, everything else in blue-grey dark
    nightroom(c, W, H) { reseed(5);
      c.fillStyle = g(96); c.fillRect(0, 0, W, H);
      for (let y = 0; y < 1350; y += 110) { c.strokeStyle = g(86); c.lineWidth = 3; c.beginPath(); c.moveTo(0, y); c.lineTo(W, y); c.stroke(); }
      poly(c, [[0, 1350], [W, 1350], [W, H], [0, H]], g(70), 0); for (let x = -200; x < W + 200; x += 140) { c.strokeStyle = g(58); c.lineWidth = 3; c.beginPath(); c.moveTo(W / 2 + (x - W / 2) * 0.4, 1350); c.lineTo(x, H); c.stroke(); }
      poly(c, [[560, 280], [960, 280], [960, 900], [560, 900]], '#28324a', 8);                                  // window: the night sky
      glow(c, 820, 420, 160, 'rgba(200,210,235,0.5)'); c.fillStyle = '#e9ecf2'; c.beginPath(); c.arc(820, 420, 52, 0, 7); c.fill();
      for (let i = 0; i < 14; i++) { c.fillStyle = 'rgba(230,235,245,0.8)'; c.fillRect(580 + R() * 360, 300 + R() * 300, 3, 3); }
      for (let i = 0; i < 6; i++) tree(c, 590 + i * 70, 900, 200 + R() * 90, 42, 2);
      c.strokeStyle = g(40); c.lineWidth = 10; c.beginPath(); c.moveTo(760, 280); c.lineTo(760, 900); c.moveTo(560, 590); c.lineTo(960, 590); c.stroke(); poly(c, [[560, 280], [960, 280], [960, 900], [560, 900]], null, 10, g(40));
      for (const [x0, d] of [[470, 1], [1050, -1]]) { poly(c, [[x0, 230], [x0 + d * 130, 230], [x0 + d * 100, 1000], [x0 - d * 20, 1000]], g(78), 4);
        c.strokeStyle = g(62); c.lineWidth = 3; for (let k = 1; k < 4; k++) { c.beginPath(); c.moveTo(x0 + d * 32 * k, 240); c.lineTo(x0 + d * 26 * k, 990); c.stroke(); } }
      poly(c, [[90, 520], [330, 520], [330, 540], [90, 540]], g(60), 4); poly(c, [[120, 400], [210, 400], [210, 520], [120, 520]], g(110), 4); poly(c, [[140, 420], [190, 420], [190, 500], [140, 500]], g(80), 3);
      poly(c, [[240, 455], [300, 455], [300, 520], [240, 520]], g(105), 4);
      // the character behind the table, then the table over his lap
      S.fig(c, { x: 470, y: 1640, H: 680, ch: 'gus', pose: { lean: 6, hip: 0.33, armN: { to: [640, 1395] }, armF: { to: [600, 1405] }, legN: [90, 4], legF: [86, 0] }, face: 1, expr: 'sad', shadow: false });
      poly(c, [[180, 1420], [1000, 1420], [1040, 1470], [140, 1470]], g(88), 5); poly(c, [[180, 1470], [220, 1470], [220, 1900], [180, 1900]], g(66), 5); poly(c, [[940, 1470], [980, 1470], [980, 1900], [940, 1900]], g(66), 5);
      poly(c, [[760, 1270], [800, 1270], [800, 1420], [760, 1420]], '#efe6cf', 4);                              // the candle (selective colour)
      c.fillStyle = '#ffb347'; c.beginPath(); c.moveTo(780, 1196); c.quadraticCurveTo(806, 1240, 780, 1268); c.quadraticCurveTo(754, 1240, 780, 1196); c.fill();
      c.fillStyle = '#fff3c2'; c.beginPath(); c.ellipse(780, 1248, 7, 14, 0, 0, 7); c.fill();
      poly(c, [[300, 1395], [420, 1395], [430, 1420], [290, 1420]], g(200), 3);                                  // an old photo on the table
      dark(c, W, H, 780, 1250, 120, 950, 0.72);
      glow(c, 780, 1250, 620, 'rgba(255,150,60,0.42)'); glow(c, 780, 1240, 140, 'rgba(255,210,120,0.6)');
    },
    // 3. city street at night: grayscale buildings, a few warm windows, a lamp pool of light, a parked car; a comic confrontation
    street(c, W, H) { reseed(9);
      c.fillStyle = grad(c, 0, 0, 0, H, [[0, g(38)], [0.55, g(70)], [1, g(60)]]); c.fillRect(0, 0, W, H);
      const B = [[-40, 420, 300, 82], [250, 260, 260, 96], [500, 520, 240, 76], [730, 330, 380, 90]];
      for (const [x, y, w, s] of B) { poly(c, [[x, y], [x + w, y], [x + w, 1450], [x, 1450]], g(s), 5);
        for (let wy = y + 50; wy < 1370; wy += 120) for (let wx = x + 30; wx < x + w - 50; wx += 80) { const lit = R() < 0.22;
          poly(c, [[wx, wy], [wx + 44, wy], [wx + 44, wy + 66], [wx, wy + 66]], lit ? '#f4c25b' : g(s - 34), 3); if (lit) glow(c, wx + 22, wy + 33, 90, 'rgba(255,190,90,0.25)'); } }
      poly(c, [[-20, 1450], [W + 20, 1450], [W + 20, 1560], [-20, 1560]], g(120), 4);                            // pavement
      poly(c, [[-20, 1560], [W + 20, 1560], [W + 20, H + 20], [-20, H + 20]], g(52), 0);
      c.strokeStyle = g(150); c.lineWidth = 10; c.setLineDash([70, 60]); c.beginPath(); c.moveTo(0, 1780); c.lineTo(W, 1780); c.stroke(); c.setLineDash([]);
      // parked car (grayscale)
      poly(c, [[620, 1640], [660, 1560], [900, 1555], [960, 1630], [1080, 1640], [1080, 1730], [600, 1730]], g(105), 5); poly(c, [[675, 1572], [770, 1570], [770, 1628], [655, 1630]], g(60), 4); poly(c, [[790, 1570], [885, 1568], [935, 1628], [790, 1628]], g(60), 4);
      for (const x of [690, 990]) { c.fillStyle = INK; c.beginPath(); c.arc(x, 1735, 46, 0, 7); c.fill(); c.fillStyle = g(130); c.beginPath(); c.arc(x, 1735, 18, 0, 7); c.fill(); }
      // street lamp + its pool of warm light
      poly(c, [[150, 700], [166, 700], [166, 1510], [150, 1510]], g(30), 3); poly(c, [[158, 700], [300, 700], [300, 716], [158, 716]], g(30), 3); poly(c, [[262, 716], [338, 716], [324, 748], [276, 748]], g(30), 3);
      c.save(); c.globalCompositeOperation = 'lighter'; c.fillStyle = grad(c, 0, 748, 0, 1560, [[0, 'rgba(255,200,110,0.35)'], [1, 'rgba(255,200,110,0.05)']]); poly(c, [[276, 748], [324, 748], [700, 1560], [-60, 1560]], c.fillStyle, 0); c.restore();
      glow(c, 300, 750, 120, 'rgba(255,220,150,0.8)'); glow(c, 320, 1500, 420, 'rgba(255,190,100,0.3)');
      S.fig(c, { x: 210, y: 1520, H: 560, ch: 'sam', pose: { lean: -4, armN: { to: [330, 1290] }, armF: { to: [300, 1300] }, legN: [6, 0], legF: [-6, 0] }, face: 1, expr: 'scared' });
      c.save(); c.translate(355, 1285); c.rotate(-0.05); poly(c, [[-70, -14], [70, -14], [70, 14], [-70, 14]], '#d3483a', 4); poly(c, [[-70, -14], [70, -14], [60, -24], [-60, -24]], '#e25b4c', 4); c.restore();   // a pizza box (selective colour)
      S.fig(c, { x: 520, y: 1530, H: 560, ch: 'lou', pose: { lean: -6, armN: [92, 88], armF: { to: [500, 1290] }, legN: [8, 2], legF: [-8, -2] }, face: -1, expr: 'angry' });
      c.fillStyle = '#f4f1e8'; c.font = 'bold 64px "DejaVu Sans", sans-serif'; c.textAlign = 'center'; c.fillText('?!', 600, 830);
      vignette(c, W, H, 0.4);
    },
    // 4. adventure on the water: grayscale mountains + jungle banks, a river, a little boat; colour only on the crew
    river(c, W, H) { reseed(33);
      c.fillStyle = grad(c, 0, 0, 0, H, [[0, g(222)], [0.45, g(205)], [1, g(180)]]); c.fillRect(0, 0, W, H);
      mountains(c, W, 900, [[80, 520, 360], [520, 700, 420], [980, 480, 340]], 196, 3, true);
      c.fillStyle = grad(c, 0, 700, 0, 920, [[0, 'rgba(240,240,240,0)'], [1, 'rgba(240,240,240,0.85)']]); c.fillRect(0, 700, W, 220);   // valley mist
      mountains(c, W, 1060, [[-60, 360, 320], [300, 300, 300], [1150, 380, 330]], 162, 3, false);
      poly(c, [[-20, 1040], [W + 20, 1040], [W + 20, H + 20], [-20, H + 20]], g(150), 0);
      poly(c, [[470, 1040], [610, 1040], [760, 1300], [1100, 1700], [1100, H + 20], [-20, H + 20], [-20, 1700], [380, 1320]], g(196), 4, g(120));   // the river
      c.save(); c.strokeStyle = g(232); c.lineWidth = 4; c.lineCap = 'round'; for (let i = 0; i < 26; i++) { const y = 1080 + R() * 820, k = (y - 1040) / 880, x = 540 + (R() - 0.5) * (140 + k * 1000), l = 20 + k * 70;
        c.beginPath(); c.moveTo(x - l, y); c.quadraticCurveTo(x, y - 8, x + l, y); c.stroke(); } c.restore();
      for (let i = 0; i < 5; i++) tree(c, -40 + i * 95, 1130 + i * 40, 420 + R() * 160, 108 + i * 5, 3.5);
      for (let i = 0; i < 5; i++) tree(c, 760 + i * 90, 1250 - i * 40, 420 + R() * 160, 118 - i * 4, 3.5);
      // crew in the boat: Mia points ahead (bow), Sam rows (stern); hull drawn over their legs
      const by = 1700;
      S.fig(c, { x: 690, y: by + 10, H: 420, ch: 'mia', pose: { lean: 4, hip: 0.3, armN: [100, 95], armF: [20, 60], legN: [90, 4], legF: [86, 0] }, face: 1, expr: 'surprised', shadow: false });
      S.fig(c, { x: 420, y: by + 10, H: 470, ch: 'sam', pose: { lean: 10, hip: 0.3, armN: { to: [560, 1560] }, armF: { to: [530, 1575] }, legN: [90, 4], legF: [86, 0] }, face: 1, expr: 'scared', shadow: false });
      c.strokeStyle = g(80); c.lineWidth = 12; c.lineCap = 'round'; c.beginPath(); c.moveTo(560, 1560); c.lineTo(250, 1880); c.stroke(); poly(c, [[230, 1850], [270, 1890], [230, 1940], [190, 1900]], g(80), 4);
      poly(c, [[200, 1615], [960, 1615], [870, 1775], [290, 1775]], g(118), 5); c.strokeStyle = g(90); c.lineWidth = 4; c.beginPath(); c.moveTo(240, 1690); c.lineTo(920, 1690); c.stroke(); poly(c, [[200, 1615], [960, 1615], [950, 1635], [210, 1635]], g(140), 4);
      c.save(); c.strokeStyle = g(235); c.lineWidth = 5; for (const s of [-1, 1]) { c.beginPath(); c.moveTo(580 + s * 330, 1785); c.quadraticCurveTo(580 + s * 410, 1800, 580 + s * 490, 1785); c.stroke(); } c.restore();
      c.fillStyle = 'rgba(0,0,0,0.15)'; c.beginPath(); c.ellipse(580, 1785, 400, 28, 0, 0, 7); c.fill();
      vignette(c, W, H, 0.22);
    },
  };
  window.Scenery = { SCENES, poly, tree, pine, mountains, glow, dark, vignette, grass, rays, blobs };
})();
