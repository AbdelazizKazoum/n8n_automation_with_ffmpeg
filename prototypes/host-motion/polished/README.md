# Polished-art conversation proof

An isolated Remotion test of the approved higher-detail character concept. It
uses existing recorded French and timing from a verified host-motion proof.
It does not modify the producer, Compose, workflows, production art or jobs.

The current proof is `assets/previews/polished-motion-20261219-d/review.html`:
8.57 seconds, 257 frames at 1080p/30 fps, three complete dialogue lines and two
speaker changes. `polished-conversation.mp4` is the full-size result;
`comparison.mp4` puts the approved still next to its animated version with one
soundtrack. Failed/intermediate reviews remain separate in the `-a` and `-b`
directories; `-c` is the earlier checked crossfade test, and `-d` adds a clean-mouth
underlay and controlled lip opening. Use `-d` for the final reviewed result.

## Reproduce offline

The parent prototype's pinned dependencies, browser and `sfe-host-motion-proof`
image must already exist. The approved art, generated expression plates and
saved source proof are local ignored inputs. No model or network is used by the
following command. Choose a new output name:

```sh
bash prototypes/host-motion/polished/run.sh polished-art-new-review
```

The default source is the saved café proof. A second argument selects a different
verified host-motion proof directory. Preparation works with ten seconds of
recording, then packaging ends at the last complete caption boundary between five
and ten seconds. It fails instead of replacing any completed output.

## Artwork and motion

The built-in image-generation tool produced aligned full-frame blink, clean-mouth
underlay and mouth-pose plates from
the approved concept. They are in `assets/previews/polished-animation-assets-20261219/`
with their prompts. The candidate clean room plate is retained for future rigging;
the reviewed composition holds the approved reference behind feathered portrait
regions to avoid exposing unpainted neck/hair regions or changing the room.

`rig.mjs` defines concept-specific silhouette, head, eye and mouth masks. Head
settling and small breathing movements reuse the approved deterministic motion
curves with a smaller range. Generated closed-eye poses are revealed progressively
on independent blink schedules. Speakers alone receive mouth-pose overlays, using
saved word onsets and a smoothed recording envelope. Emma also has a rounded
mouth pose; Lucas uses the subtler open/rest pair because the generated round
pose did not match his natural lip colour. A clean underlay removes the rest lips
before the new mouth is drawn, avoiding a persistent doubled lip outline. Mouth
opening varies with recorded energy and heuristic syllable positions inside each
saved word, with a five-frame smoothing window. Each mouth transition is smoothed
without anticipating another speaker's voice. Hands, desk and microphones remain
resting and stable.

This is a limited single-view 2D portrait proof, **not a fully articulated rig**.
It does not establish natural performance for new head views, free hand gestures,
hair physics, wardrobe changes or a large emotional range. Lip articulation is
heuristic rather than phoneme-aligned; pose interpolation can soften the lip
edges. The next rigging work requires separately painted parts, clean overlap
regions and matching facial poses before increasing movement amplitudes. Text
and the production renderer are unchanged.

## Verification

Five deterministic tests cover motion bounds, independent blink schedules,
speaker ownership, rounded-word selection and variable mouth opening. Packaging independently
reconstructs each delivered source PCM sample, checks AAC correlation, decodes
both output videos, verifies frame count/duration, and rechecks input hashes.
Video trimming precedes audio muxing so encoder buffering cannot cut off speech.
`verification.json` records the result; `render-timing.json` records the Remotion
working-range render, including inspection stills.

The final local working-range render took 82.79 seconds including 31.84 seconds
of setup and ten inspection stills, using three browser workers. The encoded
working range is ten seconds; delivery is trimmed to 8.57 seconds at a complete
dialogue boundary. This is an observation on this machine, not a renderer benchmark.
