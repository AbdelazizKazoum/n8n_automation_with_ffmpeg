# First voiced Reels proof

A 22.13-second A2 French conversation at a police reception desk: Lucas reports
a lost wallet and Emma asks for his name and a description. Ten turns use the
podcast voices (Emma/Zephyr, Lucas/Puck), the accepted desk artwork, bold bilingual
dialogue and channel watermark.

Outputs: `assets/french-conversation/proofs/police-voiced-20261220-a/`.

- `police-voiced.mp4`: 1080 × 1920, 24 fps, French audio and timed dialogue.
- `review.html`: self-contained voiced browser review; press **Play French
  conversation** or seek with **Playback position**.
- `dialogue.wav`: original 24 kHz mono recording, without speed filters.
- `dialogue.md`, `script.json`, `dialogue-fr.srt`, `dialogue-en.srt`: reviewed text
  and subtitles for this proof.
- `request.json`, `voice-response.json`, `recording-attempt.json`: recording cache
  and provenance. `voice-workflow.local.json` contains credential references only
  and stays in ignored user assets, not a repository workflow template.
- `whisper.json`, `timeline.json`, `verification.json`: local word timing,
  recording envelope and validation. Four scene stills show different turns.

The transcript matches the normalized script exactly. Highlights use actual
Whisper word intervals, with no highlight in gaps. Speaker ownership follows
measured handoffs. Mouth opening follows the recorded volume, with basic rounded
and closed-mouth cues; **this is not phoneme-accurate lip sync**. Both messages
remain visible, grouped as five question/reply exchanges.
The encoded video fully decodes. Its soundtrack correlates 0.99946 with the
original PCM at zero detected timing lag. Listening review of voice delivery and
voice consistency is still needed; automated checks do not establish naturalness.

## Rebuild without another recording

`record.py` prepares the fixed, reviewed script. `--generate` imports a separate
inactive voice-only test entry into local n8n and runs it using the existing
Gemini credential reference. The production podcast worker is not modified.
One successful TTS request is cached; later runs reuse `dialogue.wav`.
After a request has started, failures do not trigger automatic paid retries.
Use a fresh output directory when changing the script or request.

```sh
python3 prototypes/french-conversation/voiced-test/record.py --generate
```

Align locally using the existing producer image and Whisper service:

```sh
docker compose run --rm -T --no-deps -v "$PWD/prototypes/french-conversation/voiced-test:/proof:ro" -v "$PWD/assets/french-conversation:/data/french-conversation" lesson-producer python /proof/align.py /data/french-conversation/proofs/police-voiced-20261220-a
node prototypes/french-conversation/desk-cast/build.mjs assets/french-conversation/proofs/police-voiced-20261220-a --recording=assets/french-conversation/proofs/police-voiced-20261220-a
```

`align.py` reuses the producer's tested turn-cut adapter and preserves every PCM
sample. It caches Whisper output, verifies script/recording agreement and derives
word intervals and a 50 Hz audio envelope. The optional recording flag leaves
the default silent builder unchanged.

With Playwright available, capture the frames and run synchronization checks:

```sh
node --test prototypes/french-conversation/voiced-test/timing.test.mjs
node prototypes/french-conversation/voiced-test/render.mjs /path/to/playwright /path/to/chromium --frames
```

Browser checks cover every spoken word, both speakers, pauses, subtitle bounds
and real audio playback. Capture uses two independent pages and deterministic
absolute time. From the proof output directory, encode without overwriting:

```sh
ffmpeg -n -framerate 24 -i frames/%05d.jpg -i dialogue.wav -map 0:v:0 -map 1:a:0 -c:v libx264 -preset veryfast -crf 18 -pix_fmt yuv420p -c:a aac -b:a 128k -ar 48000 -shortest -movflags +faststart police-voiced.mp4
```

This is a fixed-scenario proof, not an automatic topic-to-Reels system. A
production rendering service, resumable Shorts jobs, automatic script generation
and `FrenchConversationShorts1` orchestration remain to be built. Social posting
is not implemented. Original podcast jobs, workflows and completed videos stay
intact.
