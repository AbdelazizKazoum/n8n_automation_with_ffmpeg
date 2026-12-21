"""Offline Gemini contract tests. No credentials, network or billable requests."""
import base64
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import wave

import numpy as np
from fastapi.testclient import TestClient

import main
from alignment import split
from gemini import accept, audio_bytes, request_for, select_models, speech_body
from gemini_speech import TTS_MODEL
from narration import RATE


class GeminiTests(unittest.TestCase):
    def test_new_podcast_selects_reels_tts_and_resumes_saved_sections(self):
        with TemporaryDirectory() as temp, patch.object(main,"ROOT",Path(temp)):
            client=TestClient(main.app,base_url="http://localhost")
            response=client.post("/jobs",json={"topic":"Au marché","provider":"gemini","format":"podcast"})
            self.assertEqual(response.status_code,202)
            id_=response.json()["id"]
            folder=Path(temp)/id_
            catalog=client.post("/dispatch?cloud=true").json()
            self.assertEqual(catalog["action"],"catalog")
            models={"models":[{"name":"models/gemini-2.5-pro"},
                              {"name":"models/gemini-2.5-flash-preview-tts"},
                              {"name":f"models/{TTS_MODEL}","supportedGenerationMethods":["generateContent"]}]}
            result=client.post("/gemini/result",json={"episode":id_,"ticket":catalog["ticket"],"status":200,"result":models})
            self.assertFalse(result.json()["stopped"])
            job=main.read(folder)
            self.assertEqual(job["tts"],TTS_MODEL)
            job.update(stage="voice",recordings=2)
            main.save(folder/"job.json",job)
            main.save(folder/"script.json",{"format":"podcast","scenes":[
                {"type":"listen","part":2,"speaker":0,"fr":"Bonjour.","en":"Hello."},
                {"type":"listen","part":2,"speaker":1,"fr":"Salut.","en":"Hi."},
            ]})
            saved=folder/"speech-01.wav"
            saved.write_bytes(b"saved section")
            request=client.post("/dispatch?cloud=true").json()
            self.assertEqual((request["action"],request["model"],request["chapter"]),("speech",TTS_MODEL,2))
            parts=request["body"]["contents"][0]["parts"]
            self.assertEqual([(p["speechMetadata"]["speaker"],p["text"]) for p in parts],
                             [("Emma","Bonjour."),("Lucas","Salut.")])
            voices=request["body"]["generationConfig"]["speechConfig"]["multiSpeakerVoiceConfig"]["speakerVoiceConfigs"]
            self.assertEqual([(v["speaker"],v["voiceConfig"]["voice"]) for v in voices],
                             [("Emma","Zephyr"),("Lucas","Puck")])
            pcm=np.full(5*RATE,800,dtype="<i2").tobytes()
            stream=BytesIO()
            with wave.open(stream,"wb") as src:
                src.setparams((1,2,RATE,0,"NONE",""))
                src.writeframes(pcm)
            block=dict(inlineData=dict(mimeType="audio/wav",data=base64.b64encode(stream.getvalue()).decode()))
            result=client.post("/gemini/result",json={"episode":id_,"ticket":request["ticket"],"status":200,
                                                    "result":{"candidates":[{"content":{"parts":[block]}}]}})
            self.assertEqual(result.json()["stage"],"align")
            self.assertEqual(saved.read_bytes(),b"saved section")
            with wave.open(str(folder/"speech-02.wav")) as src:
                self.assertEqual(src.readframes(src.getnframes()),pcm)

    def test_new_podcast_stops_if_reels_tts_is_unavailable(self):
        job=dict(format="podcast",script_mode="full")
        with self.assertRaisesRegex(ValueError,"Gemini 3.8 Flash TTS is unavailable"):
            select_models(job,{"models":[{"name":"models/gemini-2.5-pro"},
                                          {"name":"models/gemini-2.5-flash-preview-tts"},
                                          {"name":f"models/{TTS_MODEL}","supportedGenerationMethods":["countTokens"]}]})
        self.assertNotIn("tts",job)

    def test_two_hosts_through_review(self):
        with TemporaryDirectory() as temp:
            folder=Path(temp)
            job=dict(id="ep-0123456789ab",stage="script",topic="Fruits",minutes=1,level="A1")
            accept(job,folder,request_for(job,folder),
                   {"models":[{"name":"models/gemini-2.5-pro"},
                              {"name":"models/gemini-2.5-flash-preview-tts"}]})
            words="pomme orange poire cerise prune fraise pêche".split()
            draft=dict(title="Au marché",EnglishTitle="At the market",
                       dialogue=[dict(Emma=dict(fr=f"Une {w} ?",en="A fruit?"),
                                      Lucas=dict(fr=f"Voici une {w}.",en="Here is a fruit."))
                                 for w in words],
                       vocabulary=[dict(fr="une "+f,en=e)
                                   for f,e in zip(words,["apple","orange","pear"])])
            for stage in ("script","review"):
                self.assertEqual(job["stage"],stage)
                req=request_for(job,folder)
                self.assertEqual(req["action"],"write")
                response={"candidates":[{"content":{"parts":[{"text":json.dumps(draft)}]}}]}
                accept(job,folder,req,response)
            req=request_for(job,folder)
            self.assertEqual(req["action"],"speech")
            config=req["body"]["generationConfig"]["speechConfig"]
            pairs=config["multiSpeakerVoiceConfig"]["speakerVoiceConfigs"]
            self.assertEqual({p["speaker"]:p["voiceConfig"]["prebuiltVoiceConfig"]["voiceName"]
                              for p in pairs},{"Emma":"Zephyr","Lucas":"Puck"})
            prompt=req["body"]["contents"][0]["parts"][0]["text"]
            self.assertEqual(prompt.count("Emma: "),9)
            self.assertEqual(prompt.count("Lucas: "),8)
            self.assertNotIn("Here is a fruit",prompt)
            data=base64.b64encode(np.full(5*RATE,800,dtype="<i2").tobytes()).decode()
            block=dict(inlineData=dict(mimeType="audio/L16;codec=pcm;rate=24000",data=data))
            accept(job,folder,req,{"candidates":[{"content":{"parts":[block]}}]})
            self.assertEqual(job["stage"],"align")
            with wave.open(str(folder/"speech-01.wav")) as src:
                self.assertEqual(src.getnframes(),5*RATE)

    def test_alternate_speech_format(self):
        turns=[dict(host="Emma",french="Bonjour",slow=False),dict(host="Lucas",french="Salut",slow=True)]
        body=speech_body("gemini-3.8-flash-tts",turns)
        self.assertEqual([p["annotations"][0]["speaker"] for p in body["input"][0]["content"]],["Emma","Lucas"])
        stream=BytesIO()
        with wave.open(stream,"wb") as src:
            src.setparams((1,2,RATE,0,"NONE",""))
            src.writeframes(np.full(5*RATE,800,dtype="<i2").tobytes())
        part=dict(type="audio",data=base64.b64encode(stream.getvalue()).decode())
        self.assertEqual(len(audio_bytes(dict(steps=[dict(type="model_output",content=[part])]))),10*RATE)

    def test_missing_models_and_spoken_text(self):
        with self.assertRaises(ValueError):
            select_models({},{"models":[]})
        with self.assertRaises(ValueError):
            list(split([dict(french="Bonjour")],np.zeros(RATE),[]))
        with self.assertRaises(ValueError):
            audio_bytes({"candidates":[{"content":{"parts":[]}}]})

    def test_split_reassembles_without_dropped_samples(self):
        turns=[dict(french="Un café ?"),dict(french="Bien sûr !")]
        words=[dict(word=w,start=t,end=t+.3) for w,t in zip(("Un","café","Bien","sûr"),(.1,.5,1.1,1.5))]
        pcm=np.ones(2*RATE,dtype=np.float32)*.1
        pcm[int(.85*RATE):int(1.1*RATE)]=0
        takes=list(split(turns,pcm,words))
        self.assertEqual([len(t.beats) for t in takes],[2,2])
        np.testing.assert_array_equal(np.concatenate([t.pcm for t in takes]),pcm)

    def test_split_uses_the_supplied_normalizer_on_both_sides(self):
        from shorts_alignment import spoken_letters
        turns=[dict(french='Un rendez-vous à dix heures trente.'),
               dict(french='Oui ce rendez-vous à dix heures trente.')]
        tokens=('Un','rendez-vous','à','10h30','Oui','se','rendez-vous','à','10h30')
        times=(.1,.3,.6,.8,2.1,2.3,2.5,2.8,3.0)
        words=[dict(word=w,start=t,end=t+.15) for w,t in zip(tokens,times)]
        pcm=np.ones(4*RATE,dtype=np.float32)*.1
        takes=list(split(turns,pcm,words,normalizer=spoken_letters))
        self.assertEqual(len(takes),2)
        self.assertEqual([len(t.beats) for t in takes],[6,7])
        np.testing.assert_array_equal(np.concatenate([t.pcm for t in takes]),pcm)


unittest.main()
