"""Split one Gemini conversation using local Whisper word timing and the original French."""
from difflib import SequenceMatcher
import json
import unicodedata
from urllib.request import Request, urlopen
import wave
import numpy as np

from narration import FRAME, RATE, Take
from gemini import lines, chapter_path
from planning import save


def transcript(path):
    # Both containers mount assets/episodes. No recordings leave the local network.
    req=Request("http://whisper-service:5000/transcribe-path",
                data=json.dumps({"path":"/data"+str(path)}).encode(),
                headers={"Content-Type":"application/json"})
    with urlopen(req,timeout=420) as response:
        return [w for s in json.load(response) for w in s["words"]]


def letters(s):
    return "".join(c for c in unicodedata.normalize("NFKD",s.casefold()) if c.isalnum())


def split(turns,pcm,words,*,align_frames=False):
    wanted=""
    indices=[]
    for turn in turns:
        group=[]
        for token in turn["french"].replace(" !","!").replace(" ?","?").split():
            group.append(len(wanted))
            wanted+=letters(token)
        indices.append(group)
    heard=""
    times=[]
    for w in words:
        token=letters(w["word"])
        heard+=token
        times.extend(np.linspace(w["start"],w["end"],len(token),endpoint=False))
    match=SequenceMatcher(None,wanted,heard,autojunk=False)
    if not times or match.ratio()<.80:
        raise ValueError("Recording differs from the script. Check the chapter audio before retrying.")
    anchors={i+k:times[j+k] for i,j,n in match.get_matching_blocks() for k in range(n)}
    if not anchors or np.any(np.diff(list(anchors.values()))<-.06):
        raise ValueError("Unusable Whisper timestamps")
    seconds=len(pcm)/RATE
    onset=np.interp(np.arange(len(wanted)+1),[*anchors,len(wanted)],[*anchors.values(),seconds])
    onset=np.maximum.accumulate(onset).clip(0,seconds)
    hop=RATE//100
    power=np.sqrt(np.mean(np.pad(pcm**2,(0,-len(pcm)%hop)).reshape(-1,hop),axis=1))
    quiet=np.convolve(power,np.ones(5)/5,"same")
    cuts=[0]
    for i,group in enumerate(indices):
        first=group[0]
        end=indices[i+1][0] if i+1<len(indices) else len(wanted)
        if end==first or sum(k in anchors for k in range(first,end)) < (end-first)*.48:
            raise ValueError(f"Could not verify the recording for line {i+1}")
        if i:
            # Whisper often includes a leading pause. Pick the quietest nearby 50 ms.
            center=round((onset[first]+onset[first-1])*50)
            lo=max(cuts[-1]//hop+15,center-19)
            hi=min(len(quiet),center+20,round(onset[end]*100)-12)
            if hi<=lo:
                raise ValueError(f"Missing audio between lines {i} and {i+1}")
            candidates=np.arange(lo,hi)
            cost=quiet[lo:hi]+.00032*abs(candidates-center)
            cut=int(candidates[cost.argmin()])*hop
            # Snap the visual handoff to a frame boundary so the WAV stays
            # continuous, without adding silence at every speaker change.
            if align_frames:
                cut=round(cut/FRAME)*FRAME
            cuts.append(cut)
    cuts.append(len(pcm))
    for group,left,right in zip(indices,cuts,cuts[1:]):
        span=pcm[left:right]
        if not RATE*.15<len(span)<RATE*30 or np.max(abs(span))<.02:
            raise ValueError("Missing spoken turn in Gemini audio")
        beats=np.clip(onset[group]-left/RATE,0,(len(span)-1)/RATE).tolist()
        # Drive the animation from the measured volume of this take.
        shapes=[]
        for offset in range(0,len(span),RATE//15):
            v=span[offset:offset+RATE//15]
            rms=float(np.sqrt(np.mean(v*v)))
            pose="rest" if rms<.008 else "soft" if rms<.04 else "wide" if rms<.10 else "open"
            if not shapes or pose!=shapes[-1][1]:
                shapes.append([offset/RATE,pose])
        yield Take(span,shapes,beats)


class Gemini:
    name="gemini"

    def __init__(self,job,folder):
        self.takes=self.prepare(job,folder)

    def prepare(self,job,folder):
        for num in range(1,job.get("recordings",job["minutes"])+1):
            path=chapter_path(folder,"voice",num)
            cache=path.with_suffix(".words.json")
            with wave.open(str(path)) as src:
                pcm=np.frombuffer(src.readframes(src.getnframes()),"<i2").astype(np.float32)/32768
            words=json.loads(cache.read_text()) if cache.exists() else transcript(path)
            turns=lines(folder,num)
            takes=list(split(turns,pcm,words,align_frames=job.get("pace","natural")=="natural"))
            if not cache.exists():
                save(cache,words)
            yield from zip(turns,takes)

    def record(self,host,french,slow):
        turn,take=next(self.takes)
        if (host,french,slow)!=(turn["host"],turn["french"],turn["slow"]):
            raise ValueError("Unexpected speaker order")
        return take
