# Isolated host motion proof

This optional Remotion composition imports the existing host layers and saved
scene timing. It never runs a producer, contacts Gemini, changes a saved job or
replaces an episode. It operates separately from production services.

The default proof is exactly 30 seconds at 1080p/30 fps, starting at episode frame
1697 (56.5667 seconds). It requires an episode with saved wardrobe/background
settings and dialogue throughout that interval. The reviewed recording is
`ep-cfcc072bd84c`. Choose a fresh preview directory each time.

The follow-up café test uses `ep-5cde2f4f4e40` at 51.5667–81.5667 seconds:
daytime lighting, different outfits/hair, no headphones and 11 speaker handoffs.
The user accepted the first clip's more natural motion as the reference direction.
After both clips were accepted, the approved motion curves were integrated into
the Python editor with a classic-animation setting. This Remotion project remains
an isolated comparison/composition tool; see `VIDEO.md` for production behavior.

## Reproduce

From the repository root, install the pinned packages and browser once, then
build a separate runtime. These setup steps need internet; rendering does not.
The editor image must already exist (`docker compose build video-editor-service`
builds it without restarting a service).

```sh
npm --prefix prototypes/host-motion ci --no-audit --no-fund
(cd prototypes/host-motion && node --input-type=module -e \
  "import {ensureBrowser} from '@remotion/renderer'; await ensureBrowser();")
docker build -t sfe-host-motion-proof prototypes/host-motion
bash prototypes/host-motion/run.sh ep-cfcc072bd84c host-motion-new-review
# Optional third argument selects a different 30-second window:
bash prototypes/host-motion/run.sh ep-5cde2f4f4e40 host-motion-cafe-new-review 51.56666666666667
```

The script mounts source and saved assets read-only and runs every stage with
`--network none`. The output is under ignored `assets/previews/`. Generated
private captions, media and the manifest stay there. Both preparation and final
packaging refuse to overwrite an existing proof. A failed attempt should be
rerun into another directory. No HTTP endpoint or workflow is added.

Outputs:

- `review.html`: synchronized players; switch between saved-video and current-rig baselines.
- `comparison.mp4`: saved episode versus prototype, with one original-speed soundtrack.
- `rig-comparison.mp4`: current Python rig versus prototype, sharing held camera framing and modern text.
- `after.mp4`, `before.mp4`, `control.mp4`: full-resolution, 30-second clips.
- `review.jpg`, `after-*.png`: sampled frames for close inspection.
- `preparation.json`, `render-timing.json`, `verification.json`: measured time, source fingerprints and verification results.
- `motion-verification.json`: actual-segment pose continuity, movement bounds and speaker-switch count.

Preparation reconstructs PCM directly from the saved timeline at 800 source
samples per video frame. The clip contains exactly 720,000 samples at 24 kHz.
Final verification independently reconstructs every sample, checks decoded
before/after soundtracks are identical, counts all 900 video frames, checks
duration and rechecks source hashes. AAC encoding is lossy; the input PCM remains
exactly equal to the saved recording. The segment intentionally starts and ends
at existing timeline frame boundaries without new audio fades.

## Rig and composition choice

`studio/hosts.py` already has separate torso/neck, portrait/hair/headphones,
expression, mouth and elbow-pivot forearm layers. Emma's fringe and Lucas's beard
are baked into their portraits; sleeves/shoulders are baked into torsos. A small
2D cutout rig is sufficient for this test. Mesh deformation, generated replacement
characters and a new rigging library would require more art and identity checks.

`prepare.py` exports the actual wardrobe-specific art. `Composition.jsx` nests
the head at the original neck pivot, arms at their original elbow pivots and
eyes in the original facial landmarks. Eye geometry/colours match `hosts.py`;
eyelids, pupils and brows can move independently of rigid glasses. `motion.mjs`
provides deterministic frame-addressable motion: gradual asynchronous blinks,
smooth partner/audience gaze, small head turns, shoulder breathing, sparse eased
forearm accents and listener acknowledgements near turn endings. Adjacent subtitle
chunks from one speaker share a turn, avoiding a new gesture at every caption.
Numeric pose channels blend for 300 ms at a scene handoff so a listener's nod and
gaze can settle as they begin speaking. Mouth ownership still follows the saved
speaker immediately. The rapid café test caught and verifies this transition.
Saved mouth cues crossfade with a short smoothed audio envelope; the soundtrack
never changes speed. Mouth shapes remain heuristic, rather than phoneme alignment.

Remotion performs the actual layered animation, held cameras, teaching-panel
entry and word-timed overlay selection. Modern teaching cards and captions are
exported by the current Python modules, preserving measured wrapping, bilingual
font sizes and shared text baselines. The proof evaluates composing those graphics
in React; it does **not** claim a native React typography replacement. Illustrations
inside teaching panels are held still in this test. Subtitle height stays fixed
through a speaker turn. The control uses the same reservation; its existing
teaching camera still has the production slow push, while the prototype holds it.

Remotion's frame-based composition and local [`renderMedia`](https://www.remotion.dev/docs/renderer/render-media)
API work for this hybrid. It adds a Node build, Chromium runtime and an asset export
step; it does not automatically rig characters. Both clips received positive user
review; approved motion now runs in the existing Python production renderer.
Native React teaching typography and broader preset
parity would need separate proofs. See Remotion's [license FAQ](https://www.remotion.dev/docs/license/faq)
for the applicable terms before production adoption.

Limitations: no true head yaw, jaw deformation, separate shoulder joints, finger
motion or hair secondary motion; crossfaded visemes can soften lip edges; eye
contact remains an approximation between inward-facing 2D portraits. Listeners
are visible in conversation shots and absent in the teaching close-up. This
two-segment evaluation does not establish parity for other presets or exercises.

## Offline checks

```sh
docker run --rm --network none --user "$(id -u):$(id -g)" \
  -v "$PWD/prototypes/host-motion:/prototype:ro" \
  sfe-host-motion-proof node --test motion.test.mjs
docker run --rm -i --network none \
  -v "$PWD/video-editor-service:/editor:ro" \
  n8n-video-editor-service python3 - < video-editor-service/tests/check_baselines.py
docker run --rm -i --network none \
  -v "$PWD/video-editor-service:/editor:ro" \
  n8n-video-editor-service python3 - < video-editor-service/tests/check_teaching.py
```

Render timings are wall-clock observations of this local machine. The Python
control uses one drawing process; Remotion uses three browser workers. Browser
startup/bundling and review-still time are reported separately. This is not a
controlled renderer performance benchmark.
