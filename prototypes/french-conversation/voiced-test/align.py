"""Align the saved short recording locally, retaining its original sample speed.

Run in the existing lesson-producer image so its validated alignment adapter and
NumPy are available. Only this proof directory is writable.
"""
import argparse
from difflib import SequenceMatcher
import hashlib
from inspect import signature
import json
import os
from pathlib import Path
import sys
from urllib.request import Request, urlopen
import wave

import numpy as np

sys.path.insert(0, "/app")
from alignment import letters, split
try:
    from shorts_alignment import spoken_letters as letters
except ModuleNotFoundError:
    # The original short proof remains runnable in the older podcast image.
    pass


def align(script, pcm, heard_words, verified_words=()):
    verified_words = frozenset(tuple(word) for word in verified_words)
    hosts = {speaker["id"]: speaker["host"] for speaker in script["speakers"]}
    # Keep the old proof runnable in older podcast images; new Reels use the
    # same French equivalences for both turn cuts and final word verification.
    split_options = {"normalizer": letters} if "normalizer" in signature(split).parameters else {}
    takes = list(split([{"host": hosts[t["speaker"]], "french": t["fr"], "slow": False}
                        for t in script["turns"]], pcm, heard_words, **split_options))
    wanted, tokens = "", []
    for i, turn in enumerate(script["turns"]):
        for token_index, text in enumerate(turn["fr"].split()):
            normalized = letters(text)
            if normalized:
                tokens.append((i, token_index, text, len(wanted), len(normalized)))
                wanted += normalized
    heard, starts, ends = "", [], []
    for word in heard_words:
        normalized = letters(word["word"])
        heard += normalized
        if normalized:
            edges = np.linspace(word["start"], word["end"], len(normalized)+1)
            starts.extend(edges[:-1]); ends.extend(edges[1:])
    matcher = SequenceMatcher(None, wanted, heard, autojunk=False)
    if not starts or matcher.ratio() < .93:
        raise ValueError("The recording does not match the reviewed dialogue closely enough")
    anchors = {i+k: j+k for i, j, length in matcher.get_matching_blocks() for k in range(length)}
    keys = sorted(anchors)
    onsets = [starts[anchors[key]] for key in keys]
    offsets = [ends[anchors[key]] for key in keys]
    timeline_turns, cursor = [], 0
    for i, (turn, take) in enumerate(zip(script["turns"], takes)):
        start, end = cursor/24000, (cursor+len(take.pcm))/24000
        words = []
        for owner, token_index, text, first, length in tokens:
            if owner != i:
                continue
            coverage = sum(k in anchors for k in range(first, first+length))/length
            if coverage < .65 and (turn["id"], token_index) not in verified_words:
                at = max(start, min(end-.025, float(np.interp(first, keys, onsets))))
                raise ValueError(f"Unverified word in turn {turn['id']} at {at:.2f}s")
            left = float(np.interp(first, keys, onsets))
            right = float(np.interp(first+length-1, keys, offsets))
            left = max(start, min(end-.025, left))
            right = min(end, max(left+.025, right))
            words.append({"text": text, "tokenIndex": token_index,
                          "start": round(left, 4), "end": round(right, 4)})
        if not words or any(a["start"] > b["start"] for a, b in zip(words, words[1:])):
            raise ValueError("Unusable word order")
        timeline_turns.append({"id":turn["id"], "speaker":turn["speaker"],
                               "start":round(start, 6), "end":round(end, 6),
                               "fr":turn["fr"], "words":words})
        cursor += len(take.pcm)
    if cursor != len(pcm):
        raise ValueError("Alignment changed the recording length")
    hop = 480
    rms = np.array([np.sqrt(np.mean(pcm[i:i+hop]**2)) for i in range(0, len(pcm), hop)])
    ceiling = max(.04, float(np.percentile(rms, 95)))
    opening, last = [], 0.
    for index, value in enumerate(rms):
        nearby = rms[max(0, index-1):min(len(rms), index+2)].mean()
        target = min(1., max(0., (float(nearby)-.008)/(ceiling-.008)))**.5
        last = .35*last + .65*target
        if value < .008 and nearby < .008:
            last = 0.
        opening.append(round(last, 4))
    return {"duration":len(pcm)/24000, "sampleRate":24000, "fps":24,
            "turns":timeline_turns, "envelopeHz":50, "rms":[round(float(v), 5) for v in rms],
            "openings":opening, "alignmentMatch":round(matcher.ratio(), 5),
            "alignmentSource":"local Whisper word timestamps plus reviewed script",
            "mouthMode":"measured audio envelope with basic rounded-mouth cues",
            "phonemeAccurate":False, "audioSpeedChanged":False,
            "listeningReviewedWords":[{"turn":turn,"tokenIndex":index} for turn,index in sorted(verified_words)]}


