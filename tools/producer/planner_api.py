"""HTTP adapter and lifecycle for the local planning scheduler."""
from uuid import UUID
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from scheduler import Conflict, Plan, Schedule


class Bulk(BaseModel):
    request_id: UUID
    plans: list[Plan] = Field(min_length=1, max_length=100)


class PlanEdit(BaseModel):
    revision: int = Field(ge=1)
    value: Plan


class ScheduleCreate(BaseModel):
    request_id: UUID
    value: Schedule


class ScheduleEdit(BaseModel):
    revision: int = Field(ge=1)
    value: Schedule


def router(get_planner, enabled):
    api = APIRouter(prefix="/planner")

    def invoke(method, *args):
        try:
            return getattr(get_planner(), method)(*args)
        except KeyError:
            raise HTTPException(404, "Unknown planning item") from None
        except Conflict as exc:
            raise HTTPException(409, str(exc)) from None
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from None

    @api.get("")
    def dashboard():
        return dict(invoke("snapshot"), scheduler_enabled=enabled)

    @api.post("/plans", status_code=201)
    def bulk(data: Bulk):
        return invoke("bulk", str(data.request_id), data.plans)

    @api.put("/plans/{id}")
    def edit_plan(id: str, data: PlanEdit):
        return invoke("update", "plan", id, data.value, data.revision)

    @api.post("/schedules", status_code=201)
    def create_schedule(data: ScheduleCreate):
        return invoke("add_schedule", str(data.request_id), data.value)

    @api.put("/schedules/{id}")
    def edit_schedule(id: str, data: ScheduleEdit):
        return invoke("update", "schedule", id, data.value, data.revision)

    return api
