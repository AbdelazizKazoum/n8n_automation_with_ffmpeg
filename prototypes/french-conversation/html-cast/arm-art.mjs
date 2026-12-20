// One tapered sleeve outline from shoulder to cuff; no overlapping elbow caps.
const add=(a,b,k=1)=>[a[0]+b[0]*k,a[1]+b[1]*k];
const unit=(a,b)=>{const length=Math.hypot(b[0]-a[0],b[1]-a[1]);return [(b[0]-a[0])/length,(b[1]-a[1])/length];};
const point=p=>p.map(value=>Number(value.toFixed(3))).join(' ');

export function sleeveGeometry(arm){
  const {shoulder:s,elbow:e,wrist:w,total}=arm,u=unit(s,e),v=unit(e,w);
  const n=[u[1],-u[0]],m=[v[1],-v[0]],denom=1+u[0]*v[0]+u[1]*v[1];
  if(denom<.15)throw new Error('Elbow angle outside the sleeve range');
  const bisector=[(n[0]+m[0])/denom,(n[1]+m[1])/denom];
  const a=add(s,n,27),b=add(s,n,-27),inner=add(e,bisector,21),outer=add(e,bisector,-21);
  const i0=add(inner,u,-9),i1=add(inner,v,9),o0=add(outer,v,16),o1=add(outer,u,-16);
  const tipA=add(w,m,17),tipB=add(w,m,-17);
  const path=`M${point(a)} C${point(add(a,u,38))} ${point(add(i0,u,-28))} ${point(i0)} Q${point(inner)} ${point(i1)} L${point(tipA)} Q${point(add(w,v,5))} ${point(tipB)} L${point(o0)} Q${point(outer)} ${point(o1)} C${point(add(o1,u,-28))} ${point(add(b,u,38))} ${point(b)} Q${point(add(s,u,-42))} ${point(a)} Z`;
  const cuffTransform=`translate(${point(w)}) rotate(${Number((total+90).toFixed(3))})`;
  // Forearm paint sits above the torso; its shoulder remains behind the torso.
  const f0=add(e,m,38),f1=add(w,m,38),f2=add(w,m,-38),f3=add(e,m,-38);
  return {path,cuffTransform,frontClip:`M${point(f0)} L${point(f1)} L${point(f2)} L${point(f3)} Z`,elbow:e,
    seam:`M${point(add(e,n,-15))} Q${point(add(e,u,7))} ${point(add(e,v,17))}`};
}

// Bare arms need softer elbows and a wrist sized to the hand, rather than a cuff.
export function bareArmGeometry(arm){
  const {shoulder:s,elbow:e,wrist:w,total}=arm,u=unit(s,e),v=unit(e,w),n=[u[1],-u[0]],m=[v[1],-v[0]];
  const length=Math.hypot(n[0]+m[0],n[1]+m[1]),j=[(n[0]+m[0])/length,(n[1]+m[1])/length];
  const denom=1+u[0]*v[0]+u[1]*v[1];
  if(denom<.15)throw new Error('Elbow angle outside the bare-arm range');
  const bisector=[(n[0]+m[0])/denom,(n[1]+m[1])/denom];
  const inward=u[0]*v[1]-u[1]*v[0]<0;
  const a=add(s,n,21),b=add(s,n,-21);
  const upperA=add(add(e,u,inward?-24:-18),n,14),lowerA=add(add(e,v,inward?24:20),m,14);
  const upperB=add(add(e,u,inward?-18:-24),n,-14),lowerB=add(add(e,v,inward?20:24),m,-14);
  const jointA=add(e,inward?bisector:j,inward?14:21),jointB=add(e,inward?j:bisector,inward?-21:-14);
  const tipA=add(add(w,v,1),m,8.5),tipB=add(add(w,v,1),m,-8.5);
  const path=`M${point(a)} C${point(add(add(s,u,35),n,21))} ${point(add(add(e,u,-44),n,18))} ${point(upperA)} Q${point(jointA)} ${point(lowerA)} C${point(add(add(e,v,42),m,18))} ${point(add(add(w,v,-35),m,12))} ${point(tipA)} Q${point(add(w,v,2.2))} ${point(tipB)} C${point(add(add(w,v,-35),m,-12))} ${point(add(add(e,v,42),m,-18))} ${point(lowerB)} Q${point(jointB)} ${point(upperB)} C${point(add(add(e,u,-44),n,-18))} ${point(add(add(s,u,35),n,-21))} ${point(b)} Q${point(add(s,u,-24))} ${point(a)} Z`;
  const front=add(e,v,-6),end=add(w,v,10),f0=add(front,m,28),f1=add(end,m,28),f2=add(end,m,-28),f3=add(front,m,-28);
  return {path,elbow:e,clipCenter:add(e,u,-4),elbowRadius:22,
    cuffTransform:`translate(${point(w)}) rotate(${Number((total+90).toFixed(3))})`,
    frontClip:`M${point(f0)} L${point(f1)} L${point(f2)} L${point(f3)} Z`,
    seam:`M${point(add(add(e,u,-5),n,7))} Q${point(add(e,j,6))} ${point(add(add(e,v,7),m,7))}`,
    skinStart:add(w,m,18),skinEnd:add(w,m,-18)};
}

