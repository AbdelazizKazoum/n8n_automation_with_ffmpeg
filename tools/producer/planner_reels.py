"""Studio Planner adapter for the loopback Reels service."""
import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from fastapi import APIRouter, HTTPException, Request as BrowserRequest
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

from shorts_posting import CopyEdit, Destination, PublishRequest

REELS = os.environ.get("PLANNER_REELS_SERVICE", "http://shorts-service:8093")


def call(path, method="GET", body=None):
    binary = isinstance(body, bytes)
    request = Request(REELS + path, method=method,
                      headers={"Content-Type": "application/octet-stream" if binary else "application/json"},
                      data=body if binary else json.dumps(body).encode() if body is not None else None)
    try:
        with urlopen(request, timeout=10) as response:
            return json.load(response)
    except HTTPError as exc:
        try:
            detail = json.load(exc).get("detail")
        except (ValueError, AttributeError):
            detail = None
        if exc.code in (400, 404, 409, 422) and isinstance(detail, str):
            raise HTTPException(exc.code, detail) from None
        raise HTTPException(502, "The Reels service could not complete this request") from None
    except (URLError, TimeoutError, ValueError):
        raise HTTPException(503, "The Reels service is unavailable. Start shorts-service and try again.") from None


def enqueue_reel(data, reel_id):
    return call("/jobs?plan_id=" + reel_id, "POST", data.model_dump())


class Empty(BaseModel):
    pass


def router():
    api = APIRouter(prefix="/planner/reels")

    def job_path(id_):
        if not re.fullmatch(r"reel-[0-9a-f]{12}", id_):
            raise HTTPException(404, "Unknown Reel")
        return "/jobs/" + id_

    @api.get("")
    def jobs():
        return call("/jobs")

    @api.get("/options")
    def options():
        return call("/options")

    @api.post("/preview")
    def preview(data: dict):
        return call("/preview", "POST", data)

    @api.post("/backgrounds")
    async def background(request: BrowserRequest):
        data = bytearray()
        async for part in request.stream():
            data.extend(part)
            if len(data) > 10 * 1024 * 1024:
                raise HTTPException(413, "Choose an image smaller than 10 MB")
        return await run_in_threadpool(call, "/backgrounds", "POST", bytes(data))

    @api.get("/{id_}/posting")
    def posting(id_: str):
        return call(job_path(id_) + "/posting")

    @api.put("/{id_}/posting")
    def edit(id_: str, data: CopyEdit):
        return call(job_path(id_) + "/posting", "PUT", data.model_dump())

    @api.post("/{id_}/posting/generate")
    def generate(id_: str, data: Empty):
        return call(job_path(id_) + "/posting/generate", "POST", {})

    @api.post("/{id_}/publications")
    def publish(id_: str, data: PublishRequest):
        return call(job_path(id_) + "/publications", "POST", data.model_dump())

    @api.post("/{id_}/publications/{platform}/cancel")
    def cancel(id_: str, platform: Destination, data: Empty):
        return call(job_path(id_) + "/publications/" + platform + "/cancel", "POST", {})

    @api.post("/{id_}/retry")
    def retry(id_: str, data: Empty):
        return call(job_path(id_) + "/retry", "POST", {})

    return api
