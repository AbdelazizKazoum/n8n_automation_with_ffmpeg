"""Exercise the five-section podcast from the n8n dispatch contract through local sync."""
import base64
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

import full_script
import gemini
import main
from alignment import Gemini
from narration import narrate, RATE


def episode(minutes):
    def line(host, fr, en):
        return dict(speaker=host, fr=fr, en=en)

    sections = []
    for i, (word, meaning) in enumerate([("café","coffee"), ("pain","bread"), ("beurre","butter"),
                                         ("lait","milk"), ("thé","tea")], 1):
        rows = []
        if i == 1:
            rows.append(line("Emma", "Bienvenue sur Speak French Easy !", "Welcome to Speak French Easy!"))
        for _ in range(minutes):
            rows.extend([line("Lucas", "Je voudrais du "+word+", s'il vous plaît.", "I'd like some "+meaning+", please."),
                         line("Lucas", "Et toi, tu prends quoi ?", "What are you having?"),
                         line("Emma", "Moi, je prends un petit café.", "I'll have a small coffee.")])
        if i == 5:
            rows.append(line("Lucas", "Et vous, vous prenez quoi ?", "And you?"))
            rows.append(line("Emma", "Merci et à bientôt !", "Thank you and see you soon!"))
        sections.append(dict(section_number=i, title="Le matin", englishTitle="In the morning",
                             description=rows, phrase=dict(fr=word,en=meaning), illustration="coffee"))
    return dict(title="Au café",englishTitle="At the café",sections=sections)


def reply(data):
    return dict(candidates=[dict(content=dict(parts=[dict(text=json.dumps(data))]))])


def recording(folder, i):
    # One exact synthetic recording per audio request, with known local word times.
    turns=gemini.lines(folder,i)
    frames=RATE*2
    samples=np.zeros(frames*len(turns),dtype="<i2")
    words=[]
    for index, turn in enumerate(turns):
        samples[index*frames+2400:(index+1)*frames-2400]=i*1000
        words.append(dict(start=index*2+.1,end=index*2+1.9,word=turn["french"]))
    (folder/f"speech-{i:02}.words.json").write_text(json.dumps(words))
    inline=dict(mimeType="audio/L16;rate=24000",data=base64.b64encode(samples).decode())
    return dict(candidates=[dict(content=dict(parts=[dict(inlineData=inline)]))])


