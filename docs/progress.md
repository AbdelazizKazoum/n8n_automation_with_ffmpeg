# Progress

## Implemented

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

Separate French conversation shorts: the first bakery still review is under
`assets/french-conversation/previews/bakery-20261220-a/`; the revised design is in
`bakery-20261220-b/` with a 1080 × 1920 still and self-contained `review.html`.
A shared code-rendered cream panel fills the bottom 40%, with large French,
smaller English, measured bilingual chunk grouping and gold word highlighting
that preserves text positions. Offline browser checks pass all eight turns,
12 caption groups and 53 highlight positions, plus a 390px mobile review;
highlight timing is illustrative until real audio alignment exists. Its own configuration,
eight-turn beginner script, layered-art requirements and implementation plan are
in `prototypes/french-conversation/`. Visual approval is pending. No voices,
animation, new workflow or service have been built; no Gemini calls or production
changes were made. After visual review, prepare clean cutout layers and prove
approximately 30 seconds of actual-audio mouth cues, timing and phone-readable
captions before adding `FrenchConversationShorts1`.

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
