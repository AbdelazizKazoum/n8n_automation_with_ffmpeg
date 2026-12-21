# Progress

## Implemented

- User now requests prompt-only duration/pace guidance with no blocking timing
  checks. Voice reports are descriptive (`blocking=false`); requested duration,
  speaking rate and total word count no longer stop production, trigger a rewrite
  or force rerecording. Old timing stops reuse their original WAV on retry.
  Continuous writing budgets now reflect measured output (~130 words/min):
  195/228/260 words for 90/105/120s, with narrow prompt guidance only. Custom slow
  voices use ~105 words/min content budgets. Both paths request unhurried learner
  delivery without per-turn deadlines. Five minutes remains a selectable/prompt
  target rather than a returned-audio rejection. WAV integrity, caption fidelity,
  transcript matching and media verification remain enforced. Deployment and
  recovery of the current saved recording pending; no tests or new Gemini calls.

- A fresh Reels script request returned HTTP 400 after the paired-caption schema
  added nested array cardinality bounds. Removed provider-side minItems/maxItems
  while keeping paired-object structure, prompt turn targets and all local
  content/caption checks. This follows Google's schema-complexity guidance; the
  previous worker discarded 4xx bodies, so the original provider reason is not
  available. The worker now forwards only allowlisted error kinds/hints;
  `remote-validation.json` distinguishes bad requests from quota/access failures
  without publishing provider text. Rebuilt/activated while idle and updated the
  Reels worker in place, retaining its credential reference. One controlled
  writing retry succeeded: the full 163-word dialogue and caption preflight pass.
  Recovery paused before recording with no voice request added. Source/JS/JSON
  checks pass; no test suite run. The original rejected request is retained.

- The latest writing failure is a caption boundary mismatch in turn 3 (three
  French fragments, two English); the whole 24-turn script was already written
  in one request and no voice call was made. New writing schemas pair `fr`/`en`
  inside each chunk object, while persisted scripts keep their existing arrays.
  Legacy mismatches may regroup only at matching complete sentence boundaries
  within caption limits, preserving all text. The saved draft repairs locally.
  Continuous two-speaker recording is again the default; custom slow voices
  remain an explicit separate-take option, with existing profiles/jobs retained.
  Continuous requests contain the entire dialogue and no caption-fragment pauses.
  The word guide allows 10% around its estimate; actual pace/duration checks
  remain enforced. Rebuilt/activated while idle and recovered the saved 175-word
  draft with all French/English text intact; normal caption preflight passes.
  The job offers Continue saved dialogue with continuous recording selected and
  no writing/voice calls added. Original response and other job states are
  unchanged. Syntax/diff checks pass; no test suite or new recording run.

- User chose to stay with Gemini and prepare slower custom voices. New Reels
  use cached French tutor personas remixed from each character's base voice.
  First use creates previews and stops for listening review before recording;
  approval is reused with the profile. Dialogue is synthesized one turn per call,
  checkpointed by script/model/voice hash, then joined as original PCM frames
  with no speed edits or added silence. Network recovery retains completed turns;
  explicit rerecording archives a rejected take and its turn checkpoints.
  Existing one-take jobs remain readable; a stopped 3.8 voice retry adopts the new
  flow. Provider resources and previews are retained under `voices/`.
  Syntax/diff checks pass; regression checks updated but not executed.
  Rebuilt/activated while idle and prepared the current Reel's two previews with
  exactly two custom-voice creation calls. Local Whisper estimates 111.6/101.4
  overall wpm and 116.5/104.2 within spoken spans. Both preview URLs play; the
  job is paused for listening with no dialogue-turn calls yet. The original
  rejected WAV is archived byte-identically, and other job-state hashes match.
  Preview pace is measured; the complete dialogue still needs generation/review.

- The next Reel produced two original takes of 85.1s and 82.66s for a 120s
  target (182 words), despite timed metadata, pause tags and retry feedback.
  Both were correctly stopped at voice; generation pacing remains unresolved.
  Google documents approximate prompt-driven pacing with no numeric rate control.
  Slower designed/remixed Gemini voices require per-turn synthesis for dialogue;
  they do not guarantee exact duration. The user selected slower Gemini custom
  voices. No additional Gemini call or audio edit was made during diagnosis.

