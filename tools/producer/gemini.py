"""Gemini request bodies and validated responses. Only n8n holds credentials."""
import base64
from pathlib import Path
import io
import json
import math
import wave

import numpy as np
import podcast
import full_script
import script_repair
from pacing import direction
from scipy.signal import resample_poly
from narration import RATE, recording_plan
from planning import CHAPTER, SYSTEM, REVIEW, compile_script, norm, save, validate

VOICES={"Emma":"Zephyr","Lucas":"Puck"}
TEXT=("gemini-2.5-pro","gemini-3.8-flash","gemini-3.6-flash","gemini-3.5-flash","gemini-2.5-flash")
SPEECH=("gemini-2.5-flash-preview-tts","gemini-3.8-flash-tts","gemini-3.1-flash-tts-preview",
        "gemini-3.8-flash-lite-tts")


def select_models(job, result):
    names={m["name"].removeprefix("models/") for m in result.get("models",[])}
    for field,choices in (("writer",TEXT),("tts",SPEECH)):
        model=next((name for name in choices if name in names),None)
        if not model:
            raise ValueError(f"No supported Gemini {field} model listed for this credential")
        job[field]=model
    job["voices"]=VOICES


def chapter_path(folder,stage,num):
    prefix={"script":"chapter","review":"reviewed","voice":"speech"}[stage]
    return folder/f"{prefix}-{num:02}.{'wav' if stage=='voice' else 'json'}"


def read_chapters(folder,stage,count):
    return [json.loads(chapter_path(folder,stage,i).read_text()) for i in range(1,count+1)]


def lines(folder,num):
    script=json.loads((folder/"script.json").read_text())
    if script.get("format")=="podcast":
        return [line for line in recording_plan(script) if script["scenes"][line["scene"]]["part"]==num]
    groups=[]
    for scene in script["scenes"]:
        if scene["type"]=="title":
            groups.append([])
        groups[-1].append(scene)
    return recording_plan({"scenes":groups[num-1]})


def speech_body(model,turns,pace="natural",performance=""):
    delivery=direction(pace)
    if performance:
        delivery+=" "+performance
        # Consecutive subtitle lines form one spoken turn. Preserve the individual
        # scene boundaries for word alignment and the bilingual captions.
        grouped=[]
        for turn in turns:
            if grouped and grouped[-1]["host"]==turn["host"]:
                grouped[-1]["french"]+=" "+turn["french"]
            else:
                grouped.append(turn.copy())
        turns=grouped
    if model.startswith("gemini-3.8-"):
        content=[]
        for t in turns:
            style=delivery+" Speak as two close friends in a warm, polished studio podcast. Respond to the other voice."
            if t["slow"]:
                style+=" Isolate this phrase and say it slowly once for the learner."
            annotation=dict(type="speech_metadata",speaker=t["host"],style=style)
            content.append(dict(type="text",text=t["french"],annotations=[annotation]))
        speakers=[dict(speaker=name,voice=voice) for name,voice in VOICES.items()]
        return dict(model=model,store=False,input=[dict(type="user_input",content=content)],
                    response_format=dict(type="audio"),
                    generation_config=dict(speech_config=dict(speakers=speakers)))
    speakers=[dict(speaker=name,voiceConfig={"prebuiltVoiceConfig":{"voiceName":voice}})
              for name,voice in VOICES.items()]
    style=("Say the last three practice phrases slowly. " if all(t["slow"] for t in turns[-3:])
           else "Act like co-hosts who know each other well. Emma sounds curious and warm. "
                "Lucas sounds relaxed and gently amused. Respond to each other with subtle changes "
                "of tone. Give the joke a beat, the definition space, and the sign-off a genuine smile. ")
    text=("Perform this French podcast conversation as two friends recording together in the same room. "
          "Emma is a woman and Lucas is a man. "+delivery+" "+style+"Read every line exactly once, "
          "without the names, stage directions or additional words.\n\n"+
          "\n".join(t["host"]+": "+t["french"] for t in turns))
    return dict(contents=[dict(role="user",parts=[dict(text=text)])],
                generationConfig=dict(responseModalities=["AUDIO"],
                 speechConfig=dict(multiSpeakerVoiceConfig=dict(speakerVoiceConfigs=speakers))))


