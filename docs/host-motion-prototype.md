# 30-second host motion evaluation

The isolated proof is implemented in `prototypes/host-motion/`. During these
prototype runs, production Python, Compose, workflows and persisted jobs were
unchanged. Setup needs pinned npm
dependencies, Chromium and a separate Docker runtime; all media processing and
verification run offline with source assets mounted read-only.

Local review artifacts are in `assets/previews/host-motion-20261219-b/`:
`review.html` provides synchronized full-size players; `comparison.mp4` compares
the saved finished video with the prototype; `rig-comparison.mp4` compares the
current Python rig with the prototype. `after.mp4` is 1920×1080, 30 fps, 30 seconds.
Use the control comparison to assess motion separately from the older video's
smaller captions. The saved segment covers a question, response, teaching panels
and speaker handoff. Full reproduction instructions are in the prototype README.
The user reviewed this first comparison and preferred the more natural animation;
it is the reference motion direction for the follow-up test.

## Visual changes and review points

| Area | Current rig | Prototype |
| --- | --- | --- |
| Head | Whole-portrait rotation and recurring sway | Smaller eased neck-pivot motion, translation and a slight horizontal turn approximation |
| Eyes | Abrupt open/closed eyelids and discrete gaze values | Independent progressive blinks, continuous partner/audience gaze and separate brow movement; rigid glasses retained |
| Shoulders | Torso follows a small integer breathing offset | Subpixel breathing and a restrained torso rotation independent of the head |
| Gestures | Broad forearm rotation, sometimes pointing | Sparse word-beat accents with anticipatory rise and slower settling around the same elbow landmark |
| Mouth | Hard switches between saved shapes | Short crossfades, a smoothed visual volume envelope and reduced opening; saved timing retained |
| Listener | Predominantly recurring and phrase-end tilts | Turn-aware acknowledgements, subtle brow/smile response and partner gaze; adjacent caption chunks share one turn |
| Teaching/text | Modern measured bilingual layouts | Exact current text images in a held Remotion composition, with word-index overlays and a small panel entry |

In the proof's first 6.7 seconds, compare Lucas's gesture and Emma's response near
the end of his question. From 6.7–23.4 seconds, inspect Emma's mouth, eyelids and
head in the teaching close-up. From 23.4 seconds onward, compare both hosts around
the handoff. The saved wardrobe, hair, face landmarks, earrings, glasses, watch,
colour palette and environment are reused. Captions reserve a consistent height
through each speaker turn, so the shorter final sentence does not enlarge the set
mid-thought. The control shares that reservation and the wide conversation shots;
its teaching close-up retains the existing slow push while Remotion holds it.

## Measured local render time

| Work | Wall time |
| --- | ---: |
| Current Python rig control, including encoding/audio | 72.29 s |
| Remotion bundle and browser setup | 26.63 s |
| Remotion 900-frame silent H.264 render | 40.53 s |
| Remotion including setup and eight review stills | 72.90 s |

Remotion used three browser workers, PNG frame capture, H.264 CRF 18 and the
`veryfast` preset. The control used one drawing process and two FFmpeg threads.
These are observations on this machine, not a controlled performance benchmark.
Final audio muxing, comparison exports and verification are recorded separately
in `verification.json`; setup downloads and the first inspection pass are excluded.

## Verification and limits

Four deterministic motion tests, two existing baseline tests, six existing teaching
tests and the current renderer's saved-asset integration check across all 62 source
scenes pass. Decoded frame inspection around the first blink confirms progressive
closure and reopening; a separate reaction sample shows the restrained listener
response. `motion-detail.jpg` records those samples. Media verification independently reconstructs the original recording
samples, compares the two encoded soundtracks, counts frames, checks dimensions
and duration, and rechecks source fingerprints. The audio input has exactly
720,000 PCM samples at 24 kHz and no tempo transformation. The saved MP4, timeline
and recordings are preserved. No Gemini request is made.

The rig remains flat: no true head yaw, cheek/jaw deformation, separate shoulder
joints, finger articulation or secondary hair movement. Mouth cues are heuristic,
and crossfades can soften their edges; this is not phoneme-accurate lip sync.
Teaching illustrations are held still in this test. The listener is absent in
teaching close-ups, and the saved segments tested do not establish full preset or
exercise parity. Visual frame inspection and signal checks do not establish
subjective learner comfort; the comparison should receive a normal playback review.

