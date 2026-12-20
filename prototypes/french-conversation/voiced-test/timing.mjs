// Absolute recording time drives captions, speaker ownership and mouth activity.
function sample(values,time,hz){const at=Math.min(values.length-1,Math.max(0,time*hz)),index=Math.floor(at);return values[index]+((values[index+1]??values[index])-values[index])*(at-index);}

export function recordedStateAt(recording,time,pages){
  if(!Number.isFinite(time)||time<0)throw new Error('Invalid recording time');
  const {timeline,script}=recording,now=Math.min(time,timeline.duration);
  let index=timeline.turns.findIndex(turn=>now>=turn.start&&now<turn.end);
  if(index<0)index=now>=timeline.duration?timeline.turns.length-1:0;
  const turn=timeline.turns[index],word=turn.words.find(word=>now>=word.start&&now<word.end);
  const previousWord=[...turn.words].reverse().find(word=>word.start<=now)??turn.words[0];
  let tokenStart=0;
  const ranges=pages[index].map(page=>{const start=tokenStart;tokenStart+=page.fr.trim().split(/\s+/u).length;return {start,end:tokenStart};});
  const token=(word??previousWord).tokenIndex;
  const page=Math.max(0,ranges.findIndex(range=>token>=range.start&&token<range.end));
  const level=sample(timeline.rms,now,timeline.envelopeHz);
  let opening=sample(timeline.openings,now,timeline.envelopeHz);
  const inSpeech=now>=turn.words[0].start-.03&&now<turn.words.at(-1).end+.03&&now<timeline.duration;
  if(!inSpeech||level<.006)opening=0;
  let round=false;
  if(word){
    const text=word.text.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,''),age=now-word.start,fraction=age/Math.max(.025,word.end-word.start);
    if(/^[bmp]/u.test(text)&&age<Math.min(.055,(word.end-word.start)*.18))opening=0;
    round=/(ou|eau|au|[uo])/u.test(text)&&fraction>.3;
  }
  const info=entry=>({start:entry.start,teaching:false,scene:{speaker:script.speakers.findIndex(s=>s.id===entry.speaker),fr:entry.fr},turn:{start:entry.start,end:entry.end,beats:entry.words.map(word=>word.start)}});
  return {now,index,page,highlight:word?word.tokenIndex-ranges[page].start:-1,word:word??null,
    opening:Math.max(0,Math.min(1,opening)),round,level,context:{info:info(turn),previous:index?info(timeline.turns[index-1]):null}};
}
