"""Read a saved episode and create separate before/after proofs. Never render its MP4.

Example (inside the editor image with source mounted):
  python3 compare_visuals.py /episodes/EP/timeline.json /videos/EP.mp4 /proof/new-review
All inputs can be mounted read-only. The output directory must not already exist.
"""
import argparse
from bisect import bisect_right
from io import BytesIO
import json
from pathlib import Path
import subprocess
import wave

import numpy as np
from PIL import Image, ImageDraw
from art import font
from studio.captions import layout
from studio.direction import direct
from studio.episode import render_frame
from studio.renderer import INK, PAPER, GOLD


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("timeline", type=Path)
    parser.add_argument("movie", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--samples", default="38,62,144")
    parser.add_argument("--motion", action="store_true", help="Also create a short silent motion comparison")
    args = parser.parse_args()
    lesson = json.loads(args.timeline.read_text())
    original = lesson["scenes"]
    scenes = direct(original)
    starts = np.cumsum([0]+[round(s["duration"]*30)/30 for s in original])
    samples = [float(t) for t in args.samples.split(",")]
    if any(t < 0 or t >= starts[-1] for t in samples):
        parser.error("Sample lies outside the episode")
    # Validate every caption before producing any output, not just selected frames.
    for s in scenes:
        if s["type"] == "listen":
            layout(s["fr"], s["en"])
    args.output.mkdir(parents=True, exist_ok=False)
    duration = float(starts[-1])

    def after(at):
        index = bisect_right(starts, at)-1
        scene = dict(scenes[index],podcast=True,visuals=lesson.get("visuals") or {})
        t = at-starts[index]
        volume = .2
        if scene.get("audio"):
            with wave.open(str(Path("/audio") / scene["audio"])) as audio:
                audio.setpos(round((scene.get("start",0)+t)*24000))
                data = np.frombuffer(audio.readframes(800),dtype="<i2").astype(float)
                if len(data):
                    volume = min(1,np.sqrt(np.mean(data**2))/4000)
        return render_frame(scene,t,at,volume,at/duration)

    def before(at):
        data = subprocess.check_output(["ffmpeg","-nostdin","-loglevel","error","-ss",str(at),
                "-i",str(args.movie),"-frames:v","1","-f","image2pipe","-vcodec","png","-"])
        return Image.open(BytesIO(data)).convert("RGB")

    def pair(left,right,title):
        sheet = Image.new("RGB",(1920,588),INK)
        d=ImageDraw.Draw(sheet)
        for x,text in ((24,"BEFORE · saved video"),(984,"AFTER · offline preview")):
            d.text((x,12),text,font=font(25),fill=GOLD)
        d.text((770,12),title,font=font(23),fill=PAPER)
        sheet.paste(left.resize((960,540),Image.Resampling.LANCZOS),(0,48))
        sheet.paste(right.resize((960,540),Image.Resampling.LANCZOS),(960,48))
        return sheet

    sheet=Image.new("RGB",(1920,588*len(samples)),INK)
    for i,at in enumerate(samples):
        left,right=before(at),after(at)
        pair(left,right,f"{at:.1f}s").save(args.output/f"comparison-{i+1}.jpg",quality=94)
        sheet.paste(pair(left,right,f"{at:.1f}s"),(0,588*i))
        right.save(args.output/f"after-{i+1}.png")
    sheet.save(args.output/"comparison.jpg",quality=94)

    # A labelled, synthetic stress case: deliberately longer than this baseline.
    stress=dict(type="listen",podcast=True,shot="studio",speaker=0,role="discussion",
                visuals=lesson.get("visuals") or {},duration=9,mouth=[[0,"soft"]],
                fr="Demain, nous allons prendre le train et retrouver nos amis devant la bibliothèque, puis nous irons au café ensemble.",
                en="Tomorrow we will take the train and meet our friends outside the library, then we will go to the café together.",
                beats=[i*.2 for i in range(22)])
    frame=render_frame(stress,2,2,.2,.5)
    frame.save(args.output/"caption-stress.png")
    mobile=Image.new("RGB",(438,390),INK)
    d=ImageDraw.Draw(mobile)
    d.text((24,24),"390 px · caption stress test",font=font(24),fill=GOLD)
    mobile.paste(frame.resize((390,219),Image.Resampling.LANCZOS),(24,90))
    d.text((24,341),"Synthetic text · full frame above",font=font(22),fill=PAPER)
    # Keep a true 390-pixel playback width; do not magnify only the captions.
    mobile.save(args.output/"phone-captions.png")

    if args.motion:
        # Four seconds per sample, at 15 fps, solely for reviewing calm motion.
        path=args.output/"comparison-motion.mp4"
        command=["ffmpeg","-nostdin","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24",
                 "-s","1920x588","-r","15","-i","pipe:0","-an","-c:v","libx264",
                 "-preset","veryfast","-crf","20","-pix_fmt","yuv420p","-movflags","+faststart",str(path)]
        with subprocess.Popen(command,stdin=subprocess.PIPE) as proc:
            for at in samples:
                reader=subprocess.Popen(["ffmpeg","-nostdin","-loglevel","error","-ss",str(at),
                      "-i",str(args.movie),"-t","4","-vf","fps=15,scale=960:540",
                      "-f","rawvideo","-pix_fmt","rgb24","pipe:1"],stdout=subprocess.PIPE)
                try:
                    for i in range(60):
                        data=reader.stdout.read(960*540*3)
                        if len(data)!=960*540*3:
                            raise ValueError("Not enough frames in baseline sample")
                        left=Image.frombytes("RGB",(960,540),data)
                        proc.stdin.write(pair(left,after(at+i/15),f"{at+i/15:.1f}s").tobytes())
                finally:
                    reader.stdout.close()
                    if reader.wait():
                        raise RuntimeError("Baseline decode failed")
            proc.stdin.close()
            if proc.wait():
                raise RuntimeError("Comparison encode failed")
    print("Wrote separate visual proofs to",args.output)


if __name__ == "__main__":
    main()
