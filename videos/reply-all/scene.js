// "Reply All": a 60 s vertical Short.
// Backgrounds are Blender plates rendered on Higgsfield 3D Jutsu (desk view, elevator view, desk foreground layer).
// Everything else (people, inserts, effects) is drawn here, frame by frame.
// All times are on the raw narration clock (out/narration_raw.mp3); render.js speeds it up 1.1x.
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
  const FONT = '"DejaVu Sans", sans-serif';
  const RR = (g, x, y, w, h, r) => Chars.roundRect(g, x, y, w, h, r);

  // ---------- plates ----------
  const IMG = {};
  window.READY = Promise.all(['plate_desk', 'plate_elev', 'fg_desk'].map((n) => new Promise((res) => {
    const im = new Image(); im.onload = () => { IMG[n] = im; res(); }; im.onerror = () => { console.error('plate failed', n); res(); };
    im.src = 'plates/' + n + '.png';
  })));

  // desk camera: X metres sideways, d metres depth from the camera
  const DK = 630;
  const deskPos = (X, d) => [540 + X * DK / d, 960 + 1.3 * DK / d, 1.87 * DK / d];
  // elevator camera
  const EK = 609;
  const elevPos = (X, d) => [540 + X * EK / d, 960 + 1.45 * EK / d, 1.87 * EK / d];

  function cam(g, c) {
    if (window.CAM_OVERRIDE) c = Object.assign({}, c, window.CAM_OVERRIDE);
    const s = c.s; const cx = clamp(c.cx, 540 / s, W - 540 / s), cy = clamp(c.cy, 960 / s, H - 960 / s);
    g.setTransform(s, 0, 0, s, 540 - cx * s + (c.sx || 0), 960 - cy * s + (c.sy || 0));
  }
  const shake = (t, t0, dur, amp) => { const k = 1 - seg(t, t0, t0 + dur); return t < t0 || k <= 0 ? [0, 0] : [Math.sin(t * 90) * amp * k, Math.cos(t * 77) * amp * k]; };
  function vignette(g) {
    g.setTransform(1, 0, 0, 1, 0, 0);
    const v = g.createRadialGradient(540, 960, 650, 540, 960, 1250); v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(0,0,0,0.3)');
    g.fillStyle = v; g.fillRect(0, 0, W, H);
  }

  // ---------- timing (raw seconds) ----------
  const T = {
    intro: 4.08, sip: 9.04, cal: 11.76, block: 13.76, dead: 15.9, mail: 18.1, typed: 20.56, btn: 22.45, slip: 23.3, click: 24.0,
    desk: 25.1, gary: 25.28, sand: 29.76, mkt: 30.72, legal: 31.2, intern: 33.76, crowd: 36.6, many: 36.72, cube: 38.72, zero: 40.08,
    elev: 41.9, ding: 42.0, doors: 44.0, read: 45.92, loud: 47.28, silence: 48.4, stapler: 49.5, drop: 49.6, ceo: 51.3, agreed: 54.32,
    cancel: 55.4, cancelStamp: 56.72, forever: 57.68, cheer: 58.7, legend: 60.4, promo: 62.0, packed: 64.15, plate: 65.45, end: 66.72,
  };

  // ---------- cast ----------
  const STY = {
    jenna: { shirt: '#e8577a', pants: '#2b2f45', shoes: '#222', hairColor: '#3a2418', hairStyle: 'bun', collar: true },
    gary: { shirt: '#d8dfc0', pants: '#5b4636', hairColor: '#6b5a4a', hairStyle: 'bald', glasses: true, tie: '#7a4a2a', collar: true },
    mkt: { shirt: '#ff8a3d', pants: '#30343f', hairColor: '#f2c94c', hairStyle: 'spiky', glasses: true },
    legal: { shirt: '#ffffff', jacket: '#5d6470', pants: '#4a505b', hairColor: '#777a80', hairStyle: 'short', tie: '#1f2a44' },
    intern: { shirt: '#7cc6ff', pants: '#3b4a6b', hairColor: '#2a1a10', hairStyle: 'curly', badge: '#ffd23f', collar: true },
    ceo: { shirt: '#ffffff', jacket: '#15171d', pants: '#15171d', hairColor: '#d9dde3', hairStyle: 'short', tie: '#d0312d' },
  };
  const SHIRTS = ['#4a90d9', '#f2994a', '#27ae60', '#9b51e0', '#eb5757', '#f2c94c', '#56ccf2', '#6fcf97', '#bb6bd9', '#e0e0e0', '#2d9cdb', '#d35d8a', '#8d6e63'];
  const HAIRS = ['#2b1d14', '#5a3a22', '#c58b3c', '#1a1a1a', '#8a8a8a', '#d9b26f', '#a0442a'];
  const STYLES = ['short', 'bun', 'long', 'curly', 'bald', 'spiky', 'short', 'long'];
  const PANTS = ['#2b2f45', '#3b3b3b', '#4b5563', '#5b4636', '#1f3a5f'];
  const randStyle = (i) => ({
    shirt: SHIRTS[Math.floor(hash(i * 3.3) * SHIRTS.length)], pants: PANTS[Math.floor(hash(i * 5.1) * PANTS.length)],
    hairColor: HAIRS[Math.floor(hash(i * 7.7) * HAIRS.length)], hairStyle: STYLES[Math.floor(hash(i * 2.9) * STYLES.length)],
    glasses: hash(i * 9.1) < 0.25, tie: hash(i * 4.4) < 0.2 ? '#223' : null, collar: hash(i * 6.2) < 0.4,
    jacket: hash(i * 8.8) < 0.15 ? '#3a3f4b' : null, badge: hash(i * 1.9) < 0.2 ? '#ffffff' : null,
  });

  // the desk crowd: named cast first, then extras
  const CROWD = [
    { id: 'gary', X: 0.62, d: 2.62, tp: T.gary, s: STY.gary },
    { id: 'mkt', X: -0.64, d: 2.72, tp: T.mkt, s: STY.mkt },
    { id: 'legal', X: 1.4, d: 3.05, tp: T.legal, s: STY.legal },
    { id: 'intern', X: -1.02, d: 1.33, tp: T.intern, s: STY.intern },
  ];
  for (let i = 0; i < 52; i++) {
    const d = 2.85 + hash(i + 0.5) * 4.0;
    const X = (hash(i * 1.37 + 4) - 0.5) * 2 * Math.min(2.9, 0.82 * d);
    CROWD.push({ X, d, tp: T.many + Math.pow(i / 52, 0.8) * 2.3 + hash(i * 3.7) * 0.25, s: randStyle(i + 10) });
  }
  // squeezed into the cubicle
  [[-0.64, 2.38], [0.66, 2.36], [-0.98, 2.3], [1.0, 2.28]].forEach(([X, d], i) => CROWD.push({ X, d, tp: T.cube + i * 0.22, s: randStyle(i + 80), mid: true }));
  // big foreground edge figures
  [[1.12, 1.22], [-1.25, 1.18], [1.38, 1.42], [-1.45, 1.45], [1.05, 1.62]].forEach(([X, d], i) => CROWD.push({ X, d, tp: T.many + 0.9 + i * 0.35, s: randStyle(i + 90) }));
  CROWD.forEach((m, i) => { m.i = i; m.side = m.X < 0 ? -1 : 1; });

  // ---------- props ----------
  function icedCoffee(g, x, y, k) {
    // (x,y) = bottom centre, k = height px
    const w = k * 0.62;
    g.lineWidth = Math.max(2, k * 0.035); g.strokeStyle = INK;
    g.fillStyle = '#d33d3d'; g.save(); g.translate(x + w * 0.12, y - k); g.rotate(0.18); g.fillRect(-k * 0.035, -k * 0.38, k * 0.07, k * 0.6); g.strokeRect(-k * 0.035, -k * 0.38, k * 0.07, k * 0.6); g.restore();
    g.beginPath(); g.moveTo(x - w / 2, y - k); g.lineTo(x + w / 2, y - k); g.lineTo(x + w * 0.38, y); g.lineTo(x - w * 0.38, y); g.closePath();
    g.fillStyle = 'rgba(230,240,250,0.85)'; g.fill(); g.stroke();
    g.save(); g.clip();
    g.fillStyle = '#8b5a33'; g.fillRect(x - w, y - k * 0.78, w * 2, k);
    g.fillStyle = '#f3e3cf'; g.fillRect(x - w, y - k * 0.78, w * 2, k * 0.12);
    g.fillStyle = 'rgba(255,255,255,0.55)';
    for (let q = 0; q < 3; q++) { g.save(); g.translate(x - w * 0.2 + q * w * 0.2, y - k * (0.55 - q * 0.12)); g.rotate(0.3 * q); g.fillRect(-k * 0.08, -k * 0.08, k * 0.16, k * 0.16); g.restore(); }
    g.restore();
    g.fillStyle = '#ffffff'; g.beginPath(); g.ellipse(x, y - k, w / 2 + 2, k * 0.06, 0, 0, Math.PI * 2); g.fill(); g.stroke();
  }
  function sandwich(g, x, y, k, bite) {
    g.save(); g.translate(x, y); g.rotate(-0.25);
    g.lineWidth = Math.max(2, k * 0.05); g.strokeStyle = INK;
    const layer = (dy, col, hgt) => { g.fillStyle = col; RR(g, -k * 0.6, dy, k * 1.2, hgt, hgt * 0.4); g.fill(); g.stroke(); };
    layer(-k * 0.34, '#e7b765', k * 0.22); layer(-k * 0.14, '#6fcf6f', k * 0.1); layer(-k * 0.06, '#e86a5a', k * 0.1); layer(0.02 * k, '#e7b765', k * 0.22);
    if (bite) { g.fillStyle = '#ffffff'; g.globalCompositeOperation = 'destination-out'; g.beginPath(); g.arc(k * 0.62, -k * 0.1, k * 0.25, 0, 7); g.fill(); g.globalCompositeOperation = 'source-over'; }
    g.restore();
  }
  function phone(g, x, y, k, glow) {
    g.save(); g.translate(x, y); g.rotate(-0.15);
    g.fillStyle = INK; RR(g, -k * 0.3, -k * 0.55, k * 0.6, k * 1.1, k * 0.1); g.fill();
    g.fillStyle = glow ? '#bfe3ff' : '#4b6b8a'; RR(g, -k * 0.25, -k * 0.48, k * 0.5, k * 0.96, k * 0.06); g.fill();
    g.restore();
  }
  function folder(g, x, y, k) {
    g.save(); g.translate(x, y); g.rotate(0.1);
    g.fillStyle = '#e9c46a'; g.strokeStyle = INK; g.lineWidth = Math.max(2, k * 0.05);
    RR(g, -k * 0.45, -k * 0.6, k * 0.9, k * 1.1, k * 0.06); g.fill(); g.stroke();
    g.fillStyle = '#ffffff'; g.fillRect(-k * 0.35, -k * 0.5, k * 0.7, k * 0.12);
    g.restore();
  }
  function popFx(g, t, t0, x, y, size) {
    const a = t - t0; if (a < 0 || a > 0.5) return;
    const k = a / 0.5;
    g.save();
    g.globalAlpha = 1 - k; g.strokeStyle = '#ffffff'; g.lineWidth = size * 0.06 * (1 - k) + 2;
    g.beginPath(); g.arc(x, y, size * (0.3 + k * 0.9), 0, Math.PI * 2); g.stroke();
    g.strokeStyle = '#ffd84a'; g.lineWidth = size * 0.05;
    for (let q = 0; q < 10; q++) {
      const an = q * Math.PI / 5 + 0.3, r1 = size * (0.5 + k * 0.9), r2 = size * (0.75 + k * 1.2);
      g.beginPath(); g.moveTo(x + Math.cos(an) * r1, y + Math.sin(an) * r1); g.lineTo(x + Math.cos(an) * r2, y + Math.sin(an) * r2); g.stroke();
    }
    g.globalAlpha = 0.5 * (1 - k); g.fillStyle = '#ffffff';
    for (let q = 0; q < 6; q++) { const an = q * 1.05; g.beginPath(); g.arc(x + Math.cos(an) * size * 0.4 * (1 + k), y + Math.sin(an) * size * 0.3 * (1 + k), size * 0.25 * (1 - k * 0.5), 0, 7); g.fill(); }
    g.restore();
  }
  function confetti(g, t, t0, n) {
    if (t < t0) return;
    const cols = ['#ffd23f', '#ff5d8f', '#4cc9f0', '#80ed99', '#ffffff', '#ff8a3d'];
    for (let i = 0; i < n; i++) {
      const h1 = hash(i * 1.1 + 2), h2 = hash(i * 2.3 + 5), h3 = hash(i * 3.9 + 1);
      const age = t - t0 - h3 * 0.6; if (age < 0) continue;
      const x = h1 * W + Math.sin(age * 3 + i) * 40;
      const y = -40 + ((age * (260 + h2 * 260)) % 2050);
      g.save(); g.translate(x, y); g.rotate(age * (3 + h2 * 4) + i);
      g.fillStyle = cols[i % cols.length]; g.fillRect(-14, -8 * Math.abs(Math.cos(age * 5 + i)), 28, 16 * Math.abs(Math.cos(age * 5 + i)) + 1);
      g.restore();
    }
  }
  function speechWaves(g, t, x, y, s, dir) {
    g.save(); g.strokeStyle = '#ffffff'; g.lineCap = 'round';
    for (let q = 0; q < 3; q++) {
      const ph = ((t * 2.2 + q / 3) % 1);
      g.globalAlpha = 1 - ph; g.lineWidth = s * 0.05;
      g.beginPath(); g.arc(x, y, s * (0.3 + ph * 0.9), dir > 0 ? -0.7 : Math.PI - 0.7, dir > 0 ? 0.7 : Math.PI + 0.7); g.stroke();
    }
    g.restore();
  }

  // ---------- people ----------
  function crowdPose(m, t, pos) {
    const [x, , h] = pos;
    const lookX = clamp((540 - x) / 300, -0.9, 0.9);
    const o = { look: { x: lookX, y: 0.1 }, eyes: 'normal', mouth: 'default', armL: { a: -0.25, b: -0.1 }, armR: { a: 0.25, b: 0.1 } };
    const ph = m.i * 1.7;
    const sinceTp = t - m.tp;
    if (t < T.intro) { o.eyes = hash(m.i) < 0.5 ? 'wide' : 'squint'; o.mouth = hash(m.i * 2) < 0.5 ? 'worried' : 'o'; o.lean = -m.side * 0.06; }
    else if (t < T.elev) {
      o.eyes = sinceTp < 0.7 ? 'wide' : ['normal', 'wide', 'squint'][m.i % 3];
      o.mouth = sinceTp < 0.7 ? 'O' : ['o', 'worried', 'default', 'frown'][m.i % 4];
      o.look = { x: Math.sin(ph + t * 1.5) * 0.8, y: 0 };
      if (t > T.cube) o.lean = -m.side * 0.07 * sm(t, T.cube, T.zero);
    } else if (t < T.cancel) {
      o.eyes = 'wide'; o.mouth = t > T.agreed + 0.3 ? 'O' : 'o';
      if (t > T.ceo) o.look = { x: clamp((900 - x) / 300, -0.9, 0.9), y: 0 };
    } else if (t < T.cheer) { o.eyes = 'wide'; o.mouth = 'O'; }
    else {
      o.eyes = 'happy'; o.mouth = 'grin';
      const up = (m.i + Math.floor(t * 2)) % 3 !== 0;
      const wav = Math.sin(t * 10 + ph) * 0.25;
      o.armL = { a: -(Math.PI - 0.5) + wav, b: -(Math.PI - 0.3) + wav };
      o.armR = up ? { a: Math.PI - 0.5 - wav, b: Math.PI - 0.3 - wav } : { a: 0.5, b: 1.5 };
      o.bounce = Math.abs(Math.sin(t * 8 + ph)) * h * 0.06;
      if (t > T.promo) { o.bounce *= 0.4; const c = Math.sin(t * 14 + ph) > 0; o.armL = { a: -0.9, b: c ? 0.9 : 0.6 }; o.armR = { a: 0.9, b: c ? -0.9 : -0.6 }; }
    }
    return o;
  }
  function squeezeAmt(t) {
    if (t < T.intro) return 1;
    if (t < T.elev) return sm(t, T.cube, T.zero + 0.6);
    if (t >= T.silence && t < T.cheer) return 0.7;
    if (t >= T.cheer) return 0.5;
    return 0;
  }
  function drawCrowdMember(g, m, t, forceAll) {
    if (!forceAll && t < m.tp) return;
    const q = squeezeAmt(t);
    let X = m.X * (1 - 0.18 * q * (m.d > 2.8 ? 1 : 0.5));
    const jig = q * Math.sin(t * 6 + m.i) * 0.03;
    X += jig;
    const pos = deskPos(X, m.d);
    const [x, y, h] = pos;
    const k = forceAll ? 1 : back(seg(t, m.tp, m.tp + 0.32));
    const pose = Object.assign(crowdPose(m, t, pos), roleOverrides(m, t, pos));
    g.save(); g.translate(x, y); g.scale(k, k); g.translate(-x, -y);
    const r = Chars.drawPerson(g, Object.assign({ x, y, h, s: m.s }, pose));
    if (m.id && m.prop) m.prop(g, r, t, h);
    g.restore();
    if (!forceAll) popFx(g, t, m.tp, x, y - h * 0.55, h * 0.45);
  }
  function roleOverrides(m, t, pos) {
    const [x, y, h] = pos;
    if (m.id === 'gary' && t < T.elev) {
      const chew = Math.sin(t * 16) > 0;
      const hand = [x - h * 0.02, y - h * 0.83];
      m.prop = (g, r) => sandwich(g, r.armR[0], r.armR[1], h * 0.12, t > 26.4);
      return { armR: { target: hand, bend: 1 }, eyes: t < 26.2 ? 'wide' : 'normal', mouth: t < 26.2 ? 'O' : chew ? 'o' : 'default', look: { x: -0.7, y: 0 } };
    }
    if (m.id === 'gary') { m.prop = (g, r) => sandwich(g, r.armR[0], r.armR[1], h * 0.12, true); return t < T.cheer ? { armR: { a: 0.5, b: -0.4 } } : {}; }
    if (m.id === 'mkt' && t < T.crowd) {
      m.prop = (g, r) => phone(g, r.armL[0], r.armL[1] - h * 0.04, h * 0.1, true);
      return { armL: { target: [x - h * 0.28, y - h * 0.98], bend: -1 }, eyes: 'happy', mouth: 'grin', look: { x: -0.6, y: -0.4 }, tilt: -0.08 };
    }
    if (m.id === 'mkt') { m.prop = null; return {}; }
    if (m.id === 'legal' && t < T.cheer) {
      m.prop = (g, r) => folder(g, r.armR[0], r.armR[1] - h * 0.02, h * 0.13);
      return { armR: { target: [x + h * 0.06, y - h * 0.62], bend: 1 }, eyes: 'squint', mouth: 'frown', browAngle: 1, look: { x: -0.8, y: 0 } };
    }
    if (m.id === 'legal') { m.prop = (g, r) => folder(g, r.armR[0], r.armR[1], h * 0.13); return {}; }
    if (m.id === 'intern' && t < T.elev) {
      m.prop = null;
      const w = Math.sin(t * 9) * 0.35;
      return { armR: { a: Math.PI - 0.6 + w, b: Math.PI - 0.2 + w }, eyes: 'wide', mouth: t < 35 ? 'grin' : 'worried', look: { x: 0.8, y: -0.2 }, browRaise: 1 };
    }
    return {};
  }

  // Jenna at her desk
  const JX = 540, JY = 1288, JH = 472, JSIT = 131;
  function jenna(g, t, o) {
    const p = Object.assign({ x: JX, y: JY, h: JH, sit: JSIT, s: STY.jenna, noShadow: true, armL: { target: [455, 1098], bend: 1 }, armR: { target: [628, 1098], bend: -1 } }, o);
    return Chars.drawPerson(g, p);
  }

  // ---------- desk shot ----------
  function deskShot(g, t, c, o = {}) {
    cam(g, c);
    g.drawImage(IMG.plate_desk, 0, 0);
    const list = CROWD.filter((m) => !(o.exclude && o.exclude(m))).sort((a, b) => b.d - a.d);
    for (const m of list) if (m.d >= 2.5) drawCrowdMember(g, m, t, o.all);
    if (o.behind) o.behind();
    const jr = jenna(g, t, o.jenna || {});
    if (o.jennaProp) o.jennaProp(jr);
    for (const m of list) if (m.d < 2.5 && m.d >= 1.6) drawCrowdMember(g, m, t, o.all);
    if (o.mid) o.mid();
    g.drawImage(IMG.fg_desk, 0, 0);
    if (o.onDesk) o.onDesk();
    for (const m of list) if (m.d < 1.6) drawCrowdMember(g, m, t, o.all);
    if (o.front) o.front();
    vignette(g);
    if (o.screen) o.screen();
  }

  // ---------- overlays ----------
  function counter(g, t, n, a) {
    if (a <= 0) return;
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.save(); g.globalAlpha = a;
    const k = back(a);
    g.translate(540, 230); g.scale(k, k);
    g.fillStyle = 'rgba(15,20,40,0.82)'; RR(g, -250, -85, 500, 170, 85); g.fill();
    // person icon
    g.fillStyle = '#ffd23f'; g.beginPath(); g.arc(-150, -22, 30, 0, 7); g.fill();
    g.beginPath(); g.ellipse(-150, 48, 52, 38, 0, Math.PI, 0); g.fill();
    g.font = `900 120px ${FONT}`; g.textAlign = 'left'; g.textBaseline = 'middle'; g.fillStyle = '#ffffff';
    g.fillText(String(Math.round(n)), -80, 8);
    g.restore();
  }

  // ---------- inserts ----------
  const DAYS = ['MON', 'TUE', 'WED', 'THU', 'FRI'];
  const CAL = { x0: 160, x1: 1030, y0: 560, y1: 1680, h0: 9, h1: 17 };
  const colX = (d) => CAL.x0 + (CAL.x1 - CAL.x0) / 5 * d;
  const rowY = (hr) => CAL.y0 + (CAL.y1 - CAL.y0) / (CAL.h1 - CAL.h0) * (hr - CAL.h0);
  const OTHER = [[1, 9, 10], [2, 13, 15], [3, 11, 12], [4, 15, 16], [0, 14, 15], [3, 9, 10], [1, 15.5, 16.5]];
  function calFrame(g, t, weekLabel) {
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.fillStyle = '#1f2433'; g.fillRect(0, 0, W, H);
    g.fillStyle = '#f6f7fb'; RR(g, 40, 300, 1000, 1460, 34); g.fill();
    g.fillStyle = '#3c64f0'; RR(g, 40, 300, 1000, 130, 34); g.fill(); g.fillRect(40, 380, 1000, 50);
    // clock icon + week label
    g.strokeStyle = '#ffffff'; g.lineWidth = 8; g.beginPath(); g.arc(120, 365, 34, 0, 7); g.stroke();
    g.beginPath(); g.moveTo(120, 365); g.lineTo(120, 342); g.moveTo(120, 365); g.lineTo(138, 372); g.stroke();
    g.fillStyle = '#ffffff'; g.font = `800 56px ${FONT}`; g.textAlign = 'left'; g.textBaseline = 'middle';
    g.fillText(weekLabel || 'This week', 180, 367);
    g.font = `700 34px ${FONT}`; g.textAlign = 'center';
    DAYS.forEach((d, i) => { g.fillStyle = '#6b7280'; g.fillText(d, (colX(i) + colX(i + 1)) / 2, 500); });
    g.strokeStyle = '#dde1ea'; g.lineWidth = 2;
    for (let hr = CAL.h0; hr <= CAL.h1; hr++) {
      g.beginPath(); g.moveTo(CAL.x0, rowY(hr)); g.lineTo(CAL.x1, rowY(hr)); g.stroke();
      g.fillStyle = '#9aa1ad'; g.font = `600 28px ${FONT}`; g.textAlign = 'right'; if (hr < CAL.h1) g.fillText(`${hr}:00`, CAL.x0 - 14, rowY(hr) + 22);
    }
    for (let d = 0; d <= 5; d++) { g.beginPath(); g.moveTo(colX(d), CAL.y0); g.lineTo(colX(d), CAL.y1); g.stroke(); }
  }
  function calBlock(g, d, a, b, col, label, k = 1, off = [0, 0, 0]) {
    if (k <= 0) return;
    const x = colX(d) + 8, y = rowY(a) + 5, w = colX(d + 1) - colX(d) - 16, h = rowY(b) - rowY(a) - 10;
    g.save(); g.translate(x + w / 2 + off[0], y + h / 2 + off[1]); g.rotate(off[2]); g.scale(k, k);
    g.fillStyle = col; RR(g, -w / 2, -h / 2, w, h, 14); g.fill();
    g.fillStyle = 'rgba(0,0,0,0.18)'; g.fillRect(-w / 2, -h / 2 + 6, 8, h - 12);
    if (label) {
      g.fillStyle = '#ffffff'; g.textAlign = 'left'; g.textBaseline = 'top';
      const lines = Array.isArray(label) ? label : [label];
      lines.forEach((ln, i) => { g.font = `${i === 0 ? 800 : 600} ${ln.size || 26}px ${FONT}`; g.fillText(ln.t || ln, -w / 2 + 18, -h / 2 + 14 + i * ((ln.size || 26) + 8)); });
    }
    g.restore();
  }
  function bigMeeting(g, t, k, extraShake) {
    if (k <= 0) return;
    const sh = extraShake ? [Math.sin(t * 50) * 6, 0] : [0, 0];
    const x = colX(0) + 8, y = rowY(10) + 5, w = (colX(3) - colX(0)) - 16, h = rowY(12) - rowY(10) - 10;
    g.save(); g.translate(x + w / 2 + sh[0], y + h / 2); g.scale(k, k);
    g.fillStyle = '#e5484d'; RR(g, -w / 2, -h / 2, w, h, 18); g.fill();
    g.fillStyle = 'rgba(0,0,0,0.2)'; g.fillRect(-w / 2, -h / 2 + 8, 10, h - 16);
    g.fillStyle = '#ffffff'; g.textAlign = 'left'; g.textBaseline = 'top';
    g.font = `900 46px ${FONT}`; g.fillText('Meeting about', -w / 2 + 30, -h / 2 + 30);
    g.fillText('fewer meetings', -w / 2 + 30, -h / 2 + 84);
    g.font = `700 30px ${FONT}`; g.fillText('10:00 – 12:00  ·  240 guests', -w / 2 + 30, -h / 2 + 150);
    g.restore();
  }
  function calInsert(g, t) {
    calFrame(g, t, 'Monday');
    g.fillStyle = 'rgba(60,100,240,0.08)'; g.fillRect(colX(0), CAL.y0, colX(1) - colX(0), CAL.y1 - CAL.y0);
    OTHER.forEach(([d, a, b], i) => calBlock(g, d, a, b, '#8fa3c7', 'Sync', back(seg(t, T.cal + 0.1 + i * 0.06, T.cal + 0.4 + i * 0.06))));
    // now line at 10:00
    const nl = sm(t, 12.3, 12.8);
    if (nl > 0) { g.strokeStyle = '#e5484d'; g.lineWidth = 6; g.beginPath(); g.moveTo(CAL.x0, rowY(10)); g.lineTo(lerp(CAL.x0, CAL.x1, nl), rowY(10)); g.stroke(); g.fillStyle = '#e5484d'; g.beginPath(); g.arc(CAL.x0, rowY(10), 12, 0, 7); g.fill(); }
    bigMeeting(g, t, back(seg(t, T.block, T.block + 0.45)), t > 16.0 && t < 16.5);
    const z = 1 + 0.06 * sm(t, T.block, T.dead);
    return z;
  }
  function cancelInsert(g, t) {
    const fv = sm(t, T.forever, T.forever + 0.3);
    const wk = fv > 0 ? `Week ${49 + Math.floor(Math.pow(Math.max(0, t - T.forever), 2) * 60)}` : 'Monday';
    calFrame(g, t, wk);
    const fly = (i) => { const a = seg(t, T.cancel + 0.12 + i * 0.1, T.cancel + 0.62 + i * 0.1); return a; };
    OTHER.forEach(([d, a, b], i) => {
      const f = fly(i + 1); if (f >= 1) return;
      const e = f * f; calBlock(g, d, a, b, '#8fa3c7', 'Sync', 1 - e * 0.4, [(hash(i) - 0.5) * 1400 * e, -1600 * e, (hash(i + 3) - 0.5) * 4 * e]);
    });
    const f0 = fly(0);
    if (f0 < 1) {
      const e = f0 * f0;
      g.save(); g.translate(1200 * e, -1500 * e); g.rotate(e * 1.5); bigMeeting(g, t, 1 - e * 0.3); g.restore();
    }
    // CANCELLED stamp
    const st = seg(t, T.cancelStamp, T.cancelStamp + 0.25);
    if (st > 0 && fv < 1) {
      g.save(); g.globalAlpha = 1 - fv; g.translate(540, 1080); g.rotate(-0.22); const k = lerp(2.4, 1, ease(st)); g.scale(k, k);
      g.strokeStyle = '#e5484d'; g.lineWidth = 16; RR(g, -400, -110, 800, 220, 30); g.stroke();
      g.fillStyle = '#e5484d'; g.font = `900 130px ${FONT}`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('CANCELLED', 0, 8);
      g.restore();
    }
    if (fv > 0) {
      // the empty weeks fly by: sparkles
      for (let i = 0; i < 14; i++) {
        const a = (t * 1.6 + hash(i)) % 1, x = 160 + hash(i * 2) * 840, y = 600 + hash(i * 5) * 1050;
        g.save(); g.globalAlpha = fv * Math.sin(a * Math.PI); g.fillStyle = '#ffd23f'; g.translate(x, y); g.rotate(a);
        const s = 18 + 22 * Math.sin(a * Math.PI);
        g.beginPath(); for (let q = 0; q < 8; q++) { const r = q % 2 ? s * 0.35 : s; g.lineTo(Math.cos(q * Math.PI / 4) * r, Math.sin(q * Math.PI / 4) * r); } g.closePath(); g.fill(); g.restore();
      }
    }
    const sh = shake(t, T.cancelStamp + 0.2, 0.35, 14);
    return sh;
  }
  function packedInsert(g, t) {
    calFrame(g, t, 'Head of Meetings');
    const cols = ['#e5484d', '#f2994a', '#9b51e0', '#3c64f0', '#27ae60', '#d35d8a'];
    let n = 0;
    for (let d = 0; d < 5; d++) for (let hr = 9; hr < 17; hr++) {
      const order = hash(d * 13 + hr * 7.1);
      const t0 = T.packed + 0.05 + order * 0.95;
      calBlock(g, d, hr, hr + 1, cols[(d + hr) % cols.length], 'Meeting', back(seg(t, t0, t0 + 0.18)));
      if (t > t0) n++;
    }
    return n;
  }
  function emailInsert(g, t) {
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.fillStyle = '#1f2433'; g.fillRect(0, 0, W, H);
    const k = 1 + 0.04 * seg(t, T.mail, T.btn);
    g.translate(540, 960); g.scale(k, k); g.translate(-540, -960);
    g.fillStyle = '#ffffff'; RR(g, 50, 300, 980, 1320, 30); g.fill();
    // invite card
    g.fillStyle = '#fdecec'; RR(g, 90, 350, 900, 330, 20); g.fill();
    g.fillStyle = '#e5484d'; g.fillRect(90, 370, 12, 290);
    g.fillStyle = '#1b1714'; g.textAlign = 'left'; g.textBaseline = 'top';
    g.font = `600 32px ${FONT}`; g.fillStyle = '#6b7280'; g.fillText('From: The Boss  ·  To: Everyone (240)', 130, 380);
    g.font = `900 52px ${FONT}`; g.fillStyle = '#1b1714'; g.fillText('Meeting about', 130, 440); g.fillText('fewer meetings', 130, 500);
    g.font = `600 34px ${FONT}`; g.fillStyle = '#e5484d'; g.fillText('Mon 10:00 – 12:00 (2 hours)', 130, 590);
    // reply draft to the bestie
    g.fillStyle = '#f3f5fa'; RR(g, 90, 740, 900, 560, 20); g.fill();
    g.font = `700 34px ${FONT}`; g.fillStyle = '#6b7280'; g.fillText('To:', 130, 780);
    g.fillStyle = '#ff8fb1'; g.beginPath(); g.arc(225, 800, 28, 0, 7); g.fill();
    g.fillStyle = '#1b1714'; g.font = `800 36px ${FONT}`; g.fillText('Priya', 270, 780);
    // heart
    g.fillStyle = '#e5484d'; g.save(); g.translate(400, 800); g.scale(1.1, 1.1); g.beginPath(); g.moveTo(0, 14); g.bezierCurveTo(-30, -6, -14, -28, 0, -12); g.bezierCurveTo(14, -28, 30, -6, 0, 14); g.fill(); g.restore();
    g.strokeStyle = '#dde1ea'; g.lineWidth = 3; g.beginPath(); g.moveTo(130, 850); g.lineTo(950, 850); g.stroke();
    const msg = 'this could have been an email.';
    const n = Math.floor(msg.length * seg(t, T.typed - 0.15, 22.1));
    g.font = `800 62px ${FONT}`; g.fillStyle = '#1b1714';
    const txt = msg.slice(0, n);
    const words = txt.split(' '); let line = '', ly = 900; const lines = [];
    for (const w of words) { if (g.measureText(line + w).width > 800) { lines.push(line); line = ''; } line += w + ' '; }
    lines.push(line);
    lines.forEach((l, i) => g.fillText(l.trimEnd(), 130, ly + i * 80));
    const last = lines[lines.length - 1].trimEnd();
    if (Math.floor(t * 3) % 2 === 0 || n < msg.length) { g.fillStyle = '#3c64f0'; g.fillRect(130 + g.measureText(last).width + 6, ly + (lines.length - 1) * 80, 6, 66); }
    // eye-roll face
    const er = back(seg(t, 22.0, 22.3));
    if (er > 0) { g.save(); g.translate(880, 1200); g.scale(er, er); g.fillStyle = '#ffd23f'; g.beginPath(); g.arc(0, 0, 56, 0, 7); g.fill();
      g.fillStyle = '#ffffff'; g.beginPath(); g.arc(-20, -12, 15, 0, 7); g.arc(20, -12, 15, 0, 7); g.fill();
      g.fillStyle = INK; g.beginPath(); g.arc(-20, -22, 7, 0, 7); g.arc(20, -22, 7, 0, 7); g.fill();
      g.strokeStyle = INK; g.lineWidth = 6; g.beginPath(); g.moveTo(-20, 26); g.lineTo(20, 22); g.stroke(); g.restore(); }
    // typing dots before the text
    if (t > 19.4 && t < T.typed - 0.15) { for (let i = 0; i < 3; i++) { g.fillStyle = `rgba(60,100,240,${0.4 + 0.6 * Math.max(0, Math.sin(t * 8 - i))})`; g.beginPath(); g.arc(150 + i * 36, 935, 12, 0, 7); g.fill(); } }
    // buttons (small)
    replyButtons(g, t, 1360, 0.75);
  }
  function arrowIcon(g, x, y, s, dbl, col) {
    g.strokeStyle = col; g.lineWidth = s * 0.16; g.lineCap = 'round'; g.lineJoin = 'round';
    const one = (ox) => { g.beginPath(); g.moveTo(x + ox + s * 0.5, y + s * 0.45); g.quadraticCurveTo(x + ox + s * 0.5, y - s * 0.1, x + ox - s * 0.2, y - s * 0.1); g.stroke();
      g.beginPath(); g.moveTo(x + ox + s * 0.05, y - s * 0.45); g.lineTo(x + ox - s * 0.35, y - s * 0.1); g.lineTo(x + ox + s * 0.05, y + s * 0.25); g.stroke(); };
    if (dbl) { one(s * 0.22); g.beginPath(); g.moveTo(x - s * 0.18 + s * 0.05, y - s * 0.45); g.lineTo(x - s * 0.53 + s * 0.05, y - s * 0.1); g.lineTo(x - s * 0.18 + s * 0.05, y + s * 0.25); g.stroke(); }
    else one(0);
  }
  const BTN = (sc, y) => ({ reply: [540 - 230 * sc, y, 380 * sc, 150 * sc], all: [540 + 230 * sc, y, 380 * sc, 150 * sc] });
  function replyButtons(g, t, y, sc, hot) {
    const b = BTN(sc, y);
    for (const [key, label, dbl] of [['reply', 'Reply', false], ['all', 'Reply All', true]]) {
      const [cx, cy, w, h] = b[key];
      const lit = hot === key;
      g.fillStyle = lit ? (key === 'all' ? '#e5484d' : '#3c64f0') : '#e8ecf5'; RR(g, cx - w / 2, cy - h / 2, w, h, h * 0.3); g.fill();
      arrowIcon(g, cx - w * 0.3, cy, h * 0.42, dbl, lit ? '#fff' : '#3c64f0');
      g.fillStyle = lit ? '#fff' : '#1b1714'; g.font = `800 ${Math.round(h * 0.3)}px ${FONT}`; g.textAlign = 'left'; g.textBaseline = 'middle';
      g.fillText(label, cx - w * 0.12, cy + 2);
    }
  }
  function cursor(g, x, y, s) {
    g.save(); g.translate(x, y); g.scale(s, s);
    g.fillStyle = '#ffffff'; g.strokeStyle = INK; g.lineWidth = 4; g.lineJoin = 'round';
    g.beginPath(); g.moveTo(0, 0); g.lineTo(0, 78); g.lineTo(20, 60); g.lineTo(34, 92); g.lineTo(48, 86); g.lineTo(34, 55); g.lineTo(60, 55); g.closePath(); g.fill(); g.stroke();
    g.restore();
  }
  function envelope(g, x, y, s, rot) {
    g.save(); g.translate(x, y); g.rotate(rot);
    g.fillStyle = '#ffffff'; g.strokeStyle = INK; g.lineWidth = s * 0.07; RR(g, -s / 2, -s * 0.33, s, s * 0.66, s * 0.06); g.fill(); g.stroke();
    g.beginPath(); g.moveTo(-s / 2, -s * 0.33); g.lineTo(0, s * 0.05); g.lineTo(s / 2, -s * 0.33); g.stroke();
    g.restore();
  }
  function buttonInsert(g, t) {
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.fillStyle = '#1f2433'; g.fillRect(0, 0, W, H);
    const sh = shake(t, T.click, 0.3, 16);
    g.translate(sh[0], sh[1]);
    g.fillStyle = '#ffffff'; RR(g, 40, 620, 1000, 680, 36); g.fill();
    const hot = t >= T.click ? 'all' : null;
    replyButtons(g, t, 960, 1.15, hot);
    const b = BTN(1.15, 960);
    // finger slip: the cursor rests on Reply, wobbles, then slides onto Reply All
    const slide = ease(seg(t, T.slip, T.slip + 0.45));
    const wob = t < T.slip ? Math.sin(t * 7) * 8 : 0;
    const cx = lerp(b.reply[0] + 10, b.all[0] + 20, slide) + wob, cy = 975 + Math.sin(slide * Math.PI) * -60;
    const press = bump(t, T.click - 0.05, T.click + 0.2);
    // click ripple
    if (t > T.click) { const a = seg(t, T.click, T.click + 0.5); g.strokeStyle = `rgba(229,72,77,${1 - a})`; g.lineWidth = 14; g.beginPath(); g.arc(cx, cy, 40 + a * 260, 0, 7); g.stroke(); }
    cursor(g, cx, cy, 1.5 * (1 - 0.15 * press));
    // to-line flips to everyone
    g.fillStyle = '#6b7280'; g.font = `700 44px ${FONT}`; g.textAlign = 'left'; g.textBaseline = 'middle';
    g.fillText('To:', 110, 720);
    const all = t >= T.click;
    g.fillStyle = all ? '#e5484d' : '#1b1714'; g.font = `900 ${all ? 56 : 48}px ${FONT}`;
    g.fillText(all ? 'Everyone (240)' : 'Priya', 200, 722);
    // envelopes explode out
    if (t > T.click + 0.15) {
      const a = t - T.click - 0.15;
      for (let i = 0; i < 40; i++) {
        const an = hash(i * 1.3) * Math.PI * 2, v = 600 + hash(i * 2.1) * 1400;
        envelope(g, b.all[0] + Math.cos(an) * v * a, 960 + Math.sin(an) * v * a, 60 + hash(i) * 50, an + a * 4);
      }
    }
  }
  function stapler(g, t) {
    g.setTransform(1, 0, 0, 1, 0, 0);
    // carpet close-up with shoes of the frozen crowd around
    g.fillStyle = '#34415f'; g.fillRect(0, 0, W, H);
    for (let i = 0; i < 400; i++) { g.fillStyle = hash(i) < 0.5 ? 'rgba(255,255,255,0.04)' : 'rgba(0,0,0,0.07)'; g.fillRect(hash(i * 2) * W, hash(i * 3) * H, 6, 6); }
    const shoes = [[140, 420], [330, 300], [760, 340], [950, 470], [120, 1500], [380, 1680], [720, 1650], [960, 1450]];
    shoes.forEach(([x, y], i) => {
      g.fillStyle = 'rgba(0,0,0,0.25)'; g.beginPath(); g.ellipse(x, y + 50, 120, 40, 0, 0, 7); g.fill();
      g.fillStyle = ['#1b1714', '#5b4636', '#7a2e2e', '#222a44'][i % 4]; RR(g, x - 110, y - 30, 220, 90, 45); g.fill();
      g.fillStyle = ['#2b2f45', '#3b3b3b', '#4b5563', '#1f3a5f'][i % 4]; g.fillRect(x - 45, y - 260, 90, 240);
    });
    // stapler falls and lands
    const T0 = T.drop, land = T0 + 0.45;
    const fall = seg(t, T0, land);
    const yLand = 1010;
    let y = lerp(-200, yLand, fall * fall);
    let rot = lerp(-1.2, 0, fall);
    if (t > land) { const a = t - land; y = yLand - Math.abs(Math.sin(a * 9)) * 90 * Math.exp(-a * 5); rot = Math.sin(a * 11) * 0.15 * Math.exp(-a * 4); }
    if (t > land) {
      const a = seg(t, land, land + 0.4);
      g.strokeStyle = `rgba(255,255,255,${1 - a})`; g.lineWidth = 10;
      for (let q = 0; q < 8; q++) { const an = Math.PI + q * Math.PI / 7; g.beginPath(); g.moveTo(540 + Math.cos(an) * (260 + a * 120), yLand + 70 + Math.sin(an) * (90 + a * 60)); g.lineTo(540 + Math.cos(an) * (340 + a * 180), yLand + 70 + Math.sin(an) * (130 + a * 80)); g.stroke(); }
    }
    g.fillStyle = 'rgba(0,0,0,0.3)'; g.beginPath(); g.ellipse(540, yLand + 90, 260 * (0.5 + fall * 0.5), 40, 0, 0, 7); g.fill();
    g.save(); g.translate(540, y); g.rotate(rot);
    g.strokeStyle = INK; g.lineWidth = 8;
    g.fillStyle = '#2a2d36'; RR(g, -260, 30, 520, 60, 20); g.fill(); g.stroke();
    g.fillStyle = '#d33d3d'; g.beginPath(); g.moveTo(-250, 30); g.lineTo(-250, -30); g.quadraticCurveTo(-240, -70, -160, -70); g.lineTo(240, -40); g.quadraticCurveTo(262, -30, 255, 20); g.lineTo(255, 30); g.closePath(); g.fill(); g.stroke();
    g.fillStyle = '#9aa1ad'; RR(g, -230, 12, 470, 16, 6); g.fill();
    g.restore();
    return shake(t, land, 0.3, 18);
  }

  // ---------- elevator shot ----------
  const DOOR = { x0: 390, x1: 692, y0: 750, y1: 1216, mid: 541 };
  const ECROWD = [];
  for (let i = 0; i < 24; i++) {
    const d = 2.0 + hash(i * 3.1 + 1) * 1.15;
    let X = (hash(i * 7.3 + 2) - 0.5) * 2 * Math.min(1.7, 0.85 * d);
    ECROWD.push({ X, d, s: randStyle(i + 200), i });
  }
  ECROWD.sort((a, b) => b.d - a.d);
  function elevShot(g, t) {
    const c = { cx: 540, cy: lerp(1000, 980, seg(t, T.elev, T.silence)), s: lerp(1.0, 1.18, ease(seg(t, T.elev, T.silence))) };
    if (t > T.loud) { c.s = lerp(c.s, 1.6, ease(seg(t, T.loud, T.loud + 0.6))); c.cy = lerp(c.cy, 960, ease(seg(t, T.loud, T.loud + 0.6))); }
    cam(g, c);
    g.drawImage(IMG.plate_elev, 0, 0);
    // indicator light
    const ding = t > T.ding ? 1 - seg(t, T.ding + 1.4, T.ding + 2.0) : 0;
    if (ding > 0) {
      const p = 0.6 + 0.4 * Math.abs(Math.sin((t - T.ding) * 8));
      const gr = g.createRadialGradient(538, 714, 4, 538, 714, 70); gr.addColorStop(0, `rgba(255,200,80,${ding * p})`); gr.addColorStop(1, 'rgba(255,200,80,0)');
      g.fillStyle = gr; g.beginPath(); g.arc(538, 714, 70, 0, 7); g.fill();
      // ding rings
      const a = seg(t, T.ding, T.ding + 0.8);
      g.strokeStyle = `rgba(255,220,120,${1 - a})`; g.lineWidth = 6;
      for (let q = 0; q < 2; q++) { g.beginPath(); g.arc(538, 714, 30 + (a + q * 0.3) * 120, Math.PI * 1.1, Math.PI * 1.9); g.stroke(); }
    }
    // doors
    const open = ease(seg(t, T.doors, T.doors + 0.9));
    if (open > 0) {
      g.save(); g.beginPath(); g.rect(DOOR.x0, DOOR.y0, DOOR.x1 - DOOR.x0, DOOR.y1 - DOOR.y0); g.clip();
      const gr = g.createLinearGradient(0, DOOR.y0, 0, DOOR.y1); gr.addColorStop(0, '#fff4d6'); gr.addColorStop(1, '#d9b977');
      g.fillStyle = gr; g.fillRect(DOOR.x0, DOOR.y0, DOOR.x1 - DOOR.x0, DOOR.y1 - DOOR.y0);
      g.fillStyle = 'rgba(120,90,40,0.25)'; g.fillRect(DOOR.x0, DOOR.y1 - 60, DOOR.x1 - DOOR.x0, 60);
      g.fillStyle = 'rgba(255,255,255,0.8)'; g.fillRect(DOOR.x0 + 40, DOOR.y0 + 10, DOOR.x1 - DOOR.x0 - 80, 14);
      g.restore();
    }
    // CEO
    const step = ease(seg(t, T.doors + 0.6, T.read + 0.1));
    const d = lerp(3.55, 1.85, step);
    const [x, y, h] = elevPos(0, d);
    const walk = step > 0 && step < 1 ? Math.sin(t * 9) : 0;
    const reading = t > T.read;
    const loud = t > T.loud;
    const ceoPose = {
      x, y, h, s: STY.ceo, legL: -0.25 * walk, legR: 0.25 * walk, bounce: Math.abs(walk) * h * 0.02,
      eyes: reading ? (loud ? 'squint' : 'normal') : 'normal', mouth: loud ? (Math.sin(t * 15) > 0 ? 'O' : 'o') : 'default',
      look: { x: 0, y: reading ? 0.7 : 0 }, browAngle: loud ? 0.5 : 0,
      armR: { target: [x + h * 0.07, y - h * 0.5], bend: 1 }, armL: { target: [x - h * 0.0, y - h * 0.5], bend: -1 },
    };
    const drawCeo = () => {
      if (open <= 0) return;
      if (step < 0.35) {
        g.save(); const gap = (DOOR.x1 - DOOR.x0) / 2 * open;
        g.beginPath(); g.rect(DOOR.mid - gap, DOOR.y0, gap * 2, DOOR.y1 - DOOR.y0 + 4); g.clip();
        const r = Chars.drawPerson(g, ceoPose); phone(g, r.armR[0] - h * 0.02, r.armR[1] - h * 0.04, h * 0.1, reading); g.restore();
      } else { const r = Chars.drawPerson(g, ceoPose); phone(g, r.armR[0] - h * 0.02, r.armR[1] - h * 0.04, h * 0.1, reading); if (loud) speechWaves(g, t, x + h * 0.12, y - h * 0.86, h * 0.35, 1); }
    };
    const inside = step < 0.35;
    if (inside) drawCeo();
    // sliding door panels (taken from the plate)
    if (open > 0) {
      const off = open * (DOOR.mid - DOOR.x0);
      g.save(); g.beginPath(); g.rect(DOOR.x0, DOOR.y0, DOOR.x1 - DOOR.x0, DOOR.y1 - DOOR.y0); g.clip();
      g.drawImage(IMG.plate_elev, DOOR.x0, DOOR.y0, DOOR.mid - DOOR.x0, DOOR.y1 - DOOR.y0, DOOR.x0 - off, DOOR.y0, DOOR.mid - DOOR.x0, DOOR.y1 - DOOR.y0);
      g.drawImage(IMG.plate_elev, DOOR.mid, DOOR.y0, DOOR.x1 - DOOR.mid, DOOR.y1 - DOOR.y0, DOOR.mid + off, DOOR.y0, DOOR.x1 - DOOR.mid, DOOR.y1 - DOOR.y0);
      g.restore();
    }
    // the crowd, from behind; they make an aisle once the doors open
    const part = sm(t, T.doors + 0.2, T.doors + 1.4);
    const person = (m) => {
      let X = m.X;
      if (Math.abs(X) < 0.5) X = X + Math.sign(X || 1) * (0.5 - Math.abs(X)) * part * 1.2;
      const [px, py, ph] = elevPos(X, m.d);
      const turn = t > T.ding + 0.1 ? 1 : 0;
      const hop = t > T.ding && t < T.ding + 0.6 ? Math.abs(Math.sin((t - T.ding) * 14 + m.i)) * ph * 0.03 : 0;
      Chars.drawPerson(g, { x: px, y: py, h: ph, s: m.s, back: true, tilt: turn * (hash(m.i) - 0.5) * 0.25, bounce: hop, lean: -Math.sign(X) * 0.05 * part });
    };
    for (const m of ECROWD) if (!inside && m.d > d) person(m);
    if (!inside) drawCeo();
    for (const m of ECROWD) if (inside || m.d <= d) person(m);
    vignette(g);
    return null;
  }
  // ---------- shots ----------
  const shots = [];
  const shot = (a, b, fn) => shots.push({ a, b, fn });

  // 0. Cold open: the cubicle is packed
  shot(0, T.intro, (g, t) => {
    const sh = shake(t, 0, 4, 4);
    deskShot(g, t, { cx: 540, cy: 990, s: lerp(1.75, 1.55, seg(t, 0, T.intro)), sx: sh[0], sy: sh[1] }, {
      all: true,
      jenna: { eyes: 'wide', mouth: 'worried', sweat: 1, sweatT: t, armL: { target: [470, 1030], bend: 1 }, armR: { target: [610, 1030], bend: -1 }, tilt: Math.sin(t * 5) * 0.06, browRaise: 1 },
    });
  });
  // 1. Meet Jenna
  shot(T.intro, T.cal, (g, t) => {
    const k = ease(seg(t, T.intro, T.cal));
    const sip = t > T.sip;
    const lift = sm(t, T.sip - 0.4, T.sip);
    deskShot(g, t, { cx: 540, cy: lerp(1050, 985, k), s: lerp(1.05, 1.7, k) }, {
      jenna: {
        eyes: sip ? 'squint' : 'normal', mouth: sip ? 'default' : 'smirk', browAngle: sip ? 1 : 0, look: { x: sip ? 0 : 0.2, y: 0.1 },
        armR: { target: [lerp(640, 585, lift), lerp(1098, 1020, lift)], bend: -1 },
      },
      jennaProp: (r) => icedCoffee(g, r.armR[0] - 4, r.armR[1] + 34, 92),
    });
  });
  // 2. Monday, 10 a.m. The calendar.
  shot(T.cal, T.dead, (g, t) => {
    g.setTransform(1, 0, 0, 1, 0, 0);
    const z = 1 + 0.05 * seg(t, T.cal, T.dead);
    calInsertZoomed(g, t, z);
  });
  function calInsertZoomed(g, t, z) {
    g.save(); g.setTransform(z, 0, 0, z, 540 - 540 * z, 960 - 960 * z);
    const tr = g.getTransform();
    // calInsert resets the transform, so apply zoom by wrapping its draw calls
    const origSet = g.setTransform.bind(g);
    g.setTransform = (a, b, c, d, e, f) => { if (a === 1 && b === 0 && c === 0 && d === 1 && e === 0 && f === 0) origSet(tr); else origSet(a, b, c, d, e, f); };
    try { calInsert(g, t); } finally { g.setTransform = origSet; }
    g.restore();
  }
  // 3. Jenna's dead stare at the monitor
  shot(T.dead, T.mail, (g, t) => {
    const k = ease(seg(t, T.dead, T.mail));
    deskShot(g, t, { cx: 540, cy: 975, s: lerp(2.1, 2.35, k) }, {
      jenna: { eyes: 'droopy', mouth: 'default', look: { x: -0.5, y: 0.1 }, tilt: 0.05, armR: { target: [628, 1098], bend: -1 } },
      jennaProp: (r) => icedCoffee(g, r.armR[0] - 4, r.armR[1] + 34, 92),
      screen: () => { g.save(); g.globalCompositeOperation = 'soft-light'; g.fillStyle = 'rgba(120,170,255,0.35)'; g.fillRect(0, 0, W, H); g.restore(); },
    });
  });
  // 4. Email to the work bestie
  shot(T.mail, T.btn, (g, t) => emailInsert(g, t));
  // 5. Reply All
  shot(T.btn, T.desk, (g, t) => buttonInsert(g, t));
  // 6. Pop. Gary.
  shot(T.desk, T.mkt - 0.15, (g, t) => {
    const sh = shake(t, T.gary, 0.3, 10);
    const k = ease(seg(t, T.desk, T.mkt));
    const surprised = t > T.gary;
    deskShot(g, t, { cx: lerp(560, 600, k), cy: 975, s: lerp(1.55, 1.7, k), sx: sh[0], sy: sh[1] }, {
      jenna: { eyes: surprised ? 'wide' : 'normal', mouth: surprised ? (t < 27.5 ? 'O' : 'worried') : 'smirk', look: { x: surprised ? 0.9 : 0, y: 0 }, browRaise: surprised ? 1 : 0, tilt: surprised ? 0.06 : 0 },
    });
  });
  // 7. Pop, pop: marketing, legal, the intern
  shot(T.mkt - 0.15, T.crowd, (g, t) => {
    const sh = shake(t, T.mkt, 0.25, 8), sh2 = shake(t, T.legal, 0.25, 8), sh3 = shake(t, T.intern, 0.3, 10);
    const toIntern = ease(seg(t, T.intern - 0.3, T.intern + 0.4));
    const c = { cx: lerp(560, 470, toIntern), cy: lerp(980, 1080, toIntern), s: lerp(1.2, 1.05, toIntern), sx: sh[0] + sh2[0] + sh3[0], sy: sh[1] + sh2[1] + sh3[1] };
    const lookAt = t > T.intern ? -0.9 : t > T.legal ? 0.9 : -0.8;
    deskShot(g, t, c, { jenna: { eyes: 'wide', mouth: t > T.intern ? 'frown' : 'O', look: { x: lookAt, y: 0 }, browRaise: 1 } });
  });
  // 8. 240 people. One cubicle.
  shot(T.crowd, T.elev, (g, t) => {
    const out = ease(seg(t, T.crowd, T.cube));
    const inn = ease(seg(t, T.zero - 0.2, T.zero + 0.8));
    const c = { cx: 540, cy: lerp(lerp(1080, 1040, out), 990, inn), s: lerp(lerp(1.05, 1.0, out), 1.7, inn) };
    const sh = shake(t, T.cube, 2.5, 5 * squeezeAmt(t));
    c.sx = sh[0]; c.sy = sh[1];
    const q = squeezeAmt(t);
    deskShot(g, t, c, {
      jenna: { eyes: q > 0.5 ? 'wide' : 'normal', mouth: q > 0.5 ? 'worried' : 'o', sweat: q, sweatT: t, look: { x: Math.sin(t * 3) * 0.8, y: 0 }, tilt: Math.sin(t * 6) * 0.05 * q,
        armL: { target: [lerp(455, 470, q), lerp(1098, 1030, q)], bend: 1 }, armR: { target: [lerp(628, 610, q), lerp(1098, 1030, q)], bend: -1 } },
      screen: () => counter(g, t, lerp(4, 240, ease(seg(t, T.many, T.many + 1.8))), sm(t, T.many, T.many + 0.3) * (1 - sm(t, T.zero - 0.3, T.zero))),
    });
  });
  // 9. Ding. The CEO.
  shot(T.elev, T.silence, (g, t) => elevShot(g, t));
  // 10. Silence.
  shot(T.silence, T.stapler, (g, t) => {
    deskShot(g, t, { cx: 540, cy: 1000, s: lerp(1.0, 1.12, seg(t, T.silence, T.stapler)) }, {
      jenna: { eyes: 'wide', mouth: 'default', look: { x: 0, y: 0 }, sweat: 1, sweatT: t },
      exclude: (m) => m.d < 1.6 && m.X > 0.9,
    });
  });
  // 11. Somebody drops a stapler.
  shot(T.stapler, T.ceo, (g, t) => { const sh = stapler(g, t); if (sh[0] || sh[1]) { const im = g.getImageData(0, 0, W, H); g.putImageData(im, Math.round(sh[0]), Math.round(sh[1])); } });
  // 12. The CEO looks at Jenna. "Agreed."
  const CEO_DESK = deskPos(0.6, 1.85);
  shot(T.ceo, T.cancel, (g, t) => {
    const k = ease(seg(t, T.ceo, T.agreed));
    const agreed = t > T.agreed;
    const c = { cx: lerp(680, 700, k), cy: lerp(1000, 985, k), s: lerp(1.3, agreed ? 1.55 : 1.45, ease(seg(t, T.ceo, T.agreed + 0.3))) };
    const [x, y, h] = CEO_DESK;
    deskShot(g, t, c, {
      jenna: { eyes: 'wide', mouth: agreed ? 'O' : 'worried', look: { x: 0.9, y: -0.2 }, sweat: agreed ? 0 : 1, sweatT: t, browRaise: 1 },
      exclude: (m) => (m.d < 2.5 && m.X > 0.3) || (m.d < 1.6),
      mid: () => ceoAtDesk(),
      onDesk: () => { g.save(); g.beginPath(); g.rect(0, 0, W, 1100); g.clip(); ceoAtDesk(); g.restore(); },
    });
    function ceoAtDesk() {
        const talk = t > 53.36 && t < 55.2 && Math.sin(t * 14) > 0;
        const r = Chars.drawPerson(g, { x, y, h, s: STY.ceo, look: { x: -0.9, y: 0.2 }, eyes: agreed ? 'squint' : 'normal', mouth: agreed ? (talk ? 'o' : 'smirk') : t > 53.36 ? (talk ? 'o' : 'default') : 'default', browAngle: agreed ? -0.5 : 0, browRaise: agreed ? 0.6 : 0,
          armR: { a: 0.25, b: 0.1 },
          armL: { a: -0.25, b: -0.1 }, tilt: agreed ? Math.sin(seg(t, T.agreed, T.agreed + 0.5) * Math.PI * 2) * 0.12 : 0 });
        if (agreed) {
          popFx(g, t, T.agreed, r.head[0] + r.head[2] * 1.4, r.head[1] - r.head[2], h * 0.18);
        }
    }
  });
  // 13. Every meeting. Cancelled. Forever.
  shot(T.cancel, T.cheer, (g, t) => { const sh = cancelInsert(g, t); if (sh[0] || sh[1]) { const im = g.getImageData(0, 0, W, H); g.putImageData(im, Math.round(sh[0]), Math.round(sh[1])); } });
  // 14. The office cheers.
  shot(T.cheer, T.promo, (g, t) => {
    const lift = ease(seg(t, T.legend - 0.4, T.legend + 0.3));
    const c = { cx: 540, cy: lerp(1000, 960, lift), s: lerp(1.0, 1.15, ease(seg(t, T.cheer, T.promo))) };
    deskShot(g, t, c, {
      jenna: { eyes: 'happy', mouth: 'grin', bounce: lift * 260 + Math.abs(Math.sin(t * 8)) * 12, look: { x: 0, y: -0.3 },
        armL: { a: -(Math.PI - 0.5) + Math.sin(t * 9) * 0.2, b: -(Math.PI - 0.3) }, armR: { a: Math.PI - 0.5 - Math.sin(t * 9) * 0.2, b: Math.PI - 0.3 } },
      front: () => {
        if (lift > 0) {
          // hands holding her up
          for (const dx of [-120, -40, 50, 130]) {
            const hx = 540 + dx, hy = 1288 - 131 - lift * 260 + 30;
            g.strokeStyle = INK; g.lineWidth = 9; g.beginPath(); g.moveTo(hx + dx * 0.3, 1200); g.lineTo(hx, hy + 20); g.stroke();
            g.fillStyle = INK; g.beginPath(); g.arc(hx, hy + 14, 13, 0, 7); g.fill();
          }
        }
      },
      screen: () => { g.setTransform(1, 0, 0, 1, 0, 0); confetti(g, t, T.cheer, 140); },
    });
  });
  // 15. Promoted.
  shot(T.promo, T.packed, (g, t) => {
    const k = ease(seg(t, T.promo, T.packed));
    const medal = back(seg(t, T.promo + 0.3, T.promo + 0.7));
    deskShot(g, t, { cx: 540, cy: 990, s: lerp(1.6, 1.85, k) }, {
      jenna: { eyes: 'happy', mouth: 'grin', look: { x: 0, y: 0 }, tilt: -0.05, armL: { target: [450, 1030], bend: 1 } },
      jennaProp: (r) => {
        if (medal <= 0) return;
        const [hx, hy, hr] = r.head;
        const mx = hx + hr * 0.55, my = hy + hr * 2.2;
        g.save(); g.translate(mx, my); g.scale(medal, medal);
        g.fillStyle = '#3c64f0'; g.beginPath(); g.moveTo(-12, -40); g.lineTo(12, -40); g.lineTo(6, -6); g.lineTo(-6, -6); g.closePath(); g.fill();
        g.fillStyle = '#ffcc33'; g.strokeStyle = INK; g.lineWidth = 4; g.beginPath(); g.arc(0, 12, 22, 0, 7); g.fill(); g.stroke();
        g.restore();
        popFx(g, t, T.promo + 0.3, mx, my, 80);
      },
      screen: () => { g.setTransform(1, 0, 0, 1, 0, 0); confetti(g, t, T.cheer, 80); },
    });
  });
  // 16. Her new title: the calendar fills up
  shot(T.packed, T.plate, (g, t) => { packedInsert(g, t); });
  // 17. Head of Meetings
  shot(T.plate, T.end + 0.01, (g, t) => {
    const k = ease(seg(t, T.plate, T.end));
    const pl = back(seg(t, T.plate + 0.05, T.plate + 0.4));
    deskShot(g, t, { cx: 540, cy: 1010, s: lerp(1.9, 2.05, k) }, {
      jenna: { eyes: 'droopy', mouth: 'frown', look: { x: 0, y: 0.2 }, tilt: 0.04 },
      onDesk: () => {
        if (pl <= 0) return;
        g.save(); g.translate(540, 1140); g.scale(pl, pl);
        g.fillStyle = '#5b4636'; g.beginPath(); g.moveTo(-205, 34); g.lineTo(205, 34); g.lineTo(185, -34); g.lineTo(-185, -34); g.closePath(); g.fill();
        g.fillStyle = '#e7c35a'; RR(g, -175, -30, 350, 52, 6); g.fill();
        g.fillStyle = INK; g.font = `900 30px ${FONT}`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('HEAD OF MEETINGS', 0, -3);
        g.restore();
      },
    });
  });

  window.DURATION = T.end;
  window.renderFrame = function (g, t, camOverride) {
    if (!IMG.plate_desk || !IMG.plate_elev || !IMG.fg_desk) { g.fillStyle = '#000'; g.fillRect(0, 0, W, H); return; }
    const s = shots.find((s) => t >= s.a && t < s.b) || shots[shots.length - 1];
    g.save(); g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.globalCompositeOperation = 'source-over'; g.filter = 'none';
    g.fillStyle = '#000'; g.fillRect(0, 0, W, H);
    window.CAM_OVERRIDE = camOverride || null;
    s.fn(g, t);
    g.restore();
  };
})();
