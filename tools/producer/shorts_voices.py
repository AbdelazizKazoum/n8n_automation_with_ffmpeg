"""Reusable slow Gemini personas and checkpointed, unmodified per-turn audio."""
import hashlib
import json
import re
import shutil
import time
import wave

from shorts_script import CHARACTERS, TTS_MODEL, save_audio
from shorts_store import load, save

MODE = "custom-slow-v1"
API = "https://generativelanguage.googleapis.com/v1beta"


def enabled(job):
    return job.get("voice_mode") == MODE and job.get("tts") == TTS_MODEL


def profile(speaker):
    identity = speaker.get("character", speaker["id"])
    kind = CHARACTERS[identity]["kind"]
    description = (f"Keep the core identity and timbre of {speaker['voice']} as a {kind}, speaking standard French. "
                   "Make the baseline delivery exceptionally slow, unhurried and clearly articulated like a patient "
                   "French tutor teaching absolute beginners, with natural connected phrases and gentle breathing "
                   "pauses; preserve a warm human voice without stretched vowels or long silent gaps.")
    voice = dict(model=TTS_MODEL, type="prompted", display_name=f"Speak French Easy {identity} slow",
                 language_code="fr-FR", prompted=dict(base_voice=speaker["voice"], input=description))
    key = hashlib.sha256(json.dumps(dict(version=MODE, voice=voice), sort_keys=True).encode()).hexdigest()
    return key, dict(store=True, voice=voice)


def cache_path(store):
    folder = store.root / "voices"
    folder.mkdir(exist_ok=True)
    return folder / "profiles.json"


def cache(store):
    path = cache_path(store)
    return load(path) if path.is_file() else {}


def preview_name(speaker):
    return "voice-" + speaker + ".wav"


def bind_preview(store, folder, speaker, key):
    path = cache_path(store).parent / (key + ".wav")
    if path.is_file():
        shutil.copyfile(path, folder / preview_name(speaker))


def approve(store, job):
    profiles = cache(store)
    for value in job["custom_voices"].values():
        entry = profiles.get(value["key"])
        if not entry or entry["id"] != value["id"]:
            raise ValueError("The custom voice changed; prepare and review its preview again")
        entry["approved"] = True
    save(cache_path(store), profiles)
    job.pop("voice_review", None)
    # Feedback from a rejected prebuilt take should not label a later partial
    # custom-voice network recovery as a request to discard completed turns.
    job.pop("voice_feedback", None)


def pcm(path):
    with wave.open(str(path), "rb") as source:
        if (source.getframerate(), source.getnchannels(), source.getsampwidth(), source.getcomptype()) != (24000, 1, 2, "NONE"):
            raise ValueError("Saved voice turn has an unexpected audio format")
        frames = source.getnframes()
        audio = source.readframes(frames)
        if len(audio) != frames * 2 or not .25*24000 <= frames <= 30*24000:
            raise ValueError("Saved voice turn is incomplete or has an unexpected length")
        return audio