- Diagnosed the latest two-minute Reel: its original Gemini recording is 70.17s
  for 218 words (186 overall wpm; 233 within spoken turns), despite the saved
  slow-style metadata. New Reels use a duration-specific script budget, a single
  bounded length revision that must succeed, 95–110 spoken-wpm directions,
  per-turn time budgets and Gemini-generated short phrase/handoff pause tags.
  Original duration must be within 10% of the selected target (108–132s for 2m),
  overall pace at most 120 wpm, and aligned spoken turns at most 130 wpm.
  A failed take stops before rendering; explicit Record again with Gemini keeps
  the old take/timings in voice-attempts and sends measured feedback. Cached
  timings are cleared only for that manual rerecord. Audio is never slowed,
  padded or cut by editing. The saved failed take is correctly rejected in
  read-only diagnosis. Rebuilt and activated while idle; deployed health, pacing
  plan and manual rerecord/report controls are correct. Existing job-state hashes
  are unchanged. Python/JavaScript syntax and diff checks pass; regression checks
  were updated but not executed. No new recording or paid Gemini request run;
  the revised delivery still needs a fresh recording/listening review.

- Reels writing prompts now explicitly ask for basic everyday vocabulary, simple
  grammar and short, easy-to-follow sentences at the selected learner level.
  Writing and both modern/legacy voice directions share a slow 115–125 wpm aim;
  voices request clear word endings, natural liaisons, brief pauses and a warm
  conversational tone without rushing, mumbling or robotic delivery. Applies to
  conversations and mini podcasts. Rebuilt and activated while idle; startup
  health and deployed directions are correct, and saved job-state hashes are
  unchanged. Source syntax/diff checks pass; no tests, samples or Gemini calls
  run. Actual speech quality still needs listening review on a fresh recording.

- New Reels, including mini podcasts, select Gemini 3.8 Flash TTS explicitly.
  Requests use one verbatim French part per turn, speaker/delivery metadata and
  the selected character voices, without unsupported sampling parameters.
  Original 24 kHz mono PCM WAV responses are validated and retained byte-for-byte;
  legacy raw PCM and frozen model requests remain supported for saved jobs.
  Missing model access stops discovery before paid generation instead of silently
  selecting the previous model. The saved account catalog lists the new model.
  Rebuilt and activated while idle; startup health and deployed model setting
  are correct, and all existing job-state hashes are unchanged. Source syntax
  and diff checks pass. No test suite, sample recording or Gemini call run;
  delivered voice quality remains unreviewed until the next real recording.

- Reels turn cuts now use the same French number/homophone normalization as
  final word verification; the shared podcast splitter keeps its default.
  Alignment failures expose safe categories, turn/time when available, and
  Saved audio/Script links instead of only a generic service error. An optional
  listening review records individual user-confirmed words and binds them to
  the exact WAV, script and cached transcript hashes; other checks remain active.
  Rebuilt and activated while idle. Recovered the current stopped Reel through
  alignment, rendering and export using the saved inputs and one word confirmed
  by the user. Full media decode passes, audio lag is zero, decoded correlation
  is 0.99839 and all export hashes match. WAV/script/transcript hashes and Gemini
  request counts are unchanged. No automated test suite or new recording used;
  older stopped jobs remain paused.

- Fresh Reels setup instructions now explicitly start Whisper alongside the
  Reels service, with the correct `/` readiness URL and saved-audio retry steps.
  The previous `--no-deps shorts-service` command could omit the aligner on a
  second machine. The other machine's failure still needs its own error evidence.

- Reproduced the short-sleeve upper-arm defect visually in the live preview:
  torso occlusion and the forearm-only clip left a rectangular cut above the
  elbow. The complete moving bare arm now paints once above the torso, with its
  rear copy hidden. The inside elbow follows the offset-line intersection to
  remove a concave notch. Inspected before/after screenshots across five
  appearances: T-shirt, striped, swapped adults, children and the new adults,
  including left/right speaking poses. Normal preview caption preflight passes;
  no automated test suite, recording, production job or Gemini request used.
  Rebuilt and activated while idle; startup health is OK. Captured and visually
  reviewed both speaking poses again from the deployed preview without overrides.

- Short-sleeve openings now have a straight hem and stripe. The moving sleeve
  has a separate foreground cloth layer so the torso cannot interrupt its hem;
  its rear cloth copy is hidden to avoid doubling the edge. Arm/hand geometry
  and motion retain the previous refinement. Preview cache version updated.
  No tests, sample renders or Gemini requests run for this adjustment.
  Reels service rebuilt and activated while idle; startup health is OK.

