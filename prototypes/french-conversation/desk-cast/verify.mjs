import {createRequire} from 'node:module';
import {mkdir,readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';

const require=createRequire(import.meta.url),{chromium}=require(process.argv[2]||'playwright');
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../../..');
const output=path.join(root,'assets/french-conversation/previews/desk-cast-20261220-e'),errors=[];
const browser=await chromium.launch({headless:true,...(process.argv[3]?{executablePath:process.argv[3]}:{})});
try{
  const page=await browser.newPage({viewport:{width:1080,height:1920},deviceScaleFactor:1});
  page.on('pageerror',error=>errors.push(error.message));await page.route(/^https?:/,route=>route.abort());
  await page.goto(pathToFileURL(path.join(output,'review.html')).href+'?export');await page.evaluate(()=>window.deskCastReady);
  const watermark=await page.evaluate(()=>{
    const logo=document.getElementById('channel-watermark'),image=logo.querySelector('img'),rect=logo.getBoundingClientRect();
    const intersects=other=>rect.left<other.right&&rect.right>other.left&&rect.top<other.bottom&&rect.bottom>other.top;
    if(!image.complete||!image.naturalWidth||rect.left<0||rect.right>1080||rect.top<0||rect.bottom>1140)throw new Error('Watermark is missing or out of bounds');
    for(const element of document.querySelectorAll('.topic,.head,#panel'))if(intersects(element.getBoundingClientRect()))throw new Error('Watermark covers title, face or captions');
    return {...window.deskData.branding,bounds:{left:rect.left,top:rect.top,width:rect.width,height:rect.height},naturalWidth:image.naturalWidth,naturalHeight:image.naturalHeight};
  });
  const embeddedLogo=await page.locator('#channel-watermark img').getAttribute('src');
  assert.deepEqual(Buffer.from(embeddedLogo.split(',')[1],'base64'),await readFile(path.join(root,watermark.logo)));
  const result=await page.evaluate(()=>{
    const api=window.deskCast,foreground=document.getElementById('desk-foreground'),backgrounds=Object.keys(window.deskData.backgrounds);
    if(foreground.querySelector('img,image,canvas,.trousers,.belt'))throw new Error('Desk cast must remain code-drawn and upper-body only');
    api.setTime(2.4);const snapshot=foreground.innerHTML,clothes=JSON.stringify(api.state().clothes);let frames=0;
    for(const background of backgrounds){
      api.setBackground(background);
      if(foreground.innerHTML!==snapshot||JSON.stringify(api.state().clothes)!==clothes)throw new Error('Background selection changed the reusable foreground');
    }
    for(const background of backgrounds){
      api.setBackground(background);
      for(const time of [.1,1.6,2.4,4.3,5.6,7.9])for(const stress of [false,true]){
        const poses=api.setTime(time,{stress});
        for(const [i,node]of [...foreground.querySelectorAll('.css-character')].entries()){
          if(Number(node.dataset.opening)!==poses[i].opening||(!poses[i].active&&Number(node.dataset.opening)!==0))throw new Error('Incorrect speaker mouth ownership');
          if(node.querySelector('.head').getBoundingClientRect().bottom>=1018)throw new Error('Desk covers a face');
          for(const side of ['near','far']){
            const arm=poses[i][side],sleeve=node.querySelector(`.arm-back.${side} .sleeve-shape`);
            for(const p of [arm.shoulder,arm.elbow,arm.wrist])if(!sleeve.isPointInFill(new DOMPoint(...p)))throw new Error('Disconnected sleeve');
          }
        }
        const rows=[...document.querySelectorAll('.dialogue-row:not([hidden])')];
        const current=Number(document.getElementById('turn').value);
        if(rows.length!==(current===0?2:1)||Number(rows[0].dataset.turnIndex)!==current||(rows[1]&&Number(rows[1].dataset.turnIndex)!==current+1))throw new Error('Incorrect dialogue order');
        for(const row of rows){
          const words=[...row.querySelectorAll('.word')],english=row.querySelector('.dialogue-en'),bounds=row.getBoundingClientRect(),translation=english.getBoundingClientRect();
          if(new Set(words.map(word=>Math.round(word.getBoundingClientRect().top))).size>2||translation.height/parseFloat(getComputedStyle(english).lineHeight)>2.01||translation.bottom>bounds.bottom-10)throw new Error('Dialogue message overflow');
          if(bounds.left<72||bounds.right>908||bounds.bottom>1672)throw new Error('Dialogue exceeds reading guides');
          if(row.dataset.active!=='true'&&row.querySelector('.word.active'))throw new Error('Inactive reply must not highlight words');
        }
        frames++;
      }
    }
    const stage=document.getElementById('css-stage').getBoundingClientRect(),panel=document.getElementById('panel').getBoundingClientRect();
    if(stage.bottom!==panel.top||stage.left!==panel.left||stage.right!==panel.right)throw new Error('Scene and caption panel do not align');
    api.setBackground('neutral');api.setTime(2.4);
    const desk=document.getElementById('service-desk'),previousStyle=desk.getAttribute('style');
    // The desk normally ignores pointer events so review controls remain usable.
    desk.style.pointerEvents='visiblePainted';
    const employeeBehindDesk=desk.contains(document.elementFromPoint(150,1105));
    const visitorInFrontOfDesk=document.elementFromPoint(600,1105)?.closest('.css-character')?.dataset.character==='lucas';
    if(previousStyle===null)desk.removeAttribute('style');else desk.setAttribute('style',previousStyle);
    if(!employeeBehindDesk||!visitorInFrontOfDesk)throw new Error('Counter must separate the employee and visitor');
    const labelCases=[['Emma','Lucas'],['Police','Lucas'],['Le boulanger','Emma'],['Réceptionniste','Lucas']];
    for(const labels of labelCases){api.setTime(2.4);api.setSpeakerLabels(labels);if(JSON.stringify([...document.querySelectorAll('.dialogue-row:not([hidden]) .dialogue-name')].map(node=>node.textContent))!==JSON.stringify(labels))throw new Error('Speaker names do not match');api.setTime(5.6);if(document.getElementById('speaker').textContent!==labels[1])throw new Error('Speaker role lost at handoff');}
    document.getElementById('desk-auto-names').checked=true;api.setBackground('neutral');api.setTime(2.4);
    return {backgrounds,frames,characters:['emma','lucas'],outfits:api.state().clothes,employeeBehindDesk,visitorInFrontOfDesk,backgroundChangesPreserveForeground:true,dialogue:{visibleSides:2,frenchFontPx:44,englishFontPx:28,labelCases:labelCases.length},podcastSourceHashes:window.cssCastData.podcastSourceHashes,alignment:{sceneBottom:stage.bottom,panelTop:panel.top}};
  });
  for(const background of result.backgrounds){
    await page.evaluate(background=>{window.deskCast.setBackground(background);window.deskCast.setTime(2.4);},background);
    await page.locator('#frame').screenshot({path:path.join(output,background+'-preview.png')});
  }
  const art=await browser.newPage({viewport:{width:1080,height:1140},deviceScaleFactor:1});
  art.on('pageerror',error=>errors.push(error.message));await art.route(/^https?:/,route=>route.abort());
  await art.goto(pathToFileURL(path.join(output,'artwork.html')).href+'?export');await art.evaluate(()=>window.deskCastReady);
  assert.equal(await art.locator('#channel-watermark').isVisible(),false);
  await art.evaluate(()=>window.deskCast.setTime(2.4));
  const artwork=await art.locator('#frame').screenshot({omitBackground:true,path:path.join(output,'desk-cast-transparent.png')});
  for(const background of result.backgrounds){
    await art.evaluate(background=>window.deskCast.setBackground(background),background);
    assert.deepEqual(await art.locator('#frame').screenshot({omitBackground:true}),artwork,'Foreground pixels changed with background');
  }
  const alpha=await art.evaluate(async data=>{
    const image=new Image();image.src=data;await image.decode();const canvas=document.createElement('canvas');canvas.width=image.width;canvas.height=image.height;const context=canvas.getContext('2d');context.drawImage(image,0,0);
    return {width:image.width,height:image.height,corner:context.getImageData(0,0,1,1).data[3],emptyRoom:context.getImageData(540,200,1,1).data[3],desk:context.getImageData(540,1110,1,1).data[3],character:context.getImageData(220,900,1,1).data[3]};
  },'data:image/png;base64,'+artwork.toString('base64'));
  assert.deepEqual(alpha,{width:1080,height:1140,corner:0,emptyRoom:0,desk:255,character:255});
  // This revision changes only captions: compare the foreground at both speakers' poses.
  const reference=await browser.newPage({viewport:{width:1080,height:1140},deviceScaleFactor:1});
  await reference.goto(pathToFileURL(path.join(root,'assets/french-conversation/previews/desk-cast-20261220-a/artwork.html')).href+'?export');await reference.evaluate(()=>window.deskCastReady);
  for(const time of [.1,2.4,4.6,7.9]){await reference.evaluate(t=>window.deskCast.setTime(t),time);await art.evaluate(t=>window.deskCast.setTime(t),time);assert.deepEqual(await art.locator('#frame').screenshot({omitBackground:true}),await reference.locator('#frame').screenshot({omitBackground:true}),'Accepted desk artwork changed');}
  await reference.close();
  if(process.argv.includes('--frames')){
    await mkdir(path.join(output,'motion-frames'),{recursive:true});if(process.argv.includes('--alpha-frames'))await mkdir(path.join(output,'alpha-frames'),{recursive:true});
    for(let frame=0;frame<288;frame++){
      const now=frame/12,background=['reception','police','shop'][Math.floor(now/8)],time=now%8;
      await page.evaluate(({background,time})=>{window.deskCast.setBackground(background);window.deskCast.setTime(time);},{background,time});
      await page.locator('#frame').screenshot({type:'jpeg',quality:90,path:path.join(output,'motion-frames',String(frame).padStart(4,'0')+'.jpg')});
      if(frame<96&&process.argv.includes('--alpha-frames')){await art.evaluate(time=>window.deskCast.setTime(time),time);await art.locator('#frame').screenshot({omitBackground:true,path:path.join(output,'alpha-frames',String(frame).padStart(4,'0')+'.png')});}
    }
  }
  await page.setViewportSize({width:390,height:844});await page.goto(pathToFileURL(path.join(output,'review.html')).href);await page.evaluate(()=>window.deskCastReady);
  const mobile=await page.evaluate(()=>({width:innerWidth,documentWidth:document.documentElement.scrollWidth}));assert.equal(mobile.width,mobile.documentWidth);
  // Exercise the visible background control, not only the automation API.
  const before=await page.locator('#desk-foreground').innerHTML();await page.selectOption('#desk-background','police');assert.equal(await page.locator('#desk-foreground').innerHTML(),before);
  for(const [file,hash]of Object.entries(result.podcastSourceHashes))assert.equal(createHash('sha256').update(await readFile(path.join(root,'video-editor-service/studio',file))).digest('hex'),hash);
  assert.deepEqual(errors,[]);
  const report={...result,watermark:{...watermark,originalLogoBytesPreserved:true,noOverlap:true,excludedFromTransparentCast:true},alpha,acceptedArtworkPixelIdenticalAtFourTimes:true,transparentForegroundPixelIdenticalAcrossBackgrounds:true,mobile,errors,audio:'not-recorded',mouthTiming:'illustrative-only',productionChanges:false};
  await writeFile(path.join(output,'verification.json'),JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report));
}finally{await browser.close();}
