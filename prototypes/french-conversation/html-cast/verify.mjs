import {createRequire} from 'node:module';
import {readFile,writeFile,mkdir} from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';

const require=createRequire(import.meta.url),{chromium}=require(process.argv[2]||'playwright');
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../../..');
const output=path.join(root,'assets/french-conversation/previews/html-css-cast-20261220-c'),errors=[];
const browser=await chromium.launch({headless:true,...(process.argv[3]?{executablePath:process.argv[3]}:{})});
try{
  const page=await browser.newPage({viewport:{width:1080,height:1920},deviceScaleFactor:1});
  page.on('pageerror',error=>errors.push(error.message));await page.route(/^https?:/,route=>route.abort());
  await page.goto(pathToFileURL(path.join(output,'review.html')).href+'?export');await page.evaluate(()=>window.htmlCastReady);
  const result=await page.evaluate(()=>{
    const api=window.htmlCast,{fixture}=window.cssCastData;
    if(document.querySelectorAll('.css-character img,.css-character image,.css-character canvas').length)throw new Error('Characters must be live HTML/CSS/SVG, not raster plates');
    if(document.querySelector('.css-character .trousers,.css-character .belt'))throw new Error('Upper-body cast must not include legs or a belt');
    const ids=Object.keys(window.cssCastData.cast);
    const paintBounds=element=>{const box=element.getBBox(),matrix=element.getScreenCTM(),points=[[box.x,box.y],[box.x+box.width,box.y],[box.x,box.y+box.height],[box.x+box.width,box.y+box.height]].map(([x,y])=>new DOMPoint(x,y).matrixTransform(matrix));return {left:Math.min(...points.map(p=>p.x)),right:Math.max(...points.map(p=>p.x)),top:Math.min(...points.map(p=>p.y)),bottom:Math.max(...points.map(p=>p.y))};};
    let combinations=0,poseCases=0,centerlineSamples=0,maxWristGap=0,minCharacterGap=Infinity,captionGroups=0;
    function checkBodies(poses){
      const castBounds=[];
      for(const [i,node]of [...document.querySelectorAll('.css-character')].entries()){
        if(node.querySelectorAll('.head,.torso').length!==2||node.querySelectorAll('.complete-arm').length!==3)throw new Error('Missing complete character parts');
        for(const side of ['near','far']){
          const arm=poses[i][side],path=node.querySelector(`.arm-back.${side} .sleeve-shape`);
          if((path.getAttribute('d').match(/M/g)||[]).length!==1||/NaN|Infinity/.test(path.getAttribute('d')))throw new Error('Sleeve must be one finite connected outline');
          if(!node.querySelector('.body-outline').isPointInFill(new DOMPoint(...arm.shoulder)))throw new Error('Shoulder does not overlap the torso');
          for(const [a,b]of [[arm.shoulder,arm.elbow],[arm.elbow,arm.wrist]])for(let step=0;step<=12;step++){
            const point=new DOMPoint(a[0]+(b[0]-a[0])*step/12,a[1]+(b[1]-a[1])*step/12);
            if(!path.isPointInFill(point))throw new Error('Unpainted gap along sleeve from shoulder to wrist');centerlineSamples++;
          }
          for(const svg of node.querySelectorAll(`.complete-arm.${side}`)){
            const matrix=svg.querySelector('.wrist-assembly').transform.baseVal.consolidate().matrix,gap=Math.hypot(matrix.e-arm.wrist[0],matrix.f-arm.wrist[1]);maxWristGap=Math.max(maxWristGap,gap);if(gap>.002)throw new Error('Cuff/hand detached from sleeve');
          }
        }
        const head=paintBounds(node.querySelector('.portrait-svg'));if(head.left<48||head.right>932||head.top<250||head.bottom>1140)throw new Error('Portrait is cropped or overlaps captions');
        if(paintBounds(node.querySelector('.body-outline')).bottom<=1140)throw new Error('Garment hem must stay below the upper-body crop');
        const ink=[...node.querySelectorAll('.portrait-svg,.body-outline,.arm-back .sleeve-shape,.arm-front .wrist-assembly,.arm-back.far .wrist-assembly')].map(paintBounds);
        castBounds.push({left:Math.min(...ink.map(b=>b.left)),right:Math.max(...ink.map(b=>b.right))});
      }
      const gap=castBounds[1].left-castBounds[0].right;minCharacterGap=Math.min(minCharacterGap,gap);if(gap<90)throw new Error('Characters need at least 90px clear space between silhouettes');
    }
    for(const place of Object.keys(fixture.scenes)){
      api.scene(place);
      for(const a of ['casual','teacher','police'])for(const b of ['casual','teacher','police']){api.setOutfit(ids[0],a);api.setOutfit(ids[1],b);for(const t of [1.6,5.6])checkBodies(api.setTime(t,{auto:true,stress:true}));combinations++;}
      for(const index of fixture.scenes[place].turns){
        for(let p=0;p<window.captionPreview.pages[index].length;p++){
          window.captionPreview.selectTurn(index,p);api.render();
          const words=[...document.querySelectorAll('#french .word')],en=document.getElementById('english');
          if(new Set(words.map(word=>Math.round(word.getBoundingClientRect().top))).size>2||en.getBoundingClientRect().height/parseFloat(getComputedStyle(en).lineHeight)>2.01)throw new Error('Caption overflow');captionGroups++;
        }
        for(const time of [.1,1.3,2.4,3.9])for(const stress of [false,true])for(const mouth of [0,.5,1]){
          const poses=api.setTime(time,{stress,mouth});
          checkBodies(poses);
          for(const [i,node]of [...document.querySelectorAll('.css-character')].entries()){
            if(Number(node.dataset.opening)!==(poses[i].active?mouth:0))throw new Error('Incorrect mouth ownership');
          }
          poseCases++;
        }
      }
    }
    const stage=document.getElementById('css-stage').getBoundingClientRect(),panel=document.getElementById('panel').getBoundingClientRect();
    if(stage.left!==panel.left||stage.right!==panel.right||stage.bottom!==panel.top)throw new Error('Scene/panel mismatch');
    return {characters:ids,framing:'upper-body-only',rasterCharacterAssets:0,clothingSceneCombinations:combinations,poseCases,captionGroups,centerlineSamples,maxWristGap,minCharacterGap,podcastSourceHashes:window.cssCastData.podcastSourceHashes,alignment:{sceneBottom:stage.bottom,panelTop:panel.top}};
  });
  for(const place of ['teacher','police','casual']){
    await page.evaluate(place=>{window.htmlCast.scene(place);window.htmlCast.setTime(2.4,{auto:true});},place);
    await page.locator('#frame').screenshot({path:path.join(output,place+'-preview.png')});
  }
  await page.evaluate(()=>{window.htmlCast.scene('teacher');window.htmlCast.setTime(1.6,{auto:true,stress:true});});
  await page.locator('#frame').screenshot({path:path.join(output,'gesture-preview.png')});
  if(process.argv.includes('--frames')){
    await mkdir(path.join(output,'motion-frames'),{recursive:true});
    for(let frame=0;frame<288;frame++){
      const now=frame/12,place=['casual','teacher','police'][Math.floor(now/8)],time=now%8;
      await page.evaluate(({place,time})=>{if(window.htmlCast.state().place!==place)window.htmlCast.scene(place);window.htmlCast.setTime(time,{auto:true});},{place,time});
      await page.locator('#frame').screenshot({type:'jpeg',quality:90,path:path.join(output,'motion-frames',String(frame).padStart(4,'0')+'.jpg')});
    }
  }
  await page.setViewportSize({width:390,height:844});await page.goto(pathToFileURL(path.join(output,'review.html')).href);await page.evaluate(()=>window.htmlCastReady);
  const mobile=await page.evaluate(()=>({width:innerWidth,documentWidth:document.documentElement.scrollWidth}));assert.equal(mobile.width,mobile.documentWidth);assert.deepEqual(errors,[]);
  for(const [file,hash]of Object.entries(result.podcastSourceHashes))assert.equal(createHash('sha256').update(await readFile(path.join(root,'video-editor-service/studio',file))).digest('hex'),hash);
  const report={...result,mobile,errors,technology:'HTML/CSS rig with original podcast portraits and continuous SVG sleeves',audio:'not-recorded',mouthTiming:'illustrative-only',productionChanges:false};
  await writeFile(path.join(output,'verification.json'),JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report));
}finally{await browser.close();}
