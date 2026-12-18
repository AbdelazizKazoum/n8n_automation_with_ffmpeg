"""Render independent groups of whole scenes and mux a single continuous audio track."""
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
import subprocess
from PIL import Image
from .episode import render_frame, INK


def encode_part(args):
    file, scenes, frames, fps = args
    command = [
        "ffmpeg","-nostdin","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24",
        "-s","1920x1080","-r",str(fps),"-i","pipe:0","-c:v","libx264","-threads","2",
        "-preset","veryfast","-crf","17","-pix_fmt","yuv420p","-an",str(file)]
    blank = Image.new("RGB",(1920,1080),INK)
    with subprocess.Popen(command,stdin=subprocess.PIPE) as proc:
        for start, scene, levels, incoming, outgoing in scenes:
            for i, level in enumerate(levels):
                now = (start+i)/fps
                frame = render_frame(scene,i/fps,now,level,(start+i+1)/frames)
                # Short dips to navy mark the chapter breaks.
                ramp = min(i if incoming else 8, len(levels)-i if outgoing else 8)
                if ramp < 6:
                    frame = Image.blend(blank,frame,(ramp+1)/7)
                proc.stdin.write(frame.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Could not encode scene group")


def encode(work, parts, total, fps):
    groups = [[],[],[]]
    offset = 0
    for i,(scene,levels) in enumerate(parts):
        fade_in = i==0 or scene["type"] in ("title","end") or parts[i-1][0]["type"]=="title"
        fade_out = i==len(parts)-1 or parts[i+1][0]["type"] in ("title","end") or scene["type"]=="title"
        groups[offset*len(groups)//total].append((offset,scene,levels,fade_in,fade_out))
        offset += len(levels)
    jobs = [(work/f"part-{i}.mp4",group,total,fps) for i,group in enumerate(groups) if group]
    with ProcessPoolExecutor(max_workers=3,mp_context=get_context("spawn")) as pool:
        list(pool.map(encode_part,jobs))
    playlist = work / "segments.txt"
    playlist.write_text("".join(f"file {path.name}\n" for path,*_ in jobs))
    movie = work / "lesson.mp4"
    subprocess.run(["ffmpeg","-nostdin","-loglevel","error","-f","concat","-i",str(playlist),
                    "-i",str(work/"track.wav"),"-map","0:v","-map","1:a","-c:v","copy",
                    "-c:a","aac","-b:a","128k","-ar","48000","-movflags","+faststart",str(movie)],check=True)
    return movie
