import test from 'node:test';
import assert from 'node:assert/strict';
import {mouthWeights,pose,HOSTS} from './rig.mjs';

const info={start:0,scene:{speaker:0,fr:'Bonjour vous allez bien ?',duration:4,beats:[0,.6,1.2,2,3]},
  turn:{start:0,end:4,beats:[0,.6,1.2,2,3]},teaching:false};

test('silent or listening characters never articulate',()=>{
  for(let i=0;i<120;i++){
    const f={t:i/30,now:i/30,level:1};
    assert.deepEqual(mouthWeights(f,info,1),{wide:0,round:0,opening:0});
    const silent=mouthWeights({...f,level:0},info,0);
    assert.equal(silent.wide,0);assert.equal(silent.round,0);
    assert.equal(silent.opening,0);
  }
});

test('pose bounds keep the approved illustration restrained',()=>{
  for(let host=0;host<2;host++){
    let previous;
    for(let f=0;f<120;f++){
      const p=pose({t:f/30,now:f/30,level:.3},info,host);
      assert.ok(Math.abs(p.angle)<=.5);
      assert.ok(Math.abs(p.x)<1.2 && Math.abs(p.y)<1.3);
      assert.ok(p.eyeClosed>=0 && p.eyeClosed<=1);
      if(previous)assert.ok(Math.abs(p.angle-previous.angle)<.13);
      previous=p;
    }
  }
});

test('both portraits have independent blink schedules',()=>{
  const events=[0,1].map(host=>Array.from({length:300},(_,i)=>pose({t:i/30,now:i/30,level:0},info,host).eyeClosed));
  assert.ok(events.every(v=>Math.max(...v)>.95));
  assert.notDeepEqual(events[0],events[1]);
});

test('round articulation is confined to matching spoken words',()=>{
  const unrounded={...info,scene:{...info.scene,fr:'Merci merci merci merci merci'}};
  assert.equal(mouthWeights({t:1.3,now:1.3,level:.3},unrounded,0).round,0);
  const round=mouthWeights({t:.8,now:.8,level:.3},info,0);
  assert.ok(round.round>0);
  assert.ok(HOSTS.every(h=>h.eyes.length===2 && h.pivot.length===2));
});

test('opening varies within recorded words and stays bounded',()=>{
  const values=Array.from({length:60},(_,i)=>mouthWeights({t:i/30,now:i/30,level:.3},info,0).opening);
  assert.ok(Math.max(...values)-Math.min(...values)>.3);
  assert.ok(values.every(v=>v>=0 && v<=1));
});
