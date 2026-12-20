export const clamp = (value, low, high) => Math.max(low, Math.min(high, value));
export function ease(value) {
  const t = clamp(value, 0, 1);
  return t * t * (3 - 2 * t);
}

// A deterministic pose sampler shared by browser review and future frame renders.
// Actual production must supply aligned visemes; the default cycle is only a rig proof.
export function poseAt(time, {speaking = false, seed = 0, gesture = 'palm', viseme = null, blink = null} = {}) {
  if (!Number.isFinite(time) || time < 0) throw new Error('Pose time must be finite and nonnegative.');
  const phase = time + seed;
  const cycle = phase % 4.7;
  const eyeClose = blink ?? (cycle > 4.48 ? Math.sin((cycle - 4.48) / 0.22 * Math.PI) : 0);
  const pulse = speaking && gesture === 'palm' ? Math.sin(clamp((time % 8 - 1.4) / 3.2, 0, 1) * Math.PI) ** 2 : 0;
  const speakingShapes = ['MBP', 'E', 'A', 'O', 'U', 'FV', 'AA', 'E'];
  return {
    head: Math.sin(phase * 1.13) * (speaking ? 1.8 : 0.65),
    bob: Math.sin(phase * 1.7) * (speaking ? 1.8 : 0.7),
    shoulder: Math.sin(phase * 1.2) * 0.7,
    eyes: eyeClose > 0.45 ? 'eyes_closed' : 'eyes_open',
    mouth: speaking ? (viseme ?? speakingShapes[Math.floor(time * 7) % speakingShapes.length]) : 'rest',
    nearUpper: -14 - pulse * 8,
    nearLower: -25 - pulse * 36,
    farUpper: 12 + Math.sin(phase) * 0.5,
    farLower: 25,
    openHand: pulse > 0.12
  };
}
