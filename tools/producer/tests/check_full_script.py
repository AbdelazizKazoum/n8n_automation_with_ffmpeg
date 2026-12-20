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
from narration import narrate, RATE, FRAME, Take


def episode(minutes):
    def line(host, fr, en):
        return dict(speaker=host, fr=fr, en=en)

    sections = []
    for i, (word, meaning) in enumerate([("café","coffee"), ("pain","bread"), ("beurre","butter"),
                                         ("lait","milk"), ("thé","tea")], 1):
        rows = []
        if i == 1:
            rows.append(line("Emma", "Bienvenue sur Speak French Easy !", "Welcome to Speak French Easy!"))
        for _ in range(2*minutes):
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


def insertion(brief, target=None):
    """Synthetic, distinct dialogue for checking additive recovery contracts."""
    rows=[]
    seen={full_script.norm(row["fr"]) for row in brief["draft"]["description"]}
    target=target or brief["target_additional_french_words"]
    actions=[("nous préparons le petit déjeuner ensemble.","we prepare breakfast together."),
             ("nous choisissons une table près de la fenêtre.","we choose a table near the window."),
             ("nous parlons de notre journée avec des amis.","we talk about our day with friends."),
             ("nous prenons un moment pour discuter calmement.","we take a moment to talk calmly."),
             ("nous découvrons un petit café dans le quartier.","we discover a small café in the neighbourhood."),
             ("nous demandons une carafe d'eau pour la table.","we ask for a jug of water for the table."),
             ("nous regardons le menu avant de commander.","we look at the menu before ordering."),
             ("nous partageons un bon repas avec des collègues.","we share a good meal with colleagues.")]
    for day,english in zip(("lundi","mardi","mercredi","jeudi","vendredi","samedi","dimanche"),
                           ("Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday")):
        for fr,en in actions:
            fr=f"Le {day}, {fr}"
            if full_script.norm(fr) in seen:
                continue
            rows.append(dict(speaker=("Emma","Lucas")[len(rows)%2],fr=fr,en=f"On {english}, {en}"))
            if sum(full_script.word_count(r["fr"]) for r in rows)>=target:
                return dict(section_number=brief["section_number"],
                            after_caption=max(1,len(brief["draft"]["description"])//2),description=rows)
    raise AssertionError("Not enough distinct synthetic dialogue")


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
                    self.assertIn("3240 à 3960",prompt)
                    self.assertIn("648 à 792",prompt)
                if minutes==15:
                    self.assertIn("2430 à 2970",prompt)
                    self.assertIn("486 à 594",prompt)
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

    def test_word_budget_is_guidance_and_does_not_stop_audio(self):
        for length in (5,25):
            with self.subTest(length=length), TemporaryDirectory() as tmp, patch.object(main,"ROOT",Path(tmp)):
                job=main.submit(main.Topic(provider="gemini",topic="Au café",minutes=15,pace="slow"))
                folder=main.ROOT/job["id"]
                job.update(writer=gemini.TEXT[0],tts=gemini.SPEECH[0])
                main.save(folder/"job.json",job)
                request=main.dispatch(cloud=True)
                data=episode(length)
                result=main.complete(main.GoogleResponse(episode=job["id"],ticket=request["ticket"],
                                                         status=200,result=reply(data)))
                self.assertFalse(result["stopped"])
                self.assertEqual(main.read(folder)["stage"],"voice")
                self.assertTrue((folder/"script.json").exists())
                self.assertEqual(main.dispatch(cloud=True)["action"],"speech")
                expected=sum(full_script.word_count(row["fr"]) for section in data["sections"]
                             for row in section["description"])
                self.assertEqual(main.read(folder)["words"],expected)

    def test_section_repairs_checkpoint_and_resume_before_audio(self):
        with TemporaryDirectory() as tmp, patch.object(main,"ROOT",Path(tmp)):
            job=main.submit(main.Topic(provider="gemini",topic="Au café",minutes=15,pace="slow"))
            folder=main.ROOT/job["id"]
            job.update(writer=gemini.TEXT[0],tts=gemini.SPEECH[0],error="Short script")
            main.save(folder/"job.json",job)
            original=episode(5)
            for section in original["sections"]:
                section["description"][0]["fr"]="(musique) "+section["description"][0]["fr"]
            full_script.save(folder/"full-script.json",original)
            expected=deepcopy(original)
            main.retry(job["id"])
            for number in range(1,6):
                # Reconstructing the request from disk exercises restart recovery.
                self.assertEqual(gemini.request_for(main.read(folder),folder)["chapter"],number)
                request=main.dispatch(cloud=True)
                self.assertEqual((request["action"],request["chapter"]),("write",number))
                self.assertEqual(main.read(folder)["step"],f"Revising section {number} of 5")
                brief=json.loads(request["body"]["contents"][0]["parts"][0]["text"])
                self.assertEqual(brief["draft"],expected["sections"][number-1])
                self.assertEqual((brief["french_word_minimum"],brief["french_word_maximum"]),(459,561))
                if number>1:
                    self.assertEqual(brief["previous_ending"],expected["sections"][number-2]["description"][-8:])
                replacement=episode(5)["sections"][number-1]
                result=main.complete(main.GoogleResponse(episode=job["id"],ticket=request["ticket"],
                                      status=200,result=reply(replacement)))
                self.assertFalse(result["stopped"],main.read(folder).get("error"))
                expected["sections"][number-1]=replacement
                self.assertEqual(json.loads((folder/"full-script.json").read_text()),expected)
                self.assertEqual(json.loads((folder/"full-script-original.json").read_text()),original)
                self.assertEqual(main.read(folder)["stage"],"voice" if number==5 else "script")
                self.assertEqual((folder/"script.json").exists(),number==5)
            request=main.dispatch(cloud=True)
            self.assertEqual((request["action"],request["chapter"]),("speech",1))

    def test_bad_repair_stops_without_overwriting_saved_sections(self):
        for case in ("caption","speaker","number","welcome"):
            with self.subTest(case=case), TemporaryDirectory() as tmp, patch.object(main,"ROOT",Path(tmp)):
                job=main.submit(main.Topic(provider="gemini",topic="Au café",minutes=15,pace="slow"))
                folder=main.ROOT/job["id"]
                job.update(writer=gemini.TEXT[0],tts=gemini.SPEECH[0],retry=1)
                main.save(folder/"job.json",job)
                original=episode(5)
                original["sections"][0]["description"][0]["fr"]="(musique) Bienvenue sur Speak French Easy !"
                main.save(folder/"full-script.json",original)
                request=main.dispatch(cloud=True)
                self.assertEqual(request["script_operation"],"replace")
                section=episode(15)["sections"][0]
                if case=="caption":
                    section["description"][1]["fr"]="Nous parlons ensemble "*9
                elif case=="speaker":
                    section["description"][1]["speaker"]="Paul"
                elif case=="number":
                    section["section_number"]=2
                else:
                    section["description"][0]["fr"]="Bonjour !"
                result=main.complete(main.GoogleResponse(episode=job["id"],ticket=request["ticket"],
                                                         status=200,result=reply(section)))
                self.assertTrue(result["stopped"])
                self.assertEqual(json.loads((folder/"full-script.json").read_text()),original)
                self.assertFalse((folder/"full-script-original.json").exists())
                self.assertTrue((folder/"rejected-script-section-01.json").exists())
                self.assertFalse((folder/"script.json").exists())
                self.assertEqual(main.dispatch(cloud=True)["status"],"idle")
                main.retry(job["id"])
                self.assertEqual(main.dispatch(cloud=True)["chapter"],1)

    def test_retry_resumes_short_valid_draft_and_reuses_previous_progress(self):
        with TemporaryDirectory() as tmp, patch.object(main,"ROOT",Path(tmp)):
            job=main.submit(main.Topic(provider="gemini",topic="Au café",minutes=15,pace="slow"))
            folder=main.ROOT/job["id"]
            job.update(writer=gemini.TEXT[0],tts=gemini.SPEECH[0],error="Old word-count restriction")
            main.save(folder/"job.json",job)
            original=episode(5)
            main.save(folder/"full-script.json",original)
            section=episode(10)["sections"][0]
            main.save(folder/"rejected-script-section-01.json",section)
            self.assertEqual(main.retry(job["id"])["stage"],"voice")
            repaired=json.loads((folder/"full-script.json").read_text())
            self.assertEqual(repaired["sections"][0],section)
            self.assertEqual(repaired["sections"][1:],original["sections"][1:])
            self.assertEqual(main.dispatch(cloud=True)["action"],"speech")

    def test_pending_legacy_insertion_can_finish_below_the_old_budget(self):
        with TemporaryDirectory() as tmp, patch.object(main,"ROOT",Path(tmp)):
            job=main.submit(main.Topic(provider="gemini",topic="Au café",minutes=15,pace="slow"))
            folder=main.ROOT/job["id"]
            job.update(writer=gemini.TEXT[0],tts=gemini.SPEECH[0],retry=1)
            main.save(folder/"job.json",job)
            original=episode(5)
            main.save(folder/"full-script.json",original)
            brief=dict(draft=original["sections"][0],section_number=1)
            added=insertion(brief,80)
            state=main.read(folder)
            state["pending"]=dict(ticket="offline-ticket",action="write",chapter=1,script_operation="insert",
                                  repair_source_words=sum(full_script.word_count(r["fr"]) for r in brief["draft"]["description"]))
            main.save(folder/"job.json",state)
            result=main.complete(main.GoogleResponse(episode=job["id"],ticket="offline-ticket",
                                                     status=200,result=reply(added)))
            self.assertFalse(result["stopped"])
            working=deepcopy(original["sections"][0])
            at=added["after_caption"]
            working["description"][at:at]=added["description"]
            self.assertEqual(json.loads((folder/"full-script.json").read_text())["sections"][0],working)
            self.assertEqual(main.read(folder)["stage"],"voice")
            self.assertEqual(main.dispatch(cloud=True)["action"],"speech")

    def test_invalid_insertions_preserve_the_best_working_draft(self):
        for case in ("position","midphrase","caption","speaker","duplicate","source"):
            with self.subTest(case=case), TemporaryDirectory() as tmp, patch.object(main,"ROOT",Path(tmp)):
                job=main.submit(main.Topic(provider="gemini",topic="Au café",minutes=15,pace="slow"))
                folder=main.ROOT/job["id"]
                job.update(writer=gemini.TEXT[0],tts=gemini.SPEECH[0],retry=2)
                main.save(folder/"job.json",job)
                original=episode(5)
                main.save(folder/"full-script.json",original)
                best=episode(10)["sections"][0]
                if case=="midphrase": best["description"][1]["fr"]="Je voudrais"
                main.save(folder/"rejected-script-section-01.json",best)
                brief=dict(draft=best,section_number=1,target_additional_french_words=145)
                added=insertion(brief)
                state=main.read(folder)
                state["pending"]=dict(ticket="offline-ticket",action="write",chapter=1,script_operation="insert",
                                      repair_source_words=sum(full_script.word_count(r["fr"]) for r in best["description"]))
                main.save(folder/"job.json",state)
                if case=="position": added["after_caption"]=0
                if case=="midphrase": added["after_caption"]=2
                if case=="caption": added["description"][0]["fr"]="Nous parlons ensemble "*9
                if case=="speaker": added["description"][0]["speaker"]="Paul"
                if case=="duplicate": added["description"][0]=deepcopy(best["description"][1])
                if case=="source":
                    state=main.read(folder)
                    state["pending"]["repair_source_words"]+=1
                    main.save(folder/"job.json",state)
                result=main.complete(main.GoogleResponse(episode=job["id"],ticket="offline-ticket",
                                                         status=200,result=reply(added)))
                self.assertTrue(result["stopped"])
                self.assertEqual(json.loads((folder/"working-script-section-01.json").read_text()),best)
                self.assertEqual(json.loads((folder/"full-script.json").read_text()),original)
                self.assertTrue((folder/"rejected-script-insertion-01.json").is_file())
                self.assertFalse((folder/"script.json").is_file())

    def test_bad_global_draft_uses_complete_writing_request(self):
        with TemporaryDirectory() as tmp:
            folder=Path(tmp)
            job=dict(stage="script",topic="Au café",minutes=15,level="A1",script_mode="full",
                     retry=1,writer=gemini.TEXT[0],tts=gemini.SPEECH[0])
            data=episode(5)
            data["sections"].pop()
            main.save(folder/"full-script.json",data)
            request=gemini.request_for(job,folder)
            self.assertEqual(request["chapter"],0)
            self.assertEqual(request["body"]["generationConfig"]["responseJsonSchema"],full_script.SCHEMA)

    def test_retry_compiles_saved_completed_repair_without_rewriting(self):
        with TemporaryDirectory() as tmp, patch.object(main,"ROOT",Path(tmp)):
            job=main.submit(main.Topic(provider="gemini",topic="Au café",minutes=15,pace="slow"))
            folder=main.ROOT/job["id"]
            job.update(writer=gemini.TEXT[0],tts=gemini.SPEECH[0],error="Interrupted after saving last section")
            main.save(folder/"job.json",job)
            data=episode(15)
            main.save(folder/"full-script.json",data)
            self.assertEqual(main.retry(job["id"])["stage"],"voice")
            self.assertTrue((folder/"script.json").is_file())
            self.assertEqual(json.loads((folder/"full-script.json").read_text()),data)
            self.assertEqual(main.dispatch(cloud=True)["action"],"speech")

    def test_recorded_duration_is_advisory_at_previous_boundaries(self):
        class Provider:
            name="gemini"
            def __init__(self,frames,turns):
                base,extra=divmod(frames,turns)
                self.frames=iter([base+int(i<extra) for i in range(turns)])
            def record(self,host,french,slow):
                frames=next(self.frames)
                seconds=frames/30
                words=len(french.replace(" !","!").replace(" ?","?").split())
                return Take(np.full(frames*FRAME,.1,dtype=np.float32),
                            [[0,"open"]],np.linspace(.05,seconds-.05,words).tolist())
        for total_frames in (round(13.5*60*30)-1,round(16.5*60*30)+1):
            with self.subTest(total_frames=total_frames), TemporaryDirectory() as tmp:
                folder=Path(tmp)
                job=dict(stage="align",id="ep-0123456789ab",level="A1",minutes=15,script_mode="full")
                full_script.compile_show(job,folder,episode(15))
                script=json.loads((folder/"script.json").read_text())
                pauses=sum(round(s["duration"]*30) for s in script["scenes"] if s["type"]!="listen")
                turns=sum(s["type"]=="listen" for s in script["scenes"])
                narrate(job,folder,Provider(total_frames-pauses,turns),folder)
                timeline=json.loads((folder/"timeline.json").read_text())
                self.assertEqual(sum(round(s["duration"]*30) for s in timeline["scenes"]),total_frames)
                self.assertTrue((folder/(job["id"]+".wav")).is_file())
                self.assertTrue((folder/"fr.srt").is_file())
                self.assertFalse((folder/(job["id"]+".part")).exists())

    def test_long_recording(self):
        # A real 20-minute request can exceed the old three-minute cap per section.
        data=np.full(241*RATE,1400,dtype="<i2")
        blob=dict(mimeType="audio/L16;rate=24000",data=base64.b64encode(data).decode())
        result=dict(candidates=[dict(content=dict(parts=[dict(inlineData=blob)]))])
        self.assertEqual(len(gemini.audio_bytes(result,480)),len(data)*2)


unittest.main()
