"""Local browser/Whisper stages and verified exports for the Reels queue."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import wave

from shorts_store import load, save
from shorts_backgrounds import save_appearance


REPO = Path(os.environ.get("SHORTS_REPO", "/repo"))
BUILDER = REPO / "prototypes/french-conversation/desk-cast/build.mjs"
ALIGNER = REPO / "prototypes/french-conversation/voiced-test/align.py"
RENDERER = Path(__file__).with_name("shorts_render.mjs")


class PodcastDurationError(ValueError):
    pass


class AlignmentError(ValueError):
    pass


def alignment_issue(stderr):
    """Only recognized categories/turn numbers reach the UI, never raw stderr."""
    issue = dict(status="error", stage="align", code="local_failure",
                 message="Local alignment failed. Check Whisper and the saved recording; retry reuses the audio.")
    word = re.search(r"ValueError: Unverified word in turn (\d+)(?: at (\d+(?:\.\d+)?)s)?\s*$", stderr)
    turn = re.search(r"ValueError: (?:Could not verify the recording for line|Missing audio between lines) (\d+)", stderr)
    if word:
        issue.update(code="word_mismatch", turn=int(word[1]))
        timing = ""
        if word[2]:
            issue["seconds"] = float(word[2])
            timing = f" around {float(word[2]):.1f}s"
        issue["message"] = f"Saved audio/transcript could not verify a word in turn {word[1]}{timing}. Review Saved audio and Script before retrying. Recording retained."
    elif turn:
        issue.update(code="turn_mismatch", turn=int(turn[1]),
                     message=f"Saved audio/transcript could not verify turn {turn[1]}. Review Saved audio and Script before retrying. Recording retained.")
    elif "HTTP Error 503" in stderr:
        issue.update(code="whisper_loading", message="Whisper is still loading. Wait until its readiness URL returns ready, then retry saved work.")
    elif "HTTP Error 404" in stderr:
        issue.update(code="whisper_audio_missing", message="Whisper cannot find the saved WAV. Check the shared assets mount, then retry saved work.")
    elif "HTTP Error 500" in stderr:
        issue.update(code="whisper_error", message="Whisper failed while transcribing the saved WAV. Check the Whisper service logs, then retry saved work.")
    elif any(value in stderr for value in ("Connection refused", "Name or service not known", "Temporary failure in name resolution")):
        issue.update(code="whisper_unavailable", message="Whisper is unreachable. Start whisper-service and check its readiness, then retry saved work.")
    elif "timed out" in stderr or "TimeoutError" in stderr:
        issue.update(code="whisper_timeout", message="Local transcription timed out. Check Whisper performance before retrying saved work; recording retained.")
    elif "Recording differs from the script" in stderr or "does not match the reviewed dialogue" in stderr:
        issue.update(code="transcript_mismatch", message="The saved transcript does not match the script closely enough. Review Saved audio and Script before retrying.")
    elif "The recording is silent" in stderr or "Expected the original 24 kHz mono recording" in stderr:
        issue.update(code="invalid_recording", message="The saved WAV is silent or has an unexpected audio format. Inspect Saved audio before retrying.")
    elif "Saved alignment review" in stderr or "Invalid saved alignment review" in stderr:
        issue.update(code="review_invalid", message="The saved listening review is invalid or its input files changed. Review the audio and script again before confirming.")
    return issue


def check_podcast_duration(folder):
    if not (folder / "job.json").is_file():
        return
    if load(folder / "job.json")["settings"].get("format") == "podcast":
        with wave.open(str(folder / "dialogue.wav"), "rb") as audio:
            if audio.getnframes() / audio.getframerate() > 300:
                raise PodcastDurationError("Podcast recording exceeds five minutes. Create a new job with a shorter target; audio is never cut or sped up.")


def run(args, timeout, env=None):
    completed = subprocess.run(args, capture_output=True, text=True, timeout=timeout, env=env)
    if completed.returncode:
        # Never propagate model responses, embedded audio/HTML or subprocess environment.
        raise ValueError("Local media step failed; inspect the job's saved inputs and validation report")
    return completed.stdout


def preflight(folder):
    prepare_appearance(folder)
    run(["node", str(BUILDER), str(folder), "--script="+str(folder), "--appearance="+str(folder / "appearance.json")], 60)
    run(["node", str(RENDERER), "preflight", str(folder)], 120)


def align(folder):
    check_podcast_duration(folder)
    env = dict(os.environ, WHISPER_AUDIO_PATH="/data/french-conversation/jobs/"+folder.name+"/dialogue.wav")
    try:
        completed = subprocess.run(["python", str(ALIGNER), str(folder)], capture_output=True, text=True, timeout=600, env=env)
        issue = alignment_issue(completed.stderr) if completed.returncode else None
    except subprocess.TimeoutExpired:
        issue = alignment_issue("TimeoutError")
    if issue:
        save(folder / "alignment-validation.json", issue)
        raise AlignmentError(issue["message"])
    timeline = load(folder / "timeline.json")
    save(folder / "alignment-validation.json", dict(status="passed", stage="align", turns=len(timeline["turns"]),
                                                   seconds=timeline["duration"], match=timeline["alignmentMatch"],
                                                   listeningReviewedWords=timeline.get("listeningReviewedWords", [])))
    return timeline


def render(folder):
    check_podcast_duration(folder)
    prepare_appearance(folder)
    run(["node", str(BUILDER), str(folder), "--recording="+str(folder), "--appearance="+str(folder / "appearance.json")], 60)
    run(["node", str(RENDERER), "render", str(folder)], 5400)


def prepare_appearance(folder):
    if (folder / "job.json").is_file():
        settings = load(folder / "job.json")["settings"]
        if settings.get("background_image") and not (folder / "background.jpg").is_file():
            raise ValueError("The job's saved background image is missing")
        save_appearance(folder, settings)
    elif not (folder / "appearance.json").is_file():
        save_appearance(folder, {})


def export(store, job):
    folder = store.folder(job["id"])
    check_podcast_duration(folder)
    timeline = load(folder / "timeline.json")
    # Decode both streams fully, then check stream dimensions, counts and clock agreement.
    run(["ffmpeg", "-v", "error", "-i", str(folder / "video.mp4"), "-f", "null", "-"], 300)
    probe = json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json",
                           str(folder / "video.mp4")], 30))
    video = next(s for s in probe["streams"] if s["codec_type"] == "video")
    audio = next(s for s in probe["streams"] if s["codec_type"] == "audio")
    duration = timeline["duration"]
    podcast = job["settings"].get("format") == "podcast"
    if podcast and max(duration, float(video["duration"]), float(audio["duration"])) > 300:
        raise PodcastDurationError("Podcast export exceeds five minutes. Create a new job with a shorter target; audio is never cut or sped up.")
    within_range = 25 <= duration <= 300 if podcast else 90 <= duration <= 120
    if (video["width"], video["height"], video["codec_name"], video["pix_fmt"]) != (1080, 1920, "h264", "yuv420p"):
        raise ValueError("Unexpected Reels video format")
    if (audio["codec_name"], int(audio["sample_rate"]), audio["channels"]) != ("aac", 48000, 1):
        raise ValueError("Unexpected Reels audio format")
    if abs(float(video["duration"])-duration) > .12 or abs(float(audio["duration"])-duration) > .12:
        raise ValueError("The exported picture and recording clocks differ")
    if abs(float(video.get("start_time", 0))) > .001 or abs(float(audio.get("start_time", 0))) > .001:
        raise ValueError("Unexpected media start offset")
    audio_hash = hashlib.sha256((folder / "dialogue.wav").read_bytes()).hexdigest()
    if audio_hash != timeline["audioSha256"]:
        raise ValueError("The original recording changed")
    decoded = folder / "decoded-audio-check.wav"
    try:
        run(["ffmpeg", "-v", "error", "-y", "-i", str(folder / "video.mp4"), "-vn", "-ac", "1", "-ar", "24000",
             "-c:a", "pcm_s16le", str(decoded)], 120)
        run(["python", str(ALIGNER.with_name("verify-audio.py")), str(folder)], 180)
    finally:
        decoded.unlink(missing_ok=True)
    script = load(folder / "script.json")
    report = load(folder / "verification.json")
    report.update(mediaDecode="passed", width=1080, height=1920, codec="h264", audioCodec=audio["codec_name"],
                  recordingSeconds=duration, videoSeconds=float(video["duration"]),
                  audioSeconds=float(audio["duration"]), audioSha256=audio_hash, audioSpeedChanged=False,
                  withinRequestedRange=within_range, format="podcast" if podcast else "conversation", phonemeAccurate=False)
    report["audioVerification"] = load(folder / "audio-verification.json")
    save(folder / "verification.json", report)
    job["duration_seconds"] = round(duration, 2)
    job["title"] = script["title"]
    if podcast:
        job["duration_note"] = f"Recorded length {duration:.1f}s; target {job['settings']['target_seconds']}s, maximum 5 minutes. Original speaking speed preserved."
    elif not 90 <= duration <= 120:
        job["duration_note"] = f"Recorded length {duration:.1f}s; requested 90–120s. Original speaking speed preserved."
    metadata = dict(title=script["title"], platform="Instagram Reels / TikTok", language="fr",
                    format="podcast" if podcast else "conversation",
                    level=script["level"], duration_seconds=round(duration, 2),
                    description=f"{script['title']} · Learn French with a {'mini podcast' if podcast else 'real-life conversation'} and English translations.",
                    hashtags=["#LearnFrench", "#SpeakFrenchEasy", "#FrenchPodcast" if podcast else "#FrenchConversation"],
                    publishing="Export only; review before posting")
    save(folder / "metadata.json", metadata)
    target = store.root / "exports" / (job["created"][:10]+"-"+job["id"])
    target.mkdir(exist_ok=True)
    names = ["video.mp4", "thumbnail.jpg", "dialogue.wav", "dialogue-fr.srt", "dialogue-en.srt",
             "script.json", "dialogue.md", "timeline.json", "review.html", "verification.json", "metadata.json"]
    if (folder / "background.jpg").is_file():
        names.append("background.jpg")
    if (folder / "alignment-review.json").is_file():
        names.append("alignment-review.json")
    if (folder / "voice-validation.json").is_file():
        names.append("voice-validation.json")
    if (folder / "voice-generation.json").is_file():
        names.append("voice-generation.json")
    manifest = {"job": job["id"], "settings": job["settings"], "files": {}}
    for name in names:
        shutil.copyfile(folder / name, target / name)
        manifest["files"][name] = hashlib.sha256((target / name).read_bytes()).hexdigest()
    save(target / "manifest.json", manifest)
    job["export_folder"] = target.name
