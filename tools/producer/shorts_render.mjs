// Deterministic rendering of the approved HTML cast, using the actual recording clock.
import {createRequire} from 'node:module';
import {readFile,writeFile,rename,unlink} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {spawn} from 'node:child_process';
import {once} from 'node:events';
import {pathToFileURL} from 'node:url';
import path from 'node:path';

const require=createRequire(import.meta.url),{chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright');
const [mode,directory]=process.argv.slice(2),folder=path.resolve(directory);
if(!['preflight','render'].includes(mode))throw Error('Choose preflight or render');
const errors=[];
let browser,encoder;
async function writeJSON(name,data){const file=path.join(folder,name);await writeFile(file+'.tmp',JSON.stringify(data,null,2)+'\n');await rename(file+'.tmp',file);}
async function open(){
  const page=await browser.newPage({viewport:{width:1080,height:1920},deviceScaleFactor:1});
  page.on('pageerror',error=>errors.push(error.message));
  await page.route(/^https?:/,route=>route.abort());
  await page.goto(pathToFileURL(path.join(folder,'review.html')).href+'?export');
  if(errors.length)throw Error(errors[0]);
  await page.evaluate(()=>window.recordedCastReady||window.deskCastReady);
  await page.evaluate(()=>document.fonts.ready);
  await page.evaluate(async()=>{const image=document.getElementById('custom-background');if(image)await image.decode();});
  if(errors.length)throw Error(errors[0]);
  return page;
}
try{
  browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox','--disable-dev-shm-usage']});
  const page=await open();
  const captions=await page.evaluate(()=>{
    const api=window.captionPreview;
    const arabic=document.getElementById('panel').classList.contains('has-arabic');
    const bottomLimit=arabic?1716:1672;
    let pages=0;
    for(let i=0;i<api.pages.length;i++)for(let p=0;p<api.pages[i].length;p++){
      api.selectTurn(i,p);
      const rows=[...document.querySelectorAll('.dialogue-row:not([hidden])')];
      if(rows.length!==(i+1<api.pages.length?2:1)||Number(rows[0].dataset.turnIndex)!==i||(rows[1]&&Number(rows[1].dataset.turnIndex)!==i+1))throw Error('Dialogue cards are out of order');
      for(const row of rows){
        const box=row.getBoundingClientRect(),fr=row.querySelector('.dialogue-fr'),en=row.querySelector('.dialogue-en'),ar=row.querySelector('.dialogue-ar');
        const lines=new Set([...fr.querySelectorAll('.word')].map(w=>Math.round(w.getBoundingClientRect().top))).size;
        if(lines>2||box.bottom>bottomLimit||[fr,en,ar].filter(Boolean).some(
          element=>element.getBoundingClientRect().bottom>box.bottom-10||element.scrollWidth>element.clientWidth
        ))throw Error(`Turn ${i+1}: caption exceeds the reading area`);
        const caption=api.pages[Number(row.dataset.turnIndex)][Number(row.dataset.pageIndex)];
        if(fr.textContent.trim().replace(/\s+/gu,' ')!==caption.fr.trim().replace(/\s+/gu,' '))throw Error('Caption text changed');
        if(en.textContent!==caption.en||(arabic&&(ar.textContent!==caption.ar||getComputedStyle(ar).direction!=='rtl')))throw Error('Caption translation changed');
      }
      pages++;
    }
    const img=document.querySelector('#channel-watermark img');
    if(!img?.complete||!img.naturalWidth)throw Error('Channel watermark is missing');
    const title=document.getElementById('topic'),style=getComputedStyle(title);
    const heading=title.getBoundingClientRect(),area=title.parentElement.getBoundingClientRect();
    const logo=img.parentElement.getBoundingClientRect();
    const textHeight=title.clientHeight-parseFloat(style.paddingTop)-parseFloat(style.paddingBottom);
    if(title.textContent!==window.previewData.config.topic_label||
      heading.bottom>area.bottom||heading.right>logo.left||title.scrollWidth>title.clientWidth||
      textHeight>Math.ceil(2*parseFloat(style.lineHeight)))throw Error('Episode title does not fit the header');
    return {captionPages:pages,turns:api.pages.length,captionFit:'passed',titleFit:'passed',watermark:'passed',
      captionLanguages:arabic?['fr','en','ar']:['fr','en']};
  });
  await writeJSON('caption-verification.json',captions);
  if(mode==='render'){
    const timeline=JSON.parse(await readFile(path.join(folder,'timeline.json'),'utf8'));
    const audioHash=createHash('sha256').update(await readFile(path.join(folder,'dialogue.wav'))).digest('hex');
    if(audioHash!==timeline.audioSha256)throw Error('Recording hash differs from alignment');
    const timing=await page.evaluate(()=>{
      const {timeline}=window.recordedData,api=window.recordedCast;
      const samples=[0,timeline.duration,...timeline.turns.flatMap(t=>[t.start,...t.words.map(w=>(w.start+w.end)/2)])];
      const quiet=timeline.rms.map((r,i)=>r<.003?i/timeline.envelopeHz:-1).filter(t=>t>=0).filter((_,i)=>i%10===0);
      let spokenWords=0,mouthFrames=0;
      for(const time of [...samples,...quiet]){
        const state=api.setTime(time),turn=timeline.turns[state.index];
        for(const node of document.querySelectorAll('.css-character')){
          const expected=node.dataset.character===turn.speaker?state.opening:0;
          if(Math.abs(Number(node.dataset.opening)-expected)>.000001)throw Error('Incorrect speaker mouth ownership');
        }
        const active=[...document.querySelectorAll('.dialogue-fr .word.active')];
        if(state.word){if(active.length!==1||active[0].textContent!==state.word.text)throw Error('Highlight differs from measured word');spokenWords++;}
        else if(active.length)throw Error('A pause retains a highlighted word');
        if(state.level<.006&&state.opening!==0)throw Error('Mouth moves in silence');
        if(state.opening>.04)mouthFrames++;
      }
      if(!mouthFrames)throw Error('No measured mouth motion');
      return {sampledFrames:samples.length+quiet.length,spokenWords,mouthFrames,quietFrames:quiet.length,speakerChanges:timeline.turns.length-1};
    });
    const fps=timeline.fps,frames=Math.ceil(timeline.duration*fps),video=path.join(folder,'video.part.mp4');
    await unlink(video).catch(error=>{if(error.code!=='ENOENT')throw error;});
    encoder=spawn('ffmpeg',['-hide_banner','-loglevel','error','-y','-f','image2pipe','-vcodec','mjpeg','-framerate',String(fps),'-i','pipe:0',
      '-i',path.join(folder,'dialogue.wav'),'-map','0:v:0','-map','1:a:0','-c:v','libx264','-threads','2','-preset','veryfast','-crf','18',
      '-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-ar','48000','-shortest','-movflags','+faststart',video],{stdio:['pipe','ignore','pipe']});
    let encoderError='';encoder.stderr.on('data',chunk=>encoderError=(encoderError+chunk).slice(-1000));
    encoder.stdin.on('error',()=>{});
    const finished=new Promise((resolve,reject)=>{encoder.once('error',reject);encoder.once('exit',code=>code===0?resolve():reject(Error('Video encoding failed')));});
    finished.catch(()=>{});
    const workers=[page,await open()];
    for(let start=0;start<frames;start+=workers.length){
      const buffers=await Promise.all(workers.map(async(capture,offset)=>{
        const frame=start+offset;if(frame>=frames)return null;
        await capture.evaluate(time=>window.recordedCast.setTime(time),frame/fps);
        return capture.locator('#frame').screenshot({type:'jpeg',quality:92});
      }));
      for(const buffer of buffers.filter(Boolean))if(!encoder.stdin.write(buffer))await Promise.race([once(encoder.stdin,'drain'),finished.then(()=>{throw Error('Encoder ended before the last frame');})]);
      if(start===Math.floor(frames*.1/2)*2)await writeFile(path.join(folder,'thumbnail.jpg'),buffers[0]);
      if(start%48===0)await writeJSON('render-progress.json',{frame:Math.min(start+2,frames),frames,percent:Math.round((start+2)/frames*100)});
    }
    encoder.stdin.end();await finished;
    await rename(video,path.join(folder,'video.mp4'));
    await writeJSON('render-progress.json',{frame:frames,frames,percent:100});
    await writeJSON('verification.json',{...captions,...timing,capturedFrames:frames,width:1080,height:1920,fps,
      recordingSeconds:timeline.duration,audioSha256:audioHash,audioSpeedChanged:false,
      alignmentMatch:timeline.alignmentMatch,phonemeAccurate:false,mouthMode:timeline.mouthMode,errors});
  }
  if(errors.length)throw Error(errors[0]);
  await writeJSON('local-validation.json',{status:'passed',stage:mode});
  console.log(JSON.stringify({status:'passed',stage:mode,...captions}));
}catch(error){
  // This report contains local visual validation only; no HTTP response or environment values.
  await writeJSON('local-validation.json',{status:'error',stage:mode,error:String(error.message).slice(0,220)});
  encoder?.kill('SIGTERM');process.exitCode=1;
}finally{await browser?.close();}
