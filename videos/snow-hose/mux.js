// Builds the final cut's audio from edit.js (hook line + trimmed narration) and muxes it with out/cut_silent.mp4.
// Usage: node mux.js  -> out/the-hose-that-sprays-snow.mp4
const { execFileSync } = require('child_process');
const path = require('path');
const { SEGMENTS, HOOK_AT, HOOK_KEEP } = require('./edit.js');
const out = (f) => path.join(__dirname, 'out', f);

const parts = [], labels = [];
let at = 0;
SEGMENTS.forEach(([s, e, mute], i) => {
  if (!mute) {
    parts.push(`[1]atrim=${s}:${e},asetpts=PTS-STARTPTS,adelay=${Math.round(at * 1000)}:all=1[n${i}]`);
    labels.push(`[n${i}]`);
  }
  at += e - s;
});
HOOK_KEEP.forEach(([s, e], i) => parts.push(`[2]atrim=${s}:${e},asetpts=PTS-STARTPTS[h${i}]`));
parts.push(`${HOOK_KEEP.map((_, i) => `[h${i}]`).join('')}concat=n=${HOOK_KEEP.length}:v=0:a=1,adelay=${Math.round(HOOK_AT * 1000)}:all=1[hook]`);
labels.push('[hook]');
parts.push(`${labels.join('')}amix=inputs=${labels.length}:normalize=0:duration=longest,apad=whole_dur=${at.toFixed(3)}[a]`);

execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', out('cut_silent.mp4'), '-i', out('narration.mp3'), '-i', out('hook_raw.mp3'),
  '-filter_complex', parts.join(';'), '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-t', at.toFixed(3),
  out('the-hose-that-sprays-snow.mp4')], { stdio: 'inherit' });
console.log('wrote out/the-hose-that-sprays-snow.mp4', at.toFixed(2), 's');
