"""Separate durable planning store and a transactional, replayable queue outbox.

No model calls or production dispatch happen here. n8n remains the stage worker.
"""
from contextlib import closing, contextmanager
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
import secrets
import sqlite3
from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from appearance import PRESETS
from contracts import Topic
from shorts_script import ReelStyle, ShortTopic

UTC = timezone.utc
GRACE_SECONDS = 60


def utcnow():
    return datetime.now(UTC)


def stamp(value):
    return value.astimezone(UTC).isoformat()


def zone(value):
    try:
        ZoneInfo(value)
    except (ZoneInfoNotFoundError, ValueError):
        raise ValueError("Choose an IANA timezone, such as Africa/Casablanca") from None
    return value


def local_instant(value, tz):
    """Reject clock gaps; choose the first occurrence when a clock time repeats."""
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}", value):
        raise ValueError("Use a local date and time in YYYY-MM-DDTHH:MM format")
    naive = datetime.fromisoformat(value)
    if naive.tzinfo is not None or naive.second or naive.microsecond:
        raise ValueError("Use local date and time to the minute, without an offset")
    aware = naive.replace(tzinfo=ZoneInfo(tz), fold=0)
    if aware.astimezone(UTC).astimezone(ZoneInfo(tz)).replace(tzinfo=None) != naive:
        raise ValueError("This local time does not exist because the clock changes")
    return aware.astimezone(UTC)


class Plan(Topic):
    model_config = ConfigDict(extra="forbid")
    provider: Literal["local", "gemini"] = "gemini"
    state: Literal["draft", "active", "cancelled"] = "draft"
    group: str = Field(default="", max_length=60)
    position: int = Field(default=0, ge=0, le=1000000)
    timezone: str = "Africa/Casablanca"
    creation_local: str | None = None
    publishing_local: str | None = None
    missed_policy: Literal["catch_up_once", "skip"] = "catch_up_once"
    style_mode: Literal["automatic", "preset", "custom"] = "automatic"
    preset: str | None = None
    reel: ReelStyle | None = None

    _zone = field_validator("timezone")(zone)

    @field_validator("topic")
    @classmethod
    def clean_topic(cls, value):
        value = " ".join(value.split())
        if len(value) < 3 or not any(c.isalpha() for c in value):
            raise ValueError("Enter a lesson topic")
        return value

    @model_validator(mode="after")
    def valid(self):
        for value in (self.creation_local, self.publishing_local):
            if value:
                local_instant(value, self.timezone)
        if self.creation_local and self.publishing_local:
            if local_instant(self.publishing_local, self.timezone) < local_instant(self.creation_local, self.timezone):
                raise ValueError("Intended publication must follow creation")
        if self.reel:
            ShortTopic(topic=self.topic, level=self.level, **self.reel.model_dump())
            if self.provider != "gemini":
                raise ValueError("Reels use the Gemini production queue")
            return self
        if self.style_mode == "preset" and self.preset not in PRESETS:
            raise ValueError("Choose an existing look preset")
        if self.style_mode == "custom" and self.visuals is None:
            raise ValueError("Custom styling needs a complete look")
        return self


class Schedule(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=80)
    group: str = Field(default="", max_length=60)
    timezone: str = "Africa/Casablanca"
    weekdays: list[int] = Field(min_length=1, max_length=7)
    at: str = Field(default="09:00", pattern=r"^([01][0-9]|2[0-3]):[0-5][0-9]$")
    enabled: bool = False
    missed_policy: Literal["catch_up_once", "skip"] = "catch_up_once"
    production: Literal["episode", "reel"] = "episode"

    _zone = field_validator("timezone")(zone)

    @field_validator("weekdays")
    @classmethod
    def days(cls, value):
        if any(day < 0 or day > 6 for day in value) or len(set(value)) != len(value):
            raise ValueError("Use distinct weekdays from 0 (Monday) to 6 (Sunday)")
        return sorted(value)


def next_occurrence(schedule, after):
    """Weekly wall-clock schedule, strictly after an aware instant."""
    day = after.astimezone(ZoneInfo(schedule["timezone"])).date()
    for offset in range(15):
        candidate = day + timedelta(days=offset)
        if candidate.weekday() not in schedule["weekdays"]:
            continue
        try:
            instant = local_instant(f"{candidate.isoformat()}T{schedule['at']}", schedule["timezone"])
        except ValueError:  # A nonexistent wall time is skipped for this occurrence.
            continue
        if instant > after:
            return stamp(instant)
    raise ValueError("No valid creation date in the next two weeks")