class TestFullScript(unittest.TestCase):
    def test_gemini_podcast(self):
        for minutes in (1,2,5,15,20):
            with self.subTest(minutes=minutes), TemporaryDirectory() as tmp, patch.object(main,"ROOT",Path(tmp)):
                job=main.submit(main.Topic(provider="gemini",topic="Le petit déjeuner",minutes=minutes))
                folder=main.ROOT/job["id"]
                def complete(request,result):
                    result=main.complete(main.GoogleResponse(episode=job["id"],ticket=request["ticket"],
                                                              status=200,result=result))
                    self.assertFalse(result["stopped"],main.read(folder).get("error"))
                catalog=main.dispatch(cloud=True)
                self.assertEqual(catalog["action"],"catalog")
                complete(catalog,dict(models=[dict(name="models/"+m) for m in (gemini.TEXT[0],gemini.SPEECH[0])]))
                request=main.dispatch(cloud=True)
                self.assertEqual(request["action"],"write")
                prompt=request["body"]["systemInstruction"]["parts"][0]["text"]
                self.assertIn("Débutants complets",prompt)
                if minutes==20:
                    self.assertIn("400 à 600",prompt)
                if minutes==15:
                    self.assertIn("300 à 450",prompt)
                data=episode(minutes)
                complete(request,reply(data))
                self.assertEqual(main.read(folder)["stage"],"voice")
                self.assertEqual(json.loads((folder/"full-script.json").read_text()),data)
                self.assertFalse((folder/"outline.json").exists())
                self.assertFalse(list(folder.glob("reviewed-*")))
                original=[(s["speaker"],s["fr"]) for section in data["sections"] for s in section["description"]]
                plan=main.recordings(job["id"])
                self.assertEqual([(s["host"],s["french"]) for s in plan],original)
                count=1 if minutes<=2 else 5
                for num in range(1,count+1):
                    req=main.dispatch(cloud=True)
                    self.assertEqual((req["action"],req["chapter"]),("speech",num))
                    config=req["body"]["generationConfig"]
                    self.assertEqual(config["temperature"],1)
                    voices=config["speechConfig"]["multiSpeakerVoiceConfig"]["speakerVoiceConfigs"]
                    self.assertEqual([v["voiceConfig"]["prebuiltVoiceConfig"]["voiceName"] for v in voices],["Zephyr","Puck"])
                    text=req["body"]["contents"][0]["parts"][0]["text"]
                    self.assertIn("s'il vous plaît. Et toi, tu prends quoi ?",text)
                    self.assertNotIn("What are you having?",text)
                    complete(req,recording(folder,num))
                job=main.read(folder)
                self.assertEqual(job["stage"],"align")
                narrate(job,folder,Gemini(job,folder),folder)
                scenes=json.loads((folder/"timeline.json").read_text())["scenes"]
                self.assertEqual(sum(s["type"]=="quiz" for s in scenes),int(minutes>=5))
                self.assertEqual(sum(s["type"]=="recall" for s in scenes),int(minutes>=5))
                for lang in ("fr","en"):
                    actual=[s.splitlines()[-1] for s in (folder/f"{lang}.srt").read_text().strip().split("\n\n")]
                    self.assertEqual(actual,[s[lang] for c in data["sections"] for s in c["description"]])

    def test_voice_retry_reuses_script_and_recordings(self):
        with TemporaryDirectory() as tmp, patch.object(main,"ROOT",Path(tmp)):
            job=main.submit(main.Topic(provider="gemini",topic="Au café",minutes=5))
            folder=main.ROOT/job["id"]
            job.update(tts=gemini.SPEECH[0],error="Test")
            full_script.compile_show(job,folder,episode(5))
            main.save(folder/"job.json",job)
            (folder/"speech-01.wav").touch()
            self.assertEqual(main.retry(job["id"])["stage"],"voice")
            self.assertEqual(main.dispatch(cloud=True)["chapter"],2)

    def test_caption_splitting_preserves_full_spoken_turn(self):
        fr="Nous prenons un café avec nos amis pour parler tranquillement de notre journée"
        en="We have a coffee with our friends to talk quietly about our day"
        pair=dict(fr=f"{fr}, {fr}. Oui.", en=f"{en}, {en}. Yes.")
        parts=full_script.captions(pair)
        self.assertEqual(len(parts),3)
        for lang in ("fr","en"):
            self.assertEqual(" ".join(p[lang] for p in parts),pair[lang])
        with TemporaryDirectory() as tmp:
            folder=Path(tmp)
            job=dict(stage="script",id="ep-0123456789ab",level="A1",minutes=15,
                     script_mode="full",tts=gemini.SPEECH[0],pace="natural")
            data=episode(15)
            data["sections"][0]["description"][1].update(pair)
            full_script.compile_show(job,folder,data)
            request=gemini.request_for(job,folder)
            text=request["body"]["contents"][0]["parts"][0]["text"]
            expected=[]
            for row in data["sections"][0]["description"]:
                if expected and expected[-1][0]==row["speaker"]:
                    expected[-1][1]+=" "+row["fr"]
                else:
                    expected.append([row["speaker"],row["fr"]])
            self.assertEqual(text.split("\n\n",1)[1],
                             "\n".join(host+": "+words for host,words in expected))

    def test_caption_split_cannot_bypass_frame_limit(self):
        pair=dict(fr=("Nous prenons le temps de parler ensemble "*4).strip()+". Oui.",
                  en=("We take time to talk together "*4).strip()+". Yes.")
        with self.assertRaisesRegex(ValueError,"Bilingual subtitle too long"):
            full_script.captions(pair)

    def test_mismatched_translations_stop_with_caption_location(self):
        with TemporaryDirectory() as tmp:
            folder=Path(tmp)
            job=dict(stage="script",id="ep-0123456789ab",level="A1",minutes=15,script_mode="full")
            data=episode(15)
            data["sections"][0]["description"][3].update(
                fr=("Nous parlons ensemble chaque matin "*5).strip()+".",
                en="We talk together every morning. It is a pleasant moment.")
            with self.assertRaisesRegex(ValueError,"Section 1, caption 4: Bilingual subtitle too long"):
                gemini.accept(job,folder,dict(action="write",chapter=0),reply(data))
            self.assertEqual(job["stage"],"script")
            self.assertFalse((folder/"script.json").exists())
            self.assertEqual(json.loads((folder/"full-script.json").read_text()),data)

    def test_bad_script_stops_before_speech(self):
        with TemporaryDirectory() as tmp:
            folder=Path(tmp)
            job=dict(stage="script",id="ep-0123456789ab",level="A1",minutes=5,script_mode="full")
            data=episode(5)
            for case in ("section","speaker","direction","welcome"):
                bad=deepcopy(data)
                line=bad["sections"][0]["description"][0]
                if case=="section":
                    bad["sections"].pop()
                elif case=="speaker":
                    line["speaker"]="Paul"
                elif case=="direction":
                    line["fr"]="(musique) Bienvenue sur Speak French Easy !"
                else:
                    line["fr"]="Bonjour !"
                with self.assertRaises(ValueError):
                    gemini.accept(job,folder,dict(action="write",chapter=0),reply(bad))
                self.assertEqual(job["stage"],"script")
                self.assertFalse((folder/"script.json").exists())

    def test_long_recording(self):
        # A real 20-minute request can exceed the old three-minute cap per section.
        data=np.full(241*RATE,1400,dtype="<i2")
        blob=dict(mimeType="audio/L16;rate=24000",data=base64.b64encode(data).decode())
        result=dict(candidates=[dict(content=dict(parts=[dict(inlineData=blob)]))])
        self.assertEqual(len(gemini.audio_bytes(result,480)),len(data)*2)


unittest.main()
