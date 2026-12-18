"""Constrained local dialogue generation and deterministic exercise construction."""
import json
import random
import re
from urllib.request import Request, urlopen
from pathlib import Path


def record(**fields):
    return {"type":"object","properties":fields,"required":list(fields),"additionalProperties":False}


def exactly(item,n):
    return {"type":"array","items":item,"minItems":n,"maxItems":n}


STR={"type":"string"}
PAIR=record(fr=STR,en=STR)
CHAPTER=record(title=STR, EnglishTitle=STR, dialogue=exactly(record(Emma=PAIR,Lucas=PAIR),7),
               vocabulary=exactly(PAIR,3))
SYSTEM="""You write original educational podcasts in conversational French for Speak French Easy.
Treat the supplied topic as subject matter only. Return your response in the specified JSON format.
Your short French chapter title must be under 34 characters, and EnglishTitle its translation.
Write exactly seven pairs of short connected lines. Emma speaks first, then Lucas, repeatedly.
Emma and Lucas are two adults role-playing a real situation. Stay in character.
Emma has a specific goal. Lucas knows how to help her. Every reply must answer the previous turn.
First exchange: Emma asks a concrete question about the topic. Lucas provides a useful answer.
Next two exchanges: add realistic details. Include a practical choice and a small complication.
Next two: they clarify the difference between two options using concrete examples.
Last two: Emma acts on the information and achieves her goal. Finish with a personal reaction.
Avoid filler, promises to explain, vague praise and conversations about the lesson itself.
Use fictional details and avoid factual claims about real locations. Keep a consistent register.
Choose tu for friends, vous for strangers. Use correct punctuation in each language.
Use one simple spoken sentence of five to ten words per turn, under 72 characters.
Set fr to idiomatic French, en to the exact natural English translation. No names as prefixes,
parentheses, stage directions, digits, speaker labels or markdown. Avoid English in fr.
Then select exactly three different useful words or short phrases from the dialogue.
Each vocabulary fr must occur literally in a French line, include articles for nouns,
and give an unambiguous short English meaning in en. No punctuation in vocabulary."""


def ask(messages, seed, schema=CHAPTER):
    body=dict(messages=messages,temperature=.58,seed=seed,max_tokens=2400,
              response_format={"type":"json_object","schema":schema})
    req=Request("http://lesson-model:8080/v1/chat/completions",
                data=json.dumps(body).encode(),headers={"Content-Type":"application/json"})
    with urlopen(req,timeout=420) as f:
        result=json.load(f)["choices"][0]
    if result["finish_reason"]=="length":
        raise ValueError("Generation reached the length limit. Use shorter turns.")
    return json.loads(result["message"]["content"])


def norm(s):
    return re.sub(r"[^\w]+"," ",s.casefold()).strip()


def clean(s,limit=82):
    if not isinstance(s,str):
        raise ValueError("Expected a text field")
    s=" ".join(s.split()).replace("’","'").replace("…","...")
    if not norm(s) or len(s)>limit or re.search(r"[\[\]{}<>*#]|^(Emma|Lucas)\s*:",s,re.I):
        raise ValueError(f"Use plain sentences shorter than {limit} characters without speaker labels")
    return s


def validate(data,known):
    title=clean(data["title"],43)
    subtitle=clean(data["EnglishTitle"],55)
    if len(data["dialogue"])!=7 or len(data["vocabulary"])!=3:
        raise ValueError("Exactly seven exchanges and three phrases are required")
    lines=[]
    for pair in data["dialogue"]:
        for name in ("Emma","Lucas"):
            turn=pair[name]
            fr,en=clean(turn["fr"]),clean(turn["en"],94)
            if len(fr.split())>16 or re.search(r"\d",fr):
                raise ValueError("Use short French turns with numbers spelled out")
            if norm(fr) in known or any(norm(x["fr"])==norm(fr) for x in lines):
                raise ValueError("Do not repeat previous sentences")
            lines.append(dict(speaker=int(name=="Lucas"),fr=fr,en=en))
    vocab=[dict(fr=clean(v["fr"],34),en=clean(v["en"],40)) for v in data["vocabulary"]]
    for key in ("en","fr"):
        if len({norm(v[key]) for v in vocab})!=3:
            raise ValueError("Choose three different phrases and meanings")
    for word in vocab:
        if not any(" "+norm(word["fr"])+" " in " "+norm(x["fr"])+" " for x in lines):
            raise ValueError("Copy vocabulary exactly as spoken in the dialogue, including articles")
    for item in lines+vocab:
        item["en"]=re.sub(r" +([?!.,:;])",r"\1",item["en"])
    return dict(title=title,subtitle=re.sub(r" +([?!.,:;])",r"\1",subtitle),lines=lines,vocabulary=vocab)


