import {bundle} from '@remotion/bundler';
import {openBrowser,renderMedia,renderStill,selectComposition} from '@remotion/renderer';
import {access,readFile,writeFile} from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {pose} from './rig.mjs';

const root=path.dirname(fileURLToPath(import.meta.url));
const out=path.resolve(process.argv[2]);
const stills=process.argv.includes('--stills');
const target=path.join(out,stills?'frame-0.png':'silent.mp4');
if(await access(target).then(()=>true,()=>false))throw Error('Choose a new output directory');
const manifest=JSON.parse(await readFile(path.join(out,'public/manifest.json'),'utf8'));
const began=performance.now();
const serveUrl=await bundle({entryPoint:path.join(root,'Composition.jsx'),publicDir:path.join(out,'public'),
  outDir:path.join(out,stills?'bundle-stills':'bundle'),enableCaching:false});
const browser=await openBrowser('chrome');
const inputProps={manifest};
const composition=await selectComposition({serveUrl,id:'PolishedHosts',inputProps,puppeteerInstance:browser});
const setup=(performance.now()-began)/1000;
if(!stills)await renderMedia({serveUrl,composition,inputProps,outputLocation:target,codec:'h264',
  puppeteerInstance:browser,
  concurrency:3,crf:17,imageFormat:'png',x264Preset:'veryfast',onProgress:({progress})=>{
    if(progress===1)console.log('Polished character render complete');
  }});
const blinkFrames=[0,1].map(host=>manifest.frames.reduce((best,frame,index)=>{
  const p=pose(frame,manifest.scenes[frame.scene],host,manifest.scenes[frame.scene-1]);
  return p.eyeClosed>best.value?{index,value:p.eyeClosed}:best;
},{index:0,value:0}).index);
for(const frame of [...new Set([0,30,65,95,135,185,240,299,...blinkFrames])].filter(f=>f<manifest.durationInFrames)){
  await renderStill({serveUrl,composition,inputProps,frame,output:path.join(out,`frame-${frame}.png`),puppeteerInstance:browser});
}
await browser.close({silent:true});
await writeFile(path.join(out,stills?'stills-timing.json':'render-timing.json'),JSON.stringify({
  engine:'Remotion',version:'4.0.550',fps:30,frames:manifest.durationInFrames,
  setupSeconds:setup,totalSeconds:(performance.now()-began)/1000,concurrency:3},null,2));
console.log('Wrote polished-art proof to',out);
