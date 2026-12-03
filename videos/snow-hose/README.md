# The Hose That Sprays Snow (60 s Short)

On the hottest day of the year, Grandpa Walt's garden hose coughs out snow. Pip from next door points it at the sky, the street gets buried, and a tiny dial with a sun on it saves the day.

## How it's made
- **Backgrounds**: four plates rendered in hosted Blender on Higgsfield 3D Jutsu (free), project `0927ebbb-679b-4873-b7f8-da80362156ac`: `plates/plate_summer.png`, `plate_light.png`, `plate_deep.png` and `plate_ending.png`. Each is 1080×1920 from the same locked camera.
- **Compositor**: `scene.js` draws everything on top of the plates in canvas:
  - flat 2D characters (`characters.js`)
  - hose, nozzle and snow jets
  - snowfall, clouds and steam
  - the three close-up inserts (nozzle, tap, dial)
  - cross-fades between the snow states
- **Voice**: ElevenLabs (voice George), aligned per clip in `out/narration.mp3`.

## Render
```
node render.js --stills 8,27,50.2      # check frames -> out/still_*.jpg
node render.js                         # -> out/video_silent.mp4
ffmpeg -i out/video_silent.mp4 -i out/narration.mp3 -c:v copy -c:a aac -b:a 192k -af apad -shortest out/the-hose-that-sprays-snow.mp4
node thumbnail.js                      # -> out/thumbnail.jpg
```
Open `index.html` through any local web server to preview with the scrubber.
