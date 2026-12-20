# HTML/CSS Reels character test

Offline Emma/Lucas rig for the separate TikTok/Instagram project. The user
explicitly selected the actual podcast characters, with rebuilt full arms and
more space between the figures, using the HTML/CSS approach. This supersedes
the Inès/Adam cast and complete-PNG character experiments; it does not
change the production podcast renderer or activate an n8n workflow.

Build the self-contained review using Python 3 and Node, without installing packages:

```sh
node prototypes/french-conversation/html-cast/build.mjs
```

Open `assets/french-conversation/previews/html-css-cast-20261220-c/review.html`.
Choose a setting, change either outfit, play the animation or scrub time. The
larger-movement control helps inspect connected arms. `?export` hides review
controls and renders the exact 1080 × 1920 frame. Three scene stills and
`html-css-cast-silent.mp4` are saved beside the review.
The characters are framed from the waist up, with no legs or belt in the rig.
The subtitle panel covers the garment hem throughout the talking motion.
Previous Inès/Adam proofs remain in the `-a` and `-b` preview directories.

## Construction

- `export-podcast.py`: reads selected trusted definitions from `studio/hosts.py`
  and `vector.py`, emitting the original Emma/Lucas portraits as SVG. It imports
  no rendering services and needs no Pillow or rasterizer. Source hashes are
  embedded for verification. Podcast files are read-only inputs.
- `characters.mjs`: live HTML parts, newly drawn torso/outfits and the original
  podcast hand shapes. No raster character or background assets are required.
- `characters.css`: fitted torso, sleeves, cuffs, neckline and three
  interchangeable outfits on identical body dimensions. The room is CSS with
  a small inline SVG illustration.
- `pose.mjs`: deterministic head, body, blink and arm poses using the approved
  podcast prototype's motion functions. Forward kinematics supplies elbow and
  wrist positions; garment changes retain the same joints.
- `arm-art.mjs`: one tapered sleeve silhouette from shoulder to cuff, bending
  smoothly at the elbow. The shoulder sits behind the torso; the same sleeve's
  forearm is painted in front. A single wrist transform carries the cuff and hand.
- `stage.js`: time control, speaker ownership, vector mouths/eyes, scene and
  clothing controls. Shared caption code retains the approved full-width lower
  panel, bilingual wrapping and word highlighting.

The fixture in `../podcast-rig/test-config.json` supplies only six short dialogue
turns and scene/outfit choices. Its legacy `customer`/`baker` IDs map to the podcast
cast here; its artwork and generated asset paths are not loaded.

Browser automation can await `window.htmlCastReady`, call
`window.htmlCast.scene('teacher')` and then
`window.htmlCast.setTime(2.4, {auto:true})`. Identical time and settings produce
the same frame. `setOutfit('emma','police')` changes clothing without rebuilding
the body. Settings are `casual`, `teacher`, `police`; optional `stress`, `mouth`
and `eyeOpen` pose overrides support inspection. Mouth and caption cues use an
illustrative clock, **not recorded audio or phonetic lip sync**.

## Offline verification and motion export

With Playwright available, supply its module directory and optional Chromium
executable when needed:

```sh
node prototypes/french-conversation/html-cast/verify.mjs /path/to/playwright /path/to/chromium
```

Checks cover 27 scene/outfit combinations, 144 poses, painted sleeve coverage from
shoulder to wrist, wrist attachment, at least 90px between silhouette bounds,
original podcast source hashes, speaker/mouth ownership, portrait bounds,
upper-body cropping, nine caption groups, shared panel alignment,
mobile overflow and browser errors. Technical checks do not establish artistic
approval. Add `--frames` to save 288 JPEG frames covering all three settings.
Encode those at 12 fps, duplicating to 24 fps for a 24-second silent preview:

```sh
ffmpeg -n -framerate 12 -i assets/french-conversation/previews/html-css-cast-20261220-c/motion-frames/%04d.jpg -an -c:v libx264 -preset veryfast -crf 18 -pix_fmt yuv420p -movflags +faststart -r 24 assets/french-conversation/previews/html-css-cast-20261220-c/html-css-cast-silent.mp4
```

This proof has no voices, audio-aligned lip sync, render service or n8n workflow.
After visual review, connect saved speech/timing to these deterministic poses
and captions, then build the separate workflow. Existing episodes remain intact.
