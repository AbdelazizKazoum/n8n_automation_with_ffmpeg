import {readFile, writeFile, mkdir} from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const source = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(source, '../..');
const readJSON = async name => JSON.parse(await readFile(path.join(source, name), 'utf8'));
const [config, script, library] = await Promise.all(['preview-config.json','bakery-script.json','asset-library.json'].map(readJSON));
for(const turn of script.turns)if(!library.characters[library.preview_cast[turn.speaker]])throw new Error(`Missing preview cast assignment for ${turn.speaker}`);
const mediaRoot = path.resolve(root, library.library_root);
const files = new Set([...Object.values(library.atlases).map(asset => asset.file), ...Object.values(library.environments).map(scene => scene.background)]);
const images = {};
await Promise.all([...files].map(async file => {
  const location = path.resolve(mediaRoot, file);
  if (!location.startsWith(mediaRoot + path.sep)) throw new Error('Asset path must stay inside the library.');
  const bytes = await readFile(location);
  if (!bytes.subarray(0,8).equals(Buffer.from([137,80,78,71,13,10,26,10]))) throw new Error(`Not a PNG: ${file}`);
  images[file] = {src:`data:image/png;base64,${bytes.toString('base64')}`, width:bytes.readUInt32BE(16), height:bytes.readUInt32BE(20)};
}));
const json = value => JSON.stringify(value).replaceAll('<', '\\u003c');
const additions = `
<hr style="border:0;border-top:1px solid #bccac2;margin:24px 0">
<label for="environment">Location</label><select id="environment"></select>
<label for="outfit-alex">Alex’s clothing</label><select id="outfit-alex"></select>
<label for="outfit-lea">Léa’s clothing</label><select id="outfit-lea"></select>
<label for="gesture">Movement</label><select id="gesture"><option value="palm">Head and occasional open palm</option><option value="none">Head only</option></select>
<label for="viseme">Speaking mouth pose</label><select id="viseme"><option value="auto">Illustrative speech cycle</option></select>
<button id="motion">Play character movement</button><button id="blink">Inspect blink</button>
<p><a href="asset-guide.html">Browse reusable artwork</a></p>
<label for="time">Pose time</label><input id="time" type="range" min="0" max="14" step="0.01" value="2.2" style="width:100%">
<label><input id="joints" type="checkbox"> Show attachment points</label>
<p id="rig-status" role="status">Loading reusable artwork…</p>
<p>Characters, clothes and furniture are separate sprites. Restaurant mode demonstrates asset reuse; the bakery dialogue remains an illustration of the approved caption layout. There is no recorded audio in this proof.</p>`;
const motion = (await readFile(path.join(source,'rig-motion.mjs'),'utf8')).replace(/^export /gm,'');
const controller = await readFile(path.join(source,'rig-preview.js'),'utf8');
const captions = await readFile(path.join(source,'preview.js'),'utf8');
const html = (await readFile(path.join(source,'preview-template.html'),'utf8'))
  .replace('<title>French conversation — reusable caption design</title>', '<title>French conversation — reusable cast studio</title>')
  .replace('<div class="topic">', '<svg id="rig-stage" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 1140" style="position:absolute;left:0;top:0;width:1080px;height:1140px;overflow:hidden" aria-label="Layered character scene"></svg><div class="topic">')
  .replace('<h1>Conversation caption design</h1>', '<h1>Reusable cast studio</h1>')
  .replace('<label for="turn">Dialogue turn</label>', `${additions}<label for="turn">Dialogue turn</label>`)
  .replace('/* PREVIEW_DATA */', `window.previewData = ${json({config,script,scene:images[library.environments.bakery.background].src})};\nwindow.rigData = ${json({library,images})};`)
  .replace('/* PREVIEW_SCRIPT */', `${captions}\n${motion}\n${controller}`);
const output = path.resolve(root,process.argv[2] || library.review_directory);
await mkdir(output,{recursive:true});
await writeFile(path.join(output,'review.html'),html);
const escape = value => String(value).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('"','&quot;');
const cards = [...files].map(file=>`<article><h2>${escape(file)}</h2><img src="${escape(path.relative(output,path.join(mediaRoot,file)).split(path.sep).join('/'))}" alt="${escape(file)}"></article>`).join('');
await writeFile(path.join(output,'asset-guide.html'),`<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Reusable character and environment assets</title><style>body{font:16px Arial,sans-serif;background:#e7e8e3;color:#173f3b;margin:32px}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:24px}article{background:#fbf5e9;padding:20px;border-radius:16px}h2{font-size:16px;overflow-wrap:anywhere}img{width:100%;max-height:620px;object-fit:contain}</style><h1>Reusable cast and location library</h1><p>Separate artwork for two characters, facial poses, clothing, backgrounds and foreground furniture. The source PNGs retain transparency; sprite registration and pivots live in the prototype configuration.</p><main>${cards}</main></html>`);
let prompts='# Reusable cast artwork prompts\n\nGenerated and edited with the built-in imagegen tool. Reference art: approved bakery layout; wardrobe additionally references the two construction atlases. PNG originals are preserved.\n';
for(const file of new Set([...files,...(library.prompt_sources??[])])){prompts+=`\n## ${file}\n\n${await readFile(path.join(mediaRoot,file+'.prompt.txt'),'utf8')}\n`;}
await writeFile(path.join(mediaRoot,'generation-prompts.md'),prompts);
console.log(path.join(output,'review.html'));
