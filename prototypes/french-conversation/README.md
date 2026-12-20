# French conversation shorts

Separate educational vertical-video project. The user approved the full-width
caption design and connected body structure. The user clarified that characters
should use HTML/CSS animation like the podcast prototype. The current
[HTML/CSS cast test](html-cast/README.md) now uses actual Emma/Lucas, as explicitly
requested. Their original podcast portraits remain; torso, outfits and continuous
full-arm silhouettes are redrawn in code, with clear space between the figures.
Cast placement keeps the caption guides and shared scene/panel boundary.
The [first voiced proof](voiced-test/README.md) now provides a 22-second police-desk
dialogue with saved Gemini audio, local Whisper word timing and audio-driven
animation. The user approved it. The complete independent [Reels service and n8n
workflow](../../tools/shorts-service/README.md) now accept topic, styling and
background, write a 1½–2-minute conversation and record/align/animate/export it.
The accepted cast also has a [reusable service-counter variant](desk-cast/README.md):
Emma behind a neutral desk and Lucas on the visitor side. Their clothes, artwork
and motion stay fixed while only the background determines the context.

## Review files

- `assets/french-conversation/proofs/police-voiced-20261220-a/police-voiced.mp4`:
  first real-dialogue test with ten French turns, bilingual captions, original
  voices and recorded timing. `review.html` plays the same audio; script, WAV,
  SRTs, local timing and verification are saved beside it. Mouth shapes are basic.
- `assets/french-conversation/previews/desk-cast-20261220-e/artwork.html`:
  reusable transparent desk/cast animation. `desk-cast-transparent.png` and
  `desk-cast-transparent.webm` are foreground assets. `review.html` switches
  neutral/reception/police/shop backgrounds with the same foreground and two-sided
  dialogue boxes: both speakers visible, configurable names/roles, 44px French,
  28px English and highlights only on the speaking side. The prior single-caption
  desk design remains in `desk-cast-20261220-a/`, and the first two-box version
  in `-b`. The refined panel has bold French, darker translations, quiet speaker cues and French
  phrase breaks. `desk-contexts-silent.mp4`
  demonstrates three contextual backgrounds.
  The supplied channel logo is embedded as a fixed top-right watermark; its
  shared configuration is `branding.json`. Transparent cast assets exclude it.
- `assets/french-conversation/previews/html-css-cast-20261220-c/review.html`:
  current waist-up HTML/CSS animation test with no legs, head/body movement, blinks, illustrative
  mouths, full-arm gestures, three settings and independent outfit controls.
  Original Emma/Lucas portraits, redrawn sleeves and wider character separation.
  `html-css-cast-silent.mp4` is the 24-second silent motion proof. No raster
  character assets, external services or packages are required to open the review.
- `assets/french-conversation/previews/illustrated-cast-20261220-a/review.html`:
  prior artwork experiment with complete illustrated figures, three scenes, six
  costume selections and the approved captions. `wardrobe-preview.png` compares
  all six figures; matching animation layers remain to be prepared after review.
- `assets/french-conversation/previews/reels-cast-20261220-a/review.html`:
  rejected v3 Inès/Adam art; retained as an earlier functional test.
  Clothing/background controls, optional alignment guides, three stills and a
  24-second `reels-cast-silent.mp4`. The scene shares the caption panel's width
  and boundary; both figures remain within the caption text's left/right guides.
- `assets/french-conversation/previews/connected-body-20261220-a/review.html`:
  accepted construction reference, using native podcast torso/shoulders and elbow-pivot
  forearms. Includes three outfits per character, scene controls, normal/larger
  movement, stills and `body-test-silent.mp4`. The lower body is covered by the
  approved captions. No new voices or real lip-sync alignment are implied.
- `assets/french-conversation/previews/reusable-cast-20261220-a/review.html`:
  earlier atlas experiment retained for comparison; its body fit was rejected.
  Switch locations/outfits, play restrained motion,
  select mouth poses and inspect blinks. `asset-guide.html` displays the artwork.
  `motion-demo-silent.mp4` is an eight-second movement proof with two speakers.
  The bakery/restaurant PNGs are assembled from separate sprites; voices and
  actual lip-sync alignment are still pending. See [the library contract](library.md).
- `assets/french-conversation/previews/bakery-20261220-b/review.html`: approved
  self-contained review with all eight dialogue turns, measured bilingual phrase
  groups and illustrative word highlighting. Open directly in a browser; no
  network or service is required. `bakery-preview.png` is the 1080 × 1920 still;
  `baker-preview.png` shows the other speaker. `bakery-scene.png` is the text-free
  scene plate edited with built-in imagegen; `scene-edit-prompt.txt` records the
  exact prompt. `verification.json` records browser layout checks.
- `assets/french-conversation/previews/bakery-20261220-a/bakery-preview.png`:
  previous flattened visual concept, generated using the built-in image-generation tool
  and refined once for caption insets. Native size is 941 × 1672 (near 9:16),
  not yet a rendered 1080 × 1920 deliverable. `bakery-concept-v1.png` retains
  the initial image separately.
