import {bundle} from '@remotion/bundler';
import {renderMedia, renderStill, selectComposition} from '@remotion/renderer';
import {readFile, writeFile, access} from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const root = path.dirname(fileURLToPath(import.meta.url));
const output = path.resolve(process.argv[2] || '');
if (!process.argv[2]) throw new Error('Usage: npm run render -- /absolute/freshly-prepared-preview [--stills]');
const stillsOnly = process.argv.includes('--stills');
const target = path.join(output, stillsOnly ? 'after-0.png' : 'after-silent.mp4');
if (await access(target).then(() => true, () => false)) throw new Error(`Refusing to replace ${target}`);
const manifest = JSON.parse(await readFile(path.join(output, 'public/manifest.json'), 'utf8'));
const began = performance.now();
const serveUrl = await bundle({entryPoint: path.join(root, 'Composition.jsx'), publicDir: path.join(output, 'public'), outDir: path.join(output, stillsOnly ? 'bundle-stills' : 'bundle'), enableCaching: false});
const inputProps = {manifest};
const composition = await selectComposition({serveUrl, id: 'HostMotion', inputProps});
const bundledSeconds = (performance.now() - began) / 1000;
let last = -1;
if (!stillsOnly) {
  await renderMedia({serveUrl, composition, inputProps, codec: 'h264', outputLocation: target,
    concurrency: 3, crf: 18, imageFormat: 'png', x264Preset: 'veryfast',
    onProgress: ({progress}) => {
      const step = Math.floor(progress * 10);
      if (step !== last) { console.log(`Render ${step * 10}%`); last = step; }
    }});
}
const renderSeconds = (performance.now() - began)/1000 - bundledSeconds;
for (const frame of [0, 75, 180, 300, 450, 600, 750, 899].filter(f => f < manifest.durationInFrames)) {
  await renderStill({serveUrl, composition, inputProps, frame, output: path.join(output, `after-${frame}.png`), imageFormat: 'png'});
}
const report = {remotionVersion: '4.0.550', width: 1920, height: 1080, fps: manifest.fps,
  frames: manifest.durationInFrames, concurrency: 3, imageFormat: 'png', codec: 'h264', crf: 18,
  bundleAndBrowserSeconds: +bundledSeconds.toFixed(2), renderSeconds: +renderSeconds.toFixed(2),
  totalIncludingReviewStillsSeconds: +((performance.now()-began)/1000).toFixed(2)};
await writeFile(path.join(output, stillsOnly ? 'stills-timing.json' : 'render-timing.json'), JSON.stringify(report, null, 2));
console.log(JSON.stringify(report));
