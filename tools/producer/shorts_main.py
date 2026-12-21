"""Independent, durable topic → conversation → recorded vertical video service."""
from contextlib import asynccontextmanager
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import threading
import time
import wave

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

import shorts_render as media
import shorts_voices as slow_voices
import shorts_posting as posting
from shorts_script import (ShortTopic, BACKGROUNDS, OUTFITS, CHILD_OUTFITS, ROLES, FORMATS, RECORDING_MODES, PODCAST_SETS, DURATIONS, CHARACTERS, writing_body,
                           TTS_MODEL, voice_body, response_script, normalize_script, save_audio)
from shorts_store import Store, load, save
from shorts_backgrounds import MAX_UPLOAD, store_image, save_appearance
from shorts_pacing import assess_voice

STAGES = ("catalog", "script", "preflight", "voice", "align", "render", "export", "ready")
REMOTE = {"catalog", "script", "voice"}
store = Store(os.environ.get("SHORTS_DATA", "/repo/assets/french-conversation"))
lock = threading.RLock()
running = None
preview_lock = threading.Lock()


def check_voice_recording(job, folder, seconds):
    job["duration_seconds"] = seconds
    report = assess_voice(load(folder / "script.json"), seconds)
    save(folder / "voice-validation.json", report)
    job.pop("voice_feedback", None)


def local_step(job):
    global running
    folder = store.folder(job["id"])
    try:
        if job["stage"] == "preflight":
            media.preflight(folder)
            if job.pop("review_before_voice", False):
                job.update(stage="voice", recording_ready=True,
                           error="Full dialogue generated and captions checked. Record the complete conversation when ready.")
                return
        elif job["stage"] == "align":
            timeline = media.align(folder)
            if (folder / "voice-validation.json").is_file():
                report = assess_voice(load(folder / "script.json"), timeline["duration"], timeline)
                save(folder / "voice-validation.json", report)
                job.pop("voice_feedback", None)
        elif job["stage"] == "render":
            media.render(folder)
        elif job["stage"] == "export":
            media.export(store, job)
            if job.get("writer") and not (folder / "posting.json").is_file():
                job["posting_requested"] = True
        job["stage"] = STAGES[STAGES.index(job["stage"])+1]
    except Exception as exc:
        job["error"] = {"preflight": "Caption validation failed. Split oversized matched chunks in the script and retry.",
                        "align": "Local audio alignment failed. Check the saved recording and Whisper service; retry reuses the audio.",
                        "render": "Browser rendering failed. Check service health and the local validation report; retry reuses the audio.",
                        "export": "Media verification or export failed. Retry reuses the existing recording and video."}[job["stage"]]
        if isinstance(exc, media.AlignmentError):
            job["error"] = str(exc)
    finally:
        with lock:
            store.write(job)
            running = None


def tick():
    global running
    with lock:
        if running:
            return
        for job in store.jobs():
            if job.get("error") or job["stage"] == "ready":
                continue
            if "pending" in job:
                if job["pending"]["expires"] < time.time():
                    job.pop("pending")
                    job["error"] = "Gemini response timed out. Check n8n/quota before manually retrying."
                    store.write(job)
                return
            if job["stage"] in REMOTE:
                return
            running = job["id"]
            threading.Thread(target=local_step, args=(job,), daemon=True, name="reels-media").start()
            return


@asynccontextmanager
async def lifespan(app):
    stop = threading.Event()
    def work():
        while not stop.is_set():
            try:
                tick()
            except Exception:
                # An unavailable disk must not silently terminate the coordinator.
                print("Reels queue check failed; inspect persistent storage", flush=True)
            stop.wait(3)
    worker = threading.Thread(target=work, daemon=True, name="reels-queue")
    worker.start()
    yield
    stop.set()
    worker.join(timeout=5)


app = FastAPI(title="Speak French Easy Reels", lifespan=lifespan)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "shorts-service", "testserver"])


