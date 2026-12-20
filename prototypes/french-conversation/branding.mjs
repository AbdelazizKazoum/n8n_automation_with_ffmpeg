import {readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

// Embed the supplied logo unchanged; CSS hides its surrounding white corners.
export async function channelBranding(root){
  const folder=path.dirname(fileURLToPath(import.meta.url));
  const config=JSON.parse(await readFile(path.join(folder,'branding.json'),'utf8'));
  const logo=await readFile(path.join(root,config.logo));
  if(!logo.subarray(0,8).equals(Buffer.from([137,80,78,71,13,10,26,10])))throw new Error('Channel logo must be a PNG.');
  const width=logo.readUInt32BE(16),height=logo.readUInt32BE(20),[left,top,right,bottom]=config.sourceBounds;
  if(!(left>=0&&top>=0&&right>left&&bottom>top&&right<=width&&bottom<=height&&config.size>0&&config.opacity>0&&config.opacity<=1))throw new Error('Invalid channel watermark configuration.');
  const cropWidth=right-left,cropHeight=bottom-top;
  const metadata={...config,sourceWidth:width,sourceHeight:height,sourceSha256:createHash('sha256').update(logo).digest('hex')};
  return {
    metadata,
    html:`<div id="channel-watermark" role="img" aria-label="Speak French Easy channel watermark"><img src="data:image/png;base64,${logo.toString('base64')}" alt="" decoding="sync"></div>`,
    css:`#channel-watermark{position:absolute;top:${config.top}px;right:${config.right}px;width:${config.size}px;height:${config.size}px;overflow:hidden;border-radius:50%;opacity:${config.opacity};z-index:50;pointer-events:none}
#channel-watermark img{position:absolute;width:${width/cropWidth*100}%;height:${height/cropHeight*100}%;left:${-left/cropWidth*100}%;top:${-top/cropHeight*100}%;max-width:none;display:block}
.topic{right:${config.right+config.size+30}px}
#level{top:${config.top+config.size+12}px;right:${config.right+config.size/2}px}
body.artwork #channel-watermark{display:none}`
  };
}
