import test from 'node:test';
import assert from 'node:assert/strict';
import {recordedStateAt} from './timing.mjs';

const recording={script:{speakers:[{id:'emma'},{id:'lucas'}]},timeline:{duration:2,envelopeHz:10,rms:Array(21).fill(.05),openings:Array(21).fill(.6),turns:[
  {speaker:'emma',start:0,end:1,fr:'Bonjour ! Comment allez-vous ?',words:[{text:'Bonjour',tokenIndex:0,start:.1,end:.35},{text:'Comment',tokenIndex:2,start:.4,end:.6},{text:'allez-vous',tokenIndex:3,start:.65,end:.8}]},
  {speaker:'lucas',start:1,end:2,fr:'Très bien.',words:[{text:'Très',tokenIndex:0,start:1.2,end:1.45},{text:'bien.',tokenIndex:1,start:1.5,end:1.8}]}
]}};
const pages=[[{fr:'Bonjour !'},{fr:'Comment allez-vous ?'}],[{fr:'Très bien.'}]];

test('real word time chooses the correct page despite standalone punctuation',()=>{
  const first=recordedStateAt(recording,.2,pages),second=recordedStateAt(recording,.5,pages);
  assert.equal(first.page,0);assert.equal(first.highlight,0);
  assert.equal(second.page,1);assert.equal(second.highlight,0);
  assert.equal(second.word.text,'Comment');assert.equal(second.context.info.scene.speaker,0);
});
test('speaker ownership switches at the measured handoff and silence clears activity',()=>{
  const next=recordedStateAt(recording,1.3,pages),gap=recordedStateAt(recording,1.05,pages);
  assert.equal(next.index,1);assert.equal(next.context.info.scene.speaker,1);assert.equal(next.context.previous.scene.speaker,0);
  assert.ok(next.opening>0);assert.equal(gap.opening,0);assert.equal(gap.highlight,-1);
});
test('quiet audio and the end of the recording close the mouth',()=>{
  const quiet=structuredClone(recording);quiet.timeline.rms.fill(0);
  assert.equal(recordedStateAt(quiet,.5,pages).opening,0);
  const end=recordedStateAt(recording,2,pages);assert.equal(end.opening,0);assert.equal(end.highlight,-1);
  assert.throws(()=>recordedStateAt(recording,NaN,pages));assert.throws(()=>recordedStateAt(recording,-1,pages));
});
