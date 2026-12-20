import {createRequire} from 'node:module';
import {readFile,writeFile} from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';

const require=createRequire(import.meta.url),{chromium}=require(process.argv[2]||'playwright');
const source=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(source,'../../..');
const settings=JSON.parse(await readFile(path.join(source,'config.json'),'utf8'));
const output=path.join(root,settings.preview_directory),errors=[];
const browser=await chromium.launch({headless:true,...(process.argv[3]?{executablePath:process.argv[3]}:{})});
try{
  const page=await browser.newPage({viewport:{width:1080,height:1920},deviceScaleFactor:1});
  page.on('pageerror',error=>errors.push(error.message));
  await page.route(/^https?:/,route=>route.abort());
  await page.goto(pathToFileURL(path.join(output,'review.html')).href+'?export');
  const decoded=await page.evaluate(()=>window.illustratedReady);
  const checks=await page.evaluate(()=>{
    const api=window.illustratedReview,{test,settings}=window.illustratedData;
    let combinations=0,captionGroups=0;
    for(const scene of Object.keys(test.scenes)){
      api.setScene(scene);
      for(const a of settings.outfits)for(const b of settings.outfits){
        api.setOutfit('ines',a);api.setOutfit('adam',b);
        if(document.querySelectorAll('#art-stage [data-character]').length!==2)throw new Error('Incomplete cast');
        for(const node of document.querySelectorAll('#art-stage [data-character]')){
          // Nested SVG getBoundingClientRect can include unclipped image extents;
          // verify the declared clipping viewport, which is the actual artwork slot.
          const x=Number(node.getAttribute('x')),y=Number(node.getAttribute('y'));
          const r={left:x,right:x+Number(node.getAttribute('width')),top:y,bottom:y+Number(node.getAttribute('height'))};
          if(r.left<72||r.right>908||r.top<290||r.bottom<1140)throw new Error('Artwork is outside caption guides or floats above the panel');
          if(node.getAttribute('overflow')!=='hidden')throw new Error('Artwork slot must clip source-image margins');
        }
        combinations++;
      }
      for(const index of test.scenes[scene].turns)for(let p=0;p<window.captionPreview.pages[index].length;p++){
        window.captionPreview.selectTurn(index,p);api.render();
        const words=[...document.querySelectorAll('#french .word')],en=document.getElementById('english');
        const lines=new Set(words.map(word=>Math.round(word.getBoundingClientRect().top))).size;
        if(lines>2||en.getBoundingClientRect().height/parseFloat(getComputedStyle(en).lineHeight)>2.01)throw new Error('Caption exceeds line budget');
        captionGroups++;
      }
    }
    const stage=document.getElementById('art-stage').getBoundingClientRect(),panel=document.getElementById('panel').getBoundingClientRect();
    if(stage.left!==panel.left||stage.right!==panel.right||stage.bottom!==panel.top)throw new Error('Scene and panel are misaligned');
    return {clothingSceneCombinations:combinations,captionGroups,alignment:{left:stage.left,right:stage.right,sceneBottom:stage.bottom,panelTop:panel.top}};
  });
  for(const scene of ['teacher','police','casual']){
    await page.evaluate(scene=>{window.illustratedReview.setScene(scene);window.captionPreview.highlight(0);},scene);
    await page.locator('#frame').screenshot({path:path.join(output,scene+'-preview.png')});
  }
  await page.setViewportSize({width:1500,height:1700});
  await page.goto(pathToFileURL(path.join(output,'wardrobe.html')).href);
  await page.evaluate(()=>Promise.all([...document.images].map(image=>image.decode())));
  await page.screenshot({path:path.join(output,'wardrobe-preview.png'),fullPage:true});
  await page.setViewportSize({width:390,height:844});
  await page.goto(pathToFileURL(path.join(output,'review.html')).href);
  await page.evaluate(()=>window.illustratedReady);
  const mobile=await page.evaluate(()=>({width:innerWidth,documentWidth:document.documentElement.scrollWidth}));
  assert.equal(mobile.width,mobile.documentWidth);assert.equal(decoded.illustrations,6);assert.deepEqual(errors,[]);
  const report={...decoded,...checks,mobile,errors,artworkStatus:'awaiting visual review',animationLayers:'not separated',audio:'not recorded',tool:'built-in imagegen',productionChanges:false};
  await writeFile(path.join(output,'verification.json'),JSON.stringify(report,null,2)+'\n');
  console.log(JSON.stringify({illustrations:6,...checks,mobile,errors,scope:'Technical image/layout checks only; visual art approval and rigging remain pending.'}));
}finally{await browser.close();}