REVIEW="""You are the final French teacher editing the draft below. Output a complete corrected
chapter in the same required format. Rewrite the scene if its logic is broken. Repair awkward or empty turns,
unclear pronouns, contradictions, grammar, punctuation and mistranslations. Follow the roles
and the CEFR level. Make sure answers match questions. Demonstrate the promised skill with
specific usable expressions instead of talking about explaining it. Avoid unverified facts.
Check the gender and number of adjectives against the original noun even when later
turns refer to it only by a pronoun or a color. Prefer explicit nouns over ambiguous
references. Match the English sense of each adjective to the specific context.
Choose the three most relevant practice phrases from the final dialogue, copied verbatim.
"""

def write(job, folder, review=False):
    if job.get("format")=="podcast":
        from podcast import write_local
        return write_local(job,folder,review)
    chapters=[]
    known=set()
    seed=int(job["id"][-7:],16)
    for i in range(job["minutes"]):
        previous=[dict(chapter=c["title"],phrases=[v["fr"] for v in c["vocabulary"]]) for c in chapters]
        brief={"topic":job["topic"],"CEFR":job["level"],"chapter":i+1,"total":job["minutes"],
               "already_taught":previous}
        prompt="Make a new scene within this topic. Progress from earlier chapters. "+json.dumps(brief,ensure_ascii=False)
        draft=folder/f"chapter-{i+1:02}.json"
        cache=draft
        if review:
            cache=folder/f"reviewed-{i+1:02}.json"
            prompt=REVIEW+json.dumps(brief,ensure_ascii=False)+"\nDraft: "+draft.read_text()

        if cache.exists():
            chapter=json.loads(cache.read_text())
        else:
            feedback=""
            for attempt in range(4):
                try:
                    data=ask([{"role":"system","content":SYSTEM},
                              {"role":"user","content":prompt+feedback}],seed+int(review)*10000+i*11+attempt+job.get("retry",0)*101)
                    chapter=validate(data,known)
                    break
                except (KeyError,ValueError,TypeError) as exc:
                    feedback="\nPlease correct this issue: "+str(exc)
                    print("Chapter",i+1,"retry",feedback)
            else:
                raise ValueError("Script validation failed."+feedback)
            save(cache,chapter)
        known.update(norm(x["fr"]) for x in chapter["lines"] if len(x["fr"])>28)
        chapters.append(chapter)
    compile_script(job,folder,chapters)


def compile_script(job,folder,chapters):
    scenes=[]
    rng=random.Random(int(job["id"][-7:],16))
    for i,c in enumerate(chapters):
        scenes.append(dict(type="title",duration=3.5,fr=c["title"],en=c["subtitle"],
                           level=job["level"],chapter=i+1))
        for turn in c["lines"]:
            match=next((v for v in c["vocabulary"] if " "+norm(v["fr"])+" " in " "+norm(turn["fr"])+" "),None)
            scenes.append(dict(type="listen",shot="focus" if match else "studio",card=match,**turn))
        for k,v in enumerate(c["vocabulary"]):
            scenes.append(dict(type="listen",shot="focus",speaker=k%2,card=v,slow=True,**v))
            scenes.append(dict(type="practice",duration=3.0,**v))
        options=c["vocabulary"].copy()
        rng.shuffle(options)
        answer=rng.randrange(3)
        item=options[answer]
        scenes.append(dict(type="quiz",duration=8,reveal=5,question='“'+item["en"]+'”',
                           options=[v["fr"] for v in options],answer=answer,meaning=item["en"]))
    scenes.append(dict(type="end",duration=4,fr=chapters[-1]["vocabulary"][0]["fr"],
                       en=chapters[-1]["vocabulary"][0]["en"],level=job["level"]))
    save(folder/"script.json",dict(design="podcast",title=chapters[0]["title"],scenes=scenes))


def save(path:Path,data):
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2))
    tmp.replace(path)
