# Illustrated cast — clothing and anatomy review

Historical artwork experiment. The user subsequently requested code-drawn
HTML/CSS characters; the current [animation test](../html-cast/README.md) uses
that approach. These complete PNGs are preserved as references.

The v3 SVG cast was rejected for clothing fit and arm design. Its numerical
joint checks did not establish visual quality. This separate proof uses complete
illustrated figures with garments, arms and hands drawn together.

Review outputs: `assets/french-conversation/previews/illustrated-cast-20261220-a/`.

- `review.html`: approved vertical caption layout, three settings and independent
  clothing selectors for Inès and Adam.
- `teacher-preview.png`, `police-preview.png`, `casual-preview.png`: scene stills.
- `wardrobe.html` / `wardrobe-preview.png`: all six complete figures for close review.
- `verification.json`: technical image/layout checks, with artwork/rigging status.

The six transparent PNGs are in `assets/french-conversation/library/v4-illustrated/`.
Built-in imagegen used the polished podcast concept as the quality/style reference
and the previous Inès/Adam concept only as a general identity guide. Costume edits
reference each character's first complete plate. Exact prompts are saved beside
each PNG and collected in `generation-prompts.md`.

## Scope

These are complete artwork plates, **not separated animation rigs**. They have
no independent head, eye, mouth or arm layers and no recorded dialogue. Do not
overlay the rejected v3 SVG clothes/arms onto them or claim numerical framing
checks establish artistic approval. Keep earlier proofs as historical references.

Review shoulder/armhole shape, sleeve taper and elbow folds, jacket fronts and
lapels, waist, cuffs, wrist transitions, hands and consistency across outfits.
After the artwork is accepted, prepare matching animation layers from this same
artwork and verify assembled poses before recording/render integration. The
approved caption layout and the future independent n8n workflow scope remain.

The review composites the complete PNGs; it does not modify them. Browser alpha
analysis registers crop viewports, and each figure keeps its aspect ratio. Text
guides remain x=72–908 and the scene meets the full-width panel at y=1140.
Earlier native room SVGs provide static background fixtures.

## Build and check

Requires the six saved PNGs and their prompt files; rebuilding the preview makes
no image-generation, Gemini or production requests.

```sh
node prototypes/french-conversation/illustrated-cast/build.mjs
```

The optional first argument chooses another output directory. With an existing
optional Playwright/Chromium runtime:

```sh
node prototypes/french-conversation/illustrated-cast/verify.mjs /absolute/path/to/playwright /absolute/path/to/chromium
```

Checks cover PNG decoding/transparency, 27 scene/clothing combinations, nine
caption groups, clipping viewports, shared scene/panel boundaries and mobile
overflow. They verify functional rendering only. Visual approval and rigging
remain pending. Existing workflows, services, saved jobs and episodes are untouched.
