/* Atlas viewports crop at render time. Original PNG assets are never rewritten. */
window.rigReady = (async () => {
  const {library, images} = window.rigData;
  const $ = id => document.getElementById(id);
  const svg = $('rig-stage');
  const registrations = {};
  for (const [id, atlas] of Object.entries(library.atlases)) {
    const metadata = images[atlas.file];
    const image = new Image(); image.src = metadata.src; await image.decode();
    const canvas = document.createElement('canvas');
    canvas.width = image.naturalWidth; canvas.height = image.naturalHeight;
    const context = canvas.getContext('2d',{willReadFrequently:true});
    context.drawImage(image,0,0);
    const pixels = context.getImageData(0,0,canvas.width,canvas.height).data;
    let transparent = 0;
    for (let i=3;i<pixels.length;i+=4) if(pixels[i]<8) transparent++;
    if (transparent/(canvas.width*canvas.height)<0.1) throw new Error(`Atlas ${id} has no usable transparency.`);
    const cells = [];
    for(let row=0;row<atlas.rows;row++) for(let col=0;col<atlas.columns;col++) {
      const region=atlas.regions?.[cells.length];
      const x0=region?.[0]??Math.round(col*canvas.width/atlas.columns), x1=region?region[0]+region[2]:Math.round((col+1)*canvas.width/atlas.columns);
      const y0=region?.[1]??Math.round(row*canvas.height/atlas.rows), y1=region?region[1]+region[3]:Math.round((row+1)*canvas.height/atlas.rows);
      let left=x1,right=x0,top=y1,bottom=y0;
      for(let y=y0;y<y1;y++) for(let x=x0;x<x1;x++) {
        if(pixels[(y*canvas.width+x)*4+3] < 96) continue;
        left=Math.min(left,x);right=Math.max(right,x);top=Math.min(top,y);bottom=Math.max(bottom,y);
      }
      if(right<=left || bottom<=top)throw new Error(`Empty atlas cell: ${id}/${cells.length}`);
      const pad=2;
      left=Math.max(x0,left-pad);right=Math.min(x1,right+pad+1);
      top=Math.max(y0,top-pad);bottom=Math.min(y1,bottom+pad+1);
      cells.push([left,top,right-left,bottom-top]);
    }
    const eyeSlices=id.endsWith('-face')?cells.slice(0,4).map(([cx,cy,cw,ch])=>[0,1].map(side=>{
      const x0=cx+Math.floor(cw/2)*side, x1=side?cx+cw:cx+Math.floor(cw/2);
      let left=x1,right=x0,top=cy+ch,bottom=cy;
      for(let y=cy;y<cy+ch;y++)for(let x=x0;x<x1;x++)if(pixels[(y*canvas.width+x)*4+3]>=96){left=Math.min(left,x);right=Math.max(right,x);top=Math.min(top,y);bottom=Math.max(bottom,y);}
      return [left,top,right-left+1,bottom-top+1];
    })):null;
    registrations[id]={width:canvas.width,height:canvas.height,transparentFraction:transparent/(canvas.width*canvas.height),cells,eyeSlices};
  }
  const urls = {};
  let defs = '';
  for(const [id, atlas] of Object.entries(library.atlases)) {
    if(!/^[a-z0-9-]+$/.test(id))throw new Error('Invalid atlas ID');
    const image=images[atlas.file];
    defs+=`<image id="atlas-${id}" width="${image.width}" height="${image.height}" href="${image.src}"/>`;
  }
  for(const [id, environment] of Object.entries(library.environments)) {
    const image=images[environment.background];
    urls[id]=`background-${id}`;
    defs+=`<image id="${urls[id]}" width="1080" height="1920" preserveAspectRatio="none" href="${image.src}"/>`;
  }
  svg.innerHTML=`<defs>${defs}</defs><g id="stage-background"></g><g id="stage-actors"></g><g id="stage-foreground"></g>`;
  $('scene').style.display='none';
  function sprite(ref, box, fit='none', sourceCrop=null) {
    const [id,cell]=ref, crop=sourceCrop??registrations[id]?.cells[cell];
    if(!crop)throw new Error(`Unknown sprite ${id}/${cell}`);
    const [x,y,w,h]=box;
    return `<svg x="${x}" y="${y}" width="${w}" height="${h}" viewBox="${crop.join(' ')}" preserveAspectRatio="${fit}" overflow="hidden"><use href="#atlas-${id}"/></svg>`;
  }
  let environment='bakery', time=2.2, animation=null, previousFrame=null;
  let outfits={...library.environments.bakery.outfits};
  let forcedBlink=null, gesture='palm', forcedViseme=null, showJoints=false;
  let overrideSpeaker=null;
  const characterIds=Object.keys(library.characters);
  function currentSpeaker() {
    const turn=window.previewData.script.turns[Number($('turn').value)];
    return overrideSpeaker ?? library.preview_cast[turn.speaker];
  }
  function arm(outfit, side, upperAngle, lowerAngle, open, sign, layer='both') {
    const near=side==='near', shoulderX=(near?-122:122)*sign;
    const upper=outfit[`${side}_upper`];
    const forearm=outfit[`${side}_${open?'open':'rest'}`];
    const group=`translate(${shoulderX} 360) rotate(${upperAngle*sign})`;
    const joints=showJoints?'<circle r="7" fill="#ec6851"/><circle cy="174" r="7" fill="#ec6851"/>':'';
    return `<g transform="${group}">${layer!=='lower'?sprite(upper,[-54,-15,108,210]):''}${layer!=='upper'?`<g transform="translate(0 174) rotate(${lowerAngle*sign})">${sprite(forearm,[-49,-22,98,244])}${showJoints?'<circle r="7" fill="#ec6851"/>':''}</g>`:''}${joints}</g>`;
  }
  function actor(id, pose) {
    const character=library.characters[id], outfit=character.outfits[outfits[id]];
    const sign=character.facing==='right'?1:-1;
    const [x,y]=character.position, [hx,hy,hw,hh]=character.head_box;
    const [px,py]=character.head_pivot;
    const eyes=character.face.eyes, mouth=character.face.mouth;
    const faceAtlas=character.face_atlas;
    // Opaque backing covers transparent eye sockets in the generated head plate.
    const skin=id==='alex'?'#edaa70':'#f1b282';
    const eyeCell=library.face_cells[pose.eyes];
    const backing=eyes.map(([ex,ey,ew,eh])=>`<rect x="${ex-6}" y="${ey-6}" width="${ew+12}" height="${eh+12}" rx="15" fill="${skin}"/>`).join('');
    const eyeArt=eyes.map((box,i)=>sprite([faceAtlas,eyeCell],box,'none',registrations[faceAtlas].eyeSlices[eyeCell][i])).join('');
    const head=`<g transform="rotate(${pose.head} ${px} ${py})"><g transform="translate(${hx} ${hy})">${backing}${sprite(character.head,[0,0,hw,hh])}${eyeArt}${sprite([faceAtlas,library.face_cells[pose.mouth]],mouth,'xMidYMid meet')}</g>${showJoints?`<circle cx="${px}" cy="${py}" r="7" fill="#ec6851"/>`:''}</g>`;
    return `<g data-character="${id}" data-head="${character.head.join('/')}" data-outfit="${outfits[id]}" data-mouth="${pose.mouth}" transform="translate(${x} ${y+pose.bob}) rotate(${pose.shoulder} 0 500)">${arm(outfit,'far',pose.farUpper,pose.farLower,false,sign)}${arm(outfit,'near',pose.nearUpper,pose.nearLower,pose.openHand,sign,'upper')}${sprite(outfit.torso,[-166,278,332,458])}${head}${arm(outfit,'near',pose.nearUpper,pose.nearLower,pose.openHand,sign,'lower')}</g>`;
  }
  function render() {
    const speaker=currentSpeaker();
    const scene=library.environments[environment];
    $('stage-background').innerHTML=`<use href="#${urls[environment]}"/>`;
    const poses={};
    $('stage-actors').innerHTML=characterIds.map(id=>{
      const character=library.characters[id];
      poses[id]=poseAt(time,{speaking:id===speaker,seed:character.seed,gesture,viseme:forcedViseme,blink:forcedBlink});
      return actor(id,poses[id]);
    }).join('');
    const crop=registrations[scene.foreground[0]].cells[scene.foreground[1]];
    $('stage-foreground').innerHTML=sprite(scene.foreground,[0,scene.foreground_y,1080,1080*crop[3]/crop[2]]);
    $('topic').textContent=scene.label;
    const role=window.previewData.script.turns[Number($('turn').value)].speaker;
    $('speaker').textContent=scene.role_labels[role];
    $('rig-status').textContent=`${library.characters[speaker].label} speaking · ${time.toFixed(2)}s · illustrative cues`;
    $('time').value=String(time);
    return poses;
  }
  function stop() {if(animation!==null)cancelAnimationFrame(animation);animation=null;previousFrame=null;$('motion').textContent='Play character movement';}
  function tick(now) {
    if(previousFrame!==null)time=(time+(now-previousFrame)/1000)%14;
    previousFrame=now;render();animation=requestAnimationFrame(tick);
  }
  function setScene(id, resetClothing=true) {
    if(!library.environments[id])throw new Error('Unknown environment');
    environment=id;$('environment').value=id;
    if(resetClothing)outfits={...library.environments[id].outfits};
    for(const characterId of characterIds)$(`outfit-${characterId}`).value=outfits[characterId];
    return render();
  }
  for(const [id,scene]of Object.entries(library.environments))$('environment').add(new Option(scene.label,id));
  for(const [id,character]of Object.entries(library.characters)) {
    for(const [outfitId,outfit]of Object.entries(character.outfits))$(`outfit-${id}`).add(new Option(outfit.label,outfitId));
    $(`outfit-${id}`).onchange=()=>{outfits[id]=$(`outfit-${id}`).value;render();};
  }
  for(const mouth of ['rest','MBP','E','A','AA','O','U','FV'])$('viseme').add(new Option(mouth,mouth));
  $('environment').onchange=()=>setScene($('environment').value);
  $('gesture').onchange=()=>{gesture=$('gesture').value;render();};
  $('viseme').onchange=()=>{forcedViseme=$('viseme').value==='auto'?null:$('viseme').value;render();};
  $('motion').onclick=()=>{if(animation!==null){stop();return;}previousFrame=null;$('motion').textContent='Pause character movement';animation=requestAnimationFrame(tick);};
  $('time').oninput=()=>{stop();time=Number($('time').value);render();};
  $('blink').onclick=()=>{forcedBlink=forcedBlink===1?0:1;render();};
  $('joints').onchange=()=>{showJoints=$('joints').checked;render();};
  $('turn').addEventListener('change',render);
  $('chunk').addEventListener('change',render);
  $('reset').addEventListener('click',()=>{stop();time=2.2;overrideSpeaker=null;forcedViseme=null;forcedBlink=null;$('viseme').value='auto';render();});
  window.rigPreview={
    registrations,
    setScene,
    setOutfit(id,outfit){if(!library.characters[id]?.outfits[outfit])throw new Error('Unknown character outfit');outfits[id]=outfit;$(`outfit-${id}`).value=outfit;return render();},
    setTime(value, options={}){if(!Number.isFinite(value)||value<0)throw new Error('Invalid pose time');if(options.speaker&&!library.characters[options.speaker])throw new Error('Unknown speaker');if(options.viseme&&!['rest','MBP','E','A','AA','O','U','FV'].includes(options.viseme))throw new Error('Unknown viseme');stop();time=value;forcedViseme=options.viseme??null;forcedBlink=options.blink??null;overrideSpeaker=options.speaker??null;return render();},
    snapshot(){return {environment,time,outfits:{...outfits},speaker:currentSpeaker(),poses:render()};},
    sprite,
    poseAt
  };
  setScene('bakery');
  return {atlases:Object.keys(registrations).length,characters:characterIds.length,environments:Object.keys(library.environments).length};
})().catch(error=>{document.getElementById('rig-status').textContent=error.message;throw error;});
