import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const source=path.dirname(fileURLToPath(import.meta.url)),parent=path.dirname(source),root=path.resolve(parent,'../..');
const settings=JSON.parse(await readFile(path.join(source,'config.json'),'utf8'));
const test=JSON.parse(await readFile(path.join(root,settings.scene_config),'utf8'));
const config=JSON.parse(await readFile(path.join(parent,'preview-config.json'),'utf8'));
config.caption_design.preview_turn=3;config.caption_design.preview_word_index=0;
const images={},backgrounds={},hashes={};
const library=path.join(root,settings.library_root),output=path.join(root,process.argv[2]||settings.preview_directory);
await Promise.all(settings.characters.flatMap(character=>settings.outfits.map(async outfit=>{
  const key=`${character.id}/${outfit}`,bytes=await readFile(path.join(library,key+'.png'));
  if(!bytes.subarray(0,8).equals(Buffer.from([137,80,78,71,13,10,26,10])))throw new Error('Character asset must be PNG: '+key);
  images[key]={src:'data:image/png;base64,'+bytes.toString('base64'),width:bytes.readUInt32BE(16),height:bytes.readUInt32BE(20)};
  hashes[key]=createHash('sha256').update(bytes).digest('hex');
})));
await Promise.all(Object.entries(test.scenes).map(async([id,scene])=>{
  backgrounds[id]='data:image/svg+xml;base64,'+Buffer.from(await readFile(path.join(root,settings.background_root,scene.background),'utf8')).toString('base64');
}));
const json=value=>JSON.stringify(value).replaceAll('<','\\u003c');
const controls=`<p>Complete illustrated figures with tailored clothes, natural shoulder/sleeve construction and fully drawn arms and hands.</p>
<label for="art-place">Setting</label><select id="art-place"></select>
${settings.characters.map(character=>`<label for="art-${character.id}">${character.label}’s clothing</label><select id="art-${character.id}"></select>`).join('')}
<p><a href="wardrobe.html">Open all six character illustrations</a></p>
<p id="art-status" role="status">Loading artwork…</p>
<p>Artwork review: each figure is a complete painting. Face and limb animation layers have not been prepared for this new art. Caption highlighting remains illustrative.</p>`;
const html=(await readFile(path.join(parent,'preview-template.html'),'utf8'))
  .replace('<title>French conversation — reusable caption design</title>','<title>Illustrated Reels cast — clothing and anatomy review</title>')
  .replace('<div class="topic">','<svg id="art-stage" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 1140" style="position:absolute;inset:0;width:1080px;height:1140px;overflow:hidden" aria-label="Complete illustrated characters"></svg><div class="topic">')
  .replace('<h1>Conversation caption design</h1>','<h1>Illustrated Reels cast</h1>')
  .replace('<label for="turn">Dialogue turn</label>',controls+'<label for="turn">Dialogue turn</label>')
  .replace('/* PREVIEW_DATA */',`window.previewData=${json({config,script:test.dialogue,scene:backgrounds[test.default_scene]})};\nwindow.illustratedData=${json({settings,test,images,backgrounds,hashes})};`)
  .replace('/* PREVIEW_SCRIPT */',(await readFile(path.join(parent,'preview.js'),'utf8'))+'\n'+await readFile(path.join(source,'review.js'),'utf8'));
await mkdir(output,{recursive:true});
await writeFile(path.join(output,'review.html'),html);
const cards=settings.characters.flatMap(character=>settings.outfits.map(outfit=>{
  const relative=path.relative(output,path.join(library,character.id,outfit+'.png')).split(path.sep).join('/');
  return `<article><h2>${character.label} · ${outfit}</h2><a href="${relative}"><img src="${relative}" alt="${character.label} in ${outfit} clothing"></a></article>`;
})).join('');
await writeFile(path.join(output,'wardrobe.html'),`<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Illustrated character wardrobe</title><style>*{box-sizing:border-box}body{margin:28px;background:#e7e8e3;color:#173f3b;font:16px Arial,sans-serif}main{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:20px}article{background:#fbf5e9;border-radius:16px;padding:18px}h2{font-size:19px}img{width:100%;height:650px;object-fit:contain}a{color:inherit}@media(max-width:800px){main{grid-template-columns:1fr}img{height:auto}}</style><h1>Inès &amp; Adam · complete character artwork</h1><p>Review shoulder seams, fitted sleeves, waist, cuffs, wrists and natural hands. These six complete PNG paintings are artwork candidates, not a separated animation rig.</p><main>${cards}</main></html>`);
let prompts='# Illustrated character prompts\n\nTool: built-in imagegen. Style reference: polished podcast concept. Identity reference: earlier Inès/Adam concept. Costume edits reference their first complete character plates.\n';
for(const character of settings.characters)for(const outfit of settings.outfits){const key=`${character.id}/${outfit}.png`;prompts+=`\n## ${key}\n\n${await readFile(path.join(library,key+'.prompt.txt'),'utf8')}\n`;}
await writeFile(path.join(library,'generation-prompts.md'),prompts);
await writeFile(path.join(output,'asset-hashes.json'),JSON.stringify(hashes,null,2)+'\n');
console.log(path.join(output,'review.html'));
