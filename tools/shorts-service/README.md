# Reels production service

Open <http://localhost:8093>. Choose a topic, A1/A2/B1 level, 90/105/120-second
target, desk background, speaker names/roles and each character's outfit. The scene
loads automatically and updates with styling changes; it does not need a topic.
**Preview styling** refreshes or retries the preview. Select **Create Reel** to
start production. The page can close while production continues.

Everyday conversations offer six characters in both **Left character**
and **Right character**: Emma, Lucas, Sophie, Thomas, Léa (girl) and Hugo (boy). Each selection
places that character on the chosen side, including swapped or repeated pairs.
Portrait, palette, glasses, fitted cap and voice assignment follow identity;
mirroring and the audio/timing slot follow position. The child art has new faces/hairstyles, smaller
bodies with larger relative heads; it shares the connected sleeves, hands,
blinks and measured mouth motion. All six characters have casual, T-shirt,
striped T-shirt, polo and hoodie choices. Adults also have blazers and police
uniforms. Short-sleeve outfits paint exposed arms beneath a short cloth sleeve
and remove wrist cuffs. A dedicated skin contour rounds the elbow and tapers
to the hand-sized wrist; a wrist bridge and matching arm/hand gradients keep
the joint continuous through gestures. The complete moving bare arm paints
above the torso, with its rear copy hidden: a forearm-only clip incorrectly
cuts off the upper arm. The inner elbow has a smooth join without an inward
notch. Sleeve openings are straight; the moving sleeve's cloth has a separate
foreground pass to keep its hem continuous over the torso. Striped tees include
a clipped sleeve stripe. The existing
shoulder/elbow/wrist motion is retained.
Each side remembers its selected outfit per character while editing. Separate
desk visibility remains.
Custom names, background uploads, branding and captions continue to work.

