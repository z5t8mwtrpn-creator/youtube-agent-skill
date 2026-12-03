// "The Paint That Makes Things Real" — 30 s, 9:16, rendered entirely in code.
// Flat 2D characters composited into a shaded pseudo-3D alley.
// Exposes renderFrame(ctx, t) where t is seconds (0–30) and ctx is a 1080x1920 canvas.

(function () {
  const W = 1080, H = 1920;

  // ---------- helpers ----------
  const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
  const lerp = (a, b, t) => a + (b - a) * t;
  const sm = (t) => { t = clamp(t); return t * t * (3 - 2 * t); };
  const seg = (t, a, b) => sm((t - a) / (b - a));
  const lin = (t, a, b) => clamp((t - a) / (b - a));
  const bump = (t, a, b) => { const u = lin(t, a, b); return Math.sin(u * Math.PI); };
  function rng(seed) { let s = seed >>> 0; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; }
  const INK = '#1b1714';

  // ---------- world layout (wide-shot world coordinates) ----------
  const VP = { x: 540, y: 1010 };
  const WALL = { l: 80, r: 1000, t: 150, b: 1360 };
  const DOOR = { x: 290, y: 840, w: 280, h: 520 };
  const KNOB = { x: DOOR.x + DOOR.w - 38, y: DOOR.y + 300 };
  const MURAL = { x: 618, y: 700, w: 350, h: 520 };
  const DUMP = { x: 780, y: 1330, w: 280, h: 230 };
  const STOOL = { x: 120, top: 1440, base: 1560 };
  const CAN = { x: 120, top: 1396, bot: 1440, r: 36 };

  // ---------- static layers (prerendered once) ----------
  let wallImg = null, floorImg = null;
  const SS = 2; // supersampling for static layers

  function makeCanvas(w, h) {
    const c = document.createElement('canvas'); c.width = w; c.height = h; return c;
  }

  function buildWall() {
    const c = makeCanvas(W * SS, H * SS), g = c.getContext('2d');
    g.scale(SS, SS);
    const R = rng(7);
    g.fillStyle = '#c9a58c'; // mortar
    g.fillRect(0, 0, W, H);
    const bh = 38, bw = 92;
    for (let row = 0, y = WALL.t - 20; y < WALL.b + 10; row++, y += bh) {
      const off = (row % 2) * bw / 2;
      for (let x = WALL.l - bw + off; x < WALL.r + bw; x += bw) {
        const v = R();
        const base = v < 0.33 ? [178, 84, 52] : v < 0.66 ? [192, 96, 60] : [165, 76, 50];
        const j = (R() - 0.5) * 22;
        const col = `rgb(${base[0] + j | 0},${base[1] + j * 0.6 | 0},${base[2] + j * 0.4 | 0})`;
        const bx = x + 3, by = y + 3, w = bw - 6, h = bh - 6;
        g.fillStyle = col;
        roundRect(g, bx, by, w, h, 4); g.fill();
        // dimensional bevel: lit top-right, shaded bottom-left
        g.fillStyle = 'rgba(255,220,180,0.18)'; g.fillRect(bx + 2, by, w - 4, 4);
        g.fillStyle = 'rgba(70,20,5,0.22)'; g.fillRect(bx + 2, by + h - 5, w - 4, 5);
        // speckle texture
        for (let k = 0; k < 14; k++) {
          g.fillStyle = R() < 0.5 ? 'rgba(90,30,10,0.18)' : 'rgba(255,200,160,0.12)';
          g.fillRect(bx + R() * w, by + R() * h, 2 + R() * 3, 2 + R() * 2);
        }
      }
    }
    // window, upper right
    const wx = 690, wy = 300, ww = 200, wh = 230;
    g.fillStyle = '#7d3a25'; g.fillRect(wx - 16, wy - 16, ww + 32, wh + 32);
    const wg = g.createLinearGradient(wx, wy, wx + ww, wy + wh);
    wg.addColorStop(0, '#2c4a5c'); wg.addColorStop(1, '#6fa3b8');
    g.fillStyle = wg; g.fillRect(wx, wy, ww, wh);
    g.fillStyle = 'rgba(255,255,255,0.25)';
    g.beginPath(); g.moveTo(wx + 120, wy); g.lineTo(wx + 170, wy); g.lineTo(wx + 60, wy + wh); g.lineTo(wx + 10, wy + wh); g.fill();
    g.fillStyle = '#4b2416'; g.fillRect(wx + ww / 2 - 6, wy, 12, wh); g.fillRect(wx, wy + wh / 2 - 6, ww, 12);
    // sill (3D slab)
    g.fillStyle = '#e3cdb3'; g.fillRect(wx - 26, wy + wh + 16, ww + 52, 18);
    g.fillStyle = '#a88d72'; g.fillRect(wx - 26, wy + wh + 34, ww + 52, 10);
    // drainpipe on the right edge of the wall
    const pg = g.createLinearGradient(965, 0, 990, 0);
    pg.addColorStop(0, '#3d4447'); pg.addColorStop(0.6, '#9aa5a8'); pg.addColorStop(1, '#5d676a');
    g.fillStyle = pg; g.fillRect(965, WALL.t, 24, WALL.b - WALL.t);
    for (let y = WALL.t + 80; y < WALL.b; y += 260) { g.fillStyle = '#2d3335'; g.fillRect(960, y, 34, 10); }
    wallImg = c;
  }

  const FX = -300, FW = 1700, FY = 1360, FH = 1140;
  function buildFloor() {
    const c = makeCanvas(FW * SS, FH * SS), g = c.getContext('2d');
    g.scale(SS, SS); g.translate(-FX, -FY);
    const R = rng(11);
    g.fillStyle = '#4a4440'; g.fillRect(FX, FY, FW, FH);
    let y = WALL.b, row = 0;
    while (y < FY + FH) {
      const rh = 12 + (y - WALL.b) * 0.1;
      // stones narrow towards the vanishing point
      const sw = rh * 1.9;
      const off = (row % 2) * sw * 0.5;
      for (let x = FX - sw + off; x < FX + FW + sw; x += sw) {
        const v = 120 + R() * 40 | 0;
        g.fillStyle = `rgb(${v},${v - 6},${v - 12})`;
        roundRect(g, x + 2, y + 2, sw - 4, rh - 3, Math.min(8, rh * 0.35)); g.fill();
        g.fillStyle = 'rgba(255,230,200,0.14)'; g.fillRect(x + 5, y + 3, sw - 10, Math.max(2, rh * 0.18));
        g.fillStyle = 'rgba(30,20,15,0.2)'; g.fillRect(x + 5, y + rh - 5, sw - 10, Math.max(2, rh * 0.12));
      }
      y += rh; row++;
    }
    // warm light from the right, shade on the left
    const lg = g.createLinearGradient(0, 0, W, 0);
    lg.addColorStop(0, 'rgba(20,10,30,0.32)'); lg.addColorStop(0.55, 'rgba(0,0,0,0)'); lg.addColorStop(1, 'rgba(255,190,110,0.18)');
    g.fillStyle = lg; g.fillRect(FX, FY, FW, FH);
    const dg = g.createLinearGradient(0, WALL.b, 0, H);
    dg.addColorStop(0, 'rgba(30,15,10,0.35)'); dg.addColorStop(0.3, 'rgba(0,0,0,0)');
    g.fillStyle = dg; g.fillRect(FX, FY, FW, FH);
    floorImg = c;
  }

  function roundRect(g, x, y, w, h, r) {
    r = Math.min(r, w / 2, h / 2);
    g.beginPath();
    g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r);
    g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath();
  }

  function archPath(g, x, y, w, h) {
    const r = w / 2;
    g.beginPath(); g.moveTo(x, y + h); g.lineTo(x, y + r); g.arc(x + r, y + r, r, Math.PI, 0); g.lineTo(x + w, y + h); g.closePath();
  }

  // point along the arch outline (u in 0..1), used for painting
  function archPoint(u) {
    const r = DOOR.w / 2, side = DOOR.h - r;
    const arc = Math.PI * r, total = side * 2 + arc;
    let d = u * total;
    if (d < side) return { x: DOOR.x, y: DOOR.y + DOOR.h - d };
    d -= side;
    if (d < arc) { const a = Math.PI + d / r; return { x: DOOR.x + r + Math.cos(a) * r, y: DOOR.y + r + Math.sin(a) * r }; }
    d -= arc;
    return { x: DOOR.x + DOOR.w, y: DOOR.y + r + d };
  }

  function mortarOverlay(g, alpha) {
    g.strokeStyle = `rgba(20,40,40,${alpha})`; g.lineWidth = 4;
    const bh = 38, bw = 92;
    for (let row = 0, y = WALL.t - 20; y < WALL.b + 10; row++, y += bh) {
      g.beginPath(); g.moveTo(0, y + 1.5); g.lineTo(W, y + 1.5); g.stroke();
      const off = (row % 2) * bw / 2;
      for (let x = WALL.l - bw + off; x < WALL.r + bw; x += bw) { g.beginPath(); g.moveTo(x + 1.5, y); g.lineTo(x + 1.5, y + bh); g.stroke(); }
    }
  }

  // ---------- environment pieces ----------
  function drawSkyAndWalls(g) {
    const sg = g.createLinearGradient(0, 0, 0, WALL.t + 40);
    sg.addColorStop(0, '#f6b26b'); sg.addColorStop(1, '#ffd9a0');
    g.fillStyle = sg; g.fillRect(-400, -400, W + 800, WALL.t + 440);
    g.drawImage(wallImg, 0, 0, W, H);
  }

  function drawWallLighting(g) {
    g.save();
    g.beginPath(); g.rect(WALL.l, WALL.t, WALL.r - WALL.l, WALL.b - WALL.t); g.clip();
    // shadow of the opposite building, diagonal across the upper-left
    g.fillStyle = 'rgba(60,20,40,0.30)';
    g.beginPath(); g.moveTo(WALL.l, WALL.t); g.lineTo(WALL.r, WALL.t); g.lineTo(WALL.r, WALL.t + 90); g.lineTo(WALL.l, WALL.t + 640); g.closePath(); g.fill();
    const lg = g.createLinearGradient(WALL.l, 0, WALL.r, 0);
    lg.addColorStop(0, 'rgba(40,10,20,0.28)'); lg.addColorStop(0.5, 'rgba(0,0,0,0)'); lg.addColorStop(1, 'rgba(255,200,120,0.16)');
    g.fillStyle = lg; g.fillRect(WALL.l, WALL.t, WALL.r - WALL.l, WALL.b - WALL.t);
    // ambient occlusion near the ground
    const ag = g.createLinearGradient(0, WALL.b - 120, 0, WALL.b);
    ag.addColorStop(0, 'rgba(0,0,0,0)'); ag.addColorStop(1, 'rgba(40,15,5,0.35)');
    g.fillStyle = ag; g.fillRect(WALL.l, WALL.b - 120, WALL.r - WALL.l, 120);
    g.restore();
  }

  function drawSideWalls(g) {
    const yl = (x, y0) => y0 + (x - WALL.l) * (y0 - VP.y) / (WALL.l - VP.x);
    // left wall (lit by the low sun from the right)
    g.fillStyle = '#b8694a';
    g.beginPath(); g.moveTo(-300, yl(-300, WALL.t)); g.lineTo(WALL.l, WALL.t); g.lineTo(WALL.l, WALL.b); g.lineTo(-300, yl(-300, WALL.b)); g.closePath(); g.fill();
    g.fillStyle = 'rgba(255,190,120,0.18)'; g.fill();
    // right wall (in shade)
    const yr = (x, y0) => y0 + (x - WALL.r) * (y0 - VP.y) / (WALL.r - VP.x);
    g.fillStyle = '#7c3a2a';
    g.beginPath(); g.moveTo(WALL.r, WALL.t); g.lineTo(1400, yr(1400, WALL.t)); g.lineTo(1400, yr(1400, WALL.b)); g.lineTo(WALL.r, WALL.b); g.closePath(); g.fill();
    // fire escape (black iron, upper left)
    g.strokeStyle = '#141414'; g.fillStyle = '#1e1e1e'; g.lineWidth = 6;
    for (const py of [380, 760]) {
      g.beginPath(); g.moveTo(-40, py + 40); g.lineTo(WALL.l, py); g.lineTo(WALL.l + 150, py + 8); g.lineTo(20, py + 70); g.closePath(); g.fill();
      g.beginPath();
      for (let k = 0; k <= 6; k++) { const x = lerp(WALL.l + 150, 20, k / 6), y = lerp(py + 8, py + 70, k / 6); g.moveTo(x, y); g.lineTo(x, y - 90); }
      g.moveTo(WALL.l + 150, py - 82); g.lineTo(20, py - 20); g.stroke();
    }
    g.lineWidth = 5; g.beginPath(); g.moveTo(140, 400); g.lineTo(110, 760); g.moveTo(175, 405); g.lineTo(145, 765);
    for (let k = 1; k < 9; k++) { const u = k / 9; g.moveTo(lerp(140, 110, u), lerp(400, 760, u)); g.lineTo(lerp(175, 145, u), lerp(405, 765, u)); }
    g.stroke();
  }

  function drawFloor(g, open, real) {
    g.save();
    g.beginPath(); g.moveTo(WALL.l, WALL.b); g.lineTo(WALL.r, WALL.b); g.lineTo(1400, 1664); g.lineTo(1400, FY + FH); g.lineTo(-300, FY + FH); g.lineTo(-300, 1649); g.closePath(); g.clip();
    g.drawImage(floorImg, FX, FY, FW, FH);
    g.restore();
    // puddle reflecting the warm sky
    g.save();
    g.beginPath(); g.ellipse(700, 1740, 130, 26, 0, 0, Math.PI * 2);
    const pg = g.createLinearGradient(570, 0, 830, 0);
    pg.addColorStop(0, 'rgba(120,140,170,0.55)'); pg.addColorStop(0.7, 'rgba(255,215,160,0.65)'); pg.addColorStop(1, 'rgba(150,160,180,0.5)');
    g.fillStyle = pg; g.fill();
    g.strokeStyle = 'rgba(255,255,255,0.35)'; g.lineWidth = 3; g.beginPath(); g.ellipse(720, 1735, 70, 8, 0, Math.PI * 1.1, Math.PI * 1.7); g.stroke();
    g.restore();
    // light spilling from the open door
    if (open > 0 && real > 0.5) {
      const a = clamp(open * 3) * 0.55;
      g.save(); g.globalCompositeOperation = 'lighter';
      const lg = g.createLinearGradient(0, WALL.b, 0, H);
      lg.addColorStop(0, `rgba(255,225,150,${a})`); lg.addColorStop(1, 'rgba(255,200,120,0)');
      const spread = lerp(0.15, 1, clamp(open));
      const dx = DOOR.x + DOOR.w * (1 - spread) * 0.5;
      g.fillStyle = lg;
      g.beginPath(); g.moveTo(DOOR.x + DOOR.w - DOOR.w * spread, WALL.b); g.lineTo(DOOR.x + DOOR.w, WALL.b);
      g.lineTo(DOOR.x + DOOR.w + 260 * spread, H); g.lineTo(dx - 260 * spread - 60, H); g.closePath(); g.fill();
      g.restore();
    }
  }

  function drawDumpster(g) {
    const { x, y, w, h } = DUMP;
    // long shadow to the left
    g.fillStyle = 'rgba(40,15,5,0.35)';
    g.beginPath(); g.moveTo(x, y + h); g.lineTo(x + w, y + h); g.lineTo(x + w - 200, y + h + 40); g.lineTo(x - 260, y + h + 40); g.closePath(); g.fill();
    // left side face (in shade)
    g.fillStyle = '#16402c';
    g.beginPath(); g.moveTo(x, y); g.lineTo(x + 24, y - 34); g.lineTo(x + 24, y + h - 40); g.lineTo(x, y + h); g.closePath(); g.fill();
    // lid (top face)
    const tg = g.createLinearGradient(x, y - 40, x + w, y);
    tg.addColorStop(0, '#1d5236'); tg.addColorStop(1, '#3f8a5c');
    g.fillStyle = tg;
    g.beginPath(); g.moveTo(x - 8, y); g.lineTo(x + 20, y - 40); g.lineTo(x + w - 10, y - 40); g.lineTo(x + w + 10, y); g.closePath(); g.fill();
    g.fillStyle = 'rgba(255,240,200,0.25)'; g.fillRect(x - 8, y - 4, w + 18, 6);
    // front face
    const fg = g.createLinearGradient(x, 0, x + w, 0);
    fg.addColorStop(0, '#1f5a3a'); fg.addColorStop(1, '#2f7a4e');
    g.fillStyle = fg; g.fillRect(x, y, w, h);
    for (let k = 1; k < 7; k++) { const rx = x + k * w / 7; g.fillStyle = 'rgba(0,0,0,0.22)'; g.fillRect(rx - 4, y + 18, 5, h - 36); g.fillStyle = 'rgba(255,255,255,0.12)'; g.fillRect(rx + 1, y + 18, 3, h - 36); }
    g.fillStyle = 'rgba(0,0,0,0.25)'; g.fillRect(x, y + h - 22, w, 22);
    // wheels
    g.fillStyle = '#111'; for (const wx of [x + 30, x + w - 30]) { g.beginPath(); g.arc(wx, y + h + 4, 13, 0, Math.PI * 2); g.fill(); }
  }

  function drawStool(g) {
    const x = STOOL.x;
    g.fillStyle = 'rgba(40,15,5,0.35)';
    g.beginPath(); g.ellipse(x - 90, STOOL.base + 4, 140, 14, 0, 0, Math.PI * 2); g.fill();
    // legs
    g.fillStyle = '#7a4a24';
    for (const lx of [x - 55, x + 45]) g.fillRect(lx, STOOL.top + 14, 12, STOOL.base - STOOL.top - 14);
    g.fillStyle = '#5a3418'; for (const lx of [x - 40, x + 30]) g.fillRect(lx, STOOL.top + 10, 9, STOOL.base - STOOL.top - 30);
    g.fillStyle = '#6b3f1d'; g.fillRect(x - 50, STOOL.top + 70, 100, 8);
    // seat top + front edge
    g.fillStyle = '#c98b4f';
    g.beginPath(); g.moveTo(x - 66, STOOL.top); g.lineTo(x - 54, STOOL.top - 14); g.lineTo(x + 70, STOOL.top - 14); g.lineTo(x + 66, STOOL.top); g.closePath(); g.fill();
    const eg = g.createLinearGradient(x - 66, 0, x + 66, 0); eg.addColorStop(0, '#8a5228'); eg.addColorStop(1, '#b8783f');
    g.fillStyle = eg; g.fillRect(x - 66, STOOL.top, 132, 16);
  }

  function drawCan(g, t) {
    const { x, top, bot, r } = CAN;
    const mg = g.createLinearGradient(x - r, 0, x + r, 0);
    mg.addColorStop(0, '#5f666b'); mg.addColorStop(0.35, '#8f989e'); mg.addColorStop(0.75, '#e4ebee'); mg.addColorStop(1, '#a7b0b5');
    g.fillStyle = mg;
    g.beginPath(); g.moveTo(x - r, top); g.lineTo(x - r, bot); g.ellipse(x, bot, r, 9, 0, Math.PI, 0, true); g.lineTo(x + r, top); g.closePath(); g.fill();
    // dent
    g.strokeStyle = 'rgba(40,40,40,0.4)'; g.lineWidth = 3; g.beginPath(); g.arc(x - 12, top + 26, 9, 0.3, 2.4); g.stroke();
    // rim
    g.fillStyle = '#c9d0d4'; g.beginPath(); g.ellipse(x, top, r, 10, 0, 0, Math.PI * 2); g.fill();
    // paint surface
    g.fillStyle = '#19b9b0'; g.beginPath(); g.ellipse(x, top + 1, r - 5, 7, 0, 0, Math.PI * 2); g.fill();
    // sparkle
    const R = rng(Math.floor(t * 8) + 3);
    for (let k = 0; k < 5; k++) {
      const a = R() * Math.PI * 2, d = R();
      const sx = x + Math.cos(a) * (r - 10) * d, sy = top + 1 + Math.sin(a) * 5 * d;
      g.fillStyle = `rgba(220,255,250,${0.5 + R() * 0.5})`;
      sparkle(g, sx, sy, 3 + R() * 4);
    }
    // paint drip on the side
    g.fillStyle = '#19b9b0'; roundRect(g, x + 16, top + 2, 7, 18, 3.5); g.fill();
  }

  function sparkle(g, x, y, s) {
    g.beginPath(); g.moveTo(x, y - s); g.lineTo(x + s * 0.3, y - s * 0.3); g.lineTo(x + s, y); g.lineTo(x + s * 0.3, y + s * 0.3);
    g.lineTo(x, y + s); g.lineTo(x - s * 0.3, y + s * 0.3); g.lineTo(x - s, y); g.lineTo(x - s * 0.3, y - s * 0.3); g.closePath(); g.fill();
  }

  function drawBrush(g, hx, hy, tx, ty, drop) {
    // handle from (hx,hy) towards tip (tx,ty)
    const dx = tx - hx, dy = ty - hy, L = Math.hypot(dx, dy) || 1, ux = dx / L, uy = dy / L, nx = -uy, ny = ux;
    const mid = 0.62;
    g.strokeStyle = '#9a6332'; g.lineWidth = 9; g.lineCap = 'round';
    g.beginPath(); g.moveTo(hx - ux * 18, hy - uy * 18); g.lineTo(hx + dx * mid, hy + dy * mid); g.stroke();
    // ferrule
    g.strokeStyle = '#b8c0c4'; g.lineWidth = 15; g.lineCap = 'butt';
    g.beginPath(); g.moveTo(hx + dx * mid, hy + dy * mid); g.lineTo(hx + dx * 0.74, hy + dy * 0.74); g.stroke();
    // bristles, wide and flat
    g.fillStyle = '#19b9b0';
    const bx = hx + dx * 0.74, by = hy + dy * 0.74;
    g.beginPath(); g.moveTo(bx + nx * 10, by + ny * 10); g.lineTo(tx + nx * 13, ty + ny * 13); g.lineTo(tx - nx * 13, ty - ny * 13); g.lineTo(bx - nx * 10, by - ny * 10); g.closePath(); g.fill();
    g.lineCap = 'round';
    if (drop) { g.fillStyle = '#19b9b0'; g.beginPath(); g.arc(tx + ux * 8, ty + uy * 8, 7, 0, Math.PI * 2); g.fill(); }
  }

  // ---------- beach world (real 3D-ish, or flat painted for the mural) ----------
  function drawBeach(g, x, y, w, h, t, painted) {
    const hz = y + h * 0.42;
    if (painted) {
      g.fillStyle = '#8fd6f2'; g.fillRect(x, y, w, hz - y);
      g.fillStyle = '#ffe38a'; g.beginPath(); g.arc(x + w * 0.78, y + h * 0.14, w * 0.09, 0, Math.PI * 2); g.fill();
      g.fillStyle = '#1fb4c4'; g.fillRect(x, hz, w, h * 0.16);
      g.strokeStyle = '#e9fbff'; g.lineWidth = 5;
      for (let k = 0; k < 3; k++) { g.beginPath(); const yy = hz + 18 + k * 22; for (let xx = x; xx <= x + w; xx += 30) g.lineTo(xx, yy + Math.sin(xx * 0.08 + k) * 4); g.stroke(); }
      g.fillStyle = '#f6e2b3'; g.fillRect(x, hz + h * 0.16, w, h);
      // flat lighthouse
      const lx = x + w * 0.8, lb = hz + 10, lt = y + h * 0.2, bw0 = w * 0.07, bw1 = w * 0.05;
      g.fillStyle = '#ffffff';
      g.beginPath(); g.moveTo(lx - bw0, lb); g.lineTo(lx - bw1, lt); g.lineTo(lx + bw1, lt); g.lineTo(lx + bw0, lb); g.closePath(); g.fill();
      g.save(); g.clip(); g.fillStyle = '#f49ab0';
      for (let yy = lt + 18; yy < lb; yy += 42) g.fillRect(lx - bw0, yy, bw0 * 2, 20);
      g.restore();
      g.fillStyle = '#e5484d'; g.beginPath(); g.moveTo(lx - bw1 - 6, lt); g.lineTo(lx, lt - 30); g.lineTo(lx + bw1 + 6, lt); g.closePath(); g.fill();
      return;
    }
    const sg = g.createLinearGradient(0, y, 0, hz);
    sg.addColorStop(0, '#4fb0ec'); sg.addColorStop(1, '#d6f1ff');
    g.fillStyle = sg; g.fillRect(x, y, w, hz - y);
    const sun = g.createRadialGradient(x + w * 0.72, y + h * 0.16, 2, x + w * 0.72, y + h * 0.16, w * 0.35);
    sun.addColorStop(0, 'rgba(255,255,230,1)'); sun.addColorStop(0.18, 'rgba(255,246,190,0.9)'); sun.addColorStop(1, 'rgba(255,240,190,0)');
    g.fillStyle = sun; g.fillRect(x, y, w, hz - y);
    // soft clouds
    g.fillStyle = 'rgba(255,255,255,0.85)';
    for (const [cx, cy, s] of [[0.25, 0.12, 1], [0.5, 0.25, 0.7]]) {
      const px = x + w * cx + Math.sin(t * 0.3) * 6, py = y + h * cy;
      g.beginPath(); g.ellipse(px, py, 40 * s, 14 * s, 0, 0, Math.PI * 2); g.ellipse(px + 26 * s, py - 8 * s, 26 * s, 14 * s, 0, 0, Math.PI * 2); g.fill();
    }
    const seaH = h * 0.16;
    const wg = g.createLinearGradient(0, hz, 0, hz + seaH);
    wg.addColorStop(0, '#0f7fa0'); wg.addColorStop(1, '#3fd3c8');
    g.fillStyle = wg; g.fillRect(x, hz, w, seaH);
    g.strokeStyle = 'rgba(255,255,255,0.75)'; g.lineWidth = 3;
    for (let k = 0; k < 4; k++) {
      const yy = hz + 8 + k * seaH / 4.2, ph = t * 1.6 + k;
      g.beginPath(); for (let xx = x; xx <= x + w; xx += 12) g.lineTo(xx, yy + Math.sin(xx * 0.06 + ph) * (2 + k)); g.stroke();
    }
    // foam line + sand
    const sy = hz + seaH;
    const sandG = g.createLinearGradient(0, sy, 0, y + h);
    sandG.addColorStop(0, '#f2dcaa'); sandG.addColorStop(1, '#fff3d6');
    g.fillStyle = sandG; g.fillRect(x, sy, w, y + h - sy);
    g.fillStyle = 'rgba(255,255,255,0.9)';
    g.beginPath(); g.moveTo(x, sy); for (let xx = x; xx <= x + w; xx += 10) g.lineTo(xx, sy + 5 + Math.sin(xx * 0.05 + t * 2) * 4); g.lineTo(x + w, sy); g.closePath(); g.fill();
    g.fillStyle = 'rgba(200,160,100,0.25)';
    g.beginPath(); g.ellipse(x + w * 0.3, sy + h * 0.3, w * 0.5, 18, 0, 0, Math.PI * 2); g.fill();
    // 3D lighthouse
    const lx = x + w * 0.8, lb = hz + 14, lt = y + h * 0.17, bw0 = w * 0.075, bw1 = w * 0.052;
    g.save();
    g.beginPath(); g.moveTo(lx - bw0, lb); g.lineTo(lx - bw1, lt); g.lineTo(lx + bw1, lt); g.lineTo(lx + bw0, lb); g.closePath(); g.clip();
    g.fillStyle = '#fff6f2'; g.fillRect(lx - bw0, lt, bw0 * 2, lb - lt);
    g.fillStyle = '#f28aa6'; for (let yy = lt + 16; yy < lb; yy += 38) g.fillRect(lx - bw0, yy, bw0 * 2, 18);
    const cg = g.createLinearGradient(lx - bw0, 0, lx + bw0, 0);
    cg.addColorStop(0, 'rgba(255,255,255,0.35)'); cg.addColorStop(0.45, 'rgba(0,0,0,0)'); cg.addColorStop(1, 'rgba(90,40,60,0.38)');
    g.fillStyle = cg; g.fillRect(lx - bw0, lt, bw0 * 2, lb - lt);
    g.restore();
    g.fillStyle = '#3a3a44'; g.fillRect(lx - bw1 - 6, lt - 6, bw1 * 2 + 12, 8);
    g.fillStyle = '#fff2a8'; g.fillRect(lx - bw1 + 4, lt - 26, bw1 * 2 - 8, 20);
    const rg = g.createLinearGradient(lx - bw1, 0, lx + bw1, 0); rg.addColorStop(0, '#ff7a6e'); rg.addColorStop(1, '#b62f3b');
    g.fillStyle = rg; g.beginPath(); g.moveTo(lx - bw1 - 4, lt - 26); g.quadraticCurveTo(lx, lt - 58, lx + bw1 + 4, lt - 26); g.closePath(); g.fill();
    g.fillStyle = 'rgba(80,60,40,0.25)'; g.beginPath(); g.ellipse(lx - 30, lb + 3, 40, 5, 0, 0, Math.PI * 2); g.fill();
  }

  // ---------- door ----------
  function drawDoor(g, d, t, artistInside) {
    const { x, y, w, h } = DOOR;
    if (d.paint <= 0 && d.real <= 0) return;
    // real door: frame, recess, opening
    if (d.real > 0) {
      g.save(); g.globalAlpha = d.real;
      // stone frame
      g.lineWidth = 26; g.strokeStyle = '#d8c2a2'; archPath(g, x - 13, y - 13, w + 26, h + 13); g.stroke();
      g.lineWidth = 6; g.strokeStyle = 'rgba(90,50,30,0.5)'; archPath(g, x - 26, y - 26, w + 52, h + 26); g.stroke();
      // opening
      archPath(g, x, y, w, h);
      g.save(); g.clip();
      if (d.open > 0.001) {
        drawBeach(g, x, y, w, h, t, false);
        // inner glow
        const gl = g.createRadialGradient(x + w / 2, y + h * 0.5, 10, x + w / 2, y + h * 0.5, h * 0.7);
        gl.addColorStop(0, 'rgba(255,250,220,0.25)'); gl.addColorStop(1, 'rgba(255,250,220,0)');
        g.fillStyle = gl; g.fillRect(x, y, w, h);
        if (artistInside) { g.save(); g.globalAlpha = 1; artistInside(g); g.restore(); }
      } else {
        g.fillStyle = '#0d3b3a'; g.fillRect(x, y, w, h);
      }
      // jamb shade on the left (light from the right)
      g.fillStyle = 'rgba(30,10,10,0.35)'; g.fillRect(x, y, 14, h);
      // the panel, hinged on the left
      const th = clamp(d.open) * 1.75, c = Math.cos(th), sn = Math.sin(th);
      const pw = Math.max(2, Math.abs(c) * w);
      g.save();
      g.translate(x, 0); g.scale(pw / w, 1); g.translate(-x, 0);
      archPath(g, x, y, w, h);
      const pg = g.createLinearGradient(x, 0, x + w, 0);
      const dark = 0.5 + 0.5 * c;
      pg.addColorStop(0, `rgb(${18 * dark + 10 | 0},${150 * dark + 30 | 0},${145 * dark + 30 | 0})`);
      pg.addColorStop(1, `rgb(${40 * dark + 20 | 0},${200 * dark + 30 | 0},${190 * dark + 30 | 0})`);
      g.fillStyle = pg; g.fill();
      g.lineWidth = 6; g.strokeStyle = 'rgba(5,60,60,0.6)';
      archPath(g, x + 40, y + 50, w - 80, h * 0.48); g.stroke();
      roundRect(g, x + 40, y + h * 0.66, w - 80, h * 0.26, 6); g.stroke();
      g.strokeStyle = 'rgba(200,255,250,0.35)'; g.lineWidth = 3;
      archPath(g, x + 44, y + 54, w - 88, h * 0.48 - 8); g.stroke();
      g.restore();
      // panel edge thickness
      if (sn > 0.05) { g.fillStyle = '#0b6d68'; g.fillRect(x + pw - 2, y + w / 2, 12 * sn, h - w / 2); }
      // glossy knob on the panel
      if (c > 0.15) {
        const kx = x + (KNOB.x - x) * c, ky = KNOB.y;
        const kr = 18 * Math.max(0.4, c);
        const kg = g.createRadialGradient(kx + 5, ky - 6, 2, kx, ky, kr);
        kg.addColorStop(0, '#fff7c2'); kg.addColorStop(0.4, '#f2b632'); kg.addColorStop(1, '#8a5a10');
        g.fillStyle = kg; g.beginPath(); g.ellipse(kx, ky, kr, 18, 0, 0, Math.PI * 2); g.fill();
      }
      g.restore();
      // light bleeding out around the gap
      if (d.open > 0) {
        g.save(); g.globalCompositeOperation = 'lighter';
        const a = clamp(d.open * 4) * 0.35;
        const gl = g.createRadialGradient(x + w * 0.6, y + h * 0.6, 20, x + w * 0.6, y + h * 0.6, h * 0.9);
        gl.addColorStop(0, `rgba(255,220,150,${a})`); gl.addColorStop(1, 'rgba(255,220,150,0)');
        g.fillStyle = gl; g.fillRect(x - 300, y - 300, w + 600, h + 300);
        g.restore();
      }
      g.restore();
    }
    // flat painted door
    if (d.paint > 0 && d.real < 1) {
      g.save(); g.globalAlpha = 1 - d.real;
      const p = d.paint; // 0..1 outline, 1..2 fill, 2..3 details/knob
      const outline = clamp(p), fill = clamp(p - 1), detail = clamp(p - 2);
      if (fill > 0) {
        g.save(); archPath(g, x, y, w, h); g.clip();
        g.fillStyle = '#1fb5aa';
        g.beginPath(); g.moveTo(x - 10, y - 10);
        const fy = y + fill * (h + 20);
        g.lineTo(x + w + 10, y - 10);
        for (let xx = x + w + 10; xx >= x - 10; xx -= 18) g.lineTo(xx, fy + Math.sin(xx * 0.09) * 9);
        g.closePath(); g.fill();
        g.globalAlpha *= 1; mortarOverlay(g, 0.22);
        g.restore();
      }
      if (outline > 0) {
        g.strokeStyle = '#139a90'; g.lineWidth = 18; g.lineCap = 'round'; g.lineJoin = 'round';
        g.beginPath(); const n = 80;
        for (let k = 0; k <= n * outline; k++) { const pt = archPoint(k / n); if (k === 0) g.moveTo(pt.x, pt.y); else g.lineTo(pt.x, pt.y); }
        g.stroke();
      }
      if (detail > 0) {
        g.globalAlpha = (1 - d.real) * clamp(detail * 2);
        g.strokeStyle = '#0f7f78'; g.lineWidth = 7;
        archPath(g, x + 40, y + 50, w - 80, h * 0.48); g.stroke();
        roundRect(g, x + 40, y + h * 0.66, w - 80, h * 0.26, 6); g.stroke();
        g.globalAlpha = (1 - d.real) * clamp((detail - 0.5) * 3);
        g.fillStyle = '#f2b632'; g.beginPath(); g.arc(KNOB.x, KNOB.y, 17, 0, Math.PI * 2); g.fill();
        // knob turning: a small notch rotating
        g.strokeStyle = '#a9761a'; g.lineWidth = 4;
        const a = d.knob * Math.PI * 1.2 - Math.PI / 2;
        g.beginPath(); g.moveTo(KNOB.x, KNOB.y); g.lineTo(KNOB.x + Math.cos(a) * 13, KNOB.y + Math.sin(a) * 13); g.stroke();
      }
      g.restore();
    }
  }

  // ---------- mural ----------
  function muralShape(g) {
    const { x, y, w, h } = MURAL;
    g.beginPath(); const R = rng(5);
    const pts = [];
    for (let k = 0; k <= 12; k++) pts.push([x + w * k / 12, y + (R() - 0.5) * 12]);
    for (let k = 0; k <= 16; k++) pts.push([x + w + (R() - 0.5) * 12, y + h * k / 16]);
    for (let k = 12; k >= 0; k--) pts.push([x + w * k / 12, y + h + (R() - 0.5) * 12]);
    for (let k = 16; k >= 0; k--) pts.push([x + (R() - 0.5) * 12, y + h * k / 16]);
    pts.forEach((p, i) => i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1])); g.closePath();
  }

  function drawMural(g, m, t) {
    if (m.reveal <= 0) return;
    const { x, y, w, h } = MURAL;
    g.save();
    muralShape(g); g.clip();
    // reveal grows from the center outward
    const rr = m.reveal * Math.hypot(w, h) * 0.6;
    g.beginPath(); g.arc(x + w / 2, y + h * 0.55, rr, 0, Math.PI * 2); g.clip();
    g.globalAlpha = 0.95;
    drawBeach(g, x, y, w, h, t, true);
    // the painted artist, standing on the painted sand, waving
    drawPerson(g, Object.assign({
      kind: 'artist', x: x + w * 0.4, y: y + h * 0.9, h: 250, flat: true,
      look: { x: 0.2, y: 0 }, eyes: 'happy', mouth: 'grin', browRaise: 0.5,
      armR: { a: 2.6 + Math.sin(t * 7) * 0.35, b: 2.9 + Math.sin(t * 7 + 0.6) * 0.5 },
      armL: { a: -0.25, b: -0.1 }, legL: -0.12, legR: 0.12, tails: Math.sin(t * 5) * 0.2,
    }, m.pose || {}));
    g.globalAlpha = 1;
    mortarOverlay(g, 0.28);
    g.restore();
    // shimmer particles during the reveal
    if (m.reveal < 1 || m.shimmer > 0) {
      const R = rng(Math.floor(t * 12));
      const a = m.reveal < 1 ? 1 : m.shimmer;
      for (let k = 0; k < 40; k++) {
        const px = x + R() * w, py = y + R() * h;
        g.fillStyle = R() < 0.5 ? `rgba(255,230,140,${a * 0.9})` : `rgba(160,255,240,${a * 0.9})`;
        sparkle(g, px, py, 4 + R() * 8);
      }
    }
  }

  // ---------- flat 2D person ----------
  // Angles are absolute, measured from straight down, positive towards screen-right.
  const dir = (a) => [Math.sin(a), Math.cos(a)];

  function ik(sx, sy, tx, ty, L1, L2, bend) {
    let dx = tx - sx, dy = ty - sy; let d = Math.hypot(dx, dy) || 0.001;
    const maxd = (L1 + L2) * 0.999;
    let s = 1;
    if (d > maxd) { s = d / maxd; L1 *= s; L2 *= s; }
    const a = Math.atan2(dy, dx);
    const cosA = clamp((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d), -1, 1);
    const ang = a + bend * Math.acos(cosA);
    const ex = sx + Math.cos(ang) * L1, ey = sy + Math.sin(ang) * L1;
    return [ex, ey];
  }

  function drawPerson(g, p) {
    const h = p.h, r = 0.17 * h;
    const boy = p.kind === 'boy';
    const x = p.x, y = p.y - (p.bounce || 0) - (p.tiptoe || 0);
    const hipY = y - 0.33 * h, shY = y - 0.6 * h;
    const tw = boy ? 0.22 * h : 0.17 * h;
    const lw = Math.max(2.5, 0.017 * h), ol = Math.max(2, 0.013 * h);
    const lean = p.lean || 0;
    const rot = (px, py) => { const dx = px - x, dy = py - hipY, c = Math.cos(lean), s = Math.sin(lean); return [x + dx * c - dy * s, hipY + dx * s + dy * c]; };

    // ground shadow (long, to the left)
    if (!p.flat && !p.noShadow) {
      g.fillStyle = 'rgba(40,15,5,0.32)';
      g.beginPath(); g.ellipse(p.x - 0.45 * h, p.y + 2, 0.55 * h, 0.045 * h, -0.03, 0, Math.PI * 2); g.fill();
    }

    g.lineCap = 'round'; g.lineJoin = 'round';
    // legs
    const legLen = 0.33 * h + (p.tiptoe || 0);
    const legs = [[-1, p.legL ?? -0.08], [1, p.legR ?? 0.08]];
    for (const [side, a] of legs) {
      const hx = x + side * tw * 0.22;
      const [kx, ky] = [hx + Math.sin(a) * legLen * 0.5, hipY + Math.cos(a) * legLen * 0.5];
      const a2 = a * 0.6;
      const fx = kx + Math.sin(a2) * legLen * 0.5, fy = ky + Math.cos(a2) * legLen * 0.5;
      g.strokeStyle = INK; g.lineWidth = lw;
      g.beginPath(); g.moveTo(hx, hipY); g.lineTo(kx, ky); g.lineTo(fx, fy); g.stroke();
      g.fillStyle = INK; g.beginPath(); g.ellipse(fx + side * 0.012 * h, fy, 0.034 * h, 0.017 * h, 0, 0, Math.PI * 2); g.fill();
    }

    // upper body, rotated by lean around the hip
    g.save();
    g.translate(x, hipY); g.rotate(lean); g.translate(-x, -hipY);
    if (boy) drawBoyTorso(g, p, x, shY, hipY, tw, h, ol);
    else drawArtistTorso(g, p, x, shY, hipY, tw, h, ol);
    // head
    const hx = x, hy = shY - r * 0.82;
    g.save();
    g.translate(x, shY); g.rotate(p.tilt || 0); g.translate(-x, -shY);
    drawHead(g, p, hx, hy, r, ol);
    g.restore();
    if (boy && p.back) drawBackpack(g, x, shY, hipY, h, ol);
    g.restore();

    // arms (computed in world space so IK targets work)
    const L1 = 0.2 * h, L2 = 0.19 * h;
    const hands = {};
    for (const [side, key] of [[-1, 'armL'], [1, 'armR']]) {
      const arm = p[key] || { a: side * 0.22, b: side * 0.12 };
      const [sx, sy] = rot(x + side * tw * 0.42, shY + 0.03 * h);
      let ex, ey, hx2, hy2;
      if (arm.target) {
        [ex, ey] = ik(sx, sy, arm.target[0], arm.target[1], L1, L2, arm.bend ?? -side);
        hx2 = arm.target[0]; hy2 = arm.target[1];
      } else {
        const [d1x, d1y] = dir(arm.a); ex = sx + d1x * L1; ey = sy + d1y * L1;
        const [d2x, d2y] = dir(arm.b ?? arm.a); hx2 = ex + d2x * L2; hy2 = ey + d2y * L2;
      }
      g.strokeStyle = INK; g.lineWidth = lw;
      g.beginPath(); g.moveTo(sx, sy); g.lineTo(ex, ey); g.lineTo(hx2, hy2); g.stroke();
      // sleeve cap
      if (!(boy && p.back)) {
        g.fillStyle = boy ? '#9be03c' : '#ffffff';
        g.strokeStyle = INK; g.lineWidth = ol * 0.8;
        g.beginPath(); g.ellipse(sx, sy + 0.01 * h, boy ? 0.04 * h : 0.032 * h, boy ? 0.035 * h : 0.026 * h, 0, 0, Math.PI * 2); g.fill(); g.stroke();
      }
      g.fillStyle = INK; g.beginPath(); g.arc(hx2, hy2, 0.026 * h, 0, Math.PI * 2); g.fill();
      hands[key] = [hx2, hy2];
    }
    return hands;
  }

  function drawArtistTorso(g, p, x, shY, hipY, tw, h, ol) {
    g.strokeStyle = INK; g.lineWidth = ol;
    // white tee
    g.fillStyle = '#ffffff';
    roundRect(g, x - tw / 2, shY, tw, hipY - shY + 0.02 * h, 0.05 * h); g.fill(); g.stroke();
    // overalls: bib + pants block
    g.fillStyle = '#3f7fd0';
    g.beginPath();
    if (p.back) {
      g.moveTo(x - tw / 2, shY + 0.16 * h); g.lineTo(x + tw / 2, shY + 0.16 * h);
    } else {
      g.moveTo(x - tw * 0.3, shY + 0.07 * h); g.lineTo(x + tw * 0.3, shY + 0.07 * h); g.lineTo(x + tw * 0.3, shY + 0.15 * h);
      g.lineTo(x + tw / 2, shY + 0.15 * h);
    }
    g.lineTo(x + tw / 2, hipY + 0.07 * h); g.lineTo(x + 0.01 * h, hipY + 0.07 * h); g.lineTo(x, hipY + 0.03 * h);
    g.lineTo(x - 0.01 * h, hipY + 0.07 * h); g.lineTo(x - tw / 2, hipY + 0.07 * h);
    if (p.back) g.lineTo(x - tw / 2, shY + 0.16 * h);
    else { g.lineTo(x - tw / 2, shY + 0.15 * h); g.lineTo(x - tw * 0.3, shY + 0.15 * h); }
    g.closePath(); g.fill(); g.stroke();
    // straps
    g.strokeStyle = '#3f7fd0'; g.lineWidth = 0.022 * h;
    g.beginPath();
    if (p.back) { g.moveTo(x - tw * 0.38, shY + 0.01 * h); g.lineTo(x + tw * 0.3, shY + 0.16 * h); g.moveTo(x + tw * 0.38, shY + 0.01 * h); g.lineTo(x - tw * 0.3, shY + 0.16 * h); }
    else { g.moveTo(x - tw * 0.24, shY + 0.075 * h); g.lineTo(x - tw * 0.36, shY + 0.005 * h); g.moveTo(x + tw * 0.24, shY + 0.075 * h); g.lineTo(x + tw * 0.36, shY + 0.005 * h); }
    g.stroke();
    // flat paint dots
    g.fillStyle = '#19b9b0';
    for (const [dx, dy, s] of [[-0.2, 0.2, 0.012], [0.25, 0.26, 0.009], [-0.05, 0.32, 0.008]]) { g.beginPath(); g.arc(x + dx * tw * 2, shY + dy * h, s * h, 0, Math.PI * 2); g.fill(); }
    if (!p.back) { g.fillStyle = '#f2c94c'; for (const s of [-1, 1]) { g.beginPath(); g.arc(x + s * tw * 0.24, shY + 0.085 * h, 0.009 * h, 0, Math.PI * 2); g.fill(); } }
  }

  function drawBoyTorso(g, p, x, shY, hipY, tw, h, ol) {
    g.strokeStyle = INK; g.lineWidth = ol;
    // hood behind the neck
    if (!p.back) { g.fillStyle = '#86c92f'; g.beginPath(); g.ellipse(x, shY - 0.005 * h, 0.12 * h, 0.05 * h, 0, 0, Math.PI * 2); g.fill(); g.stroke(); }
    g.fillStyle = '#9be03c';
    roundRect(g, x - tw / 2, shY - 0.01 * h, tw, hipY - shY + 0.08 * h, 0.06 * h); g.fill(); g.stroke();
    if (!p.back) {
      // pocket + drawstrings + backpack straps
      g.lineWidth = ol * 0.7; g.beginPath(); g.moveTo(x - tw * 0.3, hipY - 0.02 * h); g.lineTo(x - tw * 0.22, hipY - 0.09 * h); g.lineTo(x + tw * 0.22, hipY - 0.09 * h); g.lineTo(x + tw * 0.3, hipY - 0.02 * h); g.stroke();
      g.strokeStyle = '#ffffff'; g.lineWidth = 0.012 * h;
      g.beginPath(); g.moveTo(x - 0.03 * h, shY + 0.02 * h); g.lineTo(x - 0.035 * h, shY + 0.09 * h); g.moveTo(x + 0.03 * h, shY + 0.02 * h); g.lineTo(x + 0.035 * h, shY + 0.09 * h); g.stroke();
      g.fillStyle = '#ff8a1f'; g.strokeStyle = INK; g.lineWidth = ol * 0.7;
      for (const s of [-1, 1]) { roundRect(g, x + s * tw * 0.36 - 0.022 * h, shY, 0.044 * h, 0.18 * h, 0.015 * h); g.fill(); g.stroke(); }
    }
  }

  function drawBackpack(g, x, shY, hipY, h, ol) {
    g.fillStyle = '#ff8a1f'; g.strokeStyle = INK; g.lineWidth = ol;
    roundRect(g, x - 0.13 * h, shY + 0.02 * h, 0.26 * h, hipY - shY + 0.02 * h, 0.05 * h); g.fill(); g.stroke();
    g.fillStyle = '#e06f0c'; roundRect(g, x - 0.09 * h, shY + 0.15 * h, 0.18 * h, 0.1 * h, 0.03 * h); g.fill(); g.stroke();
    g.beginPath(); g.moveTo(x - 0.13 * h, shY + 0.09 * h); g.quadraticCurveTo(x, shY + 0.13 * h, x + 0.13 * h, shY + 0.09 * h); g.stroke();
  }

  function drawHead(g, p, hx, hy, r, ol) {
    const boy = p.kind === 'boy';
    g.lineWidth = Math.max(3, r * 0.11); g.strokeStyle = INK;
    // face
    g.fillStyle = '#ffffff'; g.beginPath(); g.arc(hx, hy, r, 0, Math.PI * 2); g.fill(); g.stroke();
    if (!p.back) drawFace(g, p, hx, hy, r);
    // hair
    g.fillStyle = boy ? '#4a2a17' : '#ff6f59';
    g.lineWidth = Math.max(2.5, r * 0.08);
    g.beginPath();
    if (boy) {
      const spikes = 8, startA = Math.PI * 1.02, endA = Math.PI * 1.98;
      const bottom = p.back ? 0.8 : 0.0;
      g.moveTo(hx - r * 1.02, hy + r * bottom);
      for (let k = 0; k <= spikes * 2; k++) {
        const a = lerp(startA, endA, k / (spikes * 2));
        const rr = k % 2 ? r * 1.32 : r * 1.02;
        g.lineTo(hx + Math.cos(a) * rr, hy + Math.sin(a) * rr);
      }
      g.lineTo(hx + r * 1.02, hy + r * bottom);
      if (p.back) { g.quadraticCurveTo(hx, hy + r * 1.25, hx - r * 1.02, hy + r * bottom); }
      else {
        g.lineTo(hx + r * 0.75, hy - r * 0.3); g.lineTo(hx + r * 0.45, hy - r * 0.42); g.lineTo(hx + r * 0.25, hy - r * 0.3);
        g.lineTo(hx, hy - r * 0.45); g.lineTo(hx - r * 0.3, hy - r * 0.32); g.lineTo(hx - r * 0.55, hy - r * 0.45); g.lineTo(hx - r * 0.85, hy - r * 0.25);
      }
    } else {
      const bottom = p.back ? 0.55 : 0.12;
      g.moveTo(hx - r * 1.06, hy + r * bottom);
      const n = 10;
      for (let k = 0; k <= n * 2; k++) {
        const a = lerp(Math.PI * 0.95, Math.PI * 2.05, k / (n * 2));
        const rr = k % 2 ? r * 1.2 : r * 1.04;
        g.lineTo(hx + Math.cos(a) * rr, hy + Math.sin(a) * rr);
      }
      g.lineTo(hx + r * 1.06, hy + r * bottom);
      if (p.back) { g.lineTo(hx + r * 0.6, hy + r * 0.7); g.lineTo(hx + r * 0.2, hy + r * 0.55); g.lineTo(hx - r * 0.2, hy + r * 0.72); g.lineTo(hx - r * 0.6, hy + r * 0.58); }
      else { g.quadraticCurveTo(hx + r * 0.7, hy - r * 0.45, hx + r * 0.1, hy - r * 0.38); g.quadraticCurveTo(hx - r * 0.5, hy - r * 0.5, hx - r * 0.95, hy - r * 0.05); }
    }
    g.closePath(); g.fill(); g.stroke();
    if (!boy) {
      // yellow headband + knot tails
      g.lineCap = 'butt';
      g.strokeStyle = INK; g.lineWidth = r * 0.24;
      g.beginPath(); g.arc(hx, hy + r * 0.05, r * 0.86, Math.PI * 1.12, Math.PI * 1.88); g.stroke();
      g.strokeStyle = '#ffd23f'; g.lineWidth = r * 0.16;
      g.beginPath(); g.arc(hx, hy + r * 0.05, r * 0.86, Math.PI * 1.13, Math.PI * 1.87); g.stroke();
      g.lineCap = 'round';
      const kx = hx + r * 0.7, ky = hy - r * 0.45;
      const fl = p.tails || 0;
      for (const [a0, len] of [[-0.55, 0.55], [0.05, 0.45]]) {
        const a = a0 + fl - Math.PI / 2;
        g.fillStyle = '#ffd23f'; g.strokeStyle = INK; g.lineWidth = r * 0.06;
        g.beginPath(); g.moveTo(kx - 4, ky);
        g.quadraticCurveTo(kx + Math.cos(a - 0.3) * r * len * 0.6, ky + Math.sin(a - 0.3) * r * len * 0.6, kx + Math.cos(a) * r * len, ky + Math.sin(a) * r * len);
        g.quadraticCurveTo(kx + Math.cos(a + 0.4) * r * len * 0.5, ky + Math.sin(a + 0.4) * r * len * 0.5, kx + 4, ky + 3);
        g.closePath(); g.fill(); g.stroke();
      }
    }
  }

  function drawFace(g, p, hx, hy, r) {
    const lx = (p.look?.x || 0), ly = (p.look?.y || 0);
    const cx = hx + lx * r * 0.2, cy = hy + ly * r * 0.15;
    g.fillStyle = INK; g.strokeStyle = INK; g.lineCap = 'round';
    const eyes = p.eyes || 'normal';
    for (const s of [-1, 1]) {
      const ex = cx + s * r * 0.3, ey = cy + r * 0.05;
      if (eyes === 'happy') { g.lineWidth = r * 0.08; g.beginPath(); g.arc(ex, ey + r * 0.05, r * 0.1, Math.PI * 1.15, Math.PI * 1.85); g.stroke(); }
      else if (eyes === 'closed') { g.lineWidth = r * 0.07; g.beginPath(); g.moveTo(ex - r * 0.1, ey); g.lineTo(ex + r * 0.1, ey); g.stroke(); }
      else {
        const big = eyes === 'wide' ? 1.3 : eyes === 'squint' ? 0.55 : 1;
        g.beginPath(); g.ellipse(ex, ey, r * 0.085 * (eyes === 'wide' ? 1.15 : 1), r * 0.14 * big, 0, 0, Math.PI * 2); g.fill();
      }
    }
    // brows
    g.lineWidth = r * 0.075;
    for (const s of [-1, 1]) {
      const raise = (s < 0 ? p.browL : p.browR) ?? p.browRaise ?? 0;
      const ang = p.browAngle || 0; // + inner end up (worried), - inner end down (angry)
      const bx = cx + s * r * 0.3, by = cy - r * 0.3 - raise * r * 0.14 - (eyes === 'wide' ? r * 0.06 : 0);
      const inner = [bx - s * r * 0.13, by - ang * r * 0.09], outer = [bx + s * r * 0.13, by + ang * r * 0.06];
      g.beginPath(); g.moveTo(inner[0], inner[1]); g.lineTo(outer[0], outer[1]); g.stroke();
    }
    // mouth
    const mx = cx + lx * r * 0.05, my = cy + r * 0.48;
    g.lineWidth = r * 0.07;
    switch (p.mouth || 'smile') {
      case 'smile': g.beginPath(); g.arc(mx, my - r * 0.18, r * 0.2, Math.PI * 0.2, Math.PI * 0.8); g.stroke(); break;
      case 'grin':
        g.beginPath(); g.moveTo(mx - r * 0.25, my - r * 0.05); g.quadraticCurveTo(mx, my + r * 0.32, mx + r * 0.25, my - r * 0.05); g.closePath(); g.fill(); break;
      case 'smirk': g.beginPath(); g.moveTo(mx - r * 0.18, my + r * 0.02); g.quadraticCurveTo(mx + r * 0.05, my + r * 0.1, mx + r * 0.22, my - r * 0.08); g.stroke(); break;
      case 'o': g.beginPath(); g.ellipse(mx, my, r * 0.07, r * 0.09, 0, 0, Math.PI * 2); g.fill(); break;
      case 'O': g.beginPath(); g.ellipse(mx, my + r * 0.02, r * 0.11, r * 0.16, 0, 0, Math.PI * 2); g.fill(); break;
      case 'frown': g.beginPath(); g.arc(mx, my + r * 0.18, r * 0.17, Math.PI * 1.2, Math.PI * 1.8); g.stroke(); break;
      case 'worried': g.beginPath(); g.moveTo(mx - r * 0.18, my); g.quadraticCurveTo(mx - r * 0.06, my - r * 0.07, mx, my); g.quadraticCurveTo(mx + r * 0.08, my + r * 0.07, mx + r * 0.18, my); g.stroke(); break;
      case 'tight': g.beginPath(); g.moveTo(mx - r * 0.14, my); g.lineTo(mx + r * 0.14, my); g.stroke(); break;
      default: g.beginPath(); g.moveTo(mx - r * 0.15, my); g.lineTo(mx + r * 0.15, my); g.stroke();
    }
  }

  // ---------- timeline ----------
  function camera(t) {
    const C = (cx, cy, s) => ({ cx, cy, s });
    const mix = (a, b, u) => C(lerp(a.cx, b.cx, u), lerp(a.cy, b.cy, u), lerp(a.s, b.s, u));
    const WIDE = C(540, 1010, 1.04);
    if (t < 3) return mix(C(540, 990, 1.0), C(520, 1010, 1.07), sm(t / 3));
    if (t < 7) return mix(C(420, 1130, 1.72), C(430, 1120, 1.82), lin(t, 3, 7));
    if (t < 10) return mix(C(545, 1010, 1.0), WIDE, seg(t, 7, 9.4));
    // clip 2
    if (t < 11.8) return WIDE;
    if (t < 13) return mix(C(380, 1160, 2.05), C(395, 1130, 2.35), sm(lin(t, 11.8, 13)));
    if (t < 18) return mix(C(540, 1010, 1.0), C(540, 1020, 1.04), lin(t, 13, 18));
    if (t < 20) return C(470, 1300, 1.55);
    // clip 3
    if (t < 21.6) return C(470, 1300, 1.55);
    if (t < 22.8) return mix(C(520, 1300, 3.2), C(520, 1300, 3.35), lin(t, 21.6, 22.8));
    if (t < 27.6) return mix(C(650, 1180, 1.14), C(720, 1150, 1.27), sm(lin(t, 22.8, 27.6)));
    if (t < 28.9) return mix(C(205, 1420, 2.5), C(195, 1400, 2.7), lin(t, 27.6, 28.9));
    return mix(C(570, 1270, 1.26), C(560, 1290, 1.33), seg(t, 28.9, 29.6));
  }

  function doorState(t) {
    let paint = 0, real = 0, open = 0, knob = 0;
    if (t >= 3.2) paint = lin(t, 3.2, 5.0) + lin(t, 5.0, 6.0) + lin(t, 6.0, 6.5);
    knob = seg(t, 7.0, 7.6);
    real = seg(t, 7.4, 8.0);
    open = 0.15 * seg(t, 8.0, 9.0);
    if (t >= 10) { paint = 3; knob = 1; real = 1; open = lerp(0.15, 1, seg(t, 11.0, 11.8)); }
    if (t >= 16) open = 1 - sm(lin(t, 16.0, 16.6) ** 1.6);
    if (t >= 17.4) real = 1 - seg(t, 17.4, 18.5);
    if (t >= 20) { real = 0; open = 0; paint = 3; knob = 0; }
    return { paint, real, open, knob };
  }

  // brush tip while painting (clip 1, 3.2–6.5)
  function paintTip(t) {
    if (t < 5.0) return archPoint(lin(t, 3.2, 5.0));
    if (t < 6.0) { const u = lin(t, 5.0, 6.0); const fy = DOOR.y + u * DOOR.h; const sweep = Math.sin(u * Math.PI * 9); return { x: DOOR.x + DOOR.w / 2 + sweep * DOOR.w * 0.38, y: fy }; }
    if (t < 6.5) { const u = lin(t, 6.0, 6.5); return u < 0.6 ? { x: lerp(DOOR.x + 60, DOOR.x + 140, u), y: DOOR.y + 300 } : { x: KNOB.x, y: KNOB.y }; }
    return { x: KNOB.x, y: KNOB.y };
  }

  function walkPose(phase, amt) {
    const s = Math.sin(phase) * amt;
    return { legL: -0.08 + s * 0.45, legR: 0.08 - s * 0.45, bounce: Math.abs(Math.cos(phase)) * amt * 8 };
  }

  function artistState(t) {
    const H0 = 470;
    let p = { kind: 'artist', x: 235, y: 1480, h: H0, look: { x: -0.2, y: 0.1 }, mouth: 'smile', eyes: 'normal', tails: Math.sin(t * 3) * 0.08 };
    let brush = null; // {hand:'armR', tip:[x,y]}
    if (t < 3) {
      const b = bump(t, 0.4, 1.8);
      p.lean = -0.28 * b; p.look = { x: -0.8, y: 0.6 * b };
      const rest = [p.x + 130, p.y - 340];
      const tip = [lerp(rest[0], CAN.x + 6, b), lerp(rest[1], CAN.top + 4, b)];
      brush = { tip };
      p.mouth = 'smirk'; p.browR = 0.4;
    } else if (t < 7) {
      const tip = paintTip(t);
      const tx = clamp(tip.x - 150, 200, 440);
      p.x = t < 6.5 ? tx : lerp(clamp(paintTip(6.49).x - 150, 200, 440), 210, seg(t, 6.5, 6.95));
      const moving = t > 4.6 && t < 6.9;
      Object.assign(p, walkPose(t * 9, moving ? 0.6 : 0));
      p.tiptoe = tip.y < 1000 && t < 6.5 ? 22 : 0;
      p.look = { x: 0.6, y: -0.6 };
      p.mouth = t < 6.5 ? 'tight' : 'smile'; p.browRaise = 0.2;
      if (t >= 6.5) { p.browR = 0.9; p.browL = 0.1; p.mouth = 'smirk'; p.look = { x: 0.7, y: -0.2 }; }
      brush = { tip: t < 6.5 ? [tip.x, tip.y] : [p.x + 120, p.y - 330] };
    } else if (t < 10) {
      p.x = lerp(210, 180, seg(t, 8.0, 8.5));
      Object.assign(p, walkPose(t * 9, bump(t, 8.0, 8.5) * 0.7));
      p.look = { x: 0.8, y: -0.1 };
      if (t < 8.0) { p.mouth = 'smirk'; p.browR = 0.9; p.browL = 0.1; }
      else { p.mouth = 'O'; p.eyes = 'wide'; p.browRaise = 1; p.lean = -0.06 * seg(t, 8.0, 8.4); }
      brush = { tip: [lerp(p.x + 120, p.x + 90, seg(t, 8, 8.4)), lerp(p.y - 330, p.y - 440, seg(t, 8, 8.4))] };
    } else if (t < 13.8) {
      // put the brush down, walk to the door, push it open
      p.eyes = 'wide'; p.mouth = 'o'; p.browRaise = 0.8;
      if (t < 10.8) {
        const b = seg(t, 10.0, 10.55);
        p.x = 180; p.lean = -0.22 * bump(t, 10.0, 10.8);
        p.look = { x: -0.7, y: 0.5 };
        if (t < 10.55) brush = { tip: [lerp(p.x + 90, CAN.x + 50, b), lerp(p.y - 440, CAN.top - 6, b)] };
      } else {
        const u = seg(t, 10.8, 11.25);
        p.x = lerp(180, 470, u); p.y = lerp(1480, 1470, u);
        Object.assign(p, walkPose(t * 11, bump(t, 10.8, 11.3) * 0.8));
        const open = lerp(0.15, 1, seg(t, 11.0, 11.8));
        const c = Math.cos(open * 1.75);
        if (t > 11.0) p.armR = { target: [DOOR.x + DOOR.w * Math.max(0.25, c) - 10, KNOB.y + 10] };
        p.look = { x: -0.3, y: -0.3 };
        p.mouth = t > 11.4 ? 'grin' : 'o'; p.eyes = t > 11.4 ? 'normal' : 'wide';
        if (t >= 11.8 && t < 13) { p.back = true; p.tails = Math.sin(t * 14) * 0.35 + 0.2; p.armR = { a: 0.35, b: 0.2 }; p.tilt = -0.05; }
        if (t >= 13) {
          // glance back at the boy, then grin
          p.look = { x: 1, y: 0 }; p.tilt = 0.08; p.mouth = t > 13.45 ? 'grin' : 'o'; p.browR = 0.7; p.eyes = 'normal';
        }
      }
    } else if (t < 16.2) {
      // walk into the doorway
      p.back = true; p.tails = Math.sin(t * 12) * 0.3 + 0.2;
      Object.assign(p, walkPose(t * 9, 0.7));
      if (t < 14.6) { const u = lin(t, 13.8, 14.6); p.x = lerp(470, 432, u); p.y = lerp(1470, 1372, u); p.h = lerp(H0, 430, u); }
      else { const u = lin(t, 14.6, 16.2); p.inside = true; p.x = lerp(432, 450, u); p.y = lerp(1360, 1160, u); p.h = lerp(420, 130, u); }
    } else return null;
    return { p, brush };
  }

  function boyState(t) {
    const H0 = 320;
    let p = { kind: 'boy', x: 925, y: 1470, h: H0, look: { x: -0.9, y: 0 }, mouth: 'tight', eyes: 'normal', behind: true };
    let peek = 130; // how far he is sunk behind the dumpster
    let brush = null;
    if (t < 10) {
      peek = lerp(130, 25, seg(t, 0.8, 1.6));
      p.look = { x: -0.9, y: 0.1 }; p.browRaise = 0.3;
      if (t > 8.0) { const u = seg(t, 8.0, 8.6); p.x = lerp(925, 885, u); peek = lerp(25, 5, u); p.lean = -0.2 * u; p.eyes = 'wide'; p.mouth = 'O'; p.browRaise = 1; }
    } else if (t < 16.3) {
      p.x = 885; peek = 5; p.lean = -0.2; p.eyes = 'wide'; p.mouth = 'O'; p.browRaise = 1;
      if (t > 13.05) { const u = seg(t, 13.05, 13.35); peek = lerp(5, 135, u); p.lean = -0.2 * (1 - u); }
      if (t > 14.3) { const u = seg(t, 14.3, 15.4); peek = lerp(135, 30, u); p.x = lerp(885, 900, u); p.eyes = 'wide'; p.mouth = 'o'; }
    } else if (t < 18) {
      peek = lerp(30, 0, seg(t, 16.3, 16.7));
      p.eyes = 'wide'; p.mouth = 'o'; p.browRaise = 0.8;
      if (t < 17.0) { const u = seg(t, 16.3, 17.0); p.x = lerp(900, 760, u); }
      else { const u = seg(t, 17.0, 18.0); p.x = lerp(760, 520, u); p.y = lerp(1470, 1540, u); p.behind = u < 0.5; }
      Object.assign(p, walkPose(t * 12, 0.8 * bump(t, 16.3, 18.0) ** 0.3));
      p.look = { x: -0.9, y: -0.3 };
    } else if (t < 20) {
      p.x = 520; p.y = 1540; p.behind = false; peek = 0;
      p.look = { x: -0.7, y: -0.8 }; p.mouth = 'worried'; p.browAngle = 0.8; p.browRaise = 0.3;
      const u = seg(t, 18.8, 19.4);
      p.armL = u > 0 ? { target: [lerp(480, 458, u), lerp(1440, 1335, u)] } : undefined;
    } else if (t < 22.8) {
      p.x = 520; p.y = 1540; p.behind = false; peek = 0;
      p.look = { x: -0.7, y: -0.6 };
      if (t < 20.4) { p.armL = { target: [458, 1335] }; p.mouth = 'worried'; p.browAngle = 0.8; }
      else if (t < 21.6) {
        const push = Math.max(0, Math.sin((t - 20.4) * Math.PI * 2.5));
        p.back = true; p.armL = { target: [440 - push * 6, 1255 + push * 4], bend: 1 }; p.armR = { target: [602 - push * 6, 1250 + push * 4], bend: -1 };
        p.lean = -0.03 - push * 0.04; p.bounce = push * 8; p.mouth = 'tight'; p.browAngle = -0.6; p.eyes = 'squint';
      } else { p.mouth = 'frown'; p.browAngle = -0.7; p.look = { x: 0.1, y: 0.1 }; p.eyes = 'normal'; }
    } else if (t < 27.6) {
      const u = seg(t, 23.7, 24.3);
      p.x = lerp(520, 482, u); p.y = lerp(1540, 1585, u); p.behind = false; peek = 0;
      p.lean = 0.1 * bump(t, 23.7, 24.4);
      Object.assign(p, walkPose(t * 14, bump(t, 23.7, 24.3) * 0.6));
      if (t < 23.7) { p.look = { x: 0.6, y: -0.4 }; p.mouth = 'frown'; p.browAngle = -0.3; }
      else { p.look = { x: 1, y: -0.5 }; p.eyes = 'wide'; p.mouth = 'O'; p.browRaise = 1; p.armL = { a: -0.9, b: -1.6 }; p.armR = { a: 0.9, b: 1.6 }; }
      if (t > 26.2) { p.mouth = 'o'; p.eyes = 'normal'; p.browRaise = 0.6; p.armL = undefined; p.armR = undefined; p.look = { x: 0.2, y: 0.3 }; }
    } else if (t < 28.9) {
      p.x = 285; p.y = 1600; p.behind = false; peek = 0; p.lean = -0.3;
      p.look = { x: -0.9, y: 0.6 }; p.mouth = 'tight'; p.browRaise = 0.3;
      const lift = seg(t, 28.15, 28.8);
      const restHand = [CAN.x + 52, CAN.top - 12];
      const hand = [lerp(restHand[0], CAN.x + 70, lift), lerp(restHand[1], CAN.top - 170, lift)];
      const reach = seg(t, 27.6, 28.1);
      p.armL = { target: [lerp(p.x - 80, hand[0], reach), lerp(p.y - 220, hand[1], reach)] };
      if (t >= 28.15) brush = { hand: 'armL', tip: [hand[0] - 8, hand[1] - 95], drop: true };
    } else {
      // final: holding the wet brush, looking from the door to the mural, a decision forming
      p.behind = false; peek = 0;
      p.x = 345; p.y = 1600;
      const l = t < 29.15 ? -0.9 : t < 29.4 ? lerp(-0.9, 1, seg(t, 29.15, 29.4)) : 1;
      p.look = { x: l, y: -0.5 }; p.mouth = t > 29.45 ? 'smirk' : 'tight';
      p.browR = t > 29.4 ? 1.0 : 0.2; p.browL = 0.05; p.tilt = t > 29.4 ? 0.07 : 0;
      p.armL = { a: -2.5, b: -3.0 };
      brush = { hand: 'armL', tipOffset: [6, -100], drop: true };
    }
    p.peek = peek;
    return { p, brush };
  }

  // ---------- frame ----------
  function renderFrame(ctx, t, camOverride) {
    if (!wallImg) { buildWall(); buildFloor(); }
    const cam = camOverride || camera(t);
    ctx.save();
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H);
    ctx.translate(W / 2, H / 2); ctx.scale(cam.s, cam.s); ctx.translate(-cam.cx, -cam.cy);

    const door = doorState(t);
    const A = artistState(t);
    const B = boyState(t);
    const mural = { reveal: t >= 23.3 ? seg(t, 23.3, 24.6) : 0, shimmer: t >= 24.6 && t < 26 ? 1 - lin(t, 24.6, 25.6) : 0 };

    drawSkyAndWalls(ctx);
    const insideFn = A && A.p.inside ? (g) => drawPerson(g, Object.assign({}, A.p, { noShadow: true })) : null;
    drawDoor(ctx, door, t, insideFn);
    drawMural(ctx, mural, t);
    drawWallLighting(ctx);
    drawSideWalls(ctx);
    drawFloor(ctx, door.open, door.real);

    // depth-sorted actors
    const actors = [];
    actors.push({ y: STOOL.base, draw: () => { drawStool(ctx); drawCan(ctx, t); } });
    // brush resting on the can
    const brushOnCan = (t >= 10.55 && t < 28.15);
    if (brushOnCan) actors.push({ y: STOOL.base + 0.5, draw: () => drawBrush(ctx, CAN.x - 55, CAN.top - 4, CAN.x + 60, CAN.top - 10, false) });
    actors.push({ y: DUMP.y + DUMP.h, draw: () => drawDumpster(ctx) });
    if (A && !A.p.inside) actors.push({ y: A.p.y, draw: () => drawActor(ctx, A) });
    if (B) {
      const by = B.p.behind ? 1470 : B.p.y;
      actors.push({ y: by, draw: () => drawActor(ctx, B, true) });
    }
    actors.sort((a, b) => a.y - b.y).forEach((a) => a.draw());

    ctx.restore();
    // vignette (screen space)
    const vg = ctx.createRadialGradient(W / 2, H / 2, H * 0.35, W / 2, H / 2, H * 0.75);
    vg.addColorStop(0, 'rgba(0,0,0,0)'); vg.addColorStop(1, 'rgba(20,5,0,0.35)');
    ctx.fillStyle = vg; ctx.fillRect(0, 0, W, H);
  }

  function drawActor(ctx, S, isBoy) {
    const p = Object.assign({}, S.p);
    if (isBoy && p.peek) { p.y += p.peek; p.noShadow = true; }
    if (isBoy && p.behind) p.noShadow = true;
    // the boy hidden behind the dumpster is clipped by its lid so nothing pokes below
    ctx.save();
    if (isBoy && p.behind) { ctx.beginPath(); ctx.rect(-500, -500, W + 1000, DUMP.y - 30 + 500); ctx.rect(-500, DUMP.y - 30, DUMP.x + 500 - 2, 2000); ctx.clip(); }
    const hands = drawPerson(ctx, p);
    ctx.restore();
    if (S.brush) {
      const key = S.brush.hand || 'armR';
      let tip = S.brush.tip;
      const hand = hands[key];
      if (!tip) tip = [hand[0] + S.brush.tipOffset[0], hand[1] + S.brush.tipOffset[1]];
      // brush handle sits in the hand and points at the tip
      const dx = tip[0] - hand[0], dy = tip[1] - hand[1];
      drawBrush(ctx, hand[0] - dx * 0.15, hand[1] - dy * 0.15, tip[0], tip[1], !!S.brush.drop);
    }
  }

  // The artist arm targets the brush tip; patch drawPerson input so the hand sits behind the tip.
  const _artistState = artistState;
  artistState = function (t) {
    const s = _artistState(t);
    if (s && s.brush && s.brush.tip && !s.p.armR) {
      const [tx, ty] = s.brush.tip;
      const sx = s.p.x + 0.17 * s.p.h * 0.42, sy = s.p.y - 0.6 * s.p.h;
      const dx = tx - sx, dy = ty - sy, L = Math.hypot(dx, dy) || 1;
      s.p.armR = { target: [tx - dx / L * 95, ty - dy / L * 95], bend: 1 };
    }
    return s;
  };

  window.renderFrame = renderFrame;
  window.DURATION = 30;
})();
