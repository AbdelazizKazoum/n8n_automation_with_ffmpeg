# Technical decisions

- **Reels timing and word counts are prompt guidance only.** The user explicitly
  removed duration/pace blocks after another short take. Use measured continuous
  delivery to plan about 130 words/min of content (custom slow voices: 105), while
  voice directions remain slow, clear and natural with no per-turn deadline.
  Do not reject, automatically rewrite or rerecord for total word count, actual
  duration or measured rate. Reuse saved audio from old timing stops. Preserve
  returned tempo and keep structural, caption, transcript and media integrity
  checks. The five-minute menu limit is a requested duration, not a reason to
  reject an otherwise valid recording. This supersedes the earlier pace gates.

- **Keep Gemini's output schema inexpensive to compile.** Paired caption objects
  remain structured, but array cardinality is directed in the prompt and checked
  locally. Avoid nested minItems/maxItems that can exceed Gemini's schema state
  budget. Forward only allowlisted provider error categories through n8n; never
  expose raw error text, headers or prompts. HTTP 400 describes request rejection,
  while quota and access failures retain their own messages.

- **Whole dialogue and explicit recording choice.** The user wants coherent,
  natural dialogue generated in one prompt or sections. Keep one complete writing
  request and make one continuous two-speaker recording the default again.
  Custom slow voices remain optional because Gemini requires separate per-turn
  synthesis for them. Use paired caption objects in new model responses, normalize
  to the existing persisted arrays, and permit text-preserving sentence regrouping
  for compatible saved drafts. Do not weaken caption fidelity or manufacture
  pacing through editing; natural delivery still needs listening review.

- **Optional slow custom Gemini voices after repeated pace failures.** The user chose
  Gemini voice design/remixing over another TTS provider. Create reusable slow
  French tutor personas from the selected character's base voice, with a preview
  listening step before the first full dialogue. Custom voices require separate
  synthesis per turn. Persist each original turn and input/hash checkpoint, join
  only its original PCM frames, and retain descriptive pace/duration reports. Missing
  numeric rate control means neither persona creation nor retries guarantee exact
  pacing. Cache resources/approval and avoid replaying completed paid turns.

- **Higher-fidelity speech for new Reels.** Select Gemini 3.8 Flash TTS for both
  conversation and mini podcast formats. Use structured speaker turns and style
  metadata, preserve the original WAV and tempo, and fail clearly if model access
  is missing. Keep saved jobs' model choices and legacy request/audio support.
  No automatic paid regeneration; delivery quality still needs a fresh listening
  review. The separate long podcast pipeline retains its existing configuration.

- **Verify saved Reels audio before regeneration.** Use the same French number
  and homophone normalization for turn cuts and word checks. Report recognized
  alignment failures without publishing raw subprocess output. A word confirmed
  by the user listening to the recording may use a hash-bound per-word review;
  retain all other word, turn, whole-transcript and media checks. Never silently
  accept an unrecognized word or regenerate paid audio on a local retry.

- **Selectable cast for daily Reels.** Offer Emma, Lucas, Sophie, Thomas, Léa
  (girl) and Hugo (boy) independently on either side, including swapped and repeated pairings.
  Keep portrait, clothing details and voice choice tied to character identity,
  with mirroring and timing tied to the selected side. Draw distinct
  child portraits and everyday clothes on the existing connected rig, with
  smaller bodies and larger relative heads. Preserve emma/lucas as speaker
  slots and freeze character selection per job. Make scripts age-aware and
  request youthful delivery from the established voices without altering audio
  speed. Mini podcasts retain the adult cast. New voice directions need a fresh
  recording review before delivery quality can be claimed.

- **Shared wardrobe with connected short sleeves.** Add T-shirt, striped
  T-shirt, polo and hoodie styles for all six characters. Exposed arms retain
  the existing joint/hand transforms; a separate short cloth sleeve replaces
  full-sleeve paint and wrist cuffs. Keep adult blazer/police styles and old
  casual looks. Persist outfits in the established per-slot fields and expose
  only outfits supported by each character. Sophie/Kore and Thomas/Charon add
  distinct adult character/voice choices for same-gender conversations.
  Bare arms have a dedicated rounded contour and hand-sized wrist, with shared
  shading coordinates and an overlapping wrist bridge. Keep the established
  joints/motion. Paint the complete moving bare arm above the torso and hide
  its rear copy; a forearm-only clip hides the upper arm and causes a stepped
  cut. Join the inside elbow at the offset-line intersection to avoid a notch.
  Keep sleeve hems straight; draw the moving sleeve's cloth above the torso
  independently of the forearm clip, with only one visible cloth copy.

