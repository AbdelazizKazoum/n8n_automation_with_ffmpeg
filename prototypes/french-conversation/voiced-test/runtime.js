(() => {
  const data=window.recordedData,$=id=>document.getElementById(id),base=window.htmlCast;
  const audio=document.createElement('audio');audio.id='recorded-audio';audio.preload='auto';audio.src=data.audioUrl;document.body.append(audio);
  document.body.classList.add('recorded');
  for(const id of ['desk-background','desk-background-status','turn','chunk','play','status','css-status','css-place']){const node=$(id);if(node)node.hidden=true;document.querySelector(`label[for="${id}"]`)?.setAttribute('hidden','');}
  document.querySelector('.speaker-label-controls').hidden=true;$('css-stress').closest('label').hidden=true;
  const note=document.createElement('p');note.id='recorded-status';note.setAttribute('role','status');$('css-motion').after(note);
  $('css-motion').textContent='Play French conversation';$('css-time').max=String(data.timeline.duration);$('css-time').value='0';
  document.querySelector('label[for="css-time"]').textContent='Playback position';$('reset').textContent='Back to start';
  let raf=null,lastState=null;
  const clock=time=>Math.floor(time/60)+':'+String(Math.floor(time%60)).padStart(2,'0');
  function render(time){
    const state=recordedStateAt(data,time,window.captionPreview.pages);
    const turn=data.timeline.turns[state.index];
    window.captionPreview.selectTurn(state.index,state.page,state.highlight,{elapsed:state.now-turn.start,duration:turn.end-turn.start});
    const poses=base.setTime(state.now,{context:state.context,level:state.level,mouth:state.opening,round:state.round});
    $('css-time').value=String(state.now);note.textContent=`${data.script.speakers.find(s=>s.id===turn.speaker).label} · ${clock(state.now)} / ${clock(data.timeline.duration)}`;
    lastState={...state,poses};return lastState;
  }
  function stop(){if(raf!==null)cancelAnimationFrame(raf);raf=null;audio.pause();$('css-motion').textContent='Play French conversation';}
  function tick(){render(audio.currentTime);if(!audio.paused&&!audio.ended)raf=requestAnimationFrame(tick);}
  async function play(){base.stop();if(audio.currentTime>=data.timeline.duration-.05)audio.currentTime=0;await audio.play();$('css-motion').textContent='Pause conversation';raf=requestAnimationFrame(tick);}
  $('css-motion').onclick=()=>{if(audio.paused)play().catch(()=>{note.textContent='Use Play to start the conversation.';});else stop();};
  $('css-time').oninput=()=>{stop();audio.currentTime=Number($('css-time').value);render(audio.currentTime);};
  audio.onended=()=>{stop();render(data.timeline.duration);};
  $('reset').addEventListener('click',()=>{stop();audio.currentTime=0;window.deskCast.setBackground(data.script.background);window.deskCast.setSpeakerLabels(data.script.speakers.map(s=>s.label));render(0);});
  window.recordedCast={setTime(time){stop();const state=render(time);audio.currentTime=state.now;return state;},play,stop,state:()=>lastState};
  window.deskCast.setBackground(data.script.background);window.deskCast.setSpeakerLabels(data.script.speakers.map(s=>s.label));render(0);
  const metadata=audio.readyState>=1?Promise.resolve():new Promise((resolve,reject)=>{audio.addEventListener('loadedmetadata',resolve,{once:true});audio.addEventListener('error',()=>reject(new Error('Recording could not be loaded')),{once:true});});
  window.recordedCastReady=Promise.all([window.deskCastReady,metadata,document.fonts.ready]);
})();
