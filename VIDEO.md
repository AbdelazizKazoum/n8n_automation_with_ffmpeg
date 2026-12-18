# Automatic YouTube video creation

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
