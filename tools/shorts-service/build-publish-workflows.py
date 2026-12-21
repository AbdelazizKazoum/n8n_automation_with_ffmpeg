"""Build inactive n8n templates. Their placeholder credentials are bound in n8n."""
import argparse
import json
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

STUDIO = "http://shorts-service:8093"
GRAPH = "https://graph.facebook.com/v27.0"
YOUTUBE = "https://www.googleapis.com/youtube/v3"
WORKER = ("httpHeaderAuth", "BIND_REELS_WORKER", "Reels publishing worker")
GOOGLE = ("youTubeOAuth2Api", "BIND_YOUTUBE_OAUTH", "YouTube Shorts OAuth")
META = ("httpHeaderAuth", "BIND_META_GRAPH", "Meta Graph bearer token")
TRANSFER = ("httpHeaderAuth", "BIND_META_UPLOAD", "Meta upload OAuth token")
CLAIM = "Claim eligible publication"
REPORT = "Save publication outcome"
FILE = "Read verified Reel"
JOB = f"$('{CLAIM}').first().json"


def expr(value):
    return "={{ " + value + " }}"


def fields(**values):
    return {"parameters": [{"name": key, "value": value} for key, value in values.items()]}


class Workflow:
    def __init__(self, platform, label):
        self.platform, self.label = platform, label
        self.nodes = []
        self.connections = {}
        self.node("Check publishing schedule", "scheduleTrigger", 1.2, 0, 0,
                  {"rule": {"interval": [{"field": "minutes", "minutesInterval": 1}]}})
        self.http(CLAIM, 1, 0, f"{STUDIO}/publishing/claim/{platform}", method="POST", auth=WORKER, internal=True)
        self.branch("Upload due?", 2, 0, "$json.action === 'upload'")
        self.branch("Status check due?", 3, 2, "$json.action === 'check'")
        self.http(FILE, 3, 0, expr(repr(STUDIO + "/jobs/") + " + $json.job + '/files/video.mp4'"), file=True)
        self.branch("Video available?", 4, 0, "Boolean($binary && $binary.data)")
        self.http(REPORT, 16, 3, f"{STUDIO}/publishing/result", method="POST", body="$json", auth=WORKER, internal=True)
        self.finish("Local export unavailable", 5, 1, 'return receipt("failed", null, "media");')
        self.wire("Check publishing schedule", CLAIM)
        self.wire(CLAIM, "Upload due?")
        self.wire("Upload due?", FILE)
        self.wire("Upload due?", "Status check due?", 1)
        self.wire(FILE, "Video available?")
        self.wire("Video available?", "Local export unavailable", 1)

    def node(self, name, kind, version, x, y, params, **extra):
        id_ = str(uuid5(NAMESPACE_URL, f"speak-french-easy/{self.platform}/{name}"))
        self.nodes.append(dict(id=id_, name=name, type=f"n8n-nodes-base.{kind}",
                               typeVersion=version, position=[x*230, y*180], parameters=params, **extra))
        return name

    def wire(self, origin, target, output=0):
        block = self.connections.setdefault(origin, {"main": []})["main"]
        while len(block) <= output:
            block.append([])
        block[output].append(dict(node=target, type="main", index=0))

    def http(self, name, x, y, url, *, method="GET", auth=None, body=None, query=None,
             headers=None, file=False, binary=False, internal=False, response_format="json"):
        options = {"timeout": 540000 if binary or file else 30000,
                   "redirect": {"redirect": {"followRedirects": False}}}
        if file:
            options["response"] = {"response": {"responseFormat": "file", "outputPropertyName": "data"}}
        elif not internal:
            options["response"] = {"response": {"fullResponse": True, "neverError": True, "responseFormat": response_format}}
        params = {"method": method, "url": url, "options": options}
        extra = {} if internal else {"onError": "continueRegularOutput"}
        if auth:
            kind, id_, label = auth
            if kind == "httpHeaderAuth":
                params.update(authentication="genericCredentialType", genericAuthType=kind)
            else:
                params.update(authentication="predefinedCredentialType", nodeCredentialType=kind)
            extra["credentials"] = {kind: {"id": id_, "name": label}}
        if body is not None:
            params.update(sendBody=True, specifyBody="json", jsonBody=expr(body))
        if binary:
            params.update(sendBody=True, contentType="binaryData", inputDataFieldName="data")
        if query:
            params.update(sendQuery=True, queryParameters=fields(**query))
        if headers:
            params.update(sendHeaders=True, headerParameters=fields(**headers))
        return self.node(name, "httpRequest", 4.2, x, y, params, **extra)

    def branch(self, name, x, y, condition):
        self.node(name, "if", 2.2, x, y, {"conditions": {
            "options": {"caseSensitive": True, "typeValidation": "strict", "version": 2},
            "conditions": [{"id": str(uuid5(NAMESPACE_URL, f"{self.platform}/{name}")),
                            "leftValue": expr(condition), "rightValue": "",
                            "operator": {"type": "boolean", "operation": "true", "singleValue": True}}],
            "combinator": "and"}, "options": {}})
        return name

    def finish(self, name, x, y, logic, *, source=None):
        js = f"""const work = {JOB};
const response = $input.first().json;
const body = response.body || {{}};
const status = Number(response.statusCode || 0);
const id = value => typeof value === 'string' && /^[A-Za-z0-9_-]{{1,100}}$/.test(value) ? value : null;
function receipt(outcome, remote = work.remote_id, reason = null) {{
  return [{{json: {{job: work.job, platform: work.platform, ticket: work.ticket,
    status: outcome, remote_id: id(remote), reason}}}}];
}}
function failure() {{
  if ([401,403].includes(status)) return receipt('failed', null, 'credentials');
  if ([400,404,413,415,422,429].includes(status)) return receipt('failed', null, 'rejected');
  return receipt('needs_review', null, 'network');
}}
{logic}"""
        self.node(name, "code", 2, x, y, {"jsCode": js})
        self.wire(name, REPORT)
        if source:
            self.wire(source, name)
        return name

    def guard(self, previous, name, x, y, condition):
        self.wire(previous, self.branch(name, x, y, condition))
        failure = self.finish(name + " · stopped", x, y+1, "return failure();")
        self.wire(name, failure, 1)
        return name

    def template(self):
        return dict(id=f"SFE-{self.platform}-publish", name=f"Speak French Easy · Publish {self.label}", active=False,
                    nodes=self.nodes, connections=self.connections,
                    settings={"executionOrder": "v1", "saveDataErrorExecution": "none",
                              "saveDataSuccessExecution": "none", "saveManualExecutions": False,
                              "saveExecutionProgress": False})


