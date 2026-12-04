// Flat 2D office characters for "Reply All": one generic rig, styled per person.
// White circular faces, thick outlines, flat black eyes, solid-color clothes, thin black line limbs.
(function () {
  const INK = '#1b1714';
  const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
  const lerp = (a, b, t) => a + (b - a) * t;
  const dir = (a) => [Math.sin(a), Math.cos(a)];

  function roundRect(g, x, y, w, h, r) {
    r = Math.min(r, w / 2, h / 2);
    g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r);
    g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath();
  }

  function ik(sx, sy, tx, ty, L1, L2, bend) {
    const dx = tx - sx, dy = ty - sy; const d = Math.hypot(dx, dy) || 0.001;
    const maxd = (L1 + L2) * 0.999;
    if (d > maxd) { const s = d / maxd; L1 *= s; L2 *= s; }
    const a = Math.atan2(dy, dx);
    const cosA = clamp((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d), -1, 1);
    const ang = a + bend * Math.acos(cosA);
    return [sx + Math.cos(ang) * L1, sy + Math.sin(ang) * L1];
  }


  // p: {x, y (feet), h, s: style, lean, tilt, bounce, look, eyes, mouth, brows..., armL/armR, legL, legR, sit, back, sweat, noShadow, hold}
  // style s: {shirt, pants, shoes, hair, hairStyle: 'short'|'bun'|'long'|'curly'|'bald'|'spiky'|'side', tie, glasses, mustache, jacket, skirt}
  function drawPerson(g, p) {
    const s = p.s || {};
    const h = p.h, r = 0.165 * h;
    const x = p.x, y = p.y - (p.bounce || 0);
    const legFrac = 0.33;
    const hipY = y - (p.sit ? p.sit : legFrac * h), shY = hipY - 0.28 * h;
    const tw = 0.2 * h;
    const lw = Math.max(2.5, 0.016 * h), ol = Math.max(2, 0.012 * h);
    const lean = p.lean || 0;
    const rot = (px, py) => { const dx = px - x, dy = py - hipY, c = Math.cos(lean), sn = Math.sin(lean); return [x + dx * c - dy * sn, hipY + dx * sn + dy * c]; };
    if (!p.noShadow) {
      g.fillStyle = p.shadowColor || 'rgba(20,25,40,0.25)';
      g.beginPath(); g.ellipse(p.x, p.y + 2, 0.26 * h, 0.03 * h, 0, 0, Math.PI * 2); g.fill();
    }
    g.lineCap = 'round'; g.lineJoin = 'round';
    const legLen = legFrac * h;
    for (const [side, a0] of [[-1, p.legL ?? -0.06], [1, p.legR ?? 0.06]]) {
      const hx = x + side * tw * 0.22;
      let kx, ky, fx, fy;
      if (p.sit) { kx = hx + side * 0.05 * h; ky = hipY + 0.02 * h; fx = kx + side * 0.01 * h; fy = p.y; }
      else { const a = a0; kx = hx + Math.sin(a) * legLen * 0.5; ky = hipY + Math.cos(a) * legLen * 0.5; const a2 = a * 0.6; fx = kx + Math.sin(a2) * legLen * 0.5; fy = ky + Math.cos(a2) * legLen * 0.5; }
      g.strokeStyle = INK; g.lineWidth = lw;
      g.beginPath(); g.moveTo(hx, hipY); g.lineTo(kx, ky); g.lineTo(fx, fy); g.stroke();
      g.fillStyle = s.shoes || INK;
      g.beginPath(); g.ellipse(fx + side * 0.012 * h, fy, 0.036 * h, 0.017 * h, 0, 0, Math.PI * 2); g.fill();
      g.strokeStyle = INK; g.lineWidth = ol * 0.6; g.stroke();
    }
    g.save();
    g.translate(x, hipY); g.rotate(lean); g.translate(-x, -hipY);
    torso(g, p, s, x, shY, hipY, tw, h, ol);
    const hx = x, hy = shY - r * 0.85;
    g.save(); g.translate(x, shY); g.rotate(p.tilt || 0); g.translate(-x, -shY);
    drawHead(g, p, s, hx, hy, r);
    g.restore();
    g.restore();
    const L1 = 0.18 * h, L2 = 0.17 * h;
    const hands = {};
    for (const [side, key] of [[-1, 'armL'], [1, 'armR']]) {
      const arm = p[key] || { a: side * 0.2, b: side * 0.1 };
      const [sx, sy] = rot(x + side * tw * 0.44, shY + 0.03 * h);
      let ex, ey, hx2, hy2;
      if (arm.target) { [ex, ey] = ik(sx, sy, arm.target[0], arm.target[1], L1, L2, arm.bend ?? -side); hx2 = arm.target[0]; hy2 = arm.target[1]; }
      else { const [d1x, d1y] = dir(arm.a); ex = sx + d1x * L1; ey = sy + d1y * L1; const [d2x, d2y] = dir(arm.b ?? arm.a); hx2 = ex + d2x * L2; hy2 = ey + d2y * L2; }
      g.strokeStyle = INK; g.lineWidth = lw;
      g.beginPath(); g.moveTo(sx, sy); g.lineTo(ex, ey); g.lineTo(hx2, hy2); g.stroke();
      if (!p.back) {
        g.fillStyle = s.jacket || s.shirt || '#888'; g.strokeStyle = INK; g.lineWidth = ol * 0.8;
        g.beginPath(); g.ellipse(sx, sy + 0.012 * h, 0.04 * h, 0.032 * h, 0, 0, Math.PI * 2); g.fill(); g.stroke();
      }
      g.fillStyle = INK; g.beginPath(); g.arc(hx2, hy2, 0.026 * h, 0, Math.PI * 2); g.fill();
      hands[key] = [hx2, hy2];
    }
    if (p.sweat) {
      for (let k = 0; k < 3; k++) {
        const ph = ((p.sweatT || 0) * 1.3 + k / 3) % 1;
        const sx = hx + (k - 1) * r * 0.9 + r * 0.3, sy = hy - r * 0.5 + ph * r * 1.4;
        g.globalAlpha = (1 - ph) * p.sweat;
        g.fillStyle = '#8fd3ff'; g.strokeStyle = INK; g.lineWidth = Math.max(1.5, r * 0.04);
        g.beginPath(); g.moveTo(sx, sy - r * 0.18); g.quadraticCurveTo(sx + r * 0.1, sy, sx, sy + r * 0.07); g.quadraticCurveTo(sx - r * 0.1, sy, sx, sy - r * 0.18); g.fill(); g.stroke();
        g.globalAlpha = 1;
      }
    }
    hands.head = [hx, hy, r];
    return hands;
  }

  function torso(g, p, s, x, shY, hipY, tw, h, ol) {
    g.strokeStyle = INK; g.lineWidth = ol;
    if (s.skirt) {
      g.fillStyle = s.pants || '#333';
      g.beginPath(); g.moveTo(x - tw * 0.45, hipY - 0.04 * h); g.lineTo(x + tw * 0.45, hipY - 0.04 * h);
      g.lineTo(x + tw * 0.65, hipY + 0.09 * h); g.lineTo(x - tw * 0.65, hipY + 0.09 * h); g.closePath(); g.fill(); g.stroke();
    } else {
      g.fillStyle = s.pants || '#333';
      g.beginPath(); g.moveTo(x - tw * 0.5, hipY - 0.03 * h); g.lineTo(x + tw * 0.5, hipY - 0.03 * h);
      g.lineTo(x + tw * 0.48, hipY + 0.07 * h); g.lineTo(x + 0.01 * h, hipY + 0.07 * h); g.lineTo(x, hipY + 0.04 * h);
      g.lineTo(x - 0.01 * h, hipY + 0.07 * h); g.lineTo(x - tw * 0.48, hipY + 0.07 * h); g.closePath(); g.fill(); g.stroke();
    }
    g.fillStyle = s.jacket || s.shirt || '#888';
    roundRect(g, x - tw * 0.5, shY - 0.005 * h, tw, hipY - shY + 0.01 * h, 0.05 * h); g.fill(); g.stroke();
    if (p.back) return;
    if (s.jacket) {
      // shirt V + lapels
      g.fillStyle = s.shirt || '#fff';
      g.beginPath(); g.moveTo(x - tw * 0.2, shY); g.lineTo(x, shY + 0.11 * h); g.lineTo(x + tw * 0.2, shY); g.closePath(); g.fill(); g.stroke();
      g.strokeStyle = 'rgba(0,0,0,0.35)'; g.lineWidth = ol * 0.6;
      g.beginPath(); g.moveTo(x, shY + 0.11 * h); g.lineTo(x, hipY - 0.01 * h); g.stroke();
    } else if (s.collar) {
      g.fillStyle = '#ffffff'; g.beginPath(); g.moveTo(x - tw * 0.22, shY); g.lineTo(x, shY + 0.05 * h); g.lineTo(x + tw * 0.22, shY); g.closePath(); g.fill(); g.stroke();
    }
    if (s.tie) {
      g.fillStyle = s.tie; g.strokeStyle = INK; g.lineWidth = ol * 0.6;
      g.beginPath(); g.moveTo(x - 0.012 * h, shY + 0.012 * h); g.lineTo(x + 0.012 * h, shY + 0.012 * h); g.lineTo(x + 0.02 * h, shY + 0.13 * h);
      g.lineTo(x, shY + 0.16 * h); g.lineTo(x - 0.02 * h, shY + 0.13 * h); g.closePath(); g.fill(); g.stroke();
    }
    if (s.badge) { g.fillStyle = s.badge; g.fillRect(x + tw * 0.15, shY + 0.06 * h, 0.035 * h, 0.045 * h); g.strokeStyle = INK; g.lineWidth = ol * 0.5; g.strokeRect(x + tw * 0.15, shY + 0.06 * h, 0.035 * h, 0.045 * h); }
  }

  function drawHead(g, p, s, hx, hy, r) {
    const lwo = Math.max(3, r * 0.1);
    const hc = s.hairColor || '#3a2a22', st = s.hairStyle || 'short';
    g.strokeStyle = INK;
    // hair behind head
    if (st === 'long') { g.fillStyle = hc; g.lineWidth = lwo * 0.8; roundRect(g, hx - r * 1.12, hy - r * 0.6, r * 2.24, r * 2.0, r * 0.7); g.fill(); g.stroke(); }
    if (st === 'bun') { g.fillStyle = hc; g.lineWidth = lwo * 0.8; g.beginPath(); g.arc(hx + r * 0.15, hy - r * 1.18, r * 0.42, 0, Math.PI * 2); g.fill(); g.stroke(); }
    if (st === 'curly') { g.fillStyle = hc; g.lineWidth = lwo * 0.7; for (let k = 0; k < 9; k++) { const a = Math.PI * (0.95 + k * 0.137); g.beginPath(); g.arc(hx + Math.cos(a) * r * 1.02, hy + Math.sin(a) * r * 0.98, r * 0.33, 0, Math.PI * 2); g.fill(); g.stroke(); } }
    g.lineWidth = lwo; g.fillStyle = '#ffffff'; g.beginPath(); g.arc(hx, hy, r, 0, Math.PI * 2); g.fill(); g.stroke();
    if (p.back) {
      if (st !== 'bald') { g.fillStyle = hc; g.lineWidth = lwo * 0.8; g.beginPath(); g.arc(hx, hy, r * 0.98, 0, Math.PI * 2); g.fill(); g.stroke(); }
      return;
    }
    g.fillStyle = hc; g.lineWidth = lwo * 0.8;
    if (st === 'bald') {
      g.fillStyle = hc;
      for (const sd of [-1, 1]) { g.beginPath(); g.ellipse(hx + sd * r * 0.92, hy - r * 0.05, r * 0.16, r * 0.3, 0, 0, Math.PI * 2); g.fill(); g.stroke(); }
    } else if (st === 'spiky') {
      g.beginPath(); g.moveTo(hx - r * 1.02, hy + r * 0.05);
      for (const [sx, sy] of [[-1.05, -0.45], [-0.85, -0.95], [-0.55, -0.85], [-0.35, -1.28], [-0.05, -1.0], [0.2, -1.32], [0.45, -0.98], [0.8, -1.15], [0.95, -0.6], [1.12, -0.35]]) g.lineTo(hx + sx * r, hy + sy * r);
      g.lineTo(hx + r * 1.02, hy + r * 0.05);
      g.quadraticCurveTo(hx + r * 0.7, hy - r * 0.55, hx, hy - r * 0.5); g.quadraticCurveTo(hx - r * 0.7, hy - r * 0.55, hx - r * 1.02, hy + r * 0.05);
      g.closePath(); g.fill(); g.stroke();
    } else {
      // cap of hair: side part (short/bun/long/curly/side)
      g.beginPath(); g.moveTo(hx - r * 1.02, hy + r * (st === 'long' ? 0.3 : 0.0));
      g.arc(hx, hy, r * 1.03, Math.PI * 1.02, Math.PI * 1.98);
      g.lineTo(hx + r * 1.02, hy + r * (st === 'long' ? 0.3 : 0.0));
      g.quadraticCurveTo(hx + r * 0.85, hy - r * 0.5, hx + r * 0.2, hy - r * 0.45);
      g.quadraticCurveTo(hx - r * 0.3, hy - r * 0.62, hx - r * 0.55, hy - r * 0.3);
      g.quadraticCurveTo(hx - r * 0.85, hy - r * 0.2, hx - r * 1.02, hy + r * (st === 'long' ? 0.3 : 0.0));
      g.closePath(); g.fill(); g.stroke();
    }
    drawFace(g, Object.assign({}, p, { glasses: s.glasses, mustache: s.mustache }), hx, hy, r);
  }

  function drawFace(g, p, hx, hy, r) {
    const pip = false;
    const lx = (p.look?.x || 0), ly = (p.look?.y || 0);
    const cx = hx + lx * r * 0.2, cy = hy + ly * r * 0.15;
    g.fillStyle = INK; g.strokeStyle = INK; g.lineCap = 'round';
    const eyes = p.eyes || 'normal';
    const ey0 = cy + (pip ? r * 0.08 : r * 0.02);
    for (const s of [-1, 1]) {
      const ex = cx + s * r * 0.3, ey = ey0;
      if (eyes === 'happy') { g.lineWidth = r * 0.08; g.beginPath(); g.arc(ex, ey + r * 0.05, r * 0.1, Math.PI * 1.15, Math.PI * 1.85); g.stroke(); }
      else if (eyes === 'closed') { g.lineWidth = r * 0.07; g.beginPath(); g.moveTo(ex - r * 0.1, ey); g.lineTo(ex + r * 0.1, ey); g.stroke(); }
      else {
        const big = eyes === 'wide' ? 1.3 : eyes === 'squint' ? 0.5 : eyes === 'droopy' ? 0.7 : 1;
        g.beginPath(); g.ellipse(ex, ey + (eyes === 'droopy' ? r * 0.03 : 0), r * 0.085, r * 0.14 * big, 0, 0, Math.PI * 2); g.fill();
        if (eyes === 'droopy') { g.fillStyle = '#ffffff'; g.fillRect(ex - r * 0.1, ey - r * 0.16, r * 0.2, r * 0.1); g.fillStyle = INK; g.lineWidth = r * 0.05; g.beginPath(); g.moveTo(ex - r * 0.11, ey - r * 0.06); g.lineTo(ex + r * 0.11, ey - r * 0.06); g.stroke(); }
      }
    }
    if (p.glasses) {
      // round glasses
      g.lineWidth = r * 0.045; g.strokeStyle = INK;
      for (const s of [-1, 1]) { g.beginPath(); g.arc(cx + s * r * 0.3, ey0, r * 0.2, 0, Math.PI * 2); g.stroke(); }
      g.beginPath(); g.moveTo(cx - r * 0.1, ey0 - r * 0.02); g.lineTo(cx + r * 0.1, ey0 - r * 0.02); g.stroke();
    }
    // brows
    g.lineWidth = r * (pip ? 0.07 : 0.09); g.strokeStyle = INK;
    for (const s of [-1, 1]) {
      const raise = (s < 0 ? p.browL : p.browR) ?? p.browRaise ?? 0;
      const ang = p.browAngle || 0;
      const bx = cx + s * r * 0.3, by = cy - r * (pip ? 0.25 : 0.3) - raise * r * 0.14 - (eyes === 'wide' ? r * 0.05 : 0);
      g.beginPath(); g.moveTo(bx - s * r * 0.14, by - ang * r * 0.09); g.lineTo(bx + s * r * 0.14, by + ang * r * 0.06); g.stroke();
    }
    // mouth
    const mx = cx + lx * r * 0.05, my = cy + r * (pip ? 0.5 : 0.62);
    g.lineWidth = r * 0.07; g.strokeStyle = INK; g.fillStyle = INK;
    switch (p.mouth || 'smile') {
      case 'smile': g.beginPath(); g.arc(mx, my - r * 0.18, r * 0.2, Math.PI * 0.2, Math.PI * 0.8); g.stroke(); break;
      case 'grin': g.beginPath(); g.moveTo(mx - r * 0.25, my - r * 0.05); g.quadraticCurveTo(mx, my + r * 0.32, mx + r * 0.25, my - r * 0.05); g.closePath(); g.fill(); break;
      case 'smirk': g.beginPath(); g.moveTo(mx - r * 0.18, my + r * 0.02); g.quadraticCurveTo(mx + r * 0.05, my + r * 0.1, mx + r * 0.22, my - r * 0.08); g.stroke(); break;
      case 'o': g.beginPath(); g.ellipse(mx, my, r * 0.07, r * 0.09, 0, 0, Math.PI * 2); g.fill(); break;
      case 'O': g.beginPath(); g.ellipse(mx, my + r * 0.02, r * 0.11, r * 0.16, 0, 0, Math.PI * 2); g.fill(); break;
      case 'frown': g.beginPath(); g.arc(mx, my + r * 0.18, r * 0.17, Math.PI * 1.2, Math.PI * 1.8); g.stroke(); break;
      case 'worried': g.beginPath(); g.moveTo(mx - r * 0.18, my); g.quadraticCurveTo(mx - r * 0.06, my - r * 0.07, mx, my); g.quadraticCurveTo(mx + r * 0.08, my + r * 0.07, mx + r * 0.18, my); g.stroke(); break;
      case 'tongue': g.beginPath(); g.moveTo(mx - r * 0.2, my - r * 0.04); g.quadraticCurveTo(mx, my + r * 0.12, mx + r * 0.2, my - r * 0.04); g.closePath(); g.fill();
        g.fillStyle = '#ff7a8a'; g.beginPath(); g.ellipse(mx + r * 0.03, my + r * 0.1, r * 0.08, r * 0.1, 0, 0, Math.PI * 2); g.fill(); g.fillStyle = INK; break;
      default: g.beginPath(); g.moveTo(mx - r * 0.15, my); g.lineTo(mx + r * 0.15, my); g.stroke();
    }
    if (p.mustache) {
      // big flat white mustache (drawn over the mouth's top edge)
      const mo = p.mustacheUp || 0;
      g.fillStyle = '#f4f5f7'; g.strokeStyle = INK; g.lineWidth = r * 0.05;
      const my2 = cy + r * 0.38;
      g.beginPath(); g.moveTo(mx, my2 - r * 0.06);
      g.quadraticCurveTo(mx - r * 0.25, my2 - r * 0.2, mx - r * 0.48, my2 + r * 0.02 - mo * r * 0.12);
      g.quadraticCurveTo(mx - r * 0.28, my2 + r * 0.16, mx, my2 + r * 0.06);
      g.quadraticCurveTo(mx + r * 0.28, my2 + r * 0.16, mx + r * 0.48, my2 + r * 0.02 - mo * r * 0.12);
      g.quadraticCurveTo(mx + r * 0.25, my2 - r * 0.2, mx, my2 - r * 0.06);
      g.closePath(); g.fill(); g.stroke();
    }
  }

  window.Chars = { drawPerson, roundRect };
})();
