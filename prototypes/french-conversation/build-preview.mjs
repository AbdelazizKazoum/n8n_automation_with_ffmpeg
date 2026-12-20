import {readFile, mkdir, writeFile} from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const source = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(source, '../..');
const config = JSON.parse(await readFile(path.join(source, 'preview-config.json'), 'utf8'));
const script = JSON.parse(await readFile(path.join(source, 'bakery-script.json'), 'utf8'));
const args = process.argv.slice(2);
if (args.length > 2) throw new Error('Usage: node build-preview.mjs [scene.png] [output-directory]');
const scene = path.resolve(root, args[0] || config.scene_plate);
const output = path.resolve(root, args[1] || config.preview_directory);
if (config.canvas.width !== 1080 || config.canvas.height !== 1920) {
  throw new Error('This vertical layout currently requires a 1080 × 1920 canvas.');
}
const bytes = await readFile(scene);
if (!bytes.subarray(0, 8).equals(Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]))) {
  throw new Error('Scene plate must be a PNG.');
}
const payload = JSON.stringify({config, script, scene: `data:image/png;base64,${bytes.toString('base64')}`})
  .replaceAll('<', '\\u003c');
const html = (await readFile(path.join(source, 'preview-template.html'), 'utf8'))
  .replace('/* PREVIEW_DATA */', `window.previewData = ${payload};`)
  .replace('/* PREVIEW_SCRIPT */', await readFile(path.join(source, 'preview.js'), 'utf8'));
await mkdir(output, {recursive: true});
await writeFile(path.join(output, 'review.html'), html);
console.log(path.join(output, 'review.html'));
