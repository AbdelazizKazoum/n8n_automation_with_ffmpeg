# Project context for Codex

This repository runs n8n with three local video pipelines. The folder pipeline turns an image and audio files into a video. The Speak French Easy pipeline writes a two-host French podcast, generates audio, aligns subtitles, animates scenes and exports a finished episode. The separate Reels studio at port 8093 creates 1½–2-minute everyday conversations through `FrenchConversationShorts1`, with persisted jobs under `assets/french-conversation/`. See [docs/architecture.md](docs/architecture.md), [docs/progress.md](docs/progress.md) and [docs/decisions.md](docs/decisions.md). Detailed setup and demo instructions remain in [VIDEO.md](VIDEO.md).

## Session workflow

- Start with these short context files. Then read only the documentation and source files relevant to the current task. Use targeted searches rather than reading the whole repository or stored episodes.
- Check `git status --short` before editing. Treat `assets/` and `n8n_data/` as persistent user data. Keep existing episodes and workflows intact unless the task requires a change.
- Update the relevant context file after a significant change. Update `VIDEO.md` when user-facing setup, workflow behavior or recovery instructions change. Keep these files brief and avoid repeating source code.
- Never copy credentials, API keys, raw n8n database contents or private episode data into documentation, logs or replies. The workflow template in `workflows/` uses credential placeholders. Local n8n credentials live in ignored `n8n_data/`.
- Gemini calls can consume quota. Use the offline tests and saved recordings for verification when possible. Do not assume a prompt change improves the delivered voices until a new recording has been checked.

## Working conventions

- Python services use small modules under `tools/producer/` and `video-editor-service/`. JavaScript for the folder renderer lives in `ffmpeg-service/`. Keep generated files out of version control.
- Preserve the producer's persisted job format and old episode paths when changing a pipeline. Keep the original single-host n8n workflow separate from `FrenchTopicsAuto1`.
- Validate script and audio contracts before rendering. Use the existing tests in `tools/producer/tests/` and `video-editor-service/tests/` for affected code. Tests that use saved assets require those ignored files to be present.
- For Gemini voices, pace is directed in the request. Preserve the returned audio speed and use local Whisper timing for subtitles. Offline Piper has a separate pacing path.

## Essential commands

Run from the repository root.

```sh
docker compose ps
docker compose up -d --build
curl --fail http://localhost:8091/health
curl --fail http://localhost:8092/looks
docker compose run --rm -T --no-deps -v "$PWD/tools/producer/tests:/tests:ro" lesson-producer sh -ec 'for f in /tests/check_*.py; do python - < "$f"; done'
docker compose exec -T video-editor-service python3 - EPISODE_ID < video-editor-service/tests/check_episode.py
```

`docker-compose.gpu.yml` is an optional Whisper GPU override. The main Compose file can run without it. See `VIDEO.md` for workflow import and restore commands.
