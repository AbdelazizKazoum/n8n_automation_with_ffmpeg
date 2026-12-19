"""Export an isolated, read-only saved-dialogue proof using the existing editor image.

Mount this directory at /prototype, editor source at /editor, source assets at
/data (read-only), and a preview parent at /proof. No producer or API calls.
"""
import argparse
from bisect import bisect_right
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time
import wave
from unittest.mock import patch
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, "/editor")
from studio.captions import caption, layout, words
from studio.decor import foreground
from studio.direction import direct
from studio.episode import render_frame, stamp
from studio.hosts import arm, body, expression, portrait
from studio.performance import mouth
from studio.sets import set_image
from studio.story import illustrate
from studio.podcast import flashcard
from studio.vector import layer

FPS = 30


def run(*args):
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", *map(str, args)], check=True)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("episode")
    parser.add_argument("output", type=Path)
    parser.add_argument("--start", type=float, default=1697/30)
    parser.add_argument("--seconds", type=float, default=30)
    args = parser.parse_args()
    began = time.monotonic()
    timeline = Path("/data/episodes") / args.episode / "timeline.json"
    movie = Path("/data/videos") / (args.episode + ".mp4")
    original = json.loads(timeline.read_text())
    lesson = deepcopy(original)
    scenes = direct(lesson["scenes"])
    starts = np.cumsum([0] + [round(s["duration"]*FPS)/FPS for s in scenes])
    start_frame = round(args.start*FPS)
    count = round(args.seconds*FPS)
    start, end = start_frame/FPS, (start_frame+count)/FPS
    if not 0 <= start < end <= starts[-1]:
        parser.error("Segment outside saved timeline")
    selected = [i for i in range(len(scenes)) if starts[i] < end and starts[i+1] > start]
    if any(scenes[i]["type"] != "listen" for i in selected):
        parser.error("This proof supports saved dialogue scenes only")
    visuals = lesson.get("visuals")
    if not visuals:
        parser.error("Choose an episode with a saved visual preset")
    paths = {timeline, movie}
    audio = {}
    for i in selected:
        s = scenes[i]
        layout(s["fr"], s["en"])
        if len(s["beats"]) != len(words(s["fr"])):
            parser.error("Word timing contract differs from caption")
        path = Path("/data/audio") / s["audio"]
        paths.add(path)
        if path not in audio:
            with wave.open(str(path)) as wav:
                if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) != (1, 2, 24000):
                    parser.error("Expected existing mono PCM16 24 kHz recording")
                audio[path] = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2")
        if round((s["start"]+s["duration"])*24000) > len(audio[path]):
            parser.error("Saved recording is shorter than its timeline")
        if any(not 0 <= at < s["duration"] for at, _ in s["mouth"]):
            parser.error("Mouth cue outside saved scene")
    hashes = {str(p.relative_to("/data")): digest(p) for p in sorted(paths)}
    args.output.mkdir(parents=True, exist_ok=False)
    public = args.output / "public"
    public.mkdir()
    layers = public / "layers"
    layers.mkdir()
    set_image(visuals["background"], visuals["lighting"], True).save(public/"background.png")
    foreground().save(public/"foreground.png")

    # Reuse actual art; only split brows/glasses from the expression SVG.
    # Eyes are the same vector geometry, animated continuously in React.
    for right, name in enumerate(("emma", "lucas")):
        style = visuals[name]
        outfit, color = style.get("outfit"), style.get("color")
        if (outfit, color) == (("knit", "#288989") if right else ("blazer", "#f36954")):
            outfit = color = None
        body(right, outfit, color).save(layers/f"{right}-body.png")
        portrait(right, style.get("headphones", True), style.get("hair"), style.get("earrings", True)).save(layers/f"{right}-head.png")
        for point in (False, True):
            arm(right, point, color, style.get("watch", False)).save(layers/f"{right}-arm-{int(point)}.png")
        with patch("studio.hosts.layer", side_effect=lambda *a, **kw: a[2]):
            svg = expression.__wrapped__(right, False, 0, 0, style.get("glasses"))
        root = ET.fromstring("<svg>" + svg + "</svg>")
        glasses = "".join(ET.tostring(e, encoding="unicode") for e in list(root)[2:])
        layer(470, 579, glasses).save(layers/f"{right}-glasses.png")
        for shape in ("rest", "shut", "teeth", "round", "hush", "wide", "soft", "narrow", "open", "smile"):
            for stress in (0, 1):
                mouth(right, shape, stress).save(layers/f"{right}-mouth-{shape}-{stress}.png")
        stamp(right).save(layers/f"{right}-badge.png")

    # Preserve speech across caption chunks: no new gesture on every subtitle.
    turns = []
    for i, s in enumerate(scenes):
        if s["type"] != "listen":
            continue
        if turns and turns[-1]["speaker"] == s["speaker"] and abs(turns[-1]["end"]-starts[i]) < .001:
            turns[-1]["end"] = float(starts[i+1])
            turns[-1]["beats"].extend(float(starts[i]+b) for b in s["beats"])
        else:
            turns.append(dict(start=float(starts[i]), end=float(starts[i+1]), speaker=s["speaker"], beats=[float(starts[i]+b) for b in s["beats"]]))

    exported = []
    for j, i in enumerate(selected):
        scene = dict(scenes[i], podcast=True, visuals=visuals)
        # Keep a single held two-shot except where a teaching panel needs space.
        # The existing camera choice is retained in metadata for the review.
        teaching = original["scenes"][i].get("shot") not in ("studio", "medium", "portrait", "speaker", "cafe", None)
        if not teaching:
            scene["shot"] = "studio"
        turn = next(t for t in turns if t["start"] <= starts[i]+.001 < t["end"])
        # Hold the reserved caption area through the entire speaker turn.
        scene["caption_height"] = max(
            caption(s["fr"], s["en"], -1, s.get("caption_height", 0)).height
            for k, s in enumerate(scenes)
            if s["type"] == "listen" and turn["start"] <= starts[k]+.001 < turn["end"])
        for idx in range(-1, len(scene["beats"])):
            panel = caption(scene["fr"], scene["en"], idx, scene.get("caption_height", 0))
            panel.save(public/f"caption-{j}-{idx}.png")
        top = 1080-panel.height
        if teaching:
            graphic = illustrate(scene, scene.get("camera_offset", 0)) if scene.get("shot") == "illustrated" else flashcard(scene, 0)
            graphic.save(public/f"teaching-{j}.png")
        exported.append(dict(index=j, sourceIndex=i, start=float(starts[i]), end=float(starts[i+1]),
                             scene=scene, top=top, teaching=teaching, turn=turn))

    # Assemble exactly the same 800 source samples per video frame used by the
    # current renderer. No tempo filter, silence insertion, stretching or API.
    samples, frames = [], []
    for f in range(count):
        now = (start_frame+f)/FPS
        i = bisect_right(starts, now+1e-7)-1
        scene = scenes[i]
        t = now-starts[i]
        offset = round((scene["start"]+t)*24000)
        data = audio[Path("/data/audio")/scene["audio"]][offset:offset+800]
        if len(data) != 800:
            raise ValueError("Incomplete audio frame")
        samples.append(data)
        level = float(min(1, np.sqrt(np.mean(data.astype(float)**2))/4000))
        frames.append(dict(scene=selected.index(i), t=float(t), now=now, level=level))
    pcm = np.concatenate(samples)
    with wave.open(str(public/"clip.wav"), "wb") as wav:
        wav.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
        wav.writeframes(pcm.tobytes())
    manifest = dict(fps=FPS, durationInFrames=count, width=1920, height=1080,
                    sourceStart=start, sourceEnd=end, episode=args.episode,
                    visuals=visuals, scenes=exported, frames=frames)
    (public/"manifest.json").write_text(json.dumps(manifest, ensure_ascii=False))
    run("-ss", start, "-i", movie, "-i", public/"clip.wav", "-map", "0:v:0", "-map", "1:a:0",
        "-t", count/FPS, "-r", FPS, "-c:v", "libx264", "-preset", "veryfast", "-crf", 18,
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", args.output/"before.mp4")
    # A control from current source, sharing the prototype's held cameras. This
    # separates rig improvements from changes in old saved video/caption design.
    control_start = time.monotonic()
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080", "-r", str(FPS), "-i", "pipe:0", "-i", str(public/"clip.wav"), "-c:v", "libx264", "-threads", "2", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(args.output/"control.mp4")]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for f, frame in enumerate(frames):
            scene = dict(exported[frame["scene"]]["scene"])
            if not exported[frame["scene"]]["teaching"]:
                scene["shot"] = "studio"
            proc.stdin.write(render_frame(scene, frame["t"], frame["now"], frame["level"], (start_frame+f)/round(starts[-1]*FPS)).tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Control render failed")
    control_seconds = time.monotonic()-control_start
    assert original == lesson
    assert hashes == {str(p.relative_to("/data")): digest(p) for p in sorted(paths)}
    report = dict(sourceFiles=hashes, fps=FPS, frames=count, seconds=count/FPS,
                  audioSamples=len(pcm), sampleRate=24000, sourceSpeed=1,
                  pcmSha256=hashlib.sha256(pcm.tobytes()).hexdigest(),
                  prepareAndControlSeconds=round(time.monotonic()-began, 2),
                  controlRenderSeconds=round(control_seconds, 2), sourceFilesUnchanged=True)
    (args.output/"preparation.json").write_text(json.dumps(report, indent=2))
    print(json.dumps({k:v for k,v in report.items() if k != "sourceFiles"}))


if __name__ == "__main__":
    main()
