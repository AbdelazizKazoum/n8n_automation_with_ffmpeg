"""Exercise audio timing and the Gemini delivery directions without cloud calls."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import wave

import numpy as np

from gemini import speech_body
from alignment import Gemini
from narration import Take, RATE, narrate
from pacing import pace_piper, word_count

FR="Tu connais déjà la fin du film ?"


def tone():
    t=np.arange(2*RATE)/RATE
    return Take(.15*np.sin(2*np.pi*220*t),[[0,"open"],[1,"soft"]],[i*.25 for i in range(7)])


class Tests(unittest.TestCase):
    def test_natural_is_default_for_both_models(self):
        turns=[dict(host=h,french=FR,slow=False) for h in ("Emma","Lucas")]
        for model in ("gemini-2.5-flash-preview-tts","gemini-3.8-flash-tts"):
            body=json.dumps(speech_body(model,turns))
            self.assertIn("normal, unhurried French podcast pace",body)
            self.assertNotIn("words per minute",body)
            self.assertNotIn("Speak slowly",body)

    def test_gemini_preserves_samples_and_cues_at_every_pace(self):
        with TemporaryDirectory() as temp:
            root=Path(temp)
            job=dict(id="ep-0123456789ab",pace="natural",minutes=1)
            turns=["Tu as vu la fin ?", "Non, je regardais ailleurs.", "Ah bon ?"]
            script=dict(format="podcast",scenes=[dict(type="listen",part=1,role="story",
                speaker=i%2,fr=text,en="Test") for i,text in enumerate(turns)])
            (root/"script.json").write_text(json.dumps(script))
            words=[dict(start=i*1.11+.05,end=i*1.11+.95,word=t) for i,t in enumerate(turns)]
            (root/"speech-01.words.json").write_text(json.dumps(words))
            raw=np.random.default_rng(1).integers(-32768,32768,size=RATE*3+7351,dtype="<i2")
            with wave.open(str(root/"speech-01.wav"),"wb") as w:
                w.setparams((1,2,RATE,0,"NONE",""))
                w.writeframes(raw.tobytes())
            baseline=None
            for pace in ("natural","slow","extra_slow"):
                with self.subTest(pace=pace):
                    job["pace"]=pace
                    narrate(job,root,Gemini(job,root),root)
                    with wave.open(str(root/(job["id"]+".wav"))) as w:
                        audio=np.frombuffer(w.readframes(w.getnframes()),"<i2")
                    np.testing.assert_array_equal(audio[:len(raw)],raw)
                    self.assertLess(len(audio)-len(raw),RATE//30)
                    self.assertFalse(audio[len(raw):].any())
                    cues=(json.loads((root/"timeline.json").read_text())["scenes"],
                          (root/"fr.srt").read_bytes(),(root/"en.srt").read_bytes())
                    if baseline is None:
                        baseline=cues
                    self.assertEqual(cues,baseline)

    def test_piper_slow_without_pitch_shift(self):
        original=tone()
        scene=dict(fr=FR,role="question")
        self.assertIs(pace_piper(original,scene,"natural"),original)
        slow=pace_piper(original,scene,"slow")
        extra=pace_piper(original,scene,"extra_slow")
        self.assertGreater(len(slow.pcm),len(original.pcm))
        self.assertGreater(len(extra.pcm),len(slow.pcm))
        for result in (slow,extra):
            self.assertLess(np.max(abs(result.pcm[-RATE//2:])),.001)
            self.assertEqual(result.mouth[-1][1],"rest")
            self.assertAlmostEqual(result.beats[4],result.mouth[1][0])
            self.assertGreater(result.beats[-1],original.beats[-1])
            peak=np.argmax(abs(np.fft.rfft(result.pcm[RATE//2:RATE*3//2])))
            self.assertAlmostEqual(peak,220,delta=2)

    def test_piper_keep_existing_space(self):
        take=tone()
        take.pcm=np.pad(take.pcm,(0,RATE))
        result=pace_piper(take,dict(fr="C’est vrai !",role="banter"),"slow")
        np.testing.assert_array_equal(result.pcm,take.pcm)
        self.assertEqual(word_count("Est-ce qu’aujourd’hui, ça va ?"),4)

    def test_two_speech_formats(self):
        turns=[dict(host=h,french=FR,slow=False) for h in ("Emma","Lucas")]
        for model in ("gemini-2.5-flash-preview-tts","gemini-3.8-flash-tts"):
            for pace,cue in (("slow","calm, comfortable pace"),("extra_slow","more breathing room")):
                body=json.dumps(speech_body(model,turns,pace))
                self.assertIn(cue,body)
                self.assertIn("connected speech",body)
                self.assertIn("friendly French teacher",body)
                self.assertNotIn("words per minute",body)
                self.assertIn("Zephyr",body)
                self.assertIn("Puck",body)

    def test_piper_retimed_subtitles(self):
        class Provider:
            name="piper"
            def record(self,host,french,slow):
                return tone()
        with TemporaryDirectory() as temp:
            folder=Path(temp)
            script=dict(scenes=[dict(type="listen",role="question",speaker=i,fr=FR,en="Do you know?") for i in (0,1)])
            (folder/"script.json").write_text(json.dumps(script))
            job=dict(id="ep-123456789012",pace="slow")
            narrate(job,folder,Provider(),folder)
            timeline=json.loads((folder/"timeline.json").read_text())
            first,second=timeline["scenes"]
            self.assertLess(job["wpm"],150)
            self.assertEqual(first["duration"],second["start"])
            with wave.open(str(folder/(job["id"]+".wav"))) as f:
                self.assertAlmostEqual(f.getnframes()/RATE,first["duration"]+second["duration"])
            for lang in ("fr","en"):
                subs=(folder/(lang+".srt")).read_text().splitlines()
                self.assertEqual(subs[1].split()[-1],subs[5].split()[0])


unittest.main()