def request_for(job,folder):
    if not job.get("tts"):
        return dict(action="catalog",chapter=0,body={})
    stage=job["stage"]
    full=job.get("script_mode")=="full"
    if full and stage=="script":
        repair=script_repair.request(job,folder)
        if repair is not None:
            num,instructions,brief,schema,operation=repair
            request=text_request(job,num,instructions,brief,schema)
            request.update(script_operation=operation,repair_source_words=brief["working_section_words"])
            return request
        return text_request(job,0,*full_script.writing_request(job,folder))
    count=job.get("recordings",job["minutes"])
    num=next(i for i in range(1,count+1) if not chapter_path(folder,stage,i).exists())
    if stage=="voice":
        performance=""
        if full:
            performance=("Treat each paragraph as one thought, and respond warmly. "
                         "Keep the same two voices and microphone distance throughout. ")
            if num>1:
                performance+="Continue the conversation without introducing the hosts again. "
            if num<count:
                performance+="This is mid-episode. Leave the conversation open."
        elif job.get("format")=="podcast" and job["minutes"]>=5:
            performance=("Keep consistent voices and microphone distance throughout. Emma's humor is dry and "
                         "warm, Lucas improvises with quiet amusement. Let a longer memory flow like a single "
                         "thought. Breathe at changes of idea. React to surprising details before replying. "
                         "Use subtle shifts in pitch and energy without speaking over one another. ")
            if num>1:
                performance+="Pick up mid-conversation, with no introduction. "
            if num<job["minutes"]:
                performance+="Leave the final line open, with no sign-off."
            else:
                performance+="Let the resolution land, then thank the listeners warmly."
        body=speech_body(job["tts"],lines(folder,num),job.get("pace","natural"),performance)
        if full and "generationConfig" in body:
            body["generationConfig"]["temperature"]=1
        action="interactions" if "input" in body else "speech"
        return dict(action=action,model=job["tts"],chapter=num,body=body)
    if job.get("format")=="podcast":
        if job["minutes"]>=3 and stage=="script" and not (folder/"outline.json").exists():
            instructions,brief,schema=podcast.outline_request(job)
            num=0
        else:
            instructions,brief,schema=podcast.writing_request(
                job,folder,num,read_chapters(folder,stage,num-1),stage=="review")
        return text_request(job,num,instructions,brief,schema)
    previous=read_chapters(folder,stage,num-1)
    brief=dict(topic=job["topic"],level=job["level"],chapter=num,total=job["minutes"],
               previous=[dict(title=c["title"],words=[w["fr"] for w in c["vocabulary"]]) for c in previous])
    if stage=="review":
        brief["draft"]=json.loads(chapter_path(folder,"script",num).read_text())
    instructions=SYSTEM+"\nMake each chapter a new part of the same podcast. No repeated lessons."
    if stage=="review":
        instructions+="\n"+REVIEW
    return text_request(job,num,instructions,brief,CHAPTER)


def text_request(job,num,instructions,brief,schema):
    body=dict(systemInstruction=dict(parts=[dict(text=instructions)]),
              contents=[dict(role="user",parts=[dict(text=json.dumps(brief,ensure_ascii=False))])],
              generationConfig=dict(responseMimeType="application/json",responseJsonSchema=schema))
    return dict(action="write",model=job["writer"],chapter=num,body=body)