- `generation-prompts.md` beside the image: exact initial and revision prompts;
  `generation-prompt.txt` and `revision-prompt.txt` retain them individually.
- `verification.json` beside the image: PNG integrity, config/speaker/chunk
  checks, actual dimensions and pending audio/animation limitations.
- `preview-config.json` here: separate canvas, character, caption and output design.
- `bakery-script.json` here: original beginner dialogue, translations and proposed
  matched caption chunks. No timestamps or audio are implied by this draft.

Generated media stays under the existing ignored `assets/` tree. Reels jobs and
exports now use the separate service and importable workflow described above.
Production podcast and folder inputs, saved jobs and completed videos are untouched.

## Design and phone readability

Target video: 1080 × 1920 at 24 fps. Hold a warm, uncluttered conversation two-shot
with distinct character silhouettes and clothing appropriate to the topic. French
is the primary caption, with a smaller English translation and a speaker label.
The reusable cream dialogue panel fills the entire lower frame, x=0–1080,
y=1140–1920, with a gold top edge. Text uses x=72–908, stays above y=1672 and
leaves the remaining lower panel clear. The original single-message proof uses
70px French and 38px English. The current desk dialogue variant shows two named
message boxes, with 44px French and 28px English. Each language has at most two
measured lines per box, with a combined-height budget and matched pagination.
These design insets are not a
guarantee for every platform overlay; check actual phone previews before delivery.

Captions and the topic header are now typeset separately from the generated art.
`preview-template.html` and `preview.js` define the shared layout; location, cast,
dialogue and sizes come from configuration/data. Adjacent matched script chunks
are grouped only while both languages fit, keeping phrase boundaries on separate
lines; oversized chunks require splitting
instead of smaller fonts. A gold background highlights the current French token
without shifting its baseline or wrapping. The preview provides a no-highlight
state for silence. Its 430ms word demo is illustrative, not speech alignment;
future video renders must use actual audio word timings and speaker ownership.

Rebuild the review after changing layout, configuration or script:

```sh
node prototypes/french-conversation/build-preview.mjs
```

Optional arguments are a PNG scene plate and an output directory (paths relative
to the repository root). The output HTML embeds the art and needs no npm packages.
`?export` shows the exact 1080 × 1920 frame without review controls. The still
does not establish sync or pacing. The English line can be omitted in future
renderer integration if device review finds it too small.

## Reusable characters

Current characters are live HTML/CSS components in `html-cast/`, using actual
Emma/Lucas portraits read from the original podcast source. Rebuilt outfits retain
the same body dimensions and shoulder/elbow/wrist positions; each sleeve is one
continuous outline, with the cuff and hand attached at the wrist. Heads and vector
eyes/mouths move independently. CSS creates the static room. The original
approved podcast-prototype motion functions supply deterministic talking and
listener poses. See [construction and verification](html-cast/README.md).
Complete PNG paintings in `library/v4-illustrated/` are a previous artwork
experiment. The rejected v3 SVG clothes and older atlas proofs are also retained.

Build the separate cast review with Python 3, Node and no npm dependencies:

```sh
node prototypes/french-conversation/html-cast/build.mjs
```

The script does not activate n8n, call Gemini or modify finished episodes.

## Original implementation plan (now integrated)

1. Extend the separate offline 9:16 rig composition into a rendering service. Reuse approved
   blink/head/listener motion ideas from `video-editor-service/studio/motion.py`
   and measured wrapping from `studio/captions.py`, behind a new vertical layout.
   The current encoder and caption sizes are landscape-specific; do not change
   their production defaults. The selected character construction is HTML/CSS;
   evaluate browser frame capture or Remotion for this separate renderer using
   the deterministic time API already provided by `html-cast/`.
2. Record the reviewed French with a fixed voice per character; persist audio and
   stable speaker IDs in the new job directory. Save approved takes for reuse.
   Preserve the actual recorded speed. Reuse local Whisper alignment patterns
   from `tools/producer/alignment.py` through a separate adapter, not podcast jobs.
   Whisper word timing and volume only provide approximate mouth activity:
   add French phoneme-to-viseme timing (or manually mark this small prototype)
   from the actual recording and verify lip closure, silence and speaker changes.
3. Animate approved layers, blinks, restrained talking movement, listener nods and
   sparse prepared gestures. Typeset timed caption chunks separately. Assemble
   1080 × 1920 H.264/yuv420p video with AAC audio and verify complete audio/video
   decoding, actual duration, captions, speaker ownership and phone readability.
4. Once the 30-second proof passes review, add the separate
   `FrenchConversationShorts1` n8n workflow/template, its own configuration and
   job contract: validate script → record/reuse → align → call render service →
   verify/export. Keep request credentials in n8n and generated assets under
   `assets/french-conversation/`. Expand to two/three characters, different outfits
   and locations, and longer stories after this process is proven.

The old asset-only proofs remain reproducible without Gemini calls. Production
Reels now use the separate service described above. Exact phoneme-based lips,
a third character and social publishing remain future extensions.
