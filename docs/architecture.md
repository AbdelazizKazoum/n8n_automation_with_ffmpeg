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

## Persistent paths

`prototypes/french-conversation/` starts a separate vertical everyday-conversation
project with its own approved caption layout and connected body construction.
The user explicitly selected HTML/CSS character construction. Current `html-cast/`
uses Emma/Lucas at the user's explicit request, with original podcast portraits
read as inline SVG by an offline exporter. HTML/CSS layers animate newly drawn
torso/garments and continuous vector sleeves, cuffs and hands, without raster
assets. It reuses the isolated podcast prototype's deterministic motion functions,
with shared shoulder/elbow/wrist geometry, interchangeable outfits and
clear space between the waist-up figures. The CSS room meets the panel at y=1140 and keeps
text guides. The accepted standing composition is preserved. `desk-cast/` reuses
that rig for a service counter, with Emma behind the desk and Lucas on the visitor
side. Its transparent cast/desk foreground is independent of background selection;
neutral, reception, police and shop settings retain the same clothes and motion.
It provides standalone artwork and a separate Reels review. Its dialogue renderer
puts the active turn above the next reply in named bilingual cards, with a slide
at each timeline handoff and word highlighting in the active turn. French remains bold, with darker
translations and names. Labels can follow the setting or be configured separately;
matched chunk pagination keeps both messages inside the existing reading guides.
The refined reading layout derives its fit budget from actual CSS metrics and
uses authored French phrase boundaries where they fit, without adding lesson UI.
Shared `branding.mjs`/`branding.json` embed the supplied channel PNG as a fixed
top-right watermark in desk Reels. The episode title is fitted in Chromium to
one or two lines beside the watermark. Transparent cast-only exports omit both.
The v3 SVG
clothing was rejected; the later complete PNG experiment
is retained as an earlier artwork reference. The v2 podcast-character proof
remains a construction reference; production sources remain read-only.
The older generated-atlas library is retained in `asset-library.json` and
`assets/french-conversation/library/v1/`; its body fit was rejected. Offline proofs
are under `assets/french-conversation/previews/`. Those design previews use sample
timing. `voiced-test/` adds a fixed recorded police-desk proof under
`assets/french-conversation/proofs/`: one cached n8n/Gemini recording, local Whisper
alignment and browser rendering driven by actual words, handoffs and audio volume.
The desk builder accepts optional `--recording=...`; its default rendering stays
unchanged. Mouth shapes remain approximate, not phoneme-aligned. A separate
inactive n8n entry performs only the test voice request. The approved proof now
feeds the separate `shorts-service`: `tools/producer/shorts_*.py` implement atomic
persisted jobs, constrained 1½–2-minute writing, one bounded length revision,
recording acceptance, local alignment, rendering and verified exports. The Node
renderer captures deterministic HTML frames into FFmpeg without storing frame
sequences. `FrenchConversationShorts1` supplies model discovery/writing/voice
responses with leased tickets; local stages resume after restart and paid failures
stop for manual retry. Audio tempo is preserved; duration outliers are reported.
Its container includes Chromium, FFmpeg, the existing trusted cast sources and
alignment adapter; podcast runtime and formats are unchanged. See
[service setup and recovery](../tools/shorts-service/README.md).

New Reels require `gemini-3.8-flash-tts` at catalog selection. Their voice requests
use one French text part per turn with `speechMetadata` for speaker and delivery,
and preserve the returned 24 kHz mono PCM WAV container without a second header.
Saved jobs retain their chosen models and legacy raw-PCM request/response support.
The n8n worker forwards the service's model URL/body without workflow changes.

Writing returns the whole dialogue in one request, using paired `chunks[{fr,en}]`
objects that normalize to persisted `fr_chunks`/`en_chunks`. Legacy arrays can
regroup only along matching sentence boundaries within the existing text limits.
`recording_mode=continuous` is the new default: the complete two-speaker dialogue
is sent in one voice request. `recording_mode=custom` explicitly selects the
separate-take custom voice flow; existing saved mode choices are preserved.

Array lengths are requested in the writing prompt and validated locally, avoiding
nested provider-side cardinality constraints. The n8n result bridge forwards
allowlisted error kinds/hints for non-200 responses. `remote-validation.json`
contains sanitized diagnostics exposed as Generation details; raw provider error
bodies are never forwarded to the studio.

`shorts_voices.py` prepares cached custom slow voices through the Gemini Voices
API, preserving each selected character's base voice. Cache IDs, approval and
previews live under `assets/french-conversation/voices/`. First use pauses for
preview listening. Approved voices use single-speaker calls per dialogue turn;
`voice-turns/manifest.json` binds WAV hashes to script/model/voice inputs and
supports restart/network recovery. The final WAV concatenates only original PCM
frames; `voice-generation.json` joins the export audit. Existing pending tickets
keep their one-take response contract; saved custom-mode jobs keep the custom
flow. The n8n HTTP worker's existing dynamic URL/body needs no reimport.

Reels speech requests use slow, natural learner delivery directions and optional
non-spoken handoff pause tags; no turn has a forced time budget. `shorts_pacing.py`
records duration and speaking rates as nonblocking measurements in
`voice-validation.json`, included in the export audit. Continuous writing budgets
use measured output (~130 words/min); custom slow voices use ~105. Total word
counts and durations are advisory, with no automatic length rewrite. Old timing
stops reuse the saved WAV and cached timing. No paid rerecord, speed edit or
silence padding is performed to force a requested duration.

Reels pass their French normalization into the shared turn splitter as well as
word verification. `alignment-validation.json` contains safe error categories
and turn/time references, exposed alongside saved audio and script links.
Optional `alignment-review.json` records user listening confirmation for exact
turn/token pairs, bound to WAV/script/transcript SHA-256 hashes. It never changes
the recording or global match thresholds and is included in the export audit.

Reels `format=podcast` adds three vertical studio sets from
`desk-cast/podcast-art.mjs`, a separate table/microphone foreground and optional
original podcast headphones. It shares the approved cast, motion, caption and
branding layers. Duration-specific text budgets and recording/export guards
support 1–5-minute targets without changing audio speed. Missing format fields
retain the existing conversation path; long podcast jobs keep their own format.

Daily Reels can select Emma, Lucas, Sophie, Thomas, Léa (girl) or Hugo (boy) in either slot.
Portrait, wardrobe details and voice choice follow the selected identity;
position controls mirroring and the stable audio/timing slot.
`html-cast/child-art.mjs` supplies portraits,
palette and child proportions for the shared connected rig. Persisted speaker
IDs stay emma/lucas; frozen character settings determine the art and age metadata
used in writing/voice directions. Existing jobs and mini podcasts use adults.
`html-cast/adult-art.mjs` adds Sophie/Thomas portraits and palettes;
`wardrobe.mjs` supplies new torso details. T-shirt/striped/polo outfits use a
short cloth sleeve over a tapered skin arm with a rounded elbow and hand-sized
wrist bridge. The moving bare arm paints completely above the torso in one
pass, with its rear copy hidden, preventing the shirt from masking its upper
section. Matching gradients follow the
wrist transform across the arm/hand join. The accepted joints and hand motion
remain shared. Casual/hoodie styles work for all ages; blazer/police remain
adult options. Wardrobe choices are frozen in the existing slot outfit fields.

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
