# Architecture

`docker-compose.yml` defines the runtime and bind mounts. `n8n` coordinates jobs. The application has three independent creation paths.

| Path | Entry and flow |
| --- | --- |
| Folder video | `FolderVideoAuto1` in `workflows/folder-video.json` calls `ffmpeg-service/server.js`. `ffmpeg-service/folder-video.js` scans `assets/inbox/` and writes to `assets/videos/`. |
| French podcast | Planner at `http://localhost:8092` schedules topics into `tools/producer/main.py`; `/legacy` and Sheets retain immediate submission. `FrenchTopicsAuto1` in `workflows/topic-to-video.json` polls `/dispatch`, calls Gemini with the credential stored in n8n, and posts results to `/gemini/result`. The producer prepares scripts, voices and local Whisper alignment, then requests a render from `video-editor-service/editor.py`. |
| Instagram/TikTok Reels | Studio at `http://localhost:8093` queues conversations or mini podcasts up to five minutes, with topic, level and frozen appearance in `shorts_main.py`. Separate `FrenchConversationShorts1` polls this service and holds Gemini credentials. Local caption checks precede voices; Whisper timing drives browser animation, then H.264/AAC export. |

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

## Reels implementation

`tools/producer/shorts_*.py` implements the separate FastAPI queue at port 8093.
`shorts_main.py` persists settings, stage inputs and remote leases atomically.
`FrenchConversationShorts1` supplies catalog, writing and voice responses using
n8n-held credentials. Local stages resume from saved files; paid failures stop
for manual retry. The container includes Chromium, FFmpeg and the cast sources.
See [service setup/recovery](../tools/shorts-service/README.md) and
[studio controls](../VIDEO.md#instagram-and-tiktok-reels).

`shorts_script.py` requests the whole dialogue with matched `chunks[{fr,en,ar}]`
for new jobs and saves Arabic in `ar_chunks` and `ar` beside the existing arrays.
Legacy French/English chunks may regroup only at
matching sentence boundaries with all text preserved. Array sizes are directed
in prompts and checked locally rather than encoded as nested provider schema
bounds. Chromium caption preflight precedes recording. Total word budgets are
advisory; local per-turn/caption format constraints remain.

New jobs select `gemini-3.8-flash-tts` explicitly. Continuous mode sends the whole
two-speaker conversation in one voice request, with speaker/style metadata separate
from the spoken French. Native 24 kHz mono PCM WAV bytes are preserved. Saved jobs
retain their model choices and legacy raw-PCM support.

Optional custom mode uses `shorts_voices.py` to prepare slow tutor personas from
selected base voices. IDs, previews and listening approval are cached under
`assets/french-conversation/voices/`. Approved profiles use single-speaker calls
per turn. `voice-turns/manifest.json` binds original WAV hashes to script/model/
voice inputs for restart/network recovery. Assembly concatenates original PCM
frames without tempo changes, trimming or padding.

`shorts_pacing.py` records nonblocking duration/rate measurements. Writing budgets
are calibrated separately for continuous/custom delivery; voice prompts request
slow natural French without per-turn deadlines. No total-word or timing mismatch
causes an automatic rewrite/rerecord. Old timing stops reuse the WAV and cached
timing. Five minutes limits the podcast target menu, not actual-audio acceptance.

Reels pass French number/homophone normalization into the shared alignment
splitter and final word matching; the long-podcast splitter keeps its default.
Optional user-confirmed word reviews are bound to WAV/script/transcript SHA-256
hashes and leave other matching checks active.

| Saved report | Purpose |
| --- | --- |
| `voice-validation.json` | Descriptive duration/rate, `blocking=false`, unchanged audio speed. |
| `voice-generation.json` | Custom voice/turn provenance for export auditing. |
| `alignment-validation.json` | Safe error categories and mismatch turn/time references. |
| `alignment-review.json` | Optional exact-word listening confirmation, invalidated by changed inputs. |
| `remote-validation.json` | Allowlisted provider error kinds/hints; no raw provider error text. |

`prototypes/french-conversation/html-cast/` provides the connected waist-up
HTML/CSS/SVG rig; `desk-cast/` combines scene, foreground, branding and measured
captions. New jobs stack French, English and right-to-left Arabic. The two
translations use the same size. The separate Arabic SRT uses the same cue times.
The current turn sits
above the upcoming reply, which slides
at recorded handoffs. French highlights follow word times; mouth movement uses
volume/basic shape cues rather than phoneme alignment. The Node renderer captures
deterministic browser frames directly into FFmpeg. Export checks cover full media
decode, format/clocks, source audio hashes and decoded waveform correlation/lag.

Daily conversation settings freeze either-side selections from Emma/Lucas/Sophie/
Thomas/Adrien/Maxime/Karim/Camille/Léa/Hugo onto the stable emma/lucas speaker slots.
Adult/child art modules supply portraits, palettes and proportions; wardrobe layers
share joint transforms.
Voice identity follows character: Zephyr for Emma/Léa, Puck for Lucas/Hugo, Kore
for Sophie/Camille and Charon for Thomas/Karim; Adrien/Maxime reuse Puck.
`html-cast/portrait-styles.mjs` defines the eight additional portraits.
`portrait-art.mjs` supplies their shared shading and renders around the existing
eye and mouth anchors. Emma and Lucas still use the original podcast portraits.
Child delivery is prompt-directed.
Short-sleeve arms use a complete foreground skin contour, hidden rear copies and straight
cloth hems; shared hand/wrist geometry maintains the connection during gestures.

`format=podcast` uses `desk-cast/podcast-art.mjs` for warm/night/daylight sets,
optional original headphones and separate table/microphone layers. It retains
Emma/Lucas and the Reels writing/timing/export contract with one-to-five-minute
targets. Missing format settings retain conversations. Custom background copies
and independent cast/desk visibility work in both formats; title, logo and
captions remain separate overlays. Existing long-podcast job formats are unchanged.
Earlier design/voiced proofs remain isolated under the prototype and generated
preview/proof directories; they are not the production entry point.

## Persistent paths

- `assets/episodes/ep-*/` holds job state, scripts, section recordings, Whisper word times, subtitles and timelines.
- `assets/audio/episodes/` holds each combined podcast WAV. `assets/videos/` holds finished MP4s and demo outputs.
- `assets/Speak French Easy/` holds dated, readable copies of completed episodes with video, audio, subtitles, script, thumbnail and YouTube metadata draft. The production paths above remain authoritative for services.
- `assets/models/` holds local models. `n8n_data/` holds the n8n database and credentials. Both are ignored by Git.
- `assets/planner/` holds the separate planning SQLite database and its WAL files; back it up with the production assets.
- `assets/french-conversation/jobs/` holds Reels settings, scripts, recordings,
  word timing and local media. `exports/` under the same root holds verified copies
  and hash manifests. The original logo is versioned separately under
  `prototypes/french-conversation/branding/` and packaged in the Reels image.
  No social publishing is performed.
- `assets/french-conversation/backgrounds/` stores validated uploaded Reels images.
  A job freezes its own JPEG copy and character/desk visibility settings; previews and
  renders embed the image while title, logo and captions stay independent.
- `workflows/` holds importable n8n templates. The live n8n workflows can differ from templates and should be inspected before editing.

Ports and mounts are defined in `docker-compose.yml`. Detailed file formats, demonstrations and restore instructions are in `VIDEO.md`.
