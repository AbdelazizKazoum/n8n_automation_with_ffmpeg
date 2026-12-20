# French conversation shorts — still review

Separate educational vertical-video project. Current milestone: a bakery still
for visual approval, with eight short speaking turns and no recording or animation.
The target is a roughly 30-second prototype, then 60–120-second stories.

## Review files

- `assets/french-conversation/previews/bakery-20261220-b/review.html`: current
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

Generated media stays under the existing ignored `assets/` tree. The proposed
job/export paths and workflow name are reserved design choices, not implemented
services or an importable workflow. Production podcast and folder inputs, saved
jobs, Compose services, templates and completed videos are untouched.

## Design and phone readability

Target video: 1080 × 1920 at 30 fps. Hold a warm, uncluttered bakery two-shot; an
apron-wearing baker and a navy-clad customer have distinct silhouettes. French
is the primary caption, with a smaller English translation and a speaker label.
The reusable cream dialogue panel fills the entire lower frame, x=0–1080,
y=1140–1920, with a gold top edge. Text uses x=72–908, stays above y=1672 and
leaves the remaining lower panel clear. French is 70px bold, English 38px;
each language is limited to two measured lines. These design insets are not a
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

## Artwork required after approval

The generated image is **one flattened illustration**, not an animation rig.
Prepare a clean background without characters and a separate foreground counter
occlusion layer. For each character, separate torso/outfit, neck, head, back/front
hair, brows, eyes/pupils, eyelids, mouth and jointed upper arms/forearms/hands.
Paint hidden neck, shoulder and elbow overlap regions so motion exposes no holes;
remove baked-in resting eyes/lips before adding replacement facial poses.
Keep aligned pivots and facial landmarks and consistent scale and light.

Prepare matching rest, open vowel, wide vowel, rounded vowel, closed M/B/P and
F/V lip poses, plus blink and smile variants. Clean line edges and alpha mattes;
check identity and alignment across every pose. Prepare a few reusable hand
poses (rest/open palm/small indication) rather than complex hand interactions.
The payment dialogue can play over simple gestures without animating coin or
croissant transfers. Locations and outfits should be separate replaceable art.

## Proposed implementation after visual review

1. Build a separate offline 9:16 composition and rendering service. Reuse approved
   blink/head/listener motion ideas from `video-editor-service/studio/motion.py`
   and measured wrapping from `studio/captions.py`, behind a new vertical layout.
   The current encoder and caption sizes are landscape-specific; do not change
   their production defaults. Choose the rendering runtime during the animated
   proof; the current Python compositor or isolated Remotion setup can composite
   prepared layers, but neither automatically rigs a generated picture.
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

No Gemini calls, voice generation, renderer deployment or workflow activation are
needed for the still milestone. Social publishing is outside scope.
