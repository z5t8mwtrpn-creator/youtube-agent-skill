// Muxes out/video_silent.mp4 with the 1.1x narration. Usage: node mux.js -> out/reply-all.mp4
const { execFileSync } = require('child_process');
const path = require('path');
const out = (f) => path.join(__dirname, 'out', f);
execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', out('video_silent.mp4'), '-i', out('narration.mp3'),
  '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', out('reply-all.mp4')], { stdio: 'inherit' });
console.log('wrote out/reply-all.mp4');
