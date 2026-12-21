// Live UI checks with the creation request intercepted: no Gemini calls.
import {createRequire} from 'node:module';
import assert from 'node:assert/strict';
const require=createRequire(import.meta.url),{chromium}=require(process.env.PLAYWRIGHT_MODULE||'/app/node_modules/playwright');
const base=process.env.REELS_URL||'http://localhost:8093';
const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',headless:true,args:['--no-sandbox','--disable-dev-shm-usage']});
const errors=[];
try{
  const page=await browser.newPage({viewport:{width:1380,height:1000}});page.on('pageerror',e=>errors.push(e.message));
  async function scene(background,emma='teacher',level='A2',left=null){
    await page.waitForFunction(({background,emma,level,left})=>{
      const frame=document.getElementById('scene-preview'),scene=frame.contentWindow,doc=frame.contentDocument,state=scene?.deskCast?.state();
      return document.getElementById('preview-wrap').getAttribute('aria-busy')==='false'&&state?.background===background&&state.clothes.emma===emma&&doc.getElementById('level').textContent===level&&(!left||state.labels[0]===left);
    },{background,emma,level,left},{timeout:120000});
  }
  await page.goto(base);await page.waitForFunction(()=>document.querySelectorAll('#background option').length===4);
  // The initial scene must appear with no topic and no button click.
  await scene('reception');assert.equal(await page.locator('[name=topic]').inputValue(),'');
  const arabic=page.frameLocator('#scene-preview').locator('.dialogue-row[data-slot="current"] .dialogue-ar');
  assert.match(await arabic.textContent(),/\p{Script=Arabic}/u);
  assert.deepEqual(await arabic.evaluate(node=>{
    const english=node.previousElementSibling;
    return {
      direction:getComputedStyle(node).direction,
      belowEnglish:node.getBoundingClientRect().top>=english.getBoundingClientRect().bottom,
      equalFontSize:getComputedStyle(node).fontSize===getComputedStyle(english).fontSize
    };
  }),{direction:'rtl',belowEnglish:true,equalFontSize:true});
  const title=page.frameLocator('#scene-preview').getByRole('heading',{name:'Une conversation'});
  assert.ok(await title.evaluate(element=>{
    const bounds=element.getBoundingClientRect();
    const logo=element.ownerDocument.getElementById('channel-watermark').getBoundingClientRect();
    return parseFloat(getComputedStyle(element).fontSize)>=70&&bounds.top<168&&bounds.right<logo.left;
  }));
  await page.getByRole('button',{name:'Play preview'}).click();
  await page.waitForFunction(()=>document.getElementById('scene-preview').contentWindow.deskCast.state().time>=4.25);
  await page.getByRole('button',{name:'Pause preview'}).click();
  const handoff=await page.evaluate(()=>{
    const scene=document.getElementById('scene-preview').contentWindow;
    const read=(time,slot)=>{
      scene.deskCast.setTime(time);
      const row=scene.document.querySelector(`[data-slot="${slot}"]`);
      return {top:row.getBoundingClientRect().top,text:row.querySelector('.dialogue-fr').textContent,hidden:row.hidden};
    };
    const bottom=read(3.9,'next'),middle=read(4.12,'current'),top=read(4.25,'current');
    const next=read(4.25,'next'),final=read(8.4,'next');
    const highlights=scene.document.querySelectorAll('.dialogue-row:not([data-slot="current"]) .word.active').length;
    scene.deskCast.setTime(2.4);
    return {bottom,middle,top,next,final,highlights};
  });
  assert.equal(handoff.bottom.text,handoff.middle.text);
  assert.equal(handoff.middle.text,handoff.top.text);
  assert.ok(handoff.top.top<handoff.middle.top&&handoff.middle.top<handoff.bottom.top);
  assert.ok(!handoff.next.hidden&&handoff.next.text!==handoff.top.text&&handoff.final.hidden);
  assert.equal(handoff.highlights,0);
  await page.locator('[name=topic]').fill('a');
  await page.locator('#background').selectOption('police');assert.equal(await page.locator('#left-name').inputValue(),'Emma');
  await page.locator('#emma-outfit').selectOption('police');await scene('police','police');
  const frame=page.frameLocator('#scene-preview');await frame.locator('.css-character[data-character="emma"][data-outfit="police"]').waitFor();
  assert.equal(await frame.locator('.desk-background').getAttribute('data-background'),'police');
  await page.locator('[name=level]').selectOption('A1');await page.locator('#left-name').fill('Accueil');await scene('police','police','A1','Accueil');
  // Rapid changes must settle on the latest complete appearance.
  await page.locator('#background').selectOption('shop');await page.locator('#background').selectOption('neutral');await scene('neutral','police','A1','Emma');
  let failNext=true;
  await page.route(base+'/preview',async route=>{if(failNext){failNext=false;await route.fulfill({status:503,contentType:'application/json',body:JSON.stringify({detail:'Scene preview could not be prepared. Try Preview styling again.'})});}else await route.continue();});
  await page.locator('#background').selectOption('shop');await page.waitForFunction(()=>document.getElementById('preview-note').classList.contains('error'));
  await page.locator('#preview').click();await scene('shop','police','A1');
  await page.locator('[name=topic]').fill('A visitor asks the receptionist for directions to a meeting.');
  await page.locator('[name=level]').selectOption('A2');
  await page.locator('#background').selectOption('reception');await page.locator('#emma-outfit').selectOption('teacher');
  await scene('reception');
  // Uploaded backgrounds and cast visibility must preserve all text overlays.
  // Generate a valid image locally using Chromium rather than relying on an asset.
  const png=await page.evaluate(()=>{const c=document.createElement('canvas');c.width=108;c.height=114;const x=c.getContext('2d');x.fillStyle='#a9c9e8';x.fillRect(0,0,c.width,c.height);return c.toDataURL().split(',')[1];});
  await page.locator('#background-upload').setInputFiles({name:'my-background.png',mimeType:'image/png',buffer:Buffer.from(png,'base64')});
  await page.waitForFunction(()=>document.getElementById('upload-status').textContent.includes('Using my-background.png'));
  await scene('reception');
  await page.waitForFunction(()=>{const d=document.getElementById('scene-preview').contentDocument;const image=d.getElementById('custom-background');return document.getElementById('preview-wrap').getAttribute('aria-busy')==='false'&&image?.complete&&image.naturalWidth>0;});
  const customFrame=page.frameLocator('#scene-preview');
  await customFrame.locator('#desk-foreground').waitFor({state:'visible'});
  await page.locator('#show-characters').uncheck();
  await page.locator('#show-desk').uncheck();
  await page.waitForFunction(()=>{const d=document.getElementById('scene-preview').contentDocument;return document.getElementById('preview-wrap').getAttribute('aria-busy')==='false'&&getComputedStyle(d.querySelector('.css-character')).display==='none'&&getComputedStyle(d.getElementById('service-desk')).display==='none';});
  for(const selector of ['#custom-background','#topic','#channel-watermark','#panel','.dialogue-fr','.dialogue-en','.dialogue-ar'])assert.ok(await customFrame.locator(selector).first().isVisible(),selector+' must remain visible');
  const layering=await page.evaluate(()=>{const d=document.getElementById('scene-preview').contentDocument;const title=d.getElementById('topic'),b=title.getBoundingClientRect();return d.elementFromPoint(b.left+b.width/2,b.top+b.height/2).closest('#topic')!==null;});
  assert.ok(layering,'Uploaded background must not cover the title');
  let submitted=null;
  await page.route(base+'/jobs',async route=>{
    if(route.request().method()==='POST'){submitted=route.request().postDataJSON();await route.fulfill({status:201,contentType:'application/json',body:JSON.stringify({id:'reel-mocked'})});}
    else await route.continue();
  });
  await page.locator('#create').click();await page.waitForFunction(()=>document.getElementById('form-status').textContent.includes('queued'));
  assert.equal(submitted.target_seconds,105);assert.equal(submitted.background,'reception');assert.equal(submitted.emma_outfit,'teacher');assert.equal(submitted.left_name,'Emma');
  assert.match(submitted.background_image,/^[0-9a-f]{64}$/);assert.equal(submitted.show_characters,false);assert.equal(submitted.show_desk,false);
  await page.locator('#remove-background').click();await scene('reception');
  await page.waitForFunction(()=>!document.getElementById('scene-preview').contentDocument.getElementById('custom-background'));
  assert.equal(await customFrame.locator('.css-character').first().isVisible(),false);
  assert.equal(await customFrame.locator('#service-desk').isVisible(),false);
  await page.locator('#show-characters').check();await scene('reception');
  await page.waitForFunction(()=>{const d=document.getElementById('scene-preview').contentDocument;return getComputedStyle(d.querySelector('.css-character')).display!=='none';});
  await page.setViewportSize({width:390,height:844});assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
  await page.setViewportSize({width:320,height:740});assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
  await page.waitForFunction(()=>{const box=document.getElementById('preview-wrap').getBoundingClientRect(),frame=document.getElementById('scene-preview').getBoundingClientRect();return Math.abs(box.width-frame.width)<1&&Math.abs(box.height-frame.height)<1;});
  assert.deepEqual(errors,[]);console.log(JSON.stringify({desktop:'passed',mobile:'passed',initialPreview:'passed',captionHandoff:'passed',automaticStyling:'passed',customBackground:'passed',backgroundOnly:'passed',overlays:'passed',errorRecovery:'passed',submission:'passed',paidRequests:0}));
}finally{await browser.close();}
