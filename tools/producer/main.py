"""Durable local queue. One editor and one local model serve one stage at a time."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import threading
import time
import gemini
import script_repair
from alignment import Gemini
from urllib.request import Request, urlopen

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, PlainTextResponse, Response, RedirectResponse
from fastapi.staticfiles import StaticFiles
from appearance import Look, PRESETS, automatic
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel
from contracts import Topic
from scheduler import Planner
from planner_api import router as planner_router
from planner_reels import enqueue_reel, router as reels_router
import imageio_ffmpeg

from planning import save, write
from narration import Piper, narrate, recording_plan
from package import EXPORT_ROOT, episode_name, export_episode

ROOT=Path("/episodes")
VIDEO_ROOT=Path("/videos")
SCHEDULER_ENABLED=os.environ.get("PLANNER_SCHEDULER_ENABLED","1")=="1"
planner=None


@asynccontextmanager
async def lifespan(app):
    global planner
    planner=Planner(os.environ.get("PLANNER_DB","/planner/plans.sqlite3"),resolve_planned,enqueue,enqueue_reel)
    stop=threading.Event()
    def run():
        while not stop.is_set():
            try:
                planner.tick()
            except Exception as exc:
                planner.last_error=f"Scheduling paused for this tick ({type(exc).__name__}); retrying in 15 seconds"
            stop.wait(15)
    worker=threading.Thread(target=run,name="creation-scheduler",daemon=True)
    if SCHEDULER_ENABLED:
        worker.start()
    try:
        yield
    finally:
        stop.set()
        if worker.is_alive():
            import asyncio
            await asyncio.to_thread(worker.join)


app=FastAPI(docs_url=None,redoc_url=None,lifespan=lifespan)
app.add_middleware(TrustedHostMiddleware,allowed_hosts=["localhost","127.0.0.1","lesson-producer"])
app.include_router(planner_router(lambda:planner,SCHEDULER_ENABLED))
app.include_router(reels_router())
UI_ROOT=Path(os.environ.get("PLANNER_UI","/app/planner-ui"))
if UI_ROOT.is_dir():
    app.mount("/app",StaticFiles(directory=UI_ROOT,html=True),name="planner-ui")
lock=threading.Lock()
pool=ThreadPoolExecutor(max_workers=1)
running=None
stages=("script","review","voice","render","check","ready")


def read(folder):
    return json.loads((folder/"job.json").read_text())


def jobs():
    return sorted((read(p.parent) for p in ROOT.glob("ep-*/job.json")), key=lambda j:j["created"])


def path_for(episode):
    if not re.fullmatch("ep-[0-9a-f]{12}",episode) or not (ROOT/episode/"job.json").is_file():
        raise HTTPException(404,"Unknown episode")
    return ROOT/episode


@app.get("/")
def home():
    if UI_ROOT.is_dir():
        return RedirectResponse("/app/")
    return FileResponse("index.html")


@app.get("/legacy")
def legacy():
    return FileResponse("index.html")


@app.get("/looks")
def looks():
    return dict(presets=PRESETS,automatic=automatic(jobs()))


@app.post("/preview")
def preview(visuals:Look):
    req=Request("http://video-editor-service:8000/preview",data=visuals.model_dump_json().encode(),
                headers={"Content-Type":"application/json"})
    with urlopen(req,timeout=20) as f:
        return Response(f.read(),media_type="image/jpeg")


@app.post("/jobs",status_code=202)
def submit(data:Topic):
    topic=" ".join(data.topic.split())
    if len(topic)<3 or not any(c.isalpha() for c in topic):
        raise HTTPException(422,"Enter a lesson topic")
    return enqueue(data,"ep-"+secrets.token_hex(6))


def resolve_planned(data):
    with lock:
        return data.model_copy(update={"visuals":data.visuals or PRESETS[automatic(jobs())]})


def enqueue(data,episode):
    """Idempotent queue handoff. The planner commits this ID and look first."""
    if not re.fullmatch("ep-[0-9a-f]{12}",episode):
        raise ValueError("Invalid episode ID")
    folder=ROOT/episode
    job=dict(id=episode,pace=data.pace,format=data.format,provider=data.provider,topic=" ".join(data.topic.split()),level=data.level,minutes=data.minutes,
             created=datetime.now(timezone.utc).isoformat(),stage="script")
    # Persist the contract so a restart can still resume older queued chapter jobs.
    if data.format=="podcast" and data.provider=="gemini":
        job["script_mode"]="full"
    with lock:
        if (folder/"job.json").is_file():
            existing=read(folder)
            for key in ("topic","level","pace","format","provider","minutes"):
                if existing[key]!=getattr(data,key):
                    raise ValueError("Episode ID already belongs to another submission")
            if data.visuals and existing["visuals"]!=data.visuals.model_dump():
                raise ValueError("Episode ID already has a different look")
            return existing
        folder.mkdir(parents=True,exist_ok=True)
        selection=data.visuals or PRESETS[automatic(jobs())]
        job["visuals"]=selection.model_dump()
        job["look_name"]=next((name for name,v in PRESETS.items() if v==selection),"Custom")
        save(folder/"job.json",job)
        # SQLite must never acknowledge a handoff before its job file is durable.
        with (folder/"job.json").open("rb") as handle:
            os.fsync(handle.fileno())
        for directory in (folder,ROOT):
            descriptor=os.open(directory,os.O_RDONLY)
            try:
                os.fsync(descriptor)
            finally:
                os.close(descriptor)
    return job


@app.get("/media/{episode}")
def media(episode:str,download:bool=False):
    folder=path_for(episode)
    video=VIDEO_ROOT/(episode+".mp4")
    if read(folder)["stage"]!="ready" or not video.is_file():
        raise HTTPException(404,"Finished video is not available")
    return FileResponse(video,media_type="video/mp4",filename=video.name if download else None)


@app.get("/jobs")
def status():
    return [dict({k:v for k,v in j.items() if k!="pending"},
                 export_folder=j.get("export_folder") or (
                     episode_name(j) if (EXPORT_ROOT/episode_name(j)/"package.json").is_file() else None),
                 active=running==j["id"] or "pending" in j) for j in reversed(jobs())]


@app.get("/jobs/{episode}/recordings")
def recordings(episode:str):
    root=path_for(episode)
    if read(root)["stage"] in ("script","review"):
        raise HTTPException(409,"The script is still being written or reviewed")
    return recording_plan(json.loads((root/"script.json").read_text()))


@app.get("/files/{episode}/{name}")
def download(episode:str,name:str):
    root=path_for(episode)
    if name=="voices.txt":
        text="\n".join(f"{line['host']}: {line['french']}" for line in recordings(episode))
        return PlainTextResponse(text+"\n", headers={
            "Content-Disposition":f'attachment; filename="{episode}-voices.txt"'})
    if name not in ("script.json","full-script.json","fr.srt","en.srt") or not (root/name).is_file():
        raise HTTPException(404)
    return FileResponse(root/name,filename=f"{episode}-{name}")


@app.post("/jobs/{episode}/retry")
def retry(episode:str):
    folder=path_for(episode)
    with lock:
        j=read(folder)
        if "error" not in j or running==episode:
            raise HTTPException(409,"Only stopped episodes can be retried")
        if j["stage"]=="script" and j.get("script_mode")=="full":
            script_repair.resume(j,folder)
        if j["stage"]=="voice" and j.get("script_mode")!="full" and not (folder/"reviewed-01.json").exists():
            j["stage"]="review"
        del j["error"]
        j["retry"]=j.get("retry",0)+1
        save(folder/"job.json",j)
        return j


def encode(j):
    req=Request("http://video-editor-service:8000/render",data=json.dumps({"lesson":j["id"]}).encode(),
                headers={"Content-Type":"application/json"})
    with urlopen(req,timeout=7200) as f:
        result=json.load(f)
    if result["status"] not in ("exists","created"):
        raise RuntimeError("No MP4 returned")


def check(j,folder):
    scenes=json.loads((folder/"timeline.json").read_text())["scenes"]
    duration=sum(round(s["duration"]*30) for s in scenes)/30
    path=Path("/videos")/(j["id"]+".mp4")
    # Decode every stream; fail closed on missing audio, invalid frames or a truncated MP4.
    result=subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),"-nostdin","-loglevel","error",
        "-xerror","-i",str(path),"-map","0:v:0","-map","0:a:0","-progress","pipe:1",
        "-f","null","-"],capture_output=True,text=True,check=True,timeout=1800)
    stats=dict(line.split("=",1) for line in result.stdout.splitlines() if "=" in line)
    if abs(int(stats["out_time_us"])/1e6-duration)>.12 or int(stats["frame"])!=round(duration*30):
        raise RuntimeError("Output timing does not match the timeline.")
    j.update(duration=round(duration,2),size=path.stat().st_size)


def process(job):
    global running
    folder=ROOT/job["id"]
    stage=job["stage"]
    try:
        if stage in ("script","review"):
            write(job,folder,review=stage=="review")
            job["title"]=json.loads((folder/"script.json").read_text())["title"]
        elif stage=="voice":
            narrate(job,folder,Piper())
        elif stage=="align":
            narrate(job,folder,Gemini(job,folder))
        elif stage=="render":
            encode(job)
        elif stage=="check":
            check(job,folder)
            job["export_folder"]=export_episode(job,folder).name
        job["stage"]="render" if stage=="align" else stages[stages.index(stage)+1]
    except Exception as exc:
        import traceback
        traceback.print_exc()
        job["error"]=f"{type(exc).__name__} {exc}"[:300]
    finally:
        with lock:
            save(folder/"job.json",job)
            running=None


class GoogleResponse(BaseModel):
    episode:str
    ticket:str
    status:int
    result:dict|None=None


@app.post("/gemini/result")
def complete(data:GoogleResponse):
    folder=path_for(data.episode)
    with lock:
        job=read(folder)
        pending=job.pop("pending",None)
        if not pending or not secrets.compare_digest(pending["ticket"],data.ticket):
            raise HTTPException(409,"Expired or duplicate result")
        job.pop("step",None)
        try:
            if data.status!=200 or not data.result:
                message={401:"Check the n8n Gemini credential",403:"Check Gemini access",
                         429:"Gemini rate or quota limit",404:"Model unavailable",
                         400:"Check Gemini access and request format"}.get(data.status,"Gemini request failed")
                raise ValueError(f"{message} (HTTP {data.status}).")
            gemini.accept(job,folder,pending,data.result)
        except Exception as exc:
            # Never persist raw HTTP responses, Google errors or request URLs.
            detail=str(exc)[:180] if isinstance(exc,ValueError) else "Unexpected response format"
            job["error"]=f'Gemini {pending["action"]} / chapter {pending["chapter"]} · {detail}'
        save(folder/"job.json",job)
        return {"id":job["id"],"stage":job["stage"],"stopped":"error" in job}


@app.post("/dispatch")
def dispatch(cloud:bool=False):
    global running
    with lock:
        if running:
            return {"status":"busy","id":running}
        for j in jobs():
            if j["stage"]=="ready" or j.get("error"):
                continue
            if j.get("provider")=="gemini" and j["stage"] in ("script","review","voice"):
                if not cloud:
                    return {"status":"waiting for Gemini workflow"}
                path=ROOT/j["id"]/"job.json"
                if "pending" in j:
                    if j["pending"]["expires"]<time.time():
                        del j["pending"]
                        j.pop("step",None)
                        j["error"]="Google response timed out. Check quota usage before retrying."
                        save(path,j)
                    return {"status":"busy"}
                request=gemini.request_for(j,path.parent)
                j["step"]=("Checking models" if request["action"]=="catalog" else
                           f'Revising section {request["chapter"]} of 5' if j.get("script_mode")=="full" and j["stage"]=="script" and request["chapter"] else
                           "Writing the complete podcast" if j.get("script_mode")=="full" and j["stage"]=="script" else
                           "Planning the episode" if request["chapter"]==0 else
                           f'Part {request["chapter"]} of {j.get("recordings",j["minutes"])}')
                ticket=secrets.token_hex(16)
                j["pending"]=dict(ticket=ticket,expires=time.time()+360,
                                  action=request["action"],chapter=request["chapter"])
                for field in ("script_operation","repair_source_words"):
                    if field in request:
                        j["pending"][field]=request[field]
                save(path,j)
                return dict(status="gemini",ticket=ticket,id=j["id"],**request)
            running=j["id"]
            pool.submit(process,j)
            return {"status":"started","id":running,"stage":j["stage"]}
    return {"status":"idle"}
