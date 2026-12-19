"""CPU lesson renderer. The HTTP caller can select only a local lesson by ID."""
import json
import math
import os
from pathlib import Path
import re
import subprocess
import tempfile
import threading
import time
import wave

import numpy as np
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, constr
from fastapi.responses import FileResponse, Response
from io import BytesIO
from art import draw_frame as classic_frame
from studio.renderer import draw_frame as studio_frame

app = FastAPI()
lock = threading.Lock()
RATE, FPS = 24000, 30
SPF = RATE // FPS


def animation_mode():
    mode = os.environ.get("PODCAST_ANIMATION", "natural")
    if mode not in ("natural", "classic"):
        raise ValueError("PODCAST_ANIMATION must be natural or classic")
    return mode


class Request(BaseModel):
    lesson: constr(regex=r'^[a-z0-9][a-z0-9-]{0,60}$')


preview_lock=threading.Lock()


@app.post("/preview")
def preview(visuals:dict):
    from studio.episode import render_frame
    sample=dict(type="listen",shot="studio",role="welcome",speaker=0,podcast=True,
                fr="Bonjour !",en="Hello!",duration=3,mouth=[],visuals=visuals,
                _animation=animation_mode())
    try:
        with preview_lock:
            frame=render_frame(sample,1.2,1.2,0,0)
            out=BytesIO()
            # The animated speaker badge begins at y=758, outside the set preview.
            frame.crop((0,0,1920,755)).resize((1152,453)).save(out,"JPEG",quality=92)
            return Response(out.getvalue(),media_type="image/jpeg")
    except (TypeError,KeyError,AttributeError,ValueError) as exc:
        raise HTTPException(422,"Invalid preview settings") from exc


@app.get("/health")
def health():
    return {"ready": True, "rendering": lock.locked(), "podcast_animation": animation_mode()}


def lesson_path(lesson):
    if re.fullmatch("ep-[0-9a-f]{12}",lesson):
        return Path("/episodes") / lesson / "timeline.json"
    return Path("/lessons") / (lesson + ".json")


@app.get("/watch/{lesson}")
def watch(lesson: str):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,60}", lesson):
        raise HTTPException(404)
    path = Path("/videos") / (lesson + ".mp4")
    if not lesson_path(lesson).is_file() or path.is_symlink() or not path.is_file():
        raise HTTPException(404, "Lesson has not been rendered")
    return FileResponse(path, media_type="video/mp4")


