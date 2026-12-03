// Renders the vertical thumbnail: a real story moment (t = 12.9 s) reframed, plus headline text.
// Usage: node thumbnail.js [--text "WHERE DID SHE GO?"]
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');
const args = process.argv.slice(2);
const i = args.indexOf('--text');
const TEXT = i >= 0 ? args[i + 1] : 'WHERE DID|SHE GO?';

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
  await page.goto('file://' + path.join(__dirname, 'index.html') + '?render');
  const url = await page.evaluate((text) => {
    const c = document.getElementById('c'), ctx = c.getContext('2d');
    renderFrame(ctx, 12.9, { cx: 610, cy: 1090, s: 1.55 });
    // darken the top for legibility
    const g = ctx.createLinearGradient(0, 0, 0, 640);
    g.addColorStop(0, 'rgba(20,5,0,0.55)'); g.addColorStop(1, 'rgba(20,5,0,0)');
    ctx.fillStyle = g; ctx.fillRect(0, 0, 1080, 640);
    const lines = text.split('|');
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
    lines.forEach((ln, k) => {
      const y = 190 + k * 165;
      ctx.font = '900 150px "DejaVu Sans", sans-serif';
      let size = 150; while (ctx.measureText(ln).width > 980) { size -= 6; ctx.font = `900 ${size}px "DejaVu Sans", sans-serif`; }
      ctx.lineWidth = 26; ctx.strokeStyle = '#111'; ctx.strokeText(ln, 540, y);
      ctx.fillStyle = k === lines.length - 1 ? '#3ff0e0' : '#ffffff'; ctx.fillText(ln, 540, y);
    });
    return c.toDataURL('image/jpeg', 0.95);
  }, TEXT);
  fs.mkdirSync(path.join(__dirname, 'out'), { recursive: true });
  const out = path.join(__dirname, 'out', 'thumbnail.jpg');
  fs.writeFileSync(out, Buffer.from(url.split(',')[1], 'base64'));
  await browser.close();
  console.log('wrote', out);
})();
