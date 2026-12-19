# Progress

## Implemented

- Docker Compose services for n8n, folder rendering, podcast production, animated editing, local Qwen and Whisper.
- Scheduled folder-to-video workflow and scheduled topic-to-video worker. A separate manual Sheets entry can queue Gemini topics. The original single-host workflow remains separate.
- Speak French Easy Studio with levels, natural or slower speaking choices, visual presets, wardrobe controls and preview.
- New Gemini podcast jobs request one complete five-section beginner script and two-host section recordings. The producer aligns the recording with Whisper, adds bilingual subtitles and renders an animated video. Gemini audio speed is preserved for every speaking setting.
- Finished episodes are checked and copied into dated folders under `assets/Speak French Easy/`. Existing completed episodes were organized when this feature was introduced.
- Offline producer tests under `tools/producer/tests/` and media checks under `video-editor-service/tests/`.

## Current state and next work

No unfinished application change is recorded here. The last repository change added organized episode exports. New work should begin by checking Git status and the live n8n workflow and queue.

- Review new Gemini scripts and recordings for learner level, natural delivery, voice consistency and educational accuracy. Prompt compliance and exact episode duration vary between generations.
- Review thumbnails and YouTube metadata drafts before publishing. They are generated locally from the finished episode. Uploading to YouTube is not implemented.
- Revisit storage usage as episodes accumulate, since the organized folders copy the production media.

See `VIDEO.md` for the current user workflow and verification commands. Do not infer new functionality from an old demonstration video.
