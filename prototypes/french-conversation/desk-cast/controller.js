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
  function fitTitle(){
    const title=$('topic'),area=title.parentElement;
    if(!area.clientHeight)return;
    const style=getComputedStyle(title);
    const padding=parseFloat(style.paddingTop)+parseFloat(style.paddingBottom);
    const height=area.getBoundingClientRect().height;
    function fits(size){
      title.style.fontSize=size+'px';
      const twoLines=Math.ceil(2*parseFloat(style.lineHeight)+padding);
      return title.getBoundingClientRect().height<=height&&title.offsetHeight<=twoLines&&title.scrollWidth<=title.clientWidth;
    }
    let low=1,high=parseInt(style.fontSize,10);
    if(fits(high))return;
    while(low<high){
      const size=Math.ceil((low+high)/2);
      if(fits(size))low=size;
      else high=size-1;
    }
    title.style.fontSize=low+'px';
  }
  for(const [id,label]of Object.entries(backgrounds))$('desk-background').add(new Option(label,id));
  $('desk-background').onchange=()=>setBackground($('desk-background').value);
  for(const id of ['desk-name-left','desk-name-right'])$(id).onchange=()=>setSpeakerLabels([$('desk-name-left').value.trim()||'Emma',$('desk-name-right').value.trim()||'Lucas']);
  $('desk-auto-names').onchange=()=>{if($('desk-auto-names').checked)setSpeakerLabels(speakerLabels[background],false);};
  $('reset').addEventListener('click',()=>{$('desk-auto-names').checked=true;setBackground('neutral');});
  window.deskCast={setBackground,setSpeakerLabels,setTime(now,options={}){window.htmlCast.stop();return window.htmlCast.setTime(now,{auto:true,...options});},state(){return {background,labels:window.captionPreview.labels(),...window.htmlCast.state()};}};
  setBackground('neutral');window.deskCastReady=Promise.all([window.htmlCastReady,document.fonts.ready.then(fitTitle),...[...document.querySelectorAll('#channel-watermark img')].map(image=>image.decode())]);
})();
