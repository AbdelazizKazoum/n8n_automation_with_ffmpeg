# Progress

Last consolidated: 2026-12-21.

## Reels: completed this session

- Studio at port 8093 and the separate `FrenchConversationShorts1` worker support
  everyday conversations and vertical mini podcasts. Jobs preserve their settings,
  recordings and local checkpoints; exports include video, audio, bilingual
  subtitles, script, review, verification and hashes. Existing podcast/folder jobs
  and old Reels paths remain intact.
- Uploaded backgrounds are frozen per job. Independent **Show characters** and
  **Show desk** controls retain the title, channel logo, captions and voices.
  Scene previews follow styling changes before a topic is entered, support
  playback and fit mobile screens. Captions slide from upcoming to current reply;
  the title fits beside the versioned channel logo.
- Reels title and dialogue overlays now echo the logo's navy, sky blue, coral
  accents and rounded speech bubbles. The bilingual card layout and handoffs
  use the same dimensions and timing in both formats.
- The Reels caption area uses a light blue backdrop, aligned cards and a clearer
  difference between the current and upcoming replies. New trilingual cards
  use larger French text, aligned speaker labels and a tinted inset for English
  and Arabic at equal size.
- Daily conversations offer Emma, Lucas, Sophie, Thomas, Léa and Hugo on either
  side, including same-gender and repeated pairings. Identity determines artwork,
  voice and age-aware writing; persisted speaker slots remain compatible.
  Casual, T-shirt, striped T-shirt, polo and hoodie outfits cover adults/children;
  adults also retain blazer/police options. Moving short-sleeve arms now have
  connected wrists, rounded elbows, straight hems and an unobstructed upper arm.
- Four additional fixed adult presets are available on either side: Adrien
  (clean-shaven, short hair), Maxime (light stubble), Karim (bald, full beard) and
  Camille (auburn bob), with distinct skin palettes and all adult outfits. They
  reuse Puck/Puck/Charon/Kore and the connected rig, with the existing settings
  and voice processing.
- Sophie, Thomas, Adrien, Maxime, Karim, Camille, Léa and Hugo received a portrait
  art pass inspired by the podcast originals, with layered light and shadow,
  individual hair silhouettes and finer facial details. The same portraits feed
  the scene preview and video renderer through the existing animation rig.
- Mini podcasts reuse the approved cast/motion and podcast portraits, with
  warm/night/daylight vertical sets, optional headphones/microphones/table and
  compact welcome/examples/recap writing. Targets range from one to five minutes;
  the separate long-podcast pipeline is unchanged.
- New Reels select `gemini-3.8-flash-tts` explicitly and preserve its original
  WAV/tempo. Saved jobs retain their model and legacy audio support. Continuous
  two-speaker recording is the default: one complete writing request and one
  recording request for the whole dialogue. Optional custom slow personas require
  preview approval, then one call per turn; cached profiles and hash-bound turn
  checkpoints prevent repeating completed work after network failures.
- Writing requests basic, level-appropriate French and matched French/English
  caption objects, normalized to existing saved arrays. Compatible legacy caption
  mismatches regroup locally without changing words. Provider schemas omit nested
  array cardinality bounds; local structural/caption checks remain. Sanitized
  generation diagnostics distinguish request, quota and access failures. The n8n
  worker was updated/published in place, retaining its credential reference.
- New Reels request Modern Standard Arabic alongside English in the same
  writing response. The studio and rendered cards stack French, English and
  right-to-left Arabic, with both translations at the same size. Exports carry
  a separate Arabic SRT on the same cue times. Saved
  French/English jobs continue to use their existing captions.
