# Reels production service

The independent studio at <http://localhost:8093> creates everyday conversations
and vertical mini podcasts through `FrenchConversationShorts1`. See the
[studio guide](../../VIDEO.md#instagram-and-tiktok-reels) for cast, wardrobe,
background uploads, visibility controls, recording modes and current word budgets.
The [architecture](../../docs/architecture.md#reels-implementation) maps source
modules and audit reports; [progress](../../docs/progress.md) records verified
results and remaining work.

Writing requests the complete dialogue once and runs local caption preflight
before recording. The default continuous mode records both speakers together
in one Gemini call. Optional custom slow voices require preview approval and one
call per turn; cached profiles and `voice-turns/manifest.json` checkpoints retain
completed work after network failures. **Continue saved dialogue** can reuse a
structurally valid saved draft without another writing request. A controlled
recovery may pause at **Dialogue ready**, then **Record full dialogue with Gemini**.

New jobs explicitly select `gemini-3.8-flash-tts`; unavailable access stops
selection rather than choosing another model. Native WAV output and its tempo
are preserved; saved jobs retain their model and legacy raw-PCM support.
Duration, total words and speaking rate are prompt guidance only. **Voice pace
details** is descriptive; no timing mismatch triggers a length rewrite, paid
retry or audio edit. **Continue with saved audio** resumes old timing stops.
Structural/caption, transcript and media integrity checks remain enforced.
Pacing and natural delivery need listening review of actual recordings.

Jobs live in `assets/french-conversation/jobs/reel-*/`; verified copies and hash
manifests go to `exports/DATE-reel-ID/`. Back up this whole asset tree, including
`voices/` profiles/previews and `backgrounds/` uploads. Jobs/exports freeze their
own background copy; interactive reviews embed it. Custom profiles belong to
the Gemini project and are subject to provider retention: resolve stale access
rather than silently substituting another voice. The original channel logo is
versioned in `prototypes/french-conversation/branding/` and included in the image.
Appearance and stable speaker-slot contracts preserve old jobs. The long-podcast
and folder pipelines remain separate; no social publishing is performed.

## Install and run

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
`docker compose logs shorts-service`. Reimporting updates the workflow, so
re-publish it; the current installation applied this without restarting n8n.
For an existing setup, rebuild the Reels service while idle, then reinstall and
publish the worker to apply both service and sanitized-error forwarding changes.
Existing recordings need no regeneration.

## Recovery

**Generation details** distinguishes request rejection (HTTP 400), quota/rate
limits (429), credential/access failures (401/403) and model/endpoint failures
(404), without exposing provider error bodies. Update both service and worker
before manually retrying an older request-format failure. The paired-caption
schema now avoids nested provider array bounds; local format limits still apply.

On a fresh machine, start **whisper-service** too: `--no-deps shorts-service`
alone does not start it. `docker compose up -d whisper-service` starts the
missing local aligner without regenerating the recording. Its readiness URL is
`http://localhost:5000/` (not `/health`); wait until it returns `{"status":"ready"}`.
A 503/loading response means the model is still starting. Then choose **Retry
saved work** on the Reel. If alignment still fails, use **Alignment details**,
**Saved audio** and **Script** on the job. Diagnostics distinguish connection,
startup, missing shared WAV, timeout and transcript mismatches; word failures
include a turn/time when available. Raw subprocess output is not published.
A ready Whisper service alone does not prove the recording matches the script.
Rebuild `shorts-service` with the updated source before retrying old generic
alignment errors.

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
Render/export retries keep the original WAV. A stopped script/preflight job can
be edited as JSON before recording; preserve matched French/English chunks.
Background/image/character and desk visibility/outfit/name choices are frozen per job;
make a new job to change them.

## Optional offline checks

These commands are available for future verification; they were not run for the
latest prompt-only timing change. See progress for session-specific evidence.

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
