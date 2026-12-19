// Offline integration check over the actual saved segment, without printing text.
import assert from 'node:assert/strict';
import {readFile, writeFile} from 'node:fs/promises';
import path from 'node:path';
import {conversationPoseAt, poseAt, smoothedLevel} from './motion.mjs';

if (!process.argv[2]) throw new Error('Usage: node check-motion.mjs PREVIEW_DIRECTORY [REPORT_PATH]');
const output = path.resolve(process.argv[2]);
const manifest = JSON.parse(await readFile(path.join(output, 'public/manifest.json'), 'utf8'));
assert.equal(manifest.frames.length, 900);
assert.equal(manifest.fps, 30);
// Angle limits are degrees/frame; translations are source-art pixels/frame.
// The original eased forearm settling reaches ~0.8 degrees/frame on short turns.
const limits = {headAngle: .5, headX: .4, headY: .7, armAngle: .85, gaze: 1.1, brow: .7};
const maxima = {before: {}, after: {}};
let switches = 0;
const previous = [undefined, undefined];
for (let f = 0; f < manifest.frames.length; f++) {
  const raw = manifest.frames[f];
  const frame = {...raw, level: smoothedLevel(manifest.frames, f)};
  const info = manifest.scenes[frame.scene];
  if (f && info.scene.speaker !== manifest.scenes[manifest.frames[f-1].scene].scene.speaker) switches++;
  for (const right of [0, 1]) {
    const poses = {
      before: poseAt(frame, info, right),
      after: conversationPoseAt(frame, info, right, manifest.scenes[frame.scene-1]),
    };
    assert.equal(poses.after.active, info.scene.speaker === right);
    assert.ok(Math.abs(poses.after.headAngle) < 5);
    assert.ok(poses.after.armAngle < 10);
    assert.ok(poses.after.eyeOpen >= 0 && poses.after.eyeOpen <= 1);
    if (previous[right]) for (const mode of ['before', 'after']) {
      for (const [key, limit] of Object.entries(limits)) {
        const delta = Math.abs(poses[mode][key]-previous[right][mode][key]);
        if (!maxima[mode][key] || delta > maxima[mode][key].delta) maxima[mode][key] = {delta, frame: f, right};
        if (mode === 'after') assert.ok(delta < limit, `${key} jump ${delta.toFixed(4)} at frame ${f}`);
      }
    }
    previous[right] = poses;
  }
}
const report = {frames: 900, speakerSwitches: switches, frameDeltaLimits: limits, maxFrameDeltas: maxima, passed: true};
await writeFile(process.argv[3] ? path.resolve(process.argv[3]) : path.join(output, 'motion-verification.json'), JSON.stringify(report, null, 2));
console.log(JSON.stringify(report));
