"""Voice-independent orchestration. Only the adapter knows how to synthesize speech."""
from dataclasses import dataclass
import json
from pathlib import Path
from typing import Protocol
import wave
import numpy as np
from planning import save

RATE=24000
FRAME=800


@dataclass
class Take:
    pcm: np.ndarray   # mono 24 kHz float samples
    mouth: list       # [offset seconds, pose] pairs relative to this take
    beats: list       # word onsets in seconds relative to this take


class Narrator(Protocol):
    name: str
    def record(self, host: str, french: str, slow: bool) -> Take: ...


class Piper:
    name="piper"
    def __init__(self):
        from piper_tts import PiperVoice
        self.voices={host:PiperVoice.load(f"/voices/{model}.onnx", f"/voices/{model}.json",
                                         include_alignments=True)
                     for host,model in (("Emma","siwis"),("Lucas","tom"))}

    def record(self, host, french, slow):
        from piper_audio import speak
        speed=(1.16 if host=="Emma" else 1.06)+(.16 if slow else 0)
        return Take(*speak(self.voices[host],french,speed))


def timestamp(seconds):
    ms=round(seconds*1000)
    return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}"


def recording_plan(lesson):
    """Stable scene indices link replacement recordings back to the script."""
    return [dict(scene=index, host=("Emma","Lucas")[s["speaker"]], french=s["fr"],
                 slow=s.get("slow",False))
            for index,s in enumerate(lesson["scenes"]) if s["type"]=="listen"]


def narrate(job, folder, provider: Narrator, audio_root=Path("/audio/episodes")):
    lesson=json.loads((folder/"script.json").read_text())
    from pacing import pace_piper, word_count
    lesson["voice_provider"]=provider.name
    if "visuals" in job:
        lesson["visuals"]=job["visuals"]
    pace=job.get("pace","natural")
    lesson["pace"]=pace
    plan=iter(recording_plan(lesson))
    wav=audio_root/(job["id"]+".wav")
    tmp=wav.with_suffix(".part")
    subs={"fr":[],"en":[]}
    now=0
    with wave.open(str(tmp),"wb") as out:
        out.setparams((1,2,RATE,0,"NONE",""))
        for scene in lesson["scenes"]:
            if scene["type"]=="listen":
                request=next(plan)
                host=request["host"]
                take=provider.record(host,request["french"],request["slow"])
                if provider.name=="piper":
                    take=pace_piper(take,scene,pace)
                audio=np.asarray(take.pcm)
                if (audio.ndim!=1 or not 0<len(audio)<=30*RATE or not np.isfinite(audio).all()
                        or abs(audio).max()<.02):
                    raise ValueError(f"Invalid speech from {host}")
                audio=np.pad(audio,(0,-len(audio)%FRAME))
                n=len(scene["fr"].replace(" !","!").replace(" ?","?").split(" "))
                length=len(audio)/RATE
                if (len(take.beats)!=n or sorted(take.beats)!=take.beats or not take.mouth
                    or not all(0<=a<length for a in take.beats)
                    or not all(0<=a<=length+.001 for a,_ in take.mouth)):
                    raise ValueError(f"Invalid speech timing for {host}")
                scene.update(audio="episodes/"+wav.name, start=out.getnframes()/RATE,
                             duration=length,beats=take.beats,mouth=take.mouth)
                out.writeframes(np.clip(np.rint(audio*32768),-32768,32767).astype("<i2").tobytes())
                for lang,entries in subs.items():
                    entries.append(f"{len(entries)+1}\n{timestamp(now)} --> {timestamp(now+length)}\n{scene[lang]}\n\n")
            now+=round(scene["duration"]*30)/30
    if provider.name=="gemini":
        from full_script import validate_duration
        try:
            validate_duration(job,now)
        except ValueError:
            tmp.unlink(missing_ok=True)
            raise
    tmp.replace(wav)
    for lang,entries in subs.items():
        (folder/f"{lang}.srt").write_text("".join(entries))
    turns=[s for s in lesson["scenes"] if s["type"]=="listen"]
    seconds=sum(s["duration"] for s in turns)
    if seconds:
        job["wpm"]=lesson["wpm"]=round(60*sum(word_count(s["fr"]) for s in turns)/seconds)
    save(folder/"timeline.json",lesson)
