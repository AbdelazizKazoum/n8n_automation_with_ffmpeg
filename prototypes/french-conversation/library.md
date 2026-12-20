# Reusable cast and location library

The generated v1 assembly below was rejected for poor body-part fit. Current work
uses the [HTML/CSS Emma/Lucas rig](html-cast/README.md). Complete PNG artwork is
retained as a previous experiment. The v3
SVG garments and arms were also rejected. Six complete painted figures are under
artwork review before matching animation layers are prepared. The podcast body
test remains a construction reference. Keep v1 as a historical art experiment.

The approved caption layout remains shared. Media lives under ignored
`assets/french-conversation/library/v1/`; the registered asset contract is
`asset-library.json`. Built-in imagegen generated/edited the artwork, with exact
prompts saved beside each PNG and indexed in `generation-prompts.md`.

## Earlier v1 assets

| Asset | Implemented |
| --- | --- |
| Alex | Same brown-haired head in both outfits; cream/sage baker and white/burgundy waiter |
| Léa | Same chestnut-bob head; navy sweater and terracotta cardigan |
| Face controls | Individually registered eyes, blink, smile/surprise eye sprites; eight rest/speech mouth sprites |
| Arms | Separate upper and lower pieces, nested shoulder/elbow transforms, rest/open hand variants |
| Bakery | Empty room, separate foreground counter and croissant tray |
| Restaurant | Empty room, separate foreground table and blank menu |

Original atlases are kept intact. SVG viewports select registered regions at
render time; PNGs are not cut up or rewritten. Runtime alpha scans locate sprite
bounds and reject opaque/empty atlases. The wardrobe has manually registered
regions because generated pieces did not stay exactly inside the requested grid.
Skin backing fills eye sockets underneath the head plate. Each eye is separately
placed so feature spacing and blink height do not depend on atlas cell spacing.

`rig-motion.mjs` supplies deterministic small head/shoulder motion, blinking and
a sparse palm gesture. Non-speaking mouths stay closed. Explicit aligned viseme
and blink overrides are accepted; the current automatic speech cycle is only a
visual test, not phonetic lip sync. Closed lips can also be requested during a
speaking turn for pauses. The source sampler is checked offline with four tests.

## Adding a topic

1. Add an empty room plate and optional transparent foreground furniture. Use
   compatible warm light, eye-level perspective and the current character scale.
2. Reuse the existing head/facial atlas. Prepare new torso, sleeves and lower-arm
   pieces together when clothing changes, with painted overlap at neck and joints.
3. Register source regions, face landmarks and pivots; check the assembled figure
   through blinks, all mouth poses and the full small gesture range.
4. Add scene/outfit entries to the library contract. Future episode jobs should
   select approved IDs and assign voices/dialogue, keeping character identity
   separate from the role played in the story. The review currently adapts the
   original bakery speaker IDs; restaurant mode demonstrates visual reuse.

Single three-quarter views are supported. Clothing and skin shape seams still
need visual review for each new combination. Full head turns, freely generated
poses, complex object transfers, a third character, recorded voices and an
automated artwork-to-rig pipeline are not implemented. Existing furniture props
are stationary; the alternate far arm currently shares the rest-hand sprite.

## Build and verify

Run `node prototypes/french-conversation/build-rig-preview.mjs` from the repository
root. It writes a self-contained browser review and an asset guide to the separate
preview directory declared in the manifest. It preserves the approved earlier
still. The optional first argument chooses another output directory.

`node prototypes/french-conversation/rig-motion.test.mjs` runs the pure offline
motion checks. Browser verification uses an existing optional Playwright runtime:

```sh
node prototypes/french-conversation/check-rig-browser.mjs /absolute/path/to/playwright /absolute/path/to/chromium
```

This checks scene/clothing combinations, mouth ownership, blink overrides,
caption wrapping, exact approved lower-panel pixels and mobile overflow. It
saves stills, source hashes, registrations and `verification.json`. `--frames`
also captures an eight-second silent motion proof at 12 fps, with illustrative
caption highlighting. These frames are for review, not a production episode.

Real recording, French viseme alignment, stable voice assignment and a reviewed
30-second clip are the next integration step before building the independent
`FrenchConversationShorts1` workflow/service. Existing podcast services, workflows,
persisted jobs and output paths are not involved in the library proof.
