"""Offline Reels contracts, ticket ownership, persistence and recovery. No paid calls."""
import base64
from datetime import datetime, timedelta, timezone
import json
from io import BytesIO
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
import wave

from fastapi.testclient import TestClient

temporary = tempfile.TemporaryDirectory()
os.environ["SHORTS_DATA"] = temporary.name
import shorts_main as main
import shorts_voices as slow_voices
from shorts_script import ShortTopic, TTS_MODEL, normalize_script, writing_body, voice_body, save_audio, script_targets
from shorts_store import Store, load, save
from shorts_alignment import spoken_letters
from shorts_pacing import assess_voice
from shorts_backgrounds import MAX_UPLOAD
try:
    from PIL import Image
except ImportError:
    Image = None  # Image-upload checks run in the separate Reels image.


def raw_script(arabic=False):
    script = {"title": "Un rendez-vous", "turns": [
        dict(speaker=("emma", "lucas")[i % 2],
             fr_chunks=["Bonjour, je voudrais", "un rendez-vous pour demain matin."],
             en_chunks=["Hello, I would like", "an appointment for tomorrow morning."])
        for i in range(24)]}
    if arabic:
        for turn in script["turns"]:
            turn["ar_chunks"] = ["مرحبًا، أود", "حجز موعد صباح الغد."]
    return script