Frozen `left_character`/`right_character` settings map appearance and script
age metadata onto the existing emma/lucas speaker slots, retaining persisted
timeline/audio contracts. Writing adapts roles and situations to the selected
ages. Zephyr follows Emma/Léa and Puck follows Lucas/Hugo on either side; Sophie
uses Kore and Thomas uses Charon for distinct same-gender adult pairings.
Voice selections use the [Gemini prebuilt catalog](https://firebase.google.com/docs/ai-logic/generate-speech#voices).
Youthful delivery is requested
only for child roles and adult delivery retained in mixed pairs. No voice speed
change or separate child voice model is introduced; listen to a fresh recording
before judging new voice delivery. Old jobs default to the adult cast, and mini
podcasts use Emma/Lucas.

**Format → Mini podcast** uses Emma/Lucas as friendly French learning hosts,
with the main podcast's welcome/topic/examples/recap approach condensed into a
single short recording. Targets: 60/90/120/180/240/300 seconds. Conversation
mode retains 90/105/120 seconds and its service-role dialogue.

Podcast artwork offers a warm studio, night booth and daylight lounge in the
existing vertical reading layout. The original portraits optionally include
their podcast headphones; the approved HTML/CSS bodies and motion are shared.
Podcast room, table and microphones are separate SVG layers. Headphones,
microphones, characters and desk have controls; custom images replace the room.
All appearance and format settings are frozen per job.

Podcast word/turn budgets scale with duration and recording mode, with headroom
below the five-minute prompt target. Original recorded tempo stays unchanged;
actual duration does not block audio acceptance, local stages or export. No
automatic length revision, paid retry, trimming or speed adjustment is used.
The same n8n worker handles both
formats; the long podcast service and its five-section jobs stay separate.

**Upload your background image** accepts PNG/JPEG/WebP up to 10 MB and 20
megapixels. The scene uses a centered cover crop above the caption panel.
The conversation setting continues to guide writing and default names; **Use
setting background** restores its illustrated background. **Show characters**
and **Show desk** are separate choices: hide the desk while keeping the hosts,
or uncheck both to keep just the background, title, logo and captions.
French voices and word timing stay active. All choices update the preview.

`FrenchConversationShorts1` in n8n handles Gemini model discovery, JSON dialogue
writing and recording using the existing n8n credential. New jobs require
`gemini-3.8-flash-tts` for both formats, with the chosen character voices.
Speaker/delivery metadata is separate from verbatim French turns; original
24 kHz mono PCM WAV output is validated and retained without adding a second
WAV header or changing tempo. If the model is unavailable, discovery stops
before paid generation with an access/billing message. Saved jobs keep their
selected model, with legacy request and raw PCM support. The separate
FastAPI queue runs caption preflight before recording, local Whisper alignment,
deterministic HTML/CSS/SVG animation, H.264/AAC rendering and verified exports.
No podcast or folder-video contracts are changed.

After syncing this update, rebuild `shorts-service` while idle with
`docker compose up -d --build --no-deps shorts-service`. The schema fix is in the
service; safe provider error categories also need the updated Reels worker:
rerun `python3 tools/shorts-service/install-workflow.py` and publish
`FrenchConversationShorts1` as shown below. Existing recordings need no regeneration.
New model delivery still needs listening review on a fresh recording.

**Generation details** reports sanitized remote failures: HTTP 400 means a bad
request, 429 means a quota/rate limit, and 401/403 means credential/access failure.
Writing schemas keep paired caption structure but omit nested array cardinality
bounds, which Gemini may reject as too complex. Prompt/local validation still
enforces dialogue and caption limits. A controlled script recovery may pause at
**Dialogue ready** after caption preflight; **Record full dialogue with Gemini**
then starts the saved dialogue's recording without another writing request.

The default **Continuous two-speaker conversation** writes the whole dialogue
in one request and records both voices together in one Gemini request. It uses
the selected prebuilt character voices so Gemini can perform the exchanges
together. Caption fragments do not create separate recordings or extra pauses.

New writing responses use paired French/English chunk objects; normalization
preserves the existing persisted arrays and caption limits. A legacy array
mismatch can be repaired locally only when complete sentence boundaries match
and all original French/English text is retained. **Continue saved dialogue**
resumes a valid saved draft without another writing call.

The optional **Custom slow voices (separate takes)** path remixes each selected base voice into a
reusable French tutor persona. Gemini's custom voices support one speaker per
call, so dialogue generation uses one request per turn. First use creates voice
previews and stops at **Review slow voices**. Listen before choosing **Use these
voices and record dialogue**. Approved profiles are cached in `voices/profiles.json`
with their original preview WAVs; back up this folder with the jobs. Profiles
are scoped to the Gemini project and provider retention; stale/missing access
must be resolved rather than silently falling back to a different voice.

Each original turn WAV is checkpointed under `voice-turns/`, bound to the exact
script/model/custom voice inputs. A network retry retains completed turns and
does not approve previews implicitly. Old timing-stopped takes reuse their saved
audio instead of forcing a new recording. Assembly joins original
PCM frames without silence insertion, trimming, resampling or speed changes.
`voice-generation.json` records voice and turn provenance in the export. Pace
is still approximate: Gemini has no numeric speaking-rate control. The preview
step prevents treating an unreviewed custom persona as a verified slow voice.
Existing jobs keep their selected recording mode and saved response contract.
The recording modes use the existing dynamic URL/body worker contract.

Continuous scripts aim for 195/228/260 French words and 24/26/28 alternating
turns at 90/105/120 seconds. These prompt budgets reflect measured output near
130 words/minute; optional custom slow voices use about 105 words/minute of
content. Gemini still receives very slow, clear, natural learner delivery
directions, without per-turn deadlines or pressure to rush. Word ranges are
prompt suggestions only: valid complete scripts proceed without paid length
revisions. Mini podcast budgets scale with headroom below the five-minute target.
Actual duration and speaking rate are reported as nonblocking measurements in
**Voice pace details**. They never stop rendering or force a new recording.
Older timing stops offer **Continue with saved audio**, retaining the WAV and
cached timing; the retry does not consume Gemini quota. Existing completed
videos stay unchanged. No tempo edit, silence padding or automatic paid rerecord
is used. Audio format, matching transcript, captions and media decode still validate.
Word highlights and handoffs use local word timing. Mouth opening follows audio
volume with basic shape cues; it is not phoneme-accurate.

Durable state and stage inputs live in `assets/french-conversation/jobs/reel-*/`.
Exports are copied to `assets/french-conversation/exports/DATE-reel-ID/`, including
video, audio, bilingual SRT, script, interactive review, thumbnail, metadata draft,
verification and a SHA-256 manifest. Back up this entire generated asset tree.
The original channel PNG and its provenance are versioned under
`prototypes/french-conversation/branding/`, with settings in `branding.json`
beside that directory. The Docker build includes the logo in the service image;
it does not require a restored generated-assets folder to supply branding.
Uploaded images are decoded, oriented and saved as metadata-free JPEGs under
`backgrounds/`. Jobs freeze a `background.jpg` copy; exports include it and its
manifest hash, and interactive reviews embed it. Existing jobs without these
options retain their original cast and background.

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
`docker compose logs shorts-service`; restart n8n only if its version requires
it and production is idle. Reimporting the template is an update, so re-publish it.

## Recovery and offline checks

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
**Retry saved work** for local stages. Failed remote requests are not retried automatically. A
timed-out request stops after its persisted lease; check n8n/quota before retrying.
A service restart resumes local stages and preserves outstanding request leases.
Render/export retries keep the original WAV. A stopped script/preflight job can
be edited as JSON before recording; preserve matched French/English chunks.
Background/image/character and desk visibility/outfit/name choices are frozen per job;
make a new job to change them.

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
Social publishing is a later integration; this workflow creates downloadable media.