def find(id_):
    try:
        return store.get(id_)
    except KeyError:
        raise HTTPException(404, "Unknown Reel") from None


app.include_router(posting.router(lambda: store, lock, find))


@app.get("/")
def home():
    return FileResponse(Path(__file__).with_name("shorts.html"))


@app.get("/health")
def health():
    return {"status": "ok", "pipeline": "FrenchConversationShorts1", "running": running,
            "ready": len([j for j in store.jobs() if j["stage"] == "ready"])}


@app.get("/options")
def options():
    return dict(backgrounds=BACKGROUNDS, outfits=OUTFITS, roles=ROLES, duration_seconds=[90, 105, 120],
                formats=FORMATS, recording_modes=RECORDING_MODES, podcast_sets=PODCAST_SETS, durations=DURATIONS,
                characters=CHARACTERS, left_characters=list(CHARACTERS), right_characters=list(CHARACTERS),
                character_outfits={key: list(CHILD_OUTFITS) if value["child"] else list(OUTFITS)
                                   for key, value in CHARACTERS.items()})


@app.post("/backgrounds", status_code=201)
async def upload_background(request: Request):
    content = bytearray()
    async for chunk in request.stream():
        content.extend(chunk)
        if len(content) > MAX_UPLOAD:
            raise HTTPException(413, "Choose an image smaller than 10 MB.")
    try:
        with lock:
            key = store_image(store.root, content)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None
    return {"id": key}


def background_path(data):
    if not data.background_image:
        return None
    path = store.root / "backgrounds" / (data.background_image + ".jpg")
    if not path.is_file():
        raise HTTPException(422, "Background image is missing. Upload it again.")
    return path


