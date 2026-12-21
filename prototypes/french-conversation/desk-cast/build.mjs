import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {execFileSync} from 'node:child_process';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {CAST,characterMarkup} from '../html-cast/characters.mjs';
import {BACKGROUNDS,SPEAKER_LABELS,backgroundMarkup,deskMarkup} from './artwork.mjs';
import {channelBranding} from '../branding.mjs';
import {podcastRoom,podcastTable,podcastMicrophones,podcastCSS} from './podcast-art.mjs';
import {CHILDREN,childPortrait,childrenCSS} from '../html-cast/child-art.mjs';
import {ADULTS,adultPortrait} from '../html-cast/adult-art.mjs';

const source=path.dirname(fileURLToPath(import.meta.url)),parent=path.dirname(source),root=path.resolve(parent,'../..'),rig=path.join(parent,'html-cast');
const recordedFolder=process.argv.find(argument=>argument.startsWith('--recording='))?.slice('--recording='.length);
const scriptFolder=process.argv.find(argument=>argument.startsWith('--script='))?.slice('--script='.length);
const appearanceFile=process.argv.find(argument=>argument.startsWith('--appearance='))?.slice('--appearance='.length);
const appearance=appearanceFile?JSON.parse(await readFile(path.resolve(root,appearanceFile),'utf8')):{};
const isPodcast=appearance.format==='podcast';
const identities=isPodcast?['emma','lucas']:[appearance.leftCharacter||'emma',appearance.rightCharacter||'lucas'];
if(!identities.every(identity=>Object.hasOwn(CAST,identity)||Object.hasOwn(CHILDREN,identity)||Object.hasOwn(ADULTS,identity)))throw Error('Invalid cast selection');
const cast={emma:CHILDREN[identities[0]]||ADULTS[identities[0]]||CAST[identities[0]],lucas:CHILDREN[identities[1]]||ADULTS[identities[1]]||CAST[identities[1]]};
if(appearance.backgroundImage&&!/^data:image\/jpeg;base64,[A-Za-z0-9+/=]+$/.test(appearance.backgroundImage))throw Error('Invalid background image');
let recording=null;
if(recordedFolder){const folder=path.resolve(root,recordedFolder);recording={script:JSON.parse(await readFile(path.join(folder,'script.json'),'utf8')),timeline:JSON.parse(await readFile(path.join(folder,'timeline.json'),'utf8')),audioUrl:'data:audio/wav;base64,'+(await readFile(path.join(folder,'dialogue.wav'))).toString('base64')};}
const story=recording?.script||(scriptFolder?JSON.parse(await readFile(path.join(path.resolve(root,scriptFolder),'script.json'),'utf8')):null);
const fixture=story?{scenes:{neutral:{title:story.title,outfits:story.outfits||['teacher','casual'],turns:story.turns.map((_,i)=>i),labels:story.speakers.map(s=>s.label)}},dialogue:{level:story.level,turns:story.turns}}:JSON.parse(await readFile(path.join(source,'fixture.json'),'utf8'));
const config=JSON.parse(await readFile(path.join(parent,'preview-config.json'),'utf8'));
const branding=await channelBranding(root);
config.caption_design.preview_turn=1;config.caption_design.preview_word_index=0;
config.caption_design.french_font_px=44;config.caption_design.english_font_px=28;
Object.assign(config.caption_design.highlight,{background:'#b6e1f2',foreground:'#102e4c'});
if(story){config.characters=story.speakers.map(s=>({id:s.id,label_fr:s.label}));config.topic_label=story.title;}
const podcast=JSON.parse(execFileSync('python3',[path.join(rig,'export-podcast.py'),...(isPodcast&&appearance.showHeadphones!==false?['--headphones']:[])],{encoding:'utf8'}));
const [left,,right]=config.caption_design.text_bounds_xyxy,bottom=config.caption_design.panel_bounds_xyxy[1],scale=1.32;
const data={cast,fixture,guides:{left,right,bottom},scale,top:bottom-530*scale,cropInset:30,defaultScene:'neutral',podcastSourceHashes:podcast.sourceHashes};
const parts=await Promise.all([
  readFile(path.join(source,'dialogue-panel.js'),'utf8'),readFile(path.join(root,'prototypes/host-motion/motion.mjs'),'utf8'),
  readFile(path.join(rig,'pose.mjs'),'utf8'),readFile(path.join(rig,'arm-art.mjs'),'utf8'),
  readFile(path.join(rig,'stage.js'),'utf8'),readFile(path.join(source,'controller.js'),'utf8')
]);
let runtime=parts.map((code,i)=>i===1||i===2||i===3?code.replace(/^import .*\r?\n/gm,'').replace(/^export /gm,''):code).join('\n');
if(recording){runtime+='\n'+(await readFile(path.join(parent,'voiced-test/timing.mjs'),'utf8')).replace(/^export /gm,'')+'\n'+await readFile(path.join(parent,'voiced-test/runtime.js'),'utf8');}
else if(story){runtime+='\nwindow.deskCast.setBackground('+JSON.stringify(story.background).replaceAll('<','\\u003c')+');window.deskCast.setSpeakerLabels('+JSON.stringify(story.speakers.map(s=>s.label)).replaceAll('<','\\u003c')+');';}
const css=(await readFile(path.join(rig,'characters.css'),'utf8'))+'\n'+await readFile(path.join(source,'desk.css'),'utf8')+'\n'+await readFile(path.join(source,'dialogue-panel.css'),'utf8')+'\n'+branding.css+(recording?'\nbody.recorded [hidden]{display:none!important}':'')+
  '\n#custom-background{position:absolute;inset:0;width:1080px;height:1140px;object-fit:cover;object-position:center;z-index:1}'+
  '\n'+childrenCSS+(isPodcast?'\n'+podcastCSS:'')+
  (appearance.backgroundImage?'\n#css-stage{isolation:isolate}#css-stage .desk-background,#podcast-room{visibility:hidden}#desk-foreground{z-index:2}':'')+
  (appearance.showCharacters===false?'\n#desk-foreground .css-character{display:none}':'')+
  ((appearance.showDesk??appearance.showCharacters)===false?'\n#service-desk{display:none}':'')+
  (appearance.showMicrophones===false||appearance.showCharacters===false?'\n#podcast-microphones{display:none}':'');
