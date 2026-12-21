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

## Reels publishing

The Studio Planner hands verified Reels to the inactive templates in
`workflows/reels-publish-*.json`. Manual posting materials and Gemini drafts
work independently of the upload workers.

1. Generate a unique shared token and set `REELS_PUBLISH_WORKER_KEY` in the
   local Compose environment. Recreate `shorts-service`. Create an n8n Header
   Auth credential with header name `X-Reels-Worker` and the same value.
2. In the installed Meta workflows, replace the ID placeholder in **Select
   Meta destination**. Instagram also needs the same ID in the **Publish
   Instagram Reel** URL. On a fresh installation, generate copies with the IDs
   prefilled and import the destinations you intend to enable:

   ```sh
   python3 tools/shorts-service/build-publish-workflows.py /tmp/reels-publishing \
     --instagram-id YOUR_INSTAGRAM_ACCOUNT_ID --facebook-id YOUR_FACEBOOK_PAGE_ID
   ```

3. Bind the worker credential to the **Claim eligible publication** and
   **Save publication outcome** nodes. For YouTube, bind the YouTube OAuth2
   credential for your channel to all three Google nodes. For Facebook, use
   the target Page's access token. For Instagram, use the token authorized
   for the linked professional account via Facebook Login. In each Meta
   workflow, bind Header Auth credentials to the platform nodes with
   `Authorization: Bearer <access token>` on Graph requests and
   `Authorization: OAuth <access token>` on the binary transfer. Confirm app
   permissions and approval for the accounts you will use.
4. Publish the configured workflows in n8n to enable the minute poll. Start
   YouTube tests with **Private** selected. Instagram and Facebook API
   completion publishes to the configured account. Keep workflows inactive
   until their destination and credentials are confirmed.

The queue checks the actual exported duration. YouTube Shorts are capped at
180 seconds. The Facebook upload route uses a conservative 90-second
configured ceiling. Change `REELS_FACEBOOK_MAX_SECONDS` only after confirming
the connected Page accepts the intended range. For longer videos use a shorter
cut or a platform's manual upload path. The app preserves your MP4 and cover.
[YouTube Shorts eligibility](https://support.google.com/youtube/answer/15424877),
[YouTube upload API](https://developers.google.com/youtube/data/reference/rest/v3/videos/insert),
[Instagram publishing](https://developers.facebook.com/docs/instagram-platform/instagram-api-with-facebook-login/content-publishing/),
[Facebook Reels publishing](https://developers.facebook.com/docs/graph-api/reference/page/video_reels/)

A queued publication can be cancelled. A failed publication can be approved
again after fixing the cause. If the app reports **Needs review**, check the
destination account and the saved remote ID before posting manually. The
worker stops automatic retries when an upload might already have succeeded.
Backups of the Reels jobs retain both posting details and publication state.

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
