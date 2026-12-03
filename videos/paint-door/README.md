# The Paint That Makes Things Real

A 30-second vertical (9:16) animated what-if story. The whole video is drawn in code: flat 2D characters composited into a shaded pseudo-3D alley, with no AI video generation.

- `scene.js` draws the scene. It exposes `renderFrame(ctx, t)`, which draws the whole scene at time `t` (0–30 s) onto a 1080x1920 canvas.
- `index.html` is a live preview with a play button and scrubber. Open it in a browser; it plays `out/narration.mp3` if that file exists.
- `render.js` renders every frame with headless Chromium (Playwright) and encodes them with ffmpeg.

## Render

```bash
node render.js                      # -> out/video_silent.mp4 (30 fps)
node render.js --stills 5,12.5,29.9 # -> out/still_*.jpg for quick checks

# add the narrator track
ffmpeg -i out/video_silent.mp4 -i out/narration.mp3 -c:v copy -af apad -c:a aac -b:a 192k \
  -shortest -movflags +faststart out/the-paint-that-makes-things-real.mp4
```

The narration was generated with ElevenLabs (voice "George", eleven_v4), then split into three blocks starting at 0.3 s, 10.15 s and 19.95 s so each block lines up with its 10-second clip.