@app.post("/preview")
def preview(data: ShortTopic):
    image = background_path(data)
    settings = data.model_dump(include={"left_character", "right_character", "format", "podcast_set", "show_headphones", "show_microphones", "level", "background", "background_image", "show_characters", "show_desk", "emma_outfit", "lucas_outfit", "left_name", "right_name"})
    key = hashlib.sha256(json.dumps({"preview_version": 21, **settings}, sort_keys=True).encode()).hexdigest()[:20]
    folder = store.root / "styling-previews" / key
    with preview_lock:
        folder.mkdir(parents=True, exist_ok=True)
        if not ((folder / "review.html").is_file() and (folder / "preview-ready.json").is_file()):
            if image:
                shutil.copyfile(image, folder / "background.jpg")
            save_appearance(folder, settings)
            script = dict(title="Une conversation", level=data.level, background=data.background,
                          outfits=[data.emma_outfit, data.lucas_outfit],
                          speakers=[dict(id=id_, label=label) for id_, label in (("emma", data.left_name), ("lucas", data.right_name))],
                          turns=[dict(id=1, speaker="emma", fr="Bonjour. Comment puis-je vous aider ?",
                                      fr_chunks=["Bonjour.", "Comment puis-je vous aider ?"], en_chunks=["Hello.", "How can I help you?"],
                                      ar_chunks=["مرحبًا.", "كيف يمكنني مساعدتك؟"]),
                                 dict(id=2, speaker="lucas", fr="Bonjour. Je voudrais un renseignement.",
                                      fr_chunks=["Bonjour.", "Je voudrais un renseignement."], en_chunks=["Hello.", "I would like some information."],
                                      ar_chunks=["مرحبًا.", "أود الاستفسار عن شيء."]),
                                 dict(id=3, speaker="emma", fr="Bien sûr. Je vous écoute.",
                                      fr_chunks=["Bien sûr.", "Je vous écoute."], en_chunks=["Of course.", "I'm listening."],
                                      ar_chunks=["بالتأكيد.", "أنا أستمع إليك."])])
            if CHARACTERS[data.left_character]["child"] or CHARACTERS[data.right_character]["child"]:
                script["turns"] = [
                    dict(id=1, speaker="emma", fr="Bonjour ! Tu aimes lire des histoires ?",
                         fr_chunks=["Bonjour !", "Tu aimes lire des histoires ?"], en_chunks=["Hello!", "Do you like reading stories?"],
                         ar_chunks=["مرحبًا!", "هل تحب قراءة القصص؟"]),
                    dict(id=2, speaker="lucas", fr="Oui, j'aime beaucoup les histoires avec des animaux.",
                         fr_chunks=["Oui, j'aime beaucoup les histoires", "avec des animaux."], en_chunks=["Yes, I really like stories", "with animals."],
                         ar_chunks=["نعم، أحب القصص كثيرًا", "التي تتحدث عن الحيوانات."]),
                    dict(id=3, speaker="emma", fr="Moi aussi ! On peut choisir un livre ensemble.",
                         fr_chunks=["Moi aussi !", "On peut choisir un livre ensemble."], en_chunks=["Me too!", "We can choose a book together."],
                         ar_chunks=["وأنا أيضًا!", "يمكننا اختيار كتاب معًا."]),
                ]
            if data.format == "podcast":
                script["title"] = "Notre mini podcast"
                script["turns"] = [
                    dict(id=1, speaker="emma", fr="Bienvenue ! Aujourd'hui, on parle de nos petites habitudes.",
                         fr_chunks=["Bienvenue !", "Aujourd'hui, on parle", "de nos petites habitudes."],
                         en_chunks=["Welcome!", "Today, we're talking", "about our little habits."],
                         ar_chunks=["أهلًا وسهلًا!", "نتحدث اليوم", "عن عاداتنا الصغيرة."]),
                    dict(id=2, speaker="lucas", fr="Moi, je commence la journée avec un bon café.",
                         fr_chunks=["Moi, je commence la journée", "avec un bon café."],
                         en_chunks=["I start the day", "with a good coffee."],
                         ar_chunks=["أبدأ يومي", "بفنجان قهوة لذيذ."]),
                    dict(id=3, speaker="emma", fr="Et vous, quelle est votre habitude du matin ?",
                         fr_chunks=["Et vous,", "quelle est votre habitude du matin ?"],
                         en_chunks=["And you,", "what is your morning habit?"],
                         ar_chunks=["وأنتم،", "ما عادتكم الصباحية؟"]),
                ]
            save(folder / "script.json", script)
            try:
                media.preflight(folder)
            except Exception:
                raise HTTPException(503, "Scene preview could not be prepared. Try Preview styling again.") from None
            save(folder / "preview-ready.json", {"status": "ready"})
    return {"url": "/preview/"+key}


@app.get("/preview/{key}")
def preview_file(key: str):
    import re
    if not re.fullmatch("[0-9a-f]{20}", key):
        raise HTTPException(404, "Unknown preview")
    path = store.root / "styling-previews" / key / "review.html"
    if not path.is_file() or not path.with_name("preview-ready.json").is_file():
        raise HTTPException(404, "Unknown preview")
    return FileResponse(path)


@app.get("/jobs")
def jobs():
    with lock:
        return [store.public(j) for j in reversed(store.jobs())]


@app.post("/jobs", status_code=201)
def create(data: ShortTopic, plan_id: str | None = Query(default=None, pattern=r"^reel-[0-9a-f]{12}$")):
    with lock:
        if plan_id:
            try:
                existing = store.get(plan_id)
            except KeyError:
                existing = None
            if existing:
                if existing["settings"] != dict(data.model_dump(), arabic_captions=True):
                    raise HTTPException(409, "Reel ID already belongs to a different plan")
                return store.public(existing)
        image = background_path(data)
        mode = slow_voices.MODE if data.recording_mode == "custom" else "continuous"
        job = store.create(dict(data.model_dump(), arabic_captions=True), plan_id, image, voice_mode=mode)
        return store.public(job)


@app.get("/jobs/{id_}")
def detail(id_: str):
    with lock:
        return store.public(find(id_))


