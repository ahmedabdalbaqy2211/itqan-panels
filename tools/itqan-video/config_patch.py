#!/usr/bin/env python3
"""Build config.toml from the example, injecting the repo secrets from env.
Keys are never printed.

Fields set (verified against config.example.toml):
  pixabay_api_keys  -> material provider (cli: --video-source pixabay)
  llm_provider      -> "gemini"
  gemini_api_key    -> the LLM key (NOT [app].api_key, which is the local API auth key)
  gemini_model_name -> first candidate model that answers 200 with this key

Model candidates are probed in order and the first one that returns 200 wins,
because the account's free-tier quota is per-model (gemini-3.1-pro answered 429
with limit 0 on 2026-12-10).
"""
import json, os, re, sys, urllib.request, urllib.error

src, dst = sys.argv[1], sys.argv[2]
pixabay = os.environ.get("PIXABAY_API_KEY", "").strip()
gemini = os.environ.get("GEMINI_API_KEY", "").strip()
if not pixabay or not gemini:
    sys.exit("missing PIXABAY_API_KEY or GEMINI_API_KEY in env")

def api(path):
    url = "https://generativelanguage.googleapis.com/v1beta/%s?key=%s" % (path, gemini)
    req = urllib.request.Request(url, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=45) as r:
        return json.loads(r.read().decode())


def list_text_models():
    """Names that can generate text, best-effort newest flash models first."""
    try:
        data = api("models?pageSize=200")
    except Exception as e:
        return [], "%s: %s" % (type(e).__name__, str(e)[:150])
    names = []
    for m in data.get("models", []):
        methods = m.get("supportedGenerationMethods") or []
        if "generateContent" not in methods:
            continue
        n = m.get("name", "").replace("models/", "")
        bad = ("image", "tts", "embedding", "aqa", "learnlm", "veo", "imagen")
        if any(b in n for b in bad):
            continue
        names.append(n)
    def rank(n):
        r = 0
        if "flash-lite" in n: r -= 2
        if "flash" in n: r -= 4
        if "pro" in n: r += 2
        if "latest" in n: r -= 1
        return r
    return sorted(names, key=rank), None


def probe(model):
    url = ("https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent?key=%s"
           % (model, gemini))
    body = json.dumps({"contents": [{"parts": [{"text": "ping"}]}]}).encode()
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=45) as r:
            return r.status == 200, "HTTP %s" % r.status
    except urllib.error.HTTPError as e:
        msg = e.read().decode("utf-8", "replace").replace(gemini, "***")
        msg = " ".join(msg.split())[:180]
        return False, "HTTP %s %s" % (e.code, msg)
    except Exception as e:
        return False, "%s: %s" % (type(e).__name__, str(e)[:150])


models, err = list_text_models()
if err:
    print("model list failed: %s" % err)
chosen = None
for m in models[:8]:
    ok, detail = probe(m)
    print("probe %-28s -> %s" % (m, detail))
    if ok:
        chosen = m
        break
if not chosen:
    sys.exit("no model answered 200 with this key; see probe lines above")

text = open(src, encoding="utf-8").read()
text, n1 = re.subn(r"^pixabay_api_keys\s*=\s*\[[^\]]*\]",
                   'pixabay_api_keys = ["%s"]' % pixabay, text, count=1, flags=re.M)
text, n2 = re.subn(r'^llm_provider\s*=\s*".*?"',
                   'llm_provider = "gemini"', text, count=1, flags=re.M)
text, n3 = re.subn(r'^gemini_api_key\s*=\s*""',
                   'gemini_api_key = "%s"' % gemini, text, count=1, flags=re.M)
text, n4 = re.subn(r'^gemini_model_name\s*=\s*""',
                   'gemini_model_name = "%s"' % chosen, text, count=1, flags=re.M)
voice = os.environ.get("ITQAN_VOICE_NAME", "").strip()
if voice:
    text, n5 = re.subn(r'^#?\s*voice_name\s*=\s*".*?"',
                       'voice_name = "%s"' % voice, text, count=1, flags=re.M)
    if n5 != 1:
        sys.exit("voice_name replacement failed")
if (n1, n2, n3, n4) != (1, 1, 1, 1):
    sys.exit("field replacement failed: %d %d %d %d" % (n1, n2, n3, n4))
assert re.search(r"^api_key\s*=\s*\"\"", text, flags=re.M), "app api_key was touched"
open(dst, "w", encoding="utf-8").write(text)
print("config.toml written; provider=gemini model=%s (keys not echoed)" % chosen)
