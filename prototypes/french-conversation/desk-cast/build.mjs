import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {execFileSync} from 'node:child_process';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {CAST,characterMarkup} from '../html-cast/characters.mjs';
import {BACKGROUNDS,SPEAKER_LABELS,backgroundMarkup,deskMarkup} from './artwork.mjs';

const source=path.dirname(fileURLToPath(import.meta.url)),parent=path.dirname(source),root=path.resolve(parent,'../..'),rig=path.join(parent,'html-cast');
const fixture=JSON.parse(await readFile(path.join(source,'fixture.json'),'utf8'));
const config=JSON.parse(await readFile(path.join(parent,'preview-config.json'),'utf8'));
config.caption_design.preview_turn=1;config.caption_design.preview_word_index=0;
config.caption_design.french_font_px=44;config.caption_design.english_font_px=28;
const podcast=JSON.parse(execFileSync('python3',[path.join(rig,'export-podcast.py')],{encoding:'utf8'}));
const [left,,right]=config.caption_design.text_bounds_xyxy,bottom=config.caption_design.panel_bounds_xyxy[1],scale=1.32;
const data={cast:CAST,fixture,guides:{left,right,bottom},scale,top:bottom-530*scale,cropInset:30,defaultScene:'neutral',podcastSourceHashes:podcast.sourceHashes};
const parts=await Promise.all([
  readFile(path.join(source,'dialogue-panel.js'),'utf8'),readFile(path.join(root,'prototypes/host-motion/motion.mjs'),'utf8'),
  readFile(path.join(rig,'pose.mjs'),'utf8'),readFile(path.join(rig,'arm-art.mjs'),'utf8'),
  readFile(path.join(rig,'stage.js'),'utf8'),readFile(path.join(source,'controller.js'),'utf8')
]);
const runtime=parts.map((code,i)=>i===1||i===2||i===3?code.replace(/^import .*\n/gm,'').replace(/^export /gm,''):code).join('\n');
const css=(await readFile(path.join(rig,'characters.css'),'utf8'))+'\n'+await readFile(path.join(source,'desk.css'),'utf8')+'\n'+await readFile(path.join(source,'dialogue-panel.css'),'utf8');
const figures=Object.keys(CAST).map((id,i)=>characterMarkup(id,Boolean(i),podcast.portraits[id])).join('');
const stage=`<div id="scene" hidden></div><div id="css-stage">${backgroundMarkup()}<div id="desk-foreground">${figures}${deskMarkup()}</div></div>`;
const controls=`<p>Two sides of the conversation stay visible, with a name or role above each message.</p><label for="desk-background">Background</label><select id="desk-background"></select><p id="desk-background-status" role="status"></p><div class="speaker-label-controls"><label><input type="checkbox" id="desk-auto-names" checked> Use speaker roles from the setting</label><label for="desk-name-left">First speaker</label><input class="speaker-name-input" id="desk-name-left" maxlength="32" value="Emma"><label for="desk-name-right">Second speaker</label><input class="speaker-name-input" id="desk-name-right" maxlength="32" value="Lucas"></div><select id="css-place" hidden></select>${Object.keys(CAST).map(id=>`<select id="css-${id}" hidden></select>`).join('')}<button id="css-motion">Play character animation</button><label for="css-time">Frame time</label><input id="css-time" type="range" min="0" max="8" step="0.01" value="2.4" style="width:100%"><label><input id="css-stress" type="checkbox"> Inspect larger arm movement</label><p id="css-status" role="status"></p><a class="asset-link" href="artwork.html">Open transparent desk + cast artwork</a><a class="asset-link" href="review.html">Open Reels composition with captions</a><p>Silent visual test. Mouth movement and word timing are illustrative.</p>`;
const json=value=>JSON.stringify(value).replaceAll('<','\\u003c');
const template=(await readFile(path.join(parent,'preview-template.html'),'utf8'))
  .replace('</style>',css+'</style>')
  .replace('<title>French conversation — reusable caption design</title>','<title>Reusable animated service desk — Emma and Lucas</title>')
  .replace('<img id="scene" alt="Illustrated bakery conversation between a baker and a customer">',stage)
  .replace('<h1>Conversation caption design</h1>','<h1>Reusable desk conversation</h1>')
  .replace(/<section id="panel"[\s\S]*?<\/section>/,'<section id="panel" aria-label="Two-sided dialogue"><div id="content"><p class="eyebrow">LE DIALOGUE</p><div id="dialogue-list"></div></div></section>')
  .replace('<p>A full-width lower panel with large French captions, a quieter English translation and a golden highlight for the current word.</p>',controls)
  .replace('/* PREVIEW_SCRIPT */',runtime);
const output=path.resolve(root,process.argv[2]||'assets/french-conversation/previews/desk-cast-20261220-b');
await mkdir(output,{recursive:true});
for(const artwork of [false,true]){
  const previewConfig=structuredClone(config);if(artwork)previewConfig.canvas.height=1140;
  const payload=`window.previewData=${json({config:previewConfig,script:fixture.dialogue,scene:''})};window.cssCastData=${json(data)};window.deskData=${json({backgrounds:BACKGROUNDS,speakerLabels:SPEAKER_LABELS})};${artwork?'document.body.classList.add("artwork");':''}`;
  await writeFile(path.join(output,artwork?'artwork.html':'review.html'),template.replace('/* PREVIEW_DATA */',payload));
}
console.log(output);
