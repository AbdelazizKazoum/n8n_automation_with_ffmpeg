"""Run inside the editor via stdin after rendering the café episode."""
import json
import subprocess
import wave
from pathlib import Path
from urllib.request import urlopen

import numpy as np
from PIL import Image
from studio.episode import words

movie = Path("/videos/cafe-a1.mp4")
scenes = json.loads(Path("/lessons/cafe-a1.json").read_text())["scenes"]
starts = np.cumsum([0]+[round(s["duration"]*30) for s in scenes])
video, audio = json.loads(subprocess.check_output([
    "ffprobe","-v","error","-show_streams","-of","json",movie]))["streams"]
assert (video["codec_name"],video["width"],video["height"],video["r_frame_rate"])==("h264",1920,1080,"30/1")
assert int(video["nb_frames"]) == starts[-1]
assert audio["codec_name"]=="aac"
assert abs(float(audio["duration"])-float(video["duration"])) < 1/30
with urlopen("http://localhost:8000/watch/cafe-a1") as stream:
    assert int(stream.headers["Content-Length"]) == movie.stat().st_size
print("MP4",video["nb_frames"],video["duration"],audio["duration"],flush=True)


def decode(*args):
    return subprocess.check_output(["ffmpeg","-nostdin","-loglevel","error","-xerror","-i",
                                    movie,*args,"pipe:1"])


# Cross-check all turns against their individual samples in the two-voice WAV.
pcm = np.frombuffer(decode("-ar","24000","-f","f32le"),"<f4")
correlations=[]
with wave.open("/audio/episodes/cafe-a1.wav") as src:
    for i,scene in enumerate(scenes):
        if scene["type"]!="listen":
            continue
        assert len(scene["beats"])==len(words(scene["fr"]))
        assert scene["beats"]==sorted(scene["beats"])
        assert 0 <= scene["beats"][-1] < scene["duration"]
        assert all(0<=t<=scene["duration"] for t,_ in scene["mouth"])
        src.setpos(round(scene["start"]*24000))
        original=np.frombuffer(src.readframes((starts[i+1]-starts[i])*800),"<i2")
        actual=pcm[starts[i]*800:starts[i+1]*800]
        correlations.append(np.corrcoef(actual,original)[0,1])
assert min(correlations)>.94
print("Speech turns",len(correlations),"minimum correlation",round(min(correlations),4),flush=True)
# Check for time discontinuities where independently encoded sections join.
times = np.fromstring(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0",
    "-show_entries","packet=pts_time","-of","csv=p=0",movie]).decode(),sep="\n")
assert np.max(abs(np.sort(times)-np.arange(starts[-1])/30)) < .005

frames = np.frombuffer(decode("-vf","fps=2,scale=480:270","-pix_fmt","rgb24","-f","rawvideo"),
                      dtype=np.uint8).reshape(-1,270,480,3)
for i,s in enumerate(scenes):
    if s["type"]=="quiz":
        right=s["answer"]
        x=(0 if right else 240)+160
        y=round((385+145*right)/4)
        j=round(starts[i]/15)
        assert frames[j+4,y,x,0]>200 and frames[j+12,y,x,0]<161
    elif s["type"]=="practice":
        assert np.max(abs(pcm[(starts[i]+20)*800:(starts[i+1]-2)*800]))<.001
print("Timing, full decode, practice pauses and both answer reveals OK")
sheet = Image.new("RGB",(1440,1080))
for j,i in enumerate([0,2,4,10,11,12,18,23,25,30,35,40]):
    idx=round((starts[i]+(starts[i+1]-starts[i])*(.80 if i==40 else .57))/15-.5)
    sheet.paste(Image.fromarray(frames[idx]),(480*(j%3),270*(j//3)))
sheet.save("/videos/cafe-a1-preview.jpg",quality=95)
