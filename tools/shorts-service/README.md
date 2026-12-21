# Reels production service

The independent studio at <http://localhost:8093> creates everyday conversations
and vertical mini podcasts through `FrenchConversationShorts1`. See the
[studio guide](../../VIDEO.md#instagram-and-tiktok-reels) for cast, wardrobe,
background uploads, visibility controls, recording modes and current word budgets.
The [architecture](../../docs/architecture.md#reels-implementation) maps source
modules and audit reports; [progress](../../docs/progress.md) records verified
results and remaining work.

Back up `assets/french-conversation/`, including `jobs/`, `exports/`, `voices/`
and `backgrounds/`. Jobs and exports carry their own background copy and the
interactive review embeds it. Custom voice profiles belong to the Gemini
project and depend on provider retention. If access expires, check the
connected project before replacing a voice.

## Install and update

```sh
docker compose up -d --build whisper-service shorts-service
python3 tools/shorts-service/install-workflow.py
docker compose exec -T n8n n8n publish:workflow --id=FrenchConversationShorts1
curl --fail http://localhost:8093/health
curl --fail http://localhost:5000/
```

The installer imports **only** the Reels workflow, initially inactive. It reads
the existing podcast workflow's credential reference without exporting credential
values. The local bound definition is ignored under `assets/`; the versioned
template uses `BIND_GEMINI`. On another installation, import
`workflows/french-conversation-shorts.json` and bind the Gemini node manually.
Publishing enables the 15-second queue poll. Confirm `/dispatch` requests in
`docker compose logs shorts-service`. For service-only changes such as
Arabic captions, artwork or caption styling, update the source and run
`docker compose up -d --build shorts-service` while Reels is idle. Reimport
and publish the worker when its workflow template changes.

## Recovery

**Generation details** distinguishes request rejection (HTTP 400), quota/rate
limits (429), credential/access failures (401/403) and model/endpoint failures
(404). Provider error bodies stay private.

On a fresh machine, start **whisper-service** too: `--no-deps shorts-service`
alone does not start it. `docker compose up -d whisper-service` starts the
missing local aligner without regenerating the recording. Its readiness URL is
`http://localhost:5000/` (not `/health`); wait until it returns `{"status":"ready"}`.
A 503/loading response means the model is still starting. Once it is ready,
choose **Retry saved work** on the Reel. If alignment still fails, use **Alignment details**,
**Saved audio** and **Script** on the job. Diagnostics distinguish connection,
startup, missing shared WAV, timeout and transcript mismatches; word failures
include a turn/time when available.

Turn splitting and word verification share French number/homophone normalization.
If listening confirms a word that Whisper misrecognized, a maintainer can record
that specific confirmation in `alignment-review.json`: verification must be
`user_listening_confirmation`, `inputs` must hold SHA-256 hashes keyed by
`dialogue.wav`, `script.json` and `whisper.json`, and `verifiedWords` contains
`turn` IDs and zero-based `tokenIndex` values in the French whitespace tokens.
Only explicitly listened-to words may be recorded. Changed inputs invalidate
the review. All remaining word, turn and overall-match checks still apply;
the review is retained in the exported audit. Do not use this for different
spoken content or to accept a whole recording without listening.

Stopped jobs show **Retry generation** for remote writing/voice failures, or
**Retry saved work** for local stages. Failed remote requests are not retried
automatically. A timed-out request stops after its persisted lease; check n8n
and **Generation details** before retrying.
A service restart resumes local stages and preserves outstanding request leases.
Render/export retries keep the original WAV. **Continue with saved audio** can
resume older jobs stopped by timing. **Continue saved dialogue** reuses a valid
draft and can pause at **Dialogue ready** before recording. A stopped script or
preflight job can be edited as JSON. Keep the caption chunks matched across all
languages already in the job. For new jobs that includes French, English and
Arabic. Custom voice retries reuse approved profiles and completed takes.

## Optional offline checks

Use these checks for offline regression testing. See
[progress](../../docs/progress.md#reels) for the latest verification.

```sh
docker compose run --rm -T --no-deps \
  -v "$PWD/tools/producer:/source:ro" -e PYTHONPATH=/tmp/testdeps:/source \
  shorts-service sh -ec 'pip install --quiet --target /tmp/testdeps httpx==0.28.1; python /source/tests/check_shorts.py'
node --test prototypes/french-conversation/voiced-test/timing.test.mjs
```

For the UI check, mount its source into a one-off service (the production
image does not include test helpers):

```sh
docker compose run --rm -T --no-deps \
  -v "$PWD/tools/shorts-service/check-ui.mjs:/app/check-ui.mjs:ro" \
  -e REELS_URL=http://shorts-service:8093 shorts-service node /app/check-ui.mjs
```

The UI check intercepts job creation and uses only free local styling previews.
It also uploads a synthetic image and checks character visibility and overlays.
Image checks need the Reels image's Pillow dependency; the podcast-only test
runner skips those checks when Pillow is absent.
