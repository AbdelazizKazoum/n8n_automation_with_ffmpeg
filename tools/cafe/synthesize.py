"""Compile the demo dialogue and local voice timings into one frame-aligned track."""
from pathlib import Path
import json
import sys
import wave

import numpy as np
from piper_tts import PiperVoice, SynthesisConfig
from scipy.signal import resample_poly

RATE = 24000
FPS = 30
FRAME = RATE // FPS


def viseme(phone):
    if phone in "bmp": return "shut"
    if phone in "fv": return "teeth"
    if phone in "oɔuʊwyøœɥ": return "round"
    if phone in "iɛeɪj": return "wide"
    if phone in "ɑaɐ": return "open"
    if phone in "ʃʒ": return "hush"
    if phone in "sztdnl": return "narrow"
    if phone in "^$.,!?;: ": return "rest"
    return "soft"


def speak(voice, text, speed, *, demo=False):
    chunks, shapes, starts = [], [], []
    pos = 0
    config = SynthesisConfig(length_scale=speed, noise_scale=.48, noise_w_scale=.3)
    spoken = text.replace("’","'").replace("…",".")
    for chunk in voice.synthesize(spoken, config, include_alignments=True):
        samples = resample_poly(chunk.audio_float_array,RATE,chunk.sample_rate)
        chunks.append(samples)
        beginning = True
        elapsed = 0
        for item in chunk.phoneme_alignments:
            p = item.phoneme
            at = round((pos + elapsed*RATE/chunk.sample_rate)/RATE, 3)
            elapsed += int(item.num_samples)
            if p == " ":
                beginning = True
            if p in "ˈˌ̃ː-": continue
            shape = viseme(p)
            if beginning and shape != "rest":
                starts.append(at)
                beginning = False
            if not shapes or shapes[-1][1] != shape:
                shapes.append([at,shape])
        pos += len(samples)
    audio = np.concatenate(chunks)
    # Preserve phrase timing, but keep the gap between turns short.
    audio *= min(.86 / np.max(abs(audio)), .113/np.sqrt(np.mean(audio**2)))
    padding = (-len(audio)) % FRAME + FRAME*3
    audio = np.pad(audio, (0, padding))
    shapes.append([round(pos/RATE,3),"rest"])
    words = text.replace(" !","!").replace(" ?","?").split()
    if demo and len(starts) == len(words)+1 and "prenez-vous" in text:
        del starts[3]
    if demo and len(starts)==len(words)-1 and "qu’est-ce que" in text:
        starts.insert(2,round(.34*starts[1]+.66*starts[2],3))
    if len(starts) != len(words):
        # eSpeak may join words during liaison. Use grapheme proportions as a fallback.
        print("Check word timing", text, starts, flush=True)
        lengths = np.array([len(w) for w in words])
        starts = np.round(starts[0]+(pos/RATE-starts[0])*(np.cumsum(lengths)-lengths)/sum(lengths),3).tolist()
    return audio,shapes,starts


def main(folder):
    ROOT = Path(__file__).resolve().parents[2]
    voices = [PiperVoice.load(folder/(name+'.onnx'),folder/(name+'.json'),include_alignments=True)
              for name in ("siwis","tom")]
    lines = json.loads(Path(__file__).with_name("dialogue.json").read_text())
    scenes = []
    # Optional old manifest and track preserve approved takes across script edits.
    reuse = Path(sys.argv[2]) if len(sys.argv)>2 else None
    takes = {}
    if reuse:
        for scene in json.loads(reuse.with_suffix(".json").read_text())["scenes"]:
            if scene["type"] == "listen":
                takes[scene["speaker"],scene["fr"]] = scene
    path = ROOT/'assets/audio/episodes/cafe-a1.wav'
    path.parent.mkdir(exist_ok=True)
    with wave.open(str(path),"wb") as track:
        track.setparams((1,2,RATE,0,"NONE",""))
        for i, (name, shot, *args) in enumerate(lines):
            if name in ("Emma","Lucas"):
                speaker = int(name=="Lucas")
                text,en = args
                speed = (1.16,1.06)[speaker] + (.15 if shot in ("phrase","build") or i==29 else 0)
                if "place ? À" in text: speed = 1.25
                old = takes.get((speaker,text))
                if old:
                    with wave.open(str(reuse.with_suffix(".wav"))) as src:
                        src.setpos(round(old["start"]*RATE))
                        buf=src.readframes(round(old["duration"]*RATE))
                    samples = np.frombuffer(buf,"<i2")/32767
                    mouth,beats=old["mouth"],old["beats"]
                else:
                    samples, mouth, beats = speak(voices[speaker],text,speed,demo=True)
                scenes.append(dict(type="listen",shot=shot,fr=text,en=en,speaker=speaker,
                                   audio="episodes/"+path.name,start=track.getnframes()/RATE,
                                   duration=len(samples)/RATE,beats=beats,mouth=mouth))
                track.writeframes((samples*32767).astype("<i2").tobytes())
            elif name=="quiz":
                scenes.append(dict(type=name,duration=shot,question=args[0],options=args[1:4],
                                   answer=args[4],reveal=5))
            elif name=="practice":
                scenes.append(dict(type=name,duration=shot,fr=args[0],en=args[1]))
            else:
                scenes.append(dict(type=name,duration=shot))
    output = ROOT/'video-editor-service/lessons/cafe-a1.json'
    output.write_text('{"design":"cafe","scenes":[\n'+',\n'.join(
        json.dumps(scene,ensure_ascii=False) for scene in scenes)+'\n]}\n')
    print("Duration",sum(s["duration"] for s in scenes))


if __name__=="__main__":
    main(Path(sys.argv[1]))
