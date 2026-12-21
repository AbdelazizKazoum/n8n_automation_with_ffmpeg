# Local planning app

The React/TypeScript/Vite app in `tools/planner-ui/` is built into the producer
image and served at `/app/` on port 8092. `/` redirects there; `/legacy` keeps
the immediate-submit Studio. Vite development proxies the same-origin API paths
to port 8092. No credential or model client is bundled into the frontend.

## Persistence and execution

`tools/producer/scheduler.py` stores plans, recurring schedules, request IDs and
queue reservations in `assets/planner/plans.sqlite3`, mounted at `/planner`.
SQLite transactions use WAL and full synchronization. This database is separate
from the existing episode directories and n8n database. Run one producer process
per queue, using the default single Uvicorn worker.

The FastAPI lifespan starts a scheduler thread immediately, then checks every
15 seconds. It only submits due plans into the existing producer queue. The
published `FrenchTopicsAuto1` workflow continues to call `/dispatch?cloud=true`
and perform the existing Gemini/local/render stages. Closing the browser has no
effect. **Everyday Reel** and **Mini podcast** plans freeze their Reels settings
and hand off the reserved `reel-…` ID to port 8093. Leaving Docker off
postpones work; leaving n8n unpublished queues jobs
but prevents stage execution. The UI shows real job stages and errors; it does
not claim to monitor n8n availability.

Before queue handoff, a transaction saves the episode ID, resolved Topic input
including the complete look, and `submitting` state. Recurring reservations also
advance their cursor in that transaction. The existing-format job is atomically
written and synchronized before acknowledging `submitted`. Replaying a pending
handoff uses the same ID and input; an existing job is verified and returned,
without resetting its stage or recordings. Transient handoff errors are retried
every tick. Production errors require the existing stage retry, which retains
the ID and visuals. Submitted/submitting plans are immutable; duplicate them for
a fresh draft. Direct legacy `/jobs` submissions retain their original fresh-ID
semantics; use the planner API for idempotent planning.

## Time and selection rules

- Dates are local ISO times to the minute plus an IANA timezone, default
  `Africa/Casablanca`. The backend resolves them using packaged `tzdata`, never
  a fixed offset or the browser's timezone. Intended publishing dates are stored
  with the plan and must not precede an explicit creation date.
- Individual dates select active plans only. Draft/cancelled plans never run.
  Active topics without dates are eligible for a weekly schedule of the same
  production type. Earlier schedules default to long episodes.
- A recurring occurrence selects one eligible topic by ascending queue position,
  then creation time and ID, optionally restricted to a collection. Simultaneous
  schedules reserve independently under the database transaction. An empty queue
  consumes the occurrence; adding a topic later waits for the next occurrence.
- `catch_up_once` submits each overdue individually dated plan once. For a
  recurring schedule, all missed occurrences coalesce into at most one topic on
  return, then the cursor moves strictly beyond now. No recurring backlog burst.
- `skip` discards dates more than 60 seconds late. The grace interval allows the
  normal polling delay. Individual plans become `missed` and can be edited back
  to draft/active; recurring schedules record `skipped` and advance their cursor.
- Repeated wall times use the first occurrence only. Nonexistent individual
  times are rejected; nonexistent weekly occurrences are skipped. Pausing a
  recurring schedule preserves its cursor, so its missed-date policy applies
  when resumed. Changing weekdays/time/timezone resets its next date after now.
- Each tick reserves up to 25 new items, in addition to replaying its outbox.
  Intended publication dates prefill the Reels approval form. A finished
  export and explicit per-platform approval are required before an upload is due.

## Reels posting

Open **Reels** or follow **Open Reel** from a submitted plan. A ready Reel has
downloads and editable titles, descriptions and tags for YouTube Shorts,
Instagram, Facebook and TikTok. New exports get a Gemini draft from the saved
dialogue and shared channel tags. A local template is available immediately
and for earlier exports. Use **Copy caption** for a description with hashtags.

YouTube Shorts, Instagram and Facebook can use the opt-in n8n workers.
Choose the platform, review the video and save its posting details, optionally
set a date, then approve. Each queue entry freezes the reviewed text. YouTube
also asks for visibility and audience. TikTok posting materials are available
for manual upload. [Worker setup and recovery](../tools/shorts-service/README.md#reels-publishing)

## API

`GET /planner` returns plans, schedules, scheduler health and UTC creation dates.
`POST /planner/plans` accepts `{request_id: UUID, plans: [Plan, ...]}` (1–100).
Repeat the same UUID and payload to retrieve the same result; a different payload
with that UUID returns 409. `PUT /planner/plans/{id}` takes
`{revision, value: Plan}`; stale revisions return 409. The React app keeps an
unacknowledged create request ID in session storage to recover a lost response.

`POST /planner/schedules` takes `{request_id: UUID, value: Schedule}`.
`PUT /planner/schedules/{id}` takes `{revision, value: Schedule}`. Weekdays use
0 for Monday through 6 for Sunday. Schedule creation is idempotent by UUID.
Pydantic rejects unknown plan/schedule fields and invalid style/date settings.
Models and complete input fields live in `scheduler.py` and `contracts.py`.

The app reuses `/looks`, `/preview`, `/jobs`, stage retry and subtitle/script
downloads. `/media/{episode}` serves finished MP4s with byte ranges; add
`?download=true` for a download. Media paths are restricted to valid saved
episode IDs and ready jobs. Existing renderer and job formats remain intact.

## Recovery and later work

Back up the planner directory together with episode, audio, video and export
directories. Stop the producer before making a filesystem backup of SQLite;
copy the entire directory, including any WAL files. Restore these together, then
start the producer; do not delete reservations to resolve a stopped episode.
Use `PLANNER_SCHEDULER_ENABLED=0` to inspect/edit plans without new scheduled
handoffs. This does not stop n8n processing already queued jobs.

Publishing long episodes is outside the Reels workflow.
The approved Python animation and graphics remain in use; the polished Remotion
experiment is paused and its files are retained.
