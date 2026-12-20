/* Two-speaker dialogue renderer; keeps the existing deterministic caption API. */
(() => {
  const {config,script,scene}=window.previewData,design=config.caption_design,$=id=>document.getElementById(id);
  const speakers=[...new Set(script.turns.map(turn=>turn.speaker))];
  if(speakers.length!==2)throw new Error('This dialogue design requires two distinct speakers.');
  const [x,y,right,bottom]=design.panel_bounds_xyxy;
  Object.assign($('panel').style,{left:x+'px',top:y+'px',width:(right-x)+'px',height:(bottom-y)+'px'});
  $('frame').style.setProperty('--highlight-bg',design.highlight.background);$('frame').style.setProperty('--highlight-fg',design.highlight.foreground);
  $('scene').src=scene;$('level').textContent=script.level;$('topic').textContent=config.topic_label;
  if(new URLSearchParams(location.search).has('export'))document.body.classList.add('export');
  function resize(){const scale=$('viewport').clientWidth/config.canvas.width;$('frame').style.transform=`scale(${scale})`;$('viewport').style.height=config.canvas.height*scale+'px';}
  new ResizeObserver(resize).observe($('viewport'));resize();
  const list=$('dialogue-list');
  const rows=speakers.map((speaker,i)=>{
    const row=document.createElement('article');row.className='dialogue-row';row.dataset.side=i?'right':'left';row.dataset.speaker=speaker;
    row.innerHTML='<div class="dialogue-name"></div><p class="dialogue-fr" lang="fr"></p><p class="dialogue-en" lang="en"></p>';
    list.append(row);return row;
  });
  let labels=speakers.map(speaker=>config.characters.find(person=>person.id===speaker)?.label_fr||speaker);
  const measure=document.createElement('canvas').getContext('2d');
  const rowStyle=getComputedStyle(rows[0]),nameStyle=getComputedStyle(rows[0].querySelector('.dialogue-name'));
  const frStyle=getComputedStyle(rows[0].querySelector('.dialogue-fr')),enStyle=getComputedStyle(rows[0].querySelector('.dialogue-en'));
  const number=(style,property)=>parseFloat(style.getPropertyValue(property));
  const width=design.text_bounds_xyxy[2]-design.text_bounds_xyxy[0]-number(rowStyle,'--dialogue-indent')-number(rowStyle,'padding-left')-number(rowStyle,'padding-right')-number(rowStyle,'border-left-width')-number(rowStyle,'border-right-width');
  const textHeight=number(rowStyle,'height')-number(rowStyle,'padding-top')-number(rowStyle,'padding-bottom')-number(rowStyle,'border-top-width')-number(rowStyle,'border-bottom-width')-number(nameStyle,'height')-number(frStyle,'margin-top')-number(enStyle,'margin-top');
  function lines(text,element){
    const style=getComputedStyle(element);measure.font=`${style.fontWeight} ${style.fontSize} ${style.fontFamily}`;
    let count=1,used=0;
    // Keep French punctuation with its preceding word during measurement/rendering.
    const tokens=text.trim().replace(/\s+([!?;:,])/gu,'\u00a0$1').split(/ +/u);
    for(const token of tokens){const size=measure.measureText(token).width;if(size>width)throw new Error('Split an oversized dialogue word before rendering.');const extra=size+(used?measure.measureText(' ').width:0);if(used+extra>width){count++;used=size;}else used+=extra;}
    return count;
  }
  function fits(fr,en){const f=lines(fr,rows[0].querySelector('.dialogue-fr')),e=lines(en,rows[0].querySelector('.dialogue-en'));return f<=2&&e<=2&&f*number(frStyle,'line-height')+e*number(enStyle,'line-height')<=textHeight;}
  const pages=script.turns.map(turn=>{
    if(!turn.fr_chunks?.length||turn.fr_chunks.length!==turn.en_chunks?.length)throw new Error('Dialogue needs matched French/English chunks.');
    const result=[];let current={fr:'',en:'',chunks:[]};
    turn.fr_chunks.forEach((fr,i)=>{const en=turn.en_chunks[i],candidate={fr:[current.fr,fr].filter(Boolean).join(' '),en:[current.en,en].filter(Boolean).join(' '),chunks:[...current.chunks,{fr,en}]};
      if(fits(candidate.fr,candidate.en))current=candidate;
      else{if(current.fr)result.push(current);if(!fits(fr,en))throw new Error(`Turn ${turn.id}: split the matched dialogue chunk to fit the message box.`);current={fr,en,chunks:[{fr,en}]};}
    });
    if(current.fr)result.push(current);return result;
  });
  let turnIndex=0,pageIndex=0,timer=null;
  function stop(){clearInterval(timer);timer=null;$('play').textContent='Preview word highlighting';}
  function pairFor(index){
    const base=Math.floor(index/2)*2,indices=[base,base+1].filter(i=>script.turns[i]);
    return speakers.map(speaker=>indices.find(i=>script.turns[i].speaker===speaker)??script.turns.map((turn,i)=>turn.speaker===speaker?i:-1).filter(i=>i>=0).sort((a,b)=>Math.abs(a-index)-Math.abs(b-index))[0]);
  }
  function readingLines(caption,element){
    if(lines(caption.fr,element)===1)return [caption.fr];
    const chunks=caption.chunks||[],candidates=[];
    for(let i=1;i<chunks.length;i++)candidates.push([chunks.slice(0,i).map(c=>c.fr).join(' '),chunks.slice(i).map(c=>c.fr).join(' ')]);
    // Prefer authored phrase boundaries; otherwise balance a long single phrase.
    let choices=candidates.filter(pair=>pair.every(text=>lines(text,element)===1));
    if(!choices.length){const words=caption.fr.replace(/\s+([!?;:,])/gu,'\u00a0$1').split(/ +/u);for(let i=2;i<=words.length-2;i++){const pair=[words.slice(0,i).join(' '),words.slice(i).join(' ')];if(pair.every(text=>lines(text,element)===1))choices.push(pair);}}
    if(!choices.length)return [caption.fr];
    const style=getComputedStyle(element);measure.font=`${style.fontWeight} ${style.fontSize} ${style.fontFamily}`;
    const score=pair=>(/[.!?]$/u.test(pair[0])?3:/[,;:]$/u.test(pair[0])?1:0)-Math.abs(measure.measureText(pair[0]).width-measure.measureText(pair[1]).width)/width;
    choices.sort((a,b)=>score(b)-score(a));return choices[0].map(text=>text.replaceAll('\u00a0',' '));
  }
  function writeFrench(element,caption){
    element.replaceChildren();readingLines(caption,element).forEach((text,lineIndex)=>{
      if(lineIndex)element.append(document.createTextNode(' '));const phrase=document.createElement('span');phrase.className='dialogue-phrase';
      text.trim().split(/\s+/u).forEach((word,i)=>{if(i)phrase.append(document.createTextNode(' '));const span=document.createElement('span');span.className='word';span.textContent=word;phrase.append(span);});element.append(phrase);
    });
    const words=[...element.querySelectorAll('.word')];for(let i=1;i<words.length;i++)if(/^[!?;:,]$/u.test(words[i].textContent)){const wrap=document.createElement('span');wrap.className='punctuation-group';Object.assign(wrap.style,{whiteSpace:'nowrap',display:'inline-block'});const previous=words[i-1],space=words[i].previousSibling;previous.before(wrap);wrap.append(previous);if(space?.nodeType===Node.TEXT_NODE)wrap.append(space);wrap.append(words[i]);}
  }
  function highlight(index){const words=[...$('french').querySelectorAll('.word')];if(!Number.isInteger(index)||index< -1||index>=words.length)throw new Error('Invalid highlighted dialogue word.');document.querySelectorAll('.dialogue-fr .word.active').forEach(word=>word.classList.remove('active'));if(index>=0)words[index].classList.add('active');}
  function draw(word=-1){
    const pair=pairFor(turnIndex),activeSpeaker=script.turns[turnIndex].speaker;
    for(const id of ['french','english','speaker'])$(id)?.removeAttribute('id');
    rows.forEach((row,side)=>{
      const index=pair[side],active=speakers[side]===activeSpeaker,selected=active?pageIndex:(index<turnIndex?pages[index].length-1:0),caption=pages[index][selected];
      row.dataset.active=String(active);row.dataset.turnIndex=String(index);row.dataset.pageIndex=String(selected);
      const name=row.querySelector('.dialogue-name'),fr=row.querySelector('.dialogue-fr'),en=row.querySelector('.dialogue-en');
      name.textContent=labels[side];writeFrench(fr,caption);en.textContent=caption.en;
      if(active){name.id='speaker';fr.id='french';en.id='english';}
    });
    highlight(word);$('status').textContent=`Turn ${script.turns[turnIndex].id} · phrase ${pageIndex+1}/${pages[turnIndex].length} · sample timing`;
  }
  function selectTurn(index,selectedPage=0,word=-1){
    if(!Number.isInteger(index)||!pages[index]||!Number.isInteger(selectedPage)||!pages[index][selectedPage])throw new Error('Invalid dialogue turn or page.');
    stop();turnIndex=index;pageIndex=selectedPage;$('turn').value=String(index);$('chunk').replaceChildren(...pages[index].map((caption,i)=>new Option(caption.fr,String(i))));$('chunk').value=String(selectedPage);draw(word);
  }
  script.turns.forEach((turn,i)=>$('turn').add(new Option(`${turn.id}. ${turn.fr}`,String(i))));
  $('turn').onchange=()=>selectTurn(Number($('turn').value));$('chunk').onchange=()=>selectTurn(turnIndex,Number($('chunk').value));
  $('play').onclick=()=>{if(timer!==null){stop();return;}let i=0;highlight(i);$('play').textContent='Pause highlighting';timer=setInterval(()=>{const words=[...$('french').querySelectorAll('.word')];do{i++;}while(i<words.length&&!/[\p{L}\p{N}]/u.test(words[i].textContent));if(i>=words.length){highlight(-1);stop();}else highlight(i);},430);};
  function reset(){const index=script.turns.findIndex(turn=>turn.id===design.preview_turn);selectTurn(index<0?0:index,0,design.preview_word_index);}
  $('reset').onclick=reset;
  function setLabels(next){if(!Array.isArray(next)||next.length!==2||next.some(label=>typeof label!=='string'||!label.trim()||label.trim().length>32))throw new Error('Supply two speaker names, each 1–32 characters.');labels=next.map(label=>label.trim());for(const scene of Object.values(window.cssCastData.fixture.scenes))scene.labels=[...labels];rows.forEach((row,i)=>row.querySelector('.dialogue-name').textContent=labels[i]);}
  window.captionPreview={pages,selectTurn,highlight,reset,setLabels,labels:()=>[...labels]};reset();
})();