const figures=Object.keys(cast).map((id,i)=>characterMarkup(id,Boolean(i),cast[id].child?childPortrait(identities[i]):ADULTS[identities[i]]?adultPortrait(identities[i]):podcast.portraits[identities[i]],cast[id])).join('');
const stage=`<div id="scene" hidden></div><div id="css-stage">${backgroundMarkup()}${isPodcast?podcastRoom(appearance.podcastSet):''}${appearance.backgroundImage?`<img id="custom-background" src="${appearance.backgroundImage}" alt="Uploaded background">`:''}<div id="desk-foreground">${figures}${isPodcast?podcastTable()+podcastMicrophones():deskMarkup()}</div></div>`;
const controls=`<p>The current line appears above the upcoming reply. Play the preview to see each reply slide into place.</p><label for="desk-background">Background</label><select id="desk-background"></select><p id="desk-background-status" role="status"></p><div class="speaker-label-controls"><label><input type="checkbox" id="desk-auto-names" checked> Use speaker roles from the setting</label><label for="desk-name-left">First speaker</label><input class="speaker-name-input" id="desk-name-left" maxlength="32" value="Emma"><label for="desk-name-right">Second speaker</label><input class="speaker-name-input" id="desk-name-right" maxlength="32" value="Lucas"></div><select id="css-place" hidden></select>${Object.keys(CAST).map(id=>`<select id="css-${id}" hidden></select>`).join('')}<button id="css-motion">Play character animation</button><label for="css-time">Frame time</label><input id="css-time" type="range" min="0" max="8" step="0.01" value="2.4" style="width:100%"><label><input id="css-stress" type="checkbox"> Inspect larger arm movement</label><p id="css-status" role="status"></p><a class="asset-link" href="artwork.html">Open transparent desk + cast artwork</a><a class="asset-link" href="review.html">Open Reels composition with captions</a><p>Silent visual test. Mouth movement and word timing are illustrative.</p>`;
const json=value=>JSON.stringify(value).replaceAll('<','\\u003c');
const template=(await readFile(path.join(parent,'preview-template.html'),'utf8'))
  .replace('</style>',css+'</style>')
  .replace('<title>French conversation — reusable caption design</title>','<title>Reusable animated service desk — Emma and Lucas</title>')
  .replace('<img id="scene" alt="Illustrated bakery conversation between a baker and a customer">',stage+branding.html)
  .replace('<div class="topic"><span id="level"></span><span id="topic"></span></div>','<div class="topic"><h1 id="topic" lang="fr"></h1></div><span id="level"></span>')
  .replace('<h1>Conversation caption design</h1>','<h1>Reusable desk conversation</h1>')
  .replace(/<section id="panel"[\s\S]*?<\/section>/,'<section id="panel" aria-label="Current and upcoming dialogue"><div id="content"><div id="dialogue-list"></div></div></section>')
  .replace('<p>A full-width lower panel with large French captions, a quieter English translation and a golden highlight for the current word.</p>',controls)
  .replace('/* PREVIEW_SCRIPT */',runtime);
const output=path.resolve(root,process.argv[2]||'assets/french-conversation/previews/desk-cast-20261220-e');
await mkdir(output,{recursive:true});
for(const artwork of story?[false]:[false,true]){
  const previewConfig=structuredClone(config);if(artwork)previewConfig.canvas.height=1140;
  const payload=`window.previewData=${json({config:previewConfig,script:fixture.dialogue,scene:''})};window.cssCastData=${json(data)};window.deskData=${json({backgrounds:BACKGROUNDS,speakerLabels:SPEAKER_LABELS,branding:branding.metadata})};${isPodcast?'document.body.classList.add("podcast-scene");':''}${recording?'window.recordedData='+json(recording)+';':''}${artwork?'document.body.classList.add("artwork");':''}`;
  let html=template.replace('/* PREVIEW_DATA */',payload);
  if(story)html=html.replace(/<a class="asset-link"[^>]*>[\s\S]*?<\/a>/g,'').replace('<h1>Reusable desk conversation</h1>','<h1>French conversation review</h1>');
  if(recording)html=html.replace('Silent visual test. Mouth movement and word timing are illustrative.','Recorded French dialogue with measured word timing and audio-driven mouth movement.').replace('No recorded audio or word alignment yet. The highlight demo uses illustrative timing. Future renders must follow the actual French recording.','French voices are recorded. Word highlights follow local alignment; mouth shapes approximate the sound.');
  await writeFile(path.join(output,artwork?'artwork.html':'review.html'),html);
}
console.log(output);
