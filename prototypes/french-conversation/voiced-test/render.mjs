import {createRequire} from 'node:module';
import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';

const require=createRequire(import.meta.url),{chromium}=require(process.argv[2]||'playwright');
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../../..');
const output=path.join(root,'assets/french-conversation/proofs/police-voiced-20261220-a');
const timeline=JSON.parse(await readFile(path.join(output,'timeline.json'),'utf8'));
const browser=await chromium.launch({headless:true,...(process.argv[3]?{executablePath:process.argv[3]}:{})});
const errors=[];
async function open(){const page=await browser.newPage({viewport:{width:1080,height:1920},deviceScaleFactor:1});page.on('pageerror',error=>errors.push(error.message));await page.route(/^https?:/,route=>route.abort());await page.goto(pathToFileURL(path.join(output,'review.html')).href+'?export');await page.evaluate(()=>window.recordedCastReady);return page;}
try{
  const page=await open();
  const checks=await page.evaluate(()=>{
    const {timeline,script}=window.recordedData,api=window.recordedCast;
    const samples=[0,timeline.duration,...timeline.turns.flatMap(turn=>[turn.start,...turn.words.map(w=>(w.start+w.end)/2)])];
    const quiet=timeline.rms.map((rms,i)=>rms<.003?i/timeline.envelopeHz:-1).filter(t=>t>=0).filter((_,i)=>i%5===0);
    let mouthFrames=0,highlightedWords=0;
    for(const time of [...samples,...quiet]){
      const state=api.setTime(time),turn=timeline.turns[state.index];
      const nodes=[...document.querySelectorAll('.css-character')];
      for(const node of nodes){const expected=node.dataset.character===turn.speaker?state.opening:0;if(Math.abs(Number(node.dataset.opening)-expected)>.000001)throw Error('Incorrect speaker mouth');}
      if(state.level<.006&&nodes.some(node=>Number(node.dataset.opening)!==0))throw Error('Mouth moves in silence');
      if(state.opening>.04)mouthFrames++;
      const highlights=[...document.querySelectorAll('.dialogue-fr .word.active')];
      if(state.word){if(highlights.length!==1||highlights[0].textContent!==state.word.text)throw Error('Word highlight differs from recording');highlightedWords++;}
      else if(highlights.length)throw Error('Highlight remains in a pause');
      const rows=[...document.querySelectorAll('.dialogue-row:not([hidden])')];
      if(!rows.some(row=>row.dataset.active==='true'))throw Error('Missing current dialogue');
      const readingArea=document.getElementById('dialogue-list').getBoundingClientRect();
      for(const row of rows){const bounds=row.getBoundingClientRect(),en=row.querySelector('.dialogue-en'),fr=row.querySelector('.dialogue-fr'),lines=new Set([...fr.querySelectorAll('.word')].map(word=>Math.round(word.getBoundingClientRect().top))).size;
        if(lines>2||en.getBoundingClientRect().bottom>bounds.bottom-10||Math.min(readingArea.bottom,bounds.bottom)>1672)throw Error('Recorded caption overflow');
        const caption=window.captionPreview.pages[Number(row.dataset.turnIndex)][Number(row.dataset.pageIndex)];
        if(fr.textContent.trim().replace(/\s+/gu,' ')!==caption.fr.trim().replace(/\s+/gu,' '))throw Error('Caption text changed');
      }
      if(document.getElementById('speaker').textContent!==script.speakers.find(s=>s.id===turn.speaker).label)throw Error('Incorrect role name');
    }
    if(mouthFrames<15)throw Error('No useful audio-driven mouth movement');
    return {sampledFrames:samples.length+quiet.length,mouthFrames,highlightedWords,turns:timeline.turns.length,speakerChanges:timeline.turns.length-1,quietFrames:quiet.length};
  });
  for(const [i,turn]of timeline.turns.entries())if([0,1,4,9].includes(i)){await page.evaluate(t=>window.recordedCast.setTime(t),(turn.words[0].start+turn.words[0].end)/2);await page.locator('#frame').screenshot({path:path.join(output,`turn-${i+1}-preview.png`)});}
  // The review player must advance the same recording clock, not a demo timer.
  await page.goto(pathToFileURL(path.join(output,'review.html')).href);await page.evaluate(()=>window.recordedCastReady);await page.evaluate(()=>{document.getElementById('recorded-audio').muted=true;});
  await page.locator('#css-motion').click();await page.waitForFunction(()=>document.getElementById('recorded-audio').currentTime>.2,{timeout:5000});await page.locator('#css-motion').click();
  assert.equal(await page.evaluate(()=>document.getElementById('recorded-audio').paused),true);
  const pageInfo=await page.evaluate(()=>({audioSeconds:document.getElementById('recorded-audio').duration,wordPages:window.captionPreview.pages.map(p=>p.length)}));
  assert.ok(Math.abs(pageInfo.audioSeconds-timeline.duration)<.001);
  if(process.argv.includes('--frames')){
    const frames=Math.ceil(timeline.duration*timeline.fps);await mkdir(path.join(output,'frames'),{recursive:true});
    await Promise.all([0,1].map(async worker=>{
      const capture=await open();
      for(let frame=worker;frame<frames;frame+=2){await capture.evaluate(time=>window.recordedCast.setTime(time),frame/timeline.fps);await capture.locator('#frame').screenshot({type:'jpeg',quality:92,path:path.join(output,'frames',String(frame).padStart(5,'0')+'.jpg')});}
      await capture.close();
    }));
    checks.capturedFrames=frames;
  }
  assert.deepEqual(errors,[]);
  const audioHash=createHash('sha256').update(await readFile(path.join(output,'dialogue.wav'))).digest('hex');assert.equal(audioHash,timeline.audioSha256);
  const report={...checks,...pageInfo,width:1080,height:1920,fps:24,recordingSeconds:timeline.duration,audioSha256:audioHash,audioSpeedChanged:false,alignmentMatch:timeline.alignmentMatch,captionSource:'actual local Whisper timings',mouthMode:timeline.mouthMode,phonemeAccurate:false,interactiveAudioPlayback:'passed',errors};
  await writeFile(path.join(output,'verification.json'),JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report));
}finally{await browser.close();}
