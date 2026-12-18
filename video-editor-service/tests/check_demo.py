"""Smoke checks for the finished lesson. Run inside the editor via stdin."""
import hashlib
import sys
import json
from pathlib import Path
import subprocess
import urllib.request
import wave

import numpy as np

lesson = sys.argv[1] if len(sys.argv)>1 else "etre-a1"
assert lesson in ("etre-a1", "paris-a1")
movie = Path("/videos") / (lesson + ".mp4")
base = "http://127.0.0.1:8000"
with urllib.request.urlopen(base+"/watch/"+lesson) as stream:
    assert stream.headers.get_content_type() == "video/mp4"
    assert hashlib.sha256(stream.read()).digest() == hashlib.sha256(movie.read_bytes()).digest()
request = urllib.request.Request(base+"/render", data=json.dumps({"lesson":lesson}).encode(),
                                 headers={"Content-Type": "application/json"})
assert json.load(urllib.request.urlopen(request))["status"] == "exists"
streams = json.loads(subprocess.check_output([
    "ffprobe", "-v", "error", "-show_streams", "-of", "json", movie]))["streams"]
v, a = streams
assert (v["codec_name"], v["width"], v["height"], v["r_frame_rate"]) == ("h264",1920,1080,"30/1")
assert a["codec_name"] == "aac" and int(v["nb_frames"]) == 1344
assert abs(float(a["duration"]) - float(v["duration"])) < 1/30
print("Playback, duplicate protection and metadata OK",v["duration"],a["duration"])


def decode(*args):
    return subprocess.check_output(["ffmpeg","-v","error","-xerror","-i",movie,*args,"pipe:1"])


audio = np.frombuffer(decode("-ar","24000","-f","f32le"),dtype="<f4")
# Compare decoded speech with each original source one second into its excerpt.
for filename, offset, start in [("audio_1.wav",1,4), ("audio_2.wav",19.7,8.5)]:
    with wave.open("/audio/"+filename) as src:
        src.setpos(round(offset*24000))
        orig = np.frombuffer(src.readframes(24000),dtype="<i2")
    pos = round(start*24000)
    corr = np.corrcoef(orig, audio[pos:pos+24000])[0,1]
    print(filename, "speech correlation", round(corr, 4))
    assert corr > .95
assert np.max(np.abs(audio[33*24000:35*24000])) < .001
frames = np.frombuffer(decode("-vf","fps=1,scale=480:270","-pix_fmt","rgb24","-f","rawvideo"),
                       dtype=np.uint8).reshape(-1,270,480,3)
# The second option changes from cream to mint green after the countdown.
x,y = (300,120) if lesson == "etre-a1" else (162,133)
assert frames[39,y,x,0] > 200 and frames[42,y,x,0] < 150
assert frames[42,y,x,1] > 190
if lesson == "paris-a1":
    # Verify the quiz host changes pose while the answer is on screen.
    host = frames[41:44, 30:200, 270:450].astype(float)
    assert np.mean(abs(host[0] - host[1])) > 1
print("Practice silence, full decode and quiz reveal OK")
