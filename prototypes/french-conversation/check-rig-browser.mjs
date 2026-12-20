import {createRequire} from 'node:module';
import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';

// Optional offline check, using an already installed Playwright/browser runtime.
const require=createRequire(import.meta.url);
const [playwrightModule='playwright',browserExecutable]=process.argv.slice(2).filter(arg=>arg!=='--frames');
const {chromium}=require(playwrightModule);
const source=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(source,'../..');
const library=JSON.parse(await readFile(path.join(source,'asset-library.json'),'utf8'));
const output=path.join(root,library.review_directory);
const errors=[];
const browser=await chromium.launch({headless:true,...(browserExecutable?{executablePath:browserExecutable}:{})});
try {
  const page=await browser.newPage({viewport:{width:1080,height:1920},deviceScaleFactor:1});
  page.on('pageerror',error=>errors.push(error.message));
  await page.route(/^https?:/,route=>route.abort());
  await page.goto(pathToFileURL(path.join(output,'review.html')).href+'?export');
  const ready=await page.evaluate(()=>window.rigReady);
  assert.equal(ready.characters,2);assert.equal(ready.environments,2);
  const checks=await page.evaluate(()=>{
    const api=window.rigPreview,library=window.rigData.library;
    let combinations=0,mouthChecks=0;
    for(const environment of Object.keys(library.environments)) {
      api.setScene(environment);
      for(const alex of Object.keys(library.characters.alex.outfits))for(const lea of Object.keys(library.characters.lea.outfits)){
        api.setOutfit('alex',alex);api.setOutfit('lea',lea);
        const heads=[...document.querySelectorAll('[data-head]')].map(el=>el.dataset.head);
        if(heads.join(',')!=='alex-parts/0,lea-parts/0')throw new Error('Wardrobe replaced character identity');
        combinations++;
      }
      for(const speaker of ['alex','lea'])for(const viseme of ['rest','MBP','E','A','AA','O','U','FV'])for(const blink of [0,1]){
        const poses=api.setTime(2.2,{speaker,viseme,blink});
        for(const [id,pose]of Object.entries(poses)){
          if(pose.mouth!==(id===speaker?viseme:'rest'))throw new Error('Incorrect mouth ownership');
          if(pose.eyes!==(blink?'eyes_closed':'eyes_open'))throw new Error('Blink override failed');
        }
        if(/NaN|Infinity|undefined/.test(document.getElementById('stage-actors').innerHTML))throw new Error('Invalid transform');
        mouthChecks++;
      }
    }
    let captionGroups=0;
    for(let turn=0;turn<window.captionPreview.pages.length;turn++)for(let p=0;p<window.captionPreview.pages[turn].length;p++){
      window.captionPreview.selectTurn(turn,p);
      const french=document.getElementById('french'),english=document.getElementById('english');
      const lines=new Set([...french.querySelectorAll('.word')].map(el=>Math.round(el.getBoundingClientRect().top))).size;
      if(lines>2||english.getBoundingClientRect().height/parseFloat(getComputedStyle(english).lineHeight)>2.01)throw new Error('Caption exceeds two lines');
      captionGroups++;
    }
    api.setScene('bakery');window.captionPreview.reset();api.setTime(2.2,{blink:0});
    return {outfitLocationCombinations:combinations,facialPoseCases:mouthChecks,captionGroups,registrations:api.registrations};
  });
  await page.locator('#frame').screenshot({path:path.join(output,'bakery-preview.png')});
  await page.evaluate(()=>window.rigPreview.setScene('restaurant'));
  await page.locator('#frame').screenshot({path:path.join(output,'restaurant-preview.png')});
  await page.evaluate(()=>{window.rigPreview.setScene('bakery');window.rigPreview.setTime(2.2,{blink:1});});
  await page.locator('#frame').screenshot({path:path.join(output,'blink-preview.png')});
  const original=await readFile(path.join(root,'assets/french-conversation/previews/bakery-20261220-b/bakery-preview.png'));
  const current=await readFile(path.join(output,'bakery-preview.png'));
  const captionPixelDifferences=await page.evaluate(async({a,b})=>{
    const load=async src=>{const img=new Image();img.src=src;await img.decode();const c=document.createElement('canvas');c.width=1080;c.height=1920;const ctx=c.getContext('2d');ctx.drawImage(img,0,0);return ctx.getImageData(0,1140,1080,780).data;};
    const first=await load(a),second=await load(b);let difference=0;
    for(let i=0;i<first.length;i++)if(first[i]!==second[i])difference++;
    return difference;
  },{a:`data:image/png;base64,${original.toString('base64')}`,b:`data:image/png;base64,${current.toString('base64')}`});
  assert.equal(captionPixelDifferences,0,'Approved caption panel changed');
  if(process.argv.includes('--frames')){
    await mkdir(path.join(output,'motion-frames'),{recursive:true});
    for(let frame=0;frame<96;frame++){
      const t=frame/12,speaker=t<4?'lea':'alex',local=t%4;
      await page.evaluate(({t,speaker,local})=>{
        window.captionPreview.selectTurn(speaker==='lea'?2:3);
        const words=[...document.querySelectorAll('#french .word')];
        const index=Math.min(Math.floor(local/.5),words.length-1);
        window.captionPreview.highlight(local>3.6?-1:index);
        window.rigPreview.setTime(t,{speaker,blink:null,viseme:local<.2||local>3.6?'rest':null});
      },{t,speaker,local});
      await page.locator('#frame').screenshot({type:'jpeg',quality:85,path:path.join(output,'motion-frames',String(frame).padStart(4,'0')+'.jpg')});
    }
  }
  await page.setViewportSize({width:390,height:844});
  await page.goto(pathToFileURL(path.join(output,'review.html')).href);
  await page.evaluate(()=>window.rigReady);
  const mobile=await page.evaluate(()=>({width:innerWidth,documentWidth:document.documentElement.scrollWidth}));
  assert.equal(mobile.width,mobile.documentWidth,'Mobile review overflows horizontally');
  assert.deepEqual(errors,[]);
  const imageHashes={};
  for(const atlas of Object.values(library.atlases))imageHashes[atlas.file]=createHash('sha256').update(await readFile(path.join(root,library.library_root,atlas.file))).digest('hex');
  const report={...ready,...checks,captionPixelDifferences,mobile,errors,imageHashes,audio:'not-recorded',mouthTiming:'illustrative-only',workflow:'not-built',imageTool:'built-in imagegen'};
  await writeFile(path.join(output,'verification.json'),JSON.stringify(report,null,2)+'\n');
  await writeFile(path.join(output,'registration.json'),JSON.stringify(checks.registrations,null,2)+'\n');
  console.log(JSON.stringify({...ready,outfitLocationCombinations:checks.outfitLocationCombinations,facialPoseCases:checks.facialPoseCases,captionGroups:checks.captionGroups,captionPixelDifferences,mobile,errors}));
}finally{await browser.close();}
