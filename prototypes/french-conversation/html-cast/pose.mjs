import {conversationPoseAt,clamp} from '../../host-motion/motion.mjs';

export const BONES={near:[78,304],far:[261,303],upperLength:122,forearmLength:102};
export function armPose(shoulder,upper,lower){
  const angle=upper*Math.PI/180,total=(upper+lower)*Math.PI/180;
  const elbow=[shoulder[0]-Math.sin(angle)*BONES.upperLength,shoulder[1]+Math.cos(angle)*BONES.upperLength];
  const wrist=[elbow[0]-Math.sin(total)*BONES.forearmLength,elbow[1]+Math.cos(total)*BONES.forearmLength];
  return {shoulder,elbow,wrist,upper,lower,total:upper+lower};
}
export function cssPose(now,right,speaker,{stress=false,mouth=null,eyeOpen=null,context=null,level=.35,round=null}={}){
  if(!Number.isFinite(now)||now<0)throw new Error('Invalid frame time');
  const start=Math.floor(now/4)*4;
  const info=context?.info??{start,teaching:false,scene:{speaker,fr:'Une question ?'},turn:{start,end:start+4,beats:[start+.2,start+.7,start+1.2,start+1.8,start+2.5,start+3]}};
  const prior=context?context.previous:{start:start-4,teaching:false,scene:{speaker:1-speaker,fr:''},turn:{start:start-4,end:start,beats:[]}};
  const p=conversationPoseAt({now,level},info,right,prior);
  const strength=p.active?clamp((p.armAngle-1.8)/8):0;
  const upper=stress?5+7*Math.sin(now*1.1+right):6-strength*2;
  const total=stress?-55-40*(.5+.5*Math.sin(now*1.3+right)):-57-strength*35;
  const opening=p.active?(mouth??(.16+.75*Math.sin(now*10.5)**2)):0;
  return {...p,eyeOpen:eyeOpen??p.eyeOpen,opening,round:p.active&&(round??(Math.floor(now*3)%4===2)),
    near:armPose(BONES.near,upper,total-upper),far:armPose(BONES.far,-4,6),gesture:p.active&&strength>.72?'explain':'rest'};
}