def listening_review(folder):
    path = folder / "alignment-review.json"
    if not path.is_file():
        return []
    review = json.loads(path.read_text())
    if review.get("verification") != "user_listening_confirmation":
        raise ValueError("Saved alignment review is not a listening confirmation")
    for name in ("dialogue.wav", "script.json", "whisper.json"):
        if review.get("inputs", {}).get(name) != hashlib.sha256((folder / name).read_bytes()).hexdigest():
            raise ValueError("Saved alignment review inputs changed; listen again before confirming")
    script = json.loads((folder / "script.json").read_text())
    turns = {turn["id"]: turn for turn in script["turns"]}
    words = review.get("verifiedWords", [])
    if not isinstance(words, list):
        raise ValueError("Invalid saved alignment review")
    verified = []
    for word in words:
        if not isinstance(word, dict):
            raise ValueError("Invalid saved alignment review word")
        turn, index = word.get("turn"), word.get("tokenIndex")
        if turn not in turns or not isinstance(index, int) or not 0 <= index < len(turns[turn]["fr"].split()):
            raise ValueError("Invalid saved alignment review word")
        verified.append((turn, index))
    return verified


def stamp(value):
    value = round(value*1000)
    return f"{value//3600000:02}:{value//60000%60:02}:{value//1000%60:02},{value%1000:03}"


def write_dialogue(folder, script, timeline):
    labels = {speaker["id"]: speaker["label"] for speaker in script["speakers"]}
    languages = ("fr", "en", "ar") if any("ar" in turn for turn in script["turns"]) else ("fr", "en")
    for language in languages:
        entries = []
        for turn, timed in zip(script["turns"], timeline["turns"]):
            start, end = stamp(timed["words"][0]["start"]), stamp(timed["words"][-1]["end"])
            entries.append(f"{turn['id']}\n{start} --> {end}\n{turn[language]}\n")
        (folder / f"dialogue-{language}.srt").write_text("\n".join(entries), encoding="utf-8")
    dialogue = [
        f"**{labels[turn['speaker']]}:** {turn['fr']}\n\n" +
        "\n\n".join(turn[language] for language in languages[1:])
        for turn in script["turns"]
    ]
    (folder / "dialogue.md").write_text(f"# {script['title']}\n\n" + "\n\n".join(dialogue) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    folder = args.output
    script = json.loads((folder/"script.json").read_text())
    audio = folder/"dialogue.wav"
    with wave.open(str(audio)) as source:
        if (source.getframerate(), source.getnchannels(), source.getsampwidth()) != (24000, 1, 2):
            raise ValueError("Expected the original 24 kHz mono recording")
        pcm = np.frombuffer(source.readframes(source.getnframes()), "<i2").astype(np.float32)/32768
    if np.max(abs(pcm)) < .02:
        raise ValueError("The recording is silent")
    cache = folder/"whisper.json"
    if cache.exists():
        transcript = json.loads(cache.read_text())
    else:
        request = Request("http://whisper-service:5000/transcribe-path",
                          data=json.dumps({"path":os.environ.get("WHISPER_AUDIO_PATH", str(audio))}).encode(),
                          headers={"Content-Type":"application/json"})
        with urlopen(request, timeout=420) as response:
            transcript = json.load(response)
        cache.write_text(json.dumps(transcript, ensure_ascii=False, indent=2)+"\n")
    heard_words = [word for segment in transcript for word in segment["words"]]
    timeline = align(script, pcm, heard_words, listening_review(folder))
    timeline["audioSha256"] = hashlib.sha256(audio.read_bytes()).hexdigest()
    (folder/"timeline.json").write_text(json.dumps(timeline, ensure_ascii=False, indent=2)+"\n")
    write_dialogue(folder, script, timeline)
    print(json.dumps({"duration":timeline["duration"],"turns":len(timeline["turns"]),
                      "words":sum(len(t["words"]) for t in timeline["turns"]),
                      "match":timeline["alignmentMatch"],"audioSpeedChanged":False}))


if __name__ == "__main__":
    main()
