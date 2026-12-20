# Reusable animated service counter

Emma is behind a neutral counter; Lucas stands on the visitor's side. Their
accepted podcast portraits, connected full-arm animation, clothing, spacing and
desk stay identical across all backgrounds. This separate variant reuses
`../html-cast/`; the accepted standing composition is preserved.

Build with Python 3 and Node, without installing packages:

```sh
node prototypes/french-conversation/desk-cast/build.mjs
```

The user-supplied logo is versioned at
`prototypes/french-conversation/branding/speak-french-easy-logo.png` and packaged
in the Reels image. `../branding.json` configures the shared watermark: 144px, top 64px,
right 52px, 90% opacity. The builder embeds the original PNG unchanged and uses
a circular CSS viewport to hide the outer white corners. The title reserves
space beside it. Built reviews need no external image files or network access.

Outputs under `assets/french-conversation/previews/desk-cast-20261220-e/`:

- `artwork.html`: animated, transparent foreground only, without scene labels or
  captions. Open locally and press **Play character animation**.
- `desk-cast-transparent.png`: 1080 × 1140 foreground still with real alpha.
- `desk-cast-transparent.webm`: eight-second silent VP9 animation with alpha.
- `review.html`: 1080 × 1920 Reels layout with bilingual dialogue captions and
  neutral, company reception, police station and shop background choices.
  The channel logo stays in the top-right corner across all settings.
  The lower panel shows two opposing message boxes simultaneously, with names
  or roles, 44px French, 28px English and a highlight on the speaking side only.
- `desk-contexts-silent.mp4`: 24 seconds showing the same foreground animation
  over reception, police and shop backgrounds. Each context uses the same loop.
- `neutral-preview.png`, `reception-preview.png`, `police-preview.png`,
  `shop-preview.png`: complete Reels stills.
- `verification.json`: browser, transparency, source and media checks.

These are visual proofs. Mouth movement and word highlights follow an
illustrative clock; no recording or audio-aligned lip sync is implied. The
transparent WebM demonstrates movement; real episodes should render the rig
against actual speaker/word timings, rather than replaying a fixed talking loop.
An optional `--recording=...` builder argument now supports the separate
[voiced police-desk proof](../voiced-test/README.md), using actual recorded timing.
It leaves the default design previews and transparent assets unchanged.
The earlier single-caption design is preserved in `desk-cast-20261220-a/`;
the first two-bubble design remains in `desk-cast-20261220-b/`.
The lighter typography experiment is retained in `desk-cast-20261220-c/`.
The clear bold-text version without branding is retained in `desk-cast-20261220-d/`.

## Dialogue labels and text

The question and reply appear together. Names can follow the setting (Emma/Lucas,
Police/Lucas, Réceptionniste/Lucas, Commerçante/Lucas) or be edited in the review.
Editing a name disables automatic role changes; the checkbox restores them.
Names and roles support up to 32 characters per side. They do not change artwork.

`dialogue-panel.js` implements the shared caption API for the desk variant.
It measures matched French/English chunks against each message box, keeps both
languages within two lines and enforces their combined height. Longer replies
use matched caption pages; the neighbouring speaker's message remains visible.
No text is automatically shrunk. `dialogue-panel.css` keeps both boxes above
y=1672, within the original horizontal reading guides.
The refined layout uses bold French typography, darker translations, natural-case names and quiet
side markers. French lines prefer authored phrase boundaries and balance longer
single phrases; English stays beneath them. The generic dialogue heading and
heavy active-card outline were removed. Pagination reads actual CSS font, line
height and padding metrics so spacing changes retain the same fit checks.

## Reuse and layering

`artwork.mjs` draws the background and desk separately. The HTML foreground
contains only the cast and counter. CSS places Emma behind it and Lucas in front
of its near edge, so it reads as an employee/visitor exchange. The same neutral
clothes work across contexts; background changes never switch uniforms or poses.
The transparent foreground uses the same 1080 × 1140 scene coordinates as the
Reels preview; captions occupy the separate y=1140–1920 panel.
The channel watermark is a separate composition overlay, excluded from transparent
cast assets so those layers remain reusable.

After `await window.deskCastReady`, automation can call:

```js
window.deskCast.setBackground('reception'); // neutral, reception, police, shop
window.deskCast.setTime(2.4);               // deterministic frame, two 4s turns
window.deskCast.setSpeakerLabels(['Le boulanger', 'Emma']); // optional custom roles
```

Background selection changes the background and optional text labels. Characters,
desk, clothes, dialogue and current animation time remain intact. Add a new
background in `BACKGROUNDS` and `backgroundMarkup()` without redrawing the rig.
Both HTML outputs are self-contained and can be opened without a server.
`?export` hides review controls and renders at exact output dimensions.

The builder reads the original podcast portraits through the offline exporter;
production source files, existing episodes and n8n workflows remain intact.
Shared `stage.js` accepts an optional initial scene; its default standing render
was checked for an exact pixel match with the accepted `html-css-cast-20261220-c`.

## Verification and encoding

Supply Playwright and an optional Chromium executable:

```sh
node prototypes/french-conversation/desk-cast/verify.mjs /path/to/playwright /path/to/chromium --frames
```

Checks cover four backgrounds and 48 motion cases, employee/visitor occlusion,
connected sleeves, speaker ownership, caption fit, panel alignment, mobile
controls, two visible sides, role-label changes and original podcast source hashes.
Watermark checks preserve the supplied PNG's bytes, wait for decoding, verify
top-right bounds and prevent overlap with the title, faces or captions.
The accepted foreground is pixel-identical at four times across both speakers.
Foreground PNG pixels must match
exactly across all background selections. Alpha samples verify empty background
and opaque desk/character pixels. `--frames` saves 288 full-frame JPEGs. Add
`--alpha-frames` to also capture 96 transparent foreground PNGs when rebuilding
the alpha animation. The current alpha WebM is reused from the accepted artwork;
the caption-only revision does not change it.

From the output directory, encode without overwriting existing exports:

```sh
ffmpeg -n -framerate 12 -i motion-frames/%04d.jpg -an -c:v libx264 -preset veryfast -crf 18 -pix_fmt yuv420p -r 24 -movflags +faststart desk-contexts-silent.mp4
ffmpeg -n -framerate 12 -i alpha-frames/%04d.png -an -c:v libvpx-vp9 -pix_fmt yuva420p -b:v 0 -crf 25 -auto-alt-ref 0 -deadline good -cpu-used 4 -row-mt 1 desk-cast-transparent.webm
```

VP9 alpha requires a supporting player/compositor. With FFmpeg, select the
`libvpx-vp9` decoder explicitly when reading the transparent WebM; verify decoded
alpha rather than relying on the format tag alone. Use the PNG or live HTML rig
where alpha video is unsupported. No render service or n8n workflow is activated.