def youtube():
    w = Workflow("youtube", "YouTube Shorts")
    location = "($json.headers?.location || $json.headers?.Location || '')"
    start = w.http("Start resumable upload", 5, 0, "https://www.googleapis.com/upload/youtube/v3/videos",
                   method="POST", auth=GOOGLE, response_format="text", query={"uploadType": "resumable", "part": "snippet,status"},
                   headers={"X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": expr(f"String({JOB}.size)")},
                   body=(f"({{snippet:{{title:{JOB}.title, description:{JOB}.description, tags:{JOB}.tags,"
                         f"categoryId:'27', defaultAudioLanguage:'fr'}}, status:{{privacyStatus:{JOB}.visibility,"
                         f"selfDeclaredMadeForKids:{JOB}.made_for_kids}}}})"))
    w.wire("Video available?", start)
    gate = w.guard(start, "Google upload URL?", 6, 0,
                   f"$json.statusCode === 200 && /^https:\\/\\/(www|youtube)\\.googleapis\\.com\\/upload\\/youtube\\/v3\\/videos(?:\\?|$)/.test({location})")
    binary = w.node("Attach Reel to session", "code", 2, 7, 0, {"jsCode":
        f"const response = $input.first().json; return [{{json:{{url:response.headers.location || response.headers.Location}}, binary:$('{FILE}').first().binary}}];"})
    w.wire(gate, binary)
    sent = w.http("Transfer Reel", 8, 0, expr("$json.url"), method="PUT", auth=GOOGLE,
                  binary=True, headers={"Content-Type": "video/mp4", "Content-Length": expr(f"String({JOB}.size)")})
    w.wire(binary, sent)
    w.finish("Record YouTube video ID", 9, 0,
             'return status >= 200 && status < 300 && id(body.id) ? receipt("processing", body.id) : failure();', source=sent)
    poll = w.http("Check YouTube processing", 5, 2, YOUTUBE + "/videos", auth=GOOGLE,
                  query={"part": "status,processingDetails", "id": expr("$json.remote_id")})
    w.wire("Status check due?", poll)
    w.finish("Classify YouTube status", 6, 2, """
const video = body.items?.[0];
if (!video) return [401,403].includes(status) ? receipt("needs_review", work.remote_id, "credentials") : receipt("processing");
if (["failed","rejected","deleted"].includes(video.status?.uploadStatus) ||
    ["failed","terminated"].includes(video.processingDetails?.processingStatus)) return receipt("failed", work.remote_id, "media");
if (video.status?.uploadStatus === "processed" || video.processingDetails?.processingStatus === "succeeded") {
  return receipt(video.status?.privacyStatus === "public" ? "published" : "uploaded");
}
return receipt("processing");""", source=poll)
    return w


