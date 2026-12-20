# Technical decisions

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
- **Repair rejected scripts by section after a manual retry.** `script_repair.py` keeps the full draft and revises only failing sections with the word budget, outline and neighbouring dialogue. Each accepted section is checkpointed; a failed revision stops rather than automatically repeating paid calls. A manual retry permits at most one successful pass over five sections. The draft before repair is retained, and the full script must validate before audio. Invalid global structure falls back to a complete writing request.
- **Duration is checked before rendering.** Full scripts use pace-specific planning estimates for the French word budget, enforced before audio requests. Three- to twenty-minute full shows must also measure within ten percent of their requested duration after alignment. A mismatch stops for review; retries reuse saved audio. Extra Gemini generation remains a deliberate user action rather than an automatic quota-consuming retry. Gemini tempo is preserved.
- **Separate online and offline voice paths.** Gemini receives natural pacing directions and its recorded tempo is preserved. Local Whisper aligns subtitles and mouth cues. Offline Piper retains its own pacing behavior. See `tools/producer/pacing.py`, `narration.py` and `alignment.py`.
- **Persistent, resumable production.** `assets/episodes/` stores job state and section files so retries can reuse completed work. The editor and producer read these paths through Compose mounts. See `tools/producer/main.py` and `docker-compose.yml`.
- **Human-friendly exports are copies.** `tools/producer/package.py` assembles a dated folder after final checks. The renderer and playback continue using the original production files. This avoids changing episode references, at the cost of additional disk space.
- **CPU-first setup.** The base `docker-compose.yml` runs without a GPU. `docker-compose.gpu.yml` optionally requests a GPU for Whisper. The service falls back to CPU in `whisper-service/app.py`.
- **Use the approved motion in the current renderer.** After two accepted Remotion proofs, the same deterministic curves and 300 ms handoff easing are ported to `studio/motion.py` and drawn by `natural.py` using existing character layers. Natural animation is the podcast default; `PODCAST_ANIMATION=classic` restores the previous performer. Numerical parity is tested against a synthetic JavaScript reference. This retains existing cameras, measured teaching/caption graphics and full-episode scene support without adding Node/Chromium to production. The Remotion prototype remains available for composition experiments; native React typography and a full renderer migration remain unselected.
