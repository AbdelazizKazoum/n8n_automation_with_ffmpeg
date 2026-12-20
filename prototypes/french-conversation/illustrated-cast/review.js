window.illustratedReady=(async()=>{
  const {settings,test,images,backgrounds}=window.illustratedData;
  const $=id=>document.getElementById(id),stage=$('art-stage');
  const bounds={},placements={};
  for(const [key,asset]of Object.entries(images)){
    const image=new Image();image.src=asset.src;await image.decode();
    const canvas=document.createElement('canvas');canvas.width=image.naturalWidth;canvas.height=image.naturalHeight;
    const ctx=canvas.getContext('2d',{willReadFrequently:true});ctx.drawImage(image,0,0);
    const pixels=ctx.getImageData(0,0,canvas.width,canvas.height).data;
    let left=canvas.width,right=0,top=canvas.height,bottom=0,transparent=0;
    for(let y=0;y<canvas.height;y++)for(let x=0;x<canvas.width;x++){
      const a=pixels[(y*canvas.width+x)*4+3];if(a<8)transparent++;
      if(a>200){left=Math.min(left,x);right=Math.max(right,x);top=Math.min(top,y);bottom=Math.max(bottom,y);}
    }
    if(transparent/(canvas.width*canvas.height)<.15)throw new Error('Character needs a transparent background: '+key);
    if(right<=left||bottom<=top)throw new Error('Empty character illustration: '+key);
    left=Math.max(0,left-8);right=Math.min(canvas.width,right+9);top=Math.max(0,top-8);bottom=Math.min(canvas.height,bottom+9);
    bounds[key]={x:left,y:top,width:right-left,height:bottom-top,transparentFraction:transparent/(canvas.width*canvas.height)};
  }
  let scene=test.default_scene,outfits={ines:'teacher',adam:'casual'};
  const [guideLeft,,guideRight]=window.previewData.config.caption_design.text_bounds_xyxy;
  const slotWidth=(guideRight-guideLeft-44)/2;
  $('scene').style.display='none';
  function render(){
    const tokens=[...$('french').querySelectorAll('.word')];
    for(let i=1;i<tokens.length;i++)if(/^[!?;:,]$/u.test(tokens[i].textContent)&&!tokens[i].parentElement.classList.contains('punctuation-group')){
      const group=document.createElement('span');group.className='punctuation-group';group.style.whiteSpace='nowrap';group.style.display='inline-block';
      const previous=tokens[i-1],punctuation=tokens[i],space=punctuation.previousSibling;
      previous.before(group);group.append(previous);if(space?.nodeType===Node.TEXT_NODE)group.append(space);group.append(punctuation);
    }
    let content=`<image width="1080" height="1140" href="${backgrounds[scene]}"/>`;
    for(const [i,character]of settings.characters.entries()){
      const key=character.id+'/'+outfits[character.id],box=bounds[key],asset=images[key];
      const height=slotWidth*box.height/box.width,y=Math.max(290,1144-height),x=i?guideRight-slotWidth:guideLeft;
      placements[key]={x,y,width:slotWidth,height,bottom:y+height};
      content+=`<svg data-character="${character.id}" data-outfit="${outfits[character.id]}" x="${x}" y="${y}" width="${slotWidth}" height="${height}" viewBox="${box.x} ${box.y} ${box.width} ${box.height}" overflow="hidden"><image width="${asset.width}" height="${asset.height}" href="${asset.src}"/></svg>`;
    }
    stage.innerHTML=content;
    $('topic').textContent=test.scenes[scene].title;
    const speaker=test.dialogue.turns[Number($('turn').value)].speaker==='customer'?0:1;
    $('speaker').textContent=test.scenes[scene].labels[speaker];
    $('art-status').textContent='Complete illustrated artwork · six costume candidates · no rigging implied';
  }
  function setScene(id,select=true){
    if(!test.scenes[id])throw new Error('Unknown scene');scene=id;$('art-place').value=id;
    settings.characters.forEach((character,i)=>{outfits[character.id]=test.scenes[id].outfits[i];$('art-'+character.id).value=outfits[character.id];});
    if(select){const index=test.scenes[id].turns[0],page=window.captionPreview.pages[index].length-1;window.captionPreview.selectTurn(index,page);}
    render();
  }
  for(const [id,data]of Object.entries(test.scenes))$('art-place').add(new Option(data.title,id));
  for(const character of settings.characters){
    for(const outfit of settings.outfits)$('art-'+character.id).add(new Option(outfit,outfit));
    $('art-'+character.id).onchange=()=>{outfits[character.id]=$('art-'+character.id).value;render();};
  }
  $('art-place').onchange=()=>setScene($('art-place').value);
  $('turn').addEventListener('change',()=>{const index=Number($('turn').value),match=Object.keys(test.scenes).find(id=>test.scenes[id].turns.includes(index));if(match!==scene)setScene(match,false);else render();});
  $('chunk').addEventListener('change',render);
  $('reset').addEventListener('click',()=>setScene(test.default_scene));
  window.illustratedReview={bounds,placements,setScene,render,
    setOutfit(id,outfit){if(!images[id+'/'+outfit])throw new Error('Unknown artwork');outfits[id]=outfit;$('art-'+id).value=outfit;render();},
    state(){return {scene,outfits:{...outfits}};}};
  setScene(test.default_scene);
  const words=[...$('french').querySelectorAll('.word')],word=words.findIndex(el=>/[\p{L}]/u.test(el.textContent));
  window.captionPreview.highlight(word);
  return {illustrations:Object.keys(images).length,bounds};
})().catch(error=>{document.getElementById('art-status').textContent=error.message;throw error;});
