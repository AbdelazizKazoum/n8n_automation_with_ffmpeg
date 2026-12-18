"""Learner-friendly pacing for finished takes. Times exclude cards and exercises."""
import re
import subprocess
import numpy as np

from narration import RATE, Take

# Words per minute including the short breaks between speakers. Avoid extreme stretching.
PROFILES={"slow":(115,.74,.34),"extra_slow":(95,.68,.50)}


def word_count(text):
    return len(re.findall(r"[^\W_]+(?:['’\-][^\W_]+)*",text))


def direction(pace):
    if pace not in PROFILES:
        return ("Speak at a normal, unhurried French podcast pace. Listen to each other and pick up "
                "the other speaker’s thought. Let short reactions come quickly and let a new idea "
                "breathe. Keep everyday French phrasing and connected speech. Vary the rhythm "
                "with the meaning, without a fixed beat or an announcer voice.")
    target=PROFILES[pace][0]
    return (f"Speak slowly in French for language learners, about {target} words per minute. "
            "Keep French rhythm, liaisons and natural pitch. Let short thought groups breathe. "
            "Pause between speakers and longer after a question. Keep this relaxed tempo "
            "through the final goodbye. Do not rush, chant, or separate every syllable.")


def stretch(samples,speed):
    import imageio_ffmpeg
    # Supply guard silence for the pitch-preserving filter's look-ahead.
    guard=RATE//4
    source=np.pad(samples,(guard,guard)).astype("<f4")
    cmd=[imageio_ffmpeg.get_ffmpeg_exe(),"-nostdin","-v","error","-f","f32le",
         "-ar",str(RATE),"-ac","1","-i","pipe:0","-af",f"atempo={speed:.6f}",
         "-f","f32le","pipe:1"]
    result=subprocess.run(cmd,input=source.tobytes(),capture_output=True,check=True,timeout=30)
    out=np.frombuffer(result.stdout,"<f4")
    start=round(guard/speed)
    output=out[start:start+round(len(samples)/speed)]
    if abs(len(output)*speed-len(samples))>RATE*.02:
        raise ValueError("Audio stretch was incomplete")
    return output


def paced(take,scene,pace):
    if pace not in PROFILES:
        return take
    target,minimum,gap=PROFILES[pace]
    role=scene.get("role")
    if role in ("explanation","example") or scene.get("slow"):
        gap+=.20
        target*=.92
    elif role=="question":
        gap+=.42
    elif scene["fr"].endswith("?") or role in ("takeaway","thanks","goodbye"):
        gap+=.13
    elif role=="banter":
        gap*=.68
    pcm=np.asarray(take.pcm)
    # Avoid stacking new pauses on pauses already supplied by the voice model.
    indices=np.flatnonzero(abs(pcm)>.008)
    if not len(indices):
        raise ValueError("Cannot pace a silent recording")
    trailing=(len(pcm)-indices[-1]-1)/RATE
    needed=max(0,gap-trailing)
    # Blend very short reactions with normal delivery to preserve comic timing.
    expected=60*word_count(scene["fr"])/target
    duration=len(pcm)/RATE
    speed=min(1.,max(minimum,duration/max(.01,expected-needed)))
    if word_count(scene["fr"])<=3:
        speed=max(speed,.88)
    if speed<.97:
        pcm=stretch(pcm,speed)
    ratio=len(pcm)/len(take.pcm)
    silence=round(max(0,gap-trailing*ratio)*RATE)
    mouth=[[t*ratio,pose] for t,pose in take.mouth]
    if silence:
        mouth.append([len(pcm)/RATE,"rest"])
        pcm=np.pad(pcm,(0,silence))
    return Take(pcm,mouth,[t*ratio for t in take.beats])
