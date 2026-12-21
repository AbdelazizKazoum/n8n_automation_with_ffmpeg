# Technical decisions

## Reels

- **Timing is prompt guidance.** Plan content from observed delivery for each
  recording mode while requesting slow, clear, natural learner French. Total
  words, actual duration and measured rate do not reject production, trigger
  automatic rewrites or force rerecording. Five minutes is a selectable target,
  not a returned-audio ceiling. Reuse saved audio from old timing stops. Preserve
  tempo and keep structural/caption, transcript and media integrity checks.
- **Whole dialogue; explicit recording choice.** Write the complete coherent
  dialogue in one request. Default to one continuous two-speaker recording with
  prebuilt character voices. Optional custom slow personas require one call per
  turn because of the provider's single-speaker contract. Preview listening and
  approval precede first use; cached profiles and input/hash-bound turn receipts
  support recovery without repeating completed paid work. Join original PCM
  frames only. Neither recording mode guarantees exact pace or duration.
- **Explicit model selection with saved-job compatibility.** New Reels use
  `gemini-3.8-flash-tts`; stop clearly if unavailable, without a silent fallback.
  Keep speaker/delivery metadata separate from spoken French and preserve native
  WAV output. Saved model choices and legacy raw PCM remain supported. The long
  podcast pipeline retains its own configuration.
- **Paired captions; simple provider schema.** Request `chunks[{fr,en}]`, normalize
  to persisted French/English arrays and validate locally before recording.
  Avoid nested provider-side array cardinality bounds after the HTTP 400 incident;
  the original provider reason was unavailable, so complexity is a suspected
  cause. Repair legacy arrays only at matching sentence boundaries with every
  word retained. Forward allowlisted error kinds/hints through n8n, never raw
  provider errors or credentials. Request errors, quota and access stay distinct.
- **Verify saved speech before regeneration.** Share French number/homophone
  normalization between turn splitting and word checks. A user-listened,
  confirmed recognition error may use an exact per-word review bound to the
  WAV/script/transcript hashes; retain all other matching checks. Local retries
  reuse recordings. Paid failures require an explicit retry; timing differences
  alone do not request another call.
- **Identity follows selection; slots remain stable.** Daily conversations offer
  Emma, Lucas, Sophie, Thomas, Adrien, Maxime, Karim, Camille, Léa and Hugo on
  either side, including repeated pairings. Artwork, age-aware writing and voice follow identity; mirroring and
  the persisted emma/lucas timing slots follow position. Child delivery uses
  established voices, not dedicated child models. Mini podcasts retain Emma/Lucas.
- **Additional appearances are fixed presets.** Add distinct hair, beard and skin
  combinations as new adult characters using the shared rig and existing voices.
  Keep the original portraits and processing stages; each job freezes its chosen
  identities. Hair/beard/skin customization controls are not introduced.
- **Shared connected artwork and independent layers.** Use the accepted waist-up
  HTML/CSS/SVG rig, original podcast portraits and deterministic motion. Keep
  joints/hands shared across outfits and ages. Short sleeves need straight hems
  and a complete foreground moving arm, with hidden rear copies to avoid torso
  occlusion. Background, cast, desk/table, title, logo and captions remain separate.
  Freeze uploaded images and appearance per job; hide cast/desk independently
  while retaining branding, bilingual captions and voices. Old jobs keep saved
  defaults. Flattened/generated-art experiments remain references.
- **Mini podcasts share the Reels contract.** Fit warm/night/daylight podcast
  artwork above the vertical captions, with optional headphones/microphones/table.
  Adapt welcome/examples/recap writing to one-to-five-minute targets and the same
  bilingual turn contract. Keep the long-podcast jobs and renderer separate.
- **Independent pipeline and actual recording clock.** Port 8093 and
  `FrenchConversationShorts1` retain separate jobs, leases and exports. Check
  measured caption fit before recording; use local Whisper timing for highlights,
  handoffs and approximate audio-driven mouth movement. Branding uses the
  versioned original channel PNG. Export verified H.264/AAC and supporting files
  with hashes. Phoneme-accurate lips and social posting remain outside scope.

## Other pipelines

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
