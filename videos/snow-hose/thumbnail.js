// Renders the thumbnail: a frame from the snowfall shot plus big title text. Writes out/thumbnail.jpg
const { open } = require('./render.js');
const fs = require('fs');
const path = require('path');
(async () => {
  const { srv, browser, page } = await open();
  const url = await page.evaluate(() => {
    const c = document.getElementById('c'), g = c.getContext('2d');
    renderFrame(g, 27.2, { cx: 690, cy: 1020, s: 1.5 });
    const grd = g.createLinearGradient(0, 0, 0, 760);
    grd.addColorStop(0, 'rgba(10,20,45,0.85)'); grd.addColorStop(1, 'rgba(10,20,45,0)');
    g.fillStyle = grd; g.fillRect(0, 0, 1080, 760);
    g.textAlign = 'center'; g.lineJoin = 'round';
    const line = (txt, y, size, fill) => {
      g.font = `900 ${size}px "DejaVu Sans", sans-serif`;
      g.lineWidth = 26; g.strokeStyle = '#0b1530'; g.strokeText(txt, 540, y);
      g.fillStyle = fill; g.fillText(txt, 540, y);
    };
    line('HIS HOSE', 250, 150, '#ffffff');
    line('SPRAYS SNOW', 410, 118, '#7fe3ff');
    return c.toDataURL('image/jpeg', 0.95);
  });
  fs.writeFileSync(path.join(__dirname, 'out', 'thumbnail.jpg'), Buffer.from(url.split(',')[1], 'base64'));
  await browser.close(); srv.close();
  console.log('wrote out/thumbnail.jpg');
})();
