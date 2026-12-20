# Architecture

`docker-compose.yml` defines the runtime and bind mounts. `n8n` coordinates jobs. The application has two active independent paths.

| Path | Entry and flow |
| --- | --- |
| Folder video | `FolderVideoAuto1` in `workflows/folder-video.json` calls `ffmpeg-service/server.js`. `ffmpeg-service/folder-video.js` scans `assets/inbox/` and writes to `assets/videos/`. |
| French podcast | Planner at `http://localhost:8092` schedules topics into `tools/producer/main.py`; `/legacy` and Sheets retain immediate submission. `FrenchTopicsAuto1` in `workflows/topic-to-video.json` polls `/dispatch`, calls Gemini with the credential stored in n8n, and posts results to `/gemini/result`. The producer prepares scripts, voices and local Whisper alignment, then requests a render from `video-editor-service/editor.py`. |

The producer is a Python FastAPI service. New Gemini podcasts use `tools/producer/full_script.py` for one five-section script and `tools/producer/gemini.py` for two-speaker recordings. Timing and word budgets guide prompts without blocking production. Manual writing retries use `script_repair.py` for structural/caption repairs and reuse valid saved drafts and partial progress. Older queued episodes and offline generation use `tools/producer/podcast.py` or `planning.py`. `alignment.py` calls local Whisper for word timing. `narration.py` writes the combined WAV, subtitles and timeline. Gemini speaking pace is prompt-driven in `pacing.py`; offline Piper has its own tempo path.

`tools/planner-ui/` is the React/TypeScript/Vite interface, built into the producer
image. `scheduler.py` persists plans and recurring schedules in a separate SQLite
database and runs a backend timer. Its durable queue reservations fix an episode
ID and resolved appearance before handoff, allowing restart recovery without
duplicate jobs. Production still runs through n8n. See [planner.md](planner.md)
for timezone, missed-date, selection and recovery contracts.

The editor is a Python FastAPI service. `video-editor-service/studio/` contains the animated hosts, sets, scenes and encoder. The producer calls its internal `/render` endpoint, then checks the MP4 and creates an organized copy with `tools/producer/package.py`. The separate `lesson-model` container runs local Qwen through llama.cpp for offline script generation. `whisper-service/app.py` loads faster-whisper with CPU fallback.

Podcast renders apply local visual direction (`studio/direction.py`) to scene copies: concrete illustrated examples, held conversation framings and restrained reactions. `studio/captions.py` measures bilingual wrapping and reserves space for text and the speaker badge. Saved jobs, timelines, voices and SRT timing retain their existing format.

Podcast dialogue uses the approved natural motion in `studio/motion.py` and
`natural.py`, drawn with the existing Python/SVG/Pillow stack. `editor.py` attaches
turn context and a visual audio envelope to disposable scene copies before encoder
workers are split. This preserves handoffs across worker boundaries. Cameras,
teaching graphics, exercise behavior and audio assembly remain shared with the
classic path. `PODCAST_ANIMATION=classic` selects the prior animation; `/health`
reports the selected mode. Non-podcast lesson renderers retain their original path.

`studio/teaching.py` and `learning_layout.py` provide the shared word, expression, sentence-building, repetition and quiz graphics. Phrase emphasis uses existing word beats; layout changes need no new producer fields or recordings.

`prototypes/host-motion/` is a separate offline Remotion evaluation outside Compose
and the render API. It animates exported host layers with current measured
teaching/caption graphics over 30 seconds of saved audio. Its optional runtime
and fresh `assets/previews/` outputs preserve production job formats and paths.

`prototypes/host-motion/polished/` separately tests the higher-detail character
concept with feathered portrait regions and generated facial-pose plates. It
uses saved dialogue and a local Remotion runtime; this single-view art proof is
not wired into the producer or production renderer.

## Persistent paths

`prototypes/french-conversation/` starts a separate vertical everyday-conversation
project with its own still-preview configuration and bakery script. Ignored art
is under `assets/french-conversation/previews/`. It currently has no service or
n8n workflow; the planned `FrenchConversationShorts1` will call a separate
rendering service after artwork, audio and animation review. See its
[design and implementation plan](../prototypes/french-conversation/README.md).

- `assets/episodes/ep-*/` holds job state, scripts, section recordings, Whisper word times, subtitles and timelines.
- `assets/audio/episodes/` holds each combined podcast WAV. `assets/videos/` holds finished MP4s and demo outputs.
- `assets/Speak French Easy/` holds dated, readable copies of completed episodes with video, audio, subtitles, script, thumbnail and YouTube metadata draft. The production paths above remain authoritative for services.
- `assets/models/` holds local models. `n8n_data/` holds the n8n database and credentials. Both are ignored by Git.
- `assets/planner/` holds the separate planning SQLite database and its WAL files; back it up with the production assets.
- `workflows/` holds importable n8n templates. The live n8n workflows can differ from templates and should be inspected before editing.

Ports and mounts are defined in `docker-compose.yml`. Detailed file formats, demonstrations and restore instructions are in `VIDEO.md`.
