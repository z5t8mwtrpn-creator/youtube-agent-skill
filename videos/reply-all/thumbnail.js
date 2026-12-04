// Renders the thumbnail: the packed-cubicle frame plus big title text. Writes out/thumbnail.jpg
const { open } = require('./render.js');
const fs = require('fs');
const path = require('path');
(async () => {
  const { srv, browser, page } = await open();
  const url = await page.evaluate(() => {
    const c = document.getElementById('c'), g = c.getContext('2d');
    renderFrame(g, 1.5, { cx: 540, cy: 1060, s: 1.55 });
    const grd = g.createLinearGradient(0, 0, 0, 820);
    grd.addColorStop(0, 'rgba(15,20,45,0.9)'); grd.addColorStop(1, 'rgba(15,20,45,0)');
    g.fillStyle = grd; g.fillRect(0, 0, 1080, 820);
    g.textAlign = 'center'; g.lineJoin = 'round';
    const line = (txt, y, size, fill) => {
      g.font = `900 ${size}px "DejaVu Sans", sans-serif`;
      g.lineWidth = 26; g.strokeStyle = '#0b1530'; g.strokeText(txt, 540, y);
      g.fillStyle = fill; g.fillText(txt, 540, y);
    };
    line('I HIT', 230, 130, '#ffffff');
    line('REPLY ALL', 390, 150, '#ff5a5f');
    line('240 people appeared', 510, 62, '#ffd23f');
    return c.toDataURL('image/jpeg', 0.95);
  });
  fs.writeFileSync(path.join(__dirname, 'out', 'thumbnail.jpg'), Buffer.from(url.split(',')[1], 'base64'));
  await browser.close(); srv.close();
  console.log('wrote out/thumbnail.jpg');
})();
