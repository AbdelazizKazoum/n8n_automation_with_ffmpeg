"""Check the MP4, caption and animation timing of a generated podcast."""
import json
from pathlib import Path
import re
import subprocess
import sys
import wave
from urllib.request import urlopen

import numpy as np
from studio.episode import words


episode = sys.argv[1]
assert re.fullmatch("ep-[0-9a-f]{12}", episode)
root = Path("/episodes") / episode
movie = Path("/videos") / (episode + ".mp4")
timeline = json.loads((root / "timeline.json").read_text())
scenes = timeline["scenes"]
starts = np.cumsum([0] + [round(s["duration"] * 30) for s in scenes])
streams = json.loads(subprocess.check_output([
    "ffprobe", "-v", "error", "-show_streams", "-of", "json", movie]))["streams"]
video, audio = streams
assert (video["codec_name"], video["width"], video["height"], video["r_frame_rate"]) == ("h264",1920,1080,"30/1")
assert int(video["nb_frames"]) == starts[-1]
assert audio["codec_name"] == "aac"
assert abs(float(video["duration"]) - float(audio["duration"])) < 1/30
with urlopen("http://localhost:8000/watch/" + episode) as res:
    assert int(res.headers["Content-Length"]) == movie.stat().st_size
print(episode, video["nb_frames"], "frames", video["duration"], "seconds", timeline["voice_provider"])


def decode(*args):
    return subprocess.check_output(["ffmpeg", "-nostdin", "-loglevel", "error", "-xerror", *args, "pipe:1"])


def stamp(frame):
    ms = round(int(frame) * 1000 / 30)
    return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}"


pcm = np.frombuffer(decode("-i", movie, "-ar", "24000", "-f", "f32le"), "<f4")
# Sample the solid part of the on-screen name badge on every decoded frame.
# Emma's coral has red > green. Lucas's mint has green > red, even during fades.
badges = np.frombuffer(decode("-i", movie, "-vf", "crop=6:6:848:786",
                            "-vsync", "0", "-pix_fmt", "rgb24", "-f", "rawvideo"), "u1")
badge_rgb = badges.reshape(-1,36,3).mean(axis=1)
assert len(badge_rgb)==starts[-1]
correlations = []
speakers = set()
subs = {"en": [], "fr": []}
with wave.open("/audio/episodes/" + episode + ".wav") as src:
    for i, s in enumerate(scenes):
        start, end = starts[i:i+2]
        sound = pcm[start*800:end*800]
        if s["type"] == "listen":
            speakers.add(s["speaker"])
            difference=badge_rgb[start:end,0]-badge_rgb[start:end,1]
            assert np.all(difference * (1 if s["speaker"]==0 else -1)>0), f"Speaker badge mismatch in scene {i}"
            assert len(s["beats"]) == len(words(s["fr"]))
            assert 0 <= s["beats"][0] <= s["beats"][-1] < s["duration"]
            assert all(0 <= t <= s["duration"] for t, _ in s["mouth"])
            src.setpos(round(s["start"] * 24000))
            reference = np.frombuffer(src.readframes(len(sound)), "<i2")
            correlations.append(np.corrcoef(sound, reference)[0,1])
            for lang, entries in subs.items():
                entries.append(f"{len(entries)+1}\n{stamp(start)} --> {stamp(end)}\n{s[lang]}\n\n")
        if s["type"] == "practice":
            assert np.max(abs(sound[20*800:-2*800])) < .001
        if s["type"] == "quiz":
            right = s["answer"]
            x, y = (0 if right % 2 else 960) + 620, 385 + 145*right
            for offset in (2, 6):
                rgb = decode("-ss", str(start/30+offset), "-i", movie, "-frames:v", "1",
                             "-vf", f"crop=4:4:{x}:{y}", "-pix_fmt", "rgb24", "-f", "rawvideo")
                assert (rgb[0] > 190) == (offset < s["reveal"])
assert speakers == {0, 1}
assert np.min(correlations) > .94
for lang, entries in subs.items():
    assert (root / (lang + ".srt")).read_text() == "".join(entries)
print(len(correlations), "turns, minimum audio correlation", round(min(correlations),4))
print("Playback, bilingual subtitles, speaker badges and speech timing OK")
