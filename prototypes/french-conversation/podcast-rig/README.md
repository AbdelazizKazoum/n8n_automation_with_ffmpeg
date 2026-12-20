# Reels cast and connected upper bodies

The user rejected this v3 character artwork for garment fit and arm design.
Use the [complete illustrated cast review](../illustrated-cast/README.md) for
current art work. Keep this proof as a functional/structural reference only;
passing the checks below does not imply visual acceptance.

The connected body structure and caption design are accepted. This revision adds
Reels-only Inès and Adam: new face shapes, hair, eyes and mouths, low resting
hands, occasional open-palm gestures and caption-aligned framing. Production
podcast characters and episodes remain read-only. The earlier podcast-character
construction proof is preserved under `connected-body-20261220-a/`.

Current review: `assets/french-conversation/previews/reels-cast-20261220-a/`.
Open `review.html` for clothing/scene controls and larger test movements. Stills
cover casual, teacher and police scenes. `reels-cast-silent.mp4` demonstrates all
three settings in 24 seconds at the normal motion rate. Word/mouth cues are
illustrative; no dialogue has been recorded yet.

## How the parts fit

`reels_art.py` defines the independent character art. `export.py` writes 43 SVGs
under ignored `assets/french-conversation/library/v3-reels/` using only Python's
standard library. It makes no model/API calls and does not import or modify the
production character drawings. Source/production fingerprints are recorded.

- Both characters use the same authored torso outline, including shoulders and
  upper arms. The same outline is retained for every clothing option.
- Each outfit exports a vertical forearm with a matching sleeve/cuff and rest/open
  hand variants. It rotates at `(38,680)` after placement at `(-5,650)`; the elbow
  cap stays inside the upper sleeve. Hands rest near the hips instead of the chest.
- New portraits and facial landmarks are registered to the shared neck pivot
  `(244,375)`. Both heads remain unchanged when clothes switch.
- Torso, forearm and head share a body parent transform. Body sway therefore
  moves their attachment points together. The head has restrained local movement.
- The torso continues below the approved caption boundary. There is no isolated
  waist cut floating above the lower text panel. Hands remain above it.

Inès and Adam each have casual knitwear, a teacher blazer and a police shirt.
The police outfit adds simple fictional epaulettes/badge details. Heads remain
unchanged when clothing switches. Small native SVG classroom, reception and
everyday-room backgrounds are independent of the characters.

`preview.js` uses the approved `prototypes/host-motion/motion.mjs` sampler, with
smooth blinks, listener reactions and speaker handoff easing; forearm motion is
adapted to the new low-hand pose. The approved Reels
caption template/fonts are reused. French punctuation stays with its preceding
word. Scene-specific example captions are only for the visual test.

## Reproduce offline

`build.mjs` derives the cast origins from the caption text's x=72–908 guides.
The full scene shares the panel's width and meets it exactly at y=1140. Neither
portrait is cropped, including larger test poses. A guide overlay is available
in the review; it is hidden in exported frames. Caption fonts/colors are retained.

From the repository root:

```sh
python3 prototypes/french-conversation/podcast-rig/export.py assets/french-conversation/library/v3-reels
node prototypes/french-conversation/podcast-rig/build.mjs
```

The exporter refuses an existing library unless `--refresh` is explicitly used
for this generated test library. The Node builder needs no npm dependencies.
Its optional first argument chooses another output directory. Older proofs and
v1 artwork remain available separately.

With an existing optional Playwright/Chromium runtime:

```sh
node prototypes/french-conversation/podcast-rig/verify.mjs /absolute/path/to/playwright /absolute/path/to/chromium
```

Checks cover identical torso outlines, actual SVG alpha coverage around the neck
and elbow for both arm variants, all 27 outfit/scene combinations, 480 pose cases,
uncropped portraits, scene/panel/text alignment, caption wrapping and 390px mobile
overflow. When available, earlier v2 head hashes verify distinct portrait assets.
A passing mask check establishes covered attachment areas;
visual review of normal and larger movements is still required to judge seams
and appearance. `--frames` additionally saves 288 review frames at 12 fps for the
24-second silent clip. The report records source fingerprints and limitations.

This is an isolated character/design test. Voices, real phonetic lip sync, a render API
and the separate n8n workflow are not implemented here. The next decision is
whether the new cast, resting pose and framing match the intended visual style before
investing in recording and production integration.
