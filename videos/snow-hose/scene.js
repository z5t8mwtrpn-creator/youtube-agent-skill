// "The Hose That Sprays Snow": a 60 s vertical Short.
// Backgrounds are four Blender plates rendered on Higgsfield 3D Jutsu (summer, light snow, deep snow, ending).
// Everything else (characters, hose, snow, clouds, close-up inserts) is drawn here, frame by frame.
(function () {
  const W = 1080, H = 1920;
  const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
  const lerp = (a, b, t) => a + (b - a) * t;
  const seg = (t, a, b) => clamp((t - a) / (b - a));
  const sm = (t, a, b) => { const x = seg(t, a, b); return x * x * (3 - 2 * x); };
  const ease = (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
  const back = (x) => { const c1 = 1.9, c3 = c1 + 1; return x <= 0 ? 0 : x >= 1 ? 1 : 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); };
  const bump = (t, a, b) => Math.sin(seg(t, a, b) * Math.PI);
  const hash = (n) => { const s = Math.sin(n * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };
  const INK = '#1b1714';
  // Blender camera projection (metres -> plate px)
  const P = (x, y, z = 0) => { const d = y + 3.5; return [540 + (x - 0.4) * 1330 / d, 1070 + (1.45 - z) * 1330 / d]; };
  const ppm = (y) => 1330 / (y + 3.5);

  // ---------- plates ----------
  const IMG = {};
  const scr = document.createElement('canvas'); scr.width = W; scr.height = H; const sg = scr.getContext('2d');
  function makeDry() {
    const c = document.createElement('canvas'); c.width = W; c.height = H; const x = c.getContext('2d');
    x.drawImage(IMG.summer, 0, 0);
    const d = x.getImageData(0, 0, W, H), p = d.data;
    for (let i = 0; i < p.length; i += 4) {
      const r = p[i], g = p[i + 1], b = p[i + 2];
      if (g > r - 4 && g > b + 25 && (i / 4 / W) > 1000) {
        const L = (r + g + b) / 3, k = 0.8;
        p[i] = lerp(r, Math.min(255, L * 1.42), k); p[i + 1] = lerp(g, L * 1.12, k); p[i + 2] = lerp(b, L * 0.55, k);
      }
    }
    x.putImageData(d, 0, 0); IMG.dry = c;
  }
  window.READY = Promise.all(['summer', 'light', 'deep', 'ending'].map((n) => new Promise((res) => {
    const im = new Image(); im.onload = () => { IMG[n] = im; res(); }; im.onerror = () => { console.error('plate failed', n); res(); };
    im.src = 'plates/plate_' + n + '.png';
  }))).then(makeDry);

  // ---------- timing ----------
  const T = {
    cough: 7.85, squeeze: 10.3, pipIn: 13.2, ball1: 16.0, ball2: 16.6, ball3: 17.15, face: 17.65,
    skyJet: 22.15, cloud: 23.35, fall: 24.8, handlePop: 35.75, deep0: 37.0, deep1: 40.2,
    mail: 40.5, car: 41.8, click: 50.14, stop: 50.95, melt0: 52.0, melt1: 53.8, end: 55.95, tiny: 56.4,
  };
  const snowAmt = (t) => (sm(t, 24.7, 26.6) * 0.55 + sm(t, 30, 34) * 0.25 + sm(t, 36.5, 39) * 0.45) * (1 - sm(t, T.stop, T.stop + 0.35));
  const whiteout = (t) => sm(t, 36.7, 40) * (1 - sm(t, T.stop - 0.2, T.stop + 0.6));
  const cloudAmt = (t) => sm(t, T.cloud, T.cloud + 1.3) * (1 - sm(t, T.stop + 0.1, T.stop + 1.4));
  const deepRest = (t) => sm(t, T.deep0, T.deep1);
  const melt = (t) => sm(t, T.melt0, T.melt1);
  const deepVis = (t) => deepRest(t) * (1 - melt(t));
  const haze = (t) => (t < 7 ? 1 : 0) + (t > T.melt0 && t < T.end ? sm(t, 52.6, 53.8) : 0) + (t >= T.end ? 0.35 : 0);
  const sunAmt = (t) => (t < 10 ? 1 : 0) + (t > T.melt0 && t < T.end ? melt(t) : 0) + (t >= T.end ? 0.8 : 0);

  // ---------- plate compositing ----------
  function hazy(g, img, amt, t) {
    if (amt < 0.02) { g.drawImage(img, 0, 0); return; }
    g.drawImage(img, 0, 0, W, 980, 0, 0, W, 980);
    for (let y = 980; y < H; y += 10) {
      const dx = Math.sin(y * 0.05 + t * 7.5) * amt * 3.2 * (0.4 + (y - 980) / 900);
      g.drawImage(img, 0, y, W, 10, dx, y, W, 10);
    }
  }
  function groundLight(g, t) {
    const r = ease(seg(t, 10.55, 13.1)) * 1500;
    if (r <= 1) return;
    sg.globalCompositeOperation = 'source-over'; sg.clearRect(0, 0, W, H);
    sg.save(); sg.beginPath(); sg.rect(0, 1256, W, H); sg.clip();
    const gr = sg.createRadialGradient(800, 1450, Math.max(0, r - 160), 800, 1450, r);
    gr.addColorStop(0, '#000'); gr.addColorStop(1, 'rgba(0,0,0,0)');
    sg.fillStyle = r >= 1499 ? '#000' : gr; sg.fillRect(0, 0, W, H); sg.restore();
    sg.globalCompositeOperation = 'source-in'; sg.drawImage(IMG.light, 0, 0); sg.globalCompositeOperation = 'source-over';
    g.drawImage(scr, 0, 0);
  }
  function deepLayer(g, t) {
    const a = deepRest(t); if (a <= 0) return;
    const m = sm(t, T.mail, T.mail + 0.8), c = sm(t, T.car, T.car + 0.8);
    sg.globalCompositeOperation = 'source-over'; sg.clearRect(0, 0, W, H);
    sg.fillStyle = '#000'; sg.fillRect(0, 0, W, H);
    sg.globalCompositeOperation = 'destination-out';
    const hole = (x, y, r, k) => { if (k >= 1) return; const gr = sg.createRadialGradient(x, y, r * 0.55, x, y, r); gr.addColorStop(0, `rgba(0,0,0,${1 - k})`); gr.addColorStop(1, 'rgba(0,0,0,0)'); sg.fillStyle = gr; sg.beginPath(); sg.arc(x, y, r, 0, 7); sg.fill(); };
    hole(80, 1150, 300, m); hole(1130, 1230, 380, c);
    sg.globalCompositeOperation = 'source-in'; sg.drawImage(IMG.deep, 0, 0); sg.globalCompositeOperation = 'source-over';
    g.globalAlpha = a; g.drawImage(scr, 0, 0); g.globalAlpha = 1;
  }
  function plates(g, t) {
    if (t >= T.end) { hazy(g, IMG.ending, haze(t), t); return; }
    const mt = melt(t), hz = haze(t);
    if (mt >= 1) { hazy(g, IMG.summer, hz, t); return; }
    hazy(g, t < 10 ? IMG.dry : IMG.summer, t < 10 ? hz : 0, t);
    if (t > 10.5) groundLight(g, t);
    const top = sm(t, 25.3, 28.3); if (top > 0) { g.globalAlpha = top; g.drawImage(IMG.light, 0, 0); g.globalAlpha = 1; }
    deepLayer(g, t);
    if (mt > 0) { g.globalAlpha = mt; hazy(g, IMG.summer, hz, t); g.globalAlpha = 1; }
  }

  // ---------- sky ----------
  function puffCloud(g, cx, cy, w, amt, colTop, colBot, seed = 0) {
    const kb = back(clamp(amt * 1.3));
    if (kb > 0) { const gb = g.createLinearGradient(0, cy, 0, cy + 0.24 * w); gb.addColorStop(0, colTop); gb.addColorStop(1, colBot); g.fillStyle = gb; g.beginPath(); g.ellipse(cx, cy + 0.12 * w, 0.52 * w * kb, 0.12 * w * kb, 0, 0, 7); g.fill(); }
    const puffs = [[-0.42, 0.1, 0.22], [-0.24, -0.05, 0.29], [0.0, -0.13, 0.34], [0.25, -0.04, 0.28], [0.44, 0.1, 0.21], [-0.12, 0.12, 0.25], [0.15, 0.13, 0.25]];
    puffs.forEach(([dx, dy, r], i) => {
      const k = back(clamp(amt * 1.5 - i * 0.07));
      if (k <= 0) return;
      const R = r * w * k, px = cx + dx * w + Math.sin(seed + i) * 4, py = cy + dy * w;
      const gr = g.createRadialGradient(px - R * 0.3, py - R * 0.45, R * 0.1, px, py, R * 1.05);
      gr.addColorStop(0, colTop); gr.addColorStop(1, colBot);
      g.fillStyle = gr; g.beginPath(); g.arc(px, py, R, 0, 7); g.fill();
    });
  }
  function sky(g, t) {
    const sa = sunAmt(t);
    if (sa > 0) {
      g.save(); g.globalCompositeOperation = 'screen';
      const pul = 1 + 0.05 * Math.sin(t * 3);
      const gr = g.createRadialGradient(915, 150, 10, 915, 150, 650 * pul);
      gr.addColorStop(0, `rgba(255,236,170,${0.85 * sa})`); gr.addColorStop(0.25, `rgba(255,200,120,${0.35 * sa})`); gr.addColorStop(1, 'rgba(255,180,90,0)');
      g.fillStyle = gr; g.fillRect(0, 0, W, 1300);
      g.restore();
      g.globalAlpha = clamp(sa); const sg2 = g.createRadialGradient(900, 135, 5, 915, 150, 78);
      sg2.addColorStop(0, '#fffdf2'); sg2.addColorStop(0.7, '#ffe680'); sg2.addColorStop(1, '#ffc83a');
      g.fillStyle = sg2; g.beginPath(); g.arc(915, 150, 74, 0, 7); g.fill(); g.globalAlpha = 1;
    }
    const ca = cloudAmt(t);
    if (ca > 0) {
      const gr = g.createLinearGradient(0, 0, 0, 720);
      gr.addColorStop(0, `rgba(120,132,150,${0.55 * ca})`); gr.addColorStop(1, 'rgba(120,132,150,0)');
      g.fillStyle = gr; g.fillRect(0, 0, W, 720);
      const dk = whiteout(t);
      const top = `rgb(${lerp(255, 226, dk)},${lerp(255, 231, dk)},${lerp(255, 238, dk)})`, bot = dk > 0.5 ? '#8794a8' : '#b4c0d2';
      const drift = Math.sin(t * 0.4) * 10;
      puffCloud(g, 230 + drift, 250, 440, ca, top, bot, 1);
      puffCloud(g, 850 - drift, 210, 480, ca * 0.97, top, bot, 2);
      puffCloud(g, 560, 330, 560, ca * 0.94, top, bot, 3);
    }
  }

  // ---------- particles ----------
  function flake(g, x, y, r, a) {
    g.globalAlpha = a; g.fillStyle = '#ffffff'; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill();
    g.strokeStyle = 'rgba(110,140,185,0.5)'; g.lineWidth = Math.max(1, r * 0.2); g.stroke(); g.globalAlpha = 1;
  }
  // continuous snow jet out of a nozzle tip
  function jet(g, t, tip, ang, o) {
    const n = o.n || 70, L = o.life || 1, sz = o.size || 6, seed = o.seed || 0, tOff = o.tOff ?? 1e9, amt = o.amt ?? 1;
    const at = (a, an, sp) => [tip[0] + Math.cos(an) * sp * a, tip[1] + Math.sin(an) * sp * a + 0.5 * o.grav * a * a];
    const aMin = Math.max(0, t - tOff), aMax = Math.min(L * 0.38, t - o.tOn);
    if (aMax > aMin) {
      g.save(); g.lineCap = 'round'; g.lineJoin = 'round';
      for (const [w, c] of [[sz * 2.2 + 4, 'rgba(110,140,185,0.45)'], [sz * 2.2, 'rgba(255,255,255,0.95)']]) {
        g.strokeStyle = c; g.lineWidth = w; g.globalAlpha = amt; g.beginPath();
        for (let k = 0; k <= 12; k++) { const a = lerp(aMin, aMax, k / 12); const p = at(a, ang, o.spd); k ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1]); }
        g.stroke();
      }
      g.restore();
    }
    for (let i = 0; i < n; i++) {
      const h1 = hash(i + seed * 13.1), h2 = hash(i * 2.3 + seed + 0.5), h3 = hash(i * 5.7 + seed + 1);
      const ph = (t / L + h1) % 1, a = ph * L, emit = t - a;
      if (emit < o.tOn || emit > tOff) continue;
      const p = at(a, ang + (h2 - 0.5) * (o.spread ?? 0.18), o.spd * (0.82 + 0.36 * h3));
      flake(g, p[0] + Math.sin(i + t * 3) * a * 12, p[1], sz * (0.45 + 1.2 * ph) * (0.6 + 0.8 * h3), amt * Math.min(1, (1 - ph) * 2.5));
    }
  }
  // one-shot burst of flakes (the cough)
  function burst(g, t, t0, pos, o) {
    const age = t - t0; if (age < 0) return;
    const n = o.n || 50;
    if (o.puff && age < 1.2) {
      for (let k = 0; k < 6; k++) {
        const r = (o.puff * 0.4 + age * o.puff * 1.6) * (0.6 + hash(k + 3) * 0.6);
        const px = pos[0] + Math.cos(o.ang + (hash(k) - 0.5) * 1.2) * age * o.v * 0.35, py = pos[1] + Math.sin(o.ang + (hash(k) - 0.5) * 1.2) * age * o.v * 0.35;
        g.globalAlpha = 0.55 * (1 - age / 1.2); g.fillStyle = '#f4f8ff'; g.beginPath(); g.arc(px, py, r, 0, 7); g.fill();
      }
      g.globalAlpha = 1;
    }
    for (let i = 0; i < n; i++) {
      const h1 = hash(i * 1.7 + 9), h2 = hash(i * 3.1 + 2), h3 = hash(i * 4.3 + 7);
      const an = o.ang + (h1 - 0.5) * o.spread, v = o.v * (0.25 + 0.75 * h2);
      const d = v * (1 - Math.exp(-age * 3)) / 3;
      const x = pos[0] + Math.cos(an) * d + Math.sin(age * 2 + i) * 14 * age;
      const y = pos[1] + Math.sin(an) * d + o.fall * age * (0.6 + 0.6 * h3);
      flake(g, x, y, o.size * (0.5 + h3), clamp((o.life - age) / 0.6));
    }
  }
  function snowfall(g, t, amt, wind, scale = 1) {
    if (amt <= 0.01) return;
    const n = Math.floor(280 * amt);
    for (let i = 0; i < n; i++) {
      const h1 = hash(i * 1.3), h2 = hash(i * 2.9 + 4), h3 = hash(i * 7.1 + 1);
      const sp = 160 + h2 * 260, r = (2.5 + h3 * 7) * scale;
      const y = ((h1 * (H + 60) + t * sp) % (H + 60)) - 30;
      const x = ((((hash(i * 5.3) * 1.3 * W + wind * t * sp * 0.7 + Math.sin(t * 1.3 + i) * 25) % (W + 60)) + W + 60) % (W + 60)) - 30;
      flake(g, x, y, r, 0.9 * clamp(amt * 1.6));
    }
  }
  function steam(g, t, amt) {
    if (amt <= 0.01) return;
    for (let i = 0; i < 60; i++) {
      const h1 = hash(i * 3.3 + 1), h2 = hash(i * 1.9 + 8), ph = (t * 0.7 + h2) % 1;
      const x = h1 * W + Math.sin(t * 2 + i) * 20, y = 1290 + hash(i * 9.1) * 600 - ph * 380;
      const r = 20 + ph * 60;
      const gr = g.createRadialGradient(x, y, 0, x, y, r);
      gr.addColorStop(0, 'rgba(255,255,255,0.5)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
      g.globalAlpha = amt * Math.sin(ph * Math.PI); g.fillStyle = gr;
      g.beginPath(); g.arc(x, y, r, 0, 7); g.fill();
    }
    g.globalAlpha = 1;
  }

  // ---------- props ----------
  function nozzle(g, hand, ang, s, dial = true) {
    // pistol-grip garden nozzle, shaded prop; returns tip position
    g.save(); g.translate(hand[0], hand[1]); g.rotate(ang);
    const grd = g.createLinearGradient(0, -0.5 * s, 0, 0.25 * s);
    grd.addColorStop(0, '#ffe27a'); grd.addColorStop(1, '#d99a00');
    g.fillStyle = grd; g.beginPath(); g.moveTo(-0.25 * s, -0.42 * s); g.lineTo(0.95 * s, -0.4 * s); g.lineTo(0.95 * s, -0.1 * s); g.lineTo(-0.25 * s, -0.1 * s); g.closePath(); g.fill();
    g.beginPath(); g.moveTo(-0.22 * s, -0.2 * s); g.lineTo(0.05 * s, -0.2 * s); g.lineTo(0.02 * s, 0.32 * s); g.lineTo(-0.2 * s, 0.32 * s); g.closePath(); g.fill();
    const mt = g.createLinearGradient(0, -0.42 * s, 0, -0.08 * s); mt.addColorStop(0, '#f6f8fa'); mt.addColorStop(1, '#7f8790');
    g.fillStyle = mt; g.fillRect(0.95 * s, -0.37 * s, 0.32 * s, 0.24 * s);
    if (dial) { g.fillStyle = '#3b4252'; g.beginPath(); g.ellipse(0.42 * s, -0.43 * s, 0.13 * s, 0.06 * s, 0, 0, 7); g.fill(); g.fillStyle = '#8fd3ff'; g.beginPath(); g.arc(0.42 * s, -0.44 * s, 0.035 * s, 0, 7); g.fill(); }
    g.restore();
    const c = Math.cos(ang), sn = Math.sin(ang), lx = 1.27 * s, ly = -0.25 * s;
    return [hand[0] + c * lx - sn * ly, hand[1] + sn * lx + c * ly];
  }
  function hose(g, from, feet, hand, w) {
    g.save(); g.lineCap = 'round';
    for (const [lw, col] of [[w + 4, '#13401f'], [w, '#2f9e4f']]) {
      g.strokeStyle = col; g.lineWidth = lw; g.beginPath(); g.moveTo(from[0], from[1]);
      const gx = hand[0] + 6, gy = feet[1] + 3;
      g.bezierCurveTo(from[0] + (gx - from[0]) * 0.3, Math.max(from[1], gy) + 14, gx - 70, gy + 10, gx, gy);
      g.quadraticCurveTo(hand[0] + 22, (gy + hand[1]) / 2, hand[0], hand[1] + w);
      g.stroke();
    }
    g.restore();
  }
  const REEL = [446, 1222];
  function snowman(g, t, pos, k) {
    const balls = [[0.3, T.ball1], [0.22, T.ball2], [0.16, T.ball3]];
    const mt = melt(t);
    let y = pos[1];
    if (mt > 0) {
      g.fillStyle = 'rgba(170,200,230,0.6)'; g.beginPath(); g.ellipse(pos[0], pos[1], 0.42 * k * mt + 0.1 * k, 0.07 * k, 0, 0, 7); g.fill();
    }
    if (mt >= 1) return;
    g.fillStyle = 'rgba(60,80,120,0.22)'; g.beginPath(); g.ellipse(pos[0] - 0.15 * k, pos[1] + 2, 0.4 * k, 0.05 * k, 0, 0, 7); g.fill();
    const sq = 1 - mt;
    let headY = 0;
    balls.forEach(([r, t0], i) => {
      const s = back(seg(t, t0, t0 + 0.32)); if (s <= 0) return;
      const R = r * k * s, ry = R * sq;
      const cy = y - ry;
      const gr = g.createRadialGradient(pos[0] - R * 0.35, cy - ry * 0.45, R * 0.1, pos[0], cy, R * 1.05);
      gr.addColorStop(0, '#ffffff'); gr.addColorStop(0.7, '#e8eef7'); gr.addColorStop(1, '#a9b9d1');
      g.fillStyle = gr; g.beginPath(); g.ellipse(pos[0], cy, R * (1 + mt * 0.3), ry, 0, 0, 7); g.fill();
      if (i === 2) headY = cy;
      y = cy - ry * 0.75;
    });
    const f = back(seg(t, T.face, T.face + 0.3)) * sq;
    if (f > 0 && headY) {
      const r = 0.16 * k;
      g.fillStyle = INK; for (const s of [-1, 1]) { g.beginPath(); g.arc(pos[0] + s * r * 0.35, headY - r * 0.2, r * 0.1 * f, 0, 7); g.fill(); }
      g.fillStyle = '#ff7f27'; g.beginPath(); g.moveTo(pos[0], headY - r * 0.05); g.lineTo(pos[0] + r * 0.9 * f, headY + r * 0.08); g.lineTo(pos[0], headY + r * 0.18); g.closePath(); g.fill();
      g.strokeStyle = '#6b4423'; g.lineWidth = Math.max(2, k * 0.015); g.lineCap = 'round';
      const my = headY + 0.16 * k + 0.22 * k * 0.6;
      for (const s of [-1, 1]) { g.beginPath(); g.moveTo(pos[0] + s * 0.18 * k, my); g.lineTo(pos[0] + s * 0.42 * k * f, my - 0.16 * k * f); g.lineTo(pos[0] + s * 0.5 * k * f, my - 0.24 * k * f); g.stroke(); }
      g.fillStyle = '#e8443a'; g.fillRect(pos[0] - 0.15 * k, headY + 0.13 * k, 0.3 * k, 0.05 * k * f);
    }
  }
  function popsicle(g, hand, h, t) {
    const melted = seg(t, 0, 4.4) * 0.35;
    g.save(); g.translate(hand[0], hand[1]);
    g.fillStyle = '#d9b27a'; g.fillRect(-0.01 * h, -0.08 * h, 0.02 * h, 0.08 * h);
    const bh = 0.13 * h * (1 - melted);
    const gr = g.createLinearGradient(-0.04 * h, 0, 0.04 * h, 0); gr.addColorStop(0, '#ff9bb3'); gr.addColorStop(1, '#e8436a');
    g.fillStyle = gr; Chars.roundRect(g, -0.037 * h, -0.08 * h - bh, 0.074 * h, bh, 0.03 * h); g.fill();
    g.restore();
    for (let i = 0; i < 4; i++) {
      const ph = (t * 1.1 + i / 4) % 1;
      g.fillStyle = '#ff6f91'; g.globalAlpha = 1 - ph * 0.5;
      g.beginPath(); g.arc(hand[0] + (i - 1.5) * 4, hand[1] - 0.08 * h + ph * 0.5 * h, 0.012 * h, 0, 7); g.fill();
    }
    g.globalAlpha = 1;
  }
  function wheel(g, c, r, ang, scale = 1) {
    g.save(); g.translate(c[0], c[1]); g.rotate(ang); g.scale(scale, scale);
    const gr = g.createRadialGradient(-r * 0.3, -r * 0.3, r * 0.1, 0, 0, r * 1.1); gr.addColorStop(0, '#ff7a6b'); gr.addColorStop(1, '#a5180f');
    g.strokeStyle = gr; g.lineWidth = r * 0.2; g.beginPath(); g.arc(0, 0, r * 0.88, 0, 7); g.stroke();
    g.lineWidth = r * 0.13; g.lineCap = 'round';
    for (let k = 0; k < 4; k++) { const a = k * Math.PI / 2; g.beginPath(); g.moveTo(0, 0); g.lineTo(Math.cos(a) * r * 0.85, Math.sin(a) * r * 0.85); g.stroke(); }
    g.fillStyle = gr; g.beginPath(); g.arc(0, 0, r * 0.22, 0, 7); g.fill();
    g.fillStyle = '#c9ced4'; g.beginPath(); g.arc(0, 0, r * 0.08, 0, 7); g.fill();
    g.restore();
  }

  // ---------- characters in world space ----------
  // a = {kind, wx, wy, yOff (px, upward), armLr/armRr: [dx,dy] in units of h relative to feet, ...drawPerson pose}
  function actor(g, a) {
    const [x, y0] = P(a.wx, a.wy, 0);
    const h = (a.kind === 'pip' ? 1.2 : 1.75) * ppm(a.wy) * (a.hScale || 1);
    const y = y0 - (a.yOff || 0);
    const p = Object.assign({}, a, { x: x + (a.dx || 0), y, h });
    for (const [k, s] of [['armLr', 'armL'], ['armRr', 'armR']]) if (a[k]) p[s] = { target: [p.x + a[k][0] * h, y + a[k][1] * h], bend: a[k][2] };
    if (a.snowShadow) p.shadowColor = 'rgba(70,95,140,0.25)';
    const hands = Chars.drawPerson(g, p);
    hands.x = p.x; hands.y = y; hands.h = h; hands.ppm = ppm(a.wy);
    return hands;
  }
  const walk = (ph, amt = 1) => ({ legL: Math.sin(ph) * 0.38 * amt, legR: -Math.sin(ph) * 0.38 * amt });

  // ---------- camera ----------
  function cam(g, c) {
    if (window.CAM_OVERRIDE) c = Object.assign({}, c, window.CAM_OVERRIDE);
    const s = c.s; const cx = clamp(c.cx, 540 / s, W - 540 / s), cy = clamp(c.cy, 960 / s, H - 960 / s);
    g.setTransform(s, 0, 0, s, 540 - cx * s + (c.sx || 0), 960 - cy * s + (c.sy || 0));
  }
  const lerpCam = (a, b, k) => ({ cx: lerp(a.cx, b.cx, k), cy: lerp(a.cy, b.cy, k), s: lerp(a.s, b.s, k) });
  function drift(g, t, base) {
    const a = deepVis(t); if (a <= 0.01) return;
    g.save(); g.beginPath(); g.moveTo(-60, H + 60);
    for (let x = -60; x <= W + 60; x += 20) g.lineTo(x, base + Math.sin(x * 0.011 + 1) * 14 + Math.sin(x * 0.027) * 6);
    g.lineTo(W + 60, H + 60); g.closePath(); g.clip(); g.globalAlpha = a; g.drawImage(IMG.deep, 0, 0); g.restore();
  }
  function overlays(g, t, c) {
    g.setTransform(1, 0, 0, 1, 0, 0);
    snowfall(g, t, snowAmt(t), 0.15 + whiteout(t) * 0.9, 0.75 + 0.25 * Math.min(2, c.s));
    const wo = whiteout(t);
    if (wo > 0) { g.fillStyle = `rgba(226,233,243,${0.3 * wo})`; g.fillRect(0, 0, W, H); }
    const ht = (t < 10 ? 1 : 0) + (t > T.melt0 && t < T.end ? melt(t) : 0);
    if (ht > 0) { g.save(); g.globalCompositeOperation = 'soft-light'; g.fillStyle = `rgba(255,150,40,${0.35 * ht})`; g.fillRect(0, 0, W, H); g.restore(); }
    const v = g.createRadialGradient(540, 960, 600, 540, 960, 1250); v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(0,0,0,0.28)');
    g.fillStyle = v; g.fillRect(0, 0, W, H);
  }

  // positions (world metres)
  const GW_TAP = [-0.1, 5.1], GW_LAWN = [0.0, 4.3], PIP_SPOT = [1.9, 3.0], SNOWMAN = [1.2, 3.2];
  const SM_POS = P(SNOWMAN[0], SNOWMAN[1]), SM_K = ppm(SNOWMAN[1]);
  const shake = (t, t0, dur, amp) => { const k = 1 - seg(t, t0, t0 + dur); return t < t0 || k <= 0 ? [0, 0] : [Math.sin(t * 90) * amp * k, Math.cos(t * 77) * amp * k]; };

  // standard outdoor shot
  function world(g, t, c, draw, driftBase = 1258) {
    cam(g, c); plates(g, t); sky(g, t);
    draw();
    drift(g, t, driftBase);
    steam(g, t, bump(t, T.melt0, T.melt1 + 0.8));
    overlays(g, t, c);
  }

  // grandpa holding the hose
  function grandpaHose(g, t, a, nozAng, jetOpt) {
    const [fx, fy] = P(a.wx, a.wy);
    const h = 1.75 * ppm(a.wy);
    const handPos = [fx + (a.armRr ? a.armRr[0] : 0.22) * h, fy - (a.yOff || 0) + (a.armRr ? a.armRr[1] : -0.47) * h];
    hose(g, REEL, [fx, fy - (a.yOff || 0)], handPos, Math.max(3, 0.028 * ppm(a.wy)));
    const hands = actor(g, Object.assign({ kind: 'grandpa', armRr: [0.22, -0.47, -1] }, a));
    const tip = nozzle(g, hands.armR, nozAng, 0.11 * h);
    if (jetOpt) jet(g, t, tip, nozAng + (jetOpt.angOff || 0), jetOpt);
    return { hands, tip };
  }
  function pipHose(g, t, a, nozAng, jetOpt) {
    const [fx, fy] = P(a.wx, a.wy);
    const h = 1.2 * ppm(a.wy);
    const r = a.armRr || [0.25, -0.45, -1];
    const handPos = [fx + r[0] * h, fy - (a.yOff || 0) + r[1] * h];
    hose(g, REEL, [fx, fy - (a.yOff || 0)], handPos, Math.max(3, 0.028 * ppm(a.wy)));
    const hands = actor(g, Object.assign({ kind: 'pip', armRr: r }, a));
    const tip = nozzle(g, hands.armR, nozAng, 0.15 * h);
    if (jetOpt) jet(g, t, tip, nozAng + (jetOpt.angOff || 0), jetOpt);
    return { hands, tip };
  }
  const skyJet = (t, tOn, extra = {}) => Object.assign({ tOn, spd: 1300, grav: 380, life: 1.1, size: 7, n: 80, seed: 5, spread: 0.12 }, extra);

  // ---------- shots ----------
  const shots = [];
  const shot = (a, b, fn) => shots.push({ a, b, fn });

  // 1. Heat. Wide.
  shot(0, 4.4, (g, t) => {
    const k = ease(seg(t, 0, 4.4));
    const c = { cx: lerp(540, 560, k), cy: lerp(960, 1050, k), s: lerp(1.0, 1.12, k) };
    world(g, t, c, () => {
      const wipe = Math.sin(t * 7) * 0.05;
      actor(g, { kind: 'grandpa', wx: GW_TAP[0], wy: GW_TAP[1], armLr: [-0.08 + wipe, -0.8, 1], armR: { a: 0.25, b: 0.1 }, eyes: 'droopy', mouth: Math.sin(t * 6) > 0 ? 'o' : 'O', sweat: 1, sweatT: t, tilt: 0.05, look: { x: 0.2, y: 0.3 } });
      const pip = actor(g, { kind: 'pip', wx: 1.5, wy: 0.4, armRr: [0.2, -0.52, -1], armLr: [-0.15 + Math.sin(t * 9) * 0.06, -0.78, 1], eyes: 'droopy', mouth: 'tongue', sweat: 1, sweatT: t + 0.3, look: { x: -0.4, y: 0.1 }, bounceT: t, lean: -0.04 });
      popsicle(g, pip.armR, pip.h, t);
    });
  });
  // 2. Medium: Grandpa opens the tap, picks up the nozzle.
  shot(4.4, 7.0, (g, t) => {
    const k = ease(seg(t, 4.4, 7));
    const c = { cx: 455, cy: 1160, s: lerp(2.35, 2.55, k) };
    world(g, t, c, () => {
      const reach = bump(t, 4.6, 6.0);
      const [tx, ty] = [400, 1180];
      const turn = seg(t, 4.95, 5.7);
      const [fx, fy] = P(GW_TAP[0], GW_TAP[1]), h = 1.75 * ppm(GW_TAP[1]);
      const armL = reach > 0.05 ? { target: [lerp(fx - 0.15 * h, tx + Math.cos(turn * 9) * 6, Math.min(1, reach * 1.6)), lerp(fy - 0.45 * h, ty + Math.sin(turn * 9) * 6, Math.min(1, reach * 1.6))], bend: 1 } : { a: -0.2, b: -0.1 };
      const peer = sm(t, 6.0, 6.5);
      const r = grandpaHose(g, t, { wx: GW_TAP[0], wy: GW_TAP[1], armL, eyes: peer > 0.5 ? 'squint' : 'normal', mouth: peer > 0.5 ? 'tight' : 'smile', look: { x: lerp(-0.8, 0.6, sm(t, 5.7, 6.1)), y: lerp(0.2, 0.6, peer) }, tilt: lerp(-0.08, 0.12, peer), sweat: 0.8, sweatT: t }, lerp(0.35, 0.15, peer));
      // the tap turning (little wheel on the wall)
      wheel(g, [400, 1168], 9, turn * 9);
    });
  });
  // 3. Insert: the nozzle coughs out snow.
  shot(7.0, 9.05, (g, t) => {
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.save(); g.filter = 'blur(14px)'; g.setTransform(3, 0, 0, 3, 540 - 470 * 3, 960 - 1180 * 3); g.drawImage(IMG.dry, 0, 0); g.restore();
    g.save(); g.globalCompositeOperation = 'soft-light'; g.fillStyle = 'rgba(255,150,40,0.35)'; g.fillRect(0, 0, W, H); g.restore();
    const [sx, sy] = shake(t, T.cough, 0.45, 14);
    const gurgle = t > 7.3 && t < T.cough ? Math.sin(t * 70) * 3 : 0;
    const z = 1 + 0.06 * seg(t, 7, 9.05);
    g.setTransform(z, 0, 0, z, 540 - 540 * z + sx, 960 - 960 * z + sy);
    insertNozzle(g, t, [380, 1010 + gurgle], -0.05, 1.0, seg(t, 7.25, 7.45) - seg(t, 8.4, 8.6));
    g.setTransform(z, 0, 0, z, 540 - 540 * z + sx, 960 - 960 * z + sy);
    burst(g, t, T.cough, [930, 975], { n: 70, ang: -0.15, spread: 1.3, v: 900, fall: 160, size: 9, life: 2.2, puff: 70 });
    g.setTransform(1, 0, 0, 1, 0, 0);
    const v = g.createRadialGradient(540, 960, 550, 540, 960, 1250); v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(0,0,0,0.3)'); g.fillStyle = v; g.fillRect(0, 0, W, H);
  });
  function insertNozzle(g, t, hand, ang, s, squeeze) {
    // hose
    g.save(); g.lineCap = 'round';
    for (const [lw, col] of [[66 * s, '#13401f'], [58 * s, '#2f9e4f'], [10 * s, 'rgba(255,255,255,0.25)']]) {
      g.strokeStyle = col; g.lineWidth = lw; g.beginPath(); g.moveTo(hand[0] + 10, hand[1] + 230 * s);
      g.bezierCurveTo(hand[0] + 20, hand[1] + 520 * s, hand[0] - 250 * s, hand[1] + 520 * s, hand[0] - 420 * s, hand[1] + 900 * s); g.stroke();
    }
    g.restore();
    g.save(); g.translate(hand[0], hand[1]); g.rotate(ang); g.scale(s, s);
    // barrel
    const gb = g.createLinearGradient(0, -120, 0, 30); gb.addColorStop(0, '#ffe98f'); gb.addColorStop(0.5, '#ffc928'); gb.addColorStop(1, '#c98a00');
    g.fillStyle = gb; Chars.roundRect(g, -60, -120, 470, 125, 40); g.fill();
    // grip
    g.beginPath(); g.moveTo(-50, -30); g.lineTo(60, -30); g.lineTo(40, 240); g.lineTo(-40, 240); g.closePath(); g.fill();
    // trigger
    g.save(); g.translate(80, 10); g.rotate(-0.35 * clamp(squeeze));
    const gt = g.createLinearGradient(0, 0, 50, 0); gt.addColorStop(0, '#5a6270'); gt.addColorStop(1, '#2a2f38');
    g.fillStyle = gt; Chars.roundRect(g, 0, 0, 34, 200, 16); g.fill(); g.restore();
    // metal tip
    const gm = g.createLinearGradient(0, -110, 0, 0); gm.addColorStop(0, '#fbfcfd'); gm.addColorStop(0.5, '#c3c9d0'); gm.addColorStop(1, '#6f7780');
    g.fillStyle = gm; Chars.roundRect(g, 400, -105, 130, 95, 16); g.fill();
    g.fillStyle = 'rgba(0,0,0,0.25)'; for (const x of [430, 465, 500]) g.fillRect(x, -105, 6, 95);
    // tiny dial on top
    g.fillStyle = '#3b4252'; g.beginPath(); g.ellipse(190, -122, 62, 20, 0, 0, 7); g.fill();
    g.fillStyle = '#dfe5ec'; g.beginPath(); g.ellipse(190, -128, 54, 15, 0, 0, 7); g.fill();
    g.strokeStyle = '#4aa8ff'; g.lineWidth = 4; for (let k = 0; k < 3; k++) { const a = k * Math.PI / 3; g.beginPath(); g.moveTo(190 - Math.cos(a) * 12, -128 - Math.sin(a) * 5); g.lineTo(190 + Math.cos(a) * 12, -128 + Math.sin(a) * 5); g.stroke(); }
    // flat hand + arm (character style)
    g.restore();
    g.strokeStyle = INK; g.lineWidth = 16; g.lineCap = 'round';
    g.beginPath(); g.moveTo(hand[0] - 520, hand[1] + 420); g.lineTo(hand[0] - 170, hand[1] + 210); g.lineTo(hand[0] - 5, hand[1] + 70); g.stroke();
    g.fillStyle = INK; g.beginPath(); g.arc(hand[0], hand[1] + 70 * s, 58 * s, 0, 7); g.fill();
  }
  // 4. Reaction.
  shot(9.05, 10.1, (g, t) => {
    const c = { cx: 470, cy: 1140, s: lerp(2.5, 2.7, seg(t, 9.05, 10.1)) };
    world(g, t, c, () => {
      grandpaHose(g, t, { wx: GW_TAP[0], wy: GW_TAP[1], eyes: 'wide', mouth: 'O', browRaise: 1.2, mustacheUp: 1, look: { x: 0.5, y: 0.2 }, tilt: -0.05, armL: { a: -0.6, b: -1.2 } }, 0.15);
      const [fx, fy] = P(GW_TAP[0], GW_TAP[1]); const h = 1.75 * ppm(GW_TAP[1]);
      burst(g, t, T.cough + 0.2, [fx + 0.35 * h, fy - 0.55 * h], { n: 40, ang: -0.6, spread: 2.4, v: 160, fall: 30, size: 2.6, life: 4 });
    });
  });
  // 5. One squeeze: the lawn turns white.
  const camWide2 = { cx: 600, cy: 1160, s: 1.12 };
  shot(10.1, 13.2, (g, t) => {
    const c = Object.assign({}, camWide2, { s: lerp(1.12, 1.18, seg(t, 10.1, 13.2)) });
    world(g, t, c, () => {
      const joy = sm(t, 11.2, 11.8);
      grandpaHose(g, t, { wx: GW_LAWN[0], wy: GW_LAWN[1], eyes: joy > 0.5 ? 'happy' : 'wide', mouth: joy > 0.5 ? 'grin' : 'O', mustacheUp: 1, browRaise: 0.6, look: { x: 0.6, y: 0.4 }, armL: { a: -0.3, b: -0.2 }, snowShadow: t > 12 }, -0.1,
        { tOn: T.squeeze, tOff: 13.0, spd: 345, grav: 1160, life: 0.78, size: 6, n: 60, seed: 1 });
    });
  });
  // 6. Pip from next door runs in.
  shot(13.2, 15.74, (g, t) => {
    const c = Object.assign({}, camWide2, { s: 1.18 });
    world(g, t, c, () => {
      const run = ease(seg(t, 13.2, 14.9));
      const wx = lerp(3.6, PIP_SPOT[0], run), moving = run < 1;
      grandpaHose(g, t, { wx: GW_LAWN[0], wy: GW_LAWN[1], eyes: 'happy', mouth: 'smile', look: { x: 0.8, y: 0 }, armL: { a: -0.3, b: -0.2 }, snowShadow: true }, 0.2,
        { tOn: T.squeeze, tOff: 13.0, spd: 345, grav: 1160, life: 0.78, size: 6, n: 60, seed: 1 });
      const ph = t * 15;
      actor(g, Object.assign({ kind: 'pip', wx, wy: PIP_SPOT[1], snowShadow: true, bounceT: t, lean: moving ? -0.18 : 0, bounce: moving ? Math.abs(Math.sin(ph)) * 10 : bump(t, 15.0, 15.4) * 25,
        armL: moving ? { a: -0.4 + Math.sin(ph) * 0.6, b: -0.9 } : { a: -2.4, b: -2.7 }, armR: moving ? { a: 0.4 - Math.sin(ph) * 0.6, b: 0.9 } : { a: 2.4, b: 2.7 },
        eyes: moving ? 'wide' : 'happy', mouth: moving ? 'O' : 'grin', look: { x: -0.7, y: 0 } }, moving ? walk(ph) : {}));
    });
  });
  // 7. Snowman.
  shot(15.74, 20.37, (g, t) => {
    const c = { cx: 680, cy: 1235, s: lerp(1.7, 1.82, seg(t, 15.74, 20.37)) };
    world(g, t, c, () => {
      const spraying = t < 17.4;
      grandpaHose(g, t, { wx: GW_LAWN[0], wy: GW_LAWN[1], eyes: 'happy', mouth: t > 17.8 ? 'grin' : 'smile', look: { x: 0.7, y: 0.3 }, armL: t > 17.8 ? { a: -2.3 - Math.sin(t * 8) * 0.2, b: -2.6 } : { a: -0.3, b: -0.2 }, snowShadow: true, mustacheUp: t > 17.8 ? 1 : 0 }, spraying ? 0.05 : 0.5,
        spraying ? { tOn: 15.85, tOff: 17.35, spd: 300, grav: 520, life: 0.6, size: 5, n: 40, seed: 2 } : null);
      snowman(g, t, SM_POS, SM_K);
      const cheer = t > 17.8;
      actor(g, { kind: 'pip', wx: PIP_SPOT[0], wy: PIP_SPOT[1], snowShadow: true, bounceT: t, bounce: cheer ? Math.abs(Math.sin(t * 9)) * 30 : 0,
        armL: cheer ? { a: -2.5, b: -2.8 } : { a: -0.9, b: -1.6 }, armR: cheer ? { a: 2.5, b: 2.8 } : { a: -0.5, b: -1.3 },
        eyes: cheer ? 'happy' : 'wide', mouth: cheer ? 'grin' : 'o', look: { x: -0.8, y: 0.2 } });
    });
  });
  // 8. Pip points the hose at the sky.
  shot(20.37, 23.25, (g, t) => {
    const c = { cx: 805, cy: 1205, s: lerp(2.0, 2.1, seg(t, 20.37, 23.25)) };
    world(g, t, c, () => {
      snowman(g, t, SM_POS, SM_K);
      const up = ease(seg(t, 21.4, 22.1));
      pipHose(g, t, { wx: PIP_SPOT[0], wy: PIP_SPOT[1], snowShadow: true, bounceT: t, armRr: [lerp(0.25, 0.2, up), lerp(-0.42, -0.9, up), -1], armL: { a: -0.4, b: -0.8 },
        eyes: up > 0.5 ? 'wide' : 'squint', mouth: up > 0.5 ? 'grin' : 'smirk', browAngle: up > 0.5 ? 0 : 1, look: { x: lerp(0.6, 0.3, up), y: lerp(0.4, -1, up) }, tilt: lerp(0.1, -0.12, up) },
        lerp(0.1, -1.42, up), skyJet(t, T.skyJet));
    });
  });
  // 9. Tilt up: the sky takes the hint.
  shot(23.25, 24.82, (g, t) => {
    const k = ease(seg(t, 23.25, 24.6));
    const c = lerpCam({ cx: 805, cy: 1205, s: 2.1 }, { cx: 600, cy: 760, s: 1.25 }, k);
    world(g, t, c, () => {
      snowman(g, t, SM_POS, SM_K);
      pipHose(g, t, { wx: PIP_SPOT[0], wy: PIP_SPOT[1], snowShadow: true, bounceT: t, armRr: [0.2, -0.9, -1], armL: { a: -0.4, b: -0.8 }, eyes: 'wide', mouth: 'O', look: { x: 0.2, y: -1 }, tilt: -0.12 }, -1.42, skyJet(t, T.skyJet));
    });
  });
  // 10. Snow falls on the whole street.
  shot(24.82, 30.37, (g, t) => {
    const c = { cx: 560, cy: 980, s: lerp(1.0, 1.06, seg(t, 24.82, 30.37)) };
    world(g, t, c, () => {
      snowman(g, t, SM_POS, SM_K);
      actor(g, { kind: 'grandpa', wx: GW_LAWN[0], wy: GW_LAWN[1], snowShadow: true, eyes: 'happy', mouth: 'grin', look: { x: 0.2, y: -1 }, tilt: -0.1, armL: { a: -2.2, b: -2.4 }, armR: { a: 2.2, b: 2.4 } });
      pipHose(g, t, { wx: PIP_SPOT[0], wy: PIP_SPOT[1], snowShadow: true, bounceT: t, armRr: [0.2, -0.9, -1], armL: { a: -0.5, b: -0.9 }, eyes: 'happy', mouth: 'tongue', look: { x: 0, y: -1 }, tilt: -0.12 }, -1.42 + Math.sin(t * 2) * 0.05, skyJet(t, T.skyJet));
    });
  });
  // 11. Grandpa trudges to the tap.
  shot(30.37, 32.24, (g, t) => {
    const c = { cx: 520, cy: 1130, s: 1.15 };
    world(g, t, c, () => {
      const k = seg(t, 30.4, 32.2);
      snowman(g, t, SM_POS, SM_K);
      const ph = t * 9;
      actor(g, Object.assign({ kind: 'grandpa', wx: lerp(GW_LAWN[0], GW_TAP[0], k), wy: lerp(GW_LAWN[1], GW_TAP[1], k), back: true, snowShadow: true, lean: 0.06, bounce: Math.abs(Math.sin(ph)) * 4, armL: { a: -0.3 + Math.sin(ph) * 0.3, b: -0.2 }, armR: { a: 0.3 - Math.sin(ph) * 0.3, b: 0.2 } }, walk(ph, 0.8)));
      pipHose(g, t, { wx: PIP_SPOT[0], wy: PIP_SPOT[1], snowShadow: true, bounceT: t, armRr: [0.2, -0.9, -1], armL: { a: -0.5, b: -0.9 }, eyes: 'normal', mouth: 'smile', look: { x: -0.8, y: -0.3 } }, -1.42 + Math.sin(t * 3) * 0.12, skyJet(t, T.skyJet));
    });
  });
  // 12. Insert: the tap spins, and spins, and pops off.
  shot(32.24, 36.68, (g, t) => {
    g.setTransform(1, 0, 0, 1, 0, 0);
    const [sx, sy] = shake(t, T.handlePop, 0.5, 18);
    g.setTransform(1, 0, 0, 1, sx, sy);
    // siding wall
    const wg = g.createLinearGradient(0, 0, 0, H); wg.addColorStop(0, '#f2dc9e'); wg.addColorStop(1, '#dcc07c');
    g.fillStyle = wg; g.fillRect(-40, -40, W + 80, H + 80);
    for (let y = 40; y < H; y += 92) { g.fillStyle = '#c4a45e'; g.fillRect(-40, y, W + 80, 5); g.fillStyle = '#fbebbf'; g.fillRect(-40, y + 5, W + 80, 3); }
    // snow ground
    g.fillStyle = '#eef3fa'; g.beginPath(); g.moveTo(-40, H + 40); for (let x = -40; x <= W + 40; x += 30) g.lineTo(x, 1640 + Math.sin(x * 0.012) * 26); g.lineTo(W + 40, H + 40); g.closePath(); g.fill();
    // valve body
    const C = [520, 820];
    const brass = (y0, y1) => { const gr = g.createLinearGradient(C[0] - 110, 0, C[0] + 110, 0); gr.addColorStop(0, '#8a5a14'); gr.addColorStop(0.35, '#f2c25a'); gr.addColorStop(0.6, '#d29a2c'); gr.addColorStop(1, '#6e4510'); return gr; };
    g.fillStyle = brass(); g.beginPath(); g.ellipse(C[0], C[1] + 30, 130, 130, 0, 0, 7); g.fill();
    g.fillStyle = 'rgba(0,0,0,0.18)'; g.beginPath(); g.ellipse(C[0] + 8, C[1] + 40, 120, 120, 0, 0, 7); g.fill();
    g.fillStyle = brass(); Chars.roundRect(g, C[0] - 85, C[1] - 60, 170, 210, 40); g.fill();
    g.fillStyle = brass(); Chars.roundRect(g, C[0] - 55, C[1] + 120, 110, 220, 24); g.fill();
    // green coupling + hose
    g.fillStyle = '#25803f'; Chars.roundRect(g, C[0] - 70, C[1] + 320, 140, 80, 18); g.fill();
    g.lineCap = 'round';
    for (const [lw, col] of [[96, '#13401f'], [86, '#2f9e4f']]) { g.strokeStyle = col; g.lineWidth = lw; g.beginPath(); g.moveTo(C[0], C[1] + 380); g.bezierCurveTo(C[0], C[1] + 700, C[0] + 260, C[1] + 700, C[0] + 420, C[1] + 1200); g.stroke(); }
    // snow cap on the valve
    g.fillStyle = '#ffffff'; g.beginPath(); g.ellipse(C[0] - 30, C[1] - 62, 70, 18, 0, 0, 7); g.fill();
    // stem
    const mg = g.createLinearGradient(C[0] - 20, 0, C[0] + 20, 0); mg.addColorStop(0, '#6f7780'); mg.addColorStop(0.5, '#eef1f4'); mg.addColorStop(1, '#6f7780');
    g.fillStyle = mg; g.fillRect(C[0] - 20, C[1] - 200, 40, 150);
    // spin
    const sp = (a, b, turns) => (t < a ? 0 : t > b ? turns : turns * ease(seg(t, a, b)));
    const ang = (sp(32.3, 33.0, 1.3) + sp(33.3, 34.05, 1.8) + sp(34.4, 35.25, 2.6) + sp(35.25, T.handlePop, 1.6)) * Math.PI * 2;
    const omega = t < T.handlePop ? Math.abs(Math.sin(Math.PI * seg(t, 32.3, 33.0))) + Math.abs(Math.sin(Math.PI * seg(t, 33.3, 34.05))) + Math.abs(Math.sin(Math.PI * seg(t, 34.4, 35.25))) + (t > 35.25 ? 1 : 0) : 0;
    const HC = [C[0], C[1] - 205], HR = 190;
    let hand;
    if (t < T.handlePop) {
      for (let gh = 2; gh >= 1; gh--) if (omega > 0.4) { g.globalAlpha = 0.18 * omega; wheel(g, HC, HR, ang - gh * 0.22 * omega); g.globalAlpha = 1; }
      wheel(g, HC, HR, ang);
      const ha = ang + 2.3;
      hand = [HC[0] + Math.cos(ha) * HR * 0.88, HC[1] + Math.sin(ha) * HR * 0.88];
      if (omega > 0.4) { g.strokeStyle = 'rgba(40,30,20,0.5)'; g.lineWidth = 6; for (let k = 0; k < 3; k++) { g.beginPath(); g.arc(HC[0], HC[1], HR + 30 + k * 18, ang + 3.6 + k * 0.3, ang + 4.4 + k * 0.3); g.stroke(); } }
    } else {
      const d = t - T.handlePop;
      wheel(g, [HC[0] + 380 * d, HC[1] - 1700 * d + 1500 * d * d], HR, ang + d * 30, 1 + d * 1.1);
      hand = [HC[0] - 150, HC[1] + 90];
      // the stem now sprays snow straight up
      jet(g, t, [C[0], C[1] - 200], -Math.PI / 2, { tOn: T.handlePop + 0.05, spd: 1500, grav: 1200, life: 1.0, size: 16, n: 70, seed: 9, spread: 0.35 });
      if (d < 0.45) { g.strokeStyle = INK; g.lineWidth = 7; for (const s of [-1, 1]) { g.beginPath(); g.moveTo(C[0] + s * 50, C[1] - 230); g.lineTo(C[0] + s * 120, C[1] - 290); g.stroke(); } }
    }
    // grandpa's flat arm + hand
    g.strokeStyle = INK; g.lineWidth = 18; g.lineCap = 'round';
    const sh = [-120, 1500], el = [lerp(sh[0], hand[0], 0.55) - 90, lerp(sh[1], hand[1], 0.55) + 60];
    g.beginPath(); g.moveTo(sh[0], sh[1]); g.lineTo(el[0], el[1]); g.lineTo(hand[0], hand[1]); g.stroke();
    g.fillStyle = INK; g.beginPath(); g.arc(hand[0], hand[1], 56, 0, 7); g.fill();
    g.setTransform(1, 0, 0, 1, 0, 0);
    snowfall(g, t, snowAmt(t), 0.3, 1.5);
    const v = g.createRadialGradient(540, 960, 600, 540, 960, 1250); v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(0,0,0,0.3)'); g.fillStyle = v; g.fillRect(0, 0, W, H);
  });
  // 13. Blizzard. Grandpa holds the handle, the hose goes wild.
  shot(36.68, 40.28, (g, t) => {
    const c = { cx: 560, cy: 1060, s: 1.05 };
    const dv = deepVis(t);
    world(g, t, c, () => {
      const gh = actor(g, { kind: 'grandpa', wx: GW_TAP[0], wy: GW_TAP[1], snowShadow: true, armLr: [-0.25, -0.95, 1], armR: { a: 0.5, b: 0.9 }, eyes: 'wide', mouth: 'O', browRaise: 1.2, mustacheUp: 1, look: { x: 0.6, y: 0.2 } });
      wheel(g, gh.armL, 0.09 * gh.h, t * 2);
      const wild = Math.sin(t * 4.6) * 0.55 + Math.sin(t * 7.3) * 0.2;
      pipHose(g, t, { wx: PIP_SPOT[0], wy: PIP_SPOT[1], yOff: dv * 70, dx: Math.sin(t * 4.6 - 0.6) * 30, snowShadow: true, bounceT: t, lean: wild * 0.35, armRr: [0.25 + wild * 0.2, -0.85, -1], armL: { target: null, a: -0.2 + wild, b: -0.8 }, eyes: 'wide', mouth: 'worried', browAngle: -1, look: { x: wild, y: -0.6 } }, -1.45 + wild, skyJet(t, 0, { spd: 1250 }));
    }, lerp(1600, 1262, dv));
  });
  // 14. The mailbox vanished. The car vanished.
  shot(40.28, 43.16, (g, t) => {
    const k = ease(seg(t, 40.3, 43.0));
    const c = { cx: lerp(440, 640, k), cy: 1130, s: 1.2 };
    world(g, t, c, () => {
      const w = seg(t, 40.3, 43.1), ph = t * 6;
      actor(g, Object.assign({ kind: 'grandpa', wx: lerp(GW_TAP[0], 1.0, w), wy: lerp(GW_TAP[1], 3.5, w), snowShadow: true, bounce: Math.abs(Math.sin(ph)) * 5, lean: Math.sin(ph) * 0.06, armL: { a: -1.4, b: -1.9 }, armR: { a: 1.4, b: 1.9 }, eyes: 'squint', mouth: 'worried', look: { x: 0.5, y: 0 } }, walk(ph)));
      pipHose(g, t, { wx: PIP_SPOT[0], wy: PIP_SPOT[1], yOff: 70, snowShadow: true, bounceT: t, armRr: [0.2, -0.9, -1], armL: { a: -0.5, b: -0.9 }, eyes: 'wide', mouth: 'O', look: { x: lerp(-1, 1, k), y: 0 } }, -1.42 + Math.sin(t * 4) * 0.2, skyJet(t, 0, { spd: 1250 }));
    });
  });
  // two-shot used for 15 + 17
  function twoShot(g, t, c, mode) {
    world(g, t, c, () => {
      const shiver = Math.sin(t * 60) * 2;
      const gp = { kind: 'grandpa', wx: 1.0, wy: 3.5, dx: shiver, snowShadow: true, armL: { a: -0.9, b: -1.7 }, armR: { a: 0.9, b: 1.7 }, eyes: 'squint', mouth: 'worried', look: { x: 0.7, y: 0 } };
      const notice = sm(t, 44.0, 44.3);
      const pp = { wx: PIP_SPOT[0], wy: PIP_SPOT[1], yOff: 70, snowShadow: true, bounceT: t, armRr: [0.22, -0.88, -1], armL: { a: -0.5, b: -0.9 },
        eyes: notice > 0.5 ? 'wide' : 'normal', mouth: notice > 0.5 ? 'o' : 'worried', look: { x: 0.3, y: notice > 0.5 ? -0.8 : 0 }, browRaise: notice };
      if (mode === 'glance') {
        const nod = Math.max(0, Math.sin((t - 48.2) * 9)) * (t > 48.2 && t < 48.9 ? 1 : 0);
        Object.assign(gp, { look: { x: 0.9, y: 0.1 }, eyes: 'normal', mouth: 'tight', tilt: nod * 0.12, browRaise: 0.5 });
        Object.assign(pp, { look: { x: -0.9, y: 0 }, eyes: 'squint', mouth: 'smirk', browAngle: 1, browRaise: 0 });
      }
      actor(g, gp);
      pipHose(g, t, pp, -1.42 + Math.sin(t * 4) * 0.12, skyJet(t, 0, { spd: 1250 }));
    });
  }
  shot(43.16, 44.6, (g, t) => twoShot(g, t, { cx: 760, cy: 1150, s: lerp(1.9, 2.05, seg(t, 43.16, 44.6)) }, 'notice'));
  // 16 + 18. Insert: the dial.
  function dialInsert(g, t, part) {
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.save(); g.filter = 'blur(18px)'; g.setTransform(2.4, 0, 0, 2.4, 540 - 760 * 2.4, 960 - 1100 * 2.4); g.drawImage(IMG.deep, 0, 0); g.restore();
    g.fillStyle = `rgba(226,233,243,${0.35 * (1 - sm(t, T.click + 0.2, T.click + 0.8))})`; g.fillRect(0, 0, W, H);
    const z = part === 1 ? lerp(1, 1.06, seg(t, 44.6, 47.6)) : lerp(1.06, 1.14, ease(seg(t, 49.0, T.click)));
    const [sx, sy] = shake(t, T.click, 0.3, 10);
    g.setTransform(z, 0, 0, z, 540 - 540 * z + sx, 960 - 960 * z + sy);
    // barrel (nozzle seen from above)
    const gb = g.createLinearGradient(0, 960, 0, 1240); gb.addColorStop(0, '#ffe98f'); gb.addColorStop(0.5, '#ffc928'); gb.addColorStop(1, '#c98a00');
    g.fillStyle = gb; Chars.roundRect(g, 60, 960, 880, 260, 90); g.fill();
    g.beginPath(); g.moveTo(170, 1150); g.lineTo(380, 1150); g.lineTo(340, 2000); g.lineTo(150, 2000); g.closePath(); g.fill();
    const gm = g.createLinearGradient(0, 980, 0, 1200); gm.addColorStop(0, '#fbfcfd'); gm.addColorStop(0.5, '#c3c9d0'); gm.addColorStop(1, '#6f7780');
    g.fillStyle = gm; Chars.roundRect(g, 900, 990, 240, 200, 26); g.fill();
    jet(g, t, [1100, 1090], -0.25, { tOn: 0, tOff: T.click + 0.12, spd: 1500, grav: 300, life: 0.5, size: 16, n: 50, seed: 4, spread: 0.3 });
    // dial
    const D = [520, 900], R = 230;
    const rot = t < T.click ? 0 : -(2 * Math.PI / 3) * back(seg(t, T.click, T.click + 0.22));
    g.fillStyle = 'rgba(0,0,0,0.25)'; g.beginPath(); g.arc(D[0] + 14, D[1] + 22, R + 14, 0, 7); g.fill();
    g.fillStyle = '#2f3540'; g.beginPath(); g.arc(D[0], D[1], R + 14, 0, 7); g.fill();
    g.save(); g.translate(D[0], D[1]); g.rotate(rot);
    g.strokeStyle = '#59616e'; g.lineWidth = 6;
    for (let k = 0; k < 48; k++) { const a = k / 48 * Math.PI * 2; g.beginPath(); g.moveTo(Math.cos(a) * (R - 2), Math.sin(a) * (R - 2)); g.lineTo(Math.cos(a) * (R + 12), Math.sin(a) * (R + 12)); g.stroke(); }
    const fg = g.createRadialGradient(-R * 0.3, -R * 0.35, 10, 0, 0, R); fg.addColorStop(0, '#ffffff'); fg.addColorStop(1, '#c4ccd7');
    g.fillStyle = fg; g.beginPath(); g.arc(0, 0, R - 8, 0, 7); g.fill();
    const icon = (k, fn) => { const a = -Math.PI / 2 + k * 2 * Math.PI / 3; g.save(); g.translate(Math.cos(a) * R * 0.55, Math.sin(a) * R * 0.55); g.rotate(-rot); fn(); g.restore(); };
    icon(0, () => { g.strokeStyle = '#3d9bff'; g.lineWidth = 10; g.lineCap = 'round'; for (let k = 0; k < 3; k++) { const a = k * Math.PI / 3; g.beginPath(); g.moveTo(-Math.cos(a) * 46, -Math.sin(a) * 46); g.lineTo(Math.cos(a) * 46, Math.sin(a) * 46); g.stroke(); } });
    icon(1, () => {
      const glow = part === 1 ? bump(t, 46.1, 47.6) : 0;
      if (glow > 0) { const gg = g.createRadialGradient(0, 0, 10, 0, 0, 110); gg.addColorStop(0, `rgba(255,220,80,${0.8 * glow})`); gg.addColorStop(1, 'rgba(255,220,80,0)'); g.fillStyle = gg; g.beginPath(); g.arc(0, 0, 110, 0, 7); g.fill(); }
      g.strokeStyle = '#ffb000'; g.lineWidth = 9; g.lineCap = 'round';
      for (let k = 0; k < 8; k++) { const a = k * Math.PI / 4 + t * 0.5; g.beginPath(); g.moveTo(Math.cos(a) * 38, Math.sin(a) * 38); g.lineTo(Math.cos(a) * 54, Math.sin(a) * 54); g.stroke(); }
      const sg3 = g.createRadialGradient(-8, -8, 4, 0, 0, 30); sg3.addColorStop(0, '#fff6a8'); sg3.addColorStop(1, '#ffb800'); g.fillStyle = sg3; g.beginPath(); g.arc(0, 0, 28, 0, 7); g.fill();
    });
    icon(2, () => { g.fillStyle = '#2f7de0'; g.beginPath(); g.moveTo(0, -46); g.bezierCurveTo(20, -14, 34, 6, 34, 18); g.arc(0, 18, 34, 0, Math.PI); g.bezierCurveTo(-34, 6, -20, -14, 0, -46); g.fill(); });
    g.fillStyle = '#9aa4b2'; g.beginPath(); g.arc(0, 0, 26, 0, 7); g.fill();
    g.restore();
    // pointer
    g.fillStyle = '#e8443a'; g.beginPath(); g.moveTo(D[0] - 30, D[1] - R - 70); g.lineTo(D[0] + 30, D[1] - R - 70); g.lineTo(D[0], D[1] - R - 16); g.closePath(); g.fill();
    if (t > T.click && t < T.click + 0.6) {
      const k = seg(t, T.click, T.click + 0.6);
      g.strokeStyle = `rgba(255,255,255,${1 - k})`; g.lineWidth = 12; g.beginPath(); g.arc(D[0], D[1], R + 30 + k * 160, 0, 7); g.stroke();
      g.strokeStyle = INK; g.lineWidth = 9; g.lineCap = 'round';
      for (const a of [-2.2, -1.57, -0.94]) { g.beginPath(); g.moveTo(D[0] + Math.cos(a) * (R + 90), D[1] + Math.sin(a) * (R + 90)); g.lineTo(D[0] + Math.cos(a) * (R + 150 + k * 30), D[1] + Math.sin(a) * (R + 150 + k * 30)); g.stroke(); }
    }
    // pip's hand
    const sunPos = (r) => { const a = -Math.PI / 2 + 2 * Math.PI / 3 + r; return [D[0] + Math.cos(a) * R * 0.55, D[1] + Math.sin(a) * R * 0.55]; };
    let hand;
    if (part === 1) {
      const inK = ease(seg(t, 45.3, 46.1));
      const sp = sunPos(0);
      hand = [lerp(1250, sp[0] + 70, inK), lerp(1700, sp[1] + 80, inK) + (t > 46.2 && t < 47.3 ? Math.abs(Math.sin((t - 46.2) * 10)) * -18 : 0)];
    } else {
      const sp = sunPos(rot);
      const onK = ease(seg(t, 49.0, 49.6));
      hand = [lerp(1250, sp[0] + 110, onK), lerp(1500, sp[1] + 40, onK)];
    }
    g.strokeStyle = INK; g.lineWidth = 18; g.lineCap = 'round';
    g.beginPath(); g.moveTo(1250, 1900); g.lineTo(lerp(1250, hand[0], 0.5) + 60, lerp(1900, hand[1], 0.5) + 30); g.lineTo(hand[0], hand[1]); g.stroke();
    g.fillStyle = INK; g.beginPath(); g.arc(hand[0], hand[1], 52, 0, 7); g.fill();
    g.setTransform(1, 0, 0, 1, 0, 0);
    snowfall(g, t, snowAmt(t), 1.0, 1.6);
    const v = g.createRadialGradient(540, 960, 600, 540, 960, 1250); v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(0,0,0,0.3)'); g.fillStyle = v; g.fillRect(0, 0, W, H);
  }
  shot(44.6, 47.6, (g, t) => dialInsert(g, t, 1));
  shot(47.6, 49.0, (g, t) => twoShot(g, t, { cx: 760, cy: 1150, s: 2.05 }, 'glance'));
  shot(49.0, 50.94, (g, t) => dialInsert(g, t, 2));
  // 19. The snow stopped, and the heat came roaring back.
  shot(50.94, 54.16, (g, t) => {
    const c = { cx: 600, cy: 1080, s: lerp(1.08, 1.0, ease(seg(t, 50.94, 54.16))) };
    world(g, t, c, () => {
      const m = melt(t), hot = sm(t, 52.6, 53.6);
      snowman(g, t, SM_POS, SM_K);
      actor(g, { kind: 'grandpa', wx: 1.0, wy: 3.5, snowShadow: m < 0.5, armL: hot > 0.5 ? { target: null, a: -1.2 + Math.sin(t * 14) * 0.3, b: -2.6 } : { a: -0.4, b: -0.3 }, armR: { a: 0.4, b: 0.3 },
        eyes: hot > 0.5 ? 'droopy' : 'wide', mouth: hot > 0.5 ? 'o' : 'O', sweat: hot, sweatT: t, look: { x: 0, y: -0.6 }, mustacheUp: 1 - hot });
      pipHose(g, t, { wx: PIP_SPOT[0], wy: PIP_SPOT[1], yOff: 70 * (1 - m), snowShadow: m < 0.5, bounceT: t, armRr: [0.25, -0.45, -1], armL: { a: -0.5, b: -0.9 },
        eyes: hot > 0.5 ? 'droopy' : 'wide', mouth: hot > 0.5 ? 'tongue' : 'o', sweat: hot, sweatT: t + 0.4, look: { x: -0.3, y: -0.6 } }, 0.3);
    });
  });
  // 20. Pip had one more idea.
  shot(54.16, T.end, (g, t) => {
    const c = { cx: 840, cy: 1215, s: lerp(2.2, 2.4, seg(t, 54.16, T.end)) };
    world(g, t, c, () => {
      const sly = sm(t, 54.5, 54.9);
      const r = pipHose(g, t, { wx: PIP_SPOT[0], wy: PIP_SPOT[1], bounceT: t, armRr: [0.25, -0.5, -1], armL: { target: null, a: -0.6, b: -1.3 },
        eyes: sly > 0.5 ? 'squint' : 'droopy', mouth: sly > 0.5 ? 'smirk' : 'tongue', browAngle: sly, sweat: 1 - sly * 0.5, sweatT: t, look: { x: 0.6, y: 0.5 }, tilt: 0.08 * sly }, 0.25);
      if (t > 55.3) {
        const k = seg(t, 55.3, 55.7), hp = r.hands.armR, h = r.hands.h;
        const sx = hp[0] + 0.07 * h, sy = hp[1] - 0.06 * h;
        g.strokeStyle = `rgba(255,230,90,${1 - k})`; g.lineWidth = 3;
        for (let q = 0; q < 6; q++) { const a = q * Math.PI / 3; g.beginPath(); g.moveTo(sx + Math.cos(a) * (6 + k * 10), sy + Math.sin(a) * (6 + k * 10)); g.lineTo(sx + Math.cos(a) * (12 + k * 22), sy + Math.sin(a) * (12 + k * 22)); g.stroke(); }
      }
    });
  });
  // 21. A tiny cloud, just for two.
  shot(T.end, 60.01, (g, t) => {
    const c = { cx: 570, cy: 1070, s: lerp(1.3, 1.45, ease(seg(t, T.end, 60))) };
    world(g, t, c, () => {
      const cool = sm(t, 57.0, 57.6);
      const GL = [450, 1393], PR = [690, 1390];
      const gh = 1.75 * 214, ph = 1.2 * 211;
      Chars.drawPerson(g, { kind: 'grandpa', x: GL[0], y: GL[1], h: gh, sit: GL[1] - 1300, armL: { a: -0.7, b: 0.1 }, armR: { a: 0.7, b: -0.1 },
        eyes: cool > 0.5 ? 'happy' : 'droopy', mouth: cool > 0.5 ? 'smile' : 'o', sweat: 1 - cool, sweatT: t, look: { x: 0.2, y: -0.4 * (1 - cool) }, tilt: 0.06, noShadow: true });
      const pp = Chars.drawPerson(g, { kind: 'pip', x: PR[0], y: PR[1], h: ph, sit: PR[1] - 1296, bounceT: t, armR: { target: [PR[0] + 0.32 * ph, PR[1] - 0.86 * ph], bend: -1 }, armL: { a: -0.4, b: 0.2 },
        eyes: cool > 0.5 ? 'happy' : 'squint', mouth: cool > 0.5 ? 'grin' : 'smirk', sweat: 1 - cool, sweatT: t + 0.2, look: { x: 0.2, y: -0.8 }, tilt: -0.04, noShadow: true });
      const tip = nozzle(g, pp.armR, -1.35, 0.15 * ph);
      jet(g, t, tip, -1.35, { tOn: T.end + 0.05, tOff: T.tiny, spd: 700, grav: 300, life: 0.7, size: 5, n: 30, seed: 7 });
      // the tiny cloud
      const ca = sm(t, T.tiny - 0.1, T.tiny + 0.9);
      const CC = [570 + Math.sin(t * 1.2) * 6, 905];
      if (ca > 0) puffCloud(g, CC[0], CC[1], 270, ca, '#ffffff', '#b4c0d2', 4);
      if (ca > 0.6) {
        for (let i = 0; i < 45; i++) {
          const h1 = hash(i * 2.1 + 3), h2 = hash(i * 4.7 + 1);
          const y = 960 + ((h2 * 330 + (t - T.tiny) * (70 + h1 * 60)) % 330);
          const x = 405 + h1 * 330 + Math.sin(t * 2 + i) * 8;
          flake(g, x, y, 2.5 + h2 * 3, clamp((ca - 0.6) * 3) * 0.95);
        }
      }
    });
  });

  window.DURATION = 60;
  window.renderFrame = function (g, t, camOverride) {
    if (!IMG.dry) { g.fillStyle = '#000'; g.fillRect(0, 0, W, H); return; }
    const s = shots.find((s) => t >= s.a && t < s.b) || shots[shots.length - 1];
    g.save(); g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.globalCompositeOperation = 'source-over'; g.filter = 'none';
    g.fillStyle = '#000'; g.fillRect(0, 0, W, H);
    window.CAM_OVERRIDE = camOverride || null;
    s.fn(g, t);
    g.restore();
  };
})();
