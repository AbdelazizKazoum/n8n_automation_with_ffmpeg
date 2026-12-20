import {readFile,writeFile,mkdir} from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const source=path.dirname(fileURLToPath(import.meta.url));
const parent=path.dirname(source),root=path.resolve(parent,'../..');
const test=JSON.parse(await readFile(path.join(source,'test-config.json'),'utf8'));
const config=JSON.parse(await readFile(path.join(parent,'preview-config.json'),'utf8'));
const [guideLeft,,guideRight]=config.caption_design.text_bounds_xyxy;
test.left_origin=[guideLeft,test.cast_top];
test.right_origin=[guideRight,test.cast_top];
test.guides={left:guideLeft,right:guideRight,sceneBottom:config.caption_design.panel_bounds_xyxy[1],width:config.canvas.width};
const libraryRoot=path.join(root,test.library_root);
const manifest=JSON.parse(await readFile(path.join(libraryRoot,'manifest.json'),'utf8'));
const images={};
await Promise.all(Object.keys(manifest.files).map(async file=>{
  const svg=await readFile(path.join(libraryRoot,file),'utf8');
  images[file]=`data:image/svg+xml;base64,${Buffer.from(svg).toString('base64')}`;
}));
config.caption_design.preview_turn=3;
config.caption_design.preview_word_index=0;
const json=value=>JSON.stringify(value).replaceAll('<','\\u003c');
const motion=(await readFile(path.join(root,'prototypes/host-motion/motion.mjs'),'utf8')).replace(/^export /gm,'');
const controller=await readFile(path.join(source,'preview.js'),'utf8');
const captions=await readFile(path.join(parent,'preview.js'),'utf8');
const controls=`<p>Meet Inès and Adam: the separate Reels cast, with relaxed low hands and small conversational gestures.</p>
<label for="place">Scene</label><select id="place"></select>
${test.characters.map(character=>`<label for="dress-${character.id}">${character.label}’s clothing</label><select id="dress-${character.id}"></select>`).join('')}
<button id="move">Play body test</button>
<label for="pose-time">Pose time</label><input id="pose-time" type="range" min="0" max="8" step="0.01" value="2.4" style="width:100%">
<label><input id="stress" type="checkbox"> Inspect larger test movements</label>
<label><input id="anchors" type="checkbox"> Show neck and elbow attachment points</label>
<label><input id="guides" type="checkbox"> Show scene and text alignment guides</label>
<p id="body-status" role="status"></p>
<p>This test is silent. Mouth and word cues are illustrative. The original podcast services are unchanged.</p>`;
const html=(await readFile(path.join(parent,'preview-template.html'),'utf8'))
  .replace('<title>French conversation — reusable caption design</title>','<title>Inès and Adam — Reels character test</title>')
  .replace('<div class="topic">',`<svg id="body-stage" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${test.guides.width} ${test.guides.sceneBottom}" style="position:absolute;inset:0;width:${test.guides.width}px;height:${test.guides.sceneBottom}px;overflow:hidden" aria-label="Reels character scene"></svg><div class="topic">`)
  .replace('<h1>Conversation caption design</h1>','<h1>Inès &amp; Adam · Reels cast</h1>')
  .replace('<label for="turn">Dialogue turn</label>',controls+'<label for="turn">Dialogue turn</label>')
  .replace('/* PREVIEW_DATA */',`window.previewData=${json({config,script:test.dialogue,scene:images[test.scenes[test.default_scene].background]})};\nwindow.bodyData=${json({test,manifest,images})};`)
  .replace('/* PREVIEW_SCRIPT */',captions+'\n'+motion+'\n'+controller);
const output=path.resolve(root,process.argv[2]||test.review_directory);
await mkdir(output,{recursive:true});
await writeFile(path.join(output,'review.html'),html);
console.log(path.join(output,'review.html'));
