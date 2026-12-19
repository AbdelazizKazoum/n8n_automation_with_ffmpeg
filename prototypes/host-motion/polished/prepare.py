"""Prepare a new ten-second polished-art proof from an existing verified motion proof."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import wave
from PIL import Image


def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('art',type=Path)
    parser.add_argument('reference',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    src=args.source/'public'
    m=json.loads((src/'manifest.json').read_text())
    if m['fps']!=30 or len(m['frames'])<300:
        parser.error('Need a verified 30 fps source proof with at least ten seconds')
    plates=('background','blink','wide','round','clean-mouth')
    inputs=[src/'manifest.json',src/'clip.wav',args.reference,*[args.art/(key+'.png') for key in plates]]
    for p in inputs:
        if not p.is_file():parser.error('Missing required local input: '+p.name)
        if p.suffix=='.png':
            with Image.open(p) as image:
                if image.size!=(1672,941):parser.error('Art plate does not match rig coordinates: '+p.name)
                image.verify()
    hashes={str(p):digest(p) for p in inputs}
    args.output.mkdir(parents=True,exist_ok=False)
    public=args.output/'public'
    (public/'art').mkdir(parents=True)
    for name in plates:
        shutil.copyfile(args.art/(name+'.png'),public/'art'/(name+'.png'))
    shutil.copyfile(args.reference,public/'art/reference.png')
    m['durationInFrames']=300
    m['frames']=m['frames'][:300]
    m['sourceEnd']=m['sourceStart']+10
    (public/'manifest.json').write_text(json.dumps(m,ensure_ascii=False))
    with wave.open(str(src/'clip.wav')) as inp:
        if inp.getparams()[:3]!=(1,2,24000):parser.error('Expected mono PCM16, 24 kHz')
        samples=inp.readframes(240000)
        if len(samples)!=480000:parser.error('Incomplete saved audio')
    with wave.open(str(public/'clip.wav'),'wb') as out:
        out.setparams((1,2,24000,0,'NONE','not compressed'))
        out.writeframes(samples)
    (args.output/'preparation.json').write_text(json.dumps(dict(
        inputs=hashes,frames=300,fps=30,seconds=10,audioSamples=240000,
        pcmSha256=hashlib.sha256(samples).hexdigest(),sourceSpeed=1),indent=2))
    print('Prepared separate polished-art proof:',args.output)


if __name__=='__main__':main()
