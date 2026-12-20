(() => {
  const {cast,fixture,guides,scale,top,cropInset,defaultScene='teacher'}=window.cssCastData;
  const $=id=>document.getElementById(id),ids=Object.keys(cast);
  let place=defaultScene,clothes={},time=2.4,stress=false,timer=null,last=null;
  function shade(hex,k){const v=hex.slice(1).match(/../g).map(value=>parseInt(value,16));return '#'+v.map(value=>Math.round(k<=1?value*k:value+(255-value)*(k-1)).toString(16).padStart(2,'0')).join('');}
  function outfit(id,kind){
    if(!cast[id]?.colors[kind])throw new Error('Unknown clothing');clothes[id]=kind;
    const node=document.querySelector(`[data-character="${id}"]`),color=cast[id].colors[kind];node.dataset.outfit=kind;node.dataset.sleeves=['tshirt','striped','polo'].includes(kind)?'short':'long';
    for(const [name,value]of Object.entries({'--cloth':color,'--cloth-mid':shade(color,.94),'--cloth-dark':shade(color,.64),'--cloth-light':shade(color,1.28)}))node.style.setProperty(name,value);
    $('css-'+id).value=kind;
  }
  function eyes(id,p){
    let drawing='';
    for(const [i,eye]of [{x:233,y:230,s:1},{x:349,y:230,s:.78}].entries()){
      const lift=p.brow*(i?.82:1);
      drawing+=`<g transform="translate(${eye.x} ${eye.y}) scale(${eye.s} 1)"><path d="M-42 ${-27-lift}Q-22 ${-49-lift} 30 ${-35-lift}Q40 ${-28-lift} 30 ${-25-lift}Q-16 ${-35-lift} -42 ${-27-lift}" fill="#37202b"/>`;
      if(p.eyeOpen<.07)drawing+='<path d="M-29 0Q-1 14 28 -1" stroke="#50372f" stroke-width="3.5" fill="none"/>';
      else drawing+=`<g transform="scale(1 ${p.eyeOpen})"><path d="M-33 0Q-8 -31 31 2Q4 28 -33 0" fill="#fff6df"/><g transform="translate(${p.gaze} 0)"><circle r="14" fill="#27222e"/><circle r="12" fill="${cast[id].iris}"/><circle r="8" fill="#171827"/><circle cx="5" cy="-6" r="4" fill="#fffdf5"/><circle cx="-5" cy="5" r="1.8" fill="#fac47e"/></g><path d="M-40 -8Q-30 -5 -26 -9Q0 -27 32 2Q-2 -18 -29 4Z" fill="#2a1d27"/><path d="M-24 12Q-9 21 8 16" fill="none" stroke="#ae604f" stroke-width="2"/></g>`;
      drawing+='</g>';
    }
    if(cast[id].glasses)drawing+='<g stroke="#192436" stroke-width="6" fill="none"><ellipse cx="233" cy="231" rx="52" ry="44"/><ellipse cx="351" cy="231" rx="43" ry="43"/><path d="M285 222Q295 213 308 222M181 217L139 208"/></g><path d="M194 214Q208 189 237 193M319 213Q324 198 351 193" stroke="#fff7d0" stroke-width="4" fill="none" opacity=".56"/>';
    return drawing;
  }
  function mouth(id,p){
    const w=(p.round?25:44)*(cast[id].child ? .8 : 1),h=p.opening*20,lip=cast[id].lip,lower=cast[id].lowerLip||(id==='lucas'?'#b45445':'#ec5a56');
    let svg=`<g transform="translate(57 24) rotate(3) scale(${w/44} 1)"><path d="M-47 -6Q-18 -12 -4 -9Q5 -13 42 -6Q3 ${22+h} -47 -6" fill="${lip}"/><path d="M-43 -5Q-5 ${7+h} 41 -6Q-4 ${35+h} -43 -5" fill="${lower}"/>`;
    if(p.opening>.04)svg+=`<path d="M-40 -5Q-6 -3 38 -5Q2 ${12+h*1.6} -40 -5" fill="#54202b"/><path d="M-34 -5Q-5 -2 34 -5Q3 10 -34 -5" fill="#fff5da"/>`;
    else svg+='<path d="M-47 -6Q-8 9 42 -6" fill="none" stroke="#782b38" stroke-width="3"/>';
    return svg+'</g>';
  }
  function protectPunctuation(){const words=[...$('french').querySelectorAll('.word')];for(let i=1;i<words.length;i++)if(/^[!?;:,]$/u.test(words[i].textContent)&&!words[i].parentElement.classList.contains('punctuation-group')){const wrap=document.createElement('span');wrap.className='punctuation-group';Object.assign(wrap.style,{whiteSpace:'nowrap',display:'inline-block'});const prev=words[i-1],punct=words[i],space=punct.previousSibling;prev.before(wrap);wrap.append(prev);if(space?.nodeType===Node.TEXT_NODE)wrap.append(space);wrap.append(punct);}}
  function render(options={}){
    const index=Number($('turn').value),identity=fixture.dialogue.turns[index].speaker,direct=ids.indexOf(identity),speaker=direct>=0?direct:(identity==='customer'?0:1);
    const poses=ids.map((id,right)=>{
      const p=cssPose(time,right,speaker,{stress,...options}),node=document.querySelector(`[data-character="${id}"]`);
      node.dataset.speaking=String(p.active);node.dataset.opening=String(p.opening);
      const zoom=scale*(cast[id].scaleFactor||1),inset=340*(scale-zoom)/2;
      Object.assign(node.style,{left:((right?guides.right-(340-cropInset)*scale:guides.left-cropInset*scale)+inset)+'px',top:(top+530*(scale-zoom))+'px',transform:`scale(${zoom})`});
      node.querySelector('.puppet').style.transform=`translateY(${p.bodyY}px) rotate(${p.shoulderAngle}deg)`;
      node.querySelector('.head').style.transform=`translate(${p.headX*.35}px,${p.headY*.35}px) rotate(${-p.headAngle}deg)`;
      node.querySelector('.eyes-svg').innerHTML=eyes(id,p);node.querySelector('.mouth-svg').innerHTML=mouth(id,p);
      paintSleeve(node,'near',p.near,p.gesture);paintSleeve(node,'far',p.far,'rest');return p;
    });
    document.querySelector('.css-room').dataset.place=place;
    $('speaker').textContent=fixture.scenes[place].labels[speaker];
    $('css-time').value=String(time);$('css-status').textContent=`${cast[ids[speaker]].label} speaking · HTML/CSS parts · ${time.toFixed(2)}s`;
    protectPunctuation();return poses;
  }
  function scene(id,select=true){if(!fixture.scenes[id])throw new Error('Unknown setting');place=id;$('css-place').value=id;$('topic').textContent=fixture.scenes[id].title;ids.forEach((name,i)=>outfit(name,fixture.scenes[id].outfits[i]));if(select){const index=fixture.scenes[id].turns[0];window.captionPreview.selectTurn(index,window.captionPreview.pages[index].length-1);}return render();}
  function setTime(now,{auto=false,...options}={}){
    if(!Number.isFinite(now)||now<0)throw new Error('Invalid time');time=now;
    if(auto){
      const turns=fixture.scenes[place].turns,elapsed=time%4,index=turns[Math.floor(time/4)%turns.length];
      const pages=window.captionPreview.pages[index],pageDuration=4/pages.length,page=Math.floor(elapsed/pageDuration);
      window.captionPreview.selectTurn(index,page,-1,{elapsed,duration:4});
      const words=[...$('french').querySelectorAll('.word')],indices=words.map((word,i)=>/[\p{L}\p{N}]/u.test(word.textContent)?i:-1).filter(i=>i>=0);
      const at=Math.min(indices.length-1,Math.floor((elapsed%pageDuration)/pageDuration*indices.length));
      window.captionPreview.highlight(elapsed>3.8?-1:indices[at]);
    }
    return render(options);
  }
  function stop(){if(timer!==null)cancelAnimationFrame(timer);timer=null;last=null;$('css-motion').textContent='Play character animation';}
  function tick(now){if(last!==null)time=(time+(now-last)/1000)%(fixture.scenes[place].turns.length*4);last=now;setTime(time,{auto:true});timer=requestAnimationFrame(tick);}
  function play(){if(timer!==null)return;last=null;$('css-motion').textContent='Pause animation';timer=requestAnimationFrame(tick);}
  for(const [id,data]of Object.entries(fixture.scenes))$('css-place').add(new Option(data.title,id));
  ids.forEach(id=>{for(const kind of Object.keys(cast[id].colors))$('css-'+id).add(new Option(kind,kind));$('css-'+id).onchange=()=>{outfit(id,$('css-'+id).value);render();};});
  $('css-place').onchange=()=>{stop();time=2.4;scene($('css-place').value);};
  $('css-motion').onclick=()=>timer!==null?stop():play();
  $('css-time').max=fixture.scenes[defaultScene].turns.length*4;
  $('css-time').oninput=()=>{stop();setTime(Number($('css-time').value),{auto:true});};
  $('css-stress').onchange=()=>{stress=$('css-stress').checked;render();};
  $('turn').addEventListener('change',()=>{stop();const index=Number($('turn').value),match=Object.keys(fixture.scenes).find(id=>fixture.scenes[id].turns.includes(index));if(match!==place)scene(match,false);else render();});
  $('chunk').addEventListener('change',()=>render());$('reset').addEventListener('click',()=>{stop();time=2.4;stress=false;$('css-stress').checked=false;scene(defaultScene);setTime(time,{auto:true});});
  window.htmlCast={scene,setTime,render,play,stop,setOutfit(id,kind){outfit(id,kind);return render();},state(){return {place,time,clothes:{...clothes}};}};
  scene(defaultScene);setTime(time,{auto:true});window.htmlCastReady=Promise.resolve({characters:2,technology:'HTML/CSS with inline SVG details',rasterCharacterAssets:0});
})();
