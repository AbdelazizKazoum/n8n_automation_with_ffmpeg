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
  await page.locator('[name=topic]').fill('a');
  await page.locator('#background').selectOption('police');assert.equal(await page.locator('#left-name').inputValue(),'Police');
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
  let submitted=null;
  await page.route(base+'/jobs',async route=>{
    if(route.request().method()==='POST'){submitted=route.request().postDataJSON();await route.fulfill({status:201,contentType:'application/json',body:JSON.stringify({id:'reel-mocked'})});}
    else await route.continue();
  });
  await page.locator('#create').click();await page.waitForFunction(()=>document.getElementById('form-status').textContent.includes('queued'));
  assert.equal(submitted.target_seconds,105);assert.equal(submitted.background,'reception');assert.equal(submitted.emma_outfit,'teacher');assert.equal(submitted.left_name,'Réceptionniste');
  await page.setViewportSize({width:390,height:844});assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
  await page.setViewportSize({width:320,height:740});assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
  await page.waitForFunction(()=>{const box=document.getElementById('preview-wrap').getBoundingClientRect(),frame=document.getElementById('scene-preview').getBoundingClientRect();return Math.abs(box.width-frame.width)<1&&Math.abs(box.height-frame.height)<1;});
  assert.deepEqual(errors,[]);console.log(JSON.stringify({desktop:'passed',mobile:'passed',initialPreview:'passed',automaticStyling:'passed',errorRecovery:'passed',submission:'passed',paidRequests:0}));
}finally{await browser.close();}