def meta(instagram):
    platform = "instagram" if instagram else "facebook"
    label = "Instagram Reels" if instagram else "Facebook Reels"
    w = Workflow(platform, label)
    # Explicit destination avoids silently using whichever Page the token resolves to.
    config = w.node("Select Meta destination", "code", 2, 4, -1, {
        "jsCode": "return [{json:{account:'" + ("SET_INSTAGRAM_ACCOUNT_ID" if instagram else "SET_FACEBOOK_PAGE_ID") + "'}}];"})
    w.wire("Video available?", config)
    configured = w.branch("Numeric destination ID?", 5, -1, "/^\\d+$/.test($json.account)")
    w.wire(config, configured)
    w.wire(configured, w.finish("Destination not configured", 6, -2, 'return receipt("failed", null, "credentials");'), 1)
    account = "$('Select Meta destination').first().json.account"
    if instagram:
        start = w.http("Create Instagram Reel container", 6, 0, expr(repr(GRAPH + "/") + " + $json.account + '/media'"),
                       method="POST", auth=META, body=f"({{media_type:'REELS',upload_type:'resumable',caption:{JOB}.caption}})")
        expected = "$json.statusCode === 200 && /^\\d+$/.test($json.body?.id || '')"
        remote = "$('Create Instagram Reel container').first().json.body.id"
        upload = repr("https://rupload.facebook.com/ig-api-upload/v27.0/") + " + " + remote
    else:
        start = w.http("Start Facebook Page Reel", 6, 0, expr(repr(GRAPH + "/") + " + $json.account + '/video_reels'"),
                       method="POST", auth=META, body="({upload_phase:'start'})")
        expected = ("$json.statusCode === 200 && /^\\d+$/.test($json.body?.video_id || '') && "
                    "/^https:\\/\\/rupload\\.facebook\\.com\\/video-upload\\//.test($json.body?.upload_url || '')")
        remote = "$('Start Facebook Page Reel').first().json.body.video_id"
        upload = "$('Start Facebook Page Reel').first().json.body.upload_url"
    w.wire(configured, start)
    gate = w.guard(start, "Upload session ready?", 7, 0, expected)
    attach = w.node("Attach Reel bytes", "code", 2, 8, 0, {"jsCode":
        f"return [{{json:{{url:{upload}}}, binary:$('{FILE}').first().binary}}];"})
    w.wire(gate, attach)
    transfer = w.http("Send video bytes to Meta", 9, 0, expr("$json.url"), method="POST", auth=TRANSFER,
                      binary=True, headers={"Content-Type": "application/octet-stream", "offset": "0",
                                            "file_size": expr(f"String({JOB}.size)")})
    w.wire(attach, transfer)
    uploaded = w.guard(transfer, "Meta received the file?", 10, 0,
                       "$json.statusCode >= 200 && $json.statusCode < 300 && $json.body?.success === true")
    if instagram:
        done = w.finish("Track Instagram container", 11, 0, f"return receipt('processing', {remote});")
        w.wire(uploaded, done)
        poll = w.http("Check Instagram container", 5, 2, expr(repr(GRAPH + "/") + " + $json.remote_id"),
                      auth=META, query={"fields": "status_code"})
        w.wire("Status check due?", poll)
        ready = w.branch("Container ready to publish?", 6, 2, "$json.statusCode === 200 && $json.body?.status_code === 'FINISHED'")
        w.wire(poll, ready)
        w.wire(ready, w.finish("Classify container status", 7, 4, """
if (["ERROR","EXPIRED"].includes(body.status_code)) return receipt("failed", work.remote_id, "media");
if (body.status_code === "PUBLISHED") return receipt("needs_review", work.remote_id, "unverified");
if ([401,403].includes(status)) return receipt("needs_review", work.remote_id, "credentials");
return receipt("processing");"""), 1)
        # This local configuration must match the account that created the container.
        publish = w.http("Publish Instagram Reel", 8, 2,
                         GRAPH + "/SET_INSTAGRAM_ACCOUNT_ID/media_publish",
                         method="POST", auth=META, body=f"({{creation_id:{JOB}.remote_id}})")
        w.wire(ready, publish)
        w.finish("Record Instagram media ID", 9, 2, """
if (status >= 200 && status < 300 && id(body.id)) return receipt("published", body.id);
return receipt("needs_review", work.remote_id, [401,403].includes(status) ? "credentials" : "unverified");""", source=publish)
    else:
        finish = w.http("Finish Facebook upload", 11, 0, expr(repr(GRAPH + "/") + f" + {account} + '/video_reels'"),
                        method="POST", auth=META,
                        body=f"({{upload_phase:'finish',video_id:{remote},video_state:'PUBLISHED',title:{JOB}.title,description:{JOB}.caption}})")
        w.wire(uploaded, finish)
        w.finish("Track Facebook publishing", 12, 0, f"""
const video = {remote};
if (status >= 200 && status < 300 && body.success === true) return receipt('processing', video);
return receipt('needs_review', video, [401,403].includes(status) ? 'credentials' : 'unverified');""", source=finish)
        poll = w.http("Check Facebook Reel status", 5, 2, expr(repr(GRAPH + "/") + " + $json.remote_id"),
                      auth=META, query={"fields": "status"})
        w.wire("Status check due?", poll)
        w.finish("Classify Facebook status", 6, 2, """
const state = body.status || {};
if (state.publishing_phase?.publish_status === 'published') return receipt('published');
if (['error','upload_failed','expired'].includes(state.video_status) ||
    [state.processing_phase?.status, state.publishing_phase?.status].includes('error'))
  return receipt('failed', work.remote_id, 'media');
if ([401,403].includes(status)) return receipt('needs_review', work.remote_id, 'credentials');
return receipt('processing');""", source=poll)
    return w


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--instagram-id", help="Instagram professional account ID")
    parser.add_argument("--facebook-id", help="Facebook Page ID")
    args = parser.parse_args()
    for account in (args.instagram_id, args.facebook_id):
        if account is not None and (not account.isascii() or not account.isdecimal()):
            parser.error("Meta destination IDs must be numeric")
    args.output.mkdir(parents=True, exist_ok=True)
    for workflow in (youtube(), meta(True), meta(False)):
        content = json.dumps(workflow.template(), indent=2, ensure_ascii=False)
        if args.instagram_id:
            content = content.replace("SET_INSTAGRAM_ACCOUNT_ID", args.instagram_id)
        if args.facebook_id:
            content = content.replace("SET_FACEBOOK_PAGE_ID", args.facebook_id)
        (args.output / f"reels-publish-{workflow.platform}.json").write_text(content + "\n")


if __name__ == "__main__":
    main()
