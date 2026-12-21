"""Offline planner, crash recovery and API integration. All state is temporary."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
from unittest.mock import patch
from uuid import uuid4
import unittest

from fastapi.testclient import TestClient
from pydantic import ValidationError
import main
from appearance import PRESETS
from scheduler import Conflict, Plan, Planner, Schedule, local_instant, next_occurrence

NOW = local_instant("2026-12-21T10:00", "Africa/Casablanca")  # Monday, local 10:00.


class Tests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.patch = patch.object(main, "ROOT", self.root / "episodes")
        self.patch.start()
        self.no_network = patch("socket.create_connection", side_effect=AssertionError("Network forbidden in offline tests"))
        self.no_network.start()
        self.store = self.restart()

    def tearDown(self):
        self.patch.stop()
        self.no_network.stop()
        self.temp.cleanup()

    def restart(self, enqueue=None):
        return Planner(self.root / "planner" / "plans.sqlite3", main.resolve_planned, enqueue or main.enqueue)

    def add(self, **kwargs):
        return self.store.bulk(str(uuid4()), [Plan(topic="Une visite au café", **kwargs)])[0]

    def individual(self, **kwargs):
        return self.add(state="active", creation_local="2026-12-21T10:00", **kwargs)

    def schedule(self, **kwargs):
        values = dict(name="Weekly", weekdays=[0, 2, 4], at="10:00", enabled=True)
        values.update(kwargs)
        return self.store.add_schedule(str(uuid4()), Schedule(**values), NOW - timedelta(days=1))

    def test_drafts_cancelled_and_not_yet_due_do_not_submit(self):
        self.add(creation_local="2026-12-21T10:00")
        self.add(state="cancelled", creation_local="2026-12-21T10:00")
        self.individual()
        self.store.tick(NOW - timedelta(seconds=1))
        self.assertEqual(main.jobs(), [])
        self.store.tick(NOW)
        self.assertEqual(len(main.jobs()), 1)
        self.assertEqual([p["state"] for p in self.store.snapshot()["plans"]], ["draft", "cancelled", "submitted"])

    def test_reel_handoff_and_matching_recurring_schedule(self):
        calls = []
        self.store = Planner(self.root / "planner" / "plans.sqlite3", main.resolve_planned, main.enqueue,
                             lambda data, id_: calls.append((data.model_dump(), id_)))
        ordinary = self.add(state="active", position=0)
        reel = self.add(state="active", position=1, level="A1", reel={"target_seconds": 105})
        self.schedule()
        self.store.tick(NOW)
        plans = {plan["id"]: plan for plan in self.store.snapshot()["plans"]}
        self.assertTrue(plans[ordinary["id"]]["episode_id"].startswith("ep-"))
        self.assertFalse(calls)
        self.schedule(production="reel")
        self.store.tick(NOW)
        self.store.tick(NOW)
        self.assertEqual(len(calls), 1)
        data, id_ = calls[0]
        self.assertTrue(id_.startswith("reel-"))
        self.assertEqual(data["target_seconds"], 105)
        plans = {plan["id"]: plan for plan in self.store.snapshot()["plans"]}
        self.assertEqual(plans[reel["id"]]["episode_id"], id_)

    def test_restart_repeated_ticks_and_frozen_styling(self):
        original = self.individual()
        self.store.tick(NOW)
        job = main.jobs()[0]
        self.assertEqual(job["script_mode"], "full")
        frozen = job["visuals"]
        self.store = self.restart()
        self.store.tick(NOW + timedelta(days=20))
        self.store.tick(NOW + timedelta(days=21))
        plan = self.store.snapshot()["plans"][0]
        self.assertEqual(plan["id"], original["id"])
        self.assertEqual(plan["episode_id"], job["id"])
        self.assertEqual(plan["submission"]["visuals"], frozen)
        self.assertEqual(len(main.jobs()), 1)
        # Existing producer retry keeps ID, script format and visuals.
        folder = main.ROOT / job["id"]
        job["error"] = "Synthetic fixture error"
        main.save(folder / "job.json", job)
        with patch.object(main, "running", None):
            retried = main.retry(job["id"])
        self.assertEqual(retried["visuals"], frozen)
        self.assertEqual(retried["id"], plan["episode_id"])

    def test_crash_after_job_written_before_acknowledgement(self):
        self.individual()
        class PowerLoss(BaseException):
            pass
        def crash(data, episode):
            main.enqueue(data, episode)
            raise PowerLoss()
        self.store.enqueue = crash
        with self.assertRaises(PowerLoss):
            self.store.tick(NOW)
        reserved = self.store.snapshot()["plans"][0]
        self.assertEqual(reserved["state"], "submitting")
        before = (main.ROOT / reserved["episode_id"] / "job.json").read_bytes()
        self.store = self.restart()
        self.store.tick(NOW)
        self.assertEqual(len(main.jobs()), 1)
        self.assertEqual(before, (main.ROOT / reserved["episode_id"] / "job.json").read_bytes())
        self.assertEqual(self.store.snapshot()["plans"][0]["state"], "submitted")

    def test_failed_handoff_retries_saved_id_and_look(self):
        self.individual(style_mode="preset", preset="Coffee break")
        self.store.enqueue = lambda *_: (_ for _ in ()).throw(OSError("Do not persist a private response"))
        self.store.tick(NOW)
        pending = self.store.snapshot()["plans"][0]
        self.assertIn("OSError", pending["handoff_error"])
        self.assertNotIn("private response", pending["handoff_error"])
        self.assertEqual(pending["submission"]["visuals"], PRESETS["Coffee break"].model_dump())
        # The queue may change while the planner is down.
        main.submit(main.Topic(topic="Autre sujet"))
        self.store = self.restart()
        self.store.tick(NOW + timedelta(hours=1))
        done = self.store.snapshot()["plans"][0]
        self.assertEqual(done["episode_id"], pending["episode_id"])
        self.assertEqual(main.read(main.ROOT / done["episode_id"])["visuals"], pending["submission"]["visuals"])

    def test_bulk_request_idempotency_and_collision(self):
        request = str(uuid4())
        topics = [Plan(topic="Au marché"), Plan(topic="À la gare")]
        first = self.store.bulk(request, topics)
        self.store = self.restart()
        self.assertEqual(self.store.bulk(request, topics), first)
        with self.assertRaises(Conflict):
            self.store.bulk(request, [Plan(topic="Un autre sujet")])
        self.assertEqual(len(self.store.snapshot()["plans"]), 2)

    def test_concurrent_requests_and_scheduler_ticks(self):
        request = str(uuid4())
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda _: self.store.bulk(request, [Plan(topic="La conversation", state="active", creation_local="2026-12-21T10:00")]), range(8)))
            self.assertTrue(all(r == results[0] for r in results))
            list(pool.map(lambda _: self.restart().tick(NOW), range(8)))
        self.assertEqual(len(main.jobs()), 1)
        self.assertEqual(len(self.store.snapshot()["plans"]), 1)

    def test_weekly_selection_group_order_and_date_exclusion(self):
        self.add(state="active", group="other", position=0)
        later = self.add(state="active", group="daily", position=20)
        first = self.add(state="active", group="daily", position=10, publishing_local="2026-12-28T18:00")
        self.add(state="active", group="daily", position=0, creation_local="2027-01-01T09:00")
        self.schedule(group="daily")
        self.store.tick(NOW)
        selected = next(p for p in self.store.snapshot()["plans"] if p["state"] == "submitted")
        self.assertEqual(selected["id"], first["id"])
        self.assertEqual(selected["publishing_local"], "2026-12-28T18:00")
        self.assertEqual(len(main.jobs()), 1)
        self.store.tick(NOW)
        self.assertEqual(len(main.jobs()), 1)
        self.store.tick(NOW + timedelta(days=2))
        self.assertEqual(next(p for p in self.store.snapshot()["plans"] if p["id"] == later["id"])["state"], "submitted")
        self.assertEqual(len(main.jobs()), 2)
        self.assertNotEqual(main.jobs()[0]["visuals"], main.jobs()[1]["visuals"])

    def test_empty_schedule_consumes_occurrence(self):
        self.schedule()
        self.store.tick(NOW)
        schedule = self.store.snapshot()["schedules"][0]
        self.assertEqual(schedule["last_outcome"], "empty")
        self.add(state="active")
        self.store.tick(NOW)
        self.assertEqual(main.jobs(), [])
        self.store.tick(NOW + timedelta(days=2))
        self.assertEqual(len(main.jobs()), 1)

    def test_missed_recurring_coalesces_once_or_skips(self):
        for _ in range(5):
            self.add(state="active")
        self.schedule()
        late = NOW + timedelta(days=14, hours=2)
        self.store = self.restart()
        self.store.tick(late)
        self.store.tick(late)
        self.assertEqual(len(main.jobs()), 1)
        schedule = self.store.snapshot()["schedules"][0]
        self.assertGreater(datetime.fromisoformat(schedule["next_due"]), late)
        # A second, overdue schedule skips without draining the queue.
        self.schedule(missed_policy="skip")
        self.store.tick(late)
        self.assertEqual(len(main.jobs()), 1)
        self.assertEqual(self.store.snapshot()["schedules"][1]["last_outcome"], "skipped")

    def test_individual_missed_policy_and_grace(self):
        self.individual(missed_policy="skip")
        self.store.tick(NOW + timedelta(seconds=45))
        self.assertEqual(len(main.jobs()), 1)
        self.individual(missed_policy="skip")
        self.individual()
        self.store.tick(NOW + timedelta(days=1))
        self.assertEqual(len(main.jobs()), 2)
        self.assertEqual(self.store.snapshot()["plans"][1]["state"], "missed")

    def test_schedule_crash_preserves_cursor_and_reservation(self):
        self.add(state="active")
        self.add(state="active")
        self.schedule()
        class Shutdown(BaseException):
            pass
        self.store.enqueue = lambda *_: (_ for _ in ()).throw(Shutdown())
        with self.assertRaises(Shutdown):
            self.store.tick(NOW)
        self.store = self.restart()
        self.store.tick(NOW)
        self.assertEqual(len(main.jobs()), 1)
        self.assertEqual([p["state"] for p in self.store.snapshot()["plans"]], ["submitted", "active"])

    def test_pause_resume_and_optimistic_updates(self):
        schedule = self.schedule(enabled=False)
        self.add(state="active")
        self.store.tick(NOW)
        self.assertEqual(main.jobs(), [])
        model = Schedule(name="Weekly", weekdays=[0, 2, 4], at="10:00", enabled=True)
        changed = self.store.update("schedule", schedule["id"], model, 1, NOW)
        self.assertEqual(changed["next_due"], schedule["next_due"])
        with self.assertRaises(Conflict):
            self.store.update("schedule", schedule["id"], model, 1)
        self.store.tick(NOW)
        self.assertEqual(len(main.jobs()), 1)
        submitted = self.store.snapshot()["plans"][0]
        with self.assertRaises(Conflict):
            self.store.update("plan", submitted["id"], Plan(topic="New topic"), submitted["revision"])

    def test_timezone_ramadan_clock_gaps_and_folds(self):
        # Casablanca follows its own Ramadan offset rules, not a fixed +01:00.
        self.assertEqual(local_instant("2025-12-21T10:00", "Africa/Casablanca").hour, 9)
        self.assertEqual(local_instant("2026-03-01T10:00", "Africa/Casablanca").hour, 10)
        with self.assertRaises(ValueError):
            local_instant("2026-03-29T02:30", "Europe/Paris")
        first = local_instant("2026-10-25T02:30", "Europe/Paris")
        self.assertEqual(first.hour, 0)
        s = Schedule(name="Sunday", weekdays=[6], at="02:30", timezone="Europe/Paris").model_dump()
        self.assertEqual(next_occurrence(s, datetime(2026, 3, 28, tzinfo=timezone.utc)), "2026-04-05T00:30:00+00:00")
        self.assertEqual(next_occurrence(s, first), "2026-11-01T01:30:00+00:00")
        self.assertEqual(local_instant("2026-12-21T09:00", "America/New_York").hour, 14)
        with self.assertRaises(ValueError):
            self.store.tick(datetime(2026, 1, 1))

    def test_validation(self):
        for values in (dict(topic="   "), dict(topic="123"), dict(timezone="Bad/Zone"),
                       dict(creation_local="2026-03-29T02:30", timezone="Europe/Paris"),
                       dict(creation_local="2026-12-21T10:00Z"), dict(style_mode="custom"),
                       dict(creation_local="2026-12-21"),
                       dict(style_mode="preset", preset="missing"), dict(minutes=30),
                       dict(creation_local="2026-12-21T10:00", publishing_local="2026-12-20T10:00")):
            with self.subTest(values=values), self.assertRaises(ValidationError):
                Plan.model_validate({"topic": "Au restaurant", **values})
        for values in (dict(weekdays=[]), dict(weekdays=[7]), dict(weekdays=[1, 1]), dict(at="25:00")):
            with self.assertRaises(ValidationError):
                Schedule.model_validate({"name": "Test", "weekdays": [0], **values})

    def test_api_and_existing_n8n_dispatch_contract(self):
        with patch.dict("os.environ", {"PLANNER_DB": str(self.root / "api.sqlite3")}), patch.object(main, "SCHEDULER_ENABLED", False):
            with TestClient(main.app, base_url="http://localhost") as client:
                request = {"request_id": str(uuid4()), "plans": [{"topic": "Au café", "state": "active", "creation_local": "2026-12-21T10:00"}]}
                first = client.post("/planner/plans", json=request)
                self.assertEqual(first.status_code, 201)
                self.assertEqual(client.post("/planner/plans", json=request).json(), first.json())
                self.assertEqual(client.post("/planner/plans", json={**request, "plans": []}).status_code, 422)
                self.assertEqual(client.get("/jobs").json(), [])
                main.planner.tick(NOW)
                plan = client.get("/planner").json()["plans"][0]
                self.assertEqual(plan["state"], "submitted")
                self.assertEqual(client.get("/jobs").json()[0]["id"], plan["episode_id"])
                # Mock the cloud handoff; no model request or remote HTTP call.
                with patch.object(main, "running", None), patch.object(main.gemini, "request_for", return_value={"action": "catalog", "chapter": 0, "model": "fixture", "body": {}}):
                    response = client.post("/dispatch?cloud=true")
                    self.assertEqual(response.json()["status"], "gemini")
                    self.assertEqual(response.json()["id"], plan["episode_id"])
                self.assertNotIn("pending", client.get("/jobs").json()[0])
                self.assertEqual(client.get(f"/media/{plan['episode_id']}").status_code, 404)
                self.assertEqual(client.get(f"/files/{plan['episode_id']}/job.json").status_code, 404)
                self.assertEqual(client.put("/planner/plans/missing", json={"revision": 1, "value": {"topic": "Nouveau"}}).status_code, 404)
                self.assertEqual(client.get("/planner", headers={"host": "evil.example"}).status_code, 400)

    def test_lifecycle_scheduler_runs_without_browser(self):
        ran = threading.Event()
        with patch.dict("os.environ", {"PLANNER_DB": str(self.root / "lifecycle.sqlite3")}), patch.object(main, "SCHEDULER_ENABLED", True), patch.object(Planner, "tick", side_effect=lambda: ran.set()):
            with TestClient(main.app, base_url="http://localhost"):
                self.assertTrue(ran.wait(timeout=2))
            self.assertFalse(any(t.name == "creation-scheduler" for t in threading.enumerate()))

    def test_schedule_api_idempotency_revision_conflicts_and_local_dispatch(self):
        with patch.dict("os.environ", {"PLANNER_DB": str(self.root / "api.sqlite3")}), patch.object(main, "SCHEDULER_ENABLED", False):
            with TestClient(main.app, base_url="http://localhost") as client:
                value = {"name": "Fixture routine", "weekdays": [1, 3], "enabled": False}
                body = {"request_id": str(uuid4()), "value": value}
                first = client.post("/planner/schedules", json=body).json()
                self.assertEqual(client.post("/planner/schedules", json=body).json(), first)
                value["name"] = "Edited routine"
                change = {"revision": 1, "value": value}
                url = f"/planner/schedules/{first['id']}"
                self.assertEqual(client.put(url, json=change).status_code, 200)
                self.assertEqual(client.put(url, json=change).status_code, 409)
                self.assertEqual(len(client.get("/planner").json()["schedules"]), 1)
                main.planner.bulk(str(uuid4()), [Plan(topic="Au parc", provider="local", state="active", creation_local="2026-12-21T10:00")])
                main.planner.tick(NOW)
                with patch.object(main, "running", None), patch.object(main.pool, "submit") as worker:
                    result = client.post("/dispatch?cloud=true").json()
                    self.assertEqual(result["status"], "started")
                    worker.assert_called_once()

    def test_finished_media_playback_range_download_and_path_validation(self):
        self.individual()
        self.store.tick(NOW)
        job = main.jobs()[0]
        folder = main.ROOT / job["id"]
        job["stage"] = "ready"
        main.save(folder / "job.json", job)
        (self.root / (job["id"] + ".mp4")).write_bytes(b"synthetic-media-fixture")
        # No running ASGI lifecycle is needed for this read-only endpoint.
        with patch.object(main, "VIDEO_ROOT", self.root):
            client = TestClient(main.app, base_url="http://localhost")
            url = f"/media/{job['id']}"
            self.assertEqual(client.get(url).content, b"synthetic-media-fixture")
            partial = client.get(url, headers={"Range": "bytes=0-8"})
            self.assertEqual(partial.status_code, 206)
            self.assertEqual(partial.content, b"synthetic")
            self.assertIn("attachment", client.get(url + "?download=true").headers["content-disposition"])
            self.assertEqual(client.get("/media/not-an-episode").status_code, 404)


unittest.main()