@app.post("/jobs/{id_}/retry")
def retry(id_: str):
    with lock:
        job = find(id_)
        if not job.get("error") or "pending" in job or running == id_:
            raise HTTPException(409, "Only stopped jobs can retry")
        job.pop("error")
        job.pop("recording_ready", None)
        # Resume from validated files. Never ask for a new recording after a local failure.
        folder = store.folder(id_)
        if job.pop("voice_review", False):
            try:
                slow_voices.approve(store, job)
            except ValueError as exc:
                raise HTTPException(409, str(exc)) from None
        if job["stage"] == "script":
            path = folder / "script.json"
            if not path.is_file():
                path = folder / "script-draft.json"
            if path.is_file():
                previous = load(path)
                try:
                    script = dict(previous, **normalize_script(previous, job["settings"]))
                except ValueError as exc:
                    raise HTTPException(422, str(exc)) from None
                save(folder / "script.json", script)
                job.update(stage="preflight", word_count=script["word_count"], title=script["title"])
                job.pop("revision_requested", None)
        if job["stage"] == "voice":
            if job.get("tts") == TTS_MODEL and "voice_mode" not in job:
                job["voice_mode"] = slow_voices.MODE if job["settings"].get("recording_mode") == "custom" else "continuous"
            if (folder / "dialogue.wav").exists():
                try:
                    with wave.open(str(folder / "dialogue.wav")) as audio:
                        seconds = audio.getnframes()/audio.getframerate()
                except (wave.Error, OSError):
                    raise HTTPException(422, "The saved WAV could not be read; inspect the recording before continuing") from None
                check_voice_recording(job, folder, seconds)
                job["stage"] = "align"
        store.write(job)
        return store.public(job)


class EditedScript(BaseModel):
    script: dict


@app.put("/jobs/{id_}/script")
def edit(id_: str, data: EditedScript):
    with lock:
        job = find(id_)
        if job["stage"] not in ("script", "preflight") or "pending" in job or running == id_:
            raise HTTPException(409, "Scripts can be edited before recording, while the job is stopped")
        if not job.get("error"):
            raise HTTPException(409, "Wait for the current stage to finish")
        try:
            script = normalize_script(data.script, job["settings"])
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from None
        folder = store.folder(id_)
        if (folder / "script.json").exists():
            save(folder / ("script-before-edit-"+secrets.token_hex(4)+".json"), load(folder / "script.json"))
        save(folder / "script.json", script)
        job["stage"] = "preflight"
        job.pop("error", None)
        store.write(job)
        return store.public(job)