export function shortSleeveGeometry(arm){
  const {shoulder:s,elbow:e}=arm,u=unit(s,e),n=[u[1],-u[0]],length=Math.hypot(e[0]-s[0],e[1]-s[1]);
  const end=add(s,u,length*.48),a=add(s,n,27),b=add(s,n,-27),c=add(end,n,23),d=add(end,n,-23);
  const stripe=add(s,u,length*.28);
  return {path:`M${point(a)} Q${point(add(a,u,25))} ${point(c)} L${point(d)} Q${point(add(b,u,25))} ${point(b)} Q${point(add(s,u,-38))} ${point(a)} Z`,
    hem:`M${point(c)} L${point(d)}`,
    stripe:`M${point(add(stripe,n,27))} L${point(add(stripe,n,-27))}`};
}

export function paintSleeve(node,side,arm,gesture){
  const short=node.dataset.sleeves==='short',geometry=short?bareArmGeometry(arm):sleeveGeometry(arm),sleeve=shortSleeveGeometry(arm);
  for(const svg of node.querySelectorAll(`.complete-arm.${side}`)){
    svg.querySelector('.sleeve-shape').setAttribute('d',geometry.path);
    svg.querySelector('.short-sleeve-shape')?.setAttribute('d',sleeve.path);
    svg.querySelector('.short-cloth-clip path')?.setAttribute('d',sleeve.path);
    svg.querySelector('.short-sleeve-hem')?.setAttribute('d',sleeve.hem);
    svg.querySelector('.short-sleeve-stripe')?.setAttribute('d',sleeve.stripe);
    const handSkin=svg.querySelector('.hand-skin');
    if(handSkin){
      handSkin.setAttribute('gradientUnits',short?'userSpaceOnUse':'objectBoundingBox');
      for(const [name,value] of Object.entries(short?{x1:249,y1:181-18/.28,x2:249,y2:181+18/.28}:{x1:0,y1:0,x2:1,y2:0}))handSkin.setAttribute(name,value);
    }
    const skin=svg.querySelector('.bare-skin');
    if(short&&skin)for(const [name,value] of Object.entries({x1:geometry.skinStart[0],y1:geometry.skinStart[1],x2:geometry.skinEnd[0],y2:geometry.skinEnd[1]}))skin.setAttribute(name,value);
    svg.querySelector('.elbow-fold').setAttribute('d',geometry.seam);
    svg.querySelector('.wrist-assembly').setAttribute('transform',geometry.cuffTransform);
    svg.dataset.gesture=side==='near'?gesture:'rest';
    const clip=svg.querySelector('.forearm-clip');
    if(clip){clip.querySelector('path').setAttribute('d',geometry.frontClip);const circle=clip.querySelector('circle'),center=geometry.clipCenter||geometry.elbow;circle.setAttribute('cx',center[0]);circle.setAttribute('cy',center[1]);circle.setAttribute('r',geometry.elbowRadius??34);}
  }
  return geometry;
}
