import test from 'node:test';
import assert from 'node:assert/strict';
import {poseAt} from './rig-motion.mjs';

test('listener mouth stays at rest, including explicit speech cues', () => {
  for (let frame=0; frame<420; frame++) {
    const pose = poseAt(frame/30, {speaking:false, viseme:'AA', seed:2.7});
    assert.equal(pose.mouth,'rest');
    assert.equal(pose.openHand,false);
  }
});
test('supplied phoneme pose and blink overrides survive unchanged', () => {
  assert.equal(poseAt(2,{speaking:true,viseme:'FV',blink:1}).mouth,'FV');
  assert.equal(poseAt(2,{speaking:true,viseme:'rest',blink:1}).mouth,'rest');
  assert.equal(poseAt(2,{blink:1}).eyes,'eyes_closed');
  assert.equal(poseAt(4.6,{blink:0}).eyes,'eyes_open');
});
test('head and joint curves stay bounded and continuous at 120 fps', () => {
  let previous = poseAt(0,{speaking:true});
  for(let i=1;i<1800;i++) {
    const pose=poseAt(i/120,{speaking:true});
    assert(Math.abs(pose.head)<=1.8 && Math.abs(pose.bob)<=1.8);
    assert(pose.nearUpper>=-22 && pose.nearUpper<=-14);
    assert(pose.nearLower>=-61 && pose.nearLower<=-25);
    assert(Math.abs(pose.nearLower-previous.nearLower)<0.4);
    previous=pose;
  }
});
test('poses are reproducible and invalid time is rejected', () => {
  assert.deepEqual(poseAt(2.3,{speaking:true,seed:0.3}),poseAt(2.3,{speaking:true,seed:0.3}));
  for(const time of [-1,NaN,Infinity])assert.throws(()=>poseAt(time));
});
