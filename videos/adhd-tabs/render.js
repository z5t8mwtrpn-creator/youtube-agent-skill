// Renders scene.js frame by frame with headless Chromium and pipes the frames into ffmpeg.
// Serves this folder over a local HTTP server so the Blender plates don't taint the canvas.
// Usage: node render.js [--fps 30] [--from 0] [--to 60] [--stills 1,5.5,9.9] [--cut]
//   --cut renders the final edit from edit.js (cold open + trimmed gaps) to out/cut_silent.mp4
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const http = require('http');
const path = require('path');
const fs = require('fs');

const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf('--' + k); return i >= 0 ? args[i + 1] : d; };
const FPS = +opt('fps', 30), FROM = +opt('from', 0), TO = +opt('to', 60);
const stills = opt('stills', null);
const CUT = args.includes('--cut');
const { SEGMENTS } = require('./edit.js');
// map a time on the final cut to a time on the master timeline
const cutLen = SEGMENTS.reduce((a, [s, e]) => a + e - s, 0);
function toMaster(t) { for (const [s, e] of SEGMENTS) { if (t < e - s) return s + t; t -= e - s; } const [, e] = SEGMENTS[SEGMENTS.length - 1]; return e - 1e-3; }
const OUT = path.join(__dirname, 'out');
fs.mkdirSync(OUT, { recursive: true });
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.png': 'image/png', '.mp3': 'audio/mpeg' };

function serve() {
  return new Promise((res) => {
    const srv = http.createServer((req, rsp) => {
      const f = path.join(__dirname, decodeURIComponent(req.url.split('?')[0]));
      if (!f.startsWith(__dirname) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { rsp.writeHead(404); return rsp.end(); }
      rsp.writeHead(200, { 'Content-Type': TYPES[path.extname(f)] || 'application/octet-stream' });
      fs.createReadStream(f).pipe(rsp);
    }).listen(0, '127.0.0.1', () => res(srv));
  });
}

async function open() {
  const srv = await serve();
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
  page.on('pageerror', (e) => console.error('page error:', e.message));
  page.on('console', (m) => { if (m.type() === 'error') console.error('console:', m.text()); });
  await page.goto(`http://127.0.0.1:${srv.address().port}/index.html?render`);
  await page.evaluate(() => window.READY);
  return { srv, browser, page };
}
module.exports = { open };

if (require.main === module) (async () => {
  const { srv, browser, page } = await open();
  const grab = async (t) => {
    const url = await page.evaluate((t) => { draw(t); return document.getElementById('c').toDataURL('image/jpeg', 0.93); }, t);
    return Buffer.from(url.split(',')[1], 'base64');
  };
  if (stills) {
    for (const s of stills.split(',')) fs.writeFileSync(path.join(OUT, `still_${(+s).toFixed(2)}.jpg`), await grab(+s));
  } else {
    const silent = path.join(OUT, CUT ? 'cut_silent.mp4' : 'video_silent.mp4');
    const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-',
      '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-preset', 'medium', '-crf', '18', '-movflags', '+faststart', silent], { stdio: ['pipe', 'inherit', 'inherit'] });
    const n = Math.round((CUT ? cutLen : TO - FROM) * FPS);
    for (let i = 0; i < n; i++) {
      const buf = await grab(CUT ? toMaster(i / FPS) : FROM + i / FPS);
      if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
      if (i % 150 === 0) process.stdout.write(`frame ${i}/${n}\n`);
    }
    ff.stdin.end();
    await new Promise((r) => ff.on('close', r));
    console.log('wrote', silent);
  }
  await browser.close(); srv.close();
})();
