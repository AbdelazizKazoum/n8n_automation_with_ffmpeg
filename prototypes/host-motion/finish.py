"""Mux unchanged audio, make labelled comparisons and verify the offline proof."""
import argparse
from bisect import bisect_right
from io import BytesIO
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time
import wave

import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, "/editor")
from art import font


def run(*args):
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", *map(str, args)], check=True)


def probe(path):
    return json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-count_frames", "-show_streams", "-show_format", "-of", "json", str(path)]))


def decode_audio(path):
    return subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", "24000", "-f", "s16le", "-"])


def frame_at(path, at):
    return Image.open(BytesIO(subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-ss", str(at), "-i", str(path), "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"]))).convert("RGB")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    out = args.output
    if (out/"after.mp4").exists():
        parser.error("Refusing to replace a finished proof")
    began = time.monotonic()
    manifest = json.loads((out/"public/manifest.json").read_text())
    prep = json.loads((out/"preparation.json").read_text())
    timing = json.loads((out/"render-timing.json").read_text())
    run("-i", out/"after-silent.mp4", "-i", out/"public/clip.wav", "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out/"after.mp4")
    for left, target, heading in (("before.mp4", "comparison.mp4", "BEFORE - saved episode"), ("control.mp4", "rig-comparison.mp4", "CONTROL - current Python rig")):
        graph = ("[0:v]scale=960:540,pad=960:594:0:54:color=0x191c2c," +
                 f"drawtext=fontfile=/usr/share/fonts/truetype/lato/Lato-Bold.ttf:text='{heading}':x=24:y=16:fontsize=25:fontcolor=0xffd18b[left];" +
                 "[1:v]scale=960:540,pad=960:594:0:54:color=0x191c2c," +
                 "drawtext=fontfile=/usr/share/fonts/truetype/lato/Lato-Bold.ttf:text='AFTER - Remotion layered rig':x=24:y=16:fontsize=25:fontcolor=0x85dfc7[right];[left][right]hstack[v]")
        run("-i", out/left, "-i", out/"after.mp4", "-filter_complex", graph,
            "-map", "[v]", "-map", "1:a:0", "-c:v", "libx264", "-threads", "2", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", out/target)

    # Reconstruct source PCM independently; validate every sample, not just duration.
    timeline = Path("/data/episodes")/manifest["episode"]/"timeline.json"
    source = json.loads(timeline.read_text())["scenes"]
    starts = np.cumsum([0] + [round(s["duration"]*30)/30 for s in source])
    recorded = {}
    expected = []
    for f in range(manifest["durationInFrames"]):
        now = manifest["sourceStart"] + f/30
        i = bisect_right(starts, now+1e-7)-1
        s = source[i]
        path = Path("/data/audio")/s["audio"]
        if path not in recorded:
            with wave.open(str(path)) as w:
                recorded[path] = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2")
        at = round((s["start"]+now-starts[i])*24000)
        expected.append(recorded[path][at:at+800])
    expected = np.concatenate(expected)
    with wave.open(str(out/"public/clip.wav")) as w:
        actual = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2")
    assert np.array_equal(actual, expected), "Source audio samples changed"
    assert len(actual) == 720000
    audio_before = decode_audio(out/"before.mp4")
    audio_after = decode_audio(out/"after.mp4")
    assert audio_before == audio_after, "Comparison soundtracks differ"
    aac = np.frombuffer(audio_after, dtype="<i2")[:len(actual)]
    correlation = float(np.corrcoef(actual, aac)[0, 1])
    assert correlation > .99
    checked = {}
    for name in ("before.mp4", "control.mp4", "after.mp4", "comparison.mp4", "rig-comparison.mp4"):
        info = probe(out/name)
        video = next(s for s in info["streams"] if s["codec_type"] == "video")
        audio = next(s for s in info["streams"] if s["codec_type"] == "audio")
        assert int(video["nb_read_frames"]) == 900
        assert video["r_frame_rate"] == "30/1"
        assert float(info["format"]["duration"]) == 30
        assert abs(float(audio["duration"])-30) < .002
        assert video["width"] == 1920
        assert video["height"] == (594 if "comparison" in name else 1080)
        checked[name] = dict(frames=900, duration=30, size=[video["width"], video["height"]])
    for name, expected_hash in prep["sourceFiles"].items():
        with (Path("/data")/name).open("rb") as f:
            assert hashlib.file_digest(f, "sha256").hexdigest() == expected_hash

    sheet = Image.new("RGB", (1920, 594*4), "#191c2c")
    for row, at in enumerate((1.5, 6.2, 12.5, 26)):
        pair = frame_at(out/"rig-comparison.mp4", at)
        sheet.paste(pair, (0, row*594))
        ImageDraw.Draw(sheet).text((800, row*594+17), f"{at:.1f} s", font=font(24), fill="white")
    sheet.save(out/"review.jpg", quality=93)
    (out/"review.html").write_text('''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Speak French Easy · host motion proof</title>
<style>body{background:#191c2c;color:#fff1d9;font:18px system-ui;margin:32px auto;max-width:1500px;padding:0 24px}h1{font-size:28px}button,select{font:inherit;padding:10px;border-radius:8px;background:#85dfc7;color:#191c2c;border:0}main{display:grid;grid-template-columns:1fr 1fr;gap:20px}video{width:100%;background:#000}label{display:block;margin-bottom:12px}p{line-height:1.5}a{color:#85dfc7}@media(max-width:800px){main{grid-template-columns:1fr}}</style>
<h1>Speak French Easy · 30-second host motion proof</h1><p>Saved recording at its original speed. Review the heads, eyelids, eye contact, shoulders and forearms. The control uses current caption and teaching graphics.</p>
<p><button id="play">Play / pause both</button> <button id="restart">Restart</button> <select id="source" aria-label="Comparison baseline"><option value="control.mp4">Current Python rig (control)</option><option value="before.mp4">Saved finished episode</option></select></p>
<main><section><label id="leftlabel">Current Python rig</label><video id="left" src="control.mp4" muted playsinline controls preload="metadata"></video></section><section><label>Remotion layered rig · audio enabled</label><video id="right" src="after.mp4" playsinline controls preload="metadata"></video></section></main>
<p><a href="comparison.mp4">Saved episode vs prototype video</a> · <a href="rig-comparison.mp4">Current rig vs prototype video</a> · <a href="after.mp4">Full-size prototype</a> · <a href="review.jpg">Review sheet</a></p>
<script>const l=document.querySelector('#left'),r=document.querySelector('#right');document.querySelector('#play').onclick=()=>{if(r.paused){l.currentTime=r.currentTime;Promise.all([l.play(),r.play()]).catch(()=>{});}else{l.pause();r.pause();}};document.querySelector('#restart').onclick=()=>{l.currentTime=r.currentTime=0;};document.querySelector('#source').onchange=e=>{l.onloadedmetadata=()=>{l.currentTime=r.currentTime;if(!r.paused)l.play().catch(()=>{});};l.src=e.target.value;document.querySelector('#leftlabel').textContent=e.target.selectedOptions[0].textContent;};r.onseeking=()=>{l.currentTime=r.currentTime;};r.onpause=()=>l.pause();r.onplay=()=>{l.currentTime=r.currentTime;l.play().catch(()=>{});};r.ontimeupdate=()=>{if(l.readyState>0&&Math.abs(l.currentTime-r.currentTime)>.09)l.currentTime=r.currentTime;};</script></html>''')
    report = dict(audioSamplesExactlyMatchSource=True, audioBeforeAfterDecodedIdentical=True,
                  audioCorrelationWithUncompressedSource=round(correlation, 6),
                  sourceFilesUnchanged=True, checkedMedia=checked,
                  controlRenderSeconds=prep["controlRenderSeconds"], remotion=timing,
                  finishAndVerificationSeconds=round(time.monotonic()-began, 2))
    (out/"verification.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report))


if __name__ == "__main__":
    main()