Remotion is useful for nested layer transforms, held cameras, timed overlays and
teaching-panel composition through its local [rendering API](https://www.remotion.dev/docs/renderer/render-media).
It does not supply a character rig. The proof retains Python text images to
preserve wrapping and baselines; native React teaching typography remains untested.
The evaluation retained the current production renderer. A full Remotion migration
would need focused proofs for typography, presets and exercises.
Check [Remotion's license FAQ](https://www.remotion.dev/docs/license/faq) for production eligibility.

## Follow-up: daytime café and fast speaker exchanges

The second saved segment is 51.5667–81.5667 seconds from `ep-5cde2f4f4e40`.
It covers 12 dialogue scenes and 11 speaker changes in 30 seconds. The daytime
café preset has different shirts, hair and colours, no headphones and Lucas's
glasses/watch. Both hosts remain visible throughout, providing more listener
and speaker-handoff coverage than the first clip's teaching close-ups.

Review `assets/previews/host-motion-cafe-20261219-a/review.html` or the labelled
`comparison.mp4` and `rig-comparison.mp4` beside it. The first proof is preserved.

Testing exposed discrete gaze and settling-nod changes at handoffs. Numeric pose
channels now blend over 300 ms using the previous scene's pose evaluated at the
same absolute time. Speaker ownership and saved mouth timing switch immediately;
no audio is stretched or delayed. Across this segment, the largest per-frame head
angle change fell from 1.13° to 0.29°, vertical head movement from 1.30 to 0.34 art
pixels, and gaze movement from 4.79 to 0.81 art pixels. The approved motion curves,
blink schedule and gesture amplitudes are retained. Listener smiles fade out with
speaking volume rather than showing beneath an active speaking mouth.

Five offline motion tests pass, including the rapid-handoff regression. Continuity
and movement-bound checks pass on all 900 frames of both saved manifests; the
first manifest's new check report is stored in the second directory to preserve
the original artifacts. The numerical check concerns character pose channels;
it does not measure changes caused by caption-dependent camera scaling. That
framing can still change between turns with different caption heights.

The café control render took 64.68 s. Remotion took 37.35 s for bundling/browser
setup and 45.61 s for the 900-frame encode; setup plus eight review stills totalled
89.46 s. These runs used the same settings as the first proof. All five media files
pass the 900-frame/30-second checks; all 720,000 input audio samples equal the saved
source, decoded before/after soundtracks are identical, and input hashes are
unchanged. The current renderer also passes its saved-asset integration check
across the second episode's 116 scenes. Media verification is recorded alongside
the output. This test expands coverage to a second saved look; it does not select
a production migration or establish exercise/native-React-typography parity.

## Pipeline integration after approval

The user accepted both motion proofs. The approved curves now run in the existing
Python renderer via `studio/motion.py` and `natural.py`; production does not need
Remotion, Node or Chromium. A synthetic reference generated by the approved
JavaScript implementation checks Python numerical parity to twelve decimal places.
Pillow rasterization uses bounded caches and small subpixel/angle quantization;
it is not a claim of pixel identity with Chromium.

`PODCAST_ANIMATION=natural` is the podcast default. `classic` restores the previous
performer, with eight sample frames confirmed pixel-identical to the previous
editor image. Context and a five-frame visual audio envelope are compiled before
the encoder splits work, preserving turns across workers without persistent
fields. Quiz/practice/title behavior, existing cameras and measured text layouts
are retained; mouth ownership is never delayed by the 300 ms numeric pose easing.

The complete saved 55.47-second episode was rendered in both modes under
`assets/previews/pipeline-animation-20261219-a/`. Compare `comparison.mp4` or open
`natural/lesson.mp4`. Both outputs contain 1,664 frames at 1080p/30 fps. Input job,
timeline and recording fingerprints are unchanged; both WAV tracks and decoded
MP4 soundtracks are identical. Caption crops and non-dialogue frames match across
modes. Full rendering took 73.04 s for classic and 168.72 s for natural on this
machine, including sample inspection and encoding. Natural motion adds CPU work;
the setting provides an explicit performance/compatibility fallback.

Seven Python motion tests, eight visual tests, two baseline tests, six teaching
tests and the story-scene check pass. Saved-asset integration checks cover all 178
scenes in the two longer saved episodes, including exercises. Offline rendering
uses read-only source mounts and no network. No Gemini call or existing-episode
replacement is involved. See `VIDEO.md` for activation, health and fallback commands.
The editor was rebuilt and activated while idle; its container is healthy and
`/health` reports `podcast_animation: natural`. Live preview and existing-video
protection pass; `live-verification.json` records these smoke checks.
