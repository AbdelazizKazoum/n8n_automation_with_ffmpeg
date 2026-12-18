"""Exercise a full script and review pass offline using the actual Gemini request schema."""
import json
import wave
import numpy as np
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from gemini import accept, lines, request_for, speech_body
from narration import recording_plan, narrate, RATE
from alignment import Gemini
from planning import write
from podcast import structure, validate_part

JOB=dict(id="ep-13579bdf0246",format="podcast",level="A2",topic="La vie sans téléphone",provider="gemini",
         writer="gemini-2.5-pro",tts="gemini-2.5-flash-preview-tts")

def sample(num,total):
    # Unique, short tokens let the checks detect repetition and swapped lines.
    tag=chr(96+num)
    def pair(s):
        return dict(fr=s+" "+tag,en=s+" in English "+tag)
    def turn(s):
        return dict(Emma=pair(s+" Emma"),Lucas=pair(s+" Lucas"))
    fields=structure(num,total)["properties"]
    part=dict(title="Notre téléphone",EnglishTitle="Our phones")
    if "teaser" in fields:
        part["teaser"]=turn("Une surprise")
    if "anecdote" in fields:
        story=turn("Souvenir")
        for name in ("Emma","Lucas"):
            spec=fields["anecdote"]["properties"][name]
            if spec["type"]=="array":
                story[name]=[pair("Une anecdote "+chr(97+i)) for i in range(spec["minItems"])]
        part["anecdote"]=dict(**story,illustration="phone")
    if "challenge" in fields:
        part["challenge"]=turn("Un défi")
    for name in ("story","discussion"):
        part[name]=[turn(name+" "+chr(97+i)) for i in range(fields[name]["minItems"])]
    if "intro" in fields:
        part["intro"]=dict(topic=pair("Aujourd'hui on parle du téléphone"),
                           confession=pair("Je téléphone à ma montre"),listenerQuestion=pair("Et vous"))
    if "banter" in fields:
        part["banter"]=turn("Un drôle de moment")
    if "expression" in fields:
        part["expression"]=dict(term=pair("éteindre"),explanation=pair("On dit éteindre"),
                                example=pair("Je vais éteindre"))
    if "closing" in fields:
        part["closing"]=dict(callback=pair("Ma montre attend"),takeaway=pair("Je vais me déconnecter"),
                             question=pair("Quand posez-vous le téléphone"))
    return part


def reply(obj):
    return {"candidates":[{"content":{"parts":[{"text":json.dumps(obj)}]}}]}


