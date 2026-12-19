import test from 'node:test';
import assert from 'node:assert/strict';
import {blinkAt, conversationPoseAt, mouthAt, poseAt, smoothedLevel} from './motion.mjs';

const info = {scene: {speaker: 0, fr: 'Bonjour ?'}, teaching: false,
  turn: {start: 0, end: 10, beats: Array.from({length: 30}, (_, i) => i / 3)}};
test('frame addressing is deterministic and movement stays restrained', () => {
  for (const right of [0, 1]) {
    let previous;
    for (let f = 0; f < 900; f++) {
      const now = f / 30;
      const p = poseAt({now, level: .4}, info, right);
      assert.deepEqual(p, poseAt({now, level: .4}, info, right));
      assert.ok(Math.abs(p.headAngle) < 4);
      assert.ok(p.armAngle < 10);
      assert.ok(p.eyeOpen >= 0 && p.eyeOpen <= 1);
      if (previous) {
        assert.ok(Math.abs(p.headAngle-previous.headAngle) < .4);
        assert.ok(Math.abs(p.armAngle-previous.armAngle) < .5);
      }
      previous = p;
    }
  }
});
test('blinks have intermediate lids and hosts blink independently', () => {
  const left = Array.from({length: 600}, (_, f) => blinkAt(f / 120, 0));
  assert.ok(left.some(v => v < .01));
  assert.ok(left.some(v => v > .1 && v < .9));
  assert.ok(left.every(v => v >= 0 && v <= 1));
  assert.notEqual(blinkAt(1.25, 0), blinkAt(1.25, 1));
});
test('listener reacts to turn end and keeps mouth inactive', () => {
  const during = poseAt({now: 1, level: .7}, info, 1);
  const ending = poseAt({now: 9.7, level: .7}, info, 1);
  assert.equal(ending.active, false);
  assert.ok(ending.headY > during.headY + 1);
  assert.ok(ending.smile > 0);
});
test('mouth cues retain saved timing with a short interpolation window', () => {
  const scene = {mouth: [[0, 'soft'], [.5, 'shut'], [.8, 'round']]};
  assert.equal(mouthAt(scene, .4).shape, 'soft');
  assert.equal(mouthAt(scene, .5).shape, 'shut');
  assert.ok(mouthAt(scene, .5).mix > 0 && mouthAt(scene, .5).mix < 1);
  assert.equal(mouthAt(scene, .9).shape, 'round');
  assert.equal(mouthAt(scene, .9).mix, 1);
  assert.equal(smoothedLevel([{level: 0}, {level: 1}, {level: 0}], 1), 1/3);
});

test('rapid handoffs ease gaze and listener poses without delaying speaker ownership', () => {
  const first = {...info, start: 0, scene: {speaker: 0, fr: 'Bonjour.'}, turn: {...info.turn, end: 2.8}};
  const second = {...info, start: 2.8, scene: {speaker: 1, fr: 'Comment ?'}, turn: {start: 2.8, end: 5.5, beats: [2.8,3.1,3.4,3.8]}};
  for (const right of [0, 1]) {
    let previous = poseAt({now: 2.8-1/30, level: .4}, first, right);
    for (let f = 0; f < 15; f++) {
      const frame = {now: 2.8+f/30, level: .4};
      const current = conversationPoseAt(frame, second, right, first);
      assert.equal(current.active, right === 1);
      assert.ok(Math.abs(current.headAngle-previous.headAngle) < .5);
      assert.ok(Math.abs(current.headY-previous.headY) < .7);
      assert.ok(Math.abs(current.gaze-previous.gaze) < 1.1);
      if (f >= 9) assert.deepEqual(current, poseAt(frame, second, right));
      previous = current;
    }
  }
});