- **Mini podcasts inside Reels.** Add an explicit format alongside conversations,
  with 1–5-minute targets and warm/night/daylight vertical studio artwork. Reuse
  original Emma/Lucas portraits, optional podcast headphones and the accepted
  HTML/CSS animation. Keep table, microphones, room and captions separate.
  Adapt podcast welcome/topic/examples/recap writing into the Reels bilingual
  turn contract; scale prompt word budgets and request up to five minutes without
  trimming, changing tempo or blocking on actual duration. Existing Reels default
  to conversations; the separate long podcast
  pipeline and paid retry policy remain intact.

- **User-selected Reels backgrounds and optional cast.** Accept bounded raster
  uploads, normalize them to JPEG and freeze a copy per new job. Embed images
  in reviews, center-crop above the existing caption panel and preserve the
  setting as the dialogue context. Character and desk visibility are separate;
  branding, title, captions and recorded voices remain. For older jobs without
  a desk option, the desk follows their saved character visibility.

- **Independent complete Reels pipeline.** After approval of the recorded proof,
  use a separate service at 8093 and `FrenchConversationShorts1`; preserve podcast
  jobs and interfaces. Freeze topic/level/background/outfits/labels and a 90/105/120s
  target in each Reels job. Validate matched captions in Chromium before voices.
  Use duration-specific word budgets in one complete writing request, with
  nonblocking duration/pace measurements and no length-only rewrite. Preserve
  recorded tempo rather than stretching it.
  Remote errors/timeouts stop without paid retries; local stages reuse saved media.
  Export H.264/AAC plus bilingual SRT, script, audio, review, verification and hashes.
  Exact phoneme lip sync and social posting remain separate future work.

- **Separate vertical conversation project, visual review first (completed).** Start with a
  bakery still in `prototypes/french-conversation/` and generated media under
  `assets/french-conversation/`. Target 1080 × 1920; prove the 30-second design,
  voices, lip sync and captions before building `FrenchConversationShorts1`.
  Its configuration, job contract and outputs stay separate from podcasts and
  folder videos. Reuse motion/alignment ideas through adapters; preserve existing
  formats and renderer defaults. Flattened concept art requires clean background,
  facial/body layers, hidden-region cleanup and prepared gestures before rigging.
  n8n will coordinate; a rendering service will assemble videos. Social publishing
  is outside scope.

- **Reusable captions separate from scene art.** Conversation shorts use a
  full-width lower panel with measured bilingual phrases and a current-word
  French highlight. Keep generated scene plates free of lettering; configure
  captions and topic labels in code. The offline HTML review is a design proof.
  The current desk variant puts the current turn above the next reply, with 44px
  French, 28px English and word emphasis only on the active speaker. The reply
  slides up with easing driven by the preview or recording clock.
  Labels may be roles or names. Measure matched chunks and paginate longer replies
  within the same reading guides, keeping the other side visible.
  Refine reading hierarchy and phrase breaks before adding instructional elements;
  keep speaker cues quiet and derive fit checks from current CSS metrics.
  Preserve bold French and strong translation/name contrast: the user found the
  lighter-weight refinement unclear.
  Its illustrative highlight clock must be replaced with actual audio timings
  for rendered episodes. No new service or n8n workflow is activated by this proof.

- **Connected bodies in an HTML/CSS Reels rig.** The user accepted the connected
  body test and requested a separate cast, a new arm pose and scene/text alignment.
  The subsequent v3 SVG clothes and arms were rejected despite passing numerical
  checks. The user then explicitly requested HTML/CSS character animation as in
  the podcast prototype. The latest explicit direction is to reuse actual Emma
  and Lucas, superseding the separate-cast choice. `html-cast/` reads their original
  portraits as inline SVG and redraws outfits and continuous full-arm silhouettes
  around shared joints. Keep clear space between the figures and attach hands
  and cuffs to the same wrist transform. Reuse approved deterministic motion;
  keep casual/teacher/police clothes interchangeable and backgrounds replaceable
  and preserve caption alignment. Frame the cast from the waist up, omitting legs
  and keeping garment hems beneath the subtitle panel. Complete PNG paintings remain a prior artwork
  reference, not the selected animation implementation. Production art is intact.

