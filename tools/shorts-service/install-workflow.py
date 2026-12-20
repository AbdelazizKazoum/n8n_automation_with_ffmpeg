"""Import the separate Reels worker with the existing podcast credential reference.

Exports workflow definitions only, never credential values. Does not activate or
restart n8n. Publish/start after checking that production is idle (see VIDEO.md).
"""
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def docker(*args):
    return subprocess.run(["docker", "compose", "exec", "-T", "n8n", *args], cwd=ROOT,
                          check=True, text=True, capture_output=True).stdout


def main():
    reference = "/tmp/reels-install-podcast-reference.json"
    try:
        docker("n8n", "export:workflow", "--id=FrenchTopicsAuto1", "--output="+reference)
        definitions = json.loads(docker("cat", reference))
    finally:
        docker("rm", "-f", reference)
    original = next(node for node in definitions[0]["nodes"] if node["name"] == "Gemini • Emma and Lucas voices")
    credential = original.get("credentials", {}).get("googlePalmApi")
    if not credential or credential["id"] == "BIND_GEMINI":
        raise RuntimeError("Bind a Gemini credential to the podcast workflow or import the Reels template manually")
    template = json.loads((ROOT / "workflows/french-conversation-shorts.json").read_text())
    for node in template["nodes"]:
        if "googlePalmApi" in node.get("credentials", {}):
            node["credentials"]["googlePalmApi"] = credential
    output = ROOT / "assets/french-conversation/runtime"
    output.mkdir(parents=True, exist_ok=True)
    path = output / "reels-workflow.local.json"
    path.write_text(json.dumps(template, ensure_ascii=False, indent=2)+"\n")
    docker("n8n", "import:workflow", "--input=/data/french-conversation/runtime/reels-workflow.local.json")
    print("Imported FrenchConversationShorts1; existing podcast workflows and credentials are unchanged.")


if __name__ == "__main__":
    main()
