"""Record one isolated proof through n8n's existing Gemini credential reference.

No credential values are exported. The production worker and episode queue are
not modified. A successful recording is cached and reused by subsequent runs.
"""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import wave


ROOT = Path(__file__).resolve().parents[3]
DEFAULT_OUTPUT = ROOT / "assets/french-conversation/proofs/police-voiced-20261220-a"


def docker(*arguments, **kwargs):
    return subprocess.run(["docker", "compose", "exec", "-T", "n8n", *arguments],
                          cwd=ROOT, check=True, **kwargs)


def prepare(output):
    script = json.loads((Path(__file__).parent / "script.json").read_text())
    hosts = {speaker["id"]: speaker["host"] for speaker in script["speakers"]}
    for i, turn in enumerate(script["turns"]):
        if turn["id"] != i + 1 or turn["speaker"] not in hosts:
            raise ValueError("Invalid turn or speaker")
        if not turn["fr_chunks"] or len(turn["fr_chunks"]) != len(turn["en_chunks"]):
            raise ValueError("Each French chunk needs an English translation")
        turn["fr"] = " ".join(turn["fr_chunks"])
        turn["en"] = " ".join(turn["en_chunks"])
    prompt = (
        "Perform only the following short French dialogue, exactly once and in order. "
        "Emma is a calm, helpful woman at a police reception desk. Lucas is a man "
        "politely reporting his lost wallet. Use natural standard French pronunciation. "
        "Speak clearly at a calm beginner-friendly pace, around 110 to 125 words per "
        "minute, with brief natural pauses between speakers. Keep connected speech "
        "within each phrase. Do not read names, English, instructions or stage directions. "
        "No introductions, extra lines, music, laughter or sound effects. "
        "Keep the same two distinct adult voices throughout.\n\n" +
        "\n".join(hosts[t["speaker"]] + ": " + t["fr"] for t in script["turns"])
    )
    body = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"], "temperature": 1,
            "speechConfig": {"multiSpeakerVoiceConfig": {"speakerVoiceConfigs": [
                {"speaker": s["host"], "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": s["voice"]}}}
                for s in script["speakers"]
            ]}}
        }
    }
    request = {"model": "gemini-2.5-flash-preview-tts", "body": body}
    output.mkdir(parents=True, exist_ok=True)
    fingerprint = hashlib.sha256(json.dumps(request, sort_keys=True).encode()).hexdigest()
    saved = output / "request.json"
    if saved.exists() and json.loads(saved.read_text()) != request:
        raise ValueError("Use a new proof directory when changing a recording request")
    saved.write_text(json.dumps(request, ensure_ascii=False, indent=2) + "\n")
    (output / "script.json").write_text(json.dumps(script, ensure_ascii=False, indent=2) + "\n")
    return request, fingerprint


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--generate", action="store_true")
    args = parser.parse_args()
    output = args.output.resolve()
    request, fingerprint = prepare(output)
    audio = output / "dialogue.wav"
    if audio.exists():
        with wave.open(str(audio)) as source:
            print(json.dumps({"cached": True, "duration": source.getnframes()/source.getframerate()}))
        return
    if not args.generate:
        print(json.dumps({"prepared": True, "recordingRequested": False}))
        return
    marker = output / "recording-attempt.json"
    if marker.exists() and json.loads(marker.read_text()).get("requestSent") is not False:
        raise RuntimeError("A recording was already attempted; inspect the saved result before retrying")
    # Export the workflow definition only; credential material stays inside n8n.
    reference = "/tmp/reels-podcast-reference.json"
    docker("n8n", "export:workflow", "--id=FrenchTopicsAuto1", "--output="+reference,
           stdout=subprocess.DEVNULL)
    definitions = json.loads(docker("cat", reference, capture_output=True, text=True).stdout)
    docker("rm", "-f", reference, stdout=subprocess.DEVNULL)
    original = next(node for node in definitions[0]["nodes"]
                    if node.get("name") == "Gemini • Emma and Lucas voices")
    credential = original.get("credentials", {}).get("googlePalmApi")
    if not credential or credential["id"] == "BIND_GEMINI":
        raise RuntimeError("The existing podcast workflow has no bound Gemini credential")
    http = {
        "id": "reels-proof-voice", "name": "Record short French dialogue",
        "type": "n8n-nodes-base.httpRequest", "typeVersion": 4.2, "position": [280, 0],
        "parameters": {
            "method": "POST",
            "url": "https://generativelanguage.googleapis.com/v1beta/models/" + request["model"] + ":generateContent",
            "authentication": "predefinedCredentialType", "nodeCredentialType": "googlePalmApi",
            "sendBody": True, "specifyBody": "json", "jsonBody": json.dumps(request["body"], ensure_ascii=False),
            "options": {"timeout": 290000,
                        "response": {"response": {"fullResponse": True, "neverError": True, "responseFormat": "json"}},
                        "redirect": {"redirect": {"followRedirects": False}}}
        },
        "credentials": {"googlePalmApi": credential}
    }
    workflow_id = "rvl" + fingerprint[:13]
    workflow = {"id": workflow_id, "name": "French conversation — isolated voice proof", "active": False,
                "nodes": [{"id": "start", "name": "Manual proof", "type": "n8n-nodes-base.manualTrigger",
                           "typeVersion": 1, "position": [0, 0], "parameters": {}}, http],
                "connections": {"Manual proof": {"main": [[{"node": http["name"], "type": "main", "index": 0}]]}},
                "settings": {"executionOrder": "v1", "saveDataSuccessExecution": "none",
                             "saveDataErrorExecution": "none", "saveManualExecutions": False}}
    # This definition is private generated test data, never a repository template.
    workflow_path = output / "voice-workflow.local.json"
    workflow_path.write_text(json.dumps(workflow, ensure_ascii=False, indent=2) + "\n")
    container_workflow = "/data/" + str(workflow_path.relative_to(ROOT / "assets"))
    docker("n8n", "import:workflow", "--input="+container_workflow, stdout=subprocess.DEVNULL)
    marker.write_text(json.dumps({"requestSha256": fingerprint, "workflowId":workflow_id,"attempts": 1, "status": "started"}, indent=2) + "\n")
    execution = subprocess.run(
        ["docker", "compose", "exec", "-T", "-e", "N8N_RUNNERS_BROKER_PORT=5689", "n8n",
         "n8n", "execute", "--id="+workflow_id, "--rawOutput"],
        cwd=ROOT, capture_output=True, text=True, timeout=330)
    # Parse CLI output in memory; never print a complete workflow execution.
    decoder = json.JSONDecoder()
    result = None
    for offset, char in enumerate(execution.stdout):
        if char != "{":
            continue
        try:
            value, _ = decoder.raw_decode(execution.stdout[offset:])
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict) and ("data" in value or "resultData" in value):
            result = value
            break
    if result is None:
        if "Task Broker's port" in execution.stdout+execution.stderr and "already in use" in execution.stdout+execution.stderr:
            marker.write_text(json.dumps({"requestSha256":fingerprint,"attempts":0,"status":"startup-failed","requestSent":False},indent=2)+"\n")
        (output / "execution-diagnostic.txt").write_text(
            # CLI setup errors contain no request; keep only fixed-line startup diagnostics.
            "\n".join(line for line in (execution.stdout+execution.stderr).splitlines()
                      if any(term in line for term in ("port", "already in use", "workflow", "Workflow", "DEPRECATED")))[:2000])
        raise RuntimeError("n8n did not return execution data; inspect the isolated startup diagnostic")
    data = result.get("data", result)
    run = data.get("resultData", data).get("runData", {})
    response = run[http["name"]][-1]["data"]["main"][0][0]["json"]
    status = int(response.get("statusCode", 0))
    payload = response.get("body", {})
    if status != 200:
        marker.write_text(json.dumps({"requestSha256": fingerprint, "attempts": 1, "status": status,
                                      "providerStatus": payload.get("error", {}).get("status")}, indent=2)+"\n")
        raise RuntimeError(f"Voice request returned HTTP {status}; no automatic retry was made")
    (output / "voice-response.json").write_text(json.dumps(payload)+"\n")
    blocks = [part["inlineData"] for part in payload["candidates"][0]["content"]["parts"] if "inlineData" in part]
    if not blocks or any(not block["mimeType"].lower().startswith(("audio/l16", "audio/pcm")) for block in blocks):
        raise ValueError("Expected the configured model's PCM audio response")
    pcm = b"".join(base64.b64decode(block["data"], validate=True) for block in blocks)
    if len(pcm) % 2 or not 24000*2*5 < len(pcm) < 24000*2*90:
        raise ValueError("Unexpected short-proof recording length")
    with wave.open(str(audio), "wb") as dest:
        dest.setparams((1, 2, 24000, 0, "NONE", "")); dest.writeframes(pcm)
    marker.write_text(json.dumps({"requestSha256": fingerprint, "attempts": 1, "status": "recorded",
                                  "model": request["model"], "workflowId":workflow_id,"durationSeconds": len(pcm)/48000}, indent=2)+"\n")
    (output/"execution-diagnostic.txt").unlink(missing_ok=True)
    print(json.dumps({"recorded": True, "durationSeconds": len(pcm)/48000, "turns": 10}))


if __name__ == "__main__":
    main()