- Short-sleeve Reels arm art now has its own tapered skin outline, rounded
  elbow, hand-sized wrist and an overlapping wrist bridge. Arm/hand shading
  shares the wrist's coordinate frame to avoid a color seam during gestures.
  Foreground clipping follows the smaller elbow, sleeve hems are refined and
  striped tees carry the stripe onto the sleeve. The shared fix covers adults
  and children, including polos. Preview cache version updated. No tests,
  sample renders or Gemini requests run; visual review remains with the user.
  Reels service rebuilt and activated while idle; startup health is OK.

- Daily Reels add Sophie (woman) and Thomas (man) on either side, with new
  portraits, palettes and separate Kore/Charon voice selections for two-woman
  or two-man dialogue. All six characters can wear T-shirts, striped T-shirts,
  polos, hoodies and casual outfits; adults retain blazer/police choices.
  Short-sleeve art uses exposed arms on the existing connected rig. Children
  now have enabled wardrobe controls, with per-character choices remembered
  while editing. Old jobs keep their saved cast/outfits. No tests, sample
  renders or Gemini requests run for this change; new art and voice delivery
  still need visual/listening review.
  Reels service rebuilt and activated while idle; startup health is OK.

- Daily Reels now offer all four characters independently on either side.
  The selected portrait, palette, glasses, fitted cap and voice assignment
  follow character identity; side controls mirroring and the stable speaker
  slot. Swapped adult/child pairs and repeated characters are supported.
  Old jobs keep their frozen placements. No tests, examples or Gemini requests
  run for this change, following the user's preference.
  Reels service rebuilt and activated while idle; startup health is OK.

- Daily Reels add selectable child characters: Léa (girl, left) and Hugo (boy,
  right), with Emma/Lucas and mixed adult/child pairs still available. New faces,
  hairstyles and everyday sweatshirts use smaller proportions on the existing
  connected animation rig. Selection updates previews, persists per job and
  guides age-aware writing and voice directions; timing speaker IDs stay stable.
  Existing jobs and mini podcasts keep their adult cast. No tests, sample renders
  or Gemini requests run for this change; child art and voice delivery still
  need user review with a fresh recording.
  Reels service rebuilt and activated while idle; startup health is OK.

- Reels **Mini podcast** format adds warm studio, night booth and daylight lounge
  artwork fitted to the vertical caption layout, using original Emma/Lucas
  portraits and the approved HTML/CSS rig. Headphones and microphones are
  optional; custom images and independent character/table visibility remain.
  Podcast scripts use a compact welcome, examples and recap, with 1–5-minute
  targets, scaled word/turn budgets and a five-minute audio/export ceiling.
  Existing conversations and the separate long podcast pipeline retain their
  behavior. No tests, sample episodes or Gemini requests run for this change;
  fresh podcast artwork, speech and five-minute production still need review.
  Reels service rebuilt and activated while idle; startup health is OK and the
  existing n8n worker remains active.

- Reels have separate **Show characters** and **Show desk** switches, so the
  counter can be removed while keeping the hosts. Both choices persist per job
  and update styling previews. Existing jobs retain their saved appearance.
  Reels service rebuilt and updated while idle.
  No tests or example renders were run for this change, as requested.

- Reels studio accepts uploaded PNG/JPEG/WebP backgrounds and can hide the entire
  character/desk foreground while retaining the title, logo, bilingual captions
  and voices. Preview follows both choices; jobs freeze their own image copy and
  exports include it, with portable embedded reviews. Existing jobs keep their
  original defaults. Seventeen offline checks and desktop/mobile browser checks
  pass; a separate cached 22-second background-only render passes full decode,
  caption/title/logo checks, audio verification and packaging without paid calls.
  Deployed while idle; live desktop/390px/320px checks pass and health is OK.

- Reels show the episode title in a larger header. Chromium fits the full
  title over one or two lines and checks clearance from the watermark before
  rendering.

- Reels captions show the current turn above the upcoming reply. The reply
  slides into the top position at each recorded handoff. The studio preview
  includes playback for reviewing the motion.

- The Reels police uniform has individually fitted caps for Emma and Lucas.
  The caps follow head animation in the Scene preview and new renders.

