# Technical decisions

- **Separate vertical conversation project, visual review first.** Start with a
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
  captions and topic labels in code. The offline HTML review is a design proof;
  its illustrative highlight clock must be replaced with actual audio timings
  for rendered episodes. No new service or n8n workflow is activated by this proof.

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
