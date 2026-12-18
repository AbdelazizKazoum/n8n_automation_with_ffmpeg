"""Bind the two-host templates to node references in the local n8n database."""
import json
from pathlib import Path
import sqlite3
import sys
import uuid

ROOT=Path(__file__).resolve().parents[2]


def build(source):
    # Select only node references and the Sheets configuration. Do not export API keys.
    db=sqlite3.connect((ROOT/"n8n_data/database.sqlite").as_uri()+"?mode=ro",uri=True)
    rows=db.execute("""SELECT json_extract(n.value,'$.name'),json_extract(n.value,'$.credentials'),
        CASE WHEN json_extract(n.value,'$.name') = 'get topic' THEN n.value END
        FROM workflow_entity w, json_each(w.nodes) n
        WHERE w.id=? AND json_extract(n.value,'$.name') IN ('Generate vedio script','get topic')""",(source,))
    nodes={name:(json.loads(ref),json.loads(config) if config else None) for name,ref,config in rows}
    api=nodes["Generate vedio script"][0]["googlePalmApi"]
    worker=json.loads((ROOT/"workflows/topic-to-video.json").read_text())
    for node in worker["nodes"]:
        if node["parameters"].get("nodeCredentialType")=="googlePalmApi":
            node["credentials"]["googlePalmApi"]=api
    sheets=nodes["get topic"][1]
    sheets.update(position=[280,0],id=str(uuid.uuid4()))
    assert sheets["type"]=="n8n-nodes-base.googleSheets"
    manual=dict(name="Run one pending topic",id=str(uuid.uuid4()),parameters={},position=[0,0],
                type="n8n-nodes-base.manualTrigger",typeVersion=1)
    submit=dict(name="Queue Gemini • Emma and Lucas",id=str(uuid.uuid4()),position=[580,0],
                type="n8n-nodes-base.httpRequest",typeVersion=4.2,executeOnce=True,
                parameters=dict(method="POST",url="http://lesson-producer:8092/jobs",
                                sendBody=True,specifyBody="json",options={},
                                jsonBody="""={{ { topic: $json.topic, provider: 'gemini', level: $json.level || 'A1', minutes: Number($json.minutes || 1) } }}"""))
    connections={n["name"]:{"main":[[dict(node=m["name"],type="main",index=0)]]}
                 for n,m in ((manual,sheets),(sheets,submit))}
    entry=dict(id="FrenchGemSheets1",name="Speak French Easy • Sheets to Gemini • Emma and Lucas",
               active=False,nodes=[manual,sheets,submit],connections=connections,
               settings=dict(executionOrder="v1",saveManualExecutions=False))
    return [worker,entry]


if __name__=="__main__":
    print(json.dumps(build(sys.argv[1]),ensure_ascii=False))