@app.post("/dispatch")
def dispatch():
    with lock:
        if running:
            return {"status": "busy"}
        for job in store.jobs():
            if job.get("error") or job["stage"] == "ready":
                continue
            if "pending" in job or job["stage"] not in REMOTE:
                return {"status": "busy"}
            stage, folder = job["stage"], store.folder(job["id"])
            voice_part = None
            if stage == "catalog":
                request = dict(method="GET", url="https://generativelanguage.googleapis.com/v1beta/models?pageSize=1000", body={})
            elif stage == "voice" and slow_voices.enabled(job):
                try:
                    planned = slow_voices.next_request(store, job, folder)
                    if planned.get("review"):
                        job["error"] = "Slow custom voice previews are ready. Listen to both previews, then choose Use these voices and record dialogue."
                        store.write(job)
                        return {"status": "busy"}
                    if "seconds" in planned:
                        check_voice_recording(job, folder, planned["seconds"])
                        job["stage"] = "align"
                        store.write(job)
                        return {"status": "busy"}
                    request, voice_part = planned["request"], planned["part"]
                    save(folder / "voice-request.json", dict(model=job["tts"], body=request["body"], voice_part=voice_part))
                except Exception as exc:
                    job["error"] = str(exc)[:400] if isinstance(exc, ValueError) else "Custom voice preparation failed. Check the saved voice requests and local storage."
                    store.write(job)
                    return {"status": "busy"}
            else:
                model = job["writer"] if stage == "script" else job["tts"]
                draft = load(folder / "script-draft.json") if stage == "script" and job.get("revision_requested") else None
                body = writing_body(job["settings"], draft) if stage == "script" else voice_body(load(folder / "script.json"), model, job.get("voice_feedback"))
                request = dict(method="POST", url=f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent", body=body)
                save(folder / (stage+"-request.json"), {"model": model, "body": body})
            ticket = secrets.token_hex(16)
            job["pending"] = dict(ticket=ticket, stage=stage, expires=time.time()+600)
            if voice_part:
                job["pending"]["voice_part"] = voice_part
            job["requests"] = dict(job.get("requests", {}))
            job["requests"][stage] = job["requests"].get(stage, 0)+1
            store.write(job)
            return dict(status="gemini", id=job["id"], ticket=ticket, action=stage, **request)
        return dispatch_posting()


def dispatch_posting():
    ready = [job for job in store.jobs() if job["stage"] == "ready"]
    for job in ready:
        if job.get("pending", {}).get("stage") != "posting":
            continue
        if job["pending"]["expires"] > time.time():
            return {"status": "busy"}
        job.pop("pending")
        job.pop("posting_requested", None)
        job["posting_error"] = "Gemini did not return a posting draft in time. The template is available."
        store.write(job)
    for job in ready:
        if not job.get("posting_requested") or not job.get("writer"):
            continue
        try:
            body = posting.metadata_body(load(store.folder(job["id"]) / "script.json"))
        except (OSError, ValueError, KeyError, TypeError):
            job.pop("posting_requested", None)
            job["posting_error"] = "The saved script could not be read for drafting."
            store.write(job)
            continue
        ticket = secrets.token_hex(16)
        job["pending"] = dict(ticket=ticket, stage="posting", expires=time.time()+600)
        job["requests"] = dict(job.get("requests", {}))
        job["requests"]["posting"] = job["requests"].get("posting", 0)+1
        store.write(job)
        return dict(status="gemini", id=job["id"], ticket=ticket, action="posting", method="POST",
                    url=f"https://generativelanguage.googleapis.com/v1beta/models/{job['writer']}:generateContent", body=body)
    return {"status": "idle"}


class GeminiResult(BaseModel):
    id: str
    ticket: str = Field(max_length=64)
    status: int
    result: dict | None = None
    error_kind: str | None = Field(default=None, max_length=64)
    error_hint: str | None = Field(default=None, max_length=64)


def remote_failure(stage, status, kind=None, hint=None):
    # Never echo untrusted provider messages, URLs, headers or request text.
    kinds = {"INVALID_ARGUMENT", "RESOURCE_EXHAUSTED", "PERMISSION_DENIED", "UNAUTHENTICATED",
             "NOT_FOUND", "UNAVAILABLE", "INTERNAL", "DEADLINE_EXCEEDED", "FAILED_PRECONDITION"}
    hints = {"schema_complexity", "invalid_schema", "invalid_thinking", "unsupported_parameter"}
    report = dict(status="error", stage=stage, httpStatus=status,
                  providerKind=kind if kind in kinds else None, hint=hint if hint in hints else None)
    if status == 400:
        detail = "output schema is too complex" if hint == "schema_complexity" else "request format or model options are invalid"
        message = f"Gemini rejected the {stage} request (HTTP 400): {detail}. Check Generation details and correct the request before retrying."
    elif status == 429:
        message = f"Gemini {stage} quota/rate limit reached (HTTP 429). Check quota before retrying manually."
    elif status in (401, 403):
        message = f"Gemini {stage} access failed (HTTP {status}). Check the n8n credential and model permissions before retrying."
    elif status == 404:
        message = f"Gemini {stage} model or API endpoint was not found (HTTP 404). Check model availability before retrying."
    else:
        message = f"Gemini {stage} returned HTTP {status}. Check service availability and Generation details before retrying manually."
    report["message"] = message
    return report


@app.post("/gemini/result")
def complete(data: GeminiResult):
    with lock:
        job = find(data.id)
        pending = job.get("pending")
        if not pending or not secrets.compare_digest(pending["ticket"], data.ticket):
            raise HTTPException(409, "Expired or duplicate result")
        job.pop("pending")
        stage, folder = pending["stage"], store.folder(job["id"])
        if stage == "posting":
            job.pop("posting_requested", None)
            try:
                if data.status != 200 or not data.result:
                    raise ValueError("Posting request failed")
                posting.accept_metadata(folder, job, data.result)
                job.pop("posting_error", None)
            except (ValueError, KeyError, TypeError, IndexError, AttributeError, OSError):
                job["posting_error"] = (
                    "Gemini quota prevented drafting. The saved copy or template is available." if data.status == 429
                    else "Gemini could not prepare posting details. Edit the available copy or try again."
                )
            store.write(job)
            return {"id": job["id"], "stage": job["stage"], "stopped": False}
        try:
            if data.status != 200 or not data.result:
                report = remote_failure(stage, data.status, data.error_kind, data.error_hint)
                save(folder / "remote-validation.json", report)
                raise ValueError(report["message"])
            (folder / "remote-validation.json").unlink(missing_ok=True)
            save(folder / (stage+"-response-"+pending["ticket"]+".json"), data.result)
            if stage == "catalog":
                names = {m["name"].removeprefix("models/"): m.get("supportedGenerationMethods", []) for m in data.result.get("models", [])}
                for field, choices in (("writer", ("gemini-2.5-pro", "gemini-2.5-flash", "gemini-3.8-flash", "gemini-3.6-flash")),
                                       ("tts", (TTS_MODEL,))):
                    selected = next((m for m in choices if m in names and "generateContent" in names[m]), None)
                    if not selected:
                        if field == "tts":
                            raise ValueError("Gemini 3.8 Flash TTS is unavailable for this n8n credential. Check model access and billing before retrying.")
                        raise ValueError(f"No supported {field} model is available for this n8n credential")
                    job[field] = selected
            elif stage == "script":
                script = response_script(data.result, job["settings"])
                save(folder / "script.json", script)
                job["title"], job["word_count"] = script["title"], script["word_count"]
            elif stage == "voice":
                if "voice_part" in pending:
                    slow_voices.accept(store, job, folder, pending, data.result)
                    store.write(job)
                    return {"id": job["id"], "stage": "voice", "stopped": False}
                seconds = save_audio(data.result, folder / "dialogue.wav", job["settings"])
                check_voice_recording(job, folder, seconds)
            job["stage"] = STAGES[STAGES.index(stage)+1]
        except (ValueError, KeyError, TypeError, IndexError):
            # Only our own contract messages are safe to surface, never Google's raw error body.
            import sys
            error = sys.exc_info()[1]
            job["error"] = str(error)[:400] if isinstance(error, ValueError) else f"Unexpected Gemini {stage} response format"
        store.write(job)
        return {"id": job["id"], "stage": job["stage"], "stopped": "error" in job}


FILES = {"video.mp4", "review.html", "thumbnail.jpg", "script.json", "dialogue.md", "dialogue.wav",
         "dialogue-fr.srt", "dialogue-en.srt", "dialogue-ar.srt", "verification.json", "metadata.json", "alignment-validation.json", "voice-validation.json",
         "voice-emma.wav", "voice-lucas.wav", "voice-generation.json", "remote-validation.json"}


@app.get("/jobs/{id_}/files/{name}")
def file(id_: str, name: str, download: bool = False):
    find(id_)
    if name not in FILES:
        raise HTTPException(404, "Unknown file")
    path = store.folder(id_) / name
    if not path.is_file():
        raise HTTPException(404, "File is not ready")
    return FileResponse(path, filename=name if download else None)
