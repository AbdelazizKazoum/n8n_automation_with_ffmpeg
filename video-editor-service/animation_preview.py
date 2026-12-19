"""Offline full-episode natural/classic comparison; source media stay read-only."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import time
from unittest.mock import patch
import wave

from editor import render
from studio.captions import caption
from studio.encode import encode
from studio.episode import render_frame


def fingerprint(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def pcm(path):
    return subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-i", str(path),
                                    "-vn", "-f", "s16le", "-"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("timeline", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    lesson = json.loads(args.timeline.read_text())
    if lesson.get("design") != "podcast":
        parser.error("Choose a saved podcast timeline")
    snapshot = deepcopy(lesson)
    paths = {args.timeline} | {Path("/audio")/s["audio"] for s in lesson["scenes"] if s.get("audio")}
    job = args.timeline.with_name("job.json")
    if job.is_file():
        paths.add(job)
    old_hashes = {str(path): fingerprint(path) for path in sorted(paths)}
    args.output.mkdir(parents=True, exist_ok=False)
    expected = sum(round(s["duration"]*30) for s in lesson["scenes"])
    reports, text, stills = {}, {}, {}
    for mode in ("classic", "natural"):
        work = args.output/mode
        work.mkdir()
        text[mode], stills[mode] = {}, {}

        def inspect(directory, parts, total, fps):
            assert total == expected and fps == 30
            offset = 0
            for i, (scene, levels) in enumerate(parts):
                source = snapshot["scenes"][i]
                for key in ("type", "speaker", "audio", "start", "duration", "fr", "en", "beats", "mouth"):
                    assert source.get(key) == scene.get(key), key
                at = min(len(levels)-1, 18)
                t, now = at/fps, (offset+at)/fps
                frame = render_frame(scene, t, now, float(levels[at]), (offset+at+1)/total)
                if scene["type"] == "listen":
                    top = 1080-caption(scene["fr"], scene["en"], -1, scene.get("caption_height", 0)).height
                    # Speaker badge ends above this crop; all teaching text is covered.
                    text[mode][i] = hashlib.sha256(frame.crop((0, top+40, 1920, 1069)).tobytes()).hexdigest()
                    if mode == "natural":
                        assert scene.get("_animation") == "natural"
                    else:
                        assert "_animation" not in scene
                else:
                    text[mode][i] = hashlib.sha256(frame.tobytes()).hexdigest()
                if i % 4 == 1 or scene["type"] != "listen":
                    frame.save(work/f"scene-{i:03}.png")
                    stills[mode][i] = hashlib.sha256(frame.tobytes()).hexdigest()
                offset += len(levels)
            return encode(directory, parts, total, fps)

        began = time.monotonic()
        with patch.dict("os.environ", {"PODCAST_ANIMATION": mode}), patch("studio.encode.encode", side_effect=inspect):
            movie, duration = render(lesson, work)
        assert lesson == snapshot, "Render mutated the caller's timeline"
        info = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-count_frames", "-show_streams", "-show_format", "-of", "json", str(movie)]))
        video = next(s for s in info["streams"] if s["codec_type"] == "video")
        assert int(video["nb_read_frames"]) == expected
        assert (video["width"], video["height"], video["r_frame_rate"]) == (1920, 1080, "30/1")
        assert abs(float(info["format"]["duration"])-duration) < .05
        with wave.open(str(work/"track.wav")) as wav:
            assert wav.getnframes() == expected*800 and wav.getframerate() == 24000
        reports[mode] = dict(seconds=duration, frames=expected, renderSeconds=round(time.monotonic()-began, 2),
                             trackSha256=fingerprint(work/"track.wav"))
        print(json.dumps({"mode": mode, **reports[mode]}), flush=True)
    assert reports["classic"]["trackSha256"] == reports["natural"]["trackSha256"]
    assert pcm(args.output/"classic/lesson.mp4") == pcm(args.output/"natural/lesson.mp4")
    assert text["classic"] == text["natural"], "Caption/teaching text or non-dialogue graphics changed"
    assert old_hashes == {str(path): fingerprint(path) for path in sorted(paths)}
    graph = ("[0:v]scale=960:540,pad=960:594:0:54:color=0x191c2c,"
             "drawtext=fontfile=/usr/share/fonts/truetype/lato/Lato-Bold.ttf:text='CLASSIC - fallback':x=24:y=16:fontsize=25:fontcolor=0xffd18b[a];"
             "[1:v]scale=960:540,pad=960:594:0:54:color=0x191c2c,"
             "drawtext=fontfile=/usr/share/fonts/truetype/lato/Lato-Bold.ttf:text='NATURAL - integrated animation':x=24:y=16:fontsize=25:fontcolor=0x85dfc7[b];[a][b]hstack[v]")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(args.output/"classic/lesson.mp4"),
                    "-i", str(args.output/"natural/lesson.mp4"), "-filter_complex", graph, "-map", "[v]", "-map", "1:a:0",
                    "-c:v", "libx264", "-threads", "2", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
                    "-c:a", "copy", "-movflags", "+faststart", str(args.output/"comparison.mp4")], check=True)
    report = dict(modes=reports, inputFilesUnchanged=True, timelineUnchanged=True,
                  audioTracksIdentical=True, decodedAudioIdentical=True, captionsAndExercisesIdentical=True,
                  sourceFiles=old_hashes)
    (args.output/"verification.json").write_text(json.dumps(report, indent=2))
    print("Full-episode natural/classic comparison verified", flush=True)


if __name__ == "__main__":
    main()