- **Reusable service-counter foreground.** The user accepted the rebuilt cast and
  requested a desk variant whose background alone determines context. Keep the
  same neutral clothes, character motion and desk in `desk-cast/`; place Emma
  behind the counter and Lucas on the visitor side. Export the cast/desk with
  transparency, and keep contextual backgrounds and Reels captions separate.

- **Channel branding is a separate Reels overlay.** Use the user's original logo
  PNG, versioned under `prototypes/french-conversation/branding/` and included
  in the Reels image, in a fixed top-right circular viewport with shared size/position/opacity
  configuration. Reserve title space and embed the image in exported reviews.
  Keep raw cast/desk alpha assets independent of branding.

- **Prove real speech before full Shorts orchestration.** The fixed police-desk
  test uses one cached Gemini two-speaker recording through a separate inactive
  n8n voice-only entry. Align locally with Whisper, preserve the recorded speed
  and drive captions, handoffs and mouth activity from the actual timeline. Basic
  mouth shapes are an approximation; do not call them phoneme-accurate lip sync.
  Keep this optional recording path separate from default visual previews and
  production podcast job formats.

- **Local plans, backend scheduling, existing production.** React/TypeScript/Vite
  is served by the producer on port 8092. A separate SQLite store persists topic
  plans and weekly creation schedules; a FastAPI lifespan thread checks due work
  every 15 seconds. A transactional outbox saves an episode ID and resolved look
  before idempotent producer submission. The existing n8n worker remains the
  production coordinator. Dates use IANA timezones (Africa/Casablanca by default),
  with explicit catch-up-once/skip behavior. Publishing dates are informational;
  YouTube uploading is deferred. See [planner.md](planner.md).
- **Keep the approved visual production path.** The first approved natural
  animation, current graphics and corrected text remain in production. The
  polished-art Remotion experiment is paused, with its files intact.

- **n8n coordinates Gemini requests.** The producer returns request bodies to `FrenchTopicsAuto1`; the workflow holds the Gemini credential and returns the response. This keeps API credentials out of the producer and importable templates. See `tools/producer/main.py`, `gemini.py` and `workflows/topic-to-video.json`.
- **One complete Gemini script for new podcasts.** The earlier per-minute script format made exchanges repetitive. `tools/producer/full_script.py` asks for five connected sections with speaker-labelled French and English captions. Audio remains split into section requests to match the original workflow's recording approach and permit retries.
- **Repair content contracts after a manual retry.** `script_repair.py` checkpoints structural/caption repairs with the outline and neighbouring dialogue. Older valid drafts and partial revisions can resume directly without a paid rewrite. Failed content revisions stop rather than automatically repeating paid calls. The pre-repair draft is retained; malformed global structure falls back to a complete writing request.
- **Timing is prompt guided.** The user accepts approximate duration and requested that timing not block production. Pace-specific word estimates remain in the writing prompt, while word-count and requested-duration mismatches no longer reject scripts or audio. Actual audio/timeline integrity and readable captions still validate. Gemini tempo is preserved; old duration failures can retry with their saved recordings.
- **Separate online and offline voice paths.** Gemini receives natural pacing directions and its recorded tempo is preserved. Local Whisper aligns subtitles and mouth cues. Offline Piper retains its own pacing behavior. See `tools/producer/pacing.py`, `narration.py` and `alignment.py`.
- **Persistent, resumable production.** `assets/episodes/` stores job state and section files so retries can reuse completed work. The editor and producer read these paths through Compose mounts. See `tools/producer/main.py` and `docker-compose.yml`.
- **Human-friendly exports are copies.** `tools/producer/package.py` assembles a dated folder after final checks. The renderer and playback continue using the original production files. This avoids changing episode references, at the cost of additional disk space.
- **CPU-first setup.** The base `docker-compose.yml` runs without a GPU. `docker-compose.gpu.yml` optionally requests a GPU for Whisper. The service falls back to CPU in `whisper-service/app.py`.
- **Use the approved motion in the current renderer.** After two accepted Remotion proofs, the same deterministic curves and 300 ms handoff easing are ported to `studio/motion.py` and drawn by `natural.py` using existing character layers. Natural animation is the podcast default; `PODCAST_ANIMATION=classic` restores the previous performer. Numerical parity is tested against a synthetic JavaScript reference. This retains existing cameras, measured teaching/caption graphics and full-episode scene support without adding Node/Chromium to production. The Remotion prototype remains available for composition experiments; native React typography and a full renderer migration remain unselected.
