// Renders scene.js frame by frame with headless Chromium and pipes the frames into ffmpeg.
// Usage: node render.js [--fps 30] [--from 0] [--to 30] [--stills 1,5.5,9.9]
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');

const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf('--' + k); return i >= 0 ? args[i + 1] : d; };
const FPS = +opt('fps', 30), FROM = +opt('from', 0), TO = +opt('to', 30);
const stills = opt('stills', null);
const OUT = path.join(__dirname, 'out');
fs.mkdirSync(OUT, { recursive: true });

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
  await page.goto('file://' + path.join(__dirname, 'index.html') + '?render');
  page.on('pageerror', (e) => console.error('page error:', e.message));
  const grab = async (t) => {
    const url = await page.evaluate((t) => { draw(t); return document.getElementById('c').toDataURL('image/jpeg', 0.93); }, t);
    return Buffer.from(url.split(',')[1], 'base64');
  };
  if (stills) {
    for (const s of stills.split(',')) {
      fs.writeFileSync(path.join(OUT, `still_${(+s).toFixed(2)}.jpg`), await grab(+s));
    }
    await browser.close();
    return;
  }
  const silent = path.join(OUT, 'video_silent.mp4');
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-',
    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-preset', 'medium', '-crf', '18', '-movflags', '+faststart', silent], { stdio: ['pipe', 'inherit', 'inherit'] });
  const n = Math.round((TO - FROM) * FPS);
  for (let i = 0; i < n; i++) {
    const buf = await grab(FROM + i / FPS);
    if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
    if (i % 60 === 0) process.stdout.write(`frame ${i}/${n}\n`);
  }
  ff.stdin.end();
  await new Promise((r) => ff.on('close', r));
  await browser.close();
  console.log('wrote', silent);
})();
