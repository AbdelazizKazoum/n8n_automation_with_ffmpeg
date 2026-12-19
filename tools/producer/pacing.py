"""Direct Gemini during recording. Only offline Piper takes use tempo filters."""
import re
import subprocess
import numpy as np

from narration import RATE, Take

# Offline Piper only: words per minute, minimum tempo and pause length.
PIPER_PROFILES={"slow":(115,.74,.34),"extra_slow":(95,.68,.50)}


def word_count(text):
    return len(re.findall(r"[^\W_]+(?:['’\-][^\W_]+)*",text))


def direction(pace):
    if pace=="slow":
        tempo=("Speak French at a calm, comfortable pace for beginners, a little slower than "
               "everyday conversation. Give listeners a short moment to absorb each new idea.")
    elif pace=="extra_slow":
        tempo=("Speak French at a very relaxed pace for first-time learners. Use short thought "
               "groups and leave more breathing room between ideas, especially after examples.")
    else:
        tempo="Speak at a normal, unhurried French podcast pace. Let new ideas breathe."
    return (tempo+" Sound like a friendly French teacher chatting with a close friend. "
            "Listen to the other person and respond to the emotion in their voice. "
            "Let brief reactions come easily. Vary your rhythm with the meaning. "
            "Keep natural French pronunciation, liaisons and connected speech within each phrase. "
            "Pause where a person would take a breath. Avoid rushing, stretching vowels, "
            "separating syllables or pausing after every word.")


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


def pace_piper(take,scene,pace):
    if pace not in PIPER_PROFILES:
        return take
    target,minimum,gap=PIPER_PROFILES[pace]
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
