"""Read-only integration checks. Pass one or more saved episode IDs; no MP4 is encoded."""
from copy import deepcopy
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
import wave

import numpy as np
from editor import render
from studio.captions import layout, words
from studio.episode import render_frame


for episode in sys.argv[1:]:
    lesson=json.loads((Path("/episodes")/episode/"timeline.json").read_text())
    original=deepcopy(lesson)
    expected=sum(round(s["duration"]*30) for s in lesson["scenes"])
    captured=[]

    def inspect(work,parts,total,fps):
        assert total==expected
        assert fps==30
        with wave.open(str(work/"track.wav")) as audio:
            assert audio.getnframes()==total*800
        # Exercise all captions and cameras, using original mouth/word timings and volume.
        for source,(scene,levels) in zip(original["scenes"],parts):
            for key in ("type","speaker","audio","start","duration","fr","en","beats","mouth"):
                assert source.get(key)==scene.get(key),key
            if scene["type"]=="listen":
                assert len(words(scene["fr"]))==len(scene["beats"])
                assert sorted(scene["beats"])==scene["beats"]
                assert all(0<=at<scene["duration"] for at in scene["beats"])
                fs,es,_,_,height=layout(scene["fr"],scene["en"])
                assert fs>=68 and es>=58 and height<=529
            for t in (min(.6,scene["duration"]/3), max(0,scene["duration"]-.3)):
                frame=render_frame(scene,t,t,float(levels[min(len(levels)-1,round(t*fps))]),.5)
                assert frame.size==(1920,1080)
                assert np.asarray(frame).std()>10
            captured.append(scene)
        return work/"unused.mp4"

    with TemporaryDirectory() as tmp, patch("studio.encode.encode",side_effect=inspect):
        render(lesson,Path(tmp))
    assert lesson==original,"Rendering changed the caller's saved lesson"
    print(episode, len(captured),"scenes: original audio, timing, captions, artwork and render integration OK")
