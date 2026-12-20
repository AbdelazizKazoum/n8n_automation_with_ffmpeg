import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {createHash} from 'node:crypto';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';

const require=createRequire(import.meta.url);
const args=process.argv.slice(2).filter(arg=>arg!=='--frames');
const {chromium}=require(args[0]||'playwright');
const source=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(source,'../../..');
const config=JSON.parse(await readFile(path.join(source,'test-config.json'),'utf8'));
const output=path.join(root,config.review_directory);
const errors=[];
const browser=await chromium.launch({headless:true,...(args[1]?{executablePath:args[1]}:{})});
try{
  const page=await browser.newPage({viewport:{width:1080,height:1920},deviceScaleFactor:1});
  page.on('pageerror',error=>errors.push(error.message));
  await page.route(/^https?:/,route=>route.abort());
  await page.goto(pathToFileURL(path.join(output,'review.html')).href+'?export');
  await page.evaluate(()=>window.bodyReady);
  const result=await page.evaluate(async()=>{
    const {test,manifest,images}=window.bodyData,api=window.connectedBody;
    const parser=new DOMParser(),outlines=[],joints=[],headBounds={};
    async function alpha(file,x,y){
      const image=new Image();image.src=images[file];await image.decode();
      const canvas=document.createElement('canvas');canvas.width=image.naturalWidth;canvas.height=image.naturalHeight;
      const context=canvas.getContext('2d');context.drawImage(image,0,0);
      const [vx,vy,vw,vh]=manifest.files[file].viewBox;
      const px=(x-vx)*canvas.width/vw,py=(y-vy)*canvas.height/vh;
      const rgba=context.getImageData(Math.round(px)-3,Math.round(py)-3,7,7).data;
      let solid=0;for(let i=3;i<rgba.length;i+=4)if(rgba[i]>200)solid++;
      return solid/49;
    }
    async function bounds(file){
      const image=new Image();image.src=images[file];await image.decode();
      const canvas=document.createElement('canvas');canvas.width=image.naturalWidth;canvas.height=image.naturalHeight;
      const context=canvas.getContext('2d');context.drawImage(image,0,0);
      const rgba=context.getImageData(0,0,canvas.width,canvas.height).data;
      let left=canvas.width,right=0,top=canvas.height,bottom=0;
      for(let y=0;y<canvas.height;y++)for(let x=0;x<canvas.width;x++)if(rgba[(y*canvas.width+x)*4+3]>8){left=Math.min(left,x);right=Math.max(right,x);top=Math.min(top,y);bottom=Math.max(bottom,y);}
      return {left,right,top,bottom};
    }
    const stageRect=document.getElementById('body-stage').getBoundingClientRect(),panelRect=document.getElementById('panel').getBoundingClientRect(),textRect=document.getElementById('content').getBoundingClientRect();
    if(stageRect.left!==panelRect.left||stageRect.right!==panelRect.right||stageRect.bottom!==panelRect.top)throw new Error('Scene and caption panel do not share their edges');
    if(test.left_origin[0]!==textRect.left||test.right_origin[0]!==textRect.right)throw new Error('Cast is not aligned to caption text guides');
    for(const character of test.characters){
      const data=manifest.characters[character.id];
      headBounds[character.id]=await bounds(data.head);
      for(const [outfit,layers]of Object.entries(data.outfits)){
        const text=await (await fetch(images[layers.body])).text();
        const dom=parser.parseFromString(text,'image/svg+xml');
        const outline=dom.querySelector('[data-part="torso-outline"]')?.getAttribute('d');
        if(!outline)throw new Error('Missing shared garment outline');
        outlines.push(outline);
        const neckBody=await alpha(layers.body,244,375);
        const neckHead=await alpha(data.head,244,375);
        const elbowBody=await alpha(layers.body,38,680);
        const elbowArm=await alpha(layers.arm,38,680);
        const elbowOpen=await alpha(layers.open,38,680);
        if(Math.min(neckBody,neckHead,elbowBody,elbowArm,elbowOpen)<.9)throw new Error(`Uncovered attachment point in ${character.id}/${outfit}`);
        joints.push({character:character.id,outfit,neckBody,neckHead,elbowBody,elbowArm,elbowOpen});
      }
    }
    if(new Set(outlines).size!==1)throw new Error('Outfits changed shared body proportions');
    let combinations=0,poseCases=0,captionGroups=0;
    for(const place of Object.keys(test.scenes)){
      api.scene(place);
      for(const a of ['casual','teacher','police'])for(const b of ['casual','teacher','police']){
        api.setOutfit('ines',a);api.setOutfit('adam',b);
        const heads=[...document.querySelectorAll('[data-head]')].map(el=>el.dataset.head).join(',');
        if(heads!=='ines/head.svg,adam/head.svg')throw new Error('Clothing changed identity');
        combinations++;
      }
      for(const index of test.scenes[place].turns){
        const pages=window.captionPreview.pages[index];
        for(let p=0;p<pages.length;p++){
          window.captionPreview.selectTurn(index,p);api.render();
          const french=document.getElementById('french'),english=document.getElementById('english');
          const words=[...french.querySelectorAll('.word')];
          const lines=new Set(words.map(word=>Math.round(word.getBoundingClientRect().top))).size;
          if(lines>2||english.getBoundingClientRect().height/parseFloat(getComputedStyle(english).lineHeight)>2.01)throw new Error('Caption exceeds two lines');
          for(let i=1;i<words.length;i++)if(/^[!?;:,]$/u.test(words[i].textContent)&&Math.abs(words[i].getBoundingClientRect().top-words[i-1].getBoundingClientRect().top)>1)throw new Error('Dangling punctuation');
          captionGroups++;
        }
        for(const t of [.1,1,2.4,3.9])for(const large of [false,true])for(const mouth of ['rest','shut','teeth','round','hush','wide','soft','narrow','open','smile']){
          const poses=api.setTime(t,{large,mouth});
          for(const [i,node]of [...document.querySelectorAll('[data-character]')].entries()){
            if(node.dataset.mouth!==(poses[i].active?mouth:'rest'))throw new Error('Listener mouth ownership failed');
            if(Math.abs(poses[i].armAngle)>24.01||Math.abs(poses[i].headAngle)>6)throw new Error('Test movement exceeded limits');
            const character=test.characters[i],box=headBounds[character.id],origin=i?test.right_origin:test.left_origin,pose=poses[i];
            const rotate=([x,y],angle,cx,cy)=>{const a=angle*Math.PI/180;return [cx+(x-cx)*Math.cos(a)-(y-cy)*Math.sin(a),cy+(x-cx)*Math.sin(a)+(y-cy)*Math.cos(a)];};
            for(const point of [[box.left,box.top],[box.right,box.top],[box.left,box.bottom],[box.right,box.bottom]]){
              let p=rotate(point,-pose.headAngle,244,375);p=[p[0]+pose.headX*.45,p[1]+pose.headY*.45];p=rotate(p,pose.shoulderAngle,244,520);
              const worldX=origin[0]+(character.mirrored?-1:1)*test.scale*p[0],worldY=origin[1]+test.scale*(p[1]+pose.bodyY);
              if(worldX<test.guides.left-5||worldX>test.guides.right+5||worldY<260||worldY>test.guides.sceneBottom)throw new Error('Head is cropped or outside caption alignment guides');
            }
          }
          if(/NaN|Infinity|undefined/.test(document.getElementById('native-people').innerHTML))throw new Error('Invalid transform');
          poseCases++;
        }
      }
    }
    return {joints,identicalBodyOutline:true,clothingSceneCombinations:combinations,poseCases,captionGroups,assets:Object.keys(manifest.files).length,alignment:{left:test.guides.left,right:test.guides.right,sceneBottom:stageRect.bottom,panelTop:panelRect.top},headBounds,restHandY:manifest.rest_hand_y};
  });
  for(const scene of ['casual','teacher','police']){
    await page.evaluate(scene=>{window.connectedBody.scene(scene);window.connectedBody.setTime(2.4,{auto:true,large:false});},scene);
    await page.locator('#frame').screenshot({path:path.join(output,scene+'-preview.png')});
  }
  await page.evaluate(()=>{window.connectedBody.scene('police');window.connectedBody.setTime(1.3,{auto:true,large:true});});
  await page.locator('#frame').screenshot({path:path.join(output,'stress-preview.png')});
  if(process.argv.includes('--frames')){
    await mkdir(path.join(output,'motion-frames'),{recursive:true});
    for(let frame=0;frame<288;frame++){
      const time=frame/12,scene=['casual','teacher','police'][Math.floor(time/8)],local=time%8;
      await page.evaluate(({scene,local})=>{
        const api=window.connectedBody;if(api.state().place!==scene)api.scene(scene);
        // Each eight-second scene holds two turns at the normal motion rate.
        api.setTime(local,{auto:true,large:false});
      },{scene,local});
      await page.locator('#frame').screenshot({type:'jpeg',quality:90,path:path.join(output,'motion-frames',String(frame).padStart(4,'0')+'.jpg')});
    }
  }
  await page.setViewportSize({width:390,height:844});
  await page.goto(pathToFileURL(path.join(output,'review.html')).href);
  await page.evaluate(()=>window.bodyReady);
  const mobile=await page.evaluate(()=>({width:innerWidth,documentWidth:document.documentElement.scrollWidth}));
  assert.equal(mobile.width,mobile.documentWidth);assert.deepEqual(errors,[]);
  const sourceHashes={},podcastHashes={};
  for(const filename of ['reels_art.py','export.py'])sourceHashes[filename]=createHash('sha256').update(await readFile(path.join(source,filename))).digest('hex');
  for(const filename of ['hosts.py','wardrobe.py','performance.py'])podcastHashes[filename]=createHash('sha256').update(await readFile(path.join(root,'video-editor-service/studio',filename))).digest('hex');
  const exported=JSON.parse(await readFile(path.join(root,config.library_root,'manifest.json'),'utf8'));
  assert.deepEqual(sourceHashes,exported.source_hashes,'Reels source changed after export');
  assert.deepEqual(podcastHashes,exported.podcast_hashes,'Podcast source changed during development');
  let referenceComparison='not available';
  try{
    const podcastReference=JSON.parse(await readFile(path.join(root,'assets/french-conversation/library/v2-native/manifest.json'),'utf8'));
    const referenceHeads=new Set(Object.values(podcastReference.characters).map(character=>podcastReference.files[character.head].sha256));
    for(const character of Object.values(exported.characters))assert(!referenceHeads.has(exported.files[character.head].sha256),'Reels character reused a podcast portrait');
    referenceComparison='distinct from both podcast reference portraits';
  }catch(error){if(error.code!=='ENOENT')throw error;}
  const report={...result,mobile,errors,sourceHashes,podcastHashes,referenceComparison,captionDesign:'approved template and font sizes retained; cast aligned to shared text guides',audio:'not-recorded',mouthTiming:'illustrative',productionChanges:false};
  await writeFile(path.join(output,'verification.json'),JSON.stringify(report,null,2)+'\n');
  console.log(JSON.stringify({...result,joints:`${result.joints.length} outfit/character combinations covered at neck and elbow`,mobile,errors}));
}finally{await browser.close();}
