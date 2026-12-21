/* Current and upcoming dialogue, with handoffs driven by the scene clock. */
(() => {
  const {config,script,scene}=window.previewData,design=config.caption_design,$=id=>document.getElementById(id);
  const speakers=[...new Set(script.turns.map(turn=>turn.speaker))];
  if(speakers.length!==2)throw new Error('This dialogue design requires two distinct speakers.');
  const arabic=script.turns.some(turn=>Object.hasOwn(turn,'ar_chunks'));
  $('panel').classList.toggle('has-arabic',arabic);
  const [x,y,right,bottom]=design.panel_bounds_xyxy;
  Object.assign($('panel').style,{left:x+'px',top:y+'px',width:(right-x)+'px',height:(bottom-y)+'px'});
  $('frame').style.setProperty('--highlight-bg',design.highlight.background);$('frame').style.setProperty('--highlight-fg',design.highlight.foreground);
  $('scene').src=scene;$('level').textContent=script.level;$('topic').textContent=config.topic_label;
  if(new URLSearchParams(location.search).has('export'))document.body.classList.add('export');
  function resize(){const scale=$('viewport').clientWidth/config.canvas.width;$('frame').style.transform=`scale(${scale})`;$('viewport').style.height=config.canvas.height*scale+'px';}
  new ResizeObserver(resize).observe($('viewport'));resize();
  const list=$('dialogue-list');
  const rows=['current','next','outgoing'].map(slot=>{
    const row=document.createElement('article');row.className='dialogue-row';row.dataset.slot=slot;row.dataset.active=String(slot==='current');
    const english='<p class="dialogue-en" lang="en"></p>';
    const translations=arabic
      ?`<div class="dialogue-translations">${english}<p class="dialogue-ar" lang="ar" dir="rtl"></p></div>`
      :english;
    row.innerHTML='<div class="dialogue-name"></div><p class="dialogue-fr" lang="fr"></p>'+translations;
    if(slot==='outgoing')row.setAttribute('aria-hidden','true');
    list.append(row);return row;
  });
  const [currentRow,nextRow,outgoingRow]=rows;
  currentRow.querySelector('.dialogue-name').id='speaker';
  currentRow.querySelector('.dialogue-fr').id='french';
  currentRow.querySelector('.dialogue-en').id='english';
  let labels=speakers.map(speaker=>config.characters.find(person=>person.id===speaker)?.label_fr||speaker);
  const measure=document.createElement('canvas').getContext('2d');
  const rowStyle=getComputedStyle(rows[0]),nameStyle=getComputedStyle(rows[0].querySelector('.dialogue-name'));
  const frNode=rows[0].querySelector('.dialogue-fr'),enNode=rows[0].querySelector('.dialogue-en'),arNode=rows[0].querySelector('.dialogue-ar');
  const frStyle=getComputedStyle(frNode),enStyle=getComputedStyle(enNode),arStyle=arabic?getComputedStyle(arNode):null;
  const translationStyle=arabic?getComputedStyle(rows[0].querySelector('.dialogue-translations')):enStyle;
  const number=(style,property)=>parseFloat(style.getPropertyValue(property));
  const width=design.text_bounds_xyxy[2]-design.text_bounds_xyxy[0]-number(rowStyle,'--dialogue-indent')-number(rowStyle,'padding-left')-number(rowStyle,'padding-right')-number(rowStyle,'border-left-width')-number(rowStyle,'border-right-width');
  const translationGap=arabic?number(translationStyle,'row-gap'):0;
  const translationInset=arabic?number(translationStyle,'padding-top')+number(translationStyle,'padding-bottom'):0;
  const textHeight=number(rowStyle,'height')-number(rowStyle,'padding-top')-number(rowStyle,'padding-bottom')-number(rowStyle,'border-top-width')-number(rowStyle,'border-bottom-width')-number(nameStyle,'height')-number(frStyle,'margin-top')-number(translationStyle,'margin-top')-translationInset;
  function lines(text,element){
    const style=getComputedStyle(element);measure.font=`${style.fontWeight} ${style.fontSize} ${style.fontFamily}`;
    measure.direction=style.direction;
    let count=1,used=0;
    // Keep French punctuation with its preceding word during measurement/rendering.
    const tokens=text.trim().replace(/\s+([!?;:,])/gu,'\u00a0$1').split(/ +/u);
    for(const token of tokens){const size=measure.measureText(token).width;if(size>width)throw new Error('Split an oversized dialogue word before rendering.');const extra=size+(used?measure.measureText(' ').width:0);if(used+extra>width){count++;used=size;}else used+=extra;}
    return count;
  }
  function fits(caption){
    const f=lines(caption.fr,frNode),e=lines(caption.en,enNode);
    const a=arabic?lines(caption.ar,arNode):0;
    const translationHeight=e*number(enStyle,'line-height')+(arabic?translationGap+a*number(arStyle,'line-height'):0);
    return f<=2&&e<=2&&a<=2&&f*number(frStyle,'line-height')+translationHeight<=textHeight;
  }
  const languages=arabic?['fr','en','ar']:['fr','en'];
  const pages=script.turns.map(turn=>{
    if(!turn.fr_chunks?.length||turn.fr_chunks.length!==turn.en_chunks?.length)throw new Error('Dialogue needs matched French/English chunks.');
    if(arabic&&(turn.ar_chunks?.length!==turn.fr_chunks.length||turn.ar_chunks.some(text=>typeof text!=='string'||!text.trim())))throw new Error('Dialogue needs matched Arabic chunks.');
    const result=[];let current={fr:'',en:'',chunks:[]};
    turn.fr_chunks.forEach((_,i)=>{
      const chunk=Object.fromEntries(languages.map(lang=>[lang,turn[lang+'_chunks'][i]]));
      const candidate=Object.fromEntries(languages.map(lang=>[lang,[current[lang],chunk[lang]].filter(Boolean).join(' ')]));
      if(fits(candidate))current={...candidate,chunks:[...current.chunks,chunk]};
      else{
        if(current.fr)result.push(current);
        if(!fits(chunk))throw new Error(`Turn ${turn.id}: split the matched dialogue chunk to fit the message box.`);
        current={...chunk,chunks:[chunk]};
      }
    });
    if(current.fr)result.push(current);return result;
  });
  let turnIndex=0,pageIndex=0,timer=null;
  function stop(){clearInterval(timer);timer=null;$('play').textContent='Preview word highlighting';}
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
  function placeRow(row,index,selected,position,opacity,focus){
    row.hidden=!pages[index]||opacity===0;
    if(row.hidden)return;
    if(row.dataset.turnIndex!==String(index)||row.dataset.pageIndex!==String(selected)){
      const speaker=script.turns[index].speaker,side=speakers.indexOf(speaker),caption=pages[index][selected];
      row.dataset.speaker=speaker;row.dataset.side=side?'right':'left';
      row.dataset.turnIndex=String(index);row.dataset.pageIndex=String(selected);
      row.querySelector('.dialogue-name').textContent=labels[side];
      writeFrench(row.querySelector('.dialogue-fr'),caption);
      row.querySelector('.dialogue-en').textContent=caption.en;
      if(arabic)row.querySelector('.dialogue-ar').textContent=caption.ar;
    }
    row.style.setProperty('--position',position);
    row.style.setProperty('--focus',focus);
    row.style.opacity=opacity;
  }
  function draw(word,progress){
    const eased=progress*progress*(3-2*progress);
    placeRow(currentRow,turnIndex,pageIndex,1-eased,1,eased);
    placeRow(nextRow,turnIndex+1,0,2-eased,eased,0);
    placeRow(outgoingRow,turnIndex-1,(pages[turnIndex-1]?.length||0)-1,-eased,1-eased,1);
    highlight(word);$('status').textContent=`Turn ${script.turns[turnIndex].id} · phrase ${pageIndex+1}/${pages[turnIndex].length} · sample timing`;
  }
  function selectTurn(index,selectedPage=0,word=-1,{elapsed=Infinity,duration=Infinity}={}){
    if(!Number.isInteger(index)||!pages[index]||!Number.isInteger(selectedPage)||!pages[index][selectedPage])throw new Error('Invalid dialogue turn or page.');
    stop();
    if(turnIndex!==index||!$('chunk').options.length){
      $('chunk').replaceChildren(...pages[index].map((caption,i)=>new Option(caption.fr,String(i))));
    }
    turnIndex=index;pageIndex=selectedPage;$('turn').value=String(index);$('chunk').value=String(selectedPage);
    // Keep fast replies legible by completing the slide within the first half of a turn.
    const progress=index>0?Math.min(1,Math.max(0,elapsed)/Math.min(.24,duration/2)):1;
    draw(word,progress);
  }
  script.turns.forEach((turn,i)=>$('turn').add(new Option(`${turn.id}. ${turn.fr}`,String(i))));
  $('turn').onchange=()=>selectTurn(Number($('turn').value));$('chunk').onchange=()=>selectTurn(turnIndex,Number($('chunk').value));
  $('play').onclick=()=>{if(timer!==null){stop();return;}let i=0;highlight(i);$('play').textContent='Pause highlighting';timer=setInterval(()=>{const words=[...$('french').querySelectorAll('.word')];do{i++;}while(i<words.length&&!/[\p{L}\p{N}]/u.test(words[i].textContent));if(i>=words.length){highlight(-1);stop();}else highlight(i);},430);};
  function reset(){const index=script.turns.findIndex(turn=>turn.id===design.preview_turn);selectTurn(index<0?0:index,0,design.preview_word_index);}
  $('reset').onclick=reset;
  function setLabels(next){if(!Array.isArray(next)||next.length!==2||next.some(label=>typeof label!=='string'||!label.trim()||label.trim().length>32))throw new Error('Supply two speaker names, each 1–32 characters.');labels=next.map(label=>label.trim());for(const scene of Object.values(window.cssCastData.fixture.scenes))scene.labels=[...labels];for(const row of rows)if(row.dataset.speaker)row.querySelector('.dialogue-name').textContent=labels[speakers.indexOf(row.dataset.speaker)];}
  window.captionPreview={pages,selectTurn,highlight,reset,setLabels,labels:()=>[...labels]};reset();
})();