- Duration, total words and measured rate are now prompt guidance only: no timing
  rejection, automatic length rewrite or forced rerecording. Content budgets use
  observed delivery for each recording mode; speech directions request slow,
  clear, natural learner French without per-turn deadlines. Old timing stops can
  continue with their saved WAV/timing. No tempo edits, padding or trimming force
  the requested duration. Caption/turn format, transcript fidelity and media
  integrity checks still apply. See [the user guide](../VIDEO.md#instagram-and-tiktok-reels)
  for current controls and word budgets.
- Alignment shares French number/homophone normalization across turn cuts and
  word checks. Safe diagnostics expose service errors or mismatch turn/time with
  saved audio/script links. A user-confirmed misrecognized word can use an exact,
  input-hash-bound review; all other checks remain. Setup now explicitly starts
  Whisper and documents its root readiness URL and saved-audio recovery.

## Session verification and limits

- The redesigned text area passed long-caption preflight, desktop and mobile
  handoff checks, a full offline export and live preview checks in both formats.
- Stacked translations passed desktop/mobile layout checks and an offline
  video export. Arabic appears below English at the same font size in adult,
  child and mini podcast previews.
- Arabic captions passed 37 offline Reels checks and desktop/mobile preview
  checks. A synthetic recording exercised alignment, video and full export,
  with matching SRT cue times and a hashed Arabic subtitle file. A legacy
  French/English script passed caption preflight. Adult, child and mini podcast
  previews were verified after activation. No Gemini request was made.
- The logo theme passed caption preflight for conversation, mini podcast, long
  title and uploaded background previews. Browser comparisons confirmed the same
  scene pixels with overlays hidden, as well as identical caption wrapping and
  timing. Desktop and mobile UI checks passed in isolation, and both live preview
  formats were verified after activation. No Gemini requests were made.
- The portrait refresh passed all 36 offline Reels checks and Chromium checks
  across ten pairings and 490 outfit and pose samples. The idle studio was
  rebuilt, and live previews and playback worked for all eight updated
  characters. No new recording or full Reel export was produced for this check.
- Fixed adult presets: all 36 offline Reels checks pass, including all 100
  either-side character combinations and saved identity/voice mapping. Chromium
  checked eight pairings and 392 outfit/pose samples, caption preflight and
  original adult portrait parity. Artwork was visually reviewed. The idle Reels
  service was rebuilt/activated; live selectors, playback, mobile layout and an
  intercepted creation request pass. No new recording or Gemini call was made.
- Changes were rebuilt/activated while idle. Background-only rendering and initial
  preview work had offline/browser coverage; later changes followed the user's
  request to avoid test suites and example generation. Targeted syntax/diff checks,
  real-draft caption preflight and saved-audio recovery were used instead.
- The moving-arm defect was reproduced and visually checked before/after in
  T-shirt/striped, swapped-adult, child and new-adult speaking poses, including
  the deployed preview.
- A saved caption mismatch was repaired with all text retained. One controlled
  writing retry succeeded after schema simplification; the original HTTP 400
  provider reason was unavailable, so schema complexity remains the suspected
  cause. Both recovered scripts were subsequently recorded by the user and
  stopped under the old timing policy; they should not be described as awaiting
  their first recording.
- Two custom voice previews were created and measured at about 112/101 overall
  words/minute (117/104 within speech). At last verification, the job awaited
  preview listening approval; no full custom dialogue had been recorded.
- Saved-audio alignment recovered after normalization and one listening-confirmed
  recognition correction. The latest timing-stopped Reel reached **ready** from
  its original 69.16-second recording. Full decode and export hashes pass, audio
  lag is zero and waveform correlation is 0.99948. The source recording is
  unchanged and Gemini request counts did not increase. Its requested 105 seconds
  remains an unmet prompt target, not a production error.
- A subsequent Docker check hit the automatic approval-review usage limit after
  activation. Completion was verified from persisted job/export reports. Optional
  undeployed per-turn format cleanup was reverted; source retains the deployed
  format guards. No required deployment remains pending from that incident.

## Reels: unresolved and next steps

- Review the next newly written/recorded conversation for natural learner pace,
  clarity, voice consistency and approximate requested length. The larger current
  word budgets have not been verified with fresh audio; do not claim the short/
  fast delivery problem is solved. Tune prompts from observed results without
  reintroducing timing gates or audio speed edits.
- Listen to and approve custom previews before recording a complete custom-voice
  dialogue; review turn-to-turn continuity and end-to-end recovery. Child voices
  use delivery directions on established voices, not dedicated child models.
- Review mini-podcast artwork and a real longer recording/export, including the
  five-minute target. No full five-minute production has been verified.
- Other older stopped jobs remain paused. Diagnose the other machine's alignment
  failure from its own Whisper readiness, mounts and safe job diagnostics; a
  successful recovery here does not verify that installation.
- Mouth shapes remain approximate. Phoneme-accurate lips and social publishing
  are outside the implemented scope.

## Other pipelines: existing state

Prior implementation and verification below were not rerun for the latest Reels
changes.

- Compose runs n8n, folder rendering, podcast production/editing, local Qwen and
  Whisper. Folder automation, scheduled topic production and manual Sheets entry
  remain separate from the original single-host workflow.
- The local planner supports topics/collections/queues, styling, dates and weekly
  creation schedules. Separate SQLite storage, durable reservations and a backend
  scheduler survive restarts without duplicate handoffs. Prior verification
  included 40 backend checks, seven frontend flows, builds and mocked browser
  checks without production requests. See [planner.md](planner.md).
- Speak French Easy generates one five-section script and section recordings,
  aligns locally and exports organized copies. Requested timing/word budgets are
  advisory; structural/caption repairs checkpoint valid drafts and preserve
  originals. All 52 producer checks passed in prior work, and a duration-stopped
  episode resumed from saved audio without new Gemini calls. Revised writing
  still needs a fresh script/recording review for delivery quality.
- Modern teaching graphics, measured bilingual captions and approved natural
  host motion are active. Quiz panels now align with the host-view boundary.
  Prior visual/motion and saved-episode checks passed; classic animation remains
  an explicit fallback. Finished videos retain their saved frames. See
  [the motion review](host-motion-prototype.md) and [VIDEO.md](../VIDEO.md).
- The isolated polished-art Remotion proof preserves saved audio and input files,
  but remains a single-view experiment with resting hands and heuristic lips.
  It is paused; a fully articulated rig and production integration are outstanding.

## Other pipelines: next steps

- Review fresh Gemini scripts/recordings for learner level, natural delivery,
  voice consistency and educational accuracy; prompt compliance and duration vary.
- Review thumbnail/YouTube metadata drafts before publishing. Uploading is not
  implemented. Monitor storage because organized exports copy production media.
- Natural host motion and modern teaching graphics are active; classic mode is
  available. The planner is packaged and documented in [planner.md](planner.md).
  The polished-art experiment remains paused with its files preserved.
- Other reported podcast scene alignment issues need a timestamp or screenshot.

See [VIDEO.md](../VIDEO.md) for setup, recovery and optional verification commands.
