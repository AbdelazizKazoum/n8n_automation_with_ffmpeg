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

export function paintSleeve(node,side,arm,gesture){
  const geometry=sleeveGeometry(arm);
  const {shoulder:s,elbow:e}=arm,u=unit(s,e),n=[u[1],-u[0]],end=add(s,u,Math.hypot(e[0]-s[0],e[1]-s[1])*.48);
  const a=add(s,n,27),b=add(s,n,-27),c=add(end,n,25),d=add(end,n,-25);
  const shortPath=`M${point(a)} Q${point(add(a,u,28))} ${point(c)} Q${point(add(end,u,4))} ${point(d)} Q${point(add(b,u,28))} ${point(b)} Q${point(add(s,u,-42))} ${point(a)} Z`;
  for(const svg of node.querySelectorAll(`.complete-arm.${side}`)){
    svg.querySelector('.sleeve-shape').setAttribute('d',geometry.path);
    svg.querySelector('.short-sleeve-shape')?.setAttribute('d',shortPath);
    svg.querySelector('.elbow-fold').setAttribute('d',geometry.seam);
    svg.querySelector('.wrist-assembly').setAttribute('transform',geometry.cuffTransform);
    svg.dataset.gesture=side==='near'?gesture:'rest';
    const clip=svg.querySelector('.forearm-clip');
    if(clip){clip.querySelector('path').setAttribute('d',geometry.frontClip);const circle=clip.querySelector('circle');circle.setAttribute('cx',geometry.elbow[0]);circle.setAttribute('cy',geometry.elbow[1]);}
  }
  return geometry;
}
