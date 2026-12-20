// Live UI checks with the creation request intercepted: no Gemini calls.
import {createRequire} from 'node:module';
import assert from 'node:assert/strict';
const require=createRequire(import.meta.url),{chromium}=require(process.env.PLAYWRIGHT_MODULE||'/app/node_modules/playwright');
const base=process.env.REELS_URL||'http://localhost:8093';
const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',headless:true,args:['--no-sandbox','--disable-dev-shm-usage']});
const errors=[];
try{
  const page=await browser.newPage({viewport:{width:1380,height:1000}});page.on('pageerror',e=>errors.push(e.message));
  await page.goto(base);await page.waitForFunction(()=>document.querySelectorAll('#background option').length===4);
  await page.locator('[name=topic]').fill('A visitor asks the receptionist for directions to a meeting.');
  await page.locator('#background').selectOption('police');assert.equal(await page.locator('#left-name').inputValue(),'Police');
  await page.locator('#emma-outfit').selectOption('police');await page.locator('#preview').click();
  await page.waitForFunction(()=>document.getElementById('scene-preview').src.includes('/preview/'),{timeout:120000});
  const frame=page.frameLocator('#scene-preview');await frame.locator('.css-character[data-character="emma"][data-outfit="police"]').waitFor();
  assert.equal(await frame.locator('.desk-background').getAttribute('data-background'),'police');
  await page.locator('#background').selectOption('reception');await page.locator('#emma-outfit').selectOption('teacher');
  let submitted=null;
  await page.route(base+'/jobs',async route=>{
    if(route.request().method()==='POST'){submitted=route.request().postDataJSON();await route.fulfill({status:201,contentType:'application/json',body:JSON.stringify({id:'reel-mocked'})});}
    else await route.continue();
  });
  await page.locator('#create').click();await page.waitForFunction(()=>document.getElementById('form-status').textContent.includes('queued'));
  assert.equal(submitted.target_seconds,105);assert.equal(submitted.background,'reception');assert.equal(submitted.emma_outfit,'teacher');assert.equal(submitted.left_name,'Réceptionniste');
  await page.setViewportSize({width:390,height:844});assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
  assert.deepEqual(errors,[]);console.log(JSON.stringify({desktop:'passed',mobile:'passed',stylingPreview:'passed',submission:'passed',paidRequests:0}));
}finally{await browser.close();}