def clip(scene, fade_in=True, fade_out=True):
    n = round(scene["duration"] * FPS)
    if not 1 <= n <= FPS * 600:
        raise ValueError("Invalid scene duration")
    pcm = np.zeros(n * SPF, dtype=np.float32)
    if "audio" in scene:
        name = scene["audio"]
        if not re.fullmatch(r'(?:episodes/)?[\w -]+\.wav', name):
            raise ValueError("Expected a WAV filename")
        source = Path("/audio") / name
        if source.is_symlink() or source.parent.is_symlink():
            raise ValueError("Symlinks are unsupported")
        with wave.open(str(source)) as src:
            if src.getparams()[:3] != (1, 2, RATE):
                raise ValueError("Use mono 24 kHz PCM16 WAV")
            src.setpos(round(RATE * scene.get("start", 0)))
            samples = np.frombuffer(src.readframes(len(pcm)), dtype="<i2")
            if len(pcm) - len(samples) > SPF:
                raise ValueError("Clip extends past end of audio")
            pcm[:len(samples)] = samples
        fade = np.linspace(0, 1, min(360, len(pcm)//2))
        if fade_in:
            pcm[:len(fade)] *= fade
        if fade_out:
            pcm[-len(fade):] *= fade[::-1]
    # A short, soft two-note cue distinguishes practice and answer reveals.
    if scene["type"] in ("practice", "quiz", "intro", "recall"):
        start = round(scene.get("reveal", 0) * RATE)
        for i, hz in enumerate([523.25, 784]):
            t = np.arange(int(.38 * RATE)) / RATE
            a = start + i * int(.115 * RATE)
            b = min(a + len(t), len(pcm))
            note = np.sin(2 * math.pi * hz * t) * np.exp(-11*t) * np.minimum(1, t*100)
            pcm[a:b] += 2400 * note[:b-a]
    return pcm


def continuous(left, right):
    return (left.get("audio") and left.get("audio") == right.get("audio")
            and abs(left.get("start", 0) + left["duration"] - right.get("start", 0)) < 1/RATE)


def render(lesson, work):
    draw_frame = studio_frame if lesson.get("design") == "paris" else classic_frame
    animated = lesson.get("design") in ("cafe","podcast")
    mode = animation_mode() if lesson.get("design") == "podcast" else "classic"
    parts = []
    total = 0
    with wave.open(str(work / "track.wav"), "wb") as track:
        track.setparams((1, 2, RATE, 0, "NONE", ""))
        scenes = lesson["scenes"]
        if lesson.get("design") == "podcast":
            from studio.direction import direct
            from studio.captions import layout
            scenes = direct(scenes)
            for scene in scenes:
                if scene["type"] in ("listen", "practice", "recall", "title", "end"):
                    layout(scene["fr"], scene["en"])
        for pos, scene in enumerate(scenes):
            before = scenes[pos-1] if pos else {}
            after = scenes[pos+1] if pos+1 < len(scenes) else {}
            if lesson.get("design") == "podcast":
                scene = dict(scene, podcast=True,visuals=lesson.get("visuals") or {})
            samples = clip(scene, not continuous(before, scene), not continuous(scene, after))
            track.writeframes(np.clip(samples, -32767, 32767).astype("<i2").tobytes())
            rms = np.sqrt(np.mean(samples.reshape(-1, SPF) ** 2, axis=1))
            if lesson.get("design") == "podcast" and mode == "natural":
                scene["_animation_raw_levels"] = np.clip(rms/4000, 0, 1)
            levels = np.clip(rms / max(300, np.percentile(rms, 95)), 0, 1)
            if animated or draw_frame is studio_frame:
                # Short smoothing window for a less jittery speaking pose.
                levels = np.convolve(np.pad(levels, 1), [.22,.56,.22], mode="valid")
            parts.append((scene, levels))
            total += len(levels)
    if animated:
        from studio.encode import encode
        # Keep camera motion and illustration time continuous across caption changes.
        start=0
        while start<len(parts):
            scene=parts[start][0]
            stop=start+1
            if "camera_duration" not in scene and scene.get("shot") in ("illustrated","portrait","medium"):
                while (stop<len(parts) and "camera_duration" not in parts[stop][0]
                       and all(parts[stop][0].get(key)==scene.get(key)
                               for key in ("shot","speaker","illustration"))):
                    stop+=1
                duration=sum(len(levels) for _,levels in parts[start:stop])/FPS
                reserve=0
                if lesson.get("design")=="podcast":
                    reserve=max(layout(segment["fr"],segment["en"])[-1] for segment,_ in parts[start:stop])
                offset=0
                for segment,levels in parts[start:stop]:
                    segment.update(camera_offset=offset,camera_duration=duration)
                    if reserve:
                        segment["caption_height"]=reserve
                    offset+=len(levels)/FPS
            start=stop
        if lesson.get("design") == "podcast":
            from studio.motion import prepare
            parts = prepare(parts, mode, FPS)
        return encode(work, parts, total, FPS), total/FPS
    movie = work / "lesson.mp4"
    command = [
        "ffmpeg", "-nostdin", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", "1920x1080", "-r", str(FPS), "-i", "pipe:0", "-i", str(work / "track.wav"),
        "-c:v", "libx264", "-threads", "4", "-preset", "veryfast", "-crf", "17",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-ar", "48000",
        "-movflags", "+faststart", str(movie)
    ]
    done = 0
    with subprocess.Popen(command, stdin=subprocess.PIPE) as proc:
        for scene, levels in parts:
            for i, level in enumerate(levels):
                frame = draw_frame(lesson, scene, i/FPS, done/FPS, level, (done+1)/total)
                proc.stdin.write(frame.tobytes())
                done += 1
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Video encoding failed")
    return movie, total/FPS


def read_lesson(source):
    """Reuse an existing audio timeline for a different set of camera and teaching cues."""
    lesson = json.loads(source.read_text())
    if "timeline" in lesson:
        name = lesson["timeline"]
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,60}", name):
            raise ValueError("Invalid timeline name")
        timeline = source.with_name(name + ".json")
        if timeline.is_symlink():
            raise ValueError("Timeline must be a regular file")
        scenes = json.loads(timeline.read_text())["scenes"]
        for index, cues in lesson.get("cues", {}).items():
            if not 0 <= int(index) < len(scenes):
                raise ValueError("Invalid scene index")
            scenes[int(index)].update(cues)
        lesson["scenes"] = scenes
    return lesson


@app.post("/render")
def run(job: Request):
    source = lesson_path(job.lesson)
    if not source.is_file() or source.is_symlink():
        raise HTTPException(404, "Unknown lesson")
    if not lock.acquire(blocking=False):
        raise HTTPException(409, "Editor busy")
    try:
        started = time.monotonic()
        target = Path("/videos") / (job.lesson + ".mp4")
        if target.exists():
            return {"status": "exists", "file": "/data/videos/" + target.name}
        with tempfile.TemporaryDirectory(dir="/videos", prefix=".lesson-") as tmp:
            movie, duration = render(read_lesson(source), Path(tmp))
            target.hardlink_to(movie)
        return {"status": "created", "file": "/data/videos/" + target.name,
                "duration": duration, "render_seconds": round(time.monotonic() - started, 2)}
    except (ValueError, KeyError, FileNotFoundError, wave.Error) as exc:
        raise HTTPException(422, str(exc)) from exc
    finally:
        lock.release()
