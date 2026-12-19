// Pure, frame-addressable motion. No random(), wall clock, CSS animation or state.
export const clamp = (v, lo = 0, hi = 1) => Math.max(lo, Math.min(hi, v));
export const smooth = (a, b, x) => {
  const k = clamp((x - a) / (b - a));
  return k * k * (3 - 2 * k);
};
const bump = (t, at, length) => {
  const k = (t - at) / length;
  return k > 0 && k < 1 ? Math.sin(Math.PI * k) ** 2 : 0;
};

export function blinkAt(now, right) {
  const cycle = 4.3 + right * .63;
  const k = Math.floor(now / cycle);
  let closed = 0;
  for (let n = k - 1; n <= k + 1; n++) {
    const at = n * cycle + 1.16 + .43 * Math.sin(n * 2.31 + right);
    // 80 ms closing, 35 ms hold, 125 ms opening; each host has its own rhythm.
    closed = Math.max(closed, smooth(at, at + .08, now) * (1 - smooth(at + .115, at + .24, now)));
  }
  return 1 - closed;
}

export function poseAt(frame, info, right) {
  const {now, level} = frame;
  const {scene, turn, teaching} = info;
  const active = scene.speaker === right;
  const age = now - turn.start;
  const enter = smooth(0, .6, age);
  const exit = 1 - smooth(turn.end - .6, turn.end, now);
  const speaking = active ? enter * exit : 0;
  // One acknowledgement near the phrase end; a smaller one after a long thought.
  const response = active ? 0 : Math.max(bump(now, turn.end - .85, 1.05), .45 * bump(age, 3.15, 1.3));
  const question = scene.fr.includes('?');
  const phase = now + right * 2.32;
  let accent = 0;
  // Widely spaced beat accents, with a soft anticipatory rise and long settling.
  for (let i = 3; i < turn.beats.length; i += 9) {
    accent = Math.max(accent, bump(now, turn.beats[i] - .24, 1.8));
  }
  const audience = teaching ? smooth(0, .65, age) :
    (active && !question ? .75 * bump(age, .8, 3.8) : 0);
  const breathe = Math.sin(phase * 1.13);
  return {
    active,
    headAngle: .65 * Math.sin(phase * .82) + (question ? 1.4 : -.65) * speaking - 2.7 * response - .5 * accent * speaking,
    headX: 1.3 * Math.sin(phase * .51) + 2.4 * speaking,
    headY: .8 * breathe + 3.1 * response + .6 * speaking * level,
    headScaleX: 1 - .009 * (1 - audience),
    bodyY: 1.15 * breathe,
    shoulderAngle: .22 * Math.sin(phase * .64) - .24 * speaking,
    armAngle: 1.1 + speaking * (2.4 + 6.2 * accent) + 1.6 * response,
    gaze: 6.5 * (1 - audience) + .45 * Math.sin(phase * .4),
    eyeOpen: blinkAt(now, right),
    brow: (question ? 3.5 : 1.2) * speaking + 2.6 * response,
    smile: active ? 0 : response * .42,
  };
}

export function mouthAt(scene, t) {
  let previous = 'rest', shape = 'rest', at = -1;
  for (const [time, cue] of scene.mouth) {
    if (time > t + .025) break;
    previous = shape;
    shape = cue;
    at = time;
  }
  return {previous, shape, mix: smooth(at - .025, at + .065, t)};
}

export function conversationPoseAt(frame, info, right, previousInfo) {
  const current = poseAt(frame, info, right);
  const mix = smooth(info.start, info.start + .3, frame.now);
  if (!previousInfo || mix === 1) return current;
  // A listener's nod/gaze can still be settling when they start speaking.
  // Evaluate the prior pose at the same absolute time, then blend its numeric
  // channels. Mouth ownership switches immediately with the saved speaker.
  const previous = poseAt(frame, previousInfo, right);
  return Object.fromEntries(Object.entries(current).map(([key, value]) => [key,
    typeof value === 'number' ? previous[key] + (value - previous[key]) * mix : value]));
}

export function smoothedLevel(frames, f) {
  // 5-frame symmetric envelope: visual easing only; audio samples never change.
  const weights = [1, 2, 3, 2, 1];
  return weights.reduce((s, w, i) => s + w * frames[clamp(f + i - 2, 0, frames.length - 1)].level, 0) / 9;
}
