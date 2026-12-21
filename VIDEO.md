# Automatic video creation

## Instagram and TikTok Reels

Open the [Reels studio](http://localhost:8093). Enter a topic, choose A1/A2/B1,
a 90/105/120-second target, background, speaker names/roles and each outfit.
**Scene preview** loads automatically and follows changes to the background,
outfits, speaker names and level, even before entering a topic. **Preview styling**
refreshes or retries it. **Create Reel** queues the complete job. The browser can
close while it runs.

For **Everyday conversation**, both **Left character** and **Right character**
offer **Emma**, **Lucas**, **Sophie**, **Thomas**, **Léa · Girl** and **Hugo · Boy**. Choose any character
for either side; the selected artwork and voice assignment follow that choice.
Use Emma/Sophie for two women, Lucas/Thomas for two men, or any adult/child pairing.
Léa and Hugo have their own illustrated faces, hair and
everyday outfits, with smaller proportions and the same connected animation.
Names remain editable. Character and background changes update the preview;
the cast is frozen when you create a job. All six characters can wear **T-shirt**,
**Striped T-shirt**, **Polo shirt**, **Hoodie** or **Casual**. T-shirts and polos
use short sleeves with visible arms. Adults also retain **Blazer** and **Police
uniform**. Outfit choices are separate for each side and are remembered per
character while editing the form.

Short-sleeve arms use rounded elbows, tapered wrists and a shared hand
connection during gestures, with straight sleeve openings; striped tees also
have a stripe on the sleeve. The moving upper arm stays visible between the
sleeve and elbow, without the shirt cutting a rectangular notch into it.
This artwork update appears in refreshed scene previews and newly rendered videos.

Writing follows the selected ages and everyday situation. The existing
Zephyr/Puck voices receive youthful delivery directions for child roles;
they are not separate child voice models, and fresh recordings need listening
review. Sophie uses Kore and Thomas uses Charon, giving the new adults separate
voice selections from Emma and Lucas. Mini podcasts continue to use Emma and Lucas.

New Reels in both formats use **Gemini 3.8 Flash TTS**, with delivery instructions
kept separate from the spoken French. Original audio and speaking speed are
preserved. If this model is unavailable to the connected Gemini account,
discovery stops with an access/billing message before recording. Previously
saved jobs keep their selected model and recording. To apply this update on
another machine, sync the source and run
`docker compose up -d --build --no-deps shorts-service`; the n8n workflow needs
no reimport. A fresh recording still needs listening review to judge delivery.

Writing prompts favor basic everyday French, simple grammar and short sentences
at the selected level. Voice prompts request slow, clear speech (about 115–125
words per minute), distinct pronunciation and brief natural pauses, while keeping
a warm conversational tone. These are generation directions; the returned audio
is preserved at its original speed.

Choose **Format → Mini podcast** for a vertical Emma/Lucas podcast. Select
**Warm recording studio**, **Night recording booth** or **Daylight podcast
lounge**, with optional headphones and microphones. These artworks reuse the
podcast portraits and approved animated Reels cast, fitted above the captions
in the 1080 × 1920 frame. **Show desk** controls the podcast table independently
of the hosts. Custom background uploads work in this format too.

Podcast targets are 1, 1½, 2, 3, 4 or 5 minutes. The hosts welcome listeners,
discuss the topic with simple examples and useful French, and finish with a
brief recap. A1/A2/B1, bilingual captions, the title and channel logo remain.
The actual recording determines duration; the five-minute target leaves some
writing headroom. Recordings or exports over five minutes stop instead of
being cut or sped up. Choose a shorter target in a new job or manually retry
a stopped voice request; no additional recording is requested automatically.

Use **Upload your background image** to choose a PNG, JPEG or WebP (up to 10 MB
and 20 megapixels). It fills the scene above the captions with a centered crop;
the preview shows the crop. **Conversation setting** still guides the dialogue
and default speaker roles. **Use setting background** removes the uploaded image.
Use **Show characters** and **Show desk** independently; uncheck **Show desk**
to keep the characters without the counter. Uncheck both for a background-only scene: the title,
channel logo, bilingual captions, highlighting and both voices remain.
The image and visibility choice are frozen when you create a Reel; earlier
Reels keep their saved appearance.

Select **Police uniform** for Emma or Lucas to see their fitted cap in the scene
preview and new renders. Each cap follows the wearer's head movement.

Choose **Play preview** to watch a sample caption handoff. The current line is
on top, with the upcoming reply beneath it. At each handoff, the reply slides
up and the next one enters below. New videos sync the slide and French word
highlighting to the recording.

New Reels display the French episode title in large type at the top throughout
the video. Longer titles wrap to two lines and resize to fit beside the logo.

The separate [Reels workflow](http://localhost:5678/workflow/FrenchConversationShorts1)
writes a bilingual conversation or mini podcast, validates caption fit, records French
Zephyr/Puck voices, aligns words locally, animates and exports 1080 × 1920 video.
Conversation writing targets about 200–240 French words; podcast budgets scale
with duration, reaching about 490 words at the five-minute target. Clear word-count outliers get
at most one text revision before recording. Timing remains advisory. Recorded speed is preserved. Actual
length is shown, with a note if outside 90–120 seconds. Mouth shapes are approximate.

Download the finished video, dialogue and bilingual SRT from the studio. Durable
jobs live in `assets/french-conversation/jobs/`; organized exports under
`assets/french-conversation/exports/` also contain audio, thumbnail, interactive
review, timing, verification, a metadata draft and a hash manifest. Background,
outfits and names are frozen per job. Existing podcast/folder jobs stay separate.
Uploaded images are stored under `assets/french-conversation/backgrounds/`, with
a separate `background.jpg` copy in each job and its export. Back up these with
the other Reels assets. Interactive reviews embed the image for portability.

```sh
docker compose up -d --build whisper-service shorts-service
python3 tools/shorts-service/install-workflow.py
docker compose exec -T n8n n8n publish:workflow --id=FrenchConversationShorts1
curl --fail http://localhost:8093/health
curl --fail http://localhost:5000/
```

The installer reuses the podcast's Gemini credential reference without exporting
secrets. Alternatively import `workflows/french-conversation-shorts.json`, bind
the Gemini credential and publish it. The worker polls every 15 seconds. No social
posting is configured. Stopped local stages use **Retry saved work**; remote failures
need a manual **Retry generation** after checking n8n/quota. There are no automatic
voice retries. Script/preflight errors can be edited before recording. Restarts
retain saved stages and outstanding request leases. See [setup, recovery and
offline checks](tools/shorts-service/README.md).

On another machine, local alignment needs **whisper-service** as well as the
Reels service. If it was not started, run `docker compose up -d whisper-service`.
Its readiness URL is `http://localhost:5000/`: wait for `{"status":"ready"}`;
HTTP 503 with `loading` means the model is still starting. Then use **Retry saved
work** on the stopped Reel to reuse its existing recording. If Whisper is ready
and alignment still fails, open **Alignment details**, **Saved audio** and
**Script** on the job. The error distinguishes service problems from transcript
mismatches and gives the turn/time when available. Listen before retrying a word
mismatch: a recognition error needs a reviewed correction, while different
spoken content needs separate investigation. No audio is regenerated by a local
retry. Old generic errors gain these details on retry after rebuilding
`shorts-service` with the updated source.

## Earlier Reels design proofs

The first **voiced Reels test** is
`assets/french-conversation/proofs/police-voiced-20261220-a/police-voiced.mp4`.
It is a 22-second French police-desk conversation with actual Gemini voices,
Whisper-timed bilingual dialogue, audio-driven mouth activity and the channel
watermark. Open `review.html` beside it for playback and seeking; `dialogue.wav`,
the reviewed script and both SRT files are saved there. Mouth shapes approximate
the sound. See [recording, alignment and rebuild instructions](prototypes/french-conversation/voiced-test/README.md).
This uses a separate inactive voice-test entry; production Reels use the workflow
above. Automatic publishing remains outside scope.

For the reusable service-counter artwork, open
`assets/french-conversation/previews/desk-cast-20261220-e/artwork.html`.
Emma is behind the neutral desk and Lucas on the visitor side. The standalone
artwork has a transparent background; `desk-cast-transparent.png` and
`desk-cast-transparent.webm` beside it provide reusable still/motion assets.
Open `review.html` to try reception, police and shop backgrounds with a two-sided
dialogue panel. Both named messages remain visible, using smaller French/English
text, natural French phrase breaks and a current-word highlight on the speaking side. Labels can follow the
setting (Police/Lucas) or be edited (Boulanger/Emma). The cast, clothes, desk and
animation stay the same. `desk-contexts-silent.mp4` demonstrates all three contexts. Build
with `node prototypes/french-conversation/desk-cast/build.mjs`; see
[reuse and export instructions](prototypes/french-conversation/desk-cast/README.md).
Mouth and caption timing are illustrative until recorded dialogue is connected.
The desk Reels template adds the supplied channel logo as a top-right watermark.
Its original PNG is versioned under `prototypes/french-conversation/branding/`
and included in the Reels Docker image; size,
position and opacity are configured in `prototypes/french-conversation/branding.json`.
The transparent cast exports remain separate from this branding overlay.

For the separate French TikTok/Instagram conversation animation test, open
`assets/french-conversation/previews/html-css-cast-20261220-c/review.html`.
Emma and Lucas use their original podcast portraits in an HTML/CSS rig, with
redrawn bodies, continuous sleeves and attached cuffs/hands. The figures have
clear space between them. They use
waist-up framing, with no legs visible and the lower body covered by captions.
Choose casual, classroom or police settings, change either outfit, play animation or scrub
time. `html-css-cast-silent.mp4` beside it shows all three settings; scene stills
are also saved there. Rebuild with Python 3 and Node, without installing packages:
`node prototypes/french-conversation/html-cast/build.mjs`; see the
[animation test instructions](prototypes/french-conversation/html-cast/README.md).
The approved full-width bilingual caption panel and French word highlighting are
preserved. This earlier silent preview uses illustrative mouth/word timing.
Earlier PNG artwork and rejected rig experiments are preserved as references.
The [separate project notes](prototypes/french-conversation/README.md) describe the
approved construction used by the production service.

## Folder video

Keep Docker Compose running. The published n8n workflow [Auto video from folder](http://localhost:5678/workflow/FolderVideoAuto1) checks every 30 seconds.

Prepare each project outside the inbox, then move the complete folder into `assets/inbox`. Keep files directly inside the project folder.

    assets/inbox/My first episode/
        cover.jpg
        01-intro.wav
        02-main.mp3
        03-ending.m4a

The service waits for two stable scans and renders one project at a time. It keeps the original files. Look for `assets/videos/My first episode.mp4`. The output is 1920×1080 H.264 at 30 fps with stereo AAC audio. Images retain their proportions with black padding where needed.

- Select a JPG, JPEG, PNG or WebP image. A file named cover takes priority, otherwise the first image in natural filename order is used.
- Audio files play in natural filename order, so track 2 comes before track 10. Supported extensions include WAV, MP3, M4A, AAC, OGG and FLAC.
- An existing MP4 skips that project. Use a fresh project name for revisions. Moving an output away while its input is still present triggers a new render.
- For a failed render, check the matching .error.txt file in assets/videos. Fix the input and the workflow retries after the files settle.
- To pause, unpublish the workflow in n8n. Whisper is independent of this workflow.

## Restoring on a fresh installation

The workflow is already published on this installation. For a new n8n instance with an owner account, run these commands from the project root.

```sh
docker compose up -d --build
docker cp workflows/folder-video.json n8n:/tmp/folder-video.json
docker exec n8n n8n import:workflow --input=/tmp/folder-video.json
docker exec n8n n8n publish:workflow --id=FolderVideoAuto1
```

## Animated French lesson demo

[Watch the rendered lesson](http://localhost:8091/watch/etre-a1) or open `assets/videos/etre-a1.mp4`. The [manual demo workflow](http://localhost:5678/workflow/FrenchLessonTest1) is independent of the inbox schedule. It makes one request from n8n to the editor. No upload step is configured.

The demo uses local excerpts of `assets/audio/audio_1.wav` and `audio_2.wav`. The scene list in `video-editor-service/lessons/etre-a1.json` contains reviewed French text, English translations and word timings. These timings came from a separate local Whisper Base transcription pass and manual corrections. The render itself needs no speech model or network access. For a different recording, prepare a new scene list with matching timings.

- Each scene has a duration in seconds. Use multiples of 1/30 second. Audio inputs are mono 24 kHz PCM16 WAV files. The start value is the source offset in seconds.
- A listen scene uses speaker 0 (left) or 1 (right). Each beats entry is the start time of a whitespace-separated French word relative to the scene. The host's mouth and the center meter respond to the volume of that audio segment.
- Practice scenes leave space for the learner to speak. A quiz has three options, a zero-based answer index and a reveal time. It does not record the viewer's response.
- The renderer accepts one job at a time. It returns HTTP 409 when busy. An existing MP4 is preserved. To regenerate, move the existing file out of the output directory first or use a new lesson ID.

To restore on a fresh checkout with the audio in place, build the service and run the demo directly from the project root.

```sh
docker compose up -d --build video-editor-service
curl --fail http://localhost:8091/health
curl --fail -H 'Content-Type: application/json' -d '{"lesson":"etre-a1"}' http://localhost:8091/render
docker compose exec -T video-editor-service python3 preview.py
```

The preview command writes a six-frame design sheet to `assets/videos/etre-a1-preview.jpg`. Playback and rendering are bound to loopback port 8091. Within Compose, n8n uses `http://video-editor-service:8000/render`. The editor runs as UID and GID 1000 by default. Set EDITOR_UID and EDITOR_GID to the owner of the videos directory if needed on a different machine. On a new n8n installation import `workflows/french-lesson.json` once for manual execution.

Verify a completed demo with `docker compose exec -T video-editor-service python3 - < video-editor-service/tests/check_demo.py`. This checks the local playback endpoint, duplicate protection, media streams, audio alignment, practice pause and quiz answer reveal.

## Paris studio preview

[Watch Emma and Lucas](http://localhost:8091/watch/paris-a1) or open `assets/videos/paris-a1.mp4`. The six-frame design sheet is `assets/videos/paris-a1-preview.jpg`. Compare it with the [first demo](http://localhost:8091/watch/etre-a1) using the same audio edits and caption timings.

The editor accepts `{"lesson":"paris-a1"}` at the same POST endpoint as the first demo. The original n8n demo workflow continues to request `etre-a1`. To use the new look in another lesson, set `design` to `paris` and provide `level`, `episode` and `scenes`. Alternatively, reference a local lesson with `timeline` and override individual scenes using the zero-based `cues` in `video-editor-service/lessons/paris-a1.json`.

- A listening scene defaults to both hosts. Set `speaker` to 0 for Emma or 1 for Lucas. The highlighted word follows the caption timing. Mouth shapes use smoothed volume and a spelling cue for rounded vowels.
- For a close-up, set `focus` to the host index and supply `heading`, `main`, `secondary` and `tip` for the teaching panel. Set `silent` to true to mark a silent final letter. Quiz and practice scenes use `focus` with the existing exercise fields.
- Artwork lives in `video-editor-service/studio`. Edit the character layers in `hosts.py`, the set in `decor.py`, and the cameras and teaching panels in `renderer.py`. The container uses librsvg to prepare reusable layers, then composites poses locally.

To reproduce the preview after building the service and restoring the two source WAVs, run the following commands.

```sh
curl --fail -H 'Content-Type: application/json' -d '{"lesson":"paris-a1"}' http://localhost:8091/render
docker compose exec -T video-editor-service python3 -m studio.proof
docker compose exec -T video-editor-service python3 - paris-a1 < video-editor-service/tests/check_demo.py
```

## Café de la Gare • A1

[Play the café episode](http://localhost:8091/watch/cafe-a1). Its local output is
`assets/videos/cafe-a1.mp4`. The scene sheet is `assets/videos/cafe-a1-preview.jpg`.
The editor accepts the same JSON request as the earlier demos with the lesson
ID `cafe-a1`. Existing workflows continue to select their original lessons.

The dialogue in `tools/cafe/dialogue.json` is an original French practice script.
Each spoken row supplies the speaker, shot, French text and English gloss. The
special rows specify title cards, repeat pauses and quiz cards with zero-based
answers. The café demo uses local French Piper voices for both hosts. It makes
no Gemini calls. The source models are
[SIWIS medium](https://huggingface.co/rhasspy/piper-voices/blob/main/fr/fr_FR/siwis/medium/MODEL_CARD)
and [Tom medium](https://huggingface.co/rhasspy/piper-voices/blob/main/fr/fr_FR/tom/medium/MODEL_CARD).
This is a private preview. Check voice permissions and attribution before publishing.

### Reproduce the demo

The WAV lives under ignored assets. On a new checkout use a separate Python 3.12
environment to restore it. The first two commands below install packages and fetch
models. The remaining steps are local. Synthesis replaces the café WAV and timing
JSON. Keep both together because regenerated speech can vary in length.

```sh
python3 -m pip install -r tools/cafe/requirements.txt
python3 tools/cafe/fetch_voices.py /tmp/cafe-voices
python3 tools/cafe/synthesize.py /tmp/cafe-voices
docker compose up -d --build video-editor-service
curl --fail --retry 8 --retry-connrefused -H 'Content-Type: application/json' -d '{"lesson":"cafe-a1"}' http://localhost:8091/render
docker compose exec -T video-editor-service python3 - < video-editor-service/tests/check_cafe.py
```

Move the old MP4 aside before re-rendering a revised script. For partial voice
retakes, keep a copy of the previous WAV and JSON under one base name outside
the output folders. Pass that base path without extension as the second argument
to `synthesize.py`. Matching lines retain their earlier recordings.

The synthesizer derives word starts and mouth poses from phoneme durations.
The café renderer uses these cues, timed reactions, separate studio and counter
sets, split-screen camera moves and progressive sentence cards. It renders three
groups in parallel, then joins the pictures with a single continuous audio track.
The café test validates speech alignment, quiz colors, frame timing, playback and
practice pauses, and generates the scene sheet directly from the video.

## Topic to animated French podcast

The [planning app](http://localhost:8092/) is the default interface. Add topic
plans, choose styling, and activate individual creation dates or a reusable
schedule. The browser can close after saving; the backend handles the timing.

### Start the planning app

For this existing installation, run from the repository root:

```sh
mkdir -p assets/planner
docker compose up -d --build --no-deps lesson-producer
curl --fail http://localhost:8092/planner
```

Open **http://localhost:8092/app/**. The build compiles React/TypeScript with Vite
and serves it from Python; no separate frontend process is needed. The new
directory must be writable by `EDITOR_UID:EDITOR_GID` (default `1000:1000`), as
with the existing episode/audio directories. If Docker previously created it
as root, run `sudo chown "${EDITOR_UID:-1000}:${EDITOR_GID:-1000}" assets/planner`.
For a completely new installation, follow the model, voice and workflow setup
below first, then run `docker compose up -d --build`.

Keep Docker running and `FrenchTopicsAuto1` published in n8n, with its existing
Gemini credential selected. There is no workflow reimport or credential change
for this feature. Scheduling checks every 15 seconds; the existing n8n worker
then advances one actual production stage at a time. A queued video may start
later than its creation date when another episode is still in production.

1. **Topic plans:** add, edit, duplicate or bulk-add up to 100 topics (one per
   line). Set level, target minutes, pace, provider, collection and queue order.
   New topics default to drafts. Duplicate creates a draft with dates cleared.
2. **Visual style:** use automatic rotation, a preset or custom environment,
   lighting, clothes, colors, hairstyles and accessories. The preview uses the
   existing editor API and no Google quota. Automatic styling is resolved on
   production handoff, then saved with the episode for retries.
3. **Timing:** activate the plan and set a creation date in its chosen IANA
   timezone (default Africa/Casablanca). Leave the date empty to let a reusable
   schedule take the topic. Save an intended publishing date for planning only.
   An active past date can create immediately according to its missed-date rule.
4. **Creation schedules:** choose weekdays, local time and optionally a
   collection, then enable. Each occurrence takes one active undated topic,
   lowest queue order first. If none is eligible, that occurrence is consumed.
5. **Episode library:** inspect actual stages/errors, retry stopped stages,
   watch/download finished MP4s, and download scripts and French/English SRTs.
   The topic shows its episode link. Submitted plans are locked; duplicate for
   another episode. **Video finished** is distinct from **YouTube: not published**.

If the computer is off, **Catch up once** creates each overdue individually dated
plan once; a recurring schedule creates at most one topic on return and moves
to its next future occurrence. **Skip missed creation** ignores dates more than
60 seconds late, marking individual plans missed. Pausing a recurring schedule
keeps its next date, so this same policy applies on resume. Repeated clock times
run once at the first occurrence; nonexistent weekly clock times are skipped
and nonexistent individual times are rejected. The backend uses packaged IANA
timezone data rather than a fixed UTC offset. See [the scheduling contract](docs/planner.md).

Plans live separately in `assets/planner/plans.sqlite3`. Back up that whole
directory with episodes/audio/videos/exports while the producer is stopped.
Restart recovery reuses the saved episode ID and styling; do not delete a plan
reservation to retry an episode. Set `PLANNER_SCHEDULER_ENABLED=0` when starting
the producer to pause all new scheduled handoffs, for example:

```sh
PLANNER_SCHEDULER_ENABLED=0 docker compose up -d --no-deps lesson-producer
```

This does not pause n8n work already queued. Restore `1` or unset the variable
and recreate the service to resume; missed-date policies apply.

For frontend development, use Node 22.12+ (the container handles this in normal
use; see [Vite requirements](https://vite.dev/guide/)):

```sh
cd tools/planner-ui
npm ci
npm run dev
```

Open `http://127.0.0.1:5173/app/`. Vite proxies APIs to the producer on port 8092.
Use drafts when working against a live queue. For offline verification, use the
mocked frontend tests and isolated backend container instead:

```sh
npm --prefix tools/planner-ui ci
npm --prefix tools/planner-ui test
npm --prefix tools/planner-ui run build
docker build -f tools/producer/Dockerfile -t sfe-planner-check:local tools
docker run --rm --network none -v "$PWD/tools/producer/tests:/tests:ro" sfe-planner-check:local sh -ec 'for f in /tests/check_*.py; do python - < "$f"; done'
```

Run those commands from the repository root. Tests use temporary jobs/databases,
synthetic audio and mocked Gemini/dispatch. The isolated container has no user
asset mounts or network and submits no real jobs. They cover dates, timezones,
missed schedules, browser-independent startup, SQLite restart recovery, crash
boundaries, repeated/concurrent requests, duplicate prevention and API integration.

**Later YouTube integration:** intended dates are stored now. OAuth credentials,
channel selection, metadata approval, resumable upload, YouTube video IDs,
scheduled publication and remote status checks remain to be implemented. This
version never uploads or publishes. The approved animation, current graphics
and corrected text are retained; polished-art Remotion work is paused.

### Immediate creation in the legacy Studio

Open the [legacy episode studio](http://localhost:8092/legacy), enter a topic in English or French,
choose a level, target length and speaking pace, and select **Create episode**.
The defaults are Podcast, A1, two minutes, Natural and Google Gemini. Google receives the topic and script
and may bill your account. Choose **Offline** to run Qwen and Piper locally. Try one minute first. Leave Docker running. The page can be closed
after submission. It shows the current stage, errors, downloads and playback links.

The [n8n workflow](http://localhost:5678/workflow/FrenchTopicsAuto1) checks the queue
every 15 seconds. It starts one production stage at a time. An idle queue does
no model inference. Unpublish the workflow to pause new stages. A running stage can
finish. Use **Retry stage** on stopped jobs after resolving the error. Completed
chapters are cached. A restart can repeat an interrupted stage. Run only one
producer instance per queue.

### Organized episode folders

After the video passes its technical checks, the producer copies its deliverables
into `assets/Speak French Easy/YYYY-MM-DD - Title - episode-id/`. Each folder
contains `Video/`, `Audio/`, `Subtitles/`, `Script/`, `Thumbnail/` and
`YouTube Metadata/`. `Audio/` includes the combined podcast and the original
section recordings. `Script/` includes the spoken French transcript and, when
available, the complete Gemini script. The thumbnail is a frame from the
finished video. The metadata text is an editable draft based on the episode
topic and its final audience question.

The production files remain in `assets/videos`, `assets/audio/episodes` and
`assets/episodes`. n8n, the editor and the Studio still use those paths.
Episode IDs in folder names keep repeated titles distinct. The organized
folders are copies, so allow storage for both sets of files. The system never
uploads or publishes these folders automatically.

1. For **Podcast** with Gemini, the writer returns one complete French
   conversation in five connected sections. Each section contains ordered
   captions for Emma or Lucas, with English translations for the editor.
   The writer chooses how long each person speaks. Choose **Lesson** for
   role-play, separate practice and quizzes in each chapter.
2. The producer checks the sections, speakers, channel welcome, translations
   and overall length before recording. It selects captions to illustrate and
   prepares a quiz when three distinct phrases and meanings are available.
3. Gemini records Emma and Lucas together. Local Whisper finds word times and
   the producer lines them up with the original text. Offline mode synthesizes
   each line separately with Piper. The producer exports French and English
   SRT files. Word times and animated mouth movements are approximate.
4. The editor animates Emma and Lucas, chooses cards from a small illustration
   library, and renders a 1920×1080, 30 fps H.264/AAC MP4. The countdown gives
   viewers time to answer before the reveal. It collects no viewer input.
5. The producer decodes the file and checks duration and frame count. **Preview ready**
   indicates a technical pass. Review accuracy, naturalness and usage rights
   before publication. This workflow does not upload to YouTube.

### Podcast visual direction and offline review

The editor now selects concrete examples from the spoken French using a small local
illustration library (including phones, boxes, food, travel and everyday objects).
It aims to hold a composition for 8–16 seconds, changing at caption boundaries;
short replies, exercises and greetings can end a shot sooner. Speaker views retain
the listening host, with small nods and context-based smiles. Unmatched topics use
conversation framing or existing explicit story artwork. The art, hosts and look
presets are retained. This needs no image service or extra Gemini request.

French and English wrap independently at measured word boundaries, with minimum
sizes of 68 and 58 pixels in the 1080p frame. Word highlights retain the audio's
original indices. Taller captions reserve more space, fit the full set above the
text, and move the speaker badge. Space stays constant within a held shot. Long
practice, listening challenge and closing text also wrap. Captions beyond the
readable area stop with a request to split matched bilingual units instead of
clipping or silently dropping text; the producer's existing caption checks remain.
Podcast quiz panels share the host view's 794-pixel bottom edge; the shared
legacy panel's empty footer is trimmed so it cannot protrude into the answer area.

Direction is applied to scene copies during rendering. Older saved jobs and
timelines need no migration. Existing MP4s continue to be preserved by the render
endpoint. Rebuild only the editor to enable the source changes:

```sh
docker compose up -d --build video-editor-service
```

For a review without replacing a finished episode, use a disposable container with
networking disabled. Replace `EPISODE_ID` and choose a **new** output directory;
the comparison tool refuses an existing directory. Set sample times within the
episode. `--motion` adds four silent seconds per sample at 15 fps for visual review;
it is not a finished episode or an audio quality check.

```sh
mkdir -p assets/previews
docker run --rm --network none \
  -v "$PWD/video-editor-service:/editor:ro" \
  -v "$PWD/assets/episodes:/episodes:ro" \
  -v "$PWD/assets/videos:/videos:ro" \
  -v "$PWD/assets/audio:/audio:ro" \
  -v "$PWD/assets/previews:/proof" \
  n8n-video-editor-service python3 compare_visuals.py \
  /episodes/EPISODE_ID/timeline.json /videos/EPISODE_ID.mp4 \
  /proof/new-design-review --samples 20,60,100 --motion
docker run --rm -i --network none \
  -v "$PWD/video-editor-service:/editor:ro" \
  n8n-video-editor-service python3 - < video-editor-service/tests/check_visuals.py
docker run --rm -i --network none \
  -v "$PWD/video-editor-service:/editor:ro" \
  -v "$PWD/assets/episodes:/episodes:ro" \
  -v "$PWD/assets/audio:/audio:ro" \
  n8n-video-editor-service python3 - EPISODE_ID < video-editor-service/tests/check_saved_visuals.py
```

The proofs compare decoded original frames with new frames at matching times and
include a separately labelled synthetic caption stress test at 390-pixel playback
width. The saved-asset check assembles audio in temporary storage and renders scene
samples without encoding a full video. Keyword matching cannot illustrate every
topic or resolve every ambiguity; review the proofs before producing a new version.

Word and expression panels use a shared modern layout: warm reading surfaces,
navy French text, quieter English translations, mint emphasis and small coral
accents. Long phrases wrap with balanced lines. Cards and subtitles align words
to a shared baseline so accents and highlights do not raise neighbouring words.
Phrase highlights follow saved
word beats only when the displayed phrase matches the spoken text. Legacy silent
letter annotations, progressive sentence building and quiz reveal times are kept.
Repetition and listening challenges use a static reading card with a compact
countdown; they do not record or assess the learner's voice. Characters, look
presets, captions, recordings and saved job fields retain their existing behavior.

Generate a separate synthetic teaching-design sheet and an optional 18-second
silent preview using a fresh output directory (no Gemini or saved episode needed):

```sh
mkdir -p assets/previews
docker run --rm --network none \
  -v "$PWD/video-editor-service:/editor:ro" \
  -v "$PWD/assets/previews:/proof" \
  n8n-video-editor-service python3 teaching_preview.py /proof/new-teaching-review --motion
docker run --rm -i --network none \
  -v "$PWD/video-editor-service:/editor:ro" \
  n8n-video-editor-service python3 - < video-editor-service/tests/check_teaching.py
```

### Natural podcast animation and classic fallback

New podcast renders use the approved natural motion: gradual eyelids, smooth gaze,
small head/shoulder movement, eased forearm gestures, blended mouth cues and
listener reactions. It runs inside the existing Python editor; Remotion remains
a separate prototype. Existing cameras, modern teaching graphics, captions,
recordings, saved-job fields and non-podcast lesson paths are retained. Finished
videos are still protected by the render endpoint's existing-file check.

The editor's `PODCAST_ANIMATION` setting accepts `natural` (default) or `classic`.
`GET http://localhost:8091/health` reports `podcast_animation` and whether a render
is active. Rebuild only the editor after source changes, when `rendering` is false:

```sh
docker compose up -d --no-deps --build video-editor-service
```

To switch future renders back to the prior animation without changing jobs/audio:

```sh
PODCAST_ANIMATION=classic docker compose up -d --no-deps --force-recreate video-editor-service
```

Use `PODCAST_ANIMATION=natural` in the same command to return to natural motion.
Keep the chosen variable in your Compose environment for subsequent recreations.
Switching mode does not replace existing MP4s. It is an explicit operator fallback;
render errors are reported rather than silently changing animation style.

The offline full-episode comparison is
`assets/previews/pipeline-animation-20261219-a/comparison.mp4`; the full natural
version is `natural/lesson.mp4` beside it. To reproduce into a **new** directory:

```sh
docker run --rm --network none --user "$(id -u):$(id -g)" \
  -v "$PWD/video-editor-service:/editor:ro" \
  -v "$PWD/assets/episodes:/episodes:ro" \
  -v "$PWD/assets/audio:/audio:ro" \
  -v "$PWD/assets/previews:/proof" \
  n8n-video-editor-service python3 animation_preview.py \
  /episodes/EPISODE_ID/timeline.json /proof/new-pipeline-animation-review
```

This compares both full render modes, audio samples/decoded soundtracks, captions,
non-dialogue frames and input fingerprints without producer or Gemini requests.
`tests/check_motion.py` adds numerical prototype parity, turn-context, envelope,
eyelid and fallback checks; run it offline with editor source mounted as above.

### Isolated 30-second host-motion prototype

There is also a separate higher-detail artwork test under
`prototypes/host-motion/polished/`. Its checked 8.57-second review is
`assets/previews/polished-motion-20261219-d/review.html`; the full-size video is
`polished-conversation.mp4` beside it. It retains saved audio at original speed
and evaluates gentle portrait movement, blinks and facial-pose changes. It is
not the production renderer or a complete character rig. Hands remain resting,
head angles are limited and lip poses are heuristic. See
[the polished-art README](prototypes/host-motion/polished/README.md) for the
offline reproduction command, prerequisites and remaining rigging work.

The optional Remotion evaluation is in `prototypes/host-motion/`; setup and offline
reproduction are in [its README](prototypes/host-motion/README.md). It reuses saved
audio at its original speed and preserves wardrobe art, modern teaching graphics
and bilingual text baselines. No Gemini call or production rebuild is needed.

Open `assets/previews/host-motion-20261219-b/review.html` for synchronized players,
`comparison.mp4` for saved-video versus prototype, `rig-comparison.mp4` for current
Python-rig versus prototype, or `after.mp4` for the full-size result. The reviewed
segment is 56.5667–86.5667 seconds of a saved episode. Local rendering measurements,
visual findings and limitations are in [the review](docs/host-motion-prototype.md).
`verification.json` records sample identity, frame counts and unchanged source
hashes. Private artifacts stay under ignored assets. Reproduction refuses existing
output directories; choose another directory after an interrupted run.

The follow-up test is `assets/previews/host-motion-cafe-20261219-a/review.html`:
a different saved episode at 51.5667–81.5667 seconds, with a daytime café look and
11 speaker changes. Its `comparison.mp4`, `rig-comparison.mp4` and `after.mp4`
use the same naming. `motion-verification.json` records handoff continuity checks.
The prototype runner accepts an optional third argument for the segment start;
the duration remains 30 seconds. See the prototype README for the exact command.

### Studio and wardrobe

**Automatic rotation** cycles through six year-round looks as topics enter the
queue, including topics sent by Sheets or n8n. The next look follows the last
year-round preset used. The summer terrace and Christmas studio are available
by choice. Each job saves its own settings so both hosts keep the same look
throughout an episode and across retries. Earlier videos stay unchanged.

Choose an **Episode look** or open **Customize hosts, background and lighting**.
Change each host's outfit, color, hairstyle and accessories independently.
The preview updates locally. **Preview look** refreshes it without starting
an episode or using Google quota. **Reuse look** in the queue copies a saved
look into the form for the next topic. Reloading the page returns to automatic.

For n8n, GET `http://lesson-producer:8092/looks` returns the named presets and
the next automatic choice. Omit `visuals` when submitting a job for automatic
rotation, or supply a complete preset object as `visuals`. For a local JPEG,
POST the preset object directly to `http://lesson-producer:8092/preview`.
Use `http://localhost:8092` from the host machine.

### Speaking pace

Gemini receives the speaking pace in the voice prompt for both hosts.

- **Natural** is the default. Emma and Lucas speak at a relaxed conversational
  pace with short reactions and natural French pronunciation.
- **Slow** asks them to speak a little more slowly for beginners and pause
  briefly between ideas.
- **Extra slow** asks for shorter groups of words and more time to absorb
  examples. Speech stays connected within each phrase.

The studio preserves Gemini's speed and pauses at all three settings. Local
Whisper follows the recorded speech for mouth movements and both subtitle tracks.
Speaker changes align to the nearest video frame. The end of each recording may
have less than one frame of padding. Practice and quiz scenes keep their timers.
The displayed words per minute measure the recording, including conversational
pauses and excluding non-spoken scenes. Actual delivery varies between recordings.

Offline Piper keeps its existing tempo filter and pause adjustments on Slow and
Extra slow. Existing videos stay unchanged.

### Hosting a longer show

Select **A1** for complete beginners. Try a topic such as “Commander un petit
déjeuner au café”. **A2** adds simple past and future expressions. The level
sets vocabulary and grammar. The separate speaking pace control changes delivery.

New Gemini podcasts use the French instructions in `tools/producer/full_script.py`,
adapted from the original single-host workflow. The writer handles the welcome,
subscription invitation, examples, everyday grammar, pronunciation, cultural tip,
closing exercise and sign-off in a single pass. The word budget scales with the
target duration and selected pace. For example, fifteen minutes at **Slow**
requests 2,295 to 2,805 spoken French words in total, spread across five sections.
These are prompt guidance, not acceptance limits. Actual duration depends on the
spoken performance, and a difference from the requested minutes does not stop a job.

- **Gemini script** downloads the current complete script from `full-script.json`.
  The `description` of each section is an ordered list of bilingual captions.
  Each caption has a speaker. Consecutive captions from one host are joined for
  recording. Only the French dialogue and speaker labels go into the spoken
  script. The English, titles and visual metadata stay out of the recording.
  The writer is instructed to keep each caption within 99 French / 115 English
  characters, including spaces, by adding matched meaning fragments while
  preserving the full dialogue and word budget. Local punctuation splitting
  checks every resulting pair against the 145 / 170 character safety limits.
  An unsafe pair stops before recording and reports its section and caption.
  After updating the producer, use **Retry** on an episode stopped at writing
  to revise failing sections. This consumes Gemini quota. The draft from before
  the first successful section repair is kept as `full-script-original.json`.
- **Script JSON** contains the scenes and **Voice script** lists the French lines.
  The audio follows the original speaker order. The studio adds no spoken lines.
- Three to twenty target minutes use one writing request and five two-voice
  recordings. One- and two-minute tests combine all five short sections into
  a single recording. Model discovery and manual retries are extra. A failed
  recording can resume from the first missing WAV without rewriting the script.
- Requested minutes and word counts are soft targets. The writer is prompted to
  aim for the requested time; accepted dialogue and recorded audio keep their
  natural length and speed. There is no automatic rewriting solely for length.
  Script completeness, speakers, readable captions and audio integrity still validate.
- **Retry stage** on an older word-count error reuses the valid saved draft and
  any valid partial revisions, then continues to audio without another writing call.
  **Retry stage** on an older duration error resumes alignment with the saved
  recordings; it does not request new Gemini audio. Existing completed videos remain
  available. Other stopped jobs stay paused until individually retried.
- Structural or caption errors can still be repaired one section at a time using
  neighbouring dialogue and the episode outline. The interface shows **Revising
  section … of 5**. Accepted repairs are checkpointed; malformed overall structure
  requires a complete writing request. Each writing call uses Gemini quota.
- Offline podcasts, lessons and jobs created before this change retain the
  chapter-based generation and review process. Offline mode uses no Gemini quota.

Files are stored in `assets/episodes/<id>/` (script, timeline,
subtitles and job status), `assets/audio/episodes/<id>.wav` (concatenated takes)
and `assets/videos/<id>.mp4` (final video). Back up these ignored paths separately.
Each submission creates a fresh ID. Use this HTTP request in another n8n workflow
to enqueue a topic from a sheet or other source.

```http
POST http://lesson-producer:8092/jobs
Content-Type: application/json

{"topic":"Why we put things off until tomorrow","level":"A2","minutes":1,"provider":"gemini","format":"podcast","pace":"natural"}
```

From the host use `http://localhost:8092/jobs`. A successful submission returns HTTP
202 with the ID. GET the same URL to list jobs. Levels are A1, A2, B1 and B2.
Use `slow`, `extra_slow` or `natural` for `pace`. Length is an integer from 1 to 20. New requests use `format` set to `podcast` by default, including requests from Sheets. Send `lesson` for the original exercises. The API defaults to `provider: "local"` for
backward compatibility. The studio explicitly sends your selection. Keep the
producer and editor bound to loopback.

### Gemini and Google Sheets

The [manual Sheets entry](http://localhost:5678/workflow/FrenchGemSheets1)
uses the original sheet and reads the first row with `status` set to `pending`.
It queues one Gemini episode with the row's `topic`, optional `level` and
optional `minutes` (defaults A1 and 1). It leaves the sheet unchanged.
Running it again with the same pending row creates another episode and can
incur new charges. The original single-voice workflow remains separate.

The [published worker](http://localhost:5678/workflow/FrenchTopicsAuto1) checks
the account's model list for each new Gemini episode. It prefers the original
Gemini 2.5 Pro and Flash Preview TTS model IDs when listed. Other supported
models are listed in `tools/producer/gemini.py`. All three Google HTTP nodes
use n8n's Gemini credential. The voice mapping is Emma / Zephyr and
Lucas / Puck. Full chapter recordings live in the episode folder as
`speech-01.wav`, `speech-02.wav`, and so on. The animation uses the actual
audio length and keeps the spoken order, with added time for practice and quizzes.

If a remote call times out, verify quota usage before retrying. A missing
response stops the job after six minutes to prevent automatic repeat charges.
Retrying the alignment stage reuses saved audio. Check that local Whisper
is ready if this stage stops. A mismatch between the script and recording
can also stop the alignment.

For a reviewed episode, **Voice script** downloads the French lines with
Emma and Lucas labels in recording order. GET
`http://lesson-producer:8092/jobs/<id>/recordings` from n8n to get the same
plan as JSON. Each item includes the scene index, host, French text and a
slow-practice flag. These exports contain no voices, keys or English cues.

### Restore the topic workflow on a new installation

Run `sh tools/producer/setup.sh` and `docker compose up -d --build` from the project
root. The episode, audio and video directories must be writable by the Compose
user. Import `workflows/topic-to-video.json`, select your Gemini credential
in all three Google nodes, then publish. The template contains a placeholder
credential reference.

For a local SQLite installation with the original single-host workflow, the
following alternative restores the credential references and Sheets entry.
Use it once for installation. Importing replaces the two matching workflow IDs.
The binding script reads only the relevant node references and sheet settings.
Replace the source ID if the original workflow has a different ID.

```sh
python3 tools/producer/bind_workflows.py 4eUohNNeSCi18Kk1 | docker exec -i n8n sh -c 'umask 077; cat > /tmp/emma-lucas.json && n8n import:workflow --input=/tmp/emma-lucas.json'
docker exec n8n n8n publish:workflow --id=FrenchTopicsAuto1
```

To test without generating a new episode, run the producer tests and replace
the ID in the last command with an existing completed episode.

```sh
docker compose exec -T lesson-producer python - < tools/producer/tests/check_producer.py
docker compose exec -T lesson-producer python - < tools/producer/tests/check_gemini.py
docker compose exec -T lesson-producer python - < tools/producer/tests/check_full_script.py
docker compose exec -T lesson-producer python - < tools/producer/tests/check_podcast.py
docker compose exec -T lesson-producer python - < tools/producer/tests/check_pacing.py
docker compose exec -T video-editor-service python3 - ep-eab5724a36bd < video-editor-service/tests/check_episode.py
```