def audio_bytes(result,max_seconds=180):
    if "steps" in result:
        blocks=[p for s in result["steps"] if s.get("type")=="model_output"
                for p in s.get("content",[]) if p.get("type")=="audio"]
        if not blocks:
            raise ValueError("No Gemini audio returned")
        data=base64.b64decode(blocks[-1]["data"],validate=True)
    else:
        parts=result["candidates"][0]["content"]["parts"]
        blocks=[p["inlineData"] for p in parts if "inlineData" in p]
        if not blocks or not all(b.get("mimeType","").lower().startswith("audio/") for b in blocks):
            raise ValueError("Gemini did not return an audio track")
        data=b"".join(base64.b64decode(b["data"],validate=True) for b in blocks)
        if not data.startswith(b"RIFF") and not all(
                b["mimeType"].lower().startswith(("audio/l16","audio/pcm")) and
                ("rate=" not in b["mimeType"] or "rate=24000" in b["mimeType"]) for b in blocks):
            raise ValueError("Expected 24 kHz PCM or WAV")
    if data.startswith(b"RIFF"):
        with wave.open(io.BytesIO(data)) as w:
            if w.getsampwidth()!=2 or w.getnchannels()!=1:
                raise ValueError("Expected mono PCM16 WAV")
            rate=w.getframerate()
            data=w.readframes(w.getnframes())
            if rate!=RATE:
                factor=math.gcd(rate,RATE)
                samples=resample_poly(np.frombuffer(data,"<i2").astype(float),RATE//factor,rate//factor)
                data=np.clip(samples,-32768,32767).astype("<i2").tobytes()
    elif "steps" in result:
        raise ValueError("Gemini returned an unexpected audio format")
    if len(data)%2 or not RATE*2*4<len(data)<RATE*2*max_seconds or np.max(np.abs(np.frombuffer(data,"<i2")))<650:
        raise ValueError("Silent or invalid two-host recording")
    return data


def accept(job,folder,request,result):
    if request["action"]=="catalog":
        select_models(job,result)
        return
    stage=job["stage"]
    num=request["chapter"]
    target=chapter_path(folder,stage,num)
    if stage=="voice":
        pcm=audio_bytes(result,480 if job.get("script_mode")=="full" else 180)
        tmp=target.with_suffix(".part")
        with wave.open(str(tmp),"wb") as w:
            w.setparams((1,2,RATE,0,"NONE",""))
            w.writeframes(pcm)
        tmp.replace(target)
        if num==job.get("recordings",job["minutes"]):
            job["stage"]="align"
        return
    candidate=result["candidates"][0]
    if candidate.get("finishReason")=="MAX_TOKENS":
        raise ValueError("Gemini returned an incomplete script. No audio requested.")
    parts=candidate["content"]["parts"]
    data=json.loads("".join(p.get("text","") for p in parts if not p.get("thought")))
    if job.get("script_mode")=="full":
        if num:
            script_repair.accept(job,folder,num,data,request.get("script_operation","replace"),
                                 request.get("repair_source_words"))
            return
        save(folder/"full-script.json",data)
        full_script.compile_show(job,folder,data)
        return
    if job.get("format")=="podcast" and num==0:
        podcast.store_outline(job,folder,data)
        return
    chapters=read_chapters(folder,stage,num-1)
    known={norm(t["fr"]) for c in chapters for t in c["lines"] if len(t["fr"])>28}
    show=job.get("format")=="podcast"
    try:
        chapter=podcast.validate_part(data,chapters,num,job["minutes"]) if show else validate(data,known)
    except (KeyError,TypeError,ValueError):
        # Preserve just the generated text for local inspection or repair. Never
        # cache response metadata, URLs or tokens, or mark this part complete.
        save(folder/f"rejected-{stage}-{num:02}.json",data)
        raise
    chapters.append(chapter)
    if num==job["minutes"]:
        (podcast.compile_show if show else compile_script)(job,folder,chapters)
        job.update(title=chapters[0]["title"],stage="review" if stage=="script" else "voice")
    save(target,chapter)
