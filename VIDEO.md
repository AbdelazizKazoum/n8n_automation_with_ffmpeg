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
