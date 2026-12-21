"""Offline Gemini contract tests. No credentials, network or billable requests."""
import base64
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import wave

import numpy as np

from alignment import split
from gemini import accept, audio_bytes, request_for, select_models, speech_body
from narration import RATE


class GeminiTests(unittest.TestCase):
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
