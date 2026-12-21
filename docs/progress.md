# Progress

Last consolidated: 2026-12-21.

## Reels

The updated studio is live on port 8093 for everyday conversations and mini
podcasts. See the [studio guide](../VIDEO.md#instagram-and-tiktok-reels) for
controls and the [service runbook](../tools/shorts-service/README.md) for recovery.

- Everyday conversations have ten selectable characters. Adrien, Maxime, Karim
  and Camille were added as fixed presets. All eight portraits beyond Emma and
  Lucas were polished using the original podcast portraits as the reference.
  The updated artwork uses the existing rig, outfits and voice assignments.
- The title follows the channel logo's palette. The caption area keeps the light
  blue backdrop, with a white current card, a pale blue upcoming card and
  aligned speaker labels. A tinted inset groups English and right-to-left
  Arabic beneath the larger French text. Both translations use the same size.
- New jobs request Modern Standard Arabic in the same writing call as French
  and English. Audio stays French. Exports include an Arabic SRT with matching
  cue times. Earlier French/English jobs remain supported with their saved text
  and recordings.

Verification included 37 offline Reels checks after Arabic support, 490
outfit/pose samples for the updated cast, desktop and mobile caption handoffs,
long-caption preflight and a legacy French/English preview. A synthetic
recording passed alignment, rendering and export with matching SRT times and
preserved audio. The final caption design was verified in live adult, child and
mini-podcast previews. This work made no Gemini requests.

Earlier recovery work confirmed that a timing-stopped Reel could reach
**Ready** using its original audio after a listening-confirmed Whisper
correction. The finished Reel was shorter than requested.

### Open checks and next steps

- Review the next real conversation from writing through export for Arabic
  accuracy, caption pacing on a phone, learner-friendly French delivery and
  approximate duration. The current writing budgets and three-language
  generation have yet to be checked with fresh Gemini audio and text.
- Listen to the saved custom voice previews before recording a full custom
  dialogue. Check continuity between turns and recovery from a partial run.
- Verify a longer mini podcast end to end, including the five-minute target.
- For paused jobs on another installation, check Whisper readiness, shared
  mounts and job diagnostics there before retrying with saved audio.
  [Recovery steps](../tools/shorts-service/README.md#recovery)

Mouth movement is approximate. Posting is manual.

## Other pipelines

The folder renderer, planner and long-podcast pipeline were outside this
session's scope. The planner's durable scheduling and the long podcast's
approved motion and teaching graphics remain the current production paths.
See the [planner guide](planner.md) and [motion review](host-motion-prototype.md).

- Review a fresh long-podcast recording for learner pace and clarity. Collect a
  timestamp or screenshot for any remaining scene alignment issue.
- Check generated thumbnails and metadata before manual publishing. Monitor
  storage used by organized media copies.
- The polished-art Remotion prototype is paused. It still needs an articulated
  rig before production integration.
