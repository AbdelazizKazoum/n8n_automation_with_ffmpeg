// Landmarks belong to the approved 1672x941 concept, not the production rig.
import {blinkAt, clamp, conversationPoseAt, smooth} from '../motion.mjs';

export const SIZE = {width: 1672, height: 941};
export const HOSTS = [
  {
    name: 'Emma', pivot: [415, 485],
    silhouette: 'M396 83 C460 77 507 105 528 153 C551 185 548 229 550 260 C558 298 550 330 552 361 C570 405 569 429 559 451 C594 481 615 526 626 580 L660 835 Q557 857 397 849 L105 845 Q78 821 93 777 L113 650 Q120 587 161 536 Q177 480 193 420 Q192 365 205 323 L215 218 Q233 130 304 99 Z',
    head: 'M396 83 C460 77 507 105 528 153 C551 185 548 229 550 260 C558 298 550 330 552 361 C570 405 569 429 559 451 Q581 478 567 513 L536 528 Q530 476 477 456 L474 491 Q448 532 417 540 L379 500 L371 467 Q342 505 328 565 Q310 651 264 665 Q202 643 188 594 Q173 556 193 510 L202 427 Q188 364 205 323 L215 218 Q233 130 304 99 Z',
    mouth: {x: 478, y: 358, rx: 59, ry: 40},
    eyes: [{x: 420, y: 280, rx: 43, ry: 32, angle: -12}, {x: 500, y: 260, rx: 32, ry: 31, angle: -17}],
  },
  {
    name: 'Lucas', pivot: [1281, 453],
    silhouette: 'M1220 81 Q1304 64 1390 103 Q1450 137 1464 222 L1451 306 Q1454 370 1428 409 Q1530 414 1584 483 Q1625 541 1634 648 L1645 828 Q1525 850 1370 850 L1004 842 Q1002 765 1018 671 L1042 518 Q1068 450 1147 420 L1170 397 Q1145 365 1156 322 L1150 242 Q1134 184 1173 127 Z',
    head: 'M1220 81 Q1304 64 1390 103 Q1450 137 1464 222 L1451 306 Q1454 370 1428 409 L1352 456 Q1305 490 1250 466 L1231 433 Q1180 415 1163 385 Q1145 365 1156 322 L1150 242 Q1134 184 1173 127 Z',
    mouth: {x: 1238, y: 366, rx: 67, ry: 46},
    eyes: [{x: 1197, y: 260, rx: 39, ry: 33, angle: 11}, {x: 1273, y: 283, rx: 41, ry: 32, angle: 11}],
  },
];

export function mouthWeights(frame, info, host) {
  if (info.scene.speaker !== host) return {wide: 0, round: 0, opening: 0};
  let index = info.scene.beats.filter(t => t <= frame.t).length - 1;
  const tokens = info.scene.fr.split(/\s+/);
  index = Math.max(0, Math.min(tokens.length-1, index));
  const word = tokens[index].toLowerCase();
  const at = info.scene.beats[index] || 0;
  const next = info.scene.beats[index+1] || info.scene.duration;
  const age = clamp((frame.t-at)/Math.max(.08, next-at));
  const rounded = /ou|eau|on|\bu\b|[uoôû]/.test(word);
  const consonant = /^[mbp]/.test(word) ? smooth(.02, .24, age) : 1;
  const level = smooth(.012, .055, frame.level) * consonant;
  // Heuristic syllable pulses stay inside the actual saved word interval.
  const syllables = Math.min(3,Math.max(1,(word.match(/[aeiouyàâäéèêëîïôöùûü]+/g)||[]).length));
  const articulation = .25+.75*Math.sin(Math.PI*age*syllables)**2;
  const opening = level*(.28+.72*articulation*smooth(.015,.22,frame.level));
  return {wide: level, round: level * (rounded && host===0 ? 1 : 0), opening};
}

export function pose(frame, info, host, previous) {
  const p = conversationPoseAt(frame, info, host, previous);
  return {
    angle: clamp(p.headAngle*.16,-.5,.5),
    x: p.headX*.22, y: p.headY*.28,
    bodyY: p.bodyY*.32,
    eyeClosed: 1-blinkAt(frame.now,host),
    mouth: mouthWeights(frame,info,host),
  };
}