class PodcastTests(unittest.TestCase):
    def test_full_pipeline(self):
        for total in (1,2,3,5,10,15,20):
            with self.subTest(minutes=total), TemporaryDirectory() as tmp:
                folder=Path(tmp)
                job=dict(JOB,minutes=total,stage="script")
                if total>=3:
                    req=request_for(job,folder)
                    self.assertEqual(req["chapter"],0)
                    accept(job,folder,req,reply(dict(beats=["Partie "+str(i) for i in range(total)])))
                for stage in ("script","review"):
                    for num in range(1,total+1):
                        self.assertEqual(job["stage"],stage)
                        req=request_for(job,folder)
                        brief=json.loads(req["body"]["contents"][0]["parts"][0]["text"])
                        self.assertEqual(req["chapter"],num)
                        self.assertEqual(brief["part"],num)
                        if total>=3:
                            self.assertEqual(brief["currentBeat"],"Partie "+str(num-1))
                        if num>1:
                            self.assertEqual(len(brief["lastTurns"]),4)
                            self.assertIn("montre",brief["openingIncident"])
                        if stage=="review":
                            self.assertEqual(brief["draft"],sample(num,total))
                            chapter=json.loads((folder/f"chapter-{num:02}.json").read_text())
                            self.assertEqual(brief["readThrough"],[
                                dict(host=("Emma","Lucas")[t["speaker"]],line=t["fr"])
                                for t in chapter["lines"]])
                            if total>=5:
                                self.assertEqual(len(brief.get("storySoFar",[])),num-1)
                                self.assertEqual(len(brief["remainingDraft"]),total-num)
                            self.assertEqual("followingTurn" in brief,num<total)
                        accept(job,folder,req,reply(sample(num,total)))
                self.assertEqual(job["stage"],"voice")
                show=json.loads((folder/"script.json").read_text())
                scenes=show["scenes"]
                spoken=[s for s in scenes if s["type"]=="listen"]
                roles=[t["role"] for t in spoken]
                if total>=5:
                    self.assertEqual(roles[:2],["teaser","teaser"])
                    self.assertEqual(scenes[2]["type"],"title")
                    self.assertEqual(sum(s["type"]=="recall" for s in scenes),1)
                    self.assertEqual({s["speaker"] for s in spoken if s["shot"]=="illustrated"},{0,1})
                    self.assertTrue(any(t["shot"]=="medium" for t in spoken))
                else:
                    self.assertEqual([t["speaker"] for t in spoken],[0,1]*10*total)
                self.assertEqual(sum("Bienvenue sur Speak French Easy" in t["fr"] for t in spoken),1)
                offset=2 if total>=5 else 0
                self.assertEqual(roles[offset:offset+7],["welcome","welcome","topic","question","invite","hook","story"])
                self.assertEqual(spoken[offset+6]["speaker"],0)
                self.assertTrue(all(t["shot"]=="studio" for t in spoken if t["role"]=="example"))
                self.assertEqual(roles[-6:],["callback","takeaway","question","thanks","subscribe","goodbye"])
                self.assertIn("Merci",spoken[-3]["fr"])
                self.assertIn("abonner",spoken[-2]["fr"])
                self.assertIn("Speak French Easy",spoken[-1]["fr"])
                self.assertEqual(scenes[-1]["fr"],spoken[-4]["fr"])
                self.assertEqual(roles.count("goodbye"),1)
                self.assertIn("banter",roles)
                self.assertIn("explanation",roles)
                self.assertEqual(roles.count("example"),roles.count("explanation"))
                self.assertEqual(sum(t["type"]=="title" for t in scenes),1)
                self.assertEqual(sum(t["type"]=="quiz" for t in scenes),int(total>=3))
                self.assertEqual(sum(t["type"]=="end" for t in scenes),1)
                turns=[]
                for n in range(1,total+1):
                    group=lines(folder,n)
                    turns.extend(group)
                    req=request_for(job,folder) if n==1 else None
                    text=(req["body"] if req else speech_body(job["tts"],group,performance="Continuous"))["contents"][0]["parts"][0]["text"]
                    self.assertNotIn("last three practice phrases",text)
                    for host in ("Emma","Lucas"):
                        self.assertEqual(text.count(host+": "),sum(
                            t["host"]==host and (not i or group[i-1]["host"]!=host) for i,t in enumerate(group)))
                self.assertEqual(turns,recording_plan(show))

    def test_offline_cache(self):
        with TemporaryDirectory() as tmp:
            job=dict(JOB,minutes=3)
            folder=Path(tmp)
            samples=[sample(n,3) for n in range(1,4)]
            with patch("podcast.ask",side_effect=[dict(beats=["Début","Milieu","Fin"])]+samples*2) as model:
                write(job,folder)
                write(job,folder,True)
                write(job,folder,True)
                self.assertEqual(model.call_count,7)

    def test_join_recordings(self):
        with TemporaryDirectory() as tmp:
            job=dict(JOB,minutes=10)
            folder=Path(tmp)
            samples=[sample(n,10) for n in range(1,11)]
            with patch("podcast.ask",side_effect=[dict(beats=["Partie "+str(i) for i in range(10)])]+samples):
                write(job,folder)
            # Ten distinct synthetic tracks with known breaks between turns.
            for n in range(1,11):
                group=lines(folder,n)
                pcm=np.zeros(RATE*len(group),dtype="<i2")
                words=[]
                for i,turn in enumerate(group):
                    pcm[i*RATE+2400:(i+1)*RATE-2400]=1200*n
                    words.append(dict(start=i+.1,end=i+.9,word=turn["french"]))
                wav=folder/f"speech-{n:02}.wav"
                with wave.open(str(wav),"wb") as w:
                    w.setparams((1,2,RATE,0,"NONE",""))
                    w.writeframes(pcm.tobytes())
                wav.with_suffix(".words.json").write_text(json.dumps(words))
            narrate(job,folder,Gemini(job,folder),folder)
            scenes=json.loads((folder/"timeline.json").read_text())["scenes"]
            spoken=[s for s in scenes if s["type"]=="listen"]
            self.assertEqual(len(spoken),sum(len(lines(folder,n)) for n in range(1,11)))
            with wave.open(str(folder/(job["id"]+".wav"))) as src:
                for s in spoken:
                    src.setpos(round((s["start"]+.4)*RATE))
                    value=int.from_bytes(src.readframes(1),"little",signed=True)
                    self.assertLessEqual(abs(value-1200*s["part"]),1)
            for lang in ("fr","en"):
                subs=(folder/(lang+".srt")).read_text().strip().split("\n\n")
                self.assertEqual([e.splitlines()[-1] for e in subs],[t[lang] for t in spoken])

    def test_bad_vocabulary(self):
        part=sample(1,1)
        part["expression"]["term"]["fr"]="un mot absent"
        with self.assertRaises(ValueError):
            validate_part(part,[],1,1)


unittest.main()
