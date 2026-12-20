import {readFile,writeFile,mkdir} from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {execFileSync} from 'node:child_process';
import {CAST,characterMarkup} from './characters.mjs';

const source=path.dirname(fileURLToPath(import.meta.url)),parent=path.dirname(source),root=path.resolve(parent,'../..');
const fixture=JSON.parse(await readFile(path.join(parent,'podcast-rig/test-config.json'),'utf8'));
const config=JSON.parse(await readFile(path.join(parent,'preview-config.json'),'utf8'));
const podcast=JSON.parse(execFileSync('python3',[path.join(source,'export-podcast.py')],{encoding:'utf8'}));
config.caption_design.preview_turn=3;config.caption_design.preview_word_index=0;
const [left,,right]=config.caption_design.text_bounds_xyxy;
const bottom=config.caption_design.panel_bounds_xyxy[1],scale=1.32;
// Frame at the waist; the subtitle panel covers the garment hem in every pose.
const data={cast:CAST,fixture,guides:{left,right,bottom},scale,top:bottom-516*scale,cropInset:30,podcastSourceHashes:podcast.sourceHashes};
const motion=(await readFile(path.join(root,'prototypes/host-motion/motion.mjs'),'utf8')).replace(/^export /gm,'');
const pose=(await readFile(path.join(source,'pose.mjs'),'utf8')).replace(/^import .*\r?\n/gm,'').replace(/^export /gm,'');
const armArt=(await readFile(path.join(source,'arm-art.mjs'),'utf8')).replace(/^export /gm,'');
const css=await readFile(path.join(source,'characters.css'),'utf8');
const controller=await readFile(path.join(source,'stage.js'),'utf8');
const captionCode=await readFile(path.join(parent,'preview.js'),'utf8');
const room='<div class="css-room" data-place="teacher"><div class="room-window"></div><div class="room-board"><svg viewBox="0 0 220 200" aria-hidden="true"><path d="M8 25Q58 8 110 30Q162 8 212 25V176Q162 154 110 180Q58 154 8 176Z" fill="#dee8cd"/><path d="M110 30V180M28 65L87 76M28 92L87 103M133 76L192 65M133 103L192 92" stroke="#7c9d8c" stroke-width="5" fill="none"/></svg></div><div class="room-door"></div><div class="room-picture"></div></div>';
const figures=Object.keys(CAST).map((id,i)=>characterMarkup(id,Boolean(i),podcast.portraits[id])).join('');
const controls=`<p>Live HTML/CSS character parts with inline vector details. Clothing changes keep the same body and joint positions.</p><label for="css-place">Setting</label><select id="css-place"></select>${Object.entries(CAST).map(([id,p])=>`<label for="css-${id}">${p.label}’s clothing</label><select id="css-${id}"></select>`).join('')}<button id="css-motion">Play character animation</button><label for="css-time">Frame time</label><input id="css-time" type="range" min="0" max="8" step="0.01" value="2.4" style="width:100%"><label><input id="css-stress" type="checkbox"> Inspect larger arm movement</label><p id="css-status" role="status"></p><p>Silent motion test. Mouth and word cues are illustrative until actual recording/alignment.</p>`;
const json=value=>JSON.stringify(value).replaceAll('<','\\u003c');
const html=(await readFile(path.join(parent,'preview-template.html'),'utf8'))
  .replace('</style>',css+'</style>')
  .replace('<title>French conversation — reusable caption design</title>','<title>HTML/CSS Reels character animation</title>')
  .replace('<img id="scene" alt="Illustrated bakery conversation between a baker and a customer">',`<div id="scene" hidden></div><div id="css-stage">${room}${figures}</div>`)
  .replace('<h1>Conversation caption design</h1>','<h1>HTML/CSS Reels characters</h1>')
  .replace('<label for="turn">Dialogue turn</label>',controls+'<label for="turn">Dialogue turn</label>')
  .replace('/* PREVIEW_DATA */',`window.previewData=${json({config,script:fixture.dialogue,scene:''})};window.cssCastData=${json(data)};`)
  .replace('/* PREVIEW_SCRIPT */',captionCode+'\n'+motion+'\n'+pose+'\n'+armArt+'\n'+controller);
const output=path.resolve(root,process.argv[2]||'assets/french-conversation/previews/html-css-cast-20261220-c');
await mkdir(output,{recursive:true});await writeFile(path.join(output,'review.html'),html);
console.log(path.join(output,'review.html'));
