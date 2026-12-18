"""Exercise audio timing and the Gemini delivery directions without cloud calls."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import wave

import numpy as np

from gemini import speech_body
from narration import Take, RATE, narrate
from pacing import paced, word_count

FR="Tu connais déjà la fin du film ?"


def tone():
    t=np.arange(2*RATE)/RATE
    return Take(.15*np.sin(2*np.pi*220*t),[[0,"open"],[1,"soft"]],[i*.25 for i in range(7)])


class Tests(unittest.TestCase):
    def test_slow_without_pitch_shift(self):
        original=tone()
        scene=dict(fr=FR,role="question")
        self.assertIs(paced(original,scene,"natural"),original)
        slow=paced(original,scene,"slow")
        extra=paced(original,scene,"extra_slow")
        self.assertGreater(len(slow.pcm),len(original.pcm))
        self.assertGreater(len(extra.pcm),len(slow.pcm))
        for result in (slow,extra):
            self.assertLess(np.max(abs(result.pcm[-RATE//2:])),.001)
            self.assertEqual(result.mouth[-1][1],"rest")
            self.assertAlmostEqual(result.beats[4],result.mouth[1][0])
            self.assertGreater(result.beats[-1],original.beats[-1])
            peak=np.argmax(abs(np.fft.rfft(result.pcm[RATE//2:RATE*3//2])))
            self.assertAlmostEqual(peak,220,delta=2)

    def test_keep_existing_space(self):
        take=tone()
        take.pcm=np.pad(take.pcm,(0,RATE))
        result=paced(take,dict(fr="C’est vrai !",role="banter"),"slow")
        np.testing.assert_array_equal(result.pcm,take.pcm)
        self.assertEqual(word_count("Est-ce qu’aujourd’hui, ça va ?"),4)

    def test_two_speech_formats(self):
        turns=[dict(host=h,french=FR,slow=False) for h in ("Emma","Lucas")]
        for model in ("gemini-2.5-flash-preview-tts","gemini-3.8-flash-tts"):
            for pace,rate in (("slow",115),("extra_slow",95)):
                body=json.dumps(speech_body(model,turns,pace))
                self.assertIn(str(rate)+" words per minute",body)
                self.assertIn("Zephyr",body)
                self.assertIn("Puck",body)

    def test_retimed_subtitles(self):
        class Provider:
            name="sample"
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
