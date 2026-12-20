(() => {
  const {backgrounds,speakerLabels}=window.deskData,$=id=>document.getElementById(id);
  let background='neutral';
  function setSpeakerLabels(labels,manual=true){
    window.captionPreview.setLabels(labels);const current=window.captionPreview.labels();
    $('desk-name-left').value=current[0];$('desk-name-right').value=current[1];
    if(manual)$('desk-auto-names').checked=false;
    return current;
  }
  function setBackground(id){
    if(!Object.hasOwn(backgrounds,id))throw new Error('Unknown desk background');
    background=id;document.querySelector('.desk-background').dataset.background=id;
    $('desk-background').value=id;$('desk-background-status').textContent=backgrounds[id];
    if($('desk-auto-names').checked)setSpeakerLabels(speakerLabels[id],false);
    return background;
  }
  for(const [id,label]of Object.entries(backgrounds))$('desk-background').add(new Option(label,id));
  $('desk-background').onchange=()=>setBackground($('desk-background').value);
  for(const id of ['desk-name-left','desk-name-right'])$(id).onchange=()=>setSpeakerLabels([$('desk-name-left').value.trim()||'Emma',$('desk-name-right').value.trim()||'Lucas']);
  $('desk-auto-names').onchange=()=>{if($('desk-auto-names').checked)setSpeakerLabels(speakerLabels[background],false);};
  $('reset').addEventListener('click',()=>{$('desk-auto-names').checked=true;setBackground('neutral');});
  window.deskCast={setBackground,setSpeakerLabels,setTime(now,options={}){window.htmlCast.stop();return window.htmlCast.setTime(now,{auto:true,...options});},state(){return {background,labels:window.captionPreview.labels(),...window.htmlCast.state()};}};
  setBackground('neutral');window.deskCastReady=Promise.all([window.htmlCastReady,...[...document.querySelectorAll('#channel-watermark img')].map(image=>image.decode())]);
})();
