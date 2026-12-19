import React from 'react';
import {AbsoluteFill, Composition, Img, registerRoot, staticFile, useCurrentFrame, getInputProps} from 'remotion';
import {clamp, mouthAt, conversationPoseAt, smoothedLevel, smooth} from './motion.mjs';

const pos = (left, top, extra = {}) => ({position: 'absolute', left, top, ...extra});
const Asset = ({name, x = 0, y = 0, style = {}}) => <Img src={staticFile(name)} style={pos(x, y, style)}/>;

// Same paths, eye colours and landmarks as studio/hosts.py. Only the lid opening,
// pupil translation and brow offsets vary; glasses remain rigid on the portrait.
function Eyes({right, pose}) {
  const iris = right ? '#815234' : '#276361';
  return <svg width="470" height="579" style={pos(0, 0)}>
    {[{x: 233, s: 1}, {x: 349, s: .78}].map(({x, s}, i) => {
      const lift = pose.brow * (i ? .82 : 1);
      return <g key={x} transform={`translate(${x},230) scale(${s},1)`}>
        <path d={`M-42 ${-27-lift} Q-22 ${-49-lift} 30 ${-35-lift} Q40 ${-28-lift} 30 ${-25-lift} Q-16 ${-35-lift} -42 ${-27-lift}`} fill="#37202b"/>
        {pose.eyeOpen > .07 ? <g transform={`scale(1,${pose.eyeOpen})`}>
          <path d="M-33 0 Q-8 -31 31 2 Q4 28 -33 0" fill="#fff6df"/>
          <g transform={`translate(${pose.gaze},0)`}>
            <circle r="14" fill="#27222e"/><circle r="12" fill={iris}/><circle r="8" fill="#171827"/>
            <circle cx="5" cy="-6" r="4" fill="#fffdf5"/><circle cx="-5" cy="5" r="1.8" fill="#fac47e"/>
          </g>
          <path d="M-40 -8 Q-30 -5 -26 -9 Q0 -27 32 2 Q-2 -18 -29 4Z" fill="#2a1d27"/>
          <path d="M-24 12Q-9 21 8 16" fill="none" stroke="#ae604f" strokeWidth="2"/>
        </g> : <path d="M-35 -2 Q-2 17 31 -2" fill="none" stroke="#321f29" strokeWidth="5"/>}
      </g>;
    })}
  </svg>;
}

function Host({right, frame, info, previousInfo}) {
  const p = conversationPoseAt(frame, info, right, previousInfo);
  const cue = mouthAt(info.scene, frame.t);
  const speaking = p.active ? smooth(.018, .10, frame.level) : 0;
  const stress = smooth(.45, .72, frame.level);
  return <div style={pos(0, 0, {width: 1920, height: 794, transform: right ? 'scaleX(-1)' : undefined})}>
    <div style={pos(189, 43 + p.bodyY)}>
      <Asset name={`layers/${right}-body.png`} x={-115} y={300} style={{transformOrigin: '350px 330px', transform: `rotate(${p.shoulderAngle}deg)`}}/>
      <div style={pos(p.headX, p.headY, {width: 470, height: 579, transformOrigin: '244px 375px', transform: `rotate(${-p.headAngle}deg) scaleX(${p.headScaleX})`})}>
        <Asset name={`layers/${right}-head.png`}/>
        <Eyes right={right} pose={p}/>
        <Asset name={`layers/${right}-glasses.png`}/>
        <div style={pos(237, 307, {width: 110, height: 66, transformOrigin: '57px 22px', transform: 'scaleY(.88)'})}>
          <Asset name={`layers/${right}-mouth-rest-0.png`} style={{opacity: (1-speaking) * (1-p.smile)}}/>
          {p.smile > 0 && <Asset name={`layers/${right}-mouth-smile-0.png`} style={{opacity: (1-speaking) * p.smile}}/>}
          <div style={pos(0, 0, {opacity: speaking})}>
            <Asset name={`layers/${right}-mouth-${cue.previous}-0.png`} style={{opacity: 1-cue.mix}}/>
            <Asset name={`layers/${right}-mouth-${cue.shape}-0.png`} style={{opacity: (1-stress) * cue.mix}}/>
            <Asset name={`layers/${right}-mouth-${cue.shape}-1.png`} style={{opacity: stress * cue.mix}}/>
          </div>
        </div>
      </div>
      <Asset name={`layers/${right}-arm-0.png`} x={-57} y={510-43-p.bodyY} style={{transformOrigin: '95px 213px', transform: `rotate(${-p.armAngle}deg)`}}/>
    </div>
  </div>;
}

function Scene({manifest}) {
  const f = useCurrentFrame();
  const raw = manifest.frames[f];
  const frame = {...raw, level: smoothedLevel(manifest.frames, f)};
  const info = manifest.scenes[frame.scene];
  const {scene, top, teaching} = info;
  const activeWord = scene.beats.filter(b => b <= frame.t + 1e-7).length - 1;
  const reserveScale = top / 794;
  // Held camera while reading, matching current renderer caption-reservation fit.
  const stageScale = teaching ? 960 / 854 : 1;
  const cropX = teaching ? (scene.speaker ? 1480 : 440) - 854 / 2 : 0;
  const column = teaching && !scene.example ? scene.speaker : 0;
  return <AbsoluteFill style={{background: '#191c2c', overflow: 'hidden'}}>
    <div style={pos((1920 - 1920 * reserveScale) / 2, 0, {width: 1920, height: 794, transform: `scale(${reserveScale})`, transformOrigin: '0 0'})}>
      <div style={pos(teaching ? column * 960 : 0, 0, {width: teaching ? 960 : 1920, height: 794, overflow: 'hidden'})}>
        <div style={pos(-cropX * stageScale, teaching ? -9 * stageScale : 0, {width: 1920, height: 794, transform: `scale(${stageScale})`, transformOrigin: '0 0'})}>
          <Asset name="background.png"/>
          {[0, 1].map(right => <Host key={right} right={right} frame={frame} info={info} previousInfo={manifest.scenes[frame.scene-1]}/>)}
          <Asset name="foreground.png" y={435}/>
        </div>
      </div>
      {teaching && <Asset name={`teaching-${info.index}.png`} x={(1-column)*960}
        style={{opacity: smooth(0, .35, frame.now - info.turn.start), transform: `translateY(${8 * (1-smooth(0, .45, frame.now-info.turn.start))}px)`}}/>}
    </div>
    <Asset name={`caption-${info.index}-${activeWord}.png`} y={top}/>
    <Asset name={`layers/${scene.speaker}-badge.png`} x={831} y={top - 36}/>
    <svg width="1920" height="1080" style={pos(0, 0)}>
      {[0, 1, 2, 3, 4, 5].map(j => {
        const h = 3 + frame.level * (4 + Math.abs(Math.sin(j*1.4+frame.now*8))*15);
        return <rect key={j} x={863+8*j} y={top-4-h} width="4" height={2*h} rx="2" fill="#191c2c"/>;
      })}
      <rect y="1069" width="1920" height="11" fill="#36405a"/>
      <rect y="1069" width={1920 * clamp((f+1)/manifest.durationInFrames)} height="11" fill="#ffd18b"/>
    </svg>
  </AbsoluteFill>;
}

function Root() {
  const {manifest} = getInputProps();
  return <Composition id="HostMotion" component={Scene} width={1920} height={1080}
    fps={manifest.fps} durationInFrames={manifest.durationInFrames} defaultProps={{manifest}}/>;
}
registerRoot(Root);