class Reels(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        main.store = Store(self.temp.name)
        main.running = None
        self.client = TestClient(main.app)
        self.settings = ShortTopic(topic="A visitor asks for an appointment", target_seconds=120).model_dump()

    def tearDown(self):
        self.temp.cleanup()

    def job(self):
        response = self.client.post("/jobs", json=self.settings)
        self.assertEqual(response.status_code, 201)
        return response.json()

    def posting_fixture(self):
        id_ = self.job()["id"]
        job = main.store.get(id_)
        folder = main.store.folder(id_)
        script = normalize_script(raw_script(arabic=True), job["settings"])
        save(folder / "script.json", script)
        save(folder / "verification.json", dict(mediaDecode="passed", width=1080, height=1920, videoSeconds=105))
        (folder / "video.mp4").write_bytes(b"offline fixture")
        job.update(stage="ready", writer="test-writer")
        main.store.write(job)
        return f"/jobs/{id_}", folder

    def test_posting_template_and_gemini_callback_keep_verified_export(self):
        path, folder = self.posting_fixture()
        draft = self.client.get(path + "/posting").json()["draft"]
        self.assertEqual(set(draft["platforms"]), {"facebook", "instagram", "tiktok", "youtube"})
        self.assertIn("English and Arabic", draft["platforms"]["tiktok"]["description"])
        self.assertEqual(self.client.post(path + "/posting/generate", json={}).status_code, 202)
        work = self.client.post("/dispatch").json()
        self.assertEqual(work["action"], "posting")
        self.assertIn("Un rendez-vous", work["body"]["contents"][0]["parts"][0]["text"])
        result = dict(title="Prendre rendez-vous en français · A1", tags=["rendez-vous", "A1"],
                      **{platform: f"Un rendez-vous sur {platform}." for platform in draft["platforms"]})
        candidate = {"content": {"parts": [{"text": json.dumps(result)}]}, "finishReason": "STOP"}
        callback = dict(id=work["id"], ticket=work["ticket"], status=200, result={"candidates": [candidate]})
        self.assertEqual(self.client.post("/gemini/result", json=callback).json()["stage"], "ready")
        self.assertEqual(self.client.post("/gemini/result", json=callback).status_code, 409)
        fresh = self.client.get(path + "/posting").json()["draft"]
        self.assertEqual(fresh["source"], "gemini")
        self.assertIn("rendez-vous", fresh["platforms"]["tiktok"]["tags"])
        self.assertEqual(self.client.put(path + "/posting", json={"revision": 0, "platforms": draft["platforms"]}).status_code, 409)
        self.assertEqual((folder / "video.mp4").read_bytes(), b"offline fixture")

    def test_publication_approval_and_ambiguous_upload_survive_restart(self):
        path, folder = self.posting_fixture()
        approved = dict(platform="youtube", revision=0, visibility="private", made_for_kids=False)
        headers = {"X-Reels-Worker": "offline-worker"}
        with patch.dict(os.environ, {"REELS_PUBLISH_WORKER_KEY": "offline-worker", "REELS_FACEBOOK_MAX_SECONDS": "90"}):
            self.assertEqual(self.client.post(path + "/publications", json=dict(approved, platform="tiktok")).status_code, 422)
            self.assertEqual(self.client.post(path + "/publications", json=dict(approved, platform="facebook")).status_code, 422)
            self.assertEqual(self.client.post(path + "/publications", json=dict(approved, made_for_kids=None)).status_code, 422)
            due = (datetime.now(timezone.utc) + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")
            request = dict(approved, publish_local=due, timezone="UTC")
            self.assertEqual(self.client.post(path + "/publications", json=request).status_code, 202)
            self.assertEqual(self.client.post("/publishing/claim/youtube", headers=headers).json()["action"], "idle")
            self.assertEqual(self.client.post(path + "/publications/youtube/cancel", json={}).status_code, 200)
            self.assertEqual(self.client.post(path + "/publications", json=approved).status_code, 202)
            draft = self.client.get(path + "/posting").json()["draft"]
            draft["platforms"]["youtube"]["title"] = "Title edited after scheduling"
            self.assertEqual(self.client.put(path + "/posting", json={"revision": 0, "platforms": draft["platforms"]}).status_code, 200)
            main.store = Store(self.temp.name)
            self.assertEqual(self.client.post("/publishing/claim/youtube").status_code, 403)
            claim = self.client.post("/publishing/claim/youtube", headers=headers).json()
            self.assertEqual(claim["action"], "upload")
            self.assertIn("Un rendez-vous", claim["title"])
            self.assertIs(claim["made_for_kids"], False)
            self.assertEqual(self.client.post("/publishing/claim/youtube", headers=headers).json()["action"], "idle")
            records = load(folder / "publications.json")
            records["youtube"]["lease"] = "2000-01-01T00:00:00+00:00"
            save(folder / "publications.json", records)
            self.assertEqual(self.client.post("/publishing/claim/youtube", headers=headers).json()["action"], "idle")
            self.assertEqual(self.client.get(path + "/posting").json()["deliveries"]["youtube"]["status"], "needs_review")
            self.assertEqual(self.client.post(path + "/publications", json=dict(approved, revision=1)).status_code, 409)

    def test_planner_job_submission_is_idempotent(self):
        url = "/jobs?plan_id=reel-0123456789ab"
        first = self.client.post(url, json=self.settings)
        self.assertEqual(first.status_code, 201)
        self.assertEqual(self.client.post(url, json=self.settings).json()["id"], first.json()["id"])
        self.assertEqual(self.client.post(url, json=dict(self.settings, topic="A different appointment")).status_code, 409)
        self.assertEqual(len(self.client.get("/jobs").json()), 1)

    def test_worker_processing_receipt_links_to_private_short(self):
        path, folder = self.posting_fixture()
        headers = {"X-Reels-Worker": "offline-worker"}
        with patch.dict(os.environ, {"REELS_PUBLISH_WORKER_KEY": "offline-worker"}):
            approved = dict(platform="youtube", revision=0, visibility="private", made_for_kids=False)
            self.assertEqual(self.client.post(path + "/publications", json=approved).status_code, 202)
            claim = self.client.post("/publishing/claim/youtube", headers=headers).json()
            receipt = {key: claim[key] for key in ("job", "platform", "ticket")}
            receipt.update(status="processing", remote_id="fixture123")
            self.assertEqual(self.client.post("/publishing/result", json=receipt, headers=headers).status_code, 200)
            self.assertEqual(self.client.post("/publishing/result", json=receipt, headers=headers).status_code, 409)
            records = load(folder / "publications.json")
            records["youtube"]["due"] = "2000-01-01T00:00:00+00:00"
            save(folder / "publications.json", records)
            main.store = Store(self.temp.name)
            poll = self.client.post("/publishing/claim/youtube", headers=headers).json()
            self.assertEqual((poll["action"], poll["remote_id"]), ("check", "fixture123"))
            receipt.update(ticket=poll["ticket"], status="uploaded")
            self.assertEqual(self.client.post("/publishing/result", json=receipt, headers=headers).status_code, 200)
            delivery = self.client.get(path + "/posting").json()["deliveries"]["youtube"]
            self.assertEqual(delivery["url"], "https://www.youtube.com/shorts/fixture123")
            self.assertEqual(delivery["status"], "uploaded")

    def test_input_contract_and_isolation(self):
        for field, value in (("topic", "   "), ("background", "../podcast"), ("left_name", " "),
                             ("target_seconds", 900), ("emma_outfit", "unknown")):
            self.assertEqual(self.client.post("/jobs", json=dict(self.settings, **{field: value})).status_code, 422)
        job = self.job()
        self.assertTrue(job["id"].startswith("reel-"))
        self.assertEqual(self.client.get("/jobs/ep-123456789abc").status_code, 404)
        self.assertEqual(self.client.get(f"/jobs/{job['id']}/files/job.json").status_code, 404)
        self.assertEqual(self.client.get(f"/jobs/{job['id']}/files/script-request.json").status_code, 404)

    def test_styling_preview_cache_depends_only_on_appearance(self):
        def build(folder):
            (folder / 'review.html').write_text('<html>Scene preview</html>')
        with patch.object(main.media, 'preflight', side_effect=build) as render:
            first = self.client.post('/preview', json=self.settings)
            self.assertEqual(first.status_code, 200)
            changed_topic = dict(self.settings, topic='Another topic with the same styling', target_seconds=90)
            self.assertEqual(self.client.post('/preview', json=changed_topic).json()['url'], first.json()['url'])
            self.assertEqual(render.call_count, 1)
            changed_background = self.client.post('/preview', json=dict(self.settings, background='shop'))
            self.assertNotEqual(changed_background.json()['url'], first.json()['url'])
            self.assertEqual(render.call_count, 2)
        self.assertEqual(self.client.get(first.json()['url']).status_code, 200)
        self.assertEqual(main.store.jobs(), [])

    def test_failed_preview_does_not_cache_partial_html(self):
        def fail(folder):
            (folder / 'review.html').write_text('<html>Partial preview</html>')
            raise ValueError('PRIVATE PROCESS DETAIL')
        with patch.object(main.media, 'preflight', side_effect=fail):
            response = self.client.post('/preview', json=self.settings)
        self.assertEqual(response.status_code, 503)
        self.assertNotIn('PRIVATE', response.text)
        folder = next((main.store.root / 'styling-previews').iterdir())
        self.assertEqual(self.client.get('/preview/'+folder.name).status_code, 404)
        def recover(folder):
            (folder / 'review.html').write_text('<html>Complete preview</html>')
        with patch.object(main.media, 'preflight', side_effect=recover) as render:
            response = self.client.post('/preview', json=self.settings)
            self.assertEqual(response.status_code, 200)
            render.assert_called_once()
        self.assertIn('Complete preview', self.client.get(response.json()['url']).text)

    def upload(self, color='red'):
        data = BytesIO()
        Image.new('RGB', (800, 600), color).save(data, 'PNG')
        response = self.client.post('/backgrounds', content=data.getvalue())
        self.assertEqual(response.status_code, 201)
        return response.json()['id']

    @unittest.skipUnless(Image, 'Image-upload dependencies are in shorts-service')
    def test_image_upload_validation_and_frozen_job_copy(self):
        for content in (b'not an image', b'<svg xmlns="http://www.w3.org/2000/svg"/>'):
            self.assertEqual(self.client.post('/backgrounds', content=content).status_code, 422)
        self.assertEqual(self.client.post('/backgrounds', content=b'x'*(MAX_UPLOAD+1)).status_code, 413)
        key = self.upload()
        self.assertEqual(key, self.upload())
        self.assertEqual(self.client.post('/jobs', json=dict(self.settings, background_image='../job.json')).status_code, 422)
        self.assertEqual(self.client.post('/jobs', json=dict(self.settings, background_image='a'*64)).status_code, 422)
        self.settings.update(background_image=key, show_characters=False)
        job = self.job()
        folder = main.store.folder(job['id'])
        original = (folder / 'background.jpg').read_bytes()
        self.upload('blue')
        (main.store.root / 'backgrounds' / (key+'.jpg')).unlink()
        main.media.prepare_appearance(folder)
        self.assertEqual((folder / 'background.jpg').read_bytes(), original)
        appearance = load(folder / 'appearance.json')
        self.assertFalse(appearance['showCharacters'])
        self.assertEqual(base64.b64decode(appearance['backgroundImage'].split(',')[1]), original)
        self.assertEqual(Store(self.temp.name).get(job['id'])['settings'], dict(self.settings, arabic_captions=True))
        # An older job with neither new field retains its original visible cast.
        old = main.store.create({k: v for k, v in self.settings.items() if k not in ('background_image', 'show_characters', 'show_desk')})
        old_folder = main.store.folder(old['id'])
        main.media.prepare_appearance(old_folder)
        appearance = load(old_folder / 'appearance.json')
        self.assertTrue(appearance['showCharacters'])
        self.assertTrue(appearance['showDesk'])
        self.assertEqual(appearance['format'], 'conversation')
        self.assertIsNone(appearance['backgroundImage'])

    def test_podcast_settings_durations_and_saved_artwork(self):
        settings = ShortTopic(topic='Simple morning habits', format='podcast').model_dump()
        self.assertEqual(settings['target_seconds'], 180)
        self.assertEqual(settings['left_name'], 'Emma')
        for seconds in (60, 90, 120, 180, 240, 300):
            response = self.client.post('/jobs', json=dict(settings, target_seconds=seconds, podcast_set='night', show_desk=False))
            self.assertEqual(response.status_code, 201)
            job = response.json()
            folder = main.store.folder(job['id'])
            main.media.prepare_appearance(folder)
            appearance = load(folder / 'appearance.json')
            self.assertEqual(appearance['format'], 'podcast')
            self.assertEqual(appearance['podcastSet'], 'night')
            self.assertFalse(appearance['showDesk'])
            self.assertTrue(appearance['showMicrophones'])
            self.assertEqual(Store(self.temp.name).get(job['id'])['settings']['target_seconds'], seconds)
        for changes in ({'target_seconds': 301}, {'target_seconds': 105}, {'podcast_set': 'missing'}):
            self.assertEqual(self.client.post('/jobs', json=dict(settings, **changes)).status_code, 422)
        self.assertEqual(self.client.post('/jobs', json=dict(self.settings, target_seconds=300)).status_code, 422)

    def test_child_cast_defaults_persistence_and_age_aware_prompts(self):
        settings = ShortTopic(topic='Two friends choose a book', left_character='girl', right_character='boy').model_dump()
        self.assertEqual((settings['left_name'], settings['right_name']), ('Léa', 'Hugo'))
        self.assertEqual(settings['emma_outfit'], 'casual')
        response = self.client.post('/jobs', json=settings)
        self.assertEqual(response.status_code, 201)
        job = response.json()
        folder = main.store.folder(job['id'])
        main.media.prepare_appearance(folder)
        appearance = load(folder / 'appearance.json')
        self.assertEqual((appearance['leftCharacter'], appearance['rightCharacter']), ('girl', 'boy'))
        self.assertEqual(Store(self.temp.name).get(job['id'])['settings'], dict(settings, arabic_captions=True))
        script = normalize_script(raw_script(), settings)
        self.assertEqual([s['id'] for s in script['speakers']], ['emma', 'lucas'])
        self.assertEqual([s['character'] for s in script['speakers']], ['girl', 'boy'])
        self.assertEqual([s['age_group'] for s in script['speakers']], ['child', 'child'])
        writing = writing_body(settings)['systemInstruction']['parts'][0]['text']
        self.assertIn('school-age girl', writing)
        self.assertIn('school-age boy', writing)
        self.assertNotIn('between two adults at a service desk', writing)
        voice = voice_body(script)['contents'][0]['parts'][0]['speechMetadata']['style']
        self.assertIn('gently youthful', voice.lower())
        self.assertNotIn('two distinct adult voices', voice)
        self.assertEqual([s['voice'] for s in script['speakers']], ['Zephyr', 'Puck'])
        for changes in ({'format': 'podcast', 'target_seconds': 180}, {'emma_outfit': 'police'}, {'left_character': 'missing'}):
            self.assertEqual(self.client.post('/jobs', json=dict(settings, **changes)).status_code, 422)

    def test_mixed_child_and_adult_cast_keeps_adult_delivery_and_old_defaults(self):
        for left, right, ages in [('girl', 'lucas', ['child', 'adult']), ('emma', 'boy', ['adult', 'child'])]:
            settings = ShortTopic(topic='A family chooses a book', left_character=left, right_character=right).model_dump()
            script = normalize_script(raw_script(), settings)
            self.assertEqual([s['age_group'] for s in script['speakers']], ages)
        old = dict(self.settings)
        old.pop('left_character');old.pop('right_character')
        script = normalize_script(raw_script(), old)
        self.assertEqual([s['character'] for s in script['speakers']], ['emma', 'lucas'])

    def test_all_characters_can_use_either_slot_with_matching_names_and_voices(self):
        expected = {'emma': ('Emma', 'Zephyr'), 'lucas': ('Lucas', 'Puck'),
                    'sophie': ('Sophie', 'Kore'), 'thomas': ('Thomas', 'Charon'),
                    'adrien': ('Adrien', 'Puck'), 'maxime': ('Maxime', 'Puck'),
                    'karim': ('Karim', 'Charon'), 'camille': ('Camille', 'Kore'),
                    'girl': ('Léa', 'Zephyr'), 'boy': ('Hugo', 'Puck')}
        options = self.client.get('/options').json()
        self.assertEqual(set(options['left_characters']), set(expected))
        self.assertEqual(set(options['right_characters']), set(expected))
        for left in expected:
            for right in expected:
                settings = ShortTopic(topic='A friendly everyday conversation', left_character=left, right_character=right).model_dump()
                self.assertEqual((settings['left_name'], settings['right_name']), (expected[left][0], expected[right][0]))
                script = normalize_script(raw_script(), settings)
                self.assertEqual([s['character'] for s in script['speakers']], [left, right])
                self.assertEqual([s['id'] for s in script['speakers']], ['emma', 'lucas'])
                self.assertEqual([s['voice'] for s in script['speakers']], [expected[left][1], expected[right][1]])
                voices = voice_body(script)['generationConfig']['speechConfig']['multiSpeakerVoiceConfig']['speakerVoiceConfigs']
                self.assertEqual([s['voiceConfig']['voice'] for s in voices], [expected[left][1], expected[right][1]])
                response = self.client.post('/jobs', json=settings)
                self.assertEqual(response.status_code, 201)
                job = Store(self.temp.name).get(response.json()['id'])
                folder = main.store.folder(job['id'])
                main.media.prepare_appearance(folder)
                appearance = load(folder / 'appearance.json')
                self.assertEqual((appearance['leftCharacter'], appearance['rightCharacter']), (left, right))

    def test_new_outfits_are_available_for_children_and_saved_with_the_script(self):
        options = self.client.get('/options').json()
        everyday = {'casual', 'tshirt', 'striped', 'polo', 'hoodie'}
        self.assertEqual(set(options['character_outfits']['girl']), everyday)
        self.assertEqual(set(options['character_outfits']['boy']), everyday)
        for character in ('emma', 'lucas', 'sophie', 'thomas', 'adrien', 'maxime', 'karim', 'camille'):
            self.assertTrue(everyday <= set(options['character_outfits'][character]))
        for kind in everyday:
            settings = ShortTopic(topic='Two friends plan their afternoon', left_character='girl', right_character='boy',
                                  emma_outfit=kind, lucas_outfit=kind).model_dump()
            response = self.client.post('/jobs', json=settings)
            self.assertEqual(response.status_code, 201)
            job = Store(self.temp.name).get(response.json()['id'])
            script = normalize_script(raw_script(arabic=True), job['settings'])
            self.assertEqual(script['outfits'], [kind, kind])
        for side, field in [('left', 'emma_outfit'), ('right', 'lucas_outfit')]:
            for kind in ('police', 'teacher'):
                settings = dict(self.settings, **{side+'_character': 'girl', field: kind})
                self.assertEqual(self.client.post('/jobs', json=settings).status_code, 422)

    def test_podcast_word_budgets_and_host_prompt_scale_with_duration(self):
        settings = dict(self.settings, format='podcast', target_seconds=300, left_name='Emma')
        raw = raw_script()
        raw['turns'] *= 2
        script = normalize_script(raw, settings)
        self.assertEqual(script['format'], 'podcast')
        count, turns, guide = script_targets(settings)
        self.assertGreater(count, 400)
        self.assertGreater(turns, 32)
        self.assertGreater(guide[0], 300)
        body = writing_body(settings)
        instructions = body['systemInstruction']['parts'][0]['text']
        self.assertIn('podcast hosts', instructions)
        self.assertIn('never exceed five minutes', instructions)
        self.assertNotIn('This is a real everyday role-play', instructions)
        self.assertNotIn('maxItems',body['generationConfig']['responseSchema']['properties']['turns'])
        self.assertIn(f'Write exactly {turns} turns',instructions)
        self.assertIn('co-host', voice_body(script)['contents'][0]['parts'][0]['speechMetadata']['style'])

    def test_podcast_requested_duration_does_not_reject_original_audio(self):
        settings = dict(self.settings, format='podcast', target_seconds=300)
        def response(seconds):
            return {'candidates': [{'content': {'parts': [{'inlineData': {
                'mimeType': 'audio/L16;rate=24000;codec=pcm',
                'data': base64.b64encode(b'\x01\x00' * (24000 * seconds)).decode()}}]}}]}
        path = Path(self.temp.name) / 'podcast.wav'
        self.assertEqual(save_audio(response(240), path, settings), 240)
        self.assertEqual(save_audio(response(301), path, settings),301)
        with wave.open(str(path)) as audio:
            self.assertEqual(audio.getnframes(),24000*301)

    @unittest.skipUnless(Image, 'Image-upload dependencies are in shorts-service')
    def test_custom_preview_cache_and_appearance_reach_both_build_stages(self):
        key = self.upload()
        settings = dict(self.settings, background_image=key, show_characters=False)
        def build(folder):
            self.assertFalse(load(folder / 'appearance.json')['showCharacters'])
            self.assertTrue((folder / 'background.jpg').is_file())
            (folder / 'review.html').write_text('<html>Custom background</html>')
        with patch.object(main.media, 'preflight', side_effect=build):
            custom = self.client.post('/preview', json=settings)
        self.assertEqual(custom.status_code, 200)
        with patch.object(main.media, 'preflight', side_effect=lambda folder: (folder / 'review.html').write_text('Scene')):
            visible = self.client.post('/preview', json=dict(settings, show_characters=True))
            builtin = self.client.post('/preview', json=self.settings)
        self.assertEqual(len({r.json()['url'] for r in (custom, visible, builtin)}), 3)
        job = main.store.create(settings)
        folder = main.store.folder(job['id'])
        import shutil
        shutil.copyfile(main.store.root / 'backgrounds' / (key+'.jpg'), folder / 'background.jpg')
        with patch.object(main.media, 'run') as run:
            main.media.preflight(folder)
            main.media.render(folder)
        builds = [args.args[0] for args in run.call_args_list if args.args[0][1] == str(main.media.BUILDER)]
        self.assertEqual(len(builds), 2)
        self.assertTrue(all('--appearance='+str(folder / 'appearance.json') in args for args in builds))

    @unittest.skipUnless(Image, 'Image-upload dependencies are in shorts-service')
    def test_large_image_is_rejected_before_decoding(self):
        data = BytesIO()
        Image.new('RGB', (11, 10)).save(data, 'PNG')
        with patch('shorts_backgrounds.MAX_PIXELS', 100):
            self.assertEqual(self.client.post('/backgrounds', content=data.getvalue()).status_code, 422)

    def test_content_chunks_alternation_and_budget(self):
        script = normalize_script(raw_script(), self.settings)
        self.assertEqual(script["word_count"], 192)
        self.assertEqual(script["turns"][0]["fr"], "Bonjour, je voudrais un rendez-vous pour demain matin.")
        for kind in ("speaker", "chunks", "length", "words", "short"):
            raw = raw_script()
            if kind == "speaker": raw["turns"][1]["speaker"] = "emma"
            if kind == "chunks": raw["turns"][0]["en_chunks"].pop()
            if kind == "length": raw["turns"][0]["fr_chunks"][0] = "a"*100
            if kind == "words": raw["turns"][0]["fr_chunks"] = ["bonjour"]
            if kind == "short": raw["turns"] = raw["turns"][:1]
            with self.assertRaises(ValueError): normalize_script(raw, self.settings)

    def test_paired_caption_objects_keep_the_persisted_script_contract(self):
        raw = raw_script()
        for turn in raw['turns']:
            turn['chunks'] = [dict(fr=fr,en=en) for fr,en in zip(turn.pop('fr_chunks'),turn.pop('en_chunks'))]
        script = normalize_script(raw,self.settings)
        self.assertEqual(script['word_count'],192)
        self.assertEqual(len(script['turns'][0]['fr_chunks']),2)
        schema = writing_body(self.settings)['generationConfig']['responseSchema']
        self.assertEqual(schema['properties']['turns']['items']['required'],['speaker','chunks'])

    def test_mismatched_caption_fragments_regroup_only_at_matching_sentences(self):
        raw = raw_script()
        raw['turns'][2] = dict(speaker='emma',fr_chunks=['Oui,','cela me convient.','À quelle heure ?'],
                               en_chunks=['Yes, that works for me.','At what time?'])
        expected_fr = ' '.join(raw['turns'][2]['fr_chunks'])
        expected_en = ' '.join(raw['turns'][2]['en_chunks'])
        script = normalize_script(raw,self.settings)
        self.assertEqual(script['turns'][2]['fr'],expected_fr)
        self.assertEqual(script['turns'][2]['en'],expected_en)
        self.assertEqual(len(script['turns'][2]['fr_chunks']),2)
        self.assertEqual(script['caption_repairs'][0]['turn'],3)
        raw['turns'][2]['en_chunks'].pop()
        with self.assertRaises(ValueError):normalize_script(raw,self.settings)

    def test_arabic_captions_require_triplets_and_preserve_french_recording(self):
        job = self.job()
        settings = job["settings"]
        self.assertTrue(settings["arabic_captions"])
        response = writing_body(settings)["generationConfig"]["responseSchema"]
        chunks = response["properties"]["turns"]["items"]["properties"]["chunks"]
        self.assertEqual(chunks["items"]["required"], ["fr", "en", "ar"])
        raw = raw_script(arabic=True)
        for turn in raw["turns"]:
            turn["chunks"] = [
                dict(fr=fr, en=en, ar=ar)
                for fr, en, ar in zip(turn.pop("fr_chunks"), turn.pop("en_chunks"), turn.pop("ar_chunks"))
            ]
        script = normalize_script(raw, settings)
        self.assertEqual(script["turns"][0]["ar"], "مرحبًا، أود حجز موعد صباح الغد.")
        self.assertEqual(normalize_script(script, settings), script)
        self.assertEqual(voice_body(script), voice_body(normalize_script(raw_script(), self.settings)))
        del raw["turns"][0]["chunks"][0]["ar"]
        with self.assertRaisesRegex(ValueError, "matched French, English and Arabic"):
            normalize_script(raw, settings)
        self.assertNotIn("ar", normalize_script(raw_script(), self.settings)["turns"][0])

    def test_continuous_recording_is_the_default_and_custom_is_explicit(self):
        self.assertEqual(self.settings['recording_mode'],'continuous')
        job = self.job()
        self.assertEqual(main.store.get(job['id'])['voice_mode'],'continuous')
        custom = self.client.post('/jobs',json=dict(self.settings,recording_mode='custom')).json()
        self.assertEqual(main.store.get(custom['id'])['voice_mode'],slow_voices.MODE)

    def test_prompts_keep_roles_visuals_and_audio_contract(self):
        settings = dict(self.settings, target_seconds=120, background="police", left_name="Police", emma_outfit="police")
        body = writing_body(settings)
        self.assertEqual(json.loads(body["contents"][0]["parts"][0]["text"]), settings)
        self.assertIn("120 seconds", body["systemInstruction"]["parts"][0]["text"])
        self.assertNotIn('minItems',body['generationConfig']['responseSchema']['properties']['turns'])
        self.assertNotIn('maxItems',body['generationConfig']['responseSchema']['properties']['turns'])
        chunks=body['generationConfig']['responseSchema']['properties']['turns']['items']['properties']['chunks']
        self.assertNotIn('minItems',chunks)
        self.assertNotIn('maxItems',chunks)
        self.assertEqual(chunks['items']['required'],['fr','en'])
        script = normalize_script(raw_script(), settings)
        voice = voice_body(script)
        parts = voice["contents"][0]["parts"]
        self.assertEqual([p['text'].replace(' <short pause>', '') for p in parts], [t['fr'] for t in script['turns']])
        self.assertTrue(all(p['text'].endswith('<short pause>') for p in parts[:-1]))
        self.assertEqual([p['speechMetadata']['speaker'] for p in parts], ['Emma', 'Lucas']*12)
        self.assertTrue(all('95–110' in p['speechMetadata']['style'] for p in parts))
        self.assertTrue(all('over any time target' in p['speechMetadata']['style'] for p in parts))
        self.assertNotIn('temperature', voice['generationConfig'])
        self.assertEqual([s["voiceConfig"]["voice"] for s in voice["generationConfig"]["speechConfig"]["multiSpeakerVoiceConfig"]["speakerVoiceConfigs"]], ["Zephyr", "Puck"])
        legacy = voice_body(script, 'gemini-2.5-flash-preview-tts')
        prompt = legacy['contents'][0]['parts'][0]['text']
        self.assertIn('Emma plays Police', prompt)
        self.assertEqual(prompt.count('Emma: '), 12)
        self.assertEqual(prompt.count('Lucas: '), 12)
        self.assertEqual(legacy['generationConfig']['temperature'], 1)

    def test_word_budget_does_not_trigger_a_paid_revision_or_block_valid_script(self):
        job = self.job()
        job.update(stage='script', writer='gemini-2.5-flash', tts=TTS_MODEL)
        main.store.write(job)
        raw = raw_script(arabic=True); raw['turns'] = raw['turns'][:20]
        request = self.client.post('/dispatch').json()
        response = self.client.post('/gemini/result', json=dict(id=job['id'], ticket=request['ticket'], status=200,
            result={'candidates': [{'content': {'parts': [{'text': json.dumps(raw)}]}}]})).json()
        self.assertEqual(response['stage'],'preflight')
        self.assertFalse(response['stopped'])
        self.assertNotIn('revision',response)
        self.assertEqual(main.store.get(job['id'])['requests'],{'script':1})

    def test_tickets_duplicates_and_model_selection(self):
        job = self.job()
        request = self.client.post("/dispatch").json()
        self.assertEqual(request["action"], "catalog")
        self.assertEqual(self.client.post("/dispatch").json()["status"], "busy")
        self.assertNotIn("pending", self.client.get('/jobs/'+job['id']).json())
        self.assertEqual(self.client.post("/gemini/result", json=dict(id=job["id"], ticket="wrong", status=200, result={})).status_code, 409)
        data = dict(id=job["id"], ticket=request["ticket"], status=200, result={"models": [
            {"name": "models/"+m, "supportedGenerationMethods": ["generateContent"]}
            for m in ("gemini-2.5-flash", "gemini-2.5-flash-preview-tts", "gemini-3.1-flash-tts-preview", TTS_MODEL)]})
        self.assertEqual(self.client.post("/gemini/result", json=data).json()["stage"], "script")
        self.assertEqual(main.store.get(job['id'])['tts'], TTS_MODEL)
        self.assertEqual(self.client.post("/gemini/result", json=data).status_code, 409)
        request = self.client.post("/dispatch").json()
        self.assertEqual(request["action"], "script")
        self.assertIn("gemini-2.5-flash:generateContent", request["url"])
        data.update(ticket=request["ticket"], result={"candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": json.dumps(raw_script(arabic=True))}]}}]})
        self.assertEqual(self.client.post("/gemini/result", json=data).json()["stage"], "preflight")
        self.assertEqual(main.store.get(job["id"])["word_count"], 192)

    def test_unavailable_preferred_voice_model_stops_before_paid_generation(self):
        job = self.job()
        request = self.client.post('/dispatch').json()
        models = [{'name': 'models/'+m, 'supportedGenerationMethods': ['generateContent']}
                  for m in ('gemini-2.5-flash', 'gemini-2.5-flash-preview-tts')]
        models.append({'name': 'models/'+TTS_MODEL, 'supportedGenerationMethods': ['countTokens']})
        result = self.client.post('/gemini/result', json=dict(id=job['id'], ticket=request['ticket'], status=200,
                                                             result={'models': models})).json()
        self.assertTrue(result['stopped'])
        state = main.store.get(job['id'])
        self.assertIn('3.8 Flash TTS is unavailable', state['error'])
        self.assertNotIn('tts', state)
        self.assertEqual(state['requests'], {'catalog': 1})
        self.assertEqual(self.client.post('/dispatch').json()['status'], 'idle')

    def test_voice_dispatch_uses_the_saved_model_schema(self):
        job = self.job()
        job.pop('voice_mode', None)  # Existing jobs retain the original one-take path.
        folder = main.store.folder(job['id'])
        script = normalize_script(raw_script(), self.settings)
        save(folder/'script.json', script)
        for model in ('gemini-2.5-flash-preview-tts', TTS_MODEL):
            job.update(stage='voice', tts=model)
            main.store.write(job)
            request = self.client.post('/dispatch').json()
            self.assertIn(model+':generateContent', request['url'])
            parts = request['body']['contents'][0]['parts']
            if model == TTS_MODEL:
                self.assertEqual([p['text'].replace(' <short pause>', '') for p in parts], [t['fr'] for t in script['turns']])
                self.assertTrue(all('speechMetadata' in p for p in parts))
            else:
                self.assertEqual(len(parts), 1)
                self.assertIn('Emma: ', parts[0]['text'])

    def test_old_word_budget_stop_recovers_a_saved_draft_without_rewriting(self):
        job = self.job(); folder = main.store.folder(job['id'])
        job["settings"].pop("arabic_captions")
        raw = raw_script(); raw['turns'] = raw['turns'][:4]
        save(folder/'script-draft.json',normalize_script(raw,self.settings))
        job.update(stage='script',error='Old word budget stop',revision_requested=True)
        main.store.write(job)
        response = self.client.post('/jobs/'+job['id']+'/retry').json()
        self.assertEqual(response['stage'],'preflight')
        self.assertEqual(load(folder/'script.json')['word_count'],32)
        self.assertNotIn('requests',main.store.get(job['id']))

    def test_duration_and_pace_are_nonblocking_measurements(self):
        script = normalize_script(raw_script(),self.settings)
        for seconds in (20,70,120,140,301):
            report = assess_voice(script,seconds)
            self.assertEqual(report['status'],'measured')
            self.assertFalse(report['blocking'])
        timeline = {'turns':[{'words':[{'start':i*5,'end':i*5+2}]} for i in range(24)]}
        report = assess_voice(script,120,timeline)
        self.assertEqual(report['withinTurnWordsPerMinute'],240)
        self.assertFalse(report['blocking'])
        self.assertFalse(report['audioSpeedChanged'])

    def test_old_pace_stop_reuses_original_wav_and_cached_timing(self):
        job = self.job(); folder = main.store.folder(job['id'])
        save(folder/'script.json',normalize_script(raw_script(),self.settings))
        with wave.open(str(folder/'dialogue.wav'),'wb') as audio:
            audio.setparams((1,2,24000,0,'NONE',''))
            audio.writeframes(b'original saved PCM' * 24000)
        original = (folder/'dialogue.wav').read_bytes()
        save(folder/'whisper.json',[])
        job.update(stage='voice',tts=TTS_MODEL,error='Old timing rejection',voice_feedback={'status':'needs_rerecording'})
        main.store.write(job)
        response = self.client.post('/jobs/'+job['id']+'/retry').json()
        self.assertEqual(response['stage'],'align')
        self.assertNotIn('voice_feedback',main.store.get(job['id']))
        self.assertEqual((folder/'dialogue.wav').read_bytes(),original)
        self.assertTrue((folder/'whisper.json').is_file())
        self.assertNotIn('requests',main.store.get(job['id']))

    def test_custom_profiles_require_preview_review_then_resume_saved_turns(self):
        job = self.job(); folder = main.store.folder(job['id'])
        save(folder/'script.json', normalize_script(raw_script(), self.settings))
        job.update(stage='voice', tts=TTS_MODEL, voice_mode=slow_voices.MODE); main.store.write(job)
        data = BytesIO()
        with wave.open(data, 'wb') as audio:
            audio.setparams((1, 2, 24000, 0, 'NONE', ''))
            audio.writeframes(b'\x01\x00' * 24000)
        encoded = base64.b64encode(data.getvalue()).decode()
        for number in range(2):
            request = self.client.post('/dispatch').json()
            self.assertTrue(request['url'].endswith('/v1beta/voices'))
            self.assertEqual(request['body']['voice']['type'], 'prompted')
            result = dict(id='voice_test-'+str(number), sample_audio=dict(mime_type='audio/wav', data=encoded))
            self.client.post('/gemini/result', json=dict(id=job['id'], ticket=request['ticket'], status=200, result=result))
        self.assertEqual(self.client.post('/dispatch').json()['status'], 'busy')
        state = main.store.get(job['id'])
        self.assertTrue(state['voice_review'])
        self.assertEqual(state['requests'], {'voice': 2})
        self.assertFalse((folder/'dialogue.wav').exists())
        self.assertTrue((folder/'voice-emma.wav').exists())
        self.client.post('/jobs/'+job['id']+'/retry')
        request = self.client.post('/dispatch').json()
        config = request['body']['generationConfig']['speechConfig']
        self.assertEqual(config['voiceConfig']['voice'], 'voice_test-0')
        self.assertNotIn('multiSpeakerVoiceConfig', config)
        response = {'candidates': [{'content': {'parts': [{'inlineData': {
            'mimeType': 'audio/wav', 'data': encoded}}]}}]}
        self.client.post('/gemini/result', json=dict(id=job['id'],ticket=request['ticket'],status=200,result=response))
        first = (folder/'voice-turns'/'turn-000.wav').read_bytes()
        request = self.client.post('/dispatch').json()
        self.client.post('/gemini/result',json=dict(id=job['id'],ticket=request['ticket'],status=429,result=None))
        self.client.post('/jobs/'+job['id']+'/retry')
        self.client.post('/dispatch')
        pending = main.store.get(job['id'])['pending']['voice_part']
        self.assertEqual(pending['index'],1)
        self.assertEqual((folder/'voice-turns'/'turn-000.wav').read_bytes(),first)
        self.assertEqual(main.store.get(job['id'])['voice_progress']['completed'],1)

    def test_timeout_is_stopped_not_automatically_paid_again(self):
        job = self.job()
        self.client.post("/dispatch")
        state = main.store.get(job["id"])
        state["pending"]["expires"] = time.time()-1
        main.store.write(state)
        main.tick()
        self.assertIn("timed out", main.store.get(job["id"])["error"])
        self.assertEqual(self.client.post("/dispatch").json()["status"], "idle")
        self.assertEqual(main.store.get(job["id"])["requests"], {"catalog": 1})

    def test_quota_error_hides_provider_message(self):
        job = self.job()
        req = self.client.post("/dispatch").json()
        self.client.post("/gemini/result", json=dict(id=job["id"], ticket=req["ticket"], status=429,
                                                    result={"error": {"message": "PRIVATE PROVIDER DETAIL"}}))
        self.assertNotIn("PRIVATE", json.dumps(self.client.get('/jobs/'+job['id']).json()))
        self.assertEqual(self.client.post("/dispatch").json()["status"], "idle")

    def test_remote_failure_distinguishes_request_rejection_from_quota_safely(self):
        report=main.remote_failure('script',400,'INVALID_ARGUMENT','schema_complexity')
        self.assertIn('schema is too complex',report['message'])
        self.assertNotIn('quota',report['message'])
        self.assertEqual(report['hint'],'schema_complexity')
        private='PRIVATE PROVIDER CONTENT'
        self.assertNotIn(private,json.dumps(main.remote_failure('script',400,private,private)))
        self.assertIn('quota',main.remote_failure('script',429)['message'])

    def test_retry_after_render_failure_reuses_recording_and_frozen_settings(self):
        job = self.job()
        folder = main.store.folder(job["id"])
        audio = b"original cached recording"
        (folder / "dialogue.wav").write_bytes(audio)
        job.update(stage="render")
        main.store.write(job)
        with patch.object(main.media, "render", side_effect=RuntimeError("PRIVATE PROCESS DETAIL")):
            main.local_step(main.store.get(job["id"]))
        self.assertEqual(main.store.get(job["id"])["stage"], "render")
        self.assertNotIn("PRIVATE", main.store.get(job["id"])["error"])
        resumed = self.client.post('/jobs/'+job['id']+'/retry').json()
        self.assertEqual(resumed["stage"], "render")
        self.assertEqual(self.client.post('/dispatch').json()["status"], "busy")
        with patch.object(main.media, "render") as render:
            main.local_step(main.store.get(job["id"]))
        render.assert_called_once_with(folder)
        self.assertEqual(main.store.get(job["id"])["stage"], "export")
        self.assertEqual((folder / "dialogue.wav").read_bytes(), audio)
        self.assertEqual(main.store.get(job["id"])["settings"], dict(self.settings, arabic_captions=True))
        self.assertNotIn("requests", main.store.get(job["id"]))

    def test_restart_reads_saved_jobs_and_preserves_pending_lease(self):
        job = self.job()
        req = self.client.post('/dispatch').json()
        restored = Store(self.temp.name).get(job["id"])
        self.assertEqual(restored["pending"]["ticket"], req["ticket"])
        self.assertEqual(len(Store(self.temp.name).jobs()), 1)

    def test_edit_only_before_audio(self):
        job = self.job()
        job.update(stage="preflight", error="bad caption")
        main.store.write(job)
        response = self.client.put('/jobs/'+job['id']+'/script', json={"script": raw_script(arabic=True)})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["stage"], "preflight")
        job.update(stage="voice")
        main.store.write(job)
        self.assertEqual(self.client.put('/jobs/'+job['id']+'/script', json={"script": raw_script()}).status_code, 409)

    def test_pcm_audio_is_written_without_tempo_change(self):
        import numpy as np
        pcm = (np.sin(np.arange(24000*30)*.1)*1000).astype('<i2').tobytes()
        result = {"candidates": [{"content": {"parts": [{"inlineData": {"mimeType": "audio/L16;codec=pcm;rate=24000", "data": base64.b64encode(pcm).decode()}}]}}]}
        path = Path(self.temp.name) / "dialogue.wav"
        self.assertEqual(save_audio(result, path), 30)
        with wave.open(str(path)) as recording:
            self.assertEqual(recording.getframerate(), 24000)
            self.assertEqual(recording.readframes(recording.getnframes()), pcm)
        result["candidates"][0]["content"]["parts"][0]["inlineData"]["mimeType"] = "audio/L16;rate=16000"
        with self.assertRaises(ValueError): save_audio(result, path)
        result["candidates"][0]["content"]["parts"][0]["inlineData"]["mimeType"] = "audio/L16;rate=24000;codec=pcm;channels=2"
        with self.assertRaises(ValueError): save_audio(result, path)

    def test_wav_audio_retains_the_original_container_and_validates_before_replacing(self):
        pcm = b'\x01\x00' * (24000*30)
        def encoded(rate=24000, channels=1):
            data = BytesIO()
            with wave.open(data, 'wb') as recording:
                recording.setparams((channels, 2, rate, 0, 'NONE', ''))
                recording.writeframes(pcm)
            return data.getvalue()
        def response(data):
            return {'candidates': [{'content': {'parts': [{'inlineData': {
                'mimeType': 'audio/wav', 'data': base64.b64encode(data).decode()}}]}}]}
        original = encoded()
        path = Path(self.temp.name)/'dialogue.wav'
        self.assertEqual(save_audio(response(original), path), 30)
        self.assertEqual(path.read_bytes(), original)
        for invalid in (encoded(16000), encoded(channels=2), original[:-2], b'RIFF-broken'):
            with self.assertRaises(ValueError):
                save_audio(response(invalid), path)
            self.assertEqual(path.read_bytes(), original)

    def test_french_asr_number_and_homophone_spelling(self):
        for heard, authored in (("10h.", "dix heures"), ("20", "vingt"), ("10h30", "dix heures trente"),
                                ("1h", "une heure"), ("se", "ce"), ("sait-elle", "c'est elle")):
            self.assertEqual(spoken_letters(heard), spoken_letters(authored))
        self.assertEqual(spoken_letters("Réceptionniste"), "receptionniste")
        self.assertNotEqual(spoken_letters("retour"), spoken_letters("bonjour"))

    def test_alignment_diagnostics_do_not_publish_raw_subprocess_details(self):
        private='PRIVATE PROCESS OUTPUT AND DIALOGUE'
        issue=main.media.alignment_issue(private+'\nValueError: Unverified word in turn 12 at 34.02s\n')
        self.assertEqual(issue['code'],'word_mismatch')
        self.assertEqual(issue['turn'],12)
        self.assertEqual(issue['seconds'],34.02)
        self.assertNotIn(private,json.dumps(issue))
        unknown=main.media.alignment_issue(private)
        self.assertNotIn(private,json.dumps(unknown))
        self.assertEqual(main.media.alignment_issue('HTTPError: HTTP Error 503: unavailable')['code'],'whisper_loading')
        self.assertEqual(main.media.alignment_issue('URLError: Connection refused')['code'],'whisper_unavailable')


if __name__ == "__main__":
    unittest.main()
