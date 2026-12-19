import React from 'react';
import {AbsoluteFill, Composition, Img, registerRoot, staticFile, useCurrentFrame, getInputProps} from 'remotion';
import {smoothedLevel} from '../motion.mjs';
import {HOSTS, SIZE, pose, mouthWeights} from './rig.mjs';

const image = (name, extra={}) => <image href={staticFile(`art/${name}.png`)} x="0" y="0" width={SIZE.width} height={SIZE.height} {...extra}/>;

function Host({host, frame, info, previous, mouth}) {
  const h=HOSTS[host];
  const p=pose(frame,info,host,previous);
  const prefix=`host-${host}`;
  const m=h.mouth;
  return <g>
    <defs>
      <filter id={`${prefix}-soft`} x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="5"/></filter>
      <mask id={`${prefix}-body`} maskUnits="userSpaceOnUse" x="0" y="0" width={SIZE.width} height={SIZE.height}>
        <path d={h.silhouette} fill="white" filter={`url(#${prefix}-soft)`}/>
      </mask>
      <mask id={`${prefix}-head`} maskUnits="userSpaceOnUse" x="0" y="0" width={SIZE.width} height={SIZE.height}>
        <path d={h.head} fill="white" filter={`url(#${prefix}-soft)`}/>
      </mask>
      <radialGradient id={`${prefix}-mouthfade`}>
        <stop offset="70%" stopColor="white"/><stop offset="100%" stopColor="black"/>
      </radialGradient>
      <mask id={`${prefix}-mouth`} maskUnits="userSpaceOnUse" x={m.x-m.rx} y={m.y-m.ry} width={2*m.rx} height={2*m.ry}>
        <ellipse cx={m.x} cy={m.y} rx={m.rx} ry={m.ry} fill={`url(#${prefix}-mouthfade)`}/>
      </mask>
      <mask id={`${prefix}-lips`} maskUnits="userSpaceOnUse" x={m.x-m.rx} y={m.y-m.ry} width={2*m.rx} height={2*m.ry}>
        <ellipse cx={m.x} cy={m.y} rx={m.rx*.77} ry={m.ry*.77} fill={`url(#${prefix}-mouthfade)`}/>
      </mask>
      {h.eyes.map((e,i)=><React.Fragment key={i}>
        <radialGradient id={`${prefix}-eyefade-${i}`}><stop offset="76%" stopColor="white"/><stop offset="100%" stopColor="black"/></radialGradient>
        <mask id={`${prefix}-eye-${i}`} maskUnits="userSpaceOnUse" x={e.x-e.rx-5} y={e.y-e.ry-5} width={2*e.rx+10} height={2*e.ry+10}>
          <ellipse cx={e.x} cy={e.y} rx={e.rx} ry={e.ry} fill={`url(#${prefix}-eyefade-${i})`} transform={`rotate(${e.angle} ${e.x} ${e.y})`}/>
        </mask>
        <clipPath id={`${prefix}-lid-${i}`}>
          <rect x={e.x-e.rx-8} y={e.y-e.ry-8} width={e.rx*2+16} height={(e.ry+8)*2*p.eyeClosed}/>
        </clipPath>
      </React.Fragment>)}
    </defs>
    <g transform={`translate(0 ${p.bodyY})`}>{image('reference',{mask:`url(#${prefix}-body)`})}</g>
    <g transform={`translate(${p.x} ${p.y+p.bodyY}) rotate(${p.angle} ${h.pivot[0]} ${h.pivot[1]})`} mask={`url(#${prefix}-head)`}>
      {image('reference')}
      {h.eyes.map((_,i)=><g key={i} mask={`url(#${prefix}-eye-${i})`} clipPath={`url(#${prefix}-lid-${i})`}>{image('blink')}</g>)}
      <g mask={`url(#${prefix}-mouth)`} opacity={mouth.wide}>
        {image('clean-mouth')}
        <g transform={`translate(0 ${(m.y-14)*(1-(.33+.67*mouth.opening))}) scale(1 ${.33+.67*mouth.opening})`}>
          <g mask={`url(#${prefix}-lips)`}>
            {image('wide')}
            {image('round',{opacity:mouth.wide>0?mouth.round/mouth.wide:0})}
          </g>
        </g>
      </g>
    </g>
  </g>;
}

function Scene({manifest}) {
  const f=useCurrentFrame();
  const raw=manifest.frames[f];
  const frame={...raw,level:smoothedLevel(manifest.frames,f)};
  const info=manifest.scenes[frame.scene];
  const mouthFor=host=>{
    const weights=[1,2,3,2,1];
    const sum={wide:0,round:0,opening:0};
    for(let i=0;i<weights.length;i++){
      const at=Math.max(0,Math.min(manifest.frames.length-1,f+i-2));
      const next=manifest.frames[at];
      // No anticipation or delayed talking on the other host at a handoff.
      const m=info.scene.speaker===host && manifest.scenes[next.scene].scene.speaker===host
        ?mouthWeights({...next,level:smoothedLevel(manifest.frames,at)},manifest.scenes[next.scene],host):{wide:0,round:0,opening:0};
      sum.wide+=weights[i]*m.wide/9;
      sum.round+=weights[i]*m.round/9;
      sum.opening+=weights[i]*m.opening/9;
    }
    return sum;
  };
  return <AbsoluteFill style={{background:'#191c2c'}}>
    <div style={{position:'absolute',opacity:0,pointerEvents:'none'}}>
      {['reference','background','blink','wide','round','clean-mouth'].map(name=><Img key={name} src={staticFile(`art/${name}.png`)} width="1" height="1"/>)}
    </div>
    <svg width="1920" height="1080" viewBox={`0 0 ${SIZE.width} ${SIZE.height}`} preserveAspectRatio="xMidYMid slice">
      {image('reference')}
      {[0,1].map(host=><Host key={host} host={host} frame={frame} info={info} previous={manifest.scenes[frame.scene-1]} mouth={mouthFor(host)}/>)}
      <defs><clipPath id="foreground">
        <rect x="0" y="849" width="1672" height="92"/>
        <rect x="0" y="741" width="184" height="152"/><rect x="1490" y="741" width="182" height="160"/>
        <rect x="547" y="474" width="227" height="420"/><rect x="919" y="472" width="223" height="423"/>
        <rect x="306" y="699" width="301" height="150"/><rect x="1204" y="689" width="229" height="160"/>
      </clipPath></defs>
      {image('reference',{clipPath:'url(#foreground)'})}
    </svg>
  </AbsoluteFill>;
}

function Root(){
  const {manifest}=getInputProps();
  return <Composition id="PolishedHosts" component={Scene} width={1920} height={1080} fps={30}
    durationInFrames={manifest.durationInFrames} defaultProps={{manifest}}/>;
}
registerRoot(Root);
