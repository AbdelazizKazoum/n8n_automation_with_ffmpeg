"""Finish an art-motion preview at a complete dialogue boundary; verify saved PCM."""
import argparse
from bisect import bisect_right
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import wave

import numpy as np
from PIL import Image


def run(*args):
    subprocess.run(['ffmpeg','-nostdin','-v','error',*map(str,args)],check=True)


def probe(path):
    return json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',str(path)]))


def digest(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    out=args.output
    target=out/'polished-conversation.mp4'
    if target.exists():parser.error('Refusing to replace a finished preview')
    m=json.loads((out/'public/manifest.json').read_text())
    prep=json.loads((out/'preparation.json').read_text())
    endpoints=[round((s['end']-m['sourceStart'])*30) for s in m['scenes']
               if 5<=s['end']-m['sourceStart']<=10]
    frames=max(endpoints) if endpoints else m['durationInFrames']
    seconds=frames/30
    with wave.open(str(out/'public/clip.wav')) as wav:
        working=wav.readframes(wav.getnframes())
    assert hashlib.sha256(working).hexdigest()==prep['pcmSha256']
    pcm=working[:frames*800*2]
    with wave.open(str(out/'dialogue.wav'),'wb') as wav:
        wav.setparams((1,2,24000,0,'NONE','not compressed'));wav.writeframes(pcm)
    # An end on a reviewed caption boundary keeps the test from cutting a word.
    run('-i',out/'silent.mp4','-an','-frames:v',frames,'-c:v','libx264','-threads','2',
        '-preset','veryfast','-crf','17','-pix_fmt','yuv420p',out/'trimmed-silent.mp4')
    # Mux separately: stopping a live encoder with -frames:v can truncate audio.
    run('-i',out/'trimmed-silent.mp4','-i',out/'dialogue.wav','-map','0:v:0','-map','1:a:0',
        '-c:v','copy','-c:a','aac','-b:a','192k','-movflags','+faststart',target)
    # Same art and soundtrack on each side: this comparison isolates animation.
    graph=('[0:v]scale=960:540,pad=960:594:0:54:color=0x191c2c,'
      "drawtext=fontfile=/usr/share/fonts/truetype/lato/Lato-Bold.ttf:text='APPROVED ART - still':x=24:y=16:fontsize=25:fontcolor=0xffd18b[left];"
      '[1:v]scale=960:540,pad=960:594:0:54:color=0x191c2c,'
      "drawtext=fontfile=/usr/share/fonts/truetype/lato/Lato-Bold.ttf:text='REMOTION - layered animation':x=24:y=16:fontsize=25:fontcolor=0x85dfc7[right];[left][right]hstack[v]")
    run('-loop','1','-framerate','30','-i',out/'public/art/reference.png','-i',target,
        '-filter_complex',graph,'-map','[v]','-map','1:a:0','-t',seconds,
        '-c:v','libx264','-threads','2','-preset','veryfast','-crf','18','-c:a','copy',
        '-movflags','+faststart',out/'comparison.mp4')

    # Independently reconstruct all source samples from the original episode.
    timeline=Path('/data/episodes')/m['episode']/'timeline.json'
    scenes=json.loads(timeline.read_text())['scenes']
    starts=np.cumsum([0]+[round(s['duration']*30)/30 for s in scenes])
    audio={};expected=[]
    for f in range(frames):
        now=m['sourceStart']+f/30
        i=bisect_right(starts,now+1e-7)-1;s=scenes[i]
        path=Path('/data/audio')/s['audio']
        if path not in audio:
            with wave.open(str(path)) as w:audio[path]=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2')
        at=round((s['start']+now-starts[i])*24000)
        expected.append(audio[path][at:at+800])
    assert np.array_equal(np.frombuffer(pcm,dtype='<i2'),np.concatenate(expected))
    decoded=np.frombuffer(subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(target),'-vn','-ar','24000','-f','s16le','-']),dtype='<i2')[:frames*800]
    correlation=float(np.corrcoef(decoded,np.frombuffer(pcm,dtype='<i2'))[0,1])
    assert correlation>.99
    for name in ('polished-conversation.mp4','comparison.mp4'):
        info=probe(out/name)
        video=next(s for s in info['streams'] if s['codec_type']=='video')
        assert int(video['nb_read_frames'])==frames and video['r_frame_rate']=='30/1'
        assert video['width']==1920 and video['height']==(1080 if name.startswith('polished') else 594)
        assert abs(float(info['format']['duration'])-seconds)<.05
        run('-xerror','-i',out/name,'-f','null','-')
    assert all(digest(p)==v for p,v in prep['inputs'].items())
    first=Image.open(out/'frame-0.png').convert('RGB')
    first.save(out/'poster.jpg',quality=94)
    (out/'review.html').write_text('''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Polished character motion</title><style>body{margin:32px auto;max-width:1500px;padding:0 24px;background:#191c2c;color:#fff1d9;font:18px/1.5 system-ui}video{width:100%;border-radius:18px}a{color:#85dfc7}h1{font-size:28px}</style><h1>Speak French Easy · polished character-art motion test</h1><p>Recorded conversation at its original speed. A short Remotion proof with independent facial poses, eased blinking and restrained head movement. Review the mouth transitions and portrait edges.</p><video src="polished-conversation.mp4" poster="poster.jpg" controls playsinline preload="metadata"></video><p><a href="comparison.mp4">Approved still versus animated artwork</a> · <a href="verification.json">Technical checks</a></p><p>This is an isolated 2D portrait proof, not the production renderer. Hands remain resting. Head turns, perspective, expression ranges and outfits are limited by the current single-view artwork. Lip poses use saved word timing and recorded energy, not phoneme alignment.</p></html>''')
    report=dict(engine='Remotion',fps=30,frames=frames,seconds=seconds,
      audioSamples=frames*800,audioInputExactlyMatchesSource=True,audioSpeed=1,
      aacCorrelation=round(correlation,6),inputFilesUnchanged=True,
      completeDialogueBoundary=bool(endpoints),speakerHandoffs=sum(m['frames'][i]['scene']!=m['frames'][i-1]['scene'] for i in range(1,frames)),
      limitations=['single-view 2D portrait','resting hands','heuristic lip poses','no production integration'])
    (out/'verification.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report))


if __name__=='__main__':main()
