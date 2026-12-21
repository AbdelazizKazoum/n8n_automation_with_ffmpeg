"""Atomic, separate persisted Reels jobs. No podcast state is opened here."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import secrets
import shutil


def save(path, data, *, durable=False):
    temp = path.with_name(path.name + ".tmp")
    with temp.open("w", encoding="utf-8") as handle:
        handle.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        if durable:
            handle.flush()
            os.fsync(handle.fileno())
    temp.replace(path)
    if durable:
        descriptor = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)


def load(path):
    return json.loads(path.read_text())


class Store:
    def __init__(self, root):
        self.root = Path(root)
        (self.root / "jobs").mkdir(parents=True, exist_ok=True)
        (self.root / "exports").mkdir(exist_ok=True)

    def folder(self, id_):
        if not re.fullmatch(r"reel-[0-9a-f]{12}", id_):
            raise KeyError("Unknown Reel")
        folder = self.root / "jobs" / id_
        if not (folder / "job.json").is_file():
            raise KeyError("Unknown Reel")
        return folder

    def jobs(self):
        return sorted((load(p) for p in (self.root / "jobs").glob("reel-*/job.json")),
                      key=lambda j: j["created"])

    def create(self, settings, id_=None, background=None, **fields):
        id_ = id_ or "reel-" + secrets.token_hex(6)
        if not re.fullmatch(r"reel-[0-9a-f]{12}", id_):
            raise ValueError("Invalid Reel ID")
        folder = self.root / "jobs" / id_
        if (folder / "job.json").is_file():
            job = self.get(id_)
            if job["settings"] != settings:
                raise ValueError("Reel ID already belongs to a different plan")
            return job
        folder.mkdir(exist_ok=True)
        durable_files = [folder / "job.json"]
        if background:
            temporary = folder / "background.tmp"
            shutil.copyfile(background, temporary)
            image = folder / "background.jpg"
            temporary.replace(image)
            durable_files.append(image)
        job = dict(id=id_, created=datetime.now(timezone.utc).isoformat(),
                   settings=settings, stage="catalog", version=1, **fields)
        for path in durable_files[1:]:
            with path.open("rb") as handle:
                os.fsync(handle.fileno())
        self.write(job)
        with durable_files[0].open("rb") as handle:
            os.fsync(handle.fileno())
        for directory in (folder, folder.parent):
            descriptor = os.open(directory, os.O_RDONLY)
            try:
                os.fsync(descriptor)
            finally:
                os.close(descriptor)
        return job

    def write(self, job):
        save(self.root / "jobs" / job["id"] / "job.json", job)

    def get(self, id_):
        return load(self.folder(id_) / "job.json")

    def public(self, job):
        result = {k: v for k, v in job.items() if k != "pending"}
        result["waiting_for_response"] = "pending" in job
        folder = self.folder(job["id"])
        allowed = ("video.mp4", "review.html", "thumbnail.jpg", "script.json", "dialogue.md",
                   "dialogue.wav", "dialogue-fr.srt", "dialogue-en.srt", "dialogue-ar.srt", "verification.json", "metadata.json", "alignment-validation.json", "voice-validation.json",
                   "voice-emma.wav", "voice-lucas.wav", "voice-generation.json", "remote-validation.json")
        result["files"] = [name for name in allowed if (folder / name).is_file()
                           and (name != "review.html" or (folder / "video.mp4").is_file())]
        if job.get("voice_feedback") and job["stage"] == "voice" and (folder / "dialogue.wav").is_file() and not job.get("voice_review"):
            result["timing_advisory"] = True
            result["error"] = "Timing no longer blocks this recording. Continue with saved audio to finish the Reel."
        if (folder / "render-progress.json").is_file() and job["stage"] == "render":
            result["render_progress"] = load(folder / "render-progress.json")
        return result
