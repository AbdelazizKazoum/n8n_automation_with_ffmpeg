"""Offline stage tests. All artifacts, including the substitute audio, are temporary."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest

import numpy as np
from fastapi import HTTPException
from pydantic import ValidationError
import main
from narration import narrate, Take
from planning import validate, write


def chapter(subject):
    words = "pomme orange poire cerise prune fraise pêche".split()
    return dict(title=subject, EnglishTitle="Fruit",
                dialogue=[dict(Emma=dict(fr=f"{subject} une {w} ?", en="A fruit ?"),
                               Lucas=dict(fr=f"{subject} voici une {w}.", en="Here is a fruit."))
                          for w in words],
                vocabulary=[dict(fr="une "+word, en=meaning)
                            for word,meaning in zip(words, ["apple","orange","pear"])])


class StandIn:
    name = "test-provider"

    def __init__(self, frames):
        self.frames = frames
        self.hosts = set()

    def record(self, host, french, slow):
        self.hosts.add(host)
        duration = self.frames / 30
        n = len(french.replace(" ?", "?").split())
        return Take(np.ones(self.frames * 800) * 0.05, [[0, "open"], [duration, "rest"]],
                    [i * duration / n for i in range(n)])


class Tests(unittest.TestCase):
    def test_looks(self):
        with TemporaryDirectory() as tmp, patch.object(main,"ROOT",Path(tmp)):
            topic=main.Topic(topic="La nuit à Paris")
            rotation=list(main.PRESETS)[:6]
            for name in rotation:
                self.assertEqual(main.looks()["automatic"],name)
                job=main.submit(topic)
                self.assertEqual(job["look_name"],name)
                self.assertEqual(job["visuals"],main.PRESETS[name].model_dump())
            custom=main.PRESETS["Christmas special"].model_dump()
            custom["emma"]["color"]="#5566aa"
            job=main.submit(main.Topic(topic=topic.topic,visuals=custom))
            self.assertEqual(job["look_name"],"Custom")
            self.assertEqual(main.read(Path(tmp)/job["id"])["visuals"],custom)
            self.assertEqual(main.looks()["automatic"],rotation[0])
            for key,bad in (("color","#bad"),("hair","swept"),("outfit","unknown")):
                with self.assertRaises(ValidationError):
                    main.Look(emma={**custom["emma"],key:bad})

    def test_validation(self):
        draft = chapter("Alors")
        draft["vocabulary"][0]["fr"] = "un melon"
        with self.assertRaises(ValueError):
            validate(draft, set())

    def test_stages(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            job = dict(id="ep-0123456789ab", level="B1", minutes=2, topic="Fruit",
                       visuals=main.PRESETS["Reading room"].model_dump())
            drafts = [chapter("Alors"), chapter("Maintenant")]
            with patch("planning.ask", side_effect=drafts + drafts) as model:
                write(job,folder)
                write(job,folder,review=True)
                write(job,folder,review=True)
                self.assertEqual(model.call_count,4)
            original = (folder/"script.json").read_bytes()
            scenes = json.loads(original)["scenes"]
            self.assertEqual(sum(s["type"] == "practice" for s in scenes),6)
            quizzes = [s for s in scenes if s["type"] == "quiz"]
            self.assertEqual(len(quizzes),2)
            for s in quizzes:
                self.assertEqual(s["options"][s["answer"]], {
                    "apple":"une pomme","orange":"une orange","pear":"une poire"}[s["meaning"]])
            for frames, end in [(30, "00:00:04,500"), (60, "00:00:05,500")]:
                provider = StandIn(frames)
                narrate(job,folder,provider,folder)
                result = json.loads((folder/"timeline.json").read_text())
                self.assertEqual(provider.hosts, {"Emma","Lucas"})
                self.assertEqual(result["voice_provider"],provider.name)
                self.assertEqual(result["visuals"],job["visuals"])
                self.assertEqual(result["scenes"][1]["duration"], frames/30)
                self.assertEqual(result["scenes"][2]["start"], frames/30)
                for lang in ("fr","en"):
                    self.assertEqual((folder/(lang+".srt")).read_text().splitlines()[1],
                                     "00:00:03,500 --> "+end)
                self.assertEqual(original,(folder/"script.json").read_bytes())

    def test_queue(self):
        with TemporaryDirectory() as tmp, patch.object(main, "ROOT", Path(tmp)), patch.object(main, "running", None):
            with self.assertRaises(HTTPException):
                main.submit(main.Topic(topic="    "))
            with self.assertRaises(ValidationError):
                main.Topic(topic="Paris",level="C2")
            submitted = main.submit(main.Topic(topic="Une visite"))
            self.assertEqual(submitted["pace"],"natural")
            episode = submitted["id"]
            with self.assertRaises(HTTPException):
                main.retry(episode)
            with self.assertRaises(HTTPException):
                main.download(episode,"job.json")
            with self.assertRaises(HTTPException):
                main.recordings(episode)
            with patch.object(main.pool,"submit") as submit:
                self.assertEqual(main.dispatch()["id"],episode)
                self.assertEqual(main.dispatch()["status"],"busy")
                submit.assert_called_once()
            folder = main.ROOT / episode
            job = main.read(folder)
            job.update(stage="voice", minutes=1, format="lesson")
            with patch("planning.ask", return_value=chapter("Alors")):
                write(job, folder)
            main.save(folder/"job.json",job)
            plan = main.recordings(episode)
            self.assertEqual(len(plan),17)
            self.assertEqual([a["host"] for a in plan[:2]], ["Emma","Lucas"])
            self.assertEqual([a["scene"] for a in plan if a["slow"]],[15,17,19])
            text = main.download(episode,"voices.txt").body.decode().splitlines()
            self.assertEqual(text,[a["host"]+": "+a["french"] for a in plan])


unittest.main()