def turn_folder(folder, script, job):
    path = folder / "voice-turns"
    path.mkdir(exist_ok=True)
    inputs = dict(script=script, model=job["tts"], voices=job["custom_voices"], version=MODE)
    digest = hashlib.sha256(json.dumps(inputs, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    manifest_path = path / "manifest.json"
    manifest = load(manifest_path) if manifest_path.is_file() else dict(inputSha256=digest, turns={})
    if manifest["inputSha256"] != digest:
        raise ValueError("Saved voice turn inputs changed; archive the previous turns before recording")
    save(manifest_path, manifest)
    return path, manifest


def next_request(store, job, folder):
    script = load(folder / "script.json")
    profiles = cache(store)
    job.setdefault("custom_voices", {})
    review = False
    for speaker in script["speakers"]:
        key, body = profile(speaker)
        entry = profiles.get(key)
        # Expire unused bindings conservatively before Google's one-year TTL.
        if not entry or time.time() - entry["created"] > 330*86400:
            return dict(request=dict(method="POST", url=API+"/voices", body=body),
                        part=dict(kind="profile", speaker=speaker["id"], key=key))
        job["custom_voices"][speaker["id"]] = dict(id=entry["id"], key=key)
        bind_preview(store, folder, speaker["id"], key)
        if not entry.get("approved") and not (folder / preview_name(speaker["id"])).is_file():
            raise ValueError("A stored custom voice is missing its preview. Recover the saved voice response before recording; do not create another voice blindly.")
        review = review or not entry.get("approved")
    if review:
        job["voice_review"] = True
        return {"review": True}
    path, manifest = turn_folder(folder, script, job)
    total = sum(len(t["fr"].split()) for t in script["turns"])
    for index, turn in enumerate(script["turns"]):
        file = path / f"turn-{index:03}.wav"
        receipt = manifest["turns"].get(str(index))
        if receipt and not file.is_file():
            raise ValueError("A checkpointed voice turn is missing; restore it before continuing")
        if file.is_file():
            audio = pcm(file)
            digest = hashlib.sha256(file.read_bytes()).hexdigest()
            if receipt and receipt["sha256"] != digest:
                raise ValueError("A saved voice turn changed; restore its original recording")
            # Recover an atomic WAV written just before a checkpoint interruption.
            if not receipt:
                manifest["turns"][str(index)] = dict(sha256=digest, seconds=len(audio)/48000)
                save(path / "manifest.json", manifest)
            continue
        seconds = script["target_seconds"] * len(turn["fr"].split()) / total
        text = turn["fr"] + (" <short pause>" if index < len(script["turns"])-1 else "")
        style = f"Speaking very slowly and clearly for French beginners, warm and natural; about {seconds:.1f} seconds with gentle breathing pauses."
        if job.get("voice_feedback"):
            style += " The last take was too fast or too short; use a more unhurried spoken delivery, not long silence."
        body = dict(contents=[dict(role="user", parts=[dict(text=text, speechMetadata=dict(style=style))])],
                    generationConfig=dict(responseModalities=["AUDIO"], speechConfig=dict(
                        voiceConfig=dict(voice=job["custom_voices"][turn["speaker"]]["id"]))))
        job["voice_progress"] = dict(completed=index, total=len(script["turns"]))
        return dict(request=dict(method="POST", url=f"{API}/models/{job['tts']}:generateContent", body=body),
                    part=dict(kind="turn", index=index, inputSha256=manifest["inputSha256"]))
    temporary = folder / "dialogue.part.wav"
    with wave.open(str(temporary), "wb") as dest:
        dest.setparams((1, 2, 24000, 0, "NONE", ""))
        for index in range(len(script["turns"])):
            dest.writeframes(pcm(path / f"turn-{index:03}.wav"))
    temporary.replace(folder / "dialogue.wav")
    job["voice_progress"] = dict(completed=len(script["turns"]), total=len(script["turns"]))
    with wave.open(str(folder / "dialogue.wav")) as source:
        seconds = source.getnframes()/24000
    save(folder / "voice-generation.json", dict(mode=MODE, voices=job["custom_voices"],
         turns=manifest["turns"], inputSha256=manifest["inputSha256"], audioSpeedChanged=False, addedSilenceSeconds=0))
    return {"seconds": seconds}


def accept(store, job, folder, pending, result):
    part = pending["voice_part"]
    if part["kind"] == "profile":
        id_ = result.get("id")
        if not isinstance(id_, str) or not re.fullmatch(r"voice_[A-Za-z0-9_-]{3,200}", id_):
            raise ValueError("Gemini did not return a stored custom voice ID")
        # Checkpoint the paid resource before decoding its preview, so a malformed
        # sample or interrupted write cannot silently create a duplicate voice.
        profiles = cache(store)
        profiles[part["key"]] = dict(id=id_, created=time.time(), approved=False)
        save(cache_path(store), profiles)
        sample = result.get("sample_audio", result.get("sampleAudio", {}))
        if not isinstance(sample, dict):
            raise ValueError("Gemini did not return a custom voice preview to review")
        block = dict(mimeType=sample.get("mime_type", sample.get("mimeType")), data=sample.get("data"))
        if not isinstance(block["mimeType"], str) or not isinstance(block["data"], str):
            raise ValueError("Gemini did not return a custom voice preview to review")
        preview = cache_path(store).parent / (part["key"] + ".wav")
        save_audio(dict(candidates=[dict(content=dict(parts=[dict(inlineData=block)]))]), preview,
                   minimum_seconds=.1, maximum_seconds=60)
        job.setdefault("custom_voices", {})[part["speaker"]] = dict(id=id_, key=part["key"])
        bind_preview(store, folder, part["speaker"], part["key"])
    else:
        script = load(folder / "script.json")
        path, manifest = turn_folder(folder, script, job)
        if part["inputSha256"] != manifest["inputSha256"]:
            raise ValueError("Voice turn result belongs to changed inputs")
        index = part["index"]
        file = path / f"turn-{index:03}.wav"
        seconds = save_audio(result, file, minimum_seconds=.25, maximum_seconds=30)
        manifest["turns"][str(index)] = dict(seconds=seconds, sha256=hashlib.sha256(file.read_bytes()).hexdigest())
        save(path / "manifest.json", manifest)
        job["voice_progress"] = dict(completed=len(manifest["turns"]), total=len(script["turns"]))