- Reels Scene preview loads automatically before a topic is entered and follows
  background, wardrobe, level and name changes. Updates are debounced and serialized
  so the latest selection wins; loading/errors and a manual retry are visible.
  Preview caching uses appearance only and publishes validated HTML, avoiding
  partial-build cache hits. The entire scene scales to narrow mobile screens.
  Deployed while idle; 14 offline checks and live desktop/390px/320px browser
  checks pass, including initial load, styling changes and error recovery. No
  Gemini requests or new production jobs were used for this preview verification.

- The original Reels channel logo and provenance are now versioned under
  `prototypes/french-conversation/branding/`. Shared branding configuration uses
  that source, and the existing Docker copy packages it with the service. Ignored
  generated assets are no longer required to supply the logo.

- Independent Reels studio/service at 8093 and `FrenchConversationShorts1` n8n
  template: topic, level, 90/105/120s target, backgrounds, outfits and names;
  constrained bilingual scripts, one bounded text length revision, caption checks
  before recording, fixed two-speaker voices, local Whisper timing, approved
  HTML/CSS motion and verified 1080 × 1920 H.264/AAC exports. Atomic separate jobs
  resume local stages and retain remote leases; failures stop for manual retry.
  Exports include subtitles, audio, dialogue, thumbnail, interactive review,
  metadata and hash manifest. Duration outliers are shown without changing tempo.

- Local React/TypeScript/Vite planning app: topic editing/duplication/bulk entry,
  collections and queue order, presets/custom host styling and existing preview,
  individual dates and weekly creation schedules, intended publication dates,
  real production stages/errors, playback and downloads. Separate SQLite plans
  and a backend scheduler survive browser closure and producer restarts. Durable
  reservations prevent duplicate handoffs and freeze styling. Timezone and
  catch-up/skip contracts are documented in [planner.md](planner.md). Development
  verification passes 40 backend checks (18 planner), seven frontend flows,
  TypeScript/Vite and container builds, nonroot startup, and mocked desktop/mobile
  browser checks. Tests use temporary stores and no real production requests.

- Docker Compose services for n8n, folder rendering, podcast production, animated editing, local Qwen and Whisper.
- Scheduled folder-to-video workflow and scheduled topic-to-video worker. A separate manual Sheets entry can queue Gemini topics. The original single-host workflow remains separate.
- Speak French Easy Studio with levels, natural or slower speaking choices, visual presets, wardrobe controls and preview.
- New Gemini podcast jobs request one complete five-section beginner script and two-host section recordings. The producer aligns the recording with Whisper, adds bilingual subtitles and renders an animated video. Gemini audio speed is preserved for every speaking setting.
- Gemini writing gives explicit bilingual caption budgets and asks for more matched caption pairs while preserving the full conversation and word budget. Punctuation splitting checks each resulting pair; failures report section/caption before audio. Offline regression covers 15-minute targets and exact spoken-text preservation across caption splits. The revised writing prompt still needs a fresh script/recording review for delivery quality.
- Requested duration and pace-specific word budgets now guide prompts without blocking scripts or recordings. The user accepts approximate timing; structural/caption checks and actual media integrity remain enforced. Old word-count failures can retry from valid saved drafts/partial progress, and old duration failures can reuse saved audio. No automatic writing expansion is triggered solely by length.
- Manual writing retries retain section checkpoints and neighbouring dialogue for structural/caption repairs, preserving the pre-repair draft. Legacy pending insertions remain compatible. Fresh generated content still needs script and recording review.
- All 52 offline producer checks pass, including advisory word budgets, durations just outside the old cutoffs and saved-draft recovery. Read-only alignment of the actual blocked recording succeeds. The producer was rebuilt and activated while idle, and the duration-stopped episode resumed from existing audio without new Gemini calls; other stopped jobs remain paused.
- Finished episodes are checked and copied into dated folders under `assets/Speak French Easy/`. Existing completed episodes were organized when this feature was introduced.
- Offline producer tests under `tools/producer/tests/` and media checks under `video-editor-service/tests/`.
- Podcast visual direction with locally drawn examples, held framing, listener reactions and larger wrapped bilingual captions. Offline proofs use saved audio/timelines and fresh output directories; see `compare_visuals.py` and `VIDEO.md`.
- Podcast quiz panels now end at the same 794-pixel boundary as the host view, trimming a 38-pixel empty legacy footer that made the two sides uneven. All 24 visual/teaching/baseline/motion checks and read-only integration across the latest episode's 132 scenes pass. The editor was rebuilt and activated while idle. Existing finished videos retain their saved frames. Other reported scene alignment issues still need a timestamp or screenshot to identify.
- Modern teaching graphics: measured phrase cards with spoken-word emphasis, numbered sentence steps, consistent quiz choices and focused repetition/listening challenges. Words share a font baseline in cards and subtitles, including accents and highlights. `teaching_preview.py` generates synthetic design proofs without recording audio or changing episodes.
- Isolated 30-second Remotion host-motion proof in `prototypes/host-motion/`: reused artwork/audio, eased blinks/gaze/mouths, restrained head/shoulder/arm movement and listener acknowledgements. Comparisons include the saved video and a current Python-rig control. Offline motion, text-baseline, teaching-layout and 62-scene saved-render checks pass. See [the review](host-motion-prototype.md); production rendering, workflow and job formats are unchanged.
- The user accepted the first prototype's more natural motion as the reference. A second 30-second daytime café proof tests different wardrobe/hair, no headphones and 11 speaker changes. It adds 300 ms pose easing at handoffs, with immediate saved speaker/mouth ownership; five motion tests, actual-segment continuity, media/sample identity and the existing renderer's 116-scene saved-asset checks pass. Fresh comparisons are under `assets/previews/host-motion-cafe-20261219-a/`.
- Approved motion is integrated into the Python editor for new podcast renders, with `PODCAST_ANIMATION=classic` as the explicit fallback. Seven Python motion checks verify prototype parity, turn/envelope metadata and fallback behavior. Natural mode passes saved checks across 178 scenes. A full 55.47-second comparison preserves audio, captions and input files; classic reference frames match the prior renderer exactly. See `assets/previews/pipeline-animation-20261219-a/` and `VIDEO.md`.
- Separate character-art polish concept in `assets/previews/character-art-polish-20261219/`, with the original reference and generation prompt. It explores more dimensional faces, hair, clothing and hands while retaining the hosts and palette. It is a single image for visual review, not layered animation artwork; production art and typography are unchanged.
- Isolated polished-art Remotion test in `prototypes/host-motion/polished/`: an 8.57-second saved conversation with two handoffs, eased portrait movement, independent blinks and speech-driven facial plates. The final review is `assets/previews/polished-motion-20261219-d/review.html`; `-c` retains the earlier crossfade test. A clean-mouth underlay supports variable lip opening without a doubled outline. Five motion tests and complete audio/media/input-integrity checks pass. This remains a limited single-view portrait proof with resting hands and heuristic lips; a fully articulated rig and production integration are still outstanding.

