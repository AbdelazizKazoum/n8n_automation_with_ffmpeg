(() => {
  const {test,manifest,images}=window.bodyData;
  const $=id=>document.getElementById(id);
  $('scene').style.display='none';
  const stage=$('body-stage');
  let defs='';
  const ids={};
  for(const [i,file]of Object.keys(images).entries()){
    ids[file]=`native-${i}`;
    const asset=manifest.files[file];
    defs+=`<image id="native-${i}" width="${asset.width}" height="${asset.height}" href="${images[file]}"/>`;
  }
  stage.innerHTML=`<defs>${defs}</defs><g id="native-room"></g><g id="native-people"></g>`;
  let place=test.default_scene,clothes={ines:'teacher',adam:'casual'},time=2.4;
  let timer=null,last=null,stress=false,anchors=false,forceMouth=null,forceBlink=null;
  const img=(file,x,y,extra='')=>`<use href="#${ids[file]}" x="${x}" y="${y}" ${extra}/>`;
  function eyes(character,p){
    let svg='';
    const profile=manifest.characters[character.id];
    for(const [i,item]of profile.eyes.entries()){
      const brow=p.brow*(i?.82:1);
      svg+=`<g transform="translate(${item.x} ${item.y}) scale(${item.scale} 1)"><path d="M-31 ${-25-brow}Q-10 ${-38-brow} 22 ${-29-brow}L26 ${-22-brow}Q-3 ${-29-brow} -31 ${-20-brow}Z" fill="${profile.brow}"/>`;
      if(p.eyeOpen<=.07)svg+='<path d="M-29 0Q-1 14 28 -1" stroke="#50372f" stroke-width="3.5" fill="none"/>';
      else svg+=`<g transform="scale(1 ${p.eyeOpen})"><path d="M-31 0C-18 -20 14 -22 28 -2C12 19 -13 20 -31 0" fill="#fff6e3"/><g transform="translate(${p.gaze*.65} 0)"><circle r="12.5" fill="${profile.iris}"/><circle r="7.2" fill="#2f2b28"/><circle cx="4" cy="-5" r="3.6" fill="#fffdf5"/></g><path d="M-31 0C-17 -21 14 -23 28 -2" stroke="${profile.brow}" stroke-width="4" fill="none"/><path d="M-22 12Q-6 19 9 14" fill="none" stroke="#bc805e" stroke-width="2"/></g>`;
      svg+='</g>';
    }
    return svg;
  }
  function samplePose(now,right,speaker,large=false){
    const start=Math.floor(now/4)*4;
    const current={start,teaching:false,scene:{speaker,fr:test.dialogue.turns[Number($('turn').value)].fr},turn:{start,end:start+4,beats:[start+.2,start+.6,start+1,start+1.4,start+2,start+2.6]}};
    const previous={start:start-4,teaching:false,scene:{speaker:1-speaker,fr:''},turn:{start:start-4,end:start,beats:[]}};
    const p=conversationPoseAt({now,level:.35},current,right,previous);
    p.armAngle=clamp((p.armAngle-1)*2.2,0,18);
    if(large){p.headAngle=3*Math.sin(now*1.5+right);p.armAngle=12+12*Math.sin(now*1.2+right);}
    if(forceBlink!==null)p.eyeOpen=forceBlink;
    return p;
  }
  function person(character,p){
    const {id,mirrored}=character,outfit=clothes[id],layers=manifest.characters[id].outfits[outfit];
    const origin=mirrored?test.right_origin:test.left_origin;
    const scaleX=test.scale*(mirrored?-1:1);
    const active=p.active,phase=time%4;
    const cue=['shut','wide','soft','round','narrow','teeth','open'][Math.floor(time*6)%7];
    const shape=active?(forceMouth??(phase<.15||phase>3.75?'rest':cue)):'rest';
    const head=`<g data-part="head" transform="translate(${p.headX*.45} ${p.headY*.45}) rotate(${-p.headAngle} 244 375)">${img(manifest.characters[id].head,0,0)}${eyes(character,p)}${img(`${id}/mouth-${shape}.svg`,237,307)}</g>`;
    const armAsset=active&&p.armAngle>7?layers.open:layers.arm;
    const markers=anchors?'<g fill="#ef9e4f" stroke="#fff5db" stroke-width="3"><circle cx="244" cy="375" r="9"/><circle cx="38" cy="680" r="9"/></g>':'';
    return `<g data-character="${id}" data-outfit="${outfit}" data-mouth="${shape}" data-head="${manifest.characters[id].head}" data-arm="${armAsset}" transform="translate(${origin.join(' ')}) scale(${scaleX} ${test.scale})"><g data-part="connected-body" transform="translate(0 ${p.bodyY}) rotate(${p.shoulderAngle} 244 520)">${img(layers.body,...manifest.placement.body)}${head}<g data-part="forearm" transform="rotate(${-p.armAngle} 38 680)">${img(armAsset,...manifest.placement.forearm)}</g>${markers}</g></g>`;
  }
  function render(){
    // Keep French punctuation with its word when the caption wraps.
    const tokens=[...$('french').querySelectorAll('.word')];
    for(let i=1;i<tokens.length;i++)if(/^[!?;:,]$/u.test(tokens[i].textContent)&&!tokens[i].parentElement.classList.contains('punctuation-group')){
      const group=document.createElement('span');group.className='punctuation-group';group.style.whiteSpace='nowrap';group.style.display='inline-block';
      const previous=tokens[i-1],punctuation=tokens[i],space=punctuation.previousSibling;
      previous.before(group);group.append(previous);if(space?.nodeType===Node.TEXT_NODE)group.append(space);group.append(punctuation);
    }
    const turnIndex=Number($('turn').value),speaker=test.dialogue.turns[turnIndex].speaker==='customer'?0:1;
    $('native-room').innerHTML=img(test.scenes[place].background,0,0);
    const poses=test.characters.map((character,right)=>samplePose(time,right,speaker,stress));
    $('native-people').innerHTML=test.characters.map((character,i)=>person(character,poses[i])).join('');
    $('topic').textContent=test.scenes[place].title;
    $('speaker').textContent=test.scenes[place].labels[speaker];
    $('pose-time').value=String(time);
    $('body-status').textContent=`${test.characters[speaker].label} speaking · shared neck / shoulder / elbow geometry · ${time.toFixed(2)}s`;
    return poses;
  }
  function stop(){if(timer!==null)cancelAnimationFrame(timer);timer=null;last=null;$('move').textContent='Play body test';}
  function scene(name,select=true){
    if(!test.scenes[name])throw new Error('Unknown scene');
    place=name;$('place').value=name;
    test.characters.forEach((character,i)=>{clothes[character.id]=test.scenes[name].outfits[i];$(`dress-${character.id}`).value=clothes[character.id];});
    if(select){const turn=test.scenes[name].turns[0],page=window.captionPreview.pages[turn].length-1;window.captionPreview.selectTurn(turn,page);}
    return render();
  }
  function setTime(now,{auto=false,large=stress,mouth=null,blink=null}={}){
    if(!Number.isFinite(now)||now<0)throw new Error('Invalid pose time');
    if(mouth&&!['rest','shut','teeth','round','hush','wide','soft','narrow','open','smile'].includes(mouth))throw new Error('Invalid mouth shape');
    time=now;stress=large;forceMouth=mouth;forceBlink=blink;
    if(auto){
      const index=test.scenes[place].turns[Math.floor(time/4)%2],pages=window.captionPreview.pages[index];
      const page=Math.min(pages.length-1,Math.floor((time%4)/4*pages.length));
      window.captionPreview.selectTurn(index,page);
      const words=[...$('french').querySelectorAll('.word')];
      const indices=words.map((word,i)=>/[\p{L}\p{N}]/u.test(word.textContent)?i:-1).filter(i=>i>=0);
      const age=(time%4)%(4/pages.length);
      const at=Math.min(indices.length-1,Math.floor(age/(4/pages.length)*indices.length));
      window.captionPreview.highlight(time%4>3.8?-1:indices[at]);
    }
    return render();
  }
  function tick(now){if(last!==null)time=(time+(now-last)/1000)%8;last=now;setTime(time,{auto:true});timer=requestAnimationFrame(tick);}
  for(const [id,data]of Object.entries(test.scenes))$('place').add(new Option(data.title,id));
  for(const character of test.characters){
    for(const [id,label]of Object.entries({casual:'Casual',teacher:'Teacher / blazer',police:'Police / uniform'}))$(`dress-${character.id}`).add(new Option(label,id));
    $(`dress-${character.id}`).onchange=()=>{clothes[character.id]=$(`dress-${character.id}`).value;render();};
  }
  $('place').onchange=()=>{stop();time=2.4;scene($('place').value);};
  $('move').onclick=()=>{if(timer!==null){stop();return;}last=null;$('move').textContent='Pause body test';timer=requestAnimationFrame(tick);};
  $('pose-time').oninput=()=>{stop();setTime(Number($('pose-time').value),{auto:true});};
  $('stress').onchange=()=>{stress=$('stress').checked;render();};
  $('anchors').onchange=()=>{anchors=$('anchors').checked;render();};
  const guideOverlay=document.createElementNS('http://www.w3.org/2000/svg','svg');
  guideOverlay.setAttribute('viewBox','0 0 1080 1920');
  Object.assign(guideOverlay.style,{position:'absolute',inset:'0',width:'1080px',height:'1920px',pointerEvents:'none',display:'none'});
  guideOverlay.innerHTML=`<g stroke="#db7958" stroke-width="2" stroke-dasharray="9 8" opacity=".8"><path d="M${test.guides.left} 160V1672M${test.guides.right} 160V1672M0 ${test.guides.sceneBottom}H1080"/></g>`;
  $('frame').append(guideOverlay);
  $('guides').onchange=()=>{guideOverlay.style.display=$('guides').checked?'block':'none';};
  $('turn').addEventListener('change',()=>{stop();const index=Number($('turn').value);const match=Object.keys(test.scenes).find(name=>test.scenes[name].turns.includes(index));if(match!==place)scene(match,false);else render();});
  $('chunk').addEventListener('change',render);
  $('reset').addEventListener('click',()=>{stop();time=2.4;forceMouth=null;forceBlink=null;stress=false;$('stress').checked=false;scene(test.default_scene);});
  window.connectedBody={scene,setTime,render,stop,samplePose,manifest,
    setOutfit(id,outfit){if(!manifest.characters[id]?.outfits[outfit])throw new Error('Invalid outfit');clothes[id]=outfit;$(`dress-${id}`).value=outfit;return render();},
    state(){return {place,clothes:{...clothes},time,stress};}};
  scene(test.default_scene);
  setTime(time,{auto:true});
  window.bodyReady=Promise.all([...stage.querySelectorAll('image')].map(node=>new Promise((resolve,reject)=>{const image=new Image();image.onload=resolve;image.onerror=()=>reject(new Error('SVG asset failed to decode'));image.src=node.getAttribute('href');}))).then(()=>({characters:2,outfits:3,scenes:3}));
})();