class Conflict(Exception):
    pass


class Planner:
    def __init__(self, path, resolve, enqueue, enqueue_reel=None):
        self.path = Path(path)
        self.resolve = resolve
        self.enqueue = enqueue
        self.enqueue_reel = enqueue_reel
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.last_tick = None
        self.last_error = None
        with closing(sqlite3.connect(self.path, timeout=30)) as db:
            db.execute("PRAGMA journal_mode=WAL")
        with self.connect() as db:
            db.execute("CREATE TABLE IF NOT EXISTS records (kind TEXT, id TEXT, body TEXT NOT NULL, PRIMARY KEY(kind,id))")
            db.execute("CREATE TABLE IF NOT EXISTS requests (id TEXT PRIMARY KEY, payload TEXT NOT NULL, result TEXT NOT NULL)")

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=30)
        db.execute("PRAGMA synchronous=FULL")
        try:
            db.execute("BEGIN IMMEDIATE")
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def _all(self, db, kind):
        return [json.loads(row[0]) for row in db.execute("SELECT body FROM records WHERE kind=? ORDER BY rowid", (kind,))]

    def _get(self, db, kind, id):
        row = db.execute("SELECT body FROM records WHERE kind=? AND id=?", (kind, id)).fetchone()
        if not row:
            raise KeyError(id)
        return json.loads(row[0])

    def _save(self, db, kind, record):
        db.execute("INSERT INTO records VALUES (?,?,?) ON CONFLICT(kind,id) DO UPDATE SET body=excluded.body",
                   (kind, record["id"], json.dumps(record)))

    def snapshot(self):
        with self.connect() as db:
            plans = self._all(db, "plan")
            for plan in plans:
                plan["creation_due"] = stamp(local_instant(plan["creation_local"], plan["timezone"])) if plan["creation_local"] else None
            schedules = self._all(db, "schedule")
            for schedule in schedules:
                schedule["next_local"] = datetime.fromisoformat(schedule["next_due"]).astimezone(
                    ZoneInfo(schedule["timezone"])).strftime("%Y-%m-%dT%H:%M")
            return dict(plans=plans, schedules=schedules,
                        last_tick=self.last_tick, error=self.last_error, grace_seconds=GRACE_SECONDS)

    def bulk(self, request_id, plans):
        request_id = str(UUID(request_id))
        inputs = [p.model_dump(mode="json", exclude={"reel"} if p.reel is None else None) for p in plans]
        payload = json.dumps(inputs, sort_keys=True)
        with self.connect() as db:
            prior = db.execute("SELECT payload,result FROM requests WHERE id=?", (request_id,)).fetchone()
            if prior:
                if prior[0] != payload:
                    raise Conflict("This request ID was already used with different topics")
                return json.loads(prior[1])
            result = []
            for plan in inputs:
                record = dict(plan, id=secrets.token_hex(12), revision=1, created=stamp(utcnow()))
                self._save(db, "plan", record)
                result.append(record)
            db.execute("INSERT INTO requests VALUES (?,?,?)", (request_id, payload, json.dumps(result)))
            return result

    def update(self, kind, id, value, revision, now=None):
        with self.connect() as db:
            old = self._get(db, kind, id)
            if old["revision"] != revision:
                raise Conflict("This item changed. Refresh before saving again")
            if kind == "plan" and old["state"] in ("submitting", "submitted"):
                raise Conflict("This plan has already been handed to production. Duplicate it to make a new episode")
            record = dict(value.model_dump(mode="json"), id=id, revision=revision + 1, created=old["created"])
            if kind == "schedule":
                # Name and pause/resume edits preserve the cursor. Timing edits reset it.
                same = all(record[k] == old[k] for k in ("at", "weekdays", "timezone"))
                record["next_due"] = old["next_due"] if same else next_occurrence(record, now or utcnow())
                record["last_run"] = old.get("last_run")
                record["last_outcome"] = old.get("last_outcome")
            self._save(db, kind, record)
            return record

    def add_schedule(self, request_id, value, now=None):
        # Stable client UUID also makes schedule creation idempotent.
        id = str(UUID(request_id))
        with self.connect() as db:
            try:
                old = self._get(db, "schedule", id)
            except KeyError:
                old = None
            if old:
                if any(old.get(k, "episode" if k == "production" else None) != v for k, v in value.model_dump().items()):
                    raise Conflict("Schedule ID already exists with different settings")
                return old
            record = dict(value.model_dump(), id=id, revision=1, created=stamp(now or utcnow()))
            record["next_due"] = next_occurrence(record, now or utcnow())
            self._save(db, "schedule", record)
            return record

    def _reserve(self, db, plan, due, schedule_id=None):
        data = Plan.model_validate({k: plan[k] for k in Plan.model_fields if k in plan})
        prefix = "reel-" if data.reel else "ep-"
        if data.reel:
            topic = ShortTopic(topic=data.topic, level=data.level, **data.reel.model_dump())
        else:
            topic = Topic.model_validate(data.model_dump())
            if data.style_mode == "preset":
                topic.visuals = PRESETS[data.preset]
            elif data.style_mode == "automatic":
                topic.visuals = None
            topic = self.resolve(topic)
        plan.update(state="submitting", episode_id=prefix + secrets.token_hex(6),
                    submission=topic.model_dump(mode="json"), due=due, schedule_id=schedule_id,
                    revision=plan["revision"] + 1)
        self._save(db, "plan", plan)

    def _deliver(self, plan):
        try:
            if plan["episode_id"].startswith("reel-"):
                self.enqueue_reel(ShortTopic.model_validate(plan["submission"]), plan["episode_id"])
            else:
                self.enqueue(Topic.model_validate(plan["submission"]), plan["episode_id"])
        except Exception as exc:
            # Persist a safe summary, never an HTTP response, credential or private payload.
            with self.connect() as db:
                current = self._get(db, "plan", plan["id"])
                current["handoff_error"] = f"Queue handoff failed ({type(exc).__name__}); retrying automatically"
                self._save(db, "plan", current)
            return
        with self.connect() as db:
            current = self._get(db, "plan", plan["id"])
            current.update(state="submitted", submitted_at=stamp(utcnow()), revision=current["revision"] + 1)
            current.pop("handoff_error", None)
            self._save(db, "plan", current)

    def tick(self, now=None):
        now = now or utcnow()
        if now.tzinfo is None:
            raise ValueError("Scheduler clock must be timezone-aware")
        # Recover the outbox first; no new ID or look is assigned during recovery.
        with self.connect() as db:
            pending = [p for p in self._all(db, "plan") if p["state"] == "submitting"]
        for plan in pending:
            self._deliver(plan)
        # Commit one reservation before delivering it, so automatic look rotation sees
        # the previous job and crashes cannot lose a selected topic or schedule cursor.
        for _ in range(25):
            reserved = None
            with self.connect() as db:
                plans = sorted(self._all(db, "plan"), key=lambda p: (p["position"], p["created"], p["id"]))
                individual = sorted((p for p in plans if p["state"] == "active" and p["creation_local"]
                                     and local_instant(p["creation_local"], p["timezone"]) <= now),
                                    key=lambda p: local_instant(p["creation_local"], p["timezone"]))
                if individual:
                    plan = individual[0]
                    due = local_instant(plan["creation_local"], plan["timezone"])
                    if plan["missed_policy"] == "skip" and (now - due).total_seconds() > GRACE_SECONDS:
                        plan.update(state="missed", revision=plan["revision"] + 1)
                        self._save(db, "plan", plan)
                    else:
                        self._reserve(db, plan, stamp(due))
                        reserved = plan
                else:
                    due_schedules = sorted((s for s in self._all(db, "schedule") if s["enabled"] and
                                            datetime.fromisoformat(s["next_due"]) <= now), key=lambda s: (s["next_due"], s["id"]))
                    if not due_schedules:
                        break
                    schedule = due_schedules[0]
                    late = (now - datetime.fromisoformat(schedule["next_due"])).total_seconds() > GRACE_SECONDS
                    eligible = [p for p in plans if p["state"] == "active" and not p["creation_local"]
                                and bool(p.get("reel")) == (schedule.get("production") == "reel")
                                and (not schedule["group"] or p["group"] == schedule["group"])]
                    outcome = "skipped" if late and schedule["missed_policy"] == "skip" else "empty"
                    if outcome != "skipped" and eligible:
                        reserved = eligible[0]
                        self._reserve(db, reserved, schedule["next_due"], schedule["id"])
                        outcome = reserved["episode_id"]
                    schedule.update(last_run=stamp(now), last_outcome=outcome,
                                    next_due=next_occurrence(schedule, now), revision=schedule["revision"] + 1)
                    self._save(db, "schedule", schedule)
            if reserved:
                self._deliver(reserved)
        self.last_tick = stamp(now)
        self.last_error = None