## Current state and next work

Separate French conversation shorts: captions and connected construction are
accepted. After rejecting the v3 clothes/arms, the user clarified that characters
must be made in HTML/CSS like the podcast prototype. The latest explicit choice
is the actual Emma/Lucas cast. Current `html-cast/` reads their original portraits
as inline SVG and redraws the torso, outfits and full arms around shared joints.
Continuous tapered sleeves replace the separate rounded arm segments; cuffs and
hands move together. The waist-up figures have clear space between them. The CSS room
and approved caption layout share the y=1140 boundary. The self-contained review,
three stills and silent motion proof are under
`assets/french-conversation/previews/html-css-cast-20261220-c/`. The rig omits
legs and keeps garment hems beneath the subtitle panel; previous Inès/Adam proofs
remain in `-a`/`-b`. Browser checks pass 27 outfit/scene combinations, 144 poses,
nine caption groups, sleeve coverage from shoulder through wrist, wrist attachment,
portrait bounds, upper-body cropping, mouth ownership and mobile layout. The
sampled silhouettes maintain at least 147px separation. Original podcast source
hashes are verified. Prior
PNG artwork and other proofs are retained as references. No new
image generation, Gemini calls or production changes were made in this revision.
The user accepted this cast, spacing and rebuilt arms. New `desk-cast/` reuses
the rig with Emma behind a neutral service desk and Lucas on the visitor side.
Only the background changes between neutral, reception, police and shop contexts;
clothes, foreground and motion remain identical. Review and transparent artwork
are under `assets/french-conversation/previews/desk-cast-20261220-e/`, including
standalone HTML, an alpha PNG, an eight-second alpha WebM and a 24-second MP4.
Browser checks cover 48 motion cases, counter occlusion, background-independent
foreground pixels, actual PNG alpha, captions and mobile controls. The shared
controller preserves an exact pixel match with the accepted standing scene.
Both video exports fully decode; VP9 transparency is verified from decoded alpha,
including empty background pixels and opaque character/desk pixels.
The user then requested a smaller, two-sided text area. `dialogue-panel.js/css`
now show both messages simultaneously, with left/right names or roles, 44px French,
28px English and word emphasis on the speaking side. Automatic setting labels
(Police/Lucas) and custom labels (Boulanger/Emma) share the same layout. Matched
chunks paginate within measured box/reading bounds. Browser checks cover both
messages and label handoffs; artwork matches the accepted foreground at four
times. A longer exchange paginates into three pages with exact French/English
preservation; manual names persist across background changes. The single-caption
`-a` preview is preserved.
The next refinement removes the generic heading and heavy active outlines,
using lighter French type, quiet speaker-side markers, natural-case labels,
clearer translation spacing and authored phrase breaks. Pagination now measures
the current CSS font/line-height/padding instead of fixed numerical budgets.
The first two-bubble `-b` preview remains intact.
The user found the lighter type unclear. The `-d` proof restores 700-weight French
on both sides and darkens translations and names, keeping the cleaner layout and
phrase breaks. The lighter `-c` proof is retained for comparison.
Current `-e` embeds the user-supplied channel logo as a circular top-right
watermark (144px, top 64px, right 52px, 90% opacity), using shared branding config.
The original PNG is versioned in `prototypes/french-conversation/branding/` unchanged.
Browser checks verify original image bytes, decoding, placement and clear space
from the title, faces and captions. Transparent cast-only assets stay unbranded.
Long-caption checks preserve exact French/English text and confirm that word
highlighting does not move the layout; the updated 24-second video fully decodes.
The first voiced proof is now under
`assets/french-conversation/proofs/police-voiced-20261220-a/`: 22.13 seconds, ten
French turns, Zephyr/Puck voices and a normalized transcript match of 1.0 across
48 words. A separate inactive n8n voice-test entry reuses the existing credential;
only one TTS request was sent. Local Whisper drives word highlights and speaker
handoffs; recorded volume drives mouth opening, with basic shape cues. Audio speed
is preserved. Browser checks cover 122 frames including 62 quiet samples, every
word, nine speaker changes, caption fit and real playback. The normal silent
template remains pixel-identical. Mouth shapes are not phoneme-accurate.
The final 1080 × 1920/24 fps MP4 fully decodes with AAC audio, zero detected audio
lag and 0.99946 waveform correlation to the original recording. Visual frames
were inspected; qualitative listening review remains with the user.
The user approved this proof and requested the complete workflow. The separate
service and n8n worker are now implemented; see `tools/shorts-service/README.md`.
Saved-audio integration passes caption fit, local alignment, browser rendering,
complete decode, audio correlation and verified packaging. Desktop/mobile form
and styling checks pass with creation intercepted (no paid requests). The fresh
26-turn test `reel-4233063a9ac6` recorded 75.61s, below the requested 90–120s,
and stopped at alignment: Whisper wrote `10h` for `dix heures` and used homophone
spellings. The recording, script and transcription are retained. French number/
homophone normalization and stronger slow-speech directions are built into the
latest image. Initial deployment was blocked by an automatic approval-review
usage limit; these changes are now live with the Scene preview fix. The paused
recording has not been retried. Verify alignment from cached audio/transcription
first, then check one controlled slower recording and its final export. No verified fresh
1½–2-minute Reel has been delivered. Phoneme-accurate lips and social posting
remain outside scope.

The modern visuals and approved natural host motion are integrated into the editor;
natural mode is the podcast default and classic mode remains available. Verification
uses saved episodes without replacing finished videos or calling Gemini. New work
should begin by checking Git status and the live n8n workflow and queue.
The editor was rebuilt and activated after confirming it was idle. Its health
reports natural mode, the Studio preview works, and duplicate-render protection
was checked against an existing finished episode.

The planning app is implemented and packaged in the producer build; startup and
offline verification are in `VIDEO.md`. The live worker was active and the queue
idle during development; no production job was submitted. The polished-art
experiment is paused. Actual YouTube uploading/publishing remains a later phase.

- Review new Gemini scripts and recordings for learner level, natural delivery, voice consistency and educational accuracy. Prompt compliance and exact episode duration vary between generations.
- Review thumbnails and YouTube metadata drafts before publishing. They are generated locally from the finished episode. Uploading to YouTube is not implemented.
- Revisit storage usage as episodes accumulate, since the organized folders copy the production media.

See `VIDEO.md` for the current user workflow and verification commands. Do not infer new functionality from an old demonstration video.
