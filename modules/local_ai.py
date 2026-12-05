"""Optional Ollama-compatible local AI helper. No cloud provider or API key support."""
import json
import os
import urllib.error
import urllib.request
from urllib.parse import urlsplit

DEFAULT_HOST = "http://127.0.0.1:11434"
MAX_PROMPT = 12000
TASKS = {
 "product_description": "Write a clear, honest product description. Do not invent features, compatibility, guarantees, prices or customer claims.",
 "readme": "Draft practical software documentation using only the supplied facts. Mark unknowns as TODO rather than inventing details.",
 "freelance_proposal": "Draft a professional freelance proposal. Do not invent experience, portfolio items, client details or delivery guarantees.",
 "marketing_post": "Draft a useful, non-spam marketing post. Avoid fake urgency, fake testimonials, unsupported claims and engagement bait.",
 "idea_review": "Evaluate this product idea with risks, target users, validation experiments and low-cost next steps. Distinguish assumptions from evidence."
}

def _host():
    host=os.environ.get("NEXORA_OLLAMA_HOST", DEFAULT_HOST).strip().rstrip("/")
    parsed=urlsplit(host)
    if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost", "::1"} or parsed.username or parsed.password or parsed.path not in {"", "/"} or parsed.query or parsed.fragment:
        raise ValueError("For privacy, Ollama host must be a plain HTTP loopback address.")
    return host

def _request(path, payload=None, timeout=4):
    url=_host()+path
    data=json.dumps(payload).encode("utf-8") if payload is not None else None
    request=urllib.request.Request(url,data=data,headers={"Content-Type":"application/json"} if data else {})
    try:
        with urllib.request.urlopen(request,timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.URLError as exc:
        raise ConnectionError("Local Ollama is unavailable. Start Ollama and download a model first.") from exc
    except TimeoutError as exc:
        raise ConnectionError("Local AI request timed out.") from exc

def status():
    try:
        result=_request("/api/tags")
        models=[{"name":x.get("name",""),"size":x.get("size",0),"modified_at":x.get("modified_at","")} for x in result.get("models",[])]
        return {"available":True,"host":"127.0.0.1","models":models,"provider":"Ollama (local)"}
    except (ConnectionError, ValueError, OSError, json.JSONDecodeError) as exc:
        return {"available":False,"host":"127.0.0.1","models":[],"provider":"Ollama (local)","message":str(exc)}

def generate(task, model, context):
    if task not in TASKS:
        raise ValueError("Unsupported AI task.")
    model=str(model or "").strip()
    context=str(context or "").strip()
    if not model or len(model)>160 or any(c in model for c in "\r\n"):
        raise ValueError("Choose a valid installed local model.")
    if not context:
        raise ValueError("Context is required.")
    if len(context)>MAX_PROMPT:
        raise ValueError(f"Context must be {MAX_PROMPT} characters or fewer.")
    prompt=TASKS[task]+"\n\nUse this user-provided context only:\n"+context
    result=_request("/api/generate",{"model":model,"prompt":prompt,"stream":False,"options":{"temperature":0.4}},timeout=120)
    text=str(result.get("response","")).strip()
    if not text:
        raise ValueError("The local model returned an empty response.")
    return {"task":task,"model":model,"text":text,"provider":"Ollama (local)","saved":False}
